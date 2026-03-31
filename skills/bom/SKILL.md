---
name: bom
description: 'Handles BOM-to-LCA workflows — cleaning material lists, matching to LCA databases, and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM → LCA Matching

## Quick Reference

| Scenario | Path |
|----------|------|
| Clean BOM, just match | Read → build queries → batch_search → export |
| Messy BOM, needs cleanup | Read → cleanup (AskUserQuestion) → match → export |
| Resume interrupted session | Read `progress.json` → continue matching |

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Initial matching — all materials in one call per database |
| `search_lca_datasets` | Retries — single material with adjusted params |
| `lookup_lca_datasets` | After matching — get detail links for Excel hyperlinks |
| `progress.py init/merge/stats/qa` | State tracking across context compressions |
| `export_results.py` | Final Excel output (4 sheets) |
| `present_files` | Deliver Excel to user in chat |
| `TodoWrite` | Track progress for user visibility |

---

## How to Build Queries (the hard part)

The core challenge is translating BOM rows into LCA database search terms. This is where most matching failures happen — not in the search itself, but in the query.

### Combine all columns into one search concept

BOMs often spread material info across multiple columns. Combine them:

```
| Name | Sub-category | Additive |  → Search concept
| PA6  |              | GF 30    |  → "glass fibre reinforced PA6"
| Copper | 铜合金     | 白铜     |  → "copper-nickel alloy production"
| Steel | 碳素钢      |          |  → "steel production, converter, unalloyed"
```

Don't search each column separately. "PA6" alone returns unfilled PA6; you need "glass fibre reinforced PA6" to get the right dataset.

### Category-specific query patterns

**Metals** — process route is critical:
- "Stainless steel" → query: `"steel production, chromium steel 18/8"`, entity_terms: `"不锈钢, 304, stainless"`
- "Steel (碳素钢)" → query: `"steel production, converter, unalloyed"`, entity_terms: `"碳素钢, carbon steel, Q235"`
- "Aluminium" → query: `"aluminium production, primary"` (ask if recycled)
- "Copper (纯铜)" → query: `"copper production, primary"`, entity_terms: `"纯铜, cathode copper"`

**Plastics** — always check for reinforcement:
- "PA6 + GF30" → query: `"glass fibre reinforced PA6"`, entity_terms: `"PA6, nylon 6, GF30, 聚酰胺6"`
- "PET" (no additive) → query: `"polyethylene terephthalate production, granulate"`
- "UP" → query: `"unsaturated polyester resin production"`, entity_terms: `"UP, 不饱和聚酯"`

**Electronics** — search the component, not the raw material:
- "Printed Wiring Board" → query: `"printed wiring board production"`, entity_terms: `"PWB, PCB, 印刷电路板"`
- "Integrated circuits" → query: `"integrated circuit production"`, entity_terms: `"IC, 集成电路, chip"`
- "Cables" → may need clarification (power cable vs data cable vs copper wire)

### Build the batch_search queries array

After understanding the table, construct the full array:

```json
[
  {"name": "Stainless steel", "query": "steel production, chromium steel 18/8", "entity_terms": "不锈钢, 304, stainless"},
  {"name": "Steel (碳素钢)", "query": "steel production, converter, unalloyed", "entity_terms": "碳素钢, carbon steel"},
  {"name": "PA6+GF30", "query": "glass fibre reinforced PA6", "entity_terms": "PA6, nylon 6, GF30"},
  ...
]
```

The `name` field should be descriptive enough to uniquely identify each row in the original BOM. If the BOM has "Copper" in 4 rows with different sub-categories, use "Copper (纯铜)", "Copper (白铜)", etc.

For more query patterns see [references/search-guide.md](references/search-guide.md). For material-specific GWP ranges and region sensitivity see [references/categories.md](references/categories.md).

---

## Workflow

Use `TodoWrite` to track progress. Adapt to the data — skip steps that aren't needed.

### 1. Read & understand

Read the file once with pandas. Identify: how many materials, what columns exist, are there quantities, any issues (duplicates, generic names, typos). If the data is clean and the user already specified databases, go straight to matching.

If anything is unclear or ambiguous, batch questions into one `AskUserQuestion`.

### 2. Match

```bash
# One call per database, all materials in parallel
batch_search_lca_datasets(queries=<JSON array>, sources="HiQLCD", location_codes="CN*")
batch_search_lca_datasets(queries=<JSON array>, sources="Ecoinvent")
```

Evaluate candidates in context. Pick best match per material. Call `lookup_lca_datasets` for detail links. Write results to local batch JSON, then:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent
python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-hiqlcd.json batch-ecoinvent.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py stats progress.json
```

### 3. Retry unmatched (loop)

```
┌→ Check stats: any unmatched?
│   ↓ yes
│  Diagnose each: WHY didn't it match?
│   ├─ Query too specific → broaden (drop modifiers, use parent category)
│   ├─ Wrong language → add bilingual entity_terms
│   ├─ Wrong concept → rethink: what IS this material fundamentally?
│   ├─ Niche material → search upstream raw material instead
│   └─ Database gap → try other database, or mark as proxy candidate
│   ↓
│  Retry with search_lca_datasets (adjusted params per material)
│   ↓
└── repeat until a round yields zero new matches
    ↓
   remaining → AskUserQuestion with proxy suggestions
```

**Diagnosis examples:**
- "UP" not found → it's "unsaturated polyester resin" — abbreviation too short, retry with full name
- "Cables" not found → too generic — what kind? Ask user, or try "copper cable" / "power cable"
- "Bimetal strip" not found → no direct dataset in any database — proxy with the dominant metal (usually copper-nickel), note the substitution
- "Zamak" not found → search "zinc die casting" or "zinc alloy" instead of trade name

**When to stop:** If a retry round finds zero new matches, stop retrying. Present unmatched materials to the user via `AskUserQuestion` with specific proxy suggestions — don't just say "not found."

### 4. QA → Export → Deliver

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json    # fix issues until pass
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Use `present_files` to deliver the Excel.

---

## Gotchas

- **"Stainless steel" is not one material.** 304 (18/8) and 430 (ferritic) differ. Default to 304 but note assumption.
- **Chinese steel is mostly BF-BOF (~90%).** Default to blast furnace unless BOM specifies EAF.
- **"Copper" in electronics ≠ cathode copper.** Search for the component (e.g., "printed wiring board").
- **GWP = 0 or missing ≠ matched.** Licensed databases may hide GWP. Mark as "Licensed."
- **Don't mix system models.** Cut-off + consequential = meaningless comparison.
- **Zamak = zinc-aluminum alloy.** Search `"zinc die casting"`.
- **Bimetal strip** has no direct dataset. Proxy with copper-nickel alloy or ask user.
- **location_codes is preference, not filter.** `CN*` boosts Chinese data but doesn't exclude GLO.
- **"Sliver" → "Silver"** — BOM typos are common. Fix silently but note in output.

---

## Example: Schneider Electric Key Material List

Input: 22 materials (10 metals, 6 plastics, 6 electronics), no quantities, compare HiQLCD vs Ecoinvent.

```
1. Read file → 22 materials, 3 categories, no quantities, no issues
   (clean data — skip cleanup, go straight to matching)

2. Build queries:
   - Metals: combine Name + sub-category ("Copper" + "白铜" → cupronickel query)
   - Plastics: combine Name + additive ("PA6" + "GF30" → glass fibre reinforced query)
   - Electronics: search as components ("PWB", "IC", "Capacitors")

3. batch_search × 2 (HiQLCD + Ecoinvent) → 44 searches in 2 API calls
   → HiQLCD: 18/22 found, Ecoinvent: 20/22 found

4. Retry 4 unmatched:
   - "Bimetal 双金属材料" → no dataset → proxy: copper-nickel alloy
   - "UP (unsaturated polyester)" → try "polyester resin" → found
   - AskUserQuestion: "Bimetal: use copper-nickel alloy as proxy?"

5. qa → PASS → export_results.py → present_files
```

---

## File Formats

### bom.json

```json
{
  "file": "Key material list.xlsx",
  "total_materials": 22,
  "has_quantities": false,
  "categories": {"ferrous": 10, "plastics": 6, "electronics": 6},
  "materials": [
    {"name": "Stainless steel", "category": "ferrous"},
    {"name": "PA6+GF30", "category": "plastics", "quantity": 0.5, "unit": "kg"}
  ]
}
```

### Batch JSON (for merge)

```json
[
  {"name": "Stainless steel", "database": "HiQLCD", "dataset_name": "...",
   "region": "CN", "gwp": 4.8, "system_model": "cut-off", "is_proxy": false, "link": "..."}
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

- [references/search-guide.md](references/search-guide.md) — query construction, synonym expansion, proxy strategies
- [references/categories.md](references/categories.md) — material categories, unit conversions, cut-off guidance
