# LCA Database Search Guide

## How LCA databases work

LCA databases index by **process activity**, not product name. The dataset name describes the production process; the `flow` (reference product) is what you actually match against.

Each dataset has: `dataset_name` (process), `flow_name` (product), `source`, `version`, `system_model`, `gwp100`, `unit`, `location_code`.

## Search tools

**`batch_search_lca_datasets`** — one call, multiple materials, server-side parallel. Returns top N candidates per material. Use for initial matching.

**`search_lca_datasets`** — single material. Use for retries with adjusted queries.

**`lookup_lca_datasets`** — batch fetch detail links by dataset key. Call after matching to get URLs for Excel.

## Query construction principles

1. **Think: what IS this material?** → translate to database naming. You have the domain knowledge — use it.
2. **Ecoinvent: try "market for X" first** — covers most standard materials. Fall back to "X production" for specific routes.
3. **HiQLCD: Chinese queries score ~2x higher** — use Chinese chemical/material names as query.
4. **entity_terms: bilingual** — query matches DB naming, entity_terms adds Chinese + English + abbreviation + chemical formula.
5. **One batch per database** — don't mix sources in a single batch_search call.

## Retry strategies — LCA professional thinking

When initial search fails, apply domain reasoning. Ordered by preference:

### Precursor / upstream (前驱体)
BOM says processed product; database has raw material. Raw material dominates GWP.
- Copper tube → cathode copper (forming <5% of GWP)
- Steel plate → steel billet (rolling <3%)
- Nylon fabric → polyamide granulate

### Process-similar substitute (工艺相似)
Database lacks exact material; use one with similar chemistry and energy intensity.
- PBT → PET (both condensation polyesters, ±15%)
- ABS → HIPS (both styrenic polymers)

### Component weight-average (主材料加权)
For alloys/composites with no direct dataset:
- Brass ≈ Cu×65% + Zn×35% (tested: 1.4% error vs Ecoinvent)
- GF30 composite ≈ base resin×70% + glass fibre×30%

### Category proxy (类别替代)
Last resort, only for <1% contribution items.

**Always document:** which strategy, bias direction, % of total impact.

## Database-specific notes

### Ecoinvent
- "market for X" includes transport/logistics — more representative for Scope 3
- "X production" is single process — use when you need specific production route
- Has broad coverage: alloys, specialty chemicals, paper industry materials
- `source_version` field enables version-specific filtering (e.g., "Ecoinvent:3.12.0")

### HiQLCD
- Strong for Chinese manufacturing data (metals, common plastics, electronics)
- `dataset_name.zh_CN` indexed — Chinese queries get higher BM25 scores
- Gaps: many alloys (brass, bronze), some specialty polymers (PBT, PC, UP), silver metal
- GF plastics: only one generic entry, cannot differentiate PA6/PA66

## Database aliases

HaiKe / HiQ / 海科 → HiQLCD | EI → Ecoinvent | CM → CarbonMinds | 天工 → TianGong | EF → Environmental Footprints
