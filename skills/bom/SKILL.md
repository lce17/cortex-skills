---
name: bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Pipeline

```
grep catalog → lookup GWP → progress.json → Excel → present_files
↑____________matching stage____________↑   ↑___rendering stage___↑
 no MCP except lookup                       progress.json is sole input
 only code: fill matches (~30 lines)        free to customize format
```

Triage first — energy, transport, services, capital goods (CNY), activity data (headcount, area) skip the catalog entirely; use standard emission factors.

## Step 1 — Grep catalog

```bash
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv   > /tmp/hiqlcd.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > /tmp/ecoinvent.tsv

# One bash block, all materials at once
echo "=== Steel ===" && grep -i "steel billet\|钢坯" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
echo "=== NaOH ===" && grep -i "sodium hydroxide\|氢氧化钠\|NaOH" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
# ...all remaining materials in the same block
```

Catalog columns: `source | dataset_name_en | dataset_name_zh | flow_en | flow_zh | unit | location | dataset_key | dataset_uuid`

Deduplicated by `dataset_uuid`, CN preferred. For regional variants grep found but you need another region:
```
search_lca_datasets(query="", dataset_uuid="<uuid>", enable_deduplication=false)
```

## Step 2 — Lookup GWP

Collect all matched `dataset_key` values, ONE call:
```
lookup_lca_datasets(dataset_keys="key1,key2,key3,...")
```

**This is the only MCP call needed for most BOMs.**

## Step 3 — Build progress.json

```bash
# 1. Init scaffold
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent progress.json

# 2. Write matches.json from grep + lookup results (flat array):
#    [{"name":"NaOH", "database":"HiQLCD", "dataset_name":"...", "unit":"kg", "region":"CN", "gwp":1.02, "system_model":"cut_off", "link":"https://lab.hiq.earth/..."}, ...]
# Fields: name, database, dataset_name, unit (from catalog), region, gwp (from lookup), system_model, link (dataset URL)
# (write this file with a short python/bash script)

# 3. Fill progress.json from matches
python ${CLAUDE_SKILL_DIR}/scripts/progress.py fill progress.json matches.json

# 4. QA
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

## Step 4 — Excel

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

`export_results.py` produces 4 sheets (Summary, Results, Gaps, Methodology) with formatting, colors, and hyperlinks. It already renders `alternatives` and `components`/`is_weighted` in the Notes column.

**Always try `export_results.py` first.** Only write custom Excel code if the script fails or the user explicitly asks for a different format. Custom code should read `progress.json` — no MCP calls, no matching logic in the rendering stage.

Then `present_files`. Use `TodoWrite` throughout.

## Step 5 — Fallback if grep misses

Only if zero grep results in both catalogs:
```
search_lca_datasets(
  query="...", entity_terms="...",
  sources="HiQLCD:1.4.0|Ecoinvent:3.12.0",
  system_model="cut_off"
)
```

---

## Rules

- **system_model = cut_off, always.** EN_15804 and APOS results must be rejected.
- **Matching stage writes progress.json. Rendering stage writes Excel. Never mix.**
- **One bash block for all greps.** Don't split into multiple rounds.
- **Check `flow` field.** BM25 score ≠ semantic match.

---

## Database quirks (empirical — not inferrable from domain knowledge)

**HiQLCD:**
- `"stainless steel production"` → returns pressure gauges. Use `"钢坯 304"` or `"steel billet"`.
- `"copper production"` → returns scrap recycling (GWP 0.34). Use `"阴极铜"` for primary (GWP 6.26).
- `"铝锭 原生"` (Chinese) → returns recycled aluminium. Use English `"Aluminum unwrought primary"` (GWP 13.54).
- GF plastics: PA6 / PA66 / PBT / PC all resolve to the **same generic** glass-fibre entry — cannot differentiate.
- `"电容"` → 铝电解电容器. For film capacitor grep `"薄膜电容器"`.
- Some datasets are EN_15804 model — verify before using.
- **Confirmed gaps** (zero results, both libraries): brass, bronze, cupronickel, silver metal (only photovoltaic paste exists), PBT, UP.
- **Limited** (<3 entries): PC (`"polycarbonate"`), Zamak (use `"zinc alloy"`, ~16 entries).

**Ecoinvent:**
- `"silver production"` → compounds/paste. Use `"market for silver"` (flow = silver, GWP ~437).
- `"market for aluminium"` → cast alloy (GWP 22). Use `"aluminium production primary ingot"` (GWP 7.5).
- PET location=CH, GWP=0.38 → recycled. Use `"bottle grade"` for virgin (~3.5).
- PA66+GF30: use `"nylon 6-6 glass-filled"`, not `"polyamide 66"`.
- PBT: doesn't exist. Proxy with PET (±15%).
- PWB: unit is **m²**, not kg — flag before matching.

---

## progress.json schema

`category`: `ferrous` | `non_ferrous` | `plastics` | `chemicals` | `electronics` | `other`

`status`: `matched` | `proxy` | `unmatched` | `pending`

**Direct match:**
```json
{
  "name": "Sodium hydroxide",
  "category": "chemicals",
  "status": "matched",
  "notes": "",
  "matches": {
    "HiQLCD":    {"dataset_name": "...", "unit": "kg", "region": "CN",  "gwp": 1.02, "system_model": "cut_off", "link": "..."},
    "Ecoinvent": {"dataset_name": "...", "unit": "kg", "region": "RER", "gwp": 1.54, "system_model": "cut_off", "link": "..."}
  }
}
```

**Multiple candidates** — when several datasets are plausible, put the recommended one at top level and list the rest in `alternatives`:
```json
{
  "name": "Copper",
  "category": "non_ferrous",
  "status": "matched",
  "notes": "Primary: primary smelting. Alt: secondary smelting (recycled).",
  "matches": {
    "HiQLCD": {
      "dataset_name": "Copper, cathode", "unit": "kg", "region": "CN", "gwp": 6.26,
      "system_model": "cut_off", "link": "...",
      "alternatives": [
        {"dataset_name": "Copper, secondary smelting", "unit": "kg", "gwp": 0.34, "region": "CN", "note": "recycled — use if scrap input"}
      ]
    }
  }
}
```

**Weighted average** (e.g. Brass = Cu×65% + Zn×35%):
```json
{
  "name": "Brass",
  "category": "non_ferrous",
  "status": "proxy",
  "notes": "Weighted: Cu 65% + Zn 35%, bias high (~+5%)",
  "matches": {
    "HiQLCD": {
      "dataset_name": "Brass (Cu×0.65 + Zn×0.35)",
      "gwp": 4.23,
      "is_weighted": true,
      "components": [
        {"dataset_name": "Copper, cathode", "dataset_key": "...", "gwp": 6.26, "weight": 0.65},
        {"dataset_name": "Zinc ingot",      "dataset_key": "...", "gwp": 0.87, "weight": 0.35}
      ]
    }
  }
}
```

`gwp` is the pre-computed weighted result. Both `alternatives` and `components` are rendered automatically in the Excel Notes column.

## References
- [references/search-guide.md](references/search-guide.md) — proxy/weighted guidance, DB notes
- [references/categories.md](references/categories.md) — category values, unit conversions
