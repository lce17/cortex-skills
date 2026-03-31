---
name: bom
description: 'Match material lists to LCA databases and export comparison tables. Triggers on "BOM", "bill of materials", "material list", "物料清单", "inventory", "原材料清单", "match to database", "carbon footprint comparison", or when an uploaded Excel/CSV contains material/chemical names and the user wants LCA data. Does NOT trigger for pure data analysis, financial BOMs, or inventory management without LCA context.'
---

# BOM / Inventory → LCA Matching

## Tools

| Tool | When |
|------|------|
| `batch_search_lca_datasets` | Batch match — all materials, one call per DB |
| `search_lca_datasets` | Retry — single material, adjusted query |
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

### 2. Search

One call per database. **Immediately write results to file** — context compresses, files don't.

```
batch_search_lca_datasets(
  queries='[{"name":"...", "query":"...", "entity_terms":"..."}]',
  sources="Ecoinvent:3.12.0",    ← include version
  system_model="cut_off"
)
↓
Write result → batch_ecoinvent.json     ← BEFORE doing anything else
```

Query tips:
- Ecoinvent: try `"market for X"` first
- HiQLCD: Chinese queries score higher (`"烧碱"` > `"sodium hydroxide"`)
- entity_terms: add bilingual synonyms (`"NaOH, 烧碱, caustic soda"`)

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
