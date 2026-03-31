---
name: bom
description: 'Handles BOM-to-LCA workflows — cleaning material lists, matching to LCA databases, and exporting comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM → LCA Matching

## Quick Reference

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Initial matching — all materials, one call per DB, returns candidates for you to evaluate |
| `search_lca_datasets` | Retry — single material with adjusted query |
| `lookup_lca_datasets` | After matching — get detail links for Excel |
| `progress.py` | Large BOMs / multi-session — state that survives context compression |
| `export_results.py` | Final Excel (4 sheets: Summary, Results, Gaps, Methodology) |

## How It Works

```
Read BOM → Build queries → Search → Save to file → Read file → Evaluate → Retry → Export
              ↑ the skill    ↑ MCP tool  ↑ CRITICAL     ↑ from file   ↑ the loop
```

The tool (`batch_search`) returns raw candidates **in context only**. You must Write them to a JSON file immediately, then Read the file to evaluate. Context compresses; files persist.

---

## Step 1: Read & Build Queries

Read with pandas. Combine all descriptive columns into one search concept per row.

### Query strategy — match database naming conventions

The goal of initial queries is **not** LCA reasoning — it's matching how each database **names** its datasets. LCA professional thinking (precursor, process-similar substitution) is the **retry** strategy for when initial queries fail.

### Ecoinvent: use "market for X" or "X production"

Ecoinvent datasets follow two naming patterns:
- **"market for X"** — includes transport/logistics, more representative for BOM. Works for: brass, bronze, silver, zamak, most plastics.
- **"X production, [qualifier]"** — single process. Works for: steel (chromium steel 18/8), PC, UP, aluminium (primary, ingot).

```
Brass           → "market for brass"                            (NOT "copper zinc alloy" — unnecessary)
Bronze          → "market for bronze"
Silver          → "market for silver"                            (ONLY reliable query — "silver production" returns compounds)
Zamak           → "zamak ingot production"
Stainless steel → "steel production chromium steel 18/8"
Carbon steel    → "steel production converter unalloyed"         (or "market for steel low-alloyed")
Aluminium       → "aluminium production primary ingot"           (NOT "market for aluminium" — returns cast alloy, GWP 22 偏高)
PC              → "polycarbonate production"
UP              → "unsaturated polyester resin production"       (or "market for polyester resin unsaturated")
PA6+GF30        → "glass fibre reinforced plastic polyamide injection" (returns generic PA-GF, GWP 8.91)
PA66+GF30       → "nylon 6-6 glass-filled"                      (EI uses "nylon 6-6" naming! GWP 7.19, different from PA6-GF)
PET             → "polyethylene terephthalate granulate bottle grade" (specify "bottle grade" to avoid recycled PET GWP=0.38)
Electronics     → component name + "production" ("printed wiring board production", "integrated circuit production logic type")
```

### HiQLCD: 中文查询 > 英文查询

HiQLCD indexes `dataset_name.zh_CN` — **Chinese queries score significantly higher** than English equivalents (实测: "不锈钢钢坯 304" score=52.8 vs "stainless steel" score=26.6).

```
不锈钢   → query: "不锈钢钢坯 304"                entity_terms: "304不锈钢, stainless steel billet"    (score=52.8)
碳素钢   → query: "钢坯 低合金钢"                 entity_terms: "carbon steel, steel billet, 碳素钢"
纯铜     → query: "阴极铜 电解"                    entity_terms: "cathode copper, 电解铜"               (score=66.9)
铝       → query: "Aluminum unwrought primary"    entity_terms: "原铝, 电解铝"                        (英文比中文准！中文"铝锭原生"命中再生铝)
PA6+GF30 → query: "玻璃纤维增强塑料 聚酰胺"         entity_terms: "GF reinforced polyamide, PA6"
PET      → query: "聚对苯二甲酸乙二醇酯 树脂"        entity_terms: "PET, polyethylene terephthalate"
```

**HiQLCD confirmed gaps** (don't waste searches): brass, bronze, cupronickel, silver metal, zamak, PBT, PC, UP.
**HiQLCD GF plastics**: all return the same generic "玻璃纤维增强塑料,注塑成型,聚酰胺" — cannot differentiate PA6/PA66/PBT/PC.

### entity_terms: bilingual for maximum recall

`query` matches database naming; `entity_terms` adds bilingual synonyms to boost `search_text`:
```json
{"query": "market for brass", "entity_terms": "黄铜, brass, copper zinc alloy, H62"}
```

For LCA retry strategies (precursor, process-similar, component proxy): [references/search-guide.md](references/search-guide.md)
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

**Call once per database, immediately save results to file:**
```
# 1. Call
result = batch_search_lca_datasets(
  queries='[{"name":"Stainless steel","query":"steel production chromium steel 18/8","entity_terms":"不锈钢,304"}, ...]',
  sources="HiQLCD:1.4.0",
  system_model="cut_off"
)

# 2. IMMEDIATELY write to file — context compresses, files don't
Write result → batch_hiqlcd.json

# 3. Read back to evaluate
Read batch_hiqlcd.json → evaluate each material
```

**Why save to file:** MCP tools return data in context, but context gets compressed on long sessions. If you don't save to file immediately, you lose the raw results and can't re-evaluate. Always: `batch_search → Write to file → Read file to evaluate`.

Tool returns candidates with `flow`, `gwp`, `loc`, `key`, `score`. **Don't trust score ranking — evaluate the `flow` field yourself:**

- "steel, chromium steel 18/8" for stainless steel → ✅ correct product
- "sodium silver thiosulfate" for silver → ❌ wrong product (a chemical, not silver metal)
- "Zinc alloy ingot" for brass → ❌ zinc alloy ≠ brass (copper-zinc alloy)
- "Stranded wire process" for cables → ⚠️ this is only the process, not the cable material itself

**How to evaluate a match:**
1. Does `flow` describe the same material/product? (not just similar keywords)
2. Is `gwp` in a plausible range for this material category?
3. Is `loc` acceptable? (CN or GLO for Chinese manufacturing)

**Retry strategies (from real testing on 22-material Schneider BOM):**

| Problem | Root cause | Fix |
|---------|-----------|-----|
| "Stainless steel" → Pressure Gauge | HiQLCD indexes products too, "production" matches them | Retry: "stainless steel billet 304" |
| "Copper production" → scrap recycling | "production" matched recycling process | Retry: "cathode copper electrolytic" |
| "Silver" → silver paste/compounds | "silver" is substring of many compounds | Retry: "market for silver" (Ecoinvent) — never "silver production" |
| "Aluminium ingot" → Al-Si alloy | "ingot" matched alloy ingots | Retry: "aluminum unwrought primary" |
| "Brass/Bronze" → zinc alloy/tin | HiQLCD has no brass/bronze datasets | **DB gap** — switch to Ecoinvent |
| "PBT+GF30" → PET pellets | Both DBs have no PBT | **True gap** — proxy with PET resin, note PBT≈PET+5% |
| "PC+GF30" → polyamide GF | No GF polycarbonate in either DB | **Proxy** — use unfilled polycarbonate + note "GF30 adds ~15%" |
| All GF plastics → same generic result | HiQLCD has one generic GF plastic entry | Use Ecoinvent for differentiated PA6/PA66 GF data |
| "PET" → recycled PET (GWP=0.38) | Didn't specify virgin | Retry: "virgin polyethylene terephthalate" |

**Retry decision tree (follow LCA search hierarchy):**
1. Flow is wrong product → change query terms (see table above)
2. Same DB, different query still fails → switch to other DB
3. Both DBs fail → try **LCA proxy strategies** in order of preference:
   - Precursor: search upstream raw material (copper tube → cathode copper)
   - Process-similar: substitute with similar-process material (PBT → PET, ±15%)
   - Component weight-average: calculate from pure components (Brass ≈ Cu×65% + Zn×35%)
   - Category proxy: use generic representative (<1% contribution only)
4. No reasonable proxy → mark as gap, AskUserQuestion

For full LCA search hierarchy (5 levels): [references/search-guide.md](references/search-guide.md)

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
- **PA6 vs PA66** — Ecoinvent has TWO naming systems: "glass fibre reinforced plastic, polyamide" (generic, GWP 8.91) and "nylon 6-6, glass-filled" (specific, GWP 7.19). Use "nylon 6-6 glass-filled" for PA66.
- **PET virgin vs recycled** — Ecoinvent CH location GWP=0.38 is recycled! Specify "bottle grade" for virgin PET (GWP ~3.45).
- **HiQLCD 铝: 英文 > 中文** — "Aluminum unwrought primary" 准确命中，"铝锭 原生" 返回再生铝。不是所有 HiQLCD 材料都适合中文查询。
- **PBT+GF30, PC+GF30** — most databases don't have these. Proxy: use PA+GF30 (closest engineering plastic), or unfilled resin + note "GF30 adds ~10-20% to GWP".
- **Alloy proxies** — when database has no alloy dataset, weight-average the components: Brass ≈ Cu×65% + Zn×35%, Bronze ≈ Cu×88% + Sn×12%, Cupronickel ≈ Cu×75% + Ni×25%. Tested: brass estimate 5.75 vs Ecoinvent actual 5.67 (1.4% error).
- **Silver** — both databases often return silver compounds (silver paste, silver thiosulfate) instead of silver metal. Be very careful checking the `flow` field.
- **Capacitors — distinguish type.** BOM says "Film Capacitor" → search "薄膜电容器" (HiQLCD, GWP 6.18), NOT "铝电解电容器" (16.59). Types: film (薄膜), electrolytic (电解), ceramic (陶瓷), tantalum (钽). Always match the specific type from the BOM.
- **EN_15804 ≠ cut_off.** Some HiQLCD datasets are indexed under EN_15804 system model. If you find a match but its system_model is EN_15804, it violates the cut_off-only rule. Mark it and search for a cut_off alternative, or note the model mismatch.
- **PWB in Ecoinvent is per m²**, not per kg. Flag the unit mismatch.
- **Zamak** — search "zinc alloy ingot" or "zamak", not "zinc die casting" (that's the process, not the material).
- **"Bimetal strip"** — no direct dataset. Proxy with copper-nickel alloy weighted average.
- **location_codes is preference, not filter.** Don't search CN and GLO separately.

---

## Example: Schneider Electric 22-Material BOM

Empirically tested — 5 rounds of iterative optimization on real OpenSearch data.

```
Read Excel → 22 materials (10 metals, 6 plastics, 6 electronics), no quantities

Build queries using database naming conventions:
  - Ecoinvent: "market for brass", "steel production chromium steel 18/8", "nylon 6-6 glass-filled"
  - HiQLCD: "不锈钢钢坯 304", "阴极铜 电解", "Aluminum unwrought primary"

batch_search(Ecoinvent, cut_off): 195ms → 19/22 direct match
  ✅ Stainless(4.95), Steel(1.93), Cu(6.67), Brass(5.75), Bronze(7.38),
     Silver(474.94), Al(7.53), Zamak(0.70), PA6-GF(8.91), PA66-GF(7.19),
     PC(5.15), PET(3.45), UP(3.71), PWB(324), Cables(5.97),
     Cap(47.6), Conn(13.07), Diodes(250.58), IC(1539.14)
  ⚠️ Cupronickel: no dataset → proxy Cu×75%+Ni×25% = 9.38
  ⚠️ Bimetal: no dataset → proxy Cu×50%+Steel×50% = 4.25
  ❌ PBT+GF30: true gap → use PET as proxy, note ±15%

batch_search(HiQLCD, cut_off): 322ms → 12/12 match (only search materials HiQLCD has)
  ✅ 不锈钢(6.33), 碳钢(2.52), 阴极铜(9.37), 铝(13.66),
     PA-GF(10.30), PET(3.57), PWB(224), 电缆(5.92),
     电容(6.53), 连接器(10.64), 二极管(276.78), IC(1063)

lookup_lca_datasets → URLs for Excel
export_results.py → output.xlsx (Summary + Results + Gaps + Methodology)

Total: 1 round (optimized queries), 2 batch calls, 517ms, 22/22 coverage
```

### Key learnings from 5 rounds of testing

1. **Naive queries → 36% miss rate** (Round 1: "stainless steel" → pressure gauge)
2. **Database-convention queries → 14% miss rate** (Round 4: "market for X" pattern)
3. **Optimized queries → 0% miss rate + proxy** (Round 5: material-specific best query)
4. **Query strategy matters more than search algorithm** — same BM25 engine, 3x better results
5. **HiQLCD 中文查询 score 比英文高 2x** — but 铝 是例外（中文命中再生铝）
6. **Ecoinvent "nylon 6-6" ≠ "polyamide 66"** — 不同命名返回不同数据集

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
