---
name: bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Tools

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Batch match — pass name/query/entity_terms, tool builds DSL server-side |
| `search_lca_datasets` | Single-material search or retry |
| `lookup_lca_datasets` | After matching — get detail links for Excel |
| `progress.py` | Track state across large BOMs |
| `export_results.py` | Generate Excel (4 sheets) |

## Workflow

```
Read → Triage → batch_search → Write JSON → Read JSON → Evaluate → Retry → Export
```

### 1. Read & Triage

Read with pandas. **Classify before searching** — not everything needs a database lookup:

| Needs batch_search | Doesn't need batch_search |
|---|---|
| Raw materials, chemicals, fillers, packaging | Energy (standard emission factors) |
| Waste treatment processes | Transport (mode × distance) |
| | Services, capital goods (spend-based) |
| | Activity data (headcount, area, nights) |

### 2. Search — local catalog first, then MCP for details

**Step A: Download catalog once, then grep locally** (instant after first fetch)

LCA dataset catalogs are served at `https://lab.hiq.earth/deck/catalogs/`. Each file is one source + version + model combo. Columns: source, dataset_name_en, dataset_name_zh, flow_en, flow_zh, unit, location, dataset_key.

```bash
# Download once per session (or reuse if already cached)
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv > hiqlcd_catalog.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > ecoinvent_catalog.tsv

# Grep locally — milliseconds
grep -i "brass\|黄铜" ecoinvent_catalog.tsv
grep -i "sodium hydroxide\|氢氧化钠" hiqlcd_catalog.tsv
```

Available catalogs listed at: `https://lab.hiq.earth/deck/catalogs/index.txt`

Try multiple terms per material (English name, Chinese name, chemical formula, abbreviation).

Catalog deduplicates by `dataset_uuid`, keeping CN data first (CN > CN-province > GLO > RoW). If you need other regional variants, use `dataset_uuid` from the catalog to search via MCP:
```
search_lca_datasets(query="", dataset_uuid="<uuid from catalog>", enable_deduplication=false)
```

**Step B: Lookup GWP and details** (only for matched keys)

```
lookup_lca_datasets(dataset_keys="key1,key2,key3")
```

This gets GWP values, detail links, and full metadata — only for the datasets you actually matched. Much faster than batch_search for the whole list.

**Step C: If local catalog misses** — fall back to `batch_search_lca_datasets` or `search_lca_datasets` for fuzzy matching via MCP.

```
batch_search_lca_datasets(
  queries='[{"name":"...", "query":"...", "entity_terms":"..."}]',
  sources="HiQLCD:1.4.0",
  system_model="cut_off"
)
↓
Write result → batch_hiqlcd.json     ← IMMEDIATELY, before doing anything else
```

### 3. Evaluate

Read the saved JSON. For each material, check:
1. Does `flow` describe the **same material**? (not just keyword overlap)
2. Is `gwp` plausible?
3. Is `unit` correct? (usually kg)

### 4. Retry

Wrong match → change query, try synonyms, switch DB. Both DBs fail → proxy (upstream material, similar process, component weight-average). No proxy → mark gap, ask user.

### 5. Export

```bash
# Optional: structured progress tracking for large BOMs
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent
python ${CLAUDE_SKILL_DIR}/scripts/progress.py merge progress.json batch-*.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json

# Generate Excel
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Then `present_files` to deliver. Use `TodoWrite` throughout so the user sees progress.

---

## Rules

- **system_model = cut_off, no exceptions.** If a dataset is EN_15804 or APOS, find a cut_off alternative or mark as gap.
- **Always save batch_search results to file before evaluating.**
- **Check `flow` field, not score.** BM25 score ≠ semantic correctness.

## Database quirks (from real testing — you won't know these without running)

These are NOT domain knowledge — they're database-specific traps discovered through empirical testing on real BOM data.

**HiQLCD:**
- "stainless steel production" → returns **pressure gauges**, not raw material. Use "钢坯 304" or "steel billet 304".
- "copper production" → returns **scrap recycling** (GWP 0.34). Use "阴极铜" for primary copper (GWP 6.26).
- "铝锭 原生" (Chinese) → returns **recycled aluminium** (GWP 2.47). Use English "Aluminum unwrought primary" (GWP 13.54). Not all HiQLCD materials work better in Chinese.
- GF plastics: PA6, PA66, PBT, PC all return the **same generic** "玻璃纤维增强塑料,注塑成型,聚酰胺" — cannot differentiate.
- Confirmed gaps: brass, bronze, cupronickel, silver metal, zamak, PBT, PC, UP.
- Some datasets are **EN_15804** model (e.g., cables). Verify system_model in results.
- Capacitors: "电容" returns **铝电解电容器** (16.59). If BOM says "Film Capacitor", search "薄膜电容器" (6.18).

**Ecoinvent:**
- "silver production" → returns **silver paste/compounds**. Use "market for silver" (flow=silver, GWP 474.94).
- "market for aluminium" → returns **cast alloy** (GWP 22). Use "aluminium production primary ingot" (GWP 7.53).
- PET: CH location GWP=0.38 is **recycled**. Specify "bottle grade" for virgin PET (GWP ~3.45).
- PA66+GF30: "polyamide 66 glass fibre" returns **generic PA-GF** (8.91). Use "nylon 6-6 glass-filled" for PA66-specific (7.19). Ecoinvent uses "nylon 6-6" naming.
- PBT: **doesn't exist** in either database. Proxy with PET (±15%).
- PWB: unit is **per m²**, not per kg. Flag the mismatch.

## File Formats

### progress.json (for scripts)
```json
{
  "file": "inventory.xlsx",
  "total_materials": 50,
  "databases": ["HiQLCD", "Ecoinvent"],
  "system_model": "cut_off",
  "materials": [
    {
      "name": "Sodium hydroxide",
      "category": "chemical",
      "status": "matched",
      "matches": {
        "Ecoinvent": {"dataset_name": "...", "region": "GLO", "gwp": 1.54, "system_model": "cut_off", "link": "..."}
      }
    }
  ]
}
```

## Reference

- [references/search-guide.md](references/search-guide.md) — DB-specific notes, proxy methods
- [references/categories.md](references/categories.md) — unit conversions
