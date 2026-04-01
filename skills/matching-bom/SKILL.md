---
name: matching-bom
description: 'Batch-match a list of materials to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", or when the user provides multiple materials (uploaded file, pasted list, or typed in conversation) that need systematic LCA matching. Does NOT trigger for single-material lookups (use querying-lca-datasets), pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ PHASE 1  Read BOM → split → download catalogs                │
└─────────────────────────┬────────────────────────────────────┘
                          │  spawn N workers concurrently
             ┌────────────┼──────────────┐
             ▼            ▼              ▼
      ┌────────────┐ ┌──────────┐ ┌──────────┐
      │ Worker 1   │ │ Worker 2 │ │ Worker N │
      │ grep+eval  │ │ grep+eval│ │ grep+eval│
      └────────────┘ └──────────┘ └──────────┘
             │            │              │
             └────────────┼──────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 2  QA batches → reject/retry if needed                 │
└─────────────────────────┬────────────────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 3  Merge → GWP lookup → build progress.json            │
└─────────────────────────┬────────────────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 4  export_results.py → Excel → present_files           │
└──────────────────────────────────────────────────────────────┘
```

### Work directory layout

```
work/
  batch_NN_items.json    ← Phase 1 input
  batch_NN_matches.json  ← Worker output
  all_matches.json       ← Phase 3 merged
  lookup_results.json    ← Phase 3 GWP
  log.jsonl              ← append-only log
progress.json            ← Phase 3
output.xlsx              ← Phase 4
```

---

## Phase 1 — Ingest, Prepare & Dispatch

1. **TodoWrite**:
   ```
   ○ Phase 1: Read BOM + split + download catalogs
   ○ Phase 1 batch 01: grep + evaluate (N items)
   ○ Phase 1 batch 02: grep + evaluate (N items)
   ○ Phase 2: QA batches
   ○ Phase 3: Merge + GWP lookup + progress.json
   ○ Phase 4: Export Excel + present
   ```
2. **Read full BOM** — every row, no pre-filtering.
3. **Split** into ~35 items/batch, write `work/batch_NN_items.json`
4. **Download catalogs** (once). Match versions to user's active data sources:

```bash
# Versions may change — match to user's selected sources
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv    > /tmp/hiqlcd.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > /tmp/ecoinvent.tsv
wc -l /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

---

### Worker sub-agents (spawn all at once)

```
"Process LCA matching for batch NN.
 Read items: work/batch_NN_items.json
 Catalogs: /tmp/hiqlcd.tsv  /tmp/ecoinvent.tsv
 Write results: work/batch_NN_matches.json
 Follow the Worker Instructions below."
```

### Worker instructions

**W1. Grep all items (one bash block)**
```bash
echo "=== item1 ===" && grep -i "name1_en\|name1_zh\|synonym" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
echo "=== item2 ===" && grep -i "name2_en\|name2_zh" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

Catalog columns: `source | dataset_name_en | dataset_name_zh | flow_en | flow_zh | unit | location | dataset_key | dataset_uuid`

**Grep strategy** — always search EN + ZH + synonyms:

| Item type | Search terms |
|-----------|-------------|
| Fiber / pulp | `"wood pulp\|木浆\|kraft"` |
| Chemicals | IUPAC + common name + 中文 + formula |
| Electricity | `"electricity\|电力\|grid"` + region |
| Steam / heat | `"steam\|蒸汽\|heat network\|工业蒸汽"` |
| Water | `"water supply\|freshwater\|自来水\|工业用水"` |
| Wastewater | `"wastewater treatment\|污水处理\|effluent"` |
| Transport | `"freight\|transport road\|货运\|t.km\|tkm"` |
| Services / labor | — no datasets — |

**W2. Evaluate** — reject if unit incompatible, activity mismatch, or system_model ≠ cut_off. Retry 1–2 alternative terms on failure. If still nothing → `"unmatched"`.

**W3. Write** to `work/batch_NN_matches.json`. No lookup calls during matching.

---

## Phase 2 — Batch QA

```bash
python ${CLAUDE_SKILL_DIR}/scripts/qa_batch.py <batch_index>
```

**On failure**: re-spawn worker with feedback, max 3 retries. ≥80% → accept. <80% after 3 → AskUserQuestion.

---

## Phase 3 — Merge + GWP Lookup

```bash
python ${CLAUDE_SKILL_DIR}/scripts/merge_and_lookup.py
```

GWP lookup — results to file, not conversation:
```
mcp__local-data__lookup_datasets(dataset_keys=keys, output_path="work/lookup_results.json")
```
```bash
python ${CLAUDE_SKILL_DIR}/scripts/merge_and_lookup.py --lookup work/lookup_results.json
```

### Build progress.json

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent progress.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py fill progress.json work/all_matches.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

Schema: see [references/schema.md](references/schema.md).

---

## Phase 4 — Excel + Present

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Then `present_files`. Always try `export_results.py` first.

---

## Dependencies

`openpyxl` for Excel export. Install if missing: `pip install openpyxl`

---

## Fallback

For items with zero grep hits after 2 retries:
```
mcp__cortex__search_lca_datasets(query="...", entity_terms="...", sources="HiQLCD:1.4.0|Ecoinvent:3.12.0", system_model="cut_off")
```

---

## Rules

- **Match ALL rows.** Every item → matched / proxy / unmatched. Never skip.
- **One bash block per worker.** All items in one grep.
- **Two lookup tools:**
  - `mcp__cortex__lookup_lca_datasets` — results in conversation. For a few keys.
  - `mcp__local-data__lookup_datasets` — results to file. For batch lookups.
  - No lookup during matching. GWP batched in Phase 3.
- **Matching → progress.json. Rendering → Excel. Never mix.**

---

## Database quirks (GWP values approximate — verify with tool results)

**HiQLCD:**
- `"stainless steel production"` → pressure gauges. Use `"钢坯 304"` or `"steel billet"`.
- `"copper production"` → scrap recycling. Use `"阴极铜"` for primary.
- `"铝锭 原生"` → recycled. Use English `"Aluminum unwrought primary"`.
- GF plastics: PA6/PA66/PBT/PC → same generic glass-fibre entry.
- **Gaps**: brass, bronze, cupronickel, silver metal, PBT, UP.

**Ecoinvent:**
- `"silver production"` → compounds/paste. Use `"market for silver"`.
- `"market for aluminium"` → cast alloy. Use `"aluminium production primary ingot"`.
- PET location=CH → recycled. Use `"bottle grade"` for virgin.
- PBT: doesn't exist. Proxy with PET.
- PWB: unit is **m²**, not kg.

---

## References
- [references/schema.md](references/schema.md) — progress.json schema and examples
- [references/search-guide.md](references/search-guide.md) — proxy/weighted guidance
- [references/categories.md](references/categories.md) — category values, unit conversions
