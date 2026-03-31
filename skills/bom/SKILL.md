---
name: bom
description: 'Handles BOM-to-LCA workflows — cleaning material lists, matching to LCA databases, and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM → LCA Matching

## Quick Reference

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Initial matching — all materials, one call per DB, auto-evaluates |
| `search_lca_datasets` | Retry — single material with adjusted query |
| `lookup_lca_datasets` | After matching — get detail links for Excel |
| `progress.py` | Large BOMs / multi-session — state that survives context compression |
| `export_results.py` | Final Excel (4 sheets: Summary, Results, Gaps, Methodology) |

## How It Works

```
Read BOM → Build queries → Search → Evaluate → Retry → Export
              ↑ the skill           ↑ the tool    ↑ the loop
```

The tool (`batch_search`) handles searching + evaluating. The skill teaches you how to build good queries and handle what the tool can't auto-resolve.

---

## Step 1: Read & Build Queries

Read with pandas. Combine all descriptive columns into one search concept per row:

```
| Name   | Sub-category | Additive | → query                               | entity_terms
| PA6    |              | GF 30    | → "glass fibre reinforced polyamide 6" | "PA6, nylon 6, GF30, 聚酰胺6"
| Copper | 铜合金        | 白铜     | → "copper nickel alloy cupronickel"    | "白铜, cupronickel, CuNi"
| Steel  | 碳素钢        |          | → "steel production converter unalloyed" | "碳素钢, carbon steel"
```

**Category patterns:**
- **Metals** — include process route in query (converter/EAF/electrolysis)
- **Plastics** — always combine base resin + reinforcement/filler
- **Electronics** — search the component name directly ("printed wiring board", "integrated circuit")

For detailed query patterns: [references/search-guide.md](references/search-guide.md)
For material-specific GWP ranges: [references/categories.md](references/categories.md)

## Step 2: Search → Evaluate → Retry (the core loop)

```
┌→ batch_search (one call per DB, all materials)
│   ↓
│  YOU evaluate each result:
│   ├─ flow matches material concept + GWP plausible? → ✅ accept
│   ├─ flow is wrong product (e.g., "silver paste" for "silver") → ❌ adjust query, retry
│   ├─ no results at all → ❌ try synonyms/upstream/broader
│   └─ database doesn't have this material → mark "database gap"
│   ↓
│  Retry failed ones with search_lca_datasets (adjusted per material)
│   ↓
└── repeat until retry yields zero new matches
    → remaining: AskUserQuestion with proxy suggestions
```

**Call once per database:**
```
batch_search_lca_datasets(
  queries='[{"name":"Stainless steel","query":"steel production chromium steel 18/8","entity_terms":"不锈钢,304"}, ...]',
  sources="HiQLCD",
  system_model="cut_off"
)
```

Tool returns candidates with `flow`, `gwp`, `loc`, `key`, `score`. **Don't trust score ranking — evaluate the `flow` field yourself:**

- "steel, chromium steel 18/8" for stainless steel → ✅ correct product
- "sodium silver thiosulfate" for silver → ❌ wrong product (a chemical, not silver metal)
- "Zinc alloy ingot" for brass → ❌ zinc alloy ≠ brass (copper-zinc alloy)
- "Stranded wire process" for cables → ⚠️ this is only the process, not the cable material itself

**How to evaluate a match:**
1. Does `flow` describe the same material/product? (not just similar keywords)
2. Is `gwp` in a plausible range for this material category?
3. Is `loc` acceptable? (CN or GLO for Chinese manufacturing)

**Common retry patterns (from real testing):**
- "Silver" got silver compounds → retry: `"silver mine production metal refining"`
- "PBT+GF30" got iron ore → HiQLCD has no PBT dataset → mark as database gap, note proxy
- "Copper (黄铜)" got zinc alloy → HiQLCD has no brass → mark gap, Ecoinvent has it
- "Cables" got ribbon cable → too generic → ask user: power cable or data cable?
- "PET" got recycled PET (GWP=0.38) → should be virgin PET (~3.0) → retry with "virgin"

## Step 4: Finalize & Export

1. Call `lookup_lca_datasets` for all matched keys → get detail URLs
2. For large BOMs, use `progress.py` scripts to track state:
   ```bash
   python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent
   python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-hiqlcd.json
   python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
   ```
3. Export:
   ```bash
   python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
   ```
4. `present_files` to deliver Excel in chat

Use `TodoWrite` throughout so the user sees progress.

---

## Gotchas

- **system_model = cut_off, no exceptions.** Never mix models. Never accept APOS/consequential as fallback. If a material only exists in another model, mark it as database gap.
- **"Stainless steel" → default to 304** (18/8 chromium-nickel). Note the assumption.
- **Chinese steel → default BF-BOF** (~90% of production). Not EAF unless specified.
- **"Copper" in electronics ≠ cathode copper.** Search the component, not the raw material.
- **PA6+GF30 ≠ PA6.** Always combine resin + reinforcement into one query.
- **PA6 vs PA66** — Ecoinvent doesn't distinguish them for glass-filled. Note in output.
- **PBT+GF30, PC+GF30** — most databases don't have these. Proxy: use PA+GF30 (closest engineering plastic), or unfilled resin + note "GF30 adds ~10-20% to GWP".
- **Alloy proxies** — when database has no alloy dataset, weight-average the components: Brass ≈ Cu×65% + Zn×35%, Bronze ≈ Cu×88% + Sn×12%, Cupronickel ≈ Cu×75% + Ni×25%. Tested: brass estimate 5.75 vs Ecoinvent actual 5.67 (1.4% error).
- **Silver** — both databases often return silver compounds (silver paste, silver thiosulfate) instead of silver metal. Be very careful checking the `flow` field.
- **PWB in Ecoinvent is per m²**, not per kg. Flag the unit mismatch.
- **Zamak** — search "zinc alloy ingot" or "zamak", not "zinc die casting" (that's the process, not the material).
- **"Bimetal strip"** — no direct dataset. Proxy with copper-nickel alloy weighted average.
- **location_codes is preference, not filter.** Don't search CN and GLO separately.

---

## Example: Schneider Electric 22-Material BOM

```
Read Excel → 22 materials (10 metals, 6 plastics, 6 electronics), no quantities

Build 22 queries (combine Name + sub-category + additive columns)

batch_search(HiQLCD, cut_off):   268ms → 18 matched, 4 uncertain
batch_search(Ecoinvent, cut_off): 165ms → 22 matched (all found)

Review HiQLCD uncertain:
  - Copper (黄铜/青铜): database gap → use Ecoinvent values
  - PBT+GF30: no dataset → proxy with PET resin, note substitution
  - PC+GF30: got PA+GF instead → proxy, note substitution

Retry Silver (both DBs got wrong result):
  → "silver mine production metal" → found in Ecoinvent

lookup_lca_datasets for all keys → get URLs

export_results.py → output.xlsx (Summary + Results + Gaps + Methodology)
present_files → done

Total: ~30 seconds, 4 tool calls, 1 retry
```

---

## File Formats

### bom.json (for large BOMs with progress tracking)

```json
{
  "file": "Key material list.xlsx",
  "total_materials": 22,
  "has_quantities": false,
  "materials": [
    {"name": "Stainless steel", "category": "ferrous"},
    {"name": "PA6+GF30", "category": "plastics", "quantity": 0.5, "unit": "kg"}
  ]
}
```

### Batch JSON (for progress.py merge)

```json
[
  {"name": "Stainless steel", "database": "HiQLCD", "dataset_name": "...",
   "region": "CN", "gwp": 5.90, "system_model": "cut_off", "is_proxy": false, "link": "..."}
]
```

## Scripts

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json <db1,db2>
python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-*.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

## Dependencies

Python 3.9+, `pandas`, `openpyxl`

## Reference

- [references/search-guide.md](references/search-guide.md) — query construction, tools, proxy strategies
- [references/categories.md](references/categories.md) — material categories, unit conversions, cut-off guidance
