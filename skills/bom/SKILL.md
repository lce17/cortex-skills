---
name: bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│ PHASE 1 (Coordinator)  Read BOM → split → download catalogs         │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  spawn N sub-agents concurrently
              ┌────────────────┼───────────────────┐
              ▼                ▼                   ▼
     ┌────────────────┐ ┌──────────────┐  ┌──────────────┐
     │ Worker agent 1 │ │ Worker agent2│  │ Worker agentN│
     │ batch_01 grep  │ │ batch_02 grep│  │ batch_0N grep│
     │ → evaluate     │ │ → evaluate   │  │ → evaluate   │
     │ → batch_01.json│ │ → batch_02.  │  │ → batch_0N.  │
     └────────────────┘ └──────────────┘  └──────────────┘
              │                │                   │
              └────────────────┼───────────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│ PHASE 3 (Coordinator)  Merge → GWP lookup (1 call) → progress.json  │
└──────────────────────────────┬──────────────────────────────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│ PHASE 4 (Coordinator)  export_results.py → Excel → present_files    │
└─────────────────────────────────────────────────────────────────────┘
```

### Work directory layout

```
work/
  batch_01_items.json    ← Phase 1 writes (input to worker)
  batch_01_matches.json  ← Worker 1 writes (output from worker)
  ...
  all_matches.json       ← Phase 3 writes (merged)
  log.jsonl              ← append-only event log
progress.json            ← Phase 3/4 writes
output.xlsx              ← Phase 4 writes
```

---

## Phase 1 — Ingest & Prepare (Coordinator)

### 1a. TodoWrite
Create todos for all phases + one per batch. This gives full visibility:
```
✓ Phase 1: Read BOM + split + download catalogs
○ Phase 2 batch 01: grep + evaluate (N items)
○ Phase 2 batch 02: grep + evaluate (N items)
...
○ Phase 3: Merge + GWP lookup
○ Phase 4: Build progress.json + QA
○ Phase 5: Export Excel + present
```

### 1b. Read full BOM
Extract every row — name, quantity, unit, notes. **No pre-filtering.** All items must be matched.

### 1c. Split into batches
```python
import json, math, os
os.makedirs("work", exist_ok=True)

# items = [{"name":..., "quantity":..., "unit":..., "notes":...}, ...]
BATCH_SIZE = 35
batches = [items[i:i+BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
for i, batch in enumerate(batches):
    with open(f"work/batch_{i:02d}_items.json", "w") as f:
        json.dump(batch, f, ensure_ascii=False, indent=2)

_log("phase1_split", {"n_items": len(items), "n_batches": len(batches)})
print(f"Split {len(items)} items into {len(batches)} batches")
```

Log helper (append to `work/log.jsonl`):
```python
import json
from datetime import datetime

def _log(event, data=None):
    entry = {"ts": datetime.now().isoformat(), "event": event}
    if data: entry.update(data)
    with open("work/log.jsonl", "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
```

### 1d. Download catalogs (once, shared by all workers)
```bash
curl -s https://lab.hiq.earth/deck/catalogs/HiQLCD_1.4.0_cut_off.tsv    > /tmp/hiqlcd.tsv
curl -s https://lab.hiq.earth/deck/catalogs/Ecoinvent_3.12.0_cut_off.tsv > /tmp/ecoinvent.tsv
wc -l /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
```

---

## Phase 2 — Concurrent Batch Processing (Worker sub-agents)

Spawn **all batch workers at once** in a single message (parallel sub-agents):

```
For each batch_NN, spawn a sub-agent with this prompt:

  "Process LCA matching for batch NN.
   Read items: work/batch_NN_items.json
   Catalogs: /tmp/hiqlcd.tsv  /tmp/ecoinvent.tsv
   Write results: work/batch_NN_matches.json
   Follow the Worker Instructions in the BOM skill."
```

### Worker instructions (each sub-agent does this)

**W1. Read batch items**
```python
with open("work/batch_NN_items.json") as f:
    items = json.load(f)
```

**W2. Grep all items (one bash block)**
```bash
# One block — all items in this batch at once
echo "=== item1 ===" && grep -i "name1_en\|name1_zh\|synonym" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
echo "=== item2 ===" && grep -i "name2_en\|name2_zh" /tmp/hiqlcd.tsv /tmp/ecoinvent.tsv
# ... all items in this batch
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

**W3. Evaluate each candidate (loop)**

For each grep result, check all three:
1. **Unit compatible** — dataset unit matches BOM unit or is directly convertible (kg↔t, kWh↔MJ, m³↔L). If incompatible, reject.
2. **Activity match** — dataset describes the same material/process. "Market for X" = supply chain to factory gate. Reject if clearly different activity.
3. **System model = cut_off** — reject EN_15804, APOS.

If candidate fails → retry with 1–2 alternative terms. If still no match → `status: "unmatched"`, document what was searched in `notes`.

**W4. Write batch results**
```python
# matches = [{"name":..., "database":..., "dataset_name":..., "unit":...,
#              "region":..., "gwp": null,  # GWP filled in Phase 3
#              "dataset_key":..., "system_model":"cut_off", "link":...}, ...]
# For unmatched: {"name":..., "database": null, "status":"unmatched", "notes":"searched: ..."}

with open("work/batch_NN_matches.json", "w") as f:
    json.dump(matches, f, ensure_ascii=False, indent=2)
print(f"batch NN: {len([m for m in matches if m.get('dataset_key')])} matched, {len([m for m in matches if not m.get('dataset_key')])} gaps")
```

Workers do NOT call lookup during matching. GWP is looked up in Phase 3 in one batch.

---

## Phase 2.5 — Coordinator Batch QA (before merge)

After all workers finish, **coordinator reviews every batch before merging**.
Workers operate item-by-item; coordinator operates at batch level — it can see patterns workers can't.

### QA checks (run for each `batch_NN_matches.json`)

```python
import json

def qa_batch(batch_idx):
    with open(f"work/batch_{batch_idx:02d}_items.json")   as f: items   = json.load(f)
    with open(f"work/batch_{batch_idx:02d}_matches.json") as f: matches = json.load(f)

    issues = []
    matched_names = {m["name"] for m in matches}
    item_names    = {it["name"] for it in items}

    # 1. Coverage — every item must have a result
    missing = item_names - matched_names
    if missing:
        issues.append(f"MISSING {len(missing)} items: {list(missing)[:5]}")

    # 2. Unmatched rate — if >40% unmatched, likely a search strategy failure
    n_matched = sum(1 for m in matches if m.get("dataset_key"))
    gap_rate  = 1 - n_matched / len(matches) if matches else 1
    if gap_rate > 0.40:
        issues.append(f"HIGH GAP RATE {gap_rate:.0%} — possible search failure")

    # 3. Spot-check plausibility — dataset_name should share key words with item name
    suspicious = []
    for m in matches:
        if not m.get("dataset_key"):
            continue
        item_words = set(m["name"].lower().split())
        ds_words   = set(m.get("dataset_name","").lower().split())
        # flag if zero overlap AND the item is a common material (not energy/transport)
        if not item_words & ds_words and m.get("category") not in ("energy","transport","water"):
            suspicious.append(f"  '{m['name']}' → '{m.get('dataset_name','')}'")
    if suspicious:
        issues.append("SUSPICIOUS MATCHES (name overlap = 0):\n" + "\n".join(suspicious[:5]))

    return issues
```

### On QA failure → reject and re-spawn worker

```
retry_count = 0
MAX_RETRIES = 3

While issues found for batch NN and retry_count < MAX_RETRIES:
  retry_count += 1

  1. Log to work/log.jsonl:
     {event:"batch_reject", batch:NN, attempt:retry_count, issues:[...]}

  2. Re-spawn worker for batch NN with feedback prompt:

     "Retry batch NN (attempt retry_count/3). Previous attempt had these issues:
      - [issue list]
      Suggestions:
      - For HIGH GAP RATE: try broader terms, Chinese synonyms, parent materials
      - For SUSPICIOUS MATCHES: re-check that dataset activity actually matches the item
      - For MISSING items: ensure every item in batch_NN_items.json has a result
      Write corrected results to work/batch_NN_matches.json (overwrite)."

  3. Re-run qa_batch(NN). If no issues → break (accept).

# After loop exits — whether by success or exhausting retries:
match_rate = n_matched / n_items_in_batch

If retry_count == MAX_RETRIES and match_rate < 0.80:
  # Ask user via AskUserQuestion — do not auto-proceed
  Use AskUserQuestion tool:
    question: "Batch NN still has a match rate of {match_rate:.0%} after 3 retries
               (issues: [issue summary]).
               How would you like to proceed?"
    options:
      A: "Continue — accept current results and move to Phase 3 (flagged items will be marked for human review)"
      B: "Stop here — I'll review the batch manually before continuing"

  If user chooses A → accept, mark flagged items, continue.
  If user chooses B → halt the pipeline, save work/log.jsonl and all batch files, present what's been done so far.

Else (match_rate >= 0.80 or no more retries but rate is acceptable):
  Log: {event:"batch_accepted", batch:NN, attempt:retry_count, match_rate:match_rate}
  Add note to any still-flagged items: "coordinator flagged — human review recommended"
```

Maximum **3 retries per batch**. If match rate ≥ 80% after retries, accept automatically. If match rate < 80% after 3 retries, ask the user before proceeding.

---

## Phase 3 — Merge + GWP Lookup (Coordinator)

### 3a. Merge all batches (all passed QA or accepted after retry)
```python
import json, glob

all_matches = []
for path in sorted(glob.glob("work/batch_*_matches.json")):
    with open(path) as f:
        all_matches.extend(json.load(f))

matched = [m for m in all_matches if m.get("dataset_key")]
gaps    = [m for m in all_matches if not m.get("dataset_key")]
print(f"Total: {len(all_matches)} | matched: {len(matched)} | gaps: {len(gaps)}")

with open("work/all_matches.json", "w") as f:
    json.dump(all_matches, f, ensure_ascii=False, indent=2)
_log("phase3_merge", {"total": len(all_matches), "matched": len(matched), "gaps": len(gaps)})
```

### 3b. GWP lookup — one call, results to file (not conversation)
```python
keys = list({m["dataset_key"] for m in all_matches if m.get("dataset_key")})
```
```
mcp__local-data__lookup_datasets(dataset_keys=keys, output_path="work/lookup_results.json")
```
This writes full dataset details (GWP, description, link, etc.) to `work/lookup_results.json`.
Then read the file and update `gwp` and `link` in each match entry:
```python
import json
with open("work/lookup_results.json") as f:
    lookup = json.load(f)
gwp_map = {r["key"]: r for r in lookup["results"]}
for m in all_matches:
    info = gwp_map.get(m.get("dataset_key", ""))
    if info:
        m["gwp"] = info.get("gwp")
        m["link"] = info.get("link", "")
```

---

## Phase 4 — Build progress.json + QA (Coordinator)

```bash
# Init scaffold from original BOM
python ${CLAUDE_SKILL_DIR}/scripts/progress.py init bom.json HiQLCD,Ecoinvent progress.json

# Fill from merged matches (gwp now populated)
# matches.json = work/all_matches.json filtered to matched items only
# (with gwp, unit, region, link filled in)
python ${CLAUDE_SKILL_DIR}/scripts/progress.py fill progress.json work/all_matches.json

# QA
python ${CLAUDE_SKILL_DIR}/scripts/progress.py qa progress.json
```

Fix any QA errors before proceeding.

---

## Phase 5 — Excel + Present (Coordinator)

```bash
python ${CLAUDE_SKILL_DIR}/scripts/export_results.py progress.json output.xlsx
```

Then `present_files` with `output.xlsx`.

**Always try `export_results.py` first.** Custom renderers must read `progress.json` only — no MCP calls, no matching logic.

---

## Phase 6 — Fallback: search_lca_datasets

Only for items with zero grep hits after 2 search term retries:
```
search_lca_datasets(
  query="...", entity_terms="...",
  sources="HiQLCD:1.4.0|Ecoinvent:3.12.0",
  system_model="cut_off"
)
```

Workers can call this inline for their own gaps. Log the call to `work/log.jsonl`.

---

## Rules

- **Match ALL rows. Every item → matched / proxy / unmatched. Never silently skip.**
- **Workers evaluate item-by-item.** Unit + activity + system_model must all pass before accepting a candidate.
- **Workers retry on item failure, max 2 times.** Log what was tried in `notes`.
- **Coordinator evaluates batch-by-batch** (Phase 2.5). Coverage, gap rate, name plausibility.
- **Coordinator rejects and re-spawns on QA failure, max 3 retries per batch.**
- **After 3 retries: if match rate ≥ 80%, accept automatically. If match rate < 80%, ask the user via AskUserQuestion to continue or stop.**
- **If user chooses stop: halt pipeline, preserve all work files, present partial results.**
- **One bash block per worker.** All items in a batch in one grep block.
- **Two lookup tools available:**
  - `mcp__cortex__lookup_lca_datasets` — results return into conversation. Good for quick checks (a few keys). Costs ~100 tokens per dataset.
  - `mcp__local-data__lookup_datasets` — results write to a local file, only a summary enters conversation (~20 tokens total). Use for batch lookups (tens to hundreds of keys).
  - Workers do not call either during matching. GWP is batched in Phase 3.
- **system_model = cut_off.** Reject EN_15804 and APOS.
- **Matching stage → progress.json. Rendering stage → Excel. Never mix.**
- **Log every phase boundary and QA decision to work/log.jsonl.**

---

## Database quirks (empirical)

**HiQLCD:**
- `"stainless steel production"` → returns pressure gauges. Use `"钢坯 304"` or `"steel billet"`.
- `"copper production"` → returns scrap recycling (GWP 0.34). Use `"阴极铜"` for primary (GWP 6.26).
- `"铝锭 原生"` (Chinese) → returns recycled aluminium. Use English `"Aluminum unwrought primary"` (GWP 13.54).
- GF plastics: PA6 / PA66 / PBT / PC all resolve to the **same generic** glass-fibre entry.
- **Confirmed gaps** (zero results): brass, bronze, cupronickel, silver metal (only photovoltaic paste), PBT, UP.

**Ecoinvent:**
- `"silver production"` → compounds/paste. Use `"market for silver"` (flow = silver, GWP ~437).
- `"market for aluminium"` → cast alloy (GWP 22). Use `"aluminium production primary ingot"` (GWP 7.5).
- PET location=CH, GWP=0.38 → recycled. Use `"bottle grade"` for virgin (~3.5).
- PBT: doesn't exist. Proxy with PET (±15%).
- PWB: unit is **m²**, not kg — flag before matching.

---

## progress.json schema

`category`: `ferrous` | `non_ferrous` | `plastics` | `chemicals` | `electronics` | `energy` | `water` | `transport` | `other`

`status`: `matched` | `proxy` | `unmatched` | `pending`

**Direct match:**
```json
{
  "name": "Sodium hydroxide",
  "category": "chemicals",
  "status": "matched",
  "notes": "",
  "matches": {
    "HiQLCD":    {"dataset_name": "...", "unit": "kg", "region": "CN",  "gwp": 1.02, "system_model": "cut_off", "link": "..."},
    "Ecoinvent": {"dataset_name": "...", "unit": "kg", "region": "RER", "gwp": 1.54, "system_model": "cut_off", "link": "..."}
  }
}
```

**Multiple candidates** — recommended match at top, others in `alternatives`:
```json
{
  "name": "Grid electricity",
  "category": "energy",
  "status": "matched",
  "notes": "East China grid preferred. National average as alternative.",
  "matches": {
    "HiQLCD": {
      "dataset_name": "Electricity, CN East Grid", "unit": "kWh", "region": "CN-East", "gwp": 0.72,
      "system_model": "cut_off", "link": "...",
      "alternatives": [
        {"dataset_name": "Electricity, CN average", "unit": "kWh", "gwp": 0.68, "region": "CN", "note": "national avg — use if grid unknown"}
      ]
    }
  }
}
```

**Weighted average** (no direct dataset for composite):
```json
{
  "name": "Brass",
  "category": "non_ferrous",
  "status": "proxy",
  "notes": "Weighted: Cu 65% + Zn 35%",
  "matches": {
    "HiQLCD": {
      "dataset_name": "Brass (Cu×0.65 + Zn×0.35)",
      "gwp": 4.23,
      "is_weighted": true,
      "components": [
        {"dataset_name": "Copper, cathode",  "dataset_key": "...", "gwp": 6.26, "weight": 0.65},
        {"dataset_name": "Zinc ingot",       "dataset_key": "...", "gwp": 0.87, "weight": 0.35}
      ]
    }
  }
}
```

**Unmatched (document what was tried):**
```json
{
  "name": "Office cleaning service",
  "category": "other",
  "status": "unmatched",
  "notes": "Searched: 'cleaning service', 'facility management', '保洁服务' — no LCA dataset. Pure service, out of scope.",
  "matches": {}
}
```

## References
- [references/search-guide.md](references/search-guide.md) — proxy/weighted guidance, DB notes
- [references/categories.md](references/categories.md) — category values, unit conversions
