# EPD Environmental Indicators (EF 3.1 / EN 15804:2012+A2:2019)

## Table 1 — Impact Indicators (20 indicators)

| Indicator | Unit | Note |
|-----------|------|------|
| GWP | kg CO2 eq | Global warming potential, total |
| GWP, f | kg CO2 eq | GWP fossil |
| GWP, b | kg CO2 eq | GWP biogenic |
| GWP, luluc | kg CO2 eq | GWP land use and land use change |
| GWP, ghg | kg CO2 eq | GWP excl. biogenic uptake/emission/storage |
| ODP | kg CFC-11 eq | Ozone depletion potential |
| AP | mol H+ eq | Acidification potential |
| EP, f | kg P eq | Eutrophication potential, freshwater |
| EP, m | kg N eq | Eutrophication potential, marine |
| EP, t | mol N eq | Eutrophication potential, terrestrial |
| POCP | kg NMVOC eq | Formation potential of tropospheric ozone |
| ADPE* | kg Sb eq | Abiotic depletion potential, non-fossil |
| ADPF* | MJ, net calorific value | Abiotic depletion potential, fossil |
| WDP* | m³ world eq. deprived | Water deprivation potential |
| PM | Disease incidence | Particulate matter emissions |
| IRP** | kBq U235 eq | Ionizing radiation potential |
| ETP-fw* | CTUe | Ecotoxicity, freshwater |
| HTP-c* | CTUh | Human toxicity, cancer |
| HTP-nc* | CTUh | Human toxicity, non-cancer |
| SQP* | dimensionless | Soil quality potential |

`*` = use with care (high uncertainty)
`**` = nuclear fuel cycle impacts only

## Table 2 — Resource Use Indicators (10 indicators)

| Indicator | Unit | Definition |
|-----------|------|-----------|
| PERE | MJ | Renewable primary energy excl. raw material use |
| PERM | MJ | Renewable primary energy as raw material |
| PERT | MJ | Total renewable primary energy |
| PENRE | MJ | Non-renewable primary energy excl. raw material use |
| PENRM | MJ | Non-renewable primary energy as raw material |
| PENRT | MJ | Total non-renewable primary energy |
| SM | kg | Secondary raw materials |
| RSF | MJ | Renewable secondary fuels |
| NRSF | MJ | Non-renewable secondary fuels |
| FW | m³ | Net fresh water use |

## Table 3 — Output Flows & Waste (8 indicators)

| Indicator | Unit | Definition |
|-----------|------|-----------|
| HWD | kg | Hazardous waste disposed |
| NHWD | kg | Non-hazardous waste disposed |
| RWD | kg | Radioactive waste disposed |
| CRU | kg | Components for re-use |
| MFR | kg | Materials for recycling |
| MER | kg | Materials for energy recovery |
| EEE | MJ | Exported energy, electricity |
| EEH | MJ | Exported energy, heat |

---

## Data Entry Rules

- Scientific notation required: `1.23E+03`, `5.46E-06` (3 significant figures)
- Zero values: `"0"` or `"0.00E+00"` — never leave blank
- Not declared (optional only): `"ND"`
- MND modules: fill with `"MND"` in declared-module columns
- All declared modules must have numeric values in all 3 tables
- Mandatory footnotes * and ** must appear below Table 1 verbatim

## Column Mapping

For each table row, data is collected by module:
`A1`, `A2`, `A3`, `"A1-A3"`, `C1`, `C2`, `C3`, `C4`, `D`

- A1-A3 = sum of A1+A2+A3 (verify at least for GWP)
- MND columns: show "MND" text in cell
- D column: can be negative (net benefit)
