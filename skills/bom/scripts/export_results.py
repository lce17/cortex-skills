#!/usr/bin/env python3
"""Export BOM matching results from progress.json → formatted Excel.

Sheets:
  1. Summary    — match rate, category breakdown, key metrics, parameters
  2. Results    — full comparison table with filters, conditional formatting
  3. Gaps       — unmatched/proxied items with reasons and next steps
  4. Methodology — databases, system model, functional unit, date, notes

Usage:
    python export_results.py <progress.json> <output.xlsx>
"""

import json
import sys
from datetime import datetime


# ── Styles ────────────────────────────────────────────────────────────────────

def _styles():
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers

    thin = Border(
        left=Side("thin", "D9D9D9"), right=Side("thin", "D9D9D9"),
        top=Side("thin", "D9D9D9"), bottom=Side("thin", "D9D9D9"),
    )
    return {
        # Fonts
        "title": Font(bold=True, size=16, name="Arial", color="1F3864"),
        "h2": Font(bold=True, size=12, name="Arial", color="2E75B6"),
        "h3": Font(bold=True, size=11, name="Arial"),
        "hdr": Font(bold=True, size=10, name="Arial", color="FFFFFF"),
        "body": Font(size=10, name="Arial"),
        "body_bold": Font(size=10, name="Arial", bold=True),
        "small": Font(size=9, name="Arial", color="666666"),
        "metric_big": Font(bold=True, size=28, name="Arial", color="2E75B6"),
        "metric_label": Font(size=10, name="Arial", color="666666"),
        "pct_good": Font(bold=True, size=14, name="Arial", color="2E7D32"),
        "pct_warn": Font(bold=True, size=14, name="Arial", color="E65100"),
        # Fills
        "hdr_fill": PatternFill("solid", fgColor="2E75B6"),
        "hdr_fill_alt": PatternFill("solid", fgColor="1F3864"),
        "matched": PatternFill("solid", fgColor="E8F5E9"),
        "proxy": PatternFill("solid", fgColor="FFF8E1"),
        "unmatched": PatternFill("solid", fgColor="FFEBEE"),
        "light_gray": PatternFill("solid", fgColor="F5F5F5"),
        "card_bg": PatternFill("solid", fgColor="F8F9FA"),
        # Others
        "border": thin,
        "center": Alignment(horizontal="center", vertical="center"),
        "wrap": Alignment(wrap_text=True, vertical="top"),
        "center_wrap": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "pct_fmt": numbers.FORMAT_PERCENTAGE,
    }


def _auto_width(ws, min_w=8, max_w=42):
    for col in ws.columns:
        letter = col[0].column_letter
        width = max((len(str(c.value or "")) for c in col), default=min_w)
        ws.column_dimensions[letter].width = min(max(width + 3, min_w), max_w)


def _write_row(ws, row, values, style, s):
    for c, val in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=val)
        cell.font = style.get("font", s["body"])
        cell.border = s["border"]
        if "fill" in style:
            cell.fill = style["fill"]
        if "alignment" in style:
            cell.alignment = style["alignment"]
    return row + 1


# ── Sheet 1: Summary ─────────────────────────────────────────────────────────

def _build_summary(wb, progress, stats, s):
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_properties.tabColor = "2E75B6"

    databases = progress["databases"]
    total = stats["total"]

    # Title
    ws.merge_cells("A1:F1")
    ws["A1"] = "BOM → LCA Matching Report"
    ws["A1"].font = s["title"]
    ws["A2"] = f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws["A2"].font = s["small"]

    # ── Key Metrics (row 4-6) ──
    row = 4
    ws.cell(row=row, column=1, value="MATCH RATE").font = s["metric_label"]
    ws.cell(row=row, column=3, value="TOTAL MATERIALS").font = s["metric_label"]
    ws.cell(row=row, column=5, value="DATABASES").font = s["metric_label"]
    row += 1
    rate = (stats["matched"] + stats["proxied"]) / total * 100 if total else 0
    rate_cell = ws.cell(row=row, column=1, value=f"{rate:.0f}%")
    rate_cell.font = s["pct_good"] if rate >= 80 else s["pct_warn"]
    ws.cell(row=row, column=3, value=total).font = s["metric_big"]
    ws.cell(row=row, column=5, value=" vs ".join(databases)).font = s["h3"]

    # ── Status Breakdown (row 8+) ──
    row = 8
    ws.cell(row=row, column=1, value="Status Breakdown").font = s["h2"]
    row += 1
    breakdown = [
        ("Matched", stats["matched"], s["matched"]),
        ("Proxied", stats["proxied"], s["proxy"]),
        ("Unmatched", stats["unmatched"], s["unmatched"]),
    ]
    _write_row(ws, row, ["Status", "Count", "%"], {"font": s["hdr"], "fill": s["hdr_fill"], "alignment": s["center"]}, s)
    row += 1
    for label, count, fill in breakdown:
        pct = f"{count/total*100:.0f}%" if total else "0%"
        ws.cell(row=row, column=1, value=label).font = s["body_bold"]
        ws.cell(row=row, column=1).fill = fill
        ws.cell(row=row, column=1).border = s["border"]
        ws.cell(row=row, column=2, value=count).font = s["body"]
        ws.cell(row=row, column=2).border = s["border"]
        ws.cell(row=row, column=2).alignment = s["center"]
        ws.cell(row=row, column=3, value=pct).font = s["body"]
        ws.cell(row=row, column=3).border = s["border"]
        ws.cell(row=row, column=3).alignment = s["center"]
        row += 1

    # ── Category Breakdown (row+2) ──
    row += 1
    ws.cell(row=row, column=1, value="By Category").font = s["h2"]
    row += 1
    _write_row(ws, row, ["Category", "Count", "Matched", "Gaps"], {"font": s["hdr"], "fill": s["hdr_fill"], "alignment": s["center"]}, s)
    row += 1
    cat_stats = {}
    for m in progress["materials"]:
        cat = m.get("category", "other")
        if cat not in cat_stats:
            cat_stats[cat] = {"total": 0, "done": 0}
        cat_stats[cat]["total"] += 1
        if m.get("status") in ("matched", "proxy"):
            cat_stats[cat]["done"] += 1
    for cat, cs in sorted(cat_stats.items(), key=lambda x: -x[1]["total"]):
        gaps = cs["total"] - cs["done"]
        ws.cell(row=row, column=1, value=cat).font = s["body"]
        ws.cell(row=row, column=1).border = s["border"]
        ws.cell(row=row, column=2, value=cs["total"]).font = s["body"]
        ws.cell(row=row, column=2).border = s["border"]
        ws.cell(row=row, column=2).alignment = s["center"]
        ws.cell(row=row, column=3, value=cs["done"]).font = s["body"]
        ws.cell(row=row, column=3).border = s["border"]
        ws.cell(row=row, column=3).alignment = s["center"]
        ws.cell(row=row, column=4, value=gaps).font = s["body"]
        ws.cell(row=row, column=4).border = s["border"]
        ws.cell(row=row, column=4).alignment = s["center"]
        if gaps > 0:
            ws.cell(row=row, column=4).fill = s["unmatched"]
        row += 1

    # ── Top GWP contributors (if quantities available) ──
    has_gwp_total = any(
        m.get("quantity") and any(
            m.get("matches", {}).get(db, {}).get("gwp") is not None
            for db in databases
        )
        for m in progress["materials"]
    )
    if has_gwp_total:
        row += 1
        ws.cell(row=row, column=1, value="Top Contributors (by GWP × quantity)").font = s["h2"]
        row += 1
        _write_row(ws, row, ["Material", "GWP Total", "% of Total"], {"font": s["hdr"], "fill": s["hdr_fill"], "alignment": s["center"]}, s)
        row += 1
        contributions = []
        for m in progress["materials"]:
            qty = m.get("quantity") or 0
            for db in databases[:1]:  # Use first database for ranking
                gwp = (m.get("matches", {}).get(db, {}).get("gwp")) or 0
                contributions.append((m["name"], qty * gwp))
                break
        contributions.sort(key=lambda x: -x[1])
        grand_total = sum(c[1] for c in contributions) or 1
        for name, gwp_total in contributions[:5]:
            if gwp_total <= 0:
                continue
            pct = gwp_total / grand_total * 100
            ws.cell(row=row, column=1, value=name).font = s["body"]
            ws.cell(row=row, column=1).border = s["border"]
            ws.cell(row=row, column=2, value=round(gwp_total, 2)).font = s["body"]
            ws.cell(row=row, column=2).border = s["border"]
            ws.cell(row=row, column=3, value=f"{pct:.1f}%").font = s["body_bold"]
            ws.cell(row=row, column=3).border = s["border"]
            row += 1

    # Column widths
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 25
    ws.column_dimensions["F"].width = 14


# ── Sheet 2: Results ──────────────────────────────────────────────────────────

def _build_results(wb, progress, s):
    ws = wb.create_sheet("Results")
    ws.sheet_properties.tabColor = "2E7D32"

    materials = progress["materials"]
    databases = progress["databases"]
    has_qty = any(m.get("quantity") for m in materials)

    # Headers
    headers = ["#", "Material", "Category"]
    if has_qty:
        headers += ["Qty", "Unit"]
    for db in databases:
        headers += [f"{db}\nDataset", f"{db}\nRegion", f"{db}\nGWP\n(kg CO₂e)", f"{db}\nModel"]
    if len(databases) == 2:
        headers.append("GWP\nΔ%")
    headers += ["Status", "Notes"]

    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.fill = s["hdr_fill"]
        cell.font = s["hdr"]
        cell.alignment = s["center_wrap"]
        cell.border = s["border"]

    # Data
    status_fills = {"matched": s["matched"], "proxy": s["proxy"], "unmatched": s["unmatched"]}

    for i, mat in enumerate(materials):
        row = i + 2
        c = 1
        is_alt = i % 2 == 1
        alt_fill = s["light_gray"] if is_alt else None

        def put(val, fmt=None):
            nonlocal c
            cell = ws.cell(row=row, column=c, value=val)
            cell.font = s["body"]
            cell.border = s["border"]
            if alt_fill:
                cell.fill = alt_fill
            if fmt == "center":
                cell.alignment = s["center"]
            elif fmt == "wrap":
                cell.alignment = s["wrap"]
            c += 1
            return cell

        put(i + 1, "center")
        put(mat.get("name", ""))
        put(mat.get("category", ""), "center")
        if has_qty:
            put(mat.get("quantity", ""), "center")
            put(mat.get("unit", ""), "center")

        matches = mat.get("matches", {})
        gwp_vals = []
        for db in databases:
            m = matches.get(db, {})
            put(m.get("dataset_name", "—"), "wrap")
            put(m.get("region", "—"), "center")
            gwp = m.get("gwp")
            if gwp is not None:
                put(gwp, "center")
                gwp_vals.append(gwp)
            else:
                put(m.get("gwp_display", "—"), "center")
                gwp_vals.append(None)
            put(m.get("system_model", "—"), "center")

        if len(databases) == 2:
            if len(gwp_vals) == 2 and all(v is not None for v in gwp_vals) and gwp_vals[0] > 0:
                delta = round((gwp_vals[1] - gwp_vals[0]) / gwp_vals[0] * 100, 1)
                cell = put(delta, "center")
                # Color: green if DB2 < DB1, red if DB2 > DB1
                if delta > 10:
                    cell.font = Font(size=10, name="Arial", color="C62828")
                elif delta < -10:
                    cell.font = Font(size=10, name="Arial", color="2E7D32")
            else:
                put("—", "center")

        status = mat.get("status", "unmatched")
        status_cell = put(status, "center")
        fill = status_fills.get(status)
        if fill:
            status_cell.fill = fill
        put(mat.get("notes", ""), "wrap")

    # Formatting
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    _auto_width(ws)
    # Make dataset columns wider
    for c_idx, h in enumerate(headers, 1):
        if "Dataset" in str(h):
            ws.column_dimensions[ws.cell(row=1, column=c_idx).column_letter].width = 35
    ws.row_dimensions[1].height = 45


# ── Sheet 3: Gaps ─────────────────────────────────────────────────────────────

def _build_gaps(wb, progress, s):
    ws = wb.create_sheet("Gaps")
    ws.sheet_properties.tabColor = "E65100"

    materials = progress["materials"]
    databases = progress["databases"]
    gaps = [m for m in materials if m.get("status") in ("unmatched", "proxy", "pending")]

    ws["A1"] = "Gaps & Action Items"
    ws["A1"].font = s["title"]
    ws["A2"] = f"{len(gaps)} items need attention" if gaps else "All materials matched — no gaps"
    ws["A2"].font = s["small"]

    if not gaps:
        return

    row = 4
    headers = ["#", "Material", "Category", "Status", "Matched DBs", "Missing DBs", "Reason", "Suggested Action"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.fill = s["hdr_fill_alt"]
        cell.font = s["hdr"]
        cell.alignment = s["center_wrap"]
        cell.border = s["border"]
    row += 1

    for i, mat in enumerate(gaps):
        matches = mat.get("matches", {})
        matched_dbs = [db for db in databases if matches.get(db, {}).get("dataset_name")]
        missing_dbs = [db for db in databases if not matches.get(db, {}).get("dataset_name")]
        status = mat.get("status", "unmatched")

        # Determine reason and suggestion
        notes = mat.get("notes", "")
        if status == "proxy":
            reason = notes or "No exact dataset — proxy used"
            action = "Verify proxy is acceptable for your study"
        elif not matched_dbs:
            reason = notes or "No dataset found in any database"
            action = "Try alternative search terms or check material specificity"
        else:
            reason = notes or f"Missing from: {', '.join(missing_dbs)}"
            action = f"Search {', '.join(missing_dbs)} with alternative terms"

        fill = {"proxy": s["proxy"], "unmatched": s["unmatched"]}.get(status, s["unmatched"])

        ws.cell(row=row, column=1, value=i + 1).font = s["body"]
        ws.cell(row=row, column=1).border = s["border"]
        ws.cell(row=row, column=1).alignment = s["center"]
        ws.cell(row=row, column=2, value=mat.get("name", "")).font = s["body_bold"]
        ws.cell(row=row, column=2).border = s["border"]
        ws.cell(row=row, column=3, value=mat.get("category", "")).font = s["body"]
        ws.cell(row=row, column=3).border = s["border"]
        ws.cell(row=row, column=3).alignment = s["center"]
        status_cell = ws.cell(row=row, column=4, value=status)
        status_cell.font = s["body_bold"]
        status_cell.fill = fill
        status_cell.border = s["border"]
        status_cell.alignment = s["center"]
        ws.cell(row=row, column=5, value=", ".join(matched_dbs) or "—").font = s["body"]
        ws.cell(row=row, column=5).border = s["border"]
        ws.cell(row=row, column=6, value=", ".join(missing_dbs) or "—").font = s["body"]
        ws.cell(row=row, column=6).border = s["border"]
        ws.cell(row=row, column=7, value=reason).font = s["body"]
        ws.cell(row=row, column=7).border = s["border"]
        ws.cell(row=row, column=7).alignment = s["wrap"]
        ws.cell(row=row, column=8, value=action).font = s["body"]
        ws.cell(row=row, column=8).border = s["border"]
        ws.cell(row=row, column=8).alignment = s["wrap"]
        row += 1

    _auto_width(ws)
    ws.column_dimensions["G"].width = 35
    ws.column_dimensions["H"].width = 40
    ws.row_dimensions[4].height = 30


# ── Sheet 4: Methodology ─────────────────────────────────────────────────────

def _build_methodology(wb, progress, s):
    ws = wb.create_sheet("Methodology")
    ws.sheet_properties.tabColor = "666666"

    ws["A1"] = "Methodology & Parameters"
    ws["A1"].font = s["title"]
    ws["A2"] = "Record of matching parameters for reproducibility and audit."
    ws["A2"].font = s["small"]

    params = [
        ("Source File", progress.get("file", "—")),
        ("Date Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("", ""),
        ("Databases", ", ".join(progress.get("databases", []))),
        ("System Model", progress.get("system_model", "cut-off")),
        ("Functional Unit", progress.get("functional_unit", "per kg")),
        ("", ""),
        ("Total Materials", progress.get("total", len(progress.get("materials", [])))),
        ("Session Created", progress.get("created", "—")),
        ("Last Updated", progress.get("updated", "—")),
    ]

    row = 4
    ws.cell(row=row, column=1, value="Parameters").font = s["h2"]
    row += 1
    for label, val in params:
        if label:
            ws.cell(row=row, column=1, value=label).font = s["body_bold"]
            ws.cell(row=row, column=1).border = s["border"]
            ws.cell(row=row, column=2, value=val).font = s["body"]
            ws.cell(row=row, column=2).border = s["border"]
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Notes").font = s["h2"]
    row += 1
    notes = [
        "• All GWP values are GWP100 (kg CO₂e) from IPCC AR5/AR6 characterization.",
        "• 'Proxy' means no exact dataset exists; a similar material was substituted.",
        "• 'Licensed' GWP values are restricted by the database license and not shown.",
        "• System model consistency: all datasets should use the same model (e.g., cut-off).",
        "• Results should be reviewed by an LCA practitioner before use in formal studies.",
    ]
    for note in notes:
        ws.cell(row=row, column=1, value=note).font = s["small"]
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        row += 1

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 45


# ── Main ──────────────────────────────────────────────────────────────────────

def export_results(progress_path, output_path):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font  # noqa: F811 — needed in _build_results
    except ImportError:
        return {"error": "openpyxl not installed. Run: pip install openpyxl"}

    with open(progress_path) as f:
        progress = json.load(f)

    materials = progress.get("materials", [])
    total = len(materials)
    matched = sum(1 for m in materials if m.get("status") == "matched")
    proxied = sum(1 for m in materials if m.get("status") == "proxy")
    unmatched = total - matched - proxied
    stats = {"total": total, "matched": matched, "proxied": proxied, "unmatched": unmatched}

    s = _styles()
    wb = Workbook()

    _build_summary(wb, progress, stats, s)
    _build_results(wb, progress, s)
    _build_gaps(wb, progress, s)
    _build_methodology(wb, progress, s)

    # Move Summary to first position (it's already active sheet)
    wb.move_sheet("Summary", offset=0)

    wb.save(output_path)

    return {
        "status": "success",
        "output": output_path,
        "sheets": ["Summary", "Results", "Gaps", "Methodology"],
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
