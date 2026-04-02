'use strict';
/**
 * prepare_epd_data.js
 * Reads flat_input.json and writes data.json for use by generate_epd.js.
 *
 * Usage: node prepare_epd_data.js [--input=flat_input.json]
 *
 * flat_input.json uses snake_case indicator names and lowercase module keys:
 *   "impact": { "gwp": {"a1":"1.23E+03","a1_a3":"1.23E+03"}, "gwp_f": {...} }
 * Supported module keys: a1, a2, a3, a1_a3, c1, c2, c3, c4, d
 */

const fs = require('fs');
const path = require('path');

const INDICATOR_KEY_MAP = {
  // Impact (Table 1)
  gwp:'GWP', gwp_f:'GWP, f', gwp_b:'GWP, b', gwp_luluc:'GWP, luluc', gwp_ghg:'GWP, ghg',
  odp:'ODP', ap:'AP', ep_f:'EP, f', ep_m:'EP, m', ep_t:'EP, t', pocp:'POCP',
  adpe:'ADPE*', adpf:'ADPF*', wdp:'WDP*', pm:'PM', irp:'IRP**',
  etp_fw:'ETP-fw*', htp_c:'HTP-c*', htp_nc:'HTP-nc*', sqp:'SQP*',
  // Resources (Table 2)
  pere:'PERE', perm:'PERM', pert:'PERT', penre:'PENRE', penrm:'PENRM', penrt:'PENRT',
  sm:'SM', rsf:'RSF', nrsf:'NRSF', fw:'FW',
  // Waste (Table 3)
  hwd:'HWD', nhwd:'NHWD', rwd:'RWD', cru:'CRU', mfr:'MFR', mer:'MER', eee:'EEE', eeh:'EEH',
};

const MODULE_KEY_MAP = {
  a1:'A1', a2:'A2', a3:'A3', a1_a3:'A1-A3',
  c1:'C1', c2:'C2', c3:'C3', c4:'C4', d:'D',
};

const SCALAR_FIELDS = [
  'programme','company_name','company_address','company_contact','company_description',
  'product_name','production_site','declaration_number','registration_number',
  'issue_date','valid_to','standard_compliance','product_identification',
  'product_description','product_application','product_standards','un_cpc_code',
  'product_features','pcr_title','pcr_review_body','epd_regulations',
  'lca_report_title','lca_report_date','verifier_name','verifier_accreditation',
  'lca_software','lca_practitioner','declared_unit','time_representativeness',
  'epd_type','system_boundary','system_boundary_desc','goal_of_study','intended_use',
  'allocation_method','cut_off_criteria','data_quality','databases','lcia_method',
  'electricity_gwp',
];

function mapTable(flatTable) {
  if (!flatTable || typeof flatTable !== 'object') return {};
  const result = {};
  for (const [flatInd, modules] of Object.entries(flatTable)) {
    const genKey = INDICATOR_KEY_MAP[flatInd.toLowerCase()];
    if (!genKey) { console.warn(`  Warning: unknown indicator "${flatInd}" — skipped`); continue; }
    const mappedModules = {};
    for (const [flatMod, val] of Object.entries(modules)) {
      const genMod = MODULE_KEY_MAP[flatMod.toLowerCase()];
      if (!genMod) { console.warn(`  Warning: unknown module "${flatMod}" under "${flatInd}" — skipped`); continue; }
      mappedModules[genMod] = val;
    }
    result[genKey] = mappedModules;
  }
  return result;
}

function main() {
  const inputArg = process.argv.find(a => a.startsWith('--input='));
  const inputFile = inputArg
    ? path.resolve(inputArg.replace('--input=', ''))
    : path.join(process.cwd(), 'flat_input.json');

  if (!fs.existsSync(inputFile)) {
    console.error(`Error: input file not found: ${inputFile}`);
    console.error('Create flat_input.json in the current directory or pass --input=<path>.');
    process.exit(1);
  }

  console.log(`Reading: ${inputFile}`);
  const flat = JSON.parse(fs.readFileSync(inputFile, 'utf-8'));

  const data = {};
  for (const field of SCALAR_FIELDS) {
    if (flat[field] !== undefined) data[field] = flat[field];
  }
  if (flat.composition) data.composition = flat.composition;
  data.eol_scenario = flat.eol_scenario || null;
  if (flat.modules)    data.modules    = flat.modules;
  if (flat.references) data.references = flat.references;

  data.impact    = mapTable(flat.impact    || {});
  data.resources = mapTable(flat.resources || {});
  data.waste     = mapTable(flat.waste     || {});

  const outputFile = path.join(process.cwd(), 'data.json');
  fs.writeFileSync(outputFile, JSON.stringify(data, null, 2), 'utf-8');
  console.log(`data.json written: ${outputFile}`);
  console.log(`  Impact indicators:   ${Object.keys(data.impact).length}`);
  console.log(`  Resource indicators: ${Object.keys(data.resources).length}`);
  console.log(`  Waste indicators:    ${Object.keys(data.waste).length}`);
  console.log('Done. Run: node generate_epd.js');
}

main();
