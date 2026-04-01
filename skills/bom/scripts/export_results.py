#!/usr/bin/env python3
"""Export BOM matching results from progress.json → formatted Excel.

Sheets:
  1. Summary    — KPI dashboard, match rate, category breakdown
  2. Results    — full comparison table with GWP, delta, data bars, hyperlinks
  3. Gaps       — unmatched/proxied items with action items
  4. Methodology — databases, system model, parameters

Usage:
    python export_results.py <progress.json> <output.xlsx>
"""

import json
import sys
from datetime import datetime


# ── Snail icon (Lucide, orange #EA580C) ───────────────────────────────────────

_SNAIL_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 24 24"'
    ' fill="none" stroke="#EA580C" stroke-width="1.8" stroke-linecap="round"'
    ' stroke-linejoin="round">'
    '<path d="M2 13a6 6 0 1 0 12 0 4 4 0 1 0-8 0 2 2 0 0 0 4 0"/>'
    '<circle cx="10" cy="13" r="8"/>'
    '<path d="M2 21h12c4.4 0 8-3.6 8-8V7a2 2 0 1 0-4 0v6"/>'
    '<path d="M18 3 19.1 5.2"/>'
    '<path d="M22 3 20.9 5.2"/>'
    '</svg>'
)


def _make_snail_png():
    """Render snail SVG to PNG BytesIO via wand. Returns BytesIO or None."""
    try:
        import io
        from wand.image import Image as WandImage
        with WandImage() as img:
            img.read(blob=_SNAIL_SVG.encode(), resolution=192)
            img.format = "png"
            img.background_color = "transparent"
            img.alpha_channel = "activate"
            img.resize(96, 96)
            return io.BytesIO(img.make_blob("png"))
    except Exception:
        return None


# ── Palette ───────────────────────────────────────────────────────────────────

P = {
    # Base
    "white":        "FFFFFF",
    "bg":           "F8FAFC",
    "bg_alt":       "F1F5F9",
    "border":       "E2E8F0",
    "border_mid":   "CBD5E1",
    # Headers
    "hdr_dark":     "0F172A",
    "hdr_mid":      "1E3A5F",
    "hdr_text":     "FFFFFF",
    # Status
    "matched_bg":   "F0FDF4",
    "matched_fg":   "166534",
    "matched_acc":  "16A34A",
    "proxy_bg":     "FFFBEB",
    "proxy_fg":     "92400E",
    "proxy_acc":    "D97706",
    "gap_bg":       "FEF2F2",
    "gap_fg":       "991B1B",
    "gap_acc":      "DC2626",
    # KPI card accents
    "card_green":   "15803D",
    "card_blue":    "1D4ED8",
    "card_slate":   "334155",
    # Progress bar
    "bar_fill":     "22C55E",
    "bar_empty":    "E2E8F0",
    # Accents
    "blue":         "2563EB",
    "green":        "16A34A",
    "red":          "DC2626",
    "amber":        "D97706",
    "muted":        "64748B",
    "muted_light":  "94A3B8",
    # GWP data bar
    "databar":      "3B82F6",
    "databar_bg":   "DBEAFE",
}


# ── Category humanizer ────────────────────────────────────────────────────────

_CAT_LABELS = {
    "ferrous":     "Ferrous Metals",
    "non_ferrous": "Non-Ferrous Metals",
    "plastics":    "Plastics & Polymers",
    "chemicals":   "Chemicals",
    "energy":      "Energy & Utilities",
    "water":       "Water",
    "transport":   "Transport & Logistics",
    "electronics": "Electronics",
    "other":       "Other",
}

def _cat_label(cat):
    return _CAT_LABELS.get(cat, cat.replace("_", " ").title())


# ── Style factory ─────────────────────────────────────────────────────────────

def _styles():
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    def fill(hex_):
        return PatternFill("solid", fgColor=hex_)

    def side(color=P["border"], style="thin"):
        return Side(style, color)

    def border(color=P["border"], style="thin"):
        s = side(color, style)
        return Border(left=s, right=s, top=s, bottom=s)

    def font(size=10, bold=False, color="000000", italic=False):
        return Font(size=size, bold=bold, color=color, italic=italic, name="Calibri")

    def align(h="left", v="center", wrap=False):
        return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

    return {
        # Fonts
        "title":         font(18, bold=True,  color=P["hdr_dark"]),
        "subtitle":      font(9,  italic=True, color=P["muted"]),
        "section":       font(11, bold=True,  color=P["hdr_mid"]),
        "hdr":           font(9,  bold=True,  color=P["hdr_text"]),
        "body":          font(10),
        "body_bold":     font(10, bold=True),
        "body_muted":    font(9,  color=P["muted"]),
        "body_sm":       font(9),
        "metric_big":    font(26, bold=True,  color=P["card_green"]),
        "metric_blue":   font(26, bold=True,  color=P["card_blue"]),
        "metric_amber":  font(26, bold=True,  color=P["proxy_acc"]),
        "metric_slate":  font(14, bold=True,  color=P["card_slate"]),
        "metric_label":  font(8,  bold=True,  color="FFFFFF"),
        "status_match":  font(9,  bold=True,  color=P["matched_fg"]),
        "status_proxy":  font(9,  bold=True,  color=P["proxy_fg"]),
        "status_gap":    font(9,  bold=True,  color=P["gap_fg"]),
        "delta_pos":     font(9,  bold=True,  color=P["red"]),
        "delta_neg":     font(9,  bold=True,  color=P["green"]),
        "delta_neu":     font(9,  color=P["muted"]),
        "bar_text":      font(10, bold=True,  color=P["matched_fg"]),
        # Fills
        "hdr_fill":      fill(P["hdr_dark"]),
        "hdr_mid_fill":  fill(P["hdr_mid"]),
        "matched_fill":  fill(P["matched_bg"]),
        "proxy_fill":    fill(P["proxy_bg"]),
        "gap_fill":      fill(P["gap_bg"]),
        "bg_fill":       fill(P["bg"]),
        "bg_alt_fill":   fill(P["bg_alt"]),
        "card_green_fill": fill(P["card_green"]),
        "card_blue_fill":  fill(P["card_blue"]),
        "card_slate_fill": fill(P["card_slate"]),
        # Borders
        "border":        border(),
        "border_mid":    border(P["border_mid"]),
        "border_none":   Border(),
        # Alignments
        "left":          align("left",   "center"),
        "center":        align("center", "center"),
        "right":         align("right",  "center"),
        "wrap":          align("left",   "top", wrap=True),
        "center_wrap":   align("center", "center", wrap=True),
        "top_left":      align("left",   "top"),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _auto_width(ws, min_w=8, max_w=52):
    from openpyxl.cell.cell import MergedCell
    for col in ws.columns:
        first = next((c for c in col if not isinstance(c, MergedCell)), None)
        if first is None:
            continue
        letter = first.column_letter
        width = max(
            (len(str(c.value or "")) for c in col if not isinstance(c, MergedCell)),
            default=min_w,
        )
        ws.column_dimensions[letter].width = min(max(width + 2, min_w), max_w)


def _status_label(status):
    return {
        "matched":   "✓ Matched",
        "proxy":     "~ Proxy",
        "unmatched": "✗ Gap",
        "pending":   "… Pending",
    }.get(status, status)


def _notes_for_match(mat, databases):
    parts = []
    if mat.get("notes"):
        parts.append(mat["notes"])
    matches = mat.get("matches", {})
    for db in databases:
        m = matches.get(db, {})
        if m.get("is_weighted") and m.get("components"):
            comp_str = " + ".join(f"{c['dataset_name']} ×{c['weight']}" for c in m["components"])
            gwp_str  = " + ".join(f"{c['gwp']}×{c['weight']}" for c in m["components"])
            parts.append(f"[{db} weighted]\n  {comp_str}\n  = {gwp_str}")
        alts = m.get("alternatives", [])
        if alts:
            alt_lines = [
                f"  • {a['dataset_name']}  GWP {a.get('gwp','?')} {a.get('region','')}".rstrip()
                + (f"  — {a['note']}" if a.get("note") else "")
                for a in alts
            ]
            parts.append(f"[{db} alternatives]\n" + "\n".join(alt_lines))
    return "\n".join(parts)


def _kpi_card(ws, row, col, span, label, value, value_font, card_fill, s):
    """Draw a 2-row KPI card: coloured label bar + large value row."""
    from openpyxl.styles import Border, Side, PatternFill

    acc = Side("medium", card_fill.fgColor.rgb[-6:])
    thin = Side("thin", P["border"])
    none_side = Side(None)

    # Label row
    ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + span - 1)
    lc = ws.cell(row, col, label)
    lc.font      = s["metric_label"]
    lc.fill      = card_fill
    lc.alignment = s["left"]
    lc.border    = Border(top=acc, left=acc, right=acc, bottom=none_side)
    ws.row_dimensions[row].height = 15

    # Value row
    ws.merge_cells(start_row=row+1, start_column=col, end_row=row+1, end_column=col + span - 1)
    vc = ws.cell(row+1, col, value)
    vc.font      = value_font
    vc.fill      = PatternFill("solid", fgColor=P["white"])
    vc.alignment = s["left"]
    vc.border    = Border(top=none_side, left=acc, right=acc, bottom=acc)
    ws.row_dimensions[row+1].height = 36


def _progress_bar_row(ws, row, rate, matched, proxied, total, s):
    """Draw a visual progress bar using coloured cell segments (col 1-8)."""
    from openpyxl.styles import PatternFill, Border, Side

    n_total = 8  # cells across columns A–H
    n_matched = round(matched / total * n_total) if total else 0
    n_proxy   = round(proxied  / total * n_total) if total else 0
    n_gap     = n_total - n_matched - n_proxy

    fills = (
        [(P["matched_acc"], "✓") ] * n_matched +
        [(P["proxy_acc"],   "~") ] * n_proxy   +
        [(P["bg_alt"],      "")  ] * max(n_gap, 0)
    )

    none_s = Side(None)
    for i, (hex_, _) in enumerate(fills):
        c = ws.cell(row, i + 1)
        c.fill   = PatternFill("solid", fgColor=hex_)
        c.border = Border(top=none_s, bottom=none_s,
                          left=Side("thin", P["white"]),
                          right=Side("thin", P["white"]))
    ws.row_dimensions[row].height = 10

    # Label row below bar
    ws.merge_cells(start_row=row+1, start_column=1, end_row=row+1, end_column=8)
    lbl = ws.cell(row+1, 1,
                  f"Coverage: {rate:.0f}%  ·  ✓ {matched} matched  ·  ~ {proxied} proxy  ·  ✗ {total-matched-proxied} gaps")
    lbl.font      = s["body_sm"]
    lbl.alignment = s["left"]
    ws.row_dimensions[row+1].height = 14


# ── Sheet 1: Summary ──────────────────────────────────────────────────────────

def _build_summary(wb, progress, stats, s, snail_png=None):
    from openpyxl.styles import Font, PatternFill, Border, Side

    ws = wb.active
    ws.title = "Summary"
    ws.sheet_properties.tabColor = P["blue"]

    for col, w in zip("ABCDEFGHI", [22, 2, 22, 2, 22, 2, 12, 4, 12]):
        ws.column_dimensions[col].width = w

    databases = progress.get("databases", [])
    total     = stats["total"]
    matched   = stats["matched"]
    proxied   = stats["proxied"]
    rate      = (matched + proxied) / total * 100 if total else 0

    # ── Title block ──────────────────────────────────────────────────────────
    ws.merge_cells("A1:G1")
    ws["A1"] = "BOM → LCA Matching Report"
    ws["A1"].font      = s["title"]
    ws["A1"].alignment = s["left"]
    ws.row_dimensions[1].height = 38

    ws.merge_cells("A2:G2")
    ws["A2"] = (
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  ·  "
        f"{progress.get('file', '')}  ·  system model: {progress.get('system_model', 'cut_off')}"
    )
    ws["A2"].font      = s["subtitle"]
    ws["A2"].alignment = s["left"]
    ws.row_dimensions[2].height = 16

    # HiQ Cortex branding
    ws["I1"] = "HiQ Cortex"
    ws["I1"].font      = Font(name="Calibri", size=8, bold=True, italic=True, color=P["muted"])
    ws["I1"].alignment = s["center"]
    ws["I2"].alignment = s["center"]
    if snail_png:
        try:
            from openpyxl.drawing.image import Image as XlImage
            img = XlImage(snail_png)
            img.width = img.height = 34
            ws.add_image(img, "I2")
        except Exception:
            ws["I2"] = "🐌"
            ws["I2"].font = Font(name="Calibri", size=14)
    else:
        ws["I2"] = "🐌"
        ws["I2"].font = Font(name="Calibri", size=14)

    # Separator line
    sep_side = Side("medium", P["hdr_dark"])
    for col in range(1, 10):
        ws.cell(3, col).border = Border(bottom=sep_side)
    ws.row_dimensions[3].height = 4

    # ── KPI cards (rows 4-5) ─────────────────────────────────────────────────
    # Card 1: Coverage
    rate_font = (
        s["metric_big"] if rate >= 80 else
        Font(name="Calibri", size=26, bold=True, color=P["proxy_acc"]) if rate >= 60 else
        Font(name="Calibri", size=26, bold=True, color=P["gap_acc"])
    )
    _kpi_card(ws, 4, 1, 1, "COVERAGE", f"{rate:.0f}%", rate_font, s["card_green_fill"], s)

    # Card 2: Total materials
    _kpi_card(ws, 4, 3, 1, "MATERIALS", str(total), s["metric_blue"], s["card_blue_fill"], s)

    # Card 3: Databases
    _kpi_card(ws, 4, 5, 1, "DATABASES", " vs ".join(databases), s["metric_slate"], s["card_slate_fill"], s)

    # ── Progress bar (rows 6-7) ──────────────────────────────────────────────
    ws.row_dimensions[6].height = 6  # micro spacer
    _progress_bar_row(ws, 7, rate, matched, proxied, total, s)

    # ── Section: Status breakdown (rows 9-13) ────────────────────────────────
    ws.row_dimensions[9].height = 10  # spacer

    ws.merge_cells("A10:C10")
    ws["A10"] = "Status Breakdown"
    ws["A10"].font      = s["section"]
    ws["A10"].alignment = s["left"]
    ws.row_dimensions[10].height = 22

    hdr_cols = ["Status", "Count", "Share"]
    for c, h in enumerate(hdr_cols, 1):
        cell = ws.cell(11, c, h)
        cell.font      = s["hdr"]
        cell.fill      = s["hdr_fill"]
        cell.border    = s["border"]
        cell.alignment = s["center"]
    ws.row_dimensions[11].height = 20

    status_rows = [
        ("✓ Matched",  matched,           s["matched_fill"], s["status_match"]),
        ("~ Proxy",    proxied,           s["proxy_fill"],   s["status_proxy"]),
        ("✗ Gap",      total-matched-proxied, s["gap_fill"], s["status_gap"]),
    ]
    for dr, (label, count, rfill, rfont) in enumerate(status_rows, 12):
        pct = f"{count/total*100:.0f}%" if total else "—"
        for c, (val, al) in enumerate([(label, "left"), (count, "center"), (pct, "center")], 1):
            cell = ws.cell(dr, c, val)
            cell.font      = rfont if c == 1 else s["body"]
            cell.fill      = rfill
            cell.border    = s["border"]
            cell.alignment = s["left"] if al == "left" else s["center"]
        ws.row_dimensions[dr].height = 18

    # ── Section: By category (rows 15+) ──────────────────────────────────────
    ws.row_dimensions[15].height = 10  # spacer

    ws.merge_cells("A16:E16")
    ws["A16"] = "By Category"
    ws["A16"].font      = s["section"]
    ws["A16"].alignment = s["left"]
    ws.row_dimensions[16].height = 22

    cat_hdrs = ["Category", "Total", "Matched", "Proxy", "Gaps"]
    for c, h in enumerate(cat_hdrs, 1):
        cell = ws.cell(17, c, h)
        cell.font      = s["hdr"]
        cell.fill      = s["hdr_mid_fill"]
        cell.border    = s["border"]
        cell.alignment = s["center"]
    ws.row_dimensions[17].height = 20

    cat_stats: dict = {}
    for m in progress["materials"]:
        cat = m.get("category", "other")
        cat_stats.setdefault(cat, {"total": 0, "matched": 0, "proxy": 0})
        cat_stats[cat]["total"] += 1
        if m.get("status") == "matched":
            cat_stats[cat]["matched"] += 1
        elif m.get("status") == "proxy":
            cat_stats[cat]["proxy"] += 1

    for dr, (cat, cs) in enumerate(sorted(cat_stats.items(), key=lambda x: -x[1]["total"]), 18):
        gaps  = cs["total"] - cs["matched"] - cs["proxy"]
        is_alt = dr % 2 == 0
        row_fill = s["bg_alt_fill"] if is_alt else PatternFill("solid", fgColor=P["white"])
        vals = [(_cat_label(cat), "left", True),
                (cs["total"],   "center", False),
                (cs["matched"], "center", False),
                (cs["proxy"],   "center", False),
                (gaps,          "center", False)]
        for c, (val, al, bold) in enumerate(vals, 1):
            cell = ws.cell(dr, c, val)
            cell.font      = s["body_bold"] if bold else s["body"]
            cell.fill      = s["gap_fill"] if (c == 5 and gaps > 0) else row_fill
            cell.border    = s["border"]
            cell.alignment = s["left"] if al == "left" else s["center"]
        ws.row_dimensions[dr].height = 17


# ── Sheet 2: Results ──────────────────────────────────────────────────────────

def _build_results(wb, progress, s):
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.formatting.rule import ColorScaleRule

    ws = wb.create_sheet("Results")
    ws.sheet_properties.tabColor = P["matched_acc"]

    materials = progress["materials"]
    databases = progress["databases"]
    has_qty   = any(m.get("quantity") for m in materials)
    n_db      = len(databases)

    # Build header list + track GWP column indices per DB
    headers         = ["#", "Material", "Category"]
    if has_qty:
        headers += ["Qty", "Unit"]
    gwp_col_indices = []   # col index (1-based) of each DB's GWP column
    for db in databases:
        headers += [f"{db}\nDataset", f"{db}\nUnit", f"{db}\nRegion", f"{db}\nGWP (kg CO₂e)"]
        gwp_col_indices.append(len(headers))
    # Delta column(s): one per additional DB (DB2 vs DB1, DB3 vs DB1, …)
    delta_col_indices = []   # (col_idx, db_index) for later GWP lookup
    if n_db >= 2:
        for di in range(1, n_db):
            headers.append(f"Δ {databases[di]}\nvs {databases[0]}")
            delta_col_indices.append((len(headers), di))
    headers += ["Status", "Notes"]

    # ── Header row ───────────────────────────────────────────────────────────
    for c, h in enumerate(headers, 1):
        cell = ws.cell(1, c, h)
        cell.font      = s["hdr"]
        cell.fill      = s["hdr_fill"]
        cell.border    = s["border"]
        cell.alignment = s["center_wrap"]
    ws.row_dimensions[1].height = 44
    ws.freeze_panes = "C2"   # freeze # + Material columns

    status_fills = {"matched": s["matched_fill"], "proxy": s["proxy_fill"], "unmatched": s["gap_fill"]}
    status_fonts = {"matched": s["status_match"], "proxy": s["status_proxy"], "unmatched": s["status_gap"]}

    # ── Data rows ─────────────────────────────────────────────────────────────
    for i, mat in enumerate(materials):
        row     = i + 2
        is_alt  = i % 2 == 1
        row_fill = s["bg_alt_fill"] if is_alt else PatternFill("solid", fgColor=P["white"])
        c = 1

        def put(val, align_key="left", bold=False, fill_=None, font_=None, num_fmt=None):
            nonlocal c
            cell = ws.cell(row, c, val)
            cell.font      = font_ or (s["body_bold"] if bold else s["body"])
            cell.fill      = fill_ or row_fill
            cell.border    = s["border"]
            cell.alignment = s[align_key]
            if num_fmt:
                cell.number_format = num_fmt
            c += 1
            return cell

        put(i + 1, "center", font_=s["body_muted"])
        put(mat.get("name", ""), bold=True)
        put(_cat_label(mat.get("category", "")), "center", font_=s["body_sm"])
        if has_qty:
            put(mat.get("quantity", ""), "center")
            put(mat.get("unit", ""), "center", font_=s["body_muted"])

        matches  = mat.get("matches", {})
        gwp_vals = []   # float | None, indexed by DB order
        for db in databases:
            m       = matches.get(db, {})
            ds_name = m.get("dataset_name", "—")
            ds_link = m.get("link") or m.get("url")

            ds_cell = put(ds_name, "wrap")
            if ds_link and ds_name not in ("—", "", None):
                ds_cell.hyperlink = ds_link
                ds_cell.font = Font(name="Calibri", size=9, color=P["blue"], underline="single")

            put(m.get("unit", "—"), "center", font_=s["body_muted"])
            put(m.get("region", "—"), "center", font_=s["body_sm"])

            gwp = m.get("gwp")
            if gwp is not None:
                put(gwp, "right", num_fmt="#,##0.00")
                gwp_vals.append(float(gwp))
            else:
                put(m.get("gwp_display", "—"), "center", font_=s["body_muted"])
                gwp_vals.append(None)

        # Delta column(s): each additional DB vs DB[0]
        if n_db >= 2:
            ref_gwp = gwp_vals[0] if gwp_vals else None
            for di in range(1, n_db):
                cmp_gwp = gwp_vals[di] if di < len(gwp_vals) else None
                if ref_gwp and cmp_gwp and ref_gwp > 0:
                    delta = round((cmp_gwp - ref_gwp) / ref_gwp * 100, 1)
                    sym   = "↑" if delta > 0 else "↓"
                    dfont = s["delta_pos"] if delta > 10 else (s["delta_neg"] if delta < -10 else s["delta_neu"])
                    put(f"{sym}{abs(delta):.1f}%", "center", font_=dfont)
                else:
                    put("—", "center", font_=s["body_muted"])

        status = mat.get("status", "unmatched")
        put(_status_label(status), "center",
            fill_=status_fills.get(status, row_fill),
            font_=status_fonts.get(status, s["body"]))

        notes = _notes_for_match(mat, databases)
        put(notes, "wrap", font_=s["body_sm"])

        line_count = notes.count("\n") + 1 if notes else 1
        ws.row_dimensions[row].height = max(18, min(line_count * 13, 100))

    # ── Conditional formatting: color scale on GWP columns ───────────────────
    last_row = len(materials) + 1
    for col_idx in gwp_col_indices:
        col_letter = get_column_letter(col_idx)
        ws.conditional_formatting.add(
            f"{col_letter}2:{col_letter}{last_row}",
            ColorScaleRule(
                start_type="min",        start_color="FF" + P["databar_bg"],
                mid_type="percentile",   mid_value=50, mid_color="FF93C5FD",
                end_type="max",          end_color="FF" + P["databar"],
            )
        )

    # ── Auto-filter (compatible with all viewers) ──────────────────────────────
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{last_row}"

    # ── Column widths ──────────────────────────────────────────────────────────
    _auto_width(ws)
    for c_idx, h in enumerate(headers, 1):
        letter = get_column_letter(c_idx)
        hs = str(h)
        if "Dataset" in hs:
            ws.column_dimensions[letter].width = 38
        elif "Unit" in hs and "\n" in hs:
            ws.column_dimensions[letter].width = 8
        elif "Region" in hs:
            ws.column_dimensions[letter].width = 10
        elif "GWP" in hs:
            ws.column_dimensions[letter].width = 14
        elif "Notes" in hs:
            ws.column_dimensions[letter].width = 46
        elif "Status" in hs:
            ws.column_dimensions[letter].width = 12
        elif "Δ" in hs:
            ws.column_dimensions[letter].width = 10


# ── Sheet 3: Gaps ─────────────────────────────────────────────────────────────

def _build_gaps(wb, progress, s):
    from openpyxl.styles import PatternFill, Border, Side
    from openpyxl.utils import get_column_letter

    ws = wb.create_sheet("Gaps")
    ws.sheet_properties.tabColor = P["proxy_acc"]

    materials = progress["materials"]
    databases = progress["databases"]
    gaps = sorted(
        [m for m in materials if m.get("status") in ("unmatched", "proxy", "pending")],
        key=lambda m: (0 if m.get("status") == "unmatched" else 1)  # unmatched first
    )

    # Title
    ws.merge_cells("A1:H1")
    ws["A1"] = "Gaps & Action Items"
    ws["A1"].font      = s["title"]
    ws["A1"].alignment = s["left"]
    ws.row_dimensions[1].height = 32

    ws.merge_cells("A2:H2")
    ws["A2"] = (
        f"⚠  {len(gaps)} item(s) need attention" if gaps
        else "✓  All materials matched — no gaps"
    )
    ws["A2"].font      = s["subtitle"]
    ws["A2"].alignment = s["left"]
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 6  # spacer

    if not gaps:
        return

    COLS = ["#", "Material", "Category", "Status", "In DBs", "Missing", "Reason / Note", "Suggested Action"]
    for c, h in enumerate(COLS, 1):
        cell = ws.cell(4, c, h)
        cell.font      = s["hdr"]
        cell.fill      = s["hdr_fill"]
        cell.border    = s["border"]
        cell.alignment = s["center"]
    ws.row_dimensions[4].height = 22

    for i, mat in enumerate(gaps):
        row     = i + 5
        matches = mat.get("matches", {})

        def _has_match(db):
            name = matches.get(db, {}).get("dataset_name")
            return bool(name and name not in ("—", "", None))

        matched_dbs = [db for db in databases if _has_match(db)]
        missing_dbs = [db for db in databases if not _has_match(db)]
        status      = mat.get("status", "unmatched")
        notes       = mat.get("notes", "")

        if status == "proxy":
            reason = notes or "No exact dataset — proxy/weighted average used"
            action = "Verify proxy acceptability; document bias direction and estimated magnitude"
        elif not matched_dbs:
            reason = notes or "No dataset found in any database"
            action = "Try alternative names, chemical formula, or upstream proxy material"
        else:
            reason = notes or f"Missing from: {', '.join(missing_dbs)}"
            action = f"Search {', '.join(missing_dbs)} with alternative terms or use proxy"

        sfill = {"proxy": s["proxy_fill"], "unmatched": s["gap_fill"]}.get(status, s["gap_fill"])
        sfont = {"proxy": s["status_proxy"], "unmatched": s["status_gap"]}.get(status, s["status_gap"])
        is_alt = i % 2 == 1
        row_fill = s["bg_alt_fill"] if is_alt else PatternFill("solid", fgColor=P["white"])

        vals = [
            (i + 1,                                   "center", False, s["body_muted"]),
            (mat.get("name", ""),                     "left",   True,  s["body_bold"]),
            (_cat_label(mat.get("category", "")),     "center", False, s["body_sm"]),
            (_status_label(status),                   "center", True,  sfont),
            (", ".join(matched_dbs) or "—",           "center", False, s["body_muted"]),
            (", ".join(missing_dbs) or "—",           "center", False, s["body_muted"]),
            (reason,                                  "wrap",   False, s["body"]),
            (action,                                  "wrap",   False, s["body_sm"]),
        ]
        for c, (val, al, bold, fnt) in enumerate(vals, 1):
            cell = ws.cell(row, c, val)
            cell.font      = fnt
            cell.fill      = sfill if c == 4 else row_fill
            cell.border    = s["border"]
            cell.alignment = s[al]
        ws.row_dimensions[row].height = 18

    # Auto-filter on the header row
    last_data_row = len(gaps) + 4
    last_letter   = get_column_letter(len(COLS))
    ws.auto_filter.ref = f"A4:{last_letter}{last_data_row}"
    ws.freeze_panes    = "A5"

    _auto_width(ws)
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["G"].width = 40
    ws.column_dimensions["H"].width = 44


# ── Sheet 4: Methodology ─────────────────────────────────────────────────────

def _build_methodology(wb, progress, s):
    from openpyxl.styles import PatternFill, Border, Side

    ws = wb.create_sheet("Methodology")
    ws.sheet_properties.tabColor = P["muted"]
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 52

    # Title
    ws.merge_cells("A1:B1")
    ws["A1"] = "Methodology & Parameters"
    ws["A1"].font      = s["title"]
    ws["A1"].alignment = s["left"]
    ws.row_dimensions[1].height = 32

    sep = Side("medium", P["hdr_dark"])
    for col in (1, 2):
        ws.cell(2, col).border = Border(bottom=sep)
    ws.row_dimensions[2].height = 4

    # Parameters section
    ws.cell(3, 1, "Parameters").font = s["section"]
    ws.row_dimensions[3].height = 24

    params = [
        ("Source file",       progress.get("file", "—")),
        ("Date generated",    datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Databases",         " | ".join(progress.get("databases", []))),
        ("System model",      progress.get("system_model", "cut_off")),
        ("Functional unit",   progress.get("functional_unit", "per kg")),
        ("Total materials",   len(progress.get("materials", []))),
        ("Session created",   progress.get("created", "—")),
        ("Last updated",      progress.get("updated", "—")),
    ]

    for dr, (label, val) in enumerate(params, 4):
        is_alt = dr % 2 == 0
        rfill  = s["bg_alt_fill"] if is_alt else PatternFill("solid", fgColor=P["white"])
        for c, (v, fnt) in enumerate([(label, s["body_bold"]), (str(val), s["body"])], 1):
            cell = ws.cell(dr, c, v)
            cell.font      = fnt
            cell.fill      = rfill
            cell.border    = s["border"]
            cell.alignment = s["left"]
        ws.row_dimensions[dr].height = 18

    nr = len(params) + 6
    ws.row_dimensions[nr - 1].height = 14  # spacer
    ws.cell(nr, 1, "Notes").font = s["section"]
    ws.row_dimensions[nr].height = 24

    notes = [
        "GWP values are GWP100 (kg CO₂e) per IPCC AR6 characterisation factors.",
        "'Proxy' means no exact dataset exists; a similar material or weighted average was used.",
        "Alternatives in the Notes column show other plausible datasets for review.",
        "system_model = cut_off (attributional, cut-off allocation) unless otherwise stated.",
        "Results should be reviewed by an LCA practitioner before use in formal studies.",
    ]
    for dr, note in enumerate(notes, nr + 1):
        ws.merge_cells(start_row=dr, start_column=1, end_row=dr, end_column=2)
        cell = ws.cell(dr, 1, f"• {note}")
        cell.font      = s["body_muted"]
        cell.alignment = s["wrap"]
        ws.row_dimensions[dr].height = 16


# ── Main ──────────────────────────────────────────────────────────────────────

def export_results(progress_path, output_path):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill  # noqa
    except ImportError:
        return {"error": "openpyxl not installed. Run: pip install openpyxl"}

    with open(progress_path) as f:
        progress = json.load(f)

    materials = progress.get("materials", [])
    total     = len(materials)
    matched   = sum(1 for m in materials if m.get("status") == "matched")
    proxied   = sum(1 for m in materials if m.get("status") == "proxy")
    unmatched = total - matched - proxied
    stats     = {"total": total, "matched": matched, "proxied": proxied, "unmatched": unmatched}

    s         = _styles()
    wb        = Workbook()
    snail_png = _make_snail_png()

    _build_summary(wb, progress, stats, s, snail_png=snail_png)
    _build_results(wb, progress, s)
    _build_gaps(wb, progress, s)
    _build_methodology(wb, progress, s)

    wb.save(output_path)
    return {
        "status":    "success",
        "output":    output_path,
        "sheets":    ["Summary", "Results", "Gaps", "Methodology"],
        "total":     total,
        "matched":   matched,
        "proxied":   proxied,
        "unmatched": unmatched,
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python export_results.py <progress.json> <output.xlsx>")
        sys.exit(1)
    result = export_results(sys.argv[1], sys.argv[2])
    print(json.dumps(result, indent=2))
