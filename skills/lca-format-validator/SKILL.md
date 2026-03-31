---
name: lca-format-validator
description: 'Parses, validates, and converts LCA data packages — ILCD XML, openLCA JSON-LD, and TIDAS JSON. Use this skill whenever the user uploads a .zip file containing LCA datasets, asks to check or validate a data package, convert between ILCD and JSON-LD formats, or inspect what processes and flows are inside a package.'
---

# LCA Format Validator

Parse, validate, and convert LCA data packages using the bundled toolkit script.

## Toolkit

All operations go through one script: `${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py`

```bash
# Parse: show what's inside a data package
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py parse <path-to-zip-or-dir>

# Validate: check structure, required fields, UUID format, cross-references
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py validate <path-to-zip-or-dir>

# Convert between formats
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py convert <path> --to json    # ILCD → raw JSON
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py convert <path> --to jsonld   # ILCD → openLCA JSON-LD
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py convert <path> --to ilcd     # JSON-LD → ILCD XML
```

The script auto-detects format by inspecting the zip contents (ILCD directory structure, olca-schema.json, etc.). All 7 dataset types supported in both directions: Process, Flow, FlowProperty, UnitGroup, Source, Contact/Actor, ImpactCategory.

## Workflow

### When user uploads a data package

Start with `parse` — it gives a quick overview of what's inside (how many processes, flows, etc.) without checking validity. This helps you and the user understand the package before deciding what to do next. Running `validate` first on a large package wastes time if the user just wants to know what's in there.

1. Run `parse` to show contents summary
2. Ask if they want validation or conversion
3. If validation: run `validate`, present the Markdown report, explain each issue:
   - 🔴 Errors = must fix (missing UUID, invalid XML, no exchanges)
   - 🟡 Warnings = should fix (missing optional fields, no flow type)
4. If they want to find alternatives or compare: use parsed process names to search via `search_datasets`

### When user asks to convert formats

1. Run `convert` with the target format
2. Present the output file path
3. Offer to validate the converted output — format conversion can introduce issues

## Example

**Input**: User uploads `steel_processes.zip` (an ILCD package)

**Step 1 — Parse:**
```bash
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py parse steel_processes.zip
```
Output: "ILCD package: 12 processes, 45 flows, 8 flow properties, 3 unit groups"

**Step 2 — User asks "is it valid?"**
```bash
python ${CLAUDE_SKILL_DIR}/scripts/lca_toolkit.py validate steel_processes.zip
```
Output: Markdown report with 2 errors (missing exchange direction), 5 warnings (optional fields)

**Step 3 — Explain:**
"The package has 2 issues that need fixing: two processes are missing exchange direction (Input/Output) on some flows. The 5 warnings are about optional fields — not blocking but worth filling in for completeness."

## Dependencies

Python 3.9+. The script auto-installs `jsonschema` on first run. If installation fails, it falls back to structural checks only (key fields, no full schema validation).

## Reference

For detailed format structures (ILCD directory layout, JSON-LD fields, TIDAS conventions) and the full list of validation rules, see [references/format-guide.md](references/format-guide.md).
