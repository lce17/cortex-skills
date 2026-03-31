# BOM Batch Search Guide

## How LCA database search works

LCA databases index by **process activity**, not product name. Searching is translating what the BOM says ("Q235 carbon steel plate") into what the database has ("steel production, converter, unalloyed").

Each dataset has `name` (process activity) and `ref_product` (reference product). Judge matches by ref_product, not name.

## Search tools

**`batch_search_lca_datasets`** (preferred for BOM): one call, multiple materials, server-side parallel. Accepts JSON array of `{name, query, entity_terms}`. Returns top N candidates per material directly in context. Use for initial matching rounds.

**`search_lca_datasets`**: single-material search. Use for retries and edge cases where you need to adjust parameters per material.

**`lookup_lca_datasets`**: batch fetch detail links by dataset key. Call after search to get URLs for the final Excel.

## Query construction

1. **query in English**, close to database naming style: `"steel production, converter, unalloyed"`, `"polyethylene production, granulate"`
2. **entity_terms are critical** — put bilingual synonyms (Chinese name, English name, abbreviation, chemical name, trade name) to maximize recall
3. **location_codes are preference, not filter** — `CN*` boosts Chinese data but doesn't exclude global results
4. **One search per material is the goal** — construct good queries to avoid multiple retries

## Retry strategies — LCA professional thinking

When initial search (matching database naming) fails, apply LCA domain reasoning to find the best alternative. These strategies are ordered by preference — use the highest-level match available.

### Precursor / upstream (前驱体)
BOM says a **processed product**; database has its **raw material**. Raw material production dominates total GWP.
- Copper tube → **cathode copper** (forming <5% of GWP)
- Steel plate → **steel billet** (rolling <3%)
- Aluminium profile → **aluminium ingot** (extrusion <2%)
- Nylon fabric → **polyamide granulate**

### Process-similar substitute (工艺相似)
Database lacks the exact material but has one with **similar chemistry and energy intensity**.
- PBT → **PET** — both condensation polyesters, GWP ±15% (实测: PBT 在两个数据库都不存在，PET 是最佳 proxy)
- ABS → **HIPS** — both styrenic polymers
- PC+GF30 → **polycarbonate (unfilled)** + note "GF30 adds ~15% to GWP"

### Component weight-average (主材料加权)
For alloys with no direct dataset, calculate from pure components:
- Brass ≈ Cu(6.67)×65% + Zn(4.08)×35% = 5.75 → 实测 vs Ecoinvent 5.67, 误差 1.4% ✅
- Cupronickel ≈ Cu×75% + Ni×25%
- Bimetal ≈ Cu×50% + Steel×50%
- GF30 composite ≈ base resin×70% + glass fibre×30%

### Category proxy (类别替代)
Last resort — use generic representative from same category. Only acceptable for <1% contribution items.
- Unknown plastic → HDPE
- Unknown metal → steel, low-alloyed

**Always document:** which strategy was used, bias direction, percentage of total impact affected.

## Query construction — bilingual entity_terms

`query` matches database naming conventions (English for EI, Chinese for HiQLCD); `entity_terms` adds bilingual synonyms boosted on `search_text`:

```json
{"query": "market for brass", "entity_terms": "黄铜, brass, copper zinc alloy, H62"}
{"query": "阴极铜 电解", "entity_terms": "cathode copper, 电解铜, electrolytic copper"}
```

## Database aliases

HaiKe / HiQ / 海科 → HiQLCD | EI → Ecoinvent | CM → CarbonMinds | 天工 → TianGong | EF → Environmental Footprints

## Result display

Present matched datasets in a table:

| Column | Content |
|--------|---------|
| Name | Hyperlinked (from lookup_details) |
| Region | Location code |
| Unit | Functional unit |
| GWP100 | From tool response; show "—" if empty; "Licensed" if restricted |
| Source | Database name + version |
