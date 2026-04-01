# progress.json Schema

## Fields

`category`: `ferrous` | `non_ferrous` | `plastics` | `chemicals` | `electronics` | `energy` | `water` | `transport` | `other`

`status`: `matched` | `proxy` | `unmatched` | `pending`

## Examples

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
