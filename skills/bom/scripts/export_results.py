#!/usr/bin/env python3
"""Export BOM matching results from progress.json → formatted Excel.

Creates a professional comparison table with:
- Material info + matched datasets per database
- GWP delta column for multi-database comparison
- Conditional coloring (matched/proxy/unmatched)
- Summary sheet with match statistics

Usage:
    python export_results.py <progress.json> <output.xlsx>
"""

import json
import sys


def export_results(progress_path, output_path):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        return {"error": "openpyxl not installed. Run: pip install openpyxl"}

    with open(progress_path) as f:
        progress = json.load(f)

    materials = progress.get("materials", [])
    databases = progress.get("databases", [])
    total = len(materials)

    wb = Workbook()
    ws = wb.active
    ws.title = "BOM Matching Results"

    # --- Styles ---
    hdr_fill = PatternFill("solid", fgColor="2E75B6")
    hdr_font = Font(bold=True, color="FFFFFF", size=11, name="Arial")
    body_font = Font(size=10, name="Arial")
    match_fill = PatternFill("solid", fgColor="E2EFDA")
    proxy_fill = PatternFill("solid", fgColor="FFF2CC")
    miss_fill = PatternFill("solid", fgColor="FCE4EC")
    thin_border = Border(
        left=Side("thin", "D9D9D9"), right=Side("thin", "D9D9D9"),
        top=Side("thin", "D9D9D9"), bottom=Side("thin", "D9D9D9"),
    )
    status_fills = {"matched": match_fill, "proxy": proxy_fill, "unmatched": miss_fill}

    has_qty = any(m.get("quantity") for m in materials)

    # --- Headers ---
    headers = ["#", "Material", "Category"]
    if has_qty:
        headers += ["Quantity", "Unit"]
    for db in databases:
        headers += [f"{db} Dataset", f"{db} Region", f"{db} GWP (kg CO₂e/kg)", f"{db} Model"]
    if len(databases) == 2:
        headers.append("GWP Δ%")
    headers += ["Status", "Notes"]

    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.fill, cell.font, cell.alignment, cell.border = hdr_fill, hdr_font, Alignment(horizontal="center", wrap_text=True), thin_border

    # --- Data rows ---
    for i, mat in enumerate(materials):
        row = i + 2
        c = 1

        def put(val):
            nonlocal c
            cell = ws.cell(row=row, column=c, value=val)
            cell.font, cell.border = body_font, thin_border
            c += 1
            return cell

        put(i + 1)
        put(mat.get("name", ""))
        put(mat.get("category", ""))
        if has_qty:
            put(mat.get("quantity", ""))
            put(mat.get("unit", ""))

        matches = mat.get("matches", {})
        gwp_vals = []
        for db in databases:
            m = matches.get(db, {})
            put(m.get("dataset_name", "—"))
            put(m.get("region", "—"))
            gwp = m.get("gwp")
            if gwp is not None:
                put(gwp)
                gwp_vals.append(gwp)
            else:
                put(m.get("gwp_display", "—"))
                gwp_vals.append(None)
            put(m.get("system_model", "—"))

        # Delta
        if len(databases) == 2:
            if len(gwp_vals) == 2 and all(v is not None for v in gwp_vals) and gwp_vals[0] > 0:
                put(round((gwp_vals[1] - gwp_vals[0]) / gwp_vals[0] * 100, 1))
            else:
                put("—")

        status = mat.get("status", "unmatched")
        status_cell = put(status)
        fill = status_fills.get(status)
        if fill:
            status_cell.fill = fill
        put(mat.get("notes", ""))

    # --- Auto-width ---
    for col_cells in ws.columns:
        letter = col_cells[0].column_letter
        max_len = max((len(str(c.value or "")) for c in col_cells), default=8)
        ws.column_dimensions[letter].width = min(max(max_len + 2, 8), 40)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    # --- Summary sheet ---
    ss = wb.create_sheet("Summary")
    ss["A1"] = "BOM Matching Summary"
    ss["A1"].font = Font(bold=True, size=14, name="Arial")

    matched = sum(1 for m in materials if m.get("status") == "matched")
    proxied = sum(1 for m in materials if m.get("status") == "proxy")
    unmatched = total - matched - proxied

    rows = [
        ("Total Materials", total),
        ("Matched", f"{matched} ({matched/total*100:.0f}%)" if total else 0),
        ("Proxied", f"{proxied} ({proxied/total*100:.0f}%)" if total else 0),
        ("Unmatched", f"{unmatched} ({unmatched/total*100:.0f}%)" if total else 0),
        ("", ""),
        ("Databases", ", ".join(databases)),
        ("System Model", progress.get("system_model", "cut-off")),
        ("Functional Unit", progress.get("functional_unit", "per kg")),
    ]
    for r, (label, val) in enumerate(rows, 3):
        ss.cell(row=r, column=1, value=label).font = Font(bold=True, name="Arial")
        ss.cell(row=r, column=2, value=val).font = Font(name="Arial")

    ss.column_dimensions["A"].width = 20
    ss.column_dimensions["B"].width = 35

    wb.save(output_path)
    return {
        "status": "success",
        "output": output_path,
        "total": total,
        "matched": matched,
        "proxied": proxied,
        "unmatched": unmatched,
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python export_results.py <progress.json> <output.xlsx>")
        sys.exit(1)
    result = export_results(sys.argv[1], sys.argv[2])
    print(json.dumps(result, indent=2))
