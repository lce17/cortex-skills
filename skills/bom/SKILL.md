---
name: bom
description: 'Handles BOM-to-LCA workflows — cleaning material lists, matching to LCA databases, and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM → LCA Matching

## Quick Reference

| Task | How |
|------|-----|
| Validate bom.json | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py validate-bom bom.json` |
| Initialize progress | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json <db1,db2>` |
| Check progress | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json` |
| Merge batch results | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-*.json` |
| QA before delivery | `python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json` |
| Export results | `python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx` |
| Search strategy | Read [references/search-guide.md](references/search-guide.md) |
| Material categories | Read [references/categories.md](references/categories.md) |

---

## Core principle: read once, work on standard files

Read the original Excel/CSV **exactly once** with pandas. Write `bom.json`, then never touch the original again. All subsequent work operates on `bom.json` and `progress.json`.

```
Original Excel → [read once] → bom.json → progress.json → ... → output.xlsx
```

---

## bom.json standard format

```json
{
  "file": "original_filename.xlsx",
  "total_materials": 22,
  "has_quantities": false,
  "categories": {"ferrous": 10, "plastics": 6, "electronics": 6},
  "issues": [
    {"type": "duplicate", "severity": "warning", "message": "..."},
    {"type": "generic_name", "severity": "warning", "row": 5, "message": "..."},
    {"type": "no_quantity", "severity": "info", "message": "..."}
  ],
  "materials": [
    {"name": "Stainless steel", "category": "ferrous", "quantity": null, "unit": null},
    {"name": "PA6+GF30", "category": "plastics", "quantity": 0.5, "unit": "kg"}
  ]
}
```

- **category**: `ferrous`, `non_ferrous`, `plastics`, `electronics`, `chemicals`, `other`
- **issues**: anything that needs attention before matching

---

## Workflow

Copy this checklist and track progress:

```
Progress:
- [ ] Step 0: Gather requirements (AskUserQuestion)
- [ ] Step 1: Parse → bom.json
- [ ] Step 2: Cleanup (if needed)
- [ ] Step 3: progress.py init
- [ ] Step 4: Match → merge → stats → retry
- [ ] Step 5: progress.py qa (fix issues)
- [ ] Step 6: export_results.py → output.xlsx
```

### Step 0: Gather requirements

Use `AskUserQuestion` to collect what's missing (batch into one question):
- **Functional unit** — per 1 product, per kg, per year?
- **System boundary** — cradle-to-gate only, or include manufacturing energy?
- **Database(s)** — which? System model (default: cut-off)?

If the user already specified these, skip to Step 1.

### Step 1: Parse → bom.json

Read the original file with pandas, write `bom.json` in the format above. Present summary to user: material count, categories, issues. **This is the last time you read the original file.**

### Step 2: Cleanup

Adapt to the data — not every BOM needs cleanup:

- **Duplicates** → `AskUserQuestion` to confirm merges (batch all together)
- **Generic names** ("steel", "plastic") → `AskUserQuestion` with options
- **Unit conversion** → see [references/categories.md](references/categories.md)
- **No quantities** → per-kg GWP comparison only

Update `bom.json` with changes.

### Step 3: Initialize progress

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent
```

Creates `progress.json`. Context compression will erase your memory, but this file survives. **Read before every batch, update after every batch.**

### Step 4: Match

Read [references/search-guide.md](references/search-guide.md) before your first search.

**Use subagents for parallel matching.** Split into batches of 5-8, one subagent per batch. Each gets: material names, target databases, search guide content, and output file path. Each subagent writes a batch JSON array:

```json
[
  {"name": "Stainless steel", "database": "HiQLCD", "dataset_name": "不锈钢...",
   "region": "CN", "gwp": 4.8, "system_model": "cut-off", "is_proxy": false},
  {"name": "Stainless steel", "database": "Ecoinvent", "dataset_name": "steel production, chromium...",
   "region": "GLO", "gwp": 5.2, "system_model": "cut-off", "is_proxy": false}
]
```

After batches complete, merge and check stats:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-1.json batch-2.json batch-3.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json
```

**Retry unmatched:** bilingual synonyms, upstream raw material, broader category, or proxy. **Stop** when a round produces zero new matches. Present remaining items via `AskUserQuestion` with proxy suggestions.

### Step 5: QA

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

Checks: coverage, GWP completeness, system model consistency, unit consistency, outlier detection. Fix any failing checks before exporting.

### Step 6: Export

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

---

## Gotchas

- **"Stainless steel" is not one material.** 304 (18/8 chromium-nickel) and 430 (ferritic) have different footprints. When the BOM says "stainless steel" without a grade, default to 304 (most common) but note the assumption.
- **Chinese steel is mostly BF-BOF (~90%).** Default to converter/blast furnace route for Chinese manufacturers unless the BOM specifies EAF or "recycled steel."
- **"Copper" in electronics usually means copper in PCB/cable, not cathode copper.** Search for the component (e.g., "printed wiring board") rather than the raw material.
- **GWP = 0 or missing ≠ matched.** Licensed databases (Ecoinvent) may return datasets without GWP values. Mark these as "Licensed" not "matched."
- **Don't mix system models.** If one dataset is cut-off and another is consequential, the comparison is meaningless. Check the `model` field in every match.
- **"PA6+GF30" means polyamide 6, 30% glass fiber reinforced.** Search `"glass fibre reinforced PA6"` or `"nylon 6, glass-filled"`, not the abbreviation.
- **Zamak is a zinc-aluminum alloy** (die casting). Search `"zinc die casting"` or `"zamak production"`.
- **Bimetal strip** has no direct dataset in most databases. Proxy with copper-nickel alloy or ask the user for the specific composition.
- **location_codes is preference, not filter.** Passing `CN*` boosts Chinese data but doesn't exclude GLO results. Don't run separate CN and GLO searches for the same material.

---

## When to ask the user

Always via `AskUserQuestion` — never just print a question.

| When | Blocking? |
|------|-----------|
| Missing functional unit / boundary / database | Yes |
| Generic names need specificity | Yes — batch all together |
| Unmatched items need proxy decisions | Yes |
| Final output ready | No |

---

## Examples

**Single database:**
```
Excel → bom.json (15 materials, 1 duplicate, 1 generic)
→ AskUserQuestion: merge duplicate? clarify "plastic" → PA66-GF30
→ progress.py init bom.json HiQLCD
→ 2 subagents → batch-1.json, batch-2.json
→ progress.py merge → stats: 12/15
→ Retry 3 → stats: 14/15
→ AskUserQuestion: "paint" → powder/solvent?
→ qa → pass → export_results.py → output.xlsx
```

**Multi-database comparison:**
```
Excel → bom.json (22 materials, no quantities)
→ AskUserQuestion: functional unit = per kg
→ progress.py init bom.json HiQLCD,Ecoinvent
→ 3 subagents → batch-1/2/3.json
→ progress.py merge → stats: HiQLCD 16/22, Ecoinvent 19/22
→ Retry → merge → stats: 21/22, 1 proxy
→ qa → "unit_consistency: Multiple units" → fix
→ export_results.py → output.xlsx (4 sheets)
```

---

## Dependencies

- Python 3.9+, `pandas`, `openpyxl`

## Reference

- Search queries, proxies, result display: [references/search-guide.md](references/search-guide.md)
- Material categories, unit conversions, cut-off: [references/categories.md](references/categories.md)
