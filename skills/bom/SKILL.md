---
name: bom
description: 'Handles BOM/inventory-to-LCA workflows — matching material lists to LCA databases and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Tools

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Batch matching — all materials in one call per DB |
| `search_lca_datasets` | Retry — single material with adjusted query |
| `lookup_lca_datasets` | After matching — get detail links for Excel |
| `progress.py` | Large BOMs / multi-session — state that survives context compression |
| `export_results.py` | Final Excel (4 sheets: Summary, Results, Gaps, Methodology) |

## Workflow

```
Read → Triage → Build queries → Search → Save file → Evaluate → Retry → Export
  │       │                        │          │                     │
  │       │ not everything          │ "market  │ context             │ change
  │       │ needs DB search         │ for X"   │ compresses,         │ query or
  │       │                        │ pattern   │ files don't         │ switch DB
  pandas   classify items           batch_search  Write JSON          loop
```

---

## Step 1: Read & Triage

Read with pandas. **Not every item needs LCA database search.** Classify first:

| Category | Action | Example |
|----------|--------|---------|
| **Materials** (raw materials, chemicals, fillers, packaging) | → batch_search | 烧碱 NaOH, 碳酸钙, PE膜 |
| **Energy** (fuel, electricity, steam) | → standard emission factors, no search needed | 外购电力, 天然气, 柴油 |
| **Transport** (freight, logistics) | → mode × distance factor, search "transport" datasets | 公路运输, 海运 |
| **Waste** (treatment, disposal) | → search treatment process datasets | 污泥填埋, 废油 |
| **Services / Capital** (spend-based, in CNY/USD) | → spend-based emission factor, no search | IT服务, 设备采购 |
| **Activity data** (headcount, area, nights) | → activity factor, no search | 员工通勤, 酒店住宿 |

A 162-item Scope 3 inventory may have only ~50 items that need database search. Don't waste batch_search on energy, transport modes, or spend-based items.

## Step 2: Build Queries

For each searchable item, think: **what IS this material?** → **what does the database call it?**

### The thinking chain

```
BOM says         → Material essence        → Database naming         → Query
"AKD施胶剂"      → alkyl ketene dimer       → Ecoinvent has it       → "market for alkylketene dimer sizing agent"
"304不锈钢板"     → chromium-nickel steel    → EI: "chromium steel"   → "steel production chromium steel 18/8"
"废纸OCC"        → sorted waste paper       → EI: "waste paper"      → "market for waste paper, sorted"
"碳酸钙"         → calcium carbonate        → standard chemical      → "market for calcium carbonate precipitated"
```

You already have domain knowledge for this. Don't need a lookup table — think about what the material fundamentally is, then translate to database naming conventions.

### Ecoinvent naming patterns

Ecoinvent follows two patterns. Try "market for" first:
- **"market for X"** — includes upstream + transport, more representative. Works for most standard materials.
- **"X production"** — single production process. Use when "market for" returns wrong result or when you need a specific production route.

### HiQLCD naming

HiQLCD indexes Chinese names in `dataset_name.zh_CN`. **Chinese queries score ~2x higher** than English.
- Use Chinese chemical/material names as query: "烧碱", "阴极铜", "聚对苯二甲酸乙二醇酯"
- Use English in entity_terms for cross-language recall

### entity_terms: bilingual synonyms

```json
{"name": "烧碱", "query": "market for sodium hydroxide without water in 50% solution", "entity_terms": "NaOH, 烧碱, caustic soda, 苛性钠"}
```

`query` matches database naming; `entity_terms` adds Chinese name + abbreviation + chemical formula to boost recall.

## Step 3: Search → Save → Evaluate → Retry

### Search and IMMEDIATELY save

```
batch_search_lca_datasets(queries='[...]', sources="Ecoinvent:3.12.0", system_model="cut_off")
  ↓
IMMEDIATELY Write result → batch_ecoinvent.json    ← CRITICAL: context compresses, files don't
  ↓
Read batch_ecoinvent.json → evaluate each material
```

### Evaluate: check `flow`, not just `score`

BM25 score is keyword similarity, not semantic correctness. **Always check the `flow` field:**

1. Does `flow` describe the **same material/product**? (not just similar keywords)
2. Is `gwp` in a **plausible range** for this type of material?
3. Is `unit` correct? (most materials should be per kg)

Common false positives to watch for:
- "silver" → silver paste/compounds (not silver metal)
- "copper" → scrap recycling (not primary production)
- "talc" → pitch despergents (wrong material entirely)
- "PE film" → steam (flow field mismatch)

### Retry decision tree

1. **Flow is wrong product** → change query terms. Think: what IS this material? Try synonyms, chemical names, trade names
2. **Same DB fails with different queries** → switch to other DB
3. **Both DBs fail** → apply LCA proxy strategies (see [references/search-guide.md](references/search-guide.md)):
   - Precursor: search upstream raw material (copper tube → cathode copper)
   - Process-similar: closest material with similar chemistry (PBT → PET, ±15%)
   - Component weight-average: alloy = weighted components (Brass ≈ Cu×65% + Zn×35%)
   - Category proxy: generic representative (<1% contribution items only)
4. **No reasonable proxy** → mark as gap, AskUserQuestion

## Step 4: Export

1. `lookup_lca_datasets` for all matched keys → get detail URLs
2. For large inventories, use `progress.py`:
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

## Gotchas (from real testing)

### System model
- **system_model = cut_off, no exceptions.** Never mix models. If a dataset is EN_15804 or APOS, mark it and find a cut_off alternative.

### Evaluation traps
- **Don't trust score** — BM25 high score ≠ correct match. Always check `flow` field.
- **"production" in HiQLCD matches products** — "stainless steel production" → pressure gauge. Use specific forms like "steel billet" for HiQLCD.
- **Silver always returns compounds** — "silver production" returns silver paste. Use "market for silver" in Ecoinvent.
- **Recycled vs virgin** — Some datasets are for recycled materials (very low GWP). Specify "virgin" or "bottle grade" if the BOM means primary material.
- **Same name, different component** — "Capacitor" has types: film (薄膜, ~6), electrolytic (电解, ~17), ceramic (陶瓷). Match the specific type from the BOM.
- **Unit mismatch** — PWB in Ecoinvent is per m², not per kg. Flag and convert.

### Proxy rules
- **Alloy proxies** — weight-average components. Tested: brass estimate 5.75 vs Ecoinvent actual 5.67 (1.4% error).
- **GF composites** — if no GF-specific dataset, use unfilled resin + note "GF30 adds ~10-20% to GWP".
- **location_codes is preference, not filter.** Don't search CN and GLO separately.

---

## File Formats

### bom.json
```json
{
  "file": "inventory.xlsx",
  "total_materials": 50,
  "has_quantities": true,
  "materials": [
    {"name": "Sodium hydroxide", "category": "chemical", "quantity": 120, "unit": "t"},
    {"name": "PA6+GF30", "category": "plastics", "quantity": 0.5, "unit": "kg"}
  ]
}
```

### Batch JSON (for progress.py merge)
```json
[
  {"name": "Sodium hydroxide", "database": "Ecoinvent", "dataset_name": "...",
   "region": "GLO", "gwp": 1.54, "system_model": "cut_off", "is_proxy": false, "link": "..."}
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
- [references/search-guide.md](references/search-guide.md) — retry strategies, proxy methods, DB-specific tips
- [references/categories.md](references/categories.md) — material categories, unit conversions
