# BOM Batch Search Guide

## How LCA database search works

LCA databases index by **process activity**, not product name. Searching is translating what the BOM says ("Q235 carbon steel plate") into what the database has ("steel production, converter, unalloyed").

Each dataset has `name` (process activity) and `ref_product` (reference product). Judge matches by ref_product, not name.

## Search tools

**`batch_search_lca_datasets`** (preferred for BOM): one call, multiple materials, server-side parallel. Accepts JSON array of `{name, query, entity_terms}`. Returns compact summary to context + full results to `output_file`. Use this for initial matching rounds.

**`search_lca_datasets`**: single-material search. Use for retries and edge cases where you need to adjust parameters per material.

**`lookup_lca_datasets`**: batch fetch detail links by dataset key. Call after search to get URLs for the final Excel.

## Query construction

1. **query in English**, close to database naming style: `"steel production, converter, unalloyed"`, `"polyethylene production, granulate"`
2. **entity_terms are critical** — put bilingual synonyms (Chinese name, English name, abbreviation, chemical name, trade name) to maximize recall
3. **location_codes are preference, not filter** — `CN*` boosts Chinese data but doesn't exclude global results
4. **One search per material is the goal** — construct good queries to avoid multiple retries

## When first search fails

Think about what the material fundamentally is:

- What raw material? → Search upstream (copper tube → cathode copper)
- What category? → Search broader (AKD sizing agent → oleochemical)
- Closest process? → Use proxy (medium-pressure steam → low-pressure steam)
- How significant? → <1% contribution items can use generic proxies

Proxies are standard LCA practice. Document the proxy relationship and bias direction.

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
