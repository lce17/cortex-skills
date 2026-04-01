# Search & Proxy Guide

## MCP tools (fallback only)

**`lookup_lca_datasets`** — primary MCP call. Pass all matched `dataset_key` values at once.

**`search_lca_datasets`** — single-material fallback when grep returns zero. Always include `system_model="cut_off"`.

**`batch_search_lca_datasets`** — last resort when multiple materials all fail grep and single search. Avoid unless necessary.

## Grep tips

- Ecoinvent: try `"market for X"` before `"X production"`.
- HiQLCD: Chinese terms often match more entries than English.
- One grep call, all terms: `grep -i "term1\|term2\|formula"`.

## No direct match

Use a proxy or weighted average. Document in the `notes` field: which strategy, bias direction, estimated error %.

For weighted matches, set `is_weighted: true` and include a `components` array (see progress.json schema in SKILL.md).

## DB-specific notes

### HiQLCD
- Strong CN manufacturing data: metals, common plastics, electronics.
- Chinese queries score higher (BM25 indexed on zh_CN).
- **Confirmed gaps**: brass, bronze, cupronickel, silver metal, PBT, UP.
- **Limited** (< 3 entries): PC, Zamak (use `"zinc alloy"`).

### Ecoinvent
- `"market for X"` includes transport/logistics — preferred for Scope 3.
- `"X production"` is single-process — use for specific production routes.

## DB aliases
HaiKe / HiQ / 海科 → HiQLCD | EI → Ecoinvent | CM → CarbonMinds | 天工 → TianGong | EF → Environmental Footprints
