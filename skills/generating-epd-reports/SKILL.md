---
name: generating-epd-reports
description: "Use this skill whenever the user wants to generate an EPD (Environmental Product Declaration) report or Word document. Trigger on: 'EPD report', 'EPD generation', 'generate EPD', '生成EPD', 'EPD文件', 'EPD报告', '环境产品声明', 'EPD declaration', 'create EPD', 'write EPD', '做EPD'. Also trigger when the user uploads LCA result data (GWP values, impact indicators, resource use, waste flows) and wants a formal environmental declaration. Supports EPD International (GPI 5.0.1) and EPDItaly (Rev 7.1), following ISO 14025 and EN 15804:2012+A2:2019. Make sure to use this skill whenever a user asks to document LCA results or create an environmental declaration, even without saying EPD explicitly."
license: Proprietary
---

# EPD Report Generation Skill

Generates a professional Environmental Product Declaration (EPD) as Word (.docx) + PDF, compliant with ISO 14025, EN 15804:2012+A2:2019, EPD International GPI 5.0.1, and EPDItaly Regulations Rev 7.1.

**Load the `docx` skill before generating any file.**

---

## OUTPUT LANGUAGE

**All content inside the generated .docx (and PDF) output files must be in English — no exceptions.**

This applies to every text field in the `data` object before running the script:
- `company_name`, `company_address`, `company_description`, `company_contact` → English
- `product_name`, `product_description`, `product_application`, `product_standards`, `product_features` → English
- `system_boundary`, `system_boundary_desc`, `goal_of_study`, `allocation_method`, `cut_off_criteria`, `data_quality` → English
- `verifier_name`, `pcr_title`, `lca_report_title`, `lca_practitioner` → English
- Composition material names, EOL scenario parameter descriptions → English

**If the user provides any information in Chinese or another language, translate it to English before populating the `data` object.** The user may communicate with you in any language — that is fine — but every string written into the Word document must be English.

For company names: use the company's official English trading name if available (e.g. "上海宝武钢铁" → "Baoshan Iron & Steel Co., Ltd."). For places, use standard English romanisation (e.g. "上海" → "Shanghai").

---

## CORE IDEA

An EPD communicates a product's environmental footprint following strict programme rules. Your job:
1. Confirm programme and scope upfront
2. Extract data from uploaded files first, then ask for the rest in batches
3. Translate all field values to English, then fill the generation script's `data` object and run it — do not write a new script
4. Deliver .docx + .pdf

Never ask for information you can auto-fill. Never generate until all mandatory data is confirmed.

---

## WORKFLOW

```
Phase 0 → Scope (3 questions: programme / PCR / boundary)
Phase 1 → Parse uploaded files
Phase 2 → Collect remaining mandatory fields (batched)
Phase 3 → Validate
Phase 4 → Generate .docx → .pdf
Phase 5 → Deliver
```

---

## PHASE 0: SCOPE CONFIRMATION

Ask these upfront in one AskUserQuestion call. Skip any already answered.

**Q1 — Programme Operator**
"您的产品主要销往哪个市场？EPD 注册在哪个运营方？"
- EPD International — 全球，www.environdec.com，注册号 EPD-IES-XXXXXXX:XXX
- EPDItaly — 意大利/欧洲，www.epditaly.it，注册号 EPDITALYXXXX
- 尚未确定 → 推荐全球选 EPD International，意大利/欧洲选 EPDItaly

**Q2 — PCR**
"是否已确定适用的 PCR 编号？"
- 已确定 → 提供编号、版本、日期
- 未确定，请帮助推荐 → 根据产品类别推荐
- 使用 EN 15804 作核心 PCR → 适用建筑产品

Common PCRs: EN 15804+A2:2019（建筑产品通用），PCR 2019:14（钢铁），PCR 2012:01（水泥）.

**Q3 — System Boundary**
"需要覆盖哪些生命周期模块？"
- 摇篮到大门 A1-A3 — 生产阶段（最常见）
- A1-A3 + C1-C4 + D — 生产 + 寿命终止 + 超出边界
- A1-A4 — 含运输到施工现场
- 全生命周期 A1-C4,D — 含使用阶段
- 自定义 → 逐模块确认

**Q4 — EPD Type (EPDItaly only)**
"EPD 类型？" → 特定产品 / 平均产品 / 行业 EPD

---

## PHASE 1: PARSE UPLOADED FILES

Check for uploaded files before asking anything:
- Excel/CSV → extract LCA values, product info, company data
- PDF (LCA report) → extract boundary, declared unit, allocation, data quality
- Previous EPD → reuse all reusable fields

Note what was found vs what is still missing.

---

## PHASE 2: COLLECT MISSING FIELDS

Only ask for mandatory fields not yet obtained. Batch related fields — never one at a time.

### Auto-fill (never ask the user):

| Field | Auto value |
|-------|-----------|
| valid_to | issue_date + 5 years |
| standard_compliance | "ISO 14025 and EN 15804:2012+A2:2019" |
| epd_regulations | "GPI 5.0.1 (2025-02-27)" or "EPDItaly Regulations Rev 7.1" |
| lcia_method | "EF 3.1" |
| Module grid | Derived from Q3 |
| Comparability statement | Verbatim from references/legal_texts.md |
| Liability statement | Verbatim from references/legal_texts.md (programme-specific) |
| Footnotes (* and **) | Verbatim from references/legal_texts.md |
| Standard references | ISO 14025, EN 15804, ISO 14040, ISO 14044 |
| Programme operator address | From references/legal_texts.md |

### Mandatory fields to collect:

**Cover & Identity**
- company_name, product_name, production_site
- declaration_number (client-assigned), registration_number (operator-assigned)
- issue_date (YYYY-MM-DD)

**Product**
- product_description, product_application
- product_composition (material name + mass%)

**Verification & PCR**
- pcr_title (title + version + date), pcr_review_body
- lca_report_title (+ version), lca_report_date
- verifier_name (+ organisation), verifier_accreditation

**LCA Study**
- declared_unit, time_representativeness
- system_boundary (brief), system_boundary_desc (per-module detail)
- goal_of_study, allocation_method, cut_off_criteria
- data_quality, databases, lca_software, lca_practitioner

**Environmental Performance Data — 38 indicators**

Read references/indicators.md for the full list. Collect values for all declared modules.

Table 1 (20 impact indicators): GWP, "GWP, f", "GWP, b", "GWP, luluc", "GWP, ghg", ODP, AP, "EP, f", "EP, m", "EP, t", POCP, ADPE*, ADPF*, WDP*, PM, IRP**, ETP-fw*, HTP-c*, HTP-nc*, SQP*

> **flat_input.json key format** (snake_case, no spaces/commas): `gwp`, `gwp_f`, `gwp_b`, `gwp_luluc`, `gwp_ghg`, `odp`, `ap`, `ep_f`, `ep_m`, `ep_t`, `pocp`, `adpe`, `adpf`, `wdp`, `pm`, `irp`, `etp_fw`, `htp_c`, `htp_nc`, `sqp` — for modules: `a1`, `a2`, `a3`, `a1_a3`, `c1`–`c4`, `d`
Table 2 (10 resource): PERE, PERM, PERT, PENRE, PENRM, PENRT, SM, RSF, NRSF, FW
Table 3 (8 output/waste): HWD, NHWD, RWD, CRU, MFR, MER, EEE, EEH

Data rules: scientific notation 3 sig figs (1.23E+03), zero = "0", optional undeclared = "ND", MND column = "MND" everywhere. Never leave cells blank.

If the user has an LCA export file, ask for upload — avoids manual entry of 38+ values.

---

## PHASE 3: VALIDATE

- [ ] All mandatory identity fields present
- [ ] declared_unit and system_boundary stated
- [ ] pcr_title and verifier_name present
- [ ] valid_to = issue_date + 5 years
- [ ] All 17 modules marked X or MND
- [ ] All X modules have values in all 3 tables, no blanks
- [ ] EPDItaly: EPD type declared; EPD International: reg. no. starts with EPD-IES-
- [ ] **All string fields in data object are in English** (no Chinese or other non-English text)

---

## PHASE 4: GENERATE

### 4.1 Load docx skill

### 4.2 Read references
- references/legal_texts.md — verbatim legal texts, never paraphrase
- references/indicators.md — indicator definitions

### 4.3 Use the generation scripts

Read scripts/generate_epd.js and scripts/prepare_epd_data.js. Do not create new scripts — they already contain all EN 15804-required footnotes, legal texts, comparability statement, and acronym blocks.

**IMPORTANT: Never construct the data JSON by hand.** Use the flat-input workflow below to avoid silent key mismatches (e.g. "GWP, f" vs "GWP_f").

Correct procedure:
1. Copy scripts/generate_epd.js, scripts/prepare_epd_data.js, and scripts/package.json to the output directory
2. In the output directory, run: `npm install`
3. Create flat_input.json with all collected values — use snake_case indicator names and lowercase module keys:
   - Indicator names: `gwp`, `gwp_f`, `gwp_b`, `gwp_luluc`, `gwp_ghg`, `odp`, `ap`, `ep_f`, `ep_m`, `ep_t`, `pocp`, `adpe`, `adpf`, `wdp`, `pm`, `irp`, `etp_fw`, `htp_c`, `htp_nc`, `sqp`, `pere`, `perm`, `pert`, `penre`, `penrm`, `penrt`, `sm`, `rsf`, `nrsf`, `fw`, `hwd`, `nhwd`, `rwd`, `cru`, `mfr`, `mer`, `eee`, `eeh`
   - Module keys: `a1`, `a2`, `a3`, `a1_a3`, `c1`, `c2`, `c3`, `c4`, `d`
4. **Before writing flat_input.json: verify every string value is in English.** Translate any Chinese text now.
5. Run: `node prepare_epd_data.js` — converts flat_input.json → data.json with the correct generator keys
6. Confirm data.json was written without warnings
7. Run: `node generate_epd.js`

Output filename: EPD_[CompanyName]_[ProductName]_[IssueDate].docx

The script generates: cover page, general info, LCA info, EOL scenario (if C modules), modules grid, 3 indicator tables with footnotes, references.

### 4.4 Convert to PDF
Load pdf skill, convert with same base filename.

---

## PHASE 5: DELIVER

Present both files (use present_files if available). Report paths. Summarise: programme, product, modules, date. Offer: adjust and regenerate.

---

## PROGRAMME REFERENCE

| | EPD International | EPDItaly |
|---|---|---|
| Operator | EPD International AB | ICMQ S.p.A. |
| Website | www.environdec.com | www.epditaly.it |
| Reg. format | EPD-IES-XXXXXXX:XXX | EPDITALYXXXX |
| Date format | YYYY-MM-DD | DD/MM/YYYY |
| Regulation | GPI 5.0.1 (2025-02-27) | Rev 7.1 (2025-09-05) |
| Verifier | Independent verifier | VVB (ACCREDIA) |
| Updates | Updatable (same reg. no.) | Re-verification required |
| Digitisation | Recommended | Mandatory (EN 15804) |

Legal texts → references/legal_texts.md | Indicators → references/indicators.md
