---
name: epd-report
description: 'Generates EPD (Environmental Product Declaration) reports as .docx files compliant with EPD International (GPI 5.0.1) or EPDItaly (Rev.7.1). Triggers on "EPD", "environmental product declaration", "EPD报告", "环境产品声明", "EPD International", "EPDItaly", or requests to produce a Type III environmental declaration. Does NOT trigger for general LCA queries, CBAM, or carbon footprint calculations without explicit EPD output request.'
---

# EPD Report Generation

Generates a formatted, professional EPD Word document (.docx) from product LCA data.

## Supported Programmes

| Programme | Standard | Key Doc |
|-----------|----------|---------|
| EPD International | ISO 14025, EN 15804:2012+A2:2019 | GPI v5.0.1 |
| EPDItaly | ISO 14025, EN 15804:2012+A2:2019 | Regulations Rev.7.1 |

## Workflow

```
Gather data → Build data.json → node generate_epd.js data.json → present_files
```

Use `TodoWrite` for each step.

### 1. Gather Input Data

Accept data from any source:
- **XLSX upload**: Read with pandas or openpyxl; look for sheets like "产品信息", "LCIA结果", "基本信息"
- **User description**: Ask for required fields if missing
- **Mixed**: Combine file data with user-supplied values

Ask the user which programme to use if not stated: **EPD International** or **EPDItaly**.

### 2. Required Fields (Minimum Viable EPD)

| Field | Description |
|-------|-------------|
| `programme` | `"EPD International"` or `"EPDItaly"` |
| `company_name` | EPD owner / manufacturer name |
| `product_name` | Declared product name |
| `production_site` | Country / city of production |
| `declared_unit` | e.g. `"1 kg 产品名"` |
| `issue_date` | YYYY-MM-DD |
| `valid_to` | YYYY-MM-DD (typically 5 years later) |
| `system_boundary` | e.g. `"Cradle-to-gate (A1-A3)"` |
| `gwp_total` | GWP total A1-A3 value (kg CO2-eq) |

All other fields default to `"[待填写]"` placeholder text — the document remains valid structure.

### 3. Build data.json

Write a JSON file in the working directory with this schema. Use `null` / `"ND"` / `"MND"` for missing values — **never omit keys**:

```json
{
  "programme": "EPD International",
  "company_name": "...",
  "company_address": "...",
  "company_contact": "...",
  "company_description": "...",
  "product_name": "...",
  "production_site": "CN",
  "declaration_number": "[待填写]",
  "registration_number": "[待填写]",
  "issue_date": "YYYY-MM-DD",
  "valid_to": "YYYY-MM-DD",
  "standard_compliance": "ISO 14025 and EN 15804:2012+A2:2019",
  "product_identification": "...",
  "product_description": "...",
  "product_application": "...",
  "product_standards": "[待填写]",
  "un_cpc_code": "...",
  "product_features": "[待填写]",
  "pcr_title": "PCR 2019:14 ...",
  "pcr_review_body": "[待填写]",
  "epd_regulations": "GPI 5.0.1 (2025-02-27)",
  "lca_report_title": "[待填写]",
  "lca_report_date": "[待填写]",
  "verifier_name": "[待填写]",
  "verifier_accreditation": "[待填写]",
  "lca_software": "[待填写]",
  "lca_practitioner": "[待填写]",
  "declared_unit": "1 kg ...",
  "time_representativeness": "[待填写]",
  "epd_type": "Single product EPD",
  "system_boundary": "Cradle-to-gate (A1-A3)",
  "system_boundary_desc": "• A1: ...\n• A2: ...\n• A3: ...",
  "goal_of_study": "...",
  "intended_use": "...",
  "allocation_method": "Cut-off by classification",
  "cut_off_criteria": "...",
  "data_quality": "...",
  "databases": "HiQLCD v1.4.0; Ecoinvent v3.12.0",
  "lcia_method": "EF 3.1",
  "electricity_gwp": "0.192 kg CO2-eq/kWh",
  "composition": [
    { "material": "Material name", "percent": "xx% (x.xx kg/kg)" }
  ],
  "eol_scenario": null,
  "modules": {
    "A1": "X", "A2": "X", "A3": "X",
    "A4": "MND", "A5": "MND",
    "B1": "MND", "B2": "MND", "B3": "MND", "B4": "MND", "B5": "MND", "B6": "MND", "B7": "MND",
    "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND",
    "D": "MND"
  },
  "references": [
    "EN 15804:2012+A2:2019. ...",
    "ISO 14025:2006. ...",
    "PCR 2019:14 ..."
  ],
  "impact": {
    "GWP":        { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "3.61E+00", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "GWP, f":     { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "GWP, b":     { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "GWP, luluc": { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "GWP, ghg":   { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "ODP":        { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "AP":         { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "EP, f":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "EP, m":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "EP, t":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "POCP":       { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "ADPE*":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "ADPF*":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "WDP*":       { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PM":         { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "IRP**":      { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "ETP-fw*":    { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "HTP-c*":     { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "HTP-nc*":    { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "SQP*":       { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" }
  },
  "resources": {
    "PERE":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PERM":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PERT":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PENRE": { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PENRM": { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "PENRT": { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "SM":    { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "RSF":   { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "NRSF":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "FW":    { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" }
  },
  "waste": {
    "HWD":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "NHWD": { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "RWD":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "CRU":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "MFR":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "MER":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "EEE":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" },
    "EEH":  { "A1": "ND", "A2": "ND", "A3": "ND", "A1-A3": "ND", "C1": "MND", "C2": "MND", "C3": "MND", "C4": "MND", "D": "MND" }
  }
}
```

### 4. Generate the EPD Document

```bash
node ${CLAUDE_SKILL_DIR}/scripts/generate_epd.js data.json
```

The script reads `data.json` from the path provided and writes:
`EPD_<company>_<product>_<date>.docx` in the current working directory.

**Dependency**: `npm install -g docx` (or local install). Check with `node -e "require('docx')"`.

### 5. Deliver

```bash
# Optional: convert to PDF
python scripts/office/soffice.py --headless --convert-to pdf output.docx
```

Use `present_files` to show `.docx` (and `.pdf` if generated).

---

## Data Extraction from XLSX

Common sheet patterns in LCA result files:

| Sheet name pattern | Fields to extract |
|---|---|
| 产品信息 / 基本信息 / Product Info | company_name, product_name, declared_unit |
| LCIA结果 / 环境影响 / Impact | GWP values → `impact.GWP.A1-A3` etc. |
| 物料组成 / 原材料 / Composition | composition array |
| 系统边界 / System Boundary | system_boundary, modules |

Use pandas:
```python
import pandas as pd
xls = pd.ExcelFile("input.xlsx")
print(xls.sheet_names)
df = pd.read_excel("input.xlsx", sheet_name=0, header=None)
```

---

## Module Status Rules

| Code | Meaning | When to use |
|------|---------|-------------|
| `"X"` | Declared | Module included in LCA scope |
| `"ND"` | Not Declared | Module exists but data not provided |
| `"MND"` | Module Not Declared | Module excluded from scope entirely |

For cradle-to-gate (A1-A3): set A1/A2/A3 = `"X"`, all others = `"MND"`.

---

## Programme Differences

| Aspect | EPD International | EPDItaly |
|--------|-------------------|----------|
| Operator | EPD International AB | ICMQ S.p.A. |
| Website | www.environdec.com | www.epditaly.it |
| Governing doc | GPI v5.0.1 | Regulations Rev.7.1 |
| Liability | EPD owner sole responsibility | EPDItaly released from liability |
| Eco Platform | Optional | Required for EN 15804 products |

The generator script handles both programmes — set `data.programme` accordingly.

---

## Template Reference

Full field schemas are in:
- `${CLAUDE_SKILL_DIR}/templates/epd_international_template.json` — EPD International GPI 5.0.1
- `${CLAUDE_SKILL_DIR}/templates/epditaly_template.json` — EPDItaly Rev.7.1

Consult these to determine which fields are required vs optional for each programme.

---

## Common Issues

| Problem | Fix |
|---------|-----|
| `Cannot find module 'docx'` | `npm install -g docx` |
| Table rendering broken | Ensure `columnWidths` sum equals table width in DXA |
| Missing GWP value | Check LCIA sheet; use `"ND"` if not available |
| EPDItaly vs International mismatch | Set `programme` field correctly in data.json |
