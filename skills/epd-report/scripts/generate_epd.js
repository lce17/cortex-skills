'use strict';
/**
 * EPD Report Generator
 * Usage: node generate_epd.js <data.json>
 *
 * Reads a data JSON file and generates a formatted EPD .docx document.
 * Supports EPD International (GPI 5.0.1) and EPDItaly (Rev.7.1).
 */

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, BorderStyle, WidthType, ShadingType, VerticalAlign,
  PageBreak, UnderlineType
} = require('docx');
const fs = require('fs');
const path = require('path');

// ============================================================
// LOAD DATA FROM JSON ARGUMENT
// ============================================================
const dataFile = process.argv[2];
if (!dataFile) {
  console.error('Usage: node generate_epd.js <data.json>');
  process.exit(1);
}
if (!fs.existsSync(dataFile)) {
  console.error(`File not found: ${dataFile}`);
  process.exit(1);
}
const data = JSON.parse(fs.readFileSync(dataFile, 'utf8'));

// ============================================================
// CONSTANTS & HELPERS
// ============================================================
const NAVY   = "1F4E79";
const BLUE   = "2E75B6";
const LBLUE  = "D6E4F0";
const ALTROW = "F2F7FC";
const WHITE  = "FFFFFF";
const BORDER = "CCCCCC";
const CW     = 9638; // content width in DXA (A4 minus margins)

const cb = { style: BorderStyle.SINGLE, size: 1, color: BORDER };
const borders = { top: cb, bottom: cb, left: cb, right: cb };
const noBorder = { style: BorderStyle.NONE, size: 0, color: BORDER };
const noBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };

function txt(text, opts = {}) {
  return new TextRun({ text: String(text ?? ""), font: "Arial", size: opts.size || 18,
    bold: opts.bold || false, color: opts.color || "000000", ...opts });
}
function para(children, opts = {}) {
  return new Paragraph({ alignment: opts.align || AlignmentType.LEFT,
    spacing: { before: opts.before ?? 60, after: opts.after ?? 60 },
    children: Array.isArray(children) ? children : [children] });
}
function heading(text) {
  return new Paragraph({ spacing: { before: 240, after: 120 },
    children: [txt(text.toUpperCase(), { bold: true, color: NAVY, size: 22 })] });
}
function subheading(text) {
  return new Paragraph({ spacing: { before: 160, after: 80 },
    children: [txt(text, { bold: true, color: BLUE, size: 20 })] });
}
function body(text, opts = {}) {
  return new Paragraph({ spacing: { before: 60, after: 60 },
    children: [txt(text, { size: 20, ...opts })] });
}
function bullet(text) {
  return new Paragraph({ spacing: { before: 40, after: 40 }, indent: { left: 360 },
    children: [txt("• " + text, { size: 20 })] });
}
function spacer(pts = 120) {
  return new Paragraph({ spacing: { before: pts, after: 0 }, children: [txt("")] });
}
function pageBreak() { return new Paragraph({ children: [new PageBreak()] }); }

// Table cell helpers
function hCell(text, w, opts = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
    shading: { fill: BLUE, type: ShadingType.CLEAR },
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    verticalAlign: VerticalAlign.CENTER, columnSpan: opts.span || 1,
    children: [new Paragraph({ alignment: opts.align || AlignmentType.CENTER,
      children: [txt(text, { bold: true, color: WHITE, size: opts.size || 16 })] })] });
}
function lCell(text, w, opts = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
    shading: { fill: LBLUE, type: ShadingType.CLEAR },
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    verticalAlign: VerticalAlign.CENTER, columnSpan: opts.span || 1,
    children: [new Paragraph({ alignment: AlignmentType.LEFT,
      children: [txt(text, { bold: true, color: NAVY, size: opts.size || 18 })] })] });
}
function dCell(text, w, opts = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
    shading: opts.shade ? { fill: ALTROW, type: ShadingType.CLEAR } : undefined,
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    verticalAlign: VerticalAlign.CENTER, columnSpan: opts.span || 1, rowSpan: opts.rowSpan || 1,
    children: [new Paragraph({ alignment: opts.align || AlignmentType.LEFT,
      children: [txt(text, { size: opts.size || 18, bold: opts.bold || false, color: opts.color || "000000" })] })] });
}
function vCell(text, w, opts = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
    shading: opts.shade ? { fill: ALTROW, type: ShadingType.CLEAR } : undefined,
    margins: { top: 60, bottom: 60, left: 60, right: 60 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [txt(text ?? "0", { size: 16 })] })] });
}

// ============================================================
// SECTION BUILDERS
// ============================================================

function buildCoverPage() {
  const progInfo = data.programme === "EPDItaly"
    ? { op: "EPDItaly", pub: "EPDItaly", website: "www.epditaly.it" }
    : { op: "EPD International AB", pub: "EPD International AB", website: "www.environdec.com" };

  const banner = new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW],
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CW, type: WidthType.DXA }, borders: noBorders,
      shading: { fill: NAVY, type: ShadingType.CLEAR },
      margins: { top: 240, bottom: 240, left: 200, right: 200 },
      children: [
        new Paragraph({ alignment: AlignmentType.CENTER,
          children: [txt("ENVIRONMENTAL PRODUCT DECLARATION", { bold: true, color: WHITE, size: 28 })] }),
        spacer(80),
        new Paragraph({ alignment: AlignmentType.CENTER,
          children: [txt(data.product_name, { bold: true, color: WHITE, size: 40 })] }),
        spacer(40),
        new Paragraph({ alignment: AlignmentType.CENTER,
          children: [txt(data.production_site, { color: "D6E4F0", size: 20 })] }),
      ]
    })]})],
  });

  const compliance = new Paragraph({ spacing: { before: 160, after: 160 },
    alignment: AlignmentType.CENTER,
    children: [txt(`In accordance with ${data.standard_compliance || "ISO 14025 and EN 15804:2012+A2:2019"}`, { size: 20, color: NAVY })] });

  const w1 = Math.floor(CW * 0.45), w2 = CW - w1;
  const infoTable = new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [w1, w2],
    rows: [
      new TableRow({ children: [lCell("Programme Operator", w1), dCell(progInfo.op, w2)] }),
      new TableRow({ children: [lCell("Publisher", w1), dCell(progInfo.pub, w2)] }),
      new TableRow({ children: [lCell("Declaration Number", w1), dCell(data.declaration_number || "[待填写]", w2)] }),
      new TableRow({ children: [lCell("Registration Number", w1), dCell(data.registration_number || "[待填写]", w2)] }),
      new TableRow({ children: [lCell("Issue date", w1), dCell(data.issue_date || "[待填写]", w2)] }),
      new TableRow({ children: [lCell("Valid to", w1), dCell(data.valid_to || "[待填写]", w2)] }),
    ],
  });

  const website = new Paragraph({ spacing: { before: 120, after: 60 }, alignment: AlignmentType.CENTER,
    children: [txt(progInfo.website, { size: 18, color: BLUE })] });

  return [banner, compliance, infoTable, website];
}

function buildGeneralInfoTable() {
  const W = CW, labelW = Math.floor(W * 0.38), valueW = W - labelW;

  function sectionRow(title) {
    return new TableRow({ children: [new TableCell({ columnSpan: 2,
      width: { size: W, type: WidthType.DXA }, borders,
      shading: { fill: NAVY, type: ShadingType.CLEAR },
      margins: { top: 80, bottom: 80, left: 120, right: 120 },
      children: [new Paragraph({ children: [txt(title, { bold: true, color: WHITE, size: 20 })] })] })] });
  }
  function fieldRow(label, value) {
    return new TableRow({ children: [dCell(label, labelW, { bold: true }), dCell(value || "—", valueW)] });
  }

  const progAddress = data.programme === "EPDItaly"
    ? "EPDItaly\nVia Gaetano De Castillia n° 10 - 20124 Milano, Italy"
    : "EPD International AB\nBox 210 60, SE-100 31 Stockholm, Sweden\nE-mail: support@environdec.com";

  const liabilityText = data.programme === "EPDItaly"
    ? "The EPD Owner releases EPDItaly from any non-compliance with environmental legislation. The holder of the declaration will be responsible for the information and supporting evidence. EPDItaly accepts no responsibility for the information, data and results provided by the EPD Owner for the life cycle assessment."
    : "The EPD owner has the sole ownership, liability, and responsibility for the EPD.";

  const comparabilityText = "Environmental statements published within the same product category, but from different programmes, may not be comparable. In particular, EPDs of construction products may not be comparable if they do not comply with EN 15804:2012+A2:2019. EPDs within the same product category but published in different EPD programmes may not be comparable. For two EPDs to be comparable, they shall be based on the same PCR (including the same first-digit version number) or be based on fully aligned PCRs or versions of PCRs; cover products with identical functions, technical performances and use; have identical scope in terms of included life-cycle stages; apply identical impact assessment methods (including the same version of characterisation factors); and be valid at the time of comparison.";

  const verificationText = `The PCR review was performed by ${data.pcr_review_body || "[待填写]"}.\n\nIndependent verification of the declaration and data, carried out according to ISO 14025:2006.\nInternal ☐  External ☑\nThird-party verification carried out by: ${data.verifier_name || "[待填写]"}.\nAccredited by ${data.verifier_accreditation || "[待填写]"}.`;

  const rows = [
    sectionRow("EPD OWNER"),
    fieldRow("Name of the company", data.company_name),
    fieldRow("Registered office", data.company_address),
    fieldRow("Contacts for information on the EPD", data.company_contact),
    sectionRow("PROGRAMME OPERATOR"),
    fieldRow(data.programme === "EPDItaly" ? "EPDItaly" : "EPD International AB", progAddress),
    sectionRow("INFORMATION ON THE EPD"),
    fieldRow("Product name(s)", data.product_name),
    fieldRow("Production site(s)", data.production_site),
    fieldRow("Summary description and technical information of product(s)", data.product_description),
    fieldRow("Field of application of the product(s)", data.product_application),
    fieldRow("Type of EPD", data.epd_type),
    fieldRow("Product(s) reference standards (if any)", data.product_standards),
    fieldRow("CPC Code (number)", data.un_cpc_code),
    sectionRow("VERIFICATION INFORMATION"),
    fieldRow("PCR (title, version, date of publication or update)", data.pcr_title),
    fieldRow(`${data.programme} Regulation (version, date)`, data.epd_regulations),
    fieldRow("LCA Project Report", `${data.lca_report_title || "[待填写]"}\nRelease date: ${data.lca_report_date || "[待填写]"}`),
    fieldRow("Independent Verification Statement", verificationText),
    fieldRow("Comparability Statement", comparabilityText),
    fieldRow("Liability Statement", liabilityText),
    sectionRow("COMPANY INFORMATION"),
    fieldRow("Description of the organisation", data.company_description),
    fieldRow("Name and location of production site", `${data.company_name}\n${data.production_site}`),
    sectionRow("PRODUCT INFORMATION"),
    fieldRow("Product name", data.product_name),
    fieldRow("Product identification", data.product_identification),
    fieldRow("Product features", data.product_features),
    fieldRow("Product description", data.product_description),
  ];

  if (data.composition && data.composition.length > 0) {
    rows.push(new TableRow({ children: [
      dCell("Product composition", labelW, { bold: true }),
      new TableCell({ width: { size: valueW, type: WidthType.DXA }, borders,
        children: [
          new Paragraph({ children: [txt("Composition | Mass %", { bold: true, size: 18 })] }),
          ...data.composition.map(c => new Paragraph({ children: [txt(`${c.material} | ${c.percent}`, { size: 18 })] }))
        ] })
    ]}));
  }

  return [heading("General Information"),
    new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [labelW, valueW], rows })];
}

function buildLcaInfo() {
  const items = [heading("LCA Information")];
  items.push(body(`LCA report: ${data.lca_report_title || "[待填写]"}`, { bold: true }));
  items.push(body(`Software: ${data.lca_software || "[待填写]"}`));
  items.push(body(`LCA practitioner: ${data.lca_practitioner || "[待填写]"}`));
  items.push(body(`Declared unit: ${data.declared_unit}`));
  items.push(body(`Time representativeness: ${data.time_representativeness || "[待填写]"}`));
  items.push(body(`Type of EPD: ${data.epd_type}`));
  items.push(spacer(80));
  items.push(subheading("Description of system boundary:"));
  items.push(body(data.system_boundary));
  if (data.system_boundary_desc) {
    data.system_boundary_desc.split("\n").filter(Boolean).forEach(line => {
      items.push(line.startsWith("•") || line.startsWith("-")
        ? bullet(line.replace(/^[•\-]\s*/, "")) : body(line));
    });
  }
  items.push(spacer(80));
  if (data.goal_of_study) { items.push(subheading("Goal of study:")); items.push(body(data.goal_of_study)); }
  if (data.intended_use)  { items.push(subheading("Intended use:")); items.push(body(data.intended_use)); }
  if (data.allocation_method) { items.push(subheading("Allocation:")); items.push(body(data.allocation_method)); }
  if (data.cut_off_criteria)  { items.push(subheading("Cut-off criteria:")); items.push(body(data.cut_off_criteria)); }
  if (data.data_quality)      { items.push(subheading("Data quality:")); items.push(body(data.data_quality)); }
  if (data.databases)         { items.push(subheading("Database(s) and LCA software used:")); items.push(body(data.databases)); }
  if (data.lcia_method) {
    items.push(subheading("Life cycle impact assessment method (LCIA):"));
    items.push(body(`This study applies the ${data.lcia_method} impact assessment method.`));
  }
  if (data.electricity_gwp) {
    items.push(body(`Grid electricity GWP factor: ${data.electricity_gwp}`));
  }
  return items;
}

function buildEolTable() {
  if (!data.eol_scenario || data.eol_scenario.length === 0) return [];
  const cols = [Math.floor(CW*0.08), Math.floor(CW*0.5), Math.floor(CW*0.22), Math.floor(CW*0.2)];
  const headerRow = new TableRow({ children: [
    hCell("Scenario", cols[0]), hCell("Parameter", cols[1]), hCell("Value", cols[2]), hCell("Unit", cols[3])
  ]});
  const rows = data.eol_scenario.map((r, i) => new TableRow({ children: [
    vCell(r.module, cols[0], { shade: i%2===1 }), dCell(r.parameter, cols[1], { shade: i%2===1 }),
    vCell(r.value, cols[2], { shade: i%2===1 }), vCell(r.unit, cols[3], { shade: i%2===1 }),
  ]}));
  return [
    subheading("Table 1: Scenario and additional technical information of end-of-life stage"),
    new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: cols, rows: [headerRow, ...rows] }),
    spacer(120),
  ];
}

function buildModulesTable() {
  const cols = [Math.floor(CW*0.38), Math.floor(CW*0.2), Math.floor(CW*0.08), Math.floor(CW*0.08), Math.floor(CW*0.26)];
  const modules_def = [
    { stage: "Product Stage", modules: [
      {code:"A1",name:"Raw material supply"},{code:"A2",name:"Transport"},{code:"A3",name:"Manufacturing"}]},
    { stage: "Construction Stage", modules: [
      {code:"A4",name:"Transport from the gate to the site"},{code:"A5",name:"Assembly"}]},
    { stage: "Use Stage", modules: [
      {code:"B1",name:"Use"},{code:"B2",name:"Maintenance"},{code:"B3",name:"Repair"},
      {code:"B4",name:"Replacement"},{code:"B5",name:"Refurbishment"},
      {code:"B6",name:"Operational energy use"},{code:"B7",name:"Operational water use"}]},
    { stage: "End of Life Stage", modules: [
      {code:"C1",name:"De-construction demolition"},{code:"C2",name:"Transport"},
      {code:"C3",name:"Waste processing"},{code:"C4",name:"Disposal"}]},
    { stage: "Benefits and loads beyond the product system boundary", modules: [
      {code:"D",name:"Reuse-Recovery-Recycling potential"}]},
  ];

  const headerRow = new TableRow({ children: [
    hCell("Included modules in the life cycle assessment", cols[0]),
    hCell("Stage", cols[1]), hCell("", cols[2]), hCell("Module", cols[3]), hCell("Description", cols[4]),
  ]});

  const dataRows = [];
  let idx = 0;
  modules_def.forEach(group => {
    group.modules.forEach((mod, mi) => {
      const shade = idx % 2 === 1;
      const status = (data.modules && data.modules[mod.code]) || "MND";
      dataRows.push(new TableRow({ children: [
        mi === 0 ? new TableCell({ width: { size: cols[0], type: WidthType.DXA }, borders,
          rowSpan: group.modules.length, verticalAlign: VerticalAlign.CENTER,
          children: [new Paragraph({ alignment: AlignmentType.LEFT,
            children: [txt(group.stage, { bold: true, size: 18 })] })] }) : null,
        dCell(group.stage, cols[1], { shade }),
        vCell(status, cols[2], { shade }),
        vCell(mod.code, cols[3], { shade }),
        dCell(mod.name, cols[4], { shade }),
      ].filter(Boolean)}));
      idx++;
    });
  });

  return [
    subheading(`Table 2: Modules declared in the LCA study of ${data.product_name}`),
    new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: cols, rows: [headerRow, ...dataRows] }),
    para([txt("Note: X = Declared Module, MND = Module Not Declared", { size: 16, color: "666666" })], { before: 60, after: 120 }),
  ];
}

// Data table column widths
const DCOLS = [
  Math.floor(CW * 0.17), Math.floor(CW * 0.14),
  Math.floor(CW * 0.067), Math.floor(CW * 0.067), Math.floor(CW * 0.067),
  Math.floor(CW * 0.083),
  Math.floor(CW * 0.06), Math.floor(CW * 0.06), Math.floor(CW * 0.06), Math.floor(CW * 0.06),
  Math.floor(CW * 0.073),
];

function buildDataTableHeaderRows(tableLabel) {
  const r1 = new TableRow({ children: [
    hCell(tableLabel, DCOLS[0], { align: AlignmentType.LEFT }),
    hCell("Unit", DCOLS[1]),
    new TableCell({ columnSpan: 3, width: { size: DCOLS[2]+DCOLS[3]+DCOLS[4], type: WidthType.DXA },
      borders, shading: { fill: BLUE, type: ShadingType.CLEAR },
      margins: { top: 60, bottom: 60, left: 80, right: 80 }, verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [txt("Product stage", { bold: true, color: WHITE, size: 16 })] })] }),
    new TableCell({ columnSpan: 1, width: { size: DCOLS[5], type: WidthType.DXA },
      borders, shading: { fill: BLUE, type: ShadingType.CLEAR },
      margins: { top: 60, bottom: 60, left: 80, right: 80 }, verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [txt("Total", { bold: true, color: WHITE, size: 16 })] })] }),
    hCell("De-constr.", DCOLS[6]), hCell("Transport", DCOLS[7]),
    hCell("Waste proc.", DCOLS[8]), hCell("Disposal", DCOLS[9]),
    hCell("Reuse-Rec.-Recycl.", DCOLS[10]),
  ]});
  const r2 = new TableRow({ children: [
    hCell("", DCOLS[0]), hCell("", DCOLS[1]),
    hCell("A1", DCOLS[2]), hCell("A2", DCOLS[3]), hCell("A3", DCOLS[4]),
    hCell("A1-A3", DCOLS[5]),
    hCell("C1", DCOLS[6]), hCell("C2", DCOLS[7]), hCell("C3", DCOLS[8]), hCell("C4", DCOLS[9]),
    hCell("D", DCOLS[10]),
  ]});
  return [r1, r2];
}

function buildDataRow(indicator, unit, rowData, idx) {
  const shade = idx % 2 === 1;
  const cols = ["A1", "A2", "A3", "A1-A3", "C1", "C2", "C3", "C4", "D"];
  return new TableRow({ children: [
    dCell(indicator, DCOLS[0], { shade }),
    dCell(unit, DCOLS[1], { shade, align: AlignmentType.CENTER }),
    ...cols.map((c, ci) => vCell(rowData[c] || "0", DCOLS[ci+2], { shade }))
  ]});
}

const IMPACT_INDICATORS = [
  {key:"GWP",label:"GWP",unit:"kg CO2 eq"}, {key:"GWP, f",label:"GWP, f",unit:"kg CO2 eq"},
  {key:"GWP, b",label:"GWP, b",unit:"kg CO2 eq"}, {key:"GWP, luluc",label:"GWP, luluc",unit:"kg CO2 eq"},
  {key:"GWP, ghg",label:"GWP, ghg",unit:"kg CO2 eq"}, {key:"ODP",label:"ODP",unit:"kg CFC-11 eq"},
  {key:"AP",label:"AP",unit:"mol H+ eq"}, {key:"EP, f",label:"EP, f",unit:"kg P eq"},
  {key:"EP, m",label:"EP, m",unit:"kg N eq"}, {key:"EP, t",label:"EP, t",unit:"mol N eq"},
  {key:"POCP",label:"POCP",unit:"kg NMVOC eq"}, {key:"ADPE*",label:"ADPE*",unit:"kg Sb eq"},
  {key:"ADPF*",label:"ADPF*",unit:"MJ, net calorific value"}, {key:"WDP*",label:"WDP*",unit:"m³ world eq. deprived"},
  {key:"PM",label:"PM",unit:"Disease incidence"}, {key:"IRP**",label:"IRP**",unit:"kBq U235 eq"},
  {key:"ETP-fw*",label:"ETP-fw*",unit:"CTUe"}, {key:"HTP-c*",label:"HTP-c*",unit:"CTUh"},
  {key:"HTP-nc*",label:"HTP-nc*",unit:"CTUh"}, {key:"SQP*",label:"SQP*",unit:"dimensionless"},
];
const RESOURCE_INDICATORS = [
  {key:"PERE",label:"PERE",unit:"MJ"}, {key:"PERM",label:"PERM",unit:"MJ"},
  {key:"PERT",label:"PERT",unit:"MJ"}, {key:"PENRE",label:"PENRE",unit:"MJ"},
  {key:"PENRM",label:"PENRM",unit:"MJ"}, {key:"PENRT",label:"PENRT",unit:"MJ"},
  {key:"SM",label:"SM",unit:"kg"}, {key:"RSF",label:"RSF",unit:"MJ"},
  {key:"NRSF",label:"NRSF",unit:"MJ"}, {key:"FW",label:"FW",unit:"m³"},
];
const WASTE_INDICATORS = [
  {key:"HWD",label:"HWD",unit:"kg"}, {key:"NHWD",label:"NHWD",unit:"kg"},
  {key:"RWD",label:"RWD",unit:"kg"}, {key:"CRU",label:"CRU",unit:"kg"},
  {key:"MFR",label:"MFR",unit:"kg"}, {key:"MER",label:"MER",unit:"kg"},
  {key:"EEE",label:"EEE",unit:"MJ"}, {key:"EEH",label:"EEH",unit:"MJ"},
];

const IMPACT_ACRONYMS = [
  {abbr:"GWP",def:"Climate change: global warming potential, total (GWP100)"},
  {abbr:"GWP, f",def:"Climate change: global warming potential, fossil (GWP100)"},
  {abbr:"GWP, b",def:"Climate change: global warming potential, biogenic (GWP100)"},
  {abbr:"GWP, luluc",def:"Climate change: land use and land use change-GWP (GWP100)"},
  {abbr:"GWP, ghg",def:"Climate change: GWP excl. biogenic uptake, emission and storage (GWP100)"},
  {abbr:"ODP",def:"Ozone depletion potential"},
  {abbr:"AP",def:"Acidification potential, Accumulate Exceedance"},
  {abbr:"EP, f",def:"Eutrophication potential, fraction of nutrients reaching freshwater end compartment"},
  {abbr:"EP, m",def:"Eutrophication potential, fraction of nutrients reaching marine end compartment"},
  {abbr:"EP, t",def:"Eutrophication potential, Accumulate Exceedance"},
  {abbr:"POCP",def:"Formation potential of tropospheric ozone"},
  {abbr:"ADPE",def:"Abiotic depletion potential for non-fossil resources: minerals & metals"},
  {abbr:"ADPF",def:"Abiotic depletion potential for fossil resources"},
  {abbr:"WDP",def:"Water (user) deprivation potential, deprivation-weighted water consumption"},
  {abbr:"PM",def:"Potential incidence of disease due to PM emissions"},
  {abbr:"IRP",def:"Ionizing radiation, potential human exposure efficiency relative to U235"},
  {abbr:"ETP-fw",def:"Potential comparative toxic unit for ecosystems: fresh water"},
  {abbr:"HTP-c",def:"Potential comparative toxic unit for humans: cancer effects"},
  {abbr:"HTP-nc",def:"Potential comparative toxic unit for humans: non-cancer effects"},
  {abbr:"SQP",def:"Land use related impacts: potential soil quality index"},
];
const RESOURCE_ACRONYMS = [
  {abbr:"PERE",def:"Use of renewable primary energy excl. renewable primary energy used as raw materials"},
  {abbr:"PERM",def:"Use of renewable primary energy resources used as raw materials"},
  {abbr:"PERT",def:"Total use of renewable primary energy resources"},
  {abbr:"PENRE",def:"Use of non-renewable primary energy excl. non-renewable used as raw materials"},
  {abbr:"PENRM",def:"Use of non-renewable primary energy resources used as raw materials"},
  {abbr:"PENRT",def:"Total use of non-renewable primary energy resources"},
  {abbr:"SM",def:"Use of secondary raw materials"},
  {abbr:"RSF",def:"Use of renewable secondary fuels"},
  {abbr:"NRSF",def:"Use of non-renewable secondary fuels"},
  {abbr:"FW",def:"Use of net fresh water"},
];
const WASTE_ACRONYMS = [
  {abbr:"HWD",def:"Hazardous waste disposed"},
  {abbr:"NHWD",def:"Non-hazardous waste disposed"},
  {abbr:"RWD",def:"Radioactive waste disposed"},
  {abbr:"CRU",def:"Components for re-use"},
  {abbr:"MFR",def:"Materials for recycling"},
  {abbr:"MER",def:"Materials for energy recovery"},
  {abbr:"EEE",def:"Exported energy, electricity"},
  {abbr:"EEH",def:"Exported energy, heat"},
];

function buildAcronymBlock(acronyms) {
  const colW = Math.floor(CW / 4);
  const pairs = [];
  for (let i = 0; i < acronyms.length; i += 2) pairs.push([acronyms[i], acronyms[i+1]]);
  const rows = pairs.map((pair, pi) => {
    const shade = pi % 2 === 1;
    const l = pair[0] || {abbr:"",def:""}, r = pair[1] || {abbr:"",def:""};
    return new TableRow({ children: [
      dCell(l.abbr, colW, { shade, bold: true }), dCell(l.def, colW, { shade }),
      dCell(r.abbr, colW, { shade, bold: true }), dCell(r.def, colW, { shade }),
    ]});
  });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [colW,colW,colW,colW], rows });
}

function buildDataTable(tableNum, tableTitle, tableLabel, indicators, tableData, acronyms) {
  const headerRows = buildDataTableHeaderRows(tableLabel);
  const dataRows = indicators.map((ind, i) => buildDataRow(ind.label, ind.unit, (tableData && tableData[ind.key]) || {}, i));
  return [
    subheading(`Table ${tableNum}: ${tableTitle} (${data.declared_unit})`),
    new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: DCOLS, rows: [...headerRows, ...dataRows] }),
    para([txt("* The results of this environmental impact indicator shall be used with care as the uncertainties on these results are high or as there is limited experience with the indicator.", {size:16,color:"444444"})], {before:60,after:40}),
    para([txt("** This impact category deals mainly with the eventual impact of low-dose ionizing radiation on human health of the nuclear fuel cycle. It does not consider effects due to possible nuclear accidents, occupational exposure nor due to radioactive waste disposal in underground facilities.", {size:16,color:"444444"})], {before:0,after:80}),
    subheading("Acronyms"),
    buildAcronymBlock(acronyms),
    spacer(120),
  ];
}

function buildReferences() {
  const items = [heading("References")];
  (data.references || []).forEach((ref, i) => {
    items.push(new Paragraph({ spacing: { before: 60, after: 60 }, indent: { hanging: 280, left: 280 },
      children: [txt(`${i+1}. ${ref}`, { size: 20 })] }));
  });
  return items;
}

// ============================================================
// ASSEMBLE & WRITE
// ============================================================
async function main() {
  const allContent = [
    ...buildCoverPage(), pageBreak(),
    ...buildGeneralInfoTable(), pageBreak(),
    ...buildLcaInfo(), spacer(120),
    ...buildEolTable(),
    ...buildModulesTable(), pageBreak(),
    heading("Environmental Performance"),
    body("The environmental performance results are relative expressions and do not predict impacts on category endpoints, the exceeding of thresholds, safety margins or risks."),
    body("The results of the end-of-life stage (module C) should be considered when using the results of the production stage (modules A1-A3)."),
    spacer(80),
    ...buildDataTable(3, "Results of environmental impacts by stage", "Impact Indicators", IMPACT_INDICATORS, data.impact, IMPACT_ACRONYMS),
    ...buildDataTable(4, "Results of resource use by stage", "Resource Use Indicators", RESOURCE_INDICATORS, data.resources, RESOURCE_ACRONYMS),
    ...buildDataTable(5, "Results of output flows and waste categories by stage", "Output Flows & Waste", WASTE_INDICATORS, data.waste, WASTE_ACRONYMS),
    pageBreak(),
    ...buildReferences(),
  ];

  const doc = new Document({ sections: [{ properties: {
    page: { size: { width: 11906, height: 16838 }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } }
  }, children: allContent }] });

  const safeName = s => String(s || "").replace(/[^a-zA-Z0-9_\-]/g, '_').slice(0, 30);
  const outName = `EPD_${safeName(data.company_name)}_${safeName(data.product_name)}_${data.issue_date || "draft"}.docx`;
  const outPath = path.join(process.cwd(), outName);

  const buffer = await Packer.toBuffer(doc);
  fs.writeFileSync(outPath, buffer);
  console.log("EPD generated:", outPath);
}

main().catch(err => { console.error(err); process.exit(1); });
