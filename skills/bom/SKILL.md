---
name: bom
description: 'Handles BOM-to-LCA workflows — cleaning material lists, matching to LCA databases, and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM → LCA Matching

## Quick Reference

| Scenario | Path |
|----------|------|
| Clean BOM only | Step 0 → 1 → 2 (no matching) |
| Full pipeline (clean + match + export) | Step 0 → 6 |
| BOM already clean, just match | Step 3 → 6 |
| Resume interrupted session | Read `progress.json` → Step 4 |

| Script | Command |
|--------|---------|
| Initialize progress | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json <db1,db2>` |
| Check progress | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json` |
| Merge batch results | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-*.json` |
| QA before delivery | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json` |
| Export results | `python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx` |

## Workflow

Read the original Excel/CSV **once** with pandas, write `bom.json`, then never touch the original again. Use `TodoWrite` to track progress — the user sees it in real time:

```
Step 0: Gather requirements (AskUserQuestion)
Step 1: Parse → bom.json
Step 2: Cleanup (if needed)
Step 3: progress.py init
Step 4: Match → merge → stats → retry
Step 5: progress.py qa (fix issues)
Step 6: export → present_files → deliver
```

### Step 0: Gather requirements

Use `AskUserQuestion` to collect what's missing (batch into one question): functional unit (per 1 product, per kg, per year?), system boundary (cradle-to-gate?), database(s) and system model (default: cut-off). Skip if the user already specified these.

### Step 1: Parse → bom.json

Read the file, write `bom.json` ([format below](#bomjson-format)). Present summary: material count, categories, issues. **Last time you read the original.**

### Step 2: Cleanup

Not every BOM needs cleanup. Use `AskUserQuestion` for: duplicates (confirm merges), generic names (offer options), ambiguous units. Update `bom.json`.

### Step 3: Initialize progress

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent
```

Creates `progress.json` — survives context compression. **Read before every batch, update after every batch.**

### Step 4: Match (loop)

Read [references/search-guide.md](references/search-guide.md) before your first search.

**Use `batch_search_lca_datasets` for efficient matching.** One call searches all materials in parallel server-side, returns a summary to context and full results to a file:

```bash
# AI calls MCP tool with queries JSON array + output_file path
batch_search_lca_datasets(
  queries='[{"name":"Stainless steel","query":"steel production chromium","entity_terms":"不锈钢,304"},...]',
  sources="HiQLCD",
  location_codes="CN*",
  output_file="batch-hiqlcd.json"
)
```

The tool returns a compact summary (top match + GWP per material) in context. Full results are in the output file — read it only for materials that need closer inspection.

After searching, call `lookup_lca_datasets` for matched keys to get detail links. Then merge into progress:

```
┌→ batch_search → lookup → merge → stats
│   ↓
│  unmatched? → retry with synonyms/upstream/proxy
│   ↓
└── repeat until retry yields zero new matches
    ↓
   remaining → AskUserQuestion with proxy suggestions
```

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-hiqlcd.json batch-ecoinvent.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json
```

For multi-database comparison, call `batch_search` once per database (different `sources` parameter). Subagents are still useful for very large BOMs (50+ materials) where even batch search benefits from parallel calls.

### Step 5: QA (loop) → Step 6: Export

```
┌→ qa → issues found?
│   ↓ yes
│  fix (re-match, correct model, adjust unit) → qa again
│   ↓
└── repeat until all checks pass
    ↓
   export_results.py → output.xlsx
```

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
# fix issues, then qa again until pass
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

After export, use `present_files` to deliver the Excel so the user sees it in the chat interface.

---

## Gotchas

- **"Stainless steel" is not one material.** 304 (18/8) and 430 (ferritic) have different footprints. Default to 304 but note the assumption.
- **Chinese steel is mostly BF-BOF (~90%).** Default to blast furnace route unless BOM specifies EAF.
- **"Copper" in electronics ≠ cathode copper.** Search for the component ("printed wiring board") not the raw material.
- **GWP = 0 or missing ≠ matched.** Licensed databases may hide GWP values. Mark as "Licensed."
- **Don't mix system models.** Cut-off + consequential in one inventory = meaningless comparison.
- **"PA6+GF30" = polyamide 6, 30% glass fiber.** Search `"glass fibre reinforced PA6"`, not the abbreviation.
- **Zamak = zinc-aluminum alloy.** Search `"zinc die casting"`.
- **Bimetal strip** has no direct dataset. Proxy with copper-nickel alloy or ask user for composition.
- **location_codes is preference, not filter.** `CN*` boosts Chinese data but doesn't exclude GLO. Don't search CN and GLO separately.

---

## Examples

**Single database:**
```
TodoWrite: 7 steps
Excel → bom.json (15 materials, 1 duplicate, 1 generic)
→ AskUserQuestion: merge duplicate? clarify "plastic" → PA66-GF30
→ progress.py init → 2 subagents → lookup → merge → stats: 12/15
→ Retry 3 → AskUserQuestion: "paint" → powder/solvent? → 14/15
→ qa → pass → export_results.py → present_files → done
```

**Multi-database comparison:**
```
TodoWrite: 7 steps
Excel → bom.json (22 materials, no quantities)
→ AskUserQuestion: functional unit = per kg
→ progress.py init bom.json HiQLCD,Ecoinvent
→ 3 subagents → lookup → merge → stats: HiQLCD 16/22, Ecoinvent 19/22
→ Retry → merge → 21/22, 1 proxy
→ qa → FAIL: unit inconsistency → fix → qa → PASS
→ export_results.py → present_files → done
```

---

## bom.json format

```json
{
  "file": "original_filename.xlsx",
  "total_materials": 22,
  "has_quantities": false,
  "categories": {"ferrous": 10, "plastics": 6, "electronics": 6},
  "issues": [
    {"type": "duplicate", "severity": "warning", "message": "..."},
    {"type": "generic_name", "severity": "warning", "row": 5, "message": "..."}
  ],
  "materials": [
    {"name": "Stainless steel", "category": "ferrous", "quantity": null, "unit": null},
    {"name": "PA6+GF30", "category": "plastics", "quantity": 0.5, "unit": "kg"}
  ]
}
```

Categories: `ferrous`, `non_ferrous`, `plastics`, `electronics`, `chemicals`, `other`

## Batch JSON format

Each subagent writes this array:

```json
[
  {"name": "Stainless steel", "database": "HiQLCD", "dataset_name": "不锈钢...",
   "region": "CN", "gwp": 4.8, "system_model": "cut-off", "is_proxy": false,
   "link": "https://..."}
]
```

The `link` field comes from `lookup_lca_datasets` — call it after search to get detail URLs.

## Dependencies

Python 3.9+, `pandas`, `openpyxl`

## Reference

- Search queries, proxies, result display: [references/search-guide.md](references/search-guide.md)
- Material categories, unit conversions, cut-off: [references/categories.md](references/categories.md)
