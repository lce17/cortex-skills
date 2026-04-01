---
name: matching-bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ PHASE 1 (Coordinator)  Read BOM → split → download catalogs  │
└─────────────────────────┬────────────────────────────────────┘
                          │  spawn N sub-agents concurrently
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
│ PHASE 2 (Coordinator)  QA batches → reject/retry if needed   │
└─────────────────────────┬────────────────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 3 (Coordinator)  Merge → GWP lookup → progress.json    │
└─────────────────────────┬────────────────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 4 (Coordinator)  export_results.py → Excel → present   │
└──────────────────────────────────────────────────────────────┘
```

### Work directory layout

```
work/
  batch_01_items.json    ← Phase 1 (input to worker)
  batch_01_matches.json  ← Worker 1 (output)
  all_matches.json       ← Phase 3 (merged)
  lookup_results.json    ← Phase 3 (GWP data)
  log.jsonl              ← append-only event log
progress.json            ← Phase 3
output.xlsx              ← Phase 4
```

---

## Phase 1 — Ingest & Prepare (Coordinator)

1. **TodoWrite** — create todos for all phases + one per batch
2. **Read full BOM** — extract every row (name, quantity, unit, notes). **No pre-filtering.** All items must be matched.
3. **Split into batches** of ~35 items, write `work/batch_NN_items.json`
4. **Download catalogs** (once, shared by all workers):

```bash
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv    > /tmp/hiqlcd.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > /tmp/ecoinvent.tsv
wc -l /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

---

## Phase 1.5 — Concurrent Batch Processing (Worker sub-agents)

Spawn **all batch workers at once** in a single message (parallel sub-agents):

```
"Process LCA matching for batch NN.
 Read items: work/batch_NN_items.json
 Catalogs: /tmp/hiqlcd.tsv  /tmp/ecoinvent.tsv
 Write results: work/batch_NN_matches.json
 Follow the Worker Instructions in the BOM skill."
```

### Worker instructions

**W1. Grep all items (one bash block)**
```bash
echo "=== item1 ===" && grep -i "name1_en\|name1_zh\|synonym" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
echo "=== item2 ===" && grep -i "name2_en\|name2_zh" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

Catalog columns: `source | dataset_name_en | dataset_name_zh | flow_en | flow_zh | unit | location | dataset_key | dataset_uuid`

**Grep strategy by item type:**

| Item type | Primary search terms |
|-----------|---------------------|
| Fiber / pulp | fiber type EN + ZH (e.g. `"wood pulp\|木浆\|kraft"`) |
| Chemicals | IUPAC + common name + 中文 + formula |
| Electricity | `"electricity\|电力\|grid"` + region |
| Steam / heat | `"steam\|蒸汽\|heat network\|工业蒸汽"` |
| Coal / gas / oil | fuel name EN + ZH |
| Water | `"water supply\|freshwater\|自来水\|工业用水"` |
| Wastewater | `"wastewater treatment\|污水处理\|effluent"` |
| Transport | `"freight\|transport road\|货运\|t.km\|tkm"` |
| Packaging | packaging material name |
| Services / labor | — no datasets — |

**W2. Evaluate each candidate** — all three must pass:
1. **Unit compatible** — kg↔t, kWh↔MJ, m³↔L. Reject if incompatible.
2. **Activity match** — dataset describes the same material/process. Reject if different.
3. **System model = cut_off** — reject EN_15804, APOS.

If no match → retry 1–2 alternative terms. If still nothing → `status: "unmatched"` with `notes` documenting what was searched.

**W3. Write results** to `work/batch_NN_matches.json`. Workers do NOT call lookup tools during matching.

---

## Phase 2 — Coordinator Batch QA

After all workers finish, QA every batch before merging:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/qa_batch.py <batch_index>
```

Checks: coverage (every item has a result), gap rate (<40%), name plausibility (word overlap).

**On QA failure**: re-spawn the worker with feedback (issues + suggestions), max **3 retries per batch**. If match rate ≥ 80% after retries, accept. If < 80% after 3 retries, ask the user via `AskUserQuestion` whether to continue or stop.

---

## Phase 3 — Merge + GWP Lookup (Coordinator)

### 3a. Merge all batches
```python
import json, glob
all_matches = []
for path in sorted(glob.glob("work/batch_*_matches.json")):
    with open(path) as f:
        all_matches.extend(json.load(f))
with open("work/all_matches.json", "w") as f:
    json.dump(all_matches, f, ensure_ascii=False, indent=2)
```

### 3b. GWP lookup — results to file, not conversation
```python
keys = list({m["dataset_key"] for m in all_matches if m.get("dataset_key")})
```
```
mcp__local-data__lookup_datasets(dataset_keys=keys, output_path="work/lookup_results.json")
```
Then read the file and update matches:
```python
with open("work/lookup_results.json") as f:
    gwp_map = {r["key"]: r for r in json.load(f)["results"]}
for m in all_matches:
    info = gwp_map.get(m.get("dataset_key", ""))
    if info:
        m["gwp"] = info.get("gwp")
        m["link"] = info.get("link", "")
```

---

## Phase 3.5 — Build progress.json + QA

```bash
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent progress.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py fill progress.json work/all_matches.json
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

Fix any QA errors before proceeding. Schema: see [references/schema.md](references/schema.md).

---

## Phase 4 — Excel + Present

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Then `present_files` with `output.xlsx`. **Always try `export_results.py` first.** Custom renderers must read `progress.json` only.

---

## Fallback: search_lca_datasets

Only for items with zero grep hits after 2 search term retries:
```
search_lca_datasets(query="...", entity_terms="...", sources="HiQLCD:1.4.0|Ecoinvent:3.12.0", system_model="cut_off")
```

Workers can call this inline for their own gaps. Log to `work/log.jsonl`.

---

## Rules

- **Match ALL rows.** Every item → matched / proxy / unmatched. Never silently skip.
- **Workers evaluate item-by-item.** Unit + activity + system_model must all pass.
- **Workers retry on item failure, max 2 times.** Log what was tried in `notes`.
- **Coordinator QA at batch level.** Coverage, gap rate, name plausibility.
- **Max 3 retries per batch.** ≥80% match rate → accept. <80% after 3 → ask user.
- **One bash block per worker.** All items in one grep block.
- **Two lookup tools available:**
  - `mcp__cortex__lookup_lca_datasets` — results in conversation (~100 tokens/dataset). Good for a few keys.
  - `mcp__local-data__lookup_datasets` — results to file (~20 tokens total). Use for batch lookups.
  - Workers do not call either during matching. GWP is batched in Phase 3.
- **system_model = cut_off.** Reject EN_15804 and APOS.
- **Matching stage → progress.json. Rendering stage → Excel. Never mix.**

---

## Database quirks (empirical)

**HiQLCD:**
- `"stainless steel production"` → pressure gauges. Use `"钢坯 304"` or `"steel billet"`.
- `"copper production"` → scrap recycling (GWP 0.34). Use `"阴极铜"` for primary (GWP 6.26).
- `"铝锭 原生"` → recycled aluminium. Use English `"Aluminum unwrought primary"` (GWP 13.54).
- GF plastics: PA6/PA66/PBT/PC → same generic glass-fibre entry.
- **Confirmed gaps**: brass, bronze, cupronickel, silver metal, PBT, UP.

**Ecoinvent:**
- `"silver production"` → compounds/paste. Use `"market for silver"` (GWP ~437).
- `"market for aluminium"` → cast alloy (GWP 22). Use `"aluminium production primary ingot"` (GWP 7.5).
- PET location=CH, GWP=0.38 → recycled. Use `"bottle grade"` for virgin (~3.5).
- PBT: doesn't exist. Proxy with PET (±15%).
- PWB: unit is **m²**, not kg — flag before matching.

---

## References
- [references/schema.md](references/schema.md) — progress.json schema and examples
- [references/search-guide.md](references/search-guide.md) — proxy/weighted guidance, DB notes
- [references/categories.md](references/categories.md) — category values, unit conversions
