---
name: bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Tools

| Tool | When |
|------|------|
| `lookup_lca_datasets` | Get GWP + detail links for dataset_keys found via grep |
| `search_lca_datasets` | ONLY when catalog grep finds zero results for a material |
| `progress.py` | Build progress.json from matched data |
| `export_results.py` | Generate Excel — **always use this, never write your own** |

## Workflow

```
Read → Triage → Grep catalog → Lookup GWP → Build progress.json → export_results.py → present_files
```

**Prefer `export_results.py` for Excel.** It handles 4 sheets, formatting, colors. If the user needs a custom format, write a short script that calls the existing functions or does incremental modifications — don't rewrite 300 lines of openpyxl from scratch.

### 1. Read & Triage

Read with pandas. **Not everything needs database search:**

| Grep catalog for these | Skip these (standard factors) |
|---|---|
| Raw materials, chemicals, fillers, packaging | Energy (coal, gas, electricity) |
| Waste treatment processes | Transport (tkm) |
| | Services, capital goods (CNY) |
| | Activity data (headcount, area) |

### 2. Grep local catalog

Download once, grep locally. **No MCP needed for matching.**

```bash
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv > /tmp/hiqlcd.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > /tmp/ecoinvent.tsv

# Grep — try English name, Chinese name, chemical formula, abbreviation
grep -i "sodium hydroxide\|氢氧化钠\|NaOH" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

Catalog columns: `source | dataset_name_en | dataset_name_zh | flow_en | flow_zh | unit | location | dataset_key | dataset_uuid`

Catalog is deduplicated by dataset_uuid, CN data preferred. To explore regional variants, use dataset_uuid via MCP:
```
search_lca_datasets(query="", dataset_uuid="<uuid>", enable_deduplication=false)
```

### 3. Lookup GWP

Collect all matched `dataset_key` values, then ONE lookup call:

```
lookup_lca_datasets(dataset_keys="key1,key2,key3,...")
```

Returns GWP, detail links, metadata. **This is the only MCP call needed for most BOMs.**

### 4. Build progress.json → Export

Write progress.json (see format below), then:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Then `present_files` to deliver. Use `TodoWrite` throughout.

### 5. Only if grep misses

If a material has zero grep results in both catalogs, THEN use MCP search:

```
search_lca_datasets(query="...", sources="Ecoinvent:3.12.0", entity_terms="...")
```

This is the **fallback**, not the default path.

---

## Rules

- **system_model = cut_off, no exceptions.**
- **Grep catalog first, MCP search only as fallback.**
- **Prefer export_results.py for Excel.** Custom scripts OK but keep them short — don't rewrite the full export from scratch.
- **Check `flow` field, not score.** BM25 score ≠ semantic correctness.

## Database quirks (from real testing)

**HiQLCD:**
- "stainless steel production" → returns **pressure gauges**. Grep "钢坯 304" or "steel billet".
- "copper production" → returns **scrap recycling** (GWP 0.34). Grep "阴极铜" (GWP 6.26).
- "铝锭 原生" → returns **recycled aluminium**. Grep English "Aluminum unwrought primary" (GWP 13.54).
- GF plastics: PA6/PA66/PBT/PC all return **same generic** entry — cannot differentiate.
- Confirmed gaps: brass, bronze, cupronickel, silver metal, zamak, PBT, PC, UP.
- Some datasets are **EN_15804** model. Verify system_model.
- Capacitors: "电容" returns **铝电解电容器**. If BOM says "Film Capacitor", grep "薄膜电容器".

**Ecoinvent:**
- "silver production" → returns **compounds**. Grep "market for silver" (flow=silver).
- "market for aluminium" → returns **cast alloy** (GWP 22). Grep "aluminium production primary ingot".
- PET CH GWP=0.38 is **recycled**. Grep "bottle grade" for virgin.
- PA66+GF30: grep "nylon 6-6 glass-filled" (not "polyamide 66").
- PBT: **doesn't exist**. Proxy with PET (±15%).
- PWB: unit is **per m²**, not per kg.

## File Formats

### progress.json (for export_results.py)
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
      "notes": "Both DBs matched",
      "matches": {
        "HiQLCD": {"dataset_name": "...", "region": "CN", "gwp": 1.02, "system_model": "cut_off", "link": "..."},
        "Ecoinvent": {"dataset_name": "...", "region": "RER", "gwp": 1.54, "system_model": "cut_off", "link": "..."}
      }
    }
  ]
}
```

## Scripts
```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

## Reference
- [references/search-guide.md](references/search-guide.md) — proxy methods, DB notes
- [references/categories.md](references/categories.md) — unit conversions
