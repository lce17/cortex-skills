# LCA Data Format Reference

## Contents
- [ILCD XML Structure](#ilcd-xml-structure)
- [openLCA JSON-LD Structure](#openlca-json-ld-structure)
- [TIDAS JSON Structure](#tidas-json-structure)
- [Validation Rules](#validation-rules)

---

## ILCD XML Structure

An ILCD package contains 7 dataset types:

```
ILCD/
├── processes/       ← Unit/system processes (the main datasets)
│   └── {uuid}.xml      inputs & outputs (exchanges), geography, time
├── flows/           ← Material/energy/emission flows
│   └── {uuid}.xml      name, CAS number, flow type, properties
├── flowproperties/  ← Quantity types (mass, energy, volume)
├── unitgroups/      ← Unit definitions (kg, MJ, m³)
├── sources/         ← Literature references
├── contacts/        ← Organizations/people
└── lciamethods/     ← Impact assessment methods (GWP factors)
```

Processes reference Flows by UUID. Flows reference FlowProperties. FlowProperties reference UnitGroups. This forms a reference chain that must be valid for the package to be complete.

## openLCA JSON-LD Structure

```
├── olca-schema.json      ← Version metadata {"version": 2}
├── processes/             ← Process datasets
│   └── {uuid}.json           exchanges[], location, processType
├── flows/                 ← Flow datasets
│   └── {uuid}.json           flowType, flowProperties[]
├── flow_properties/       ← FlowProperty datasets
├── unit_groups/           ← UnitGroup datasets
├── lcia_categories/       ← Impact categories
├── lcia_methods/          ← Impact methods
├── actors/                ← Contact/organization
├── sources/               ← Literature references
└── locations/             ← Geographic locations
```

Key differences from ILCD: uses `@id`/`@type` (JSON-LD style), `isInput` boolean instead of `exchangeDirection`, `isQuantitativeReference` flag on exchanges.

## TIDAS JSON Structure

TIDAS uses a directory structure similar to openLCA but with different field conventions:
- Root key matches category (processDataSet, flowDataSet, etc.)
- Filename UUID must match content UUID
- Language constraints: zh text must contain Chinese characters, en text must not

## Validation Rules

### All formats
- Valid UUID format (8-4-4-4-12 hex pattern)
- Required fields present (name, UUID/ID)
- File parseable (valid XML/JSON)

### ILCD XML
- UUID exists in each dataset
- Process has baseName
- Process has exchanges with direction (Input/Output)
- Flow has baseName and typeOfDataSet

### openLCA JSON-LD
- @id and @type fields present
- name field present
- Process has exchanges with quantitative reference
- Exchange has flow reference
- Flow has flowType

### TIDAS JSON
- Root key matches category
- Filename UUID matches content UUID
- Language constraints enforced
