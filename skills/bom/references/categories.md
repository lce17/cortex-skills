# Material Categories & LCI Reference

## Contents
- [Standard LCA Categories](#standard-lca-categories)
- [LCI Completeness Checklist](#lci-completeness-checklist)
- [Unit Conversions](#unit-conversions)

## Standard LCA Categories

| Category | Examples | LCA Unit | Notes |
|----------|----------|----------|-------|
| Ferrous metals | Carbon steel, stainless steel, cast iron | kg | Specify alloy/grade (footprint varies 2-10x) |
| Non-ferrous metals | Aluminum, copper, zinc, brass | kg | Primary vs recycled (Al: 4-10x difference) |
| Plastics & polymers | PE, PP, PVC, ABS, PA, PET | kg | Specify polymer type |
| Chemicals | Solvents, adhesives, coatings | kg or L | If L, need density |
| Electronics | PCB, IC, connectors, capacitors | kg or pcs | Need unit weight for pcs |
| Building materials | Concrete, cement, glass, ceramics | kg or m³ | |
| Energy — electricity | Grid mix, solar, wind | kWh | Region matters significantly |
| Energy — heat | Natural gas, steam, diesel | MJ or m³ | Specify fuel type |
| Transport — inbound | Road, rail, sea, air | tkm | distance × weight |
| Packaging | Cardboard, PE film, wood pallet | kg | |
| Water | Process, cooling, deionized | m³ | Treatment type matters |
| Waste — solid | Landfill, incineration, recycling | kg | Output flow |
| Waste — liquid | Wastewater treatment | m³ | |

## LCI Completeness Checklist

A typical manufactured product's LCI should cover:

| Phase | What to include | Common BOM gap |
|-------|----------------|---------------|
| Raw materials | All input materials by weight | Usually present but with generic names |
| Manufacturing energy | Electricity + heat for production | Often missing from procurement BOMs |
| Inbound transport | Raw material → factory logistics | Almost always missing |
| Packaging | Product packaging materials | Sometimes included, sometimes separate |
| Production waste | Scrap rate, wastewater | Rarely in BOMs |

If manufacturing energy is missing, a rough estimate is often better than zero. Common benchmarks:
- Metal machining: 2-5 kWh/kg product
- Plastic injection molding: 1-3 kWh/kg product
- Assembly (light): 0.5-1 kWh/kg product

These are order-of-magnitude references for flagging completeness, not for calculation. The user should provide actual factory data.

## Unit Conversions

| From | To | Factor | Notes |
|------|----|--------|-------|
| g → kg | ÷ 1000 | |
| t → kg | × 1000 | |
| L (water) → kg | × 1.0 | Density ~1.0 |
| L (diesel) → kg | × 0.832 | |
| L (gasoline) → kg | × 0.745 | |
| m³ (natural gas) → MJ | × 36 | Approximate, varies by composition |
| m³ (natural gas) → kWh | × 10 | |
| pcs → kg | Need unit weight | Ask user or check product spec |
| m (pipe/wire) → kg | Need linear density | kg/m from spec |
| m² (sheet/film) → kg | Need area density | thickness × material density |

## Cut-off Guidance (ISO 14044)

Items can be excluded if they contribute <1% of:
- Total mass of inputs
- Total energy of inputs
- Environmental significance (judgment call)

When applying cut-off:
1. Calculate each item's mass percentage of total
2. Flag items below 1%
3. Sum all cut-off items — if total exceeds 5%, reconsider
4. Document what was cut and why
