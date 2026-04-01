#!/usr/bin/env python3
"""Manage BOM matching progress — survives context compression.

Commands:
    init          <bom.json> <db1,db2> [output.json]           — Create progress.json
    fill          <progress.json> <matches.json>               — Fill from grep+lookup results
    stats         <progress.json>                              — Print match statistics
    update        <progress.json> <material> <db> <json_data>  — Update a single match
    merge         <progress.json> <batch1.json> [batch2.json]  — Merge batch results
    validate-bom  <bom.json>                                   — Validate bom.json schema
    qa            <progress.json>                              — Run QA checks before delivery

progress.json is the source of truth across the entire matching session.
Write after every batch, read before every batch.
"""

import json
import sys
from datetime import datetime


# ── init ──────────────────────────────────────────────────────────────────────

def init(bom_path, databases, output="progress.json", system_model="cut-off", functional_unit="per kg"):
    with open(bom_path) as f:
        bom = json.load(f)

    progress = {
        "created": datetime.now().isoformat(),
        "updated": datetime.now().isoformat(),
        "file": bom["file"],
        "databases": databases,
        "system_model": system_model,
        "functional_unit": functional_unit,
        "total": bom["total_materials"],
        "materials": [],
    }

    for m in bom["materials"]:
        progress["materials"].append({
            "name": m["name"],
            "category": m["category"],
            "quantity": m.get("quantity"),
            "unit": m.get("unit"),
            "status": "pending",
            "matches": {db: {} for db in databases},
            "notes": "",
        })

    with open(output, "w") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

    return {"status": "initialized", "total": progress["total"], "path": output}


# ── stats ─────────────────────────────────────────────────────────────────────

def stats(progress_path):
    with open(progress_path) as f:
        p = json.load(f)

    materials = p["materials"]
    total = len(materials)
    matched = sum(1 for m in materials if m["status"] == "matched")
    proxied = sum(1 for m in materials if m["status"] == "proxy")
    pending = sum(1 for m in materials if m["status"] == "pending")

    by_cat = {}
    for m in materials:
        cat = m["category"]
        if cat not in by_cat:
            by_cat[cat] = {"total": 0, "done": 0}
        by_cat[cat]["total"] += 1
        if m["status"] in ("matched", "proxy"):
            by_cat[cat]["done"] += 1

    return {
        "total": total,
        "matched": matched,
        "proxied": proxied,
        "pending": pending,
        "match_rate": f"{(matched + proxied) / total * 100:.1f}%" if total else "0%",
        "by_category": by_cat,
        "pending_names": [m["name"] for m in materials if m["status"] == "pending"],
    }


# ── update ────────────────────────────────────────────────────────────────────

def update(progress_path, material_name, database, match_data):
    with open(progress_path) as f:
        p = json.load(f)

    found = False
    for m in p["materials"]:
        if m["name"].lower().strip() == material_name.lower().strip():
            m["matches"][database] = match_data
            all_dbs_filled = all(
                bool(m["matches"].get(db, {}).get("dataset_name"))
                for db in p["databases"]
            )
            if all_dbs_filled:
                has_proxy = any(m["matches"].get(db, {}).get("is_proxy", False) for db in p["databases"])
                m["status"] = "proxy" if has_proxy else "matched"
            p["updated"] = datetime.now().isoformat()
            found = True
            break

    if not found:
        return {"error": f"Material '{material_name}' not found"}

    with open(progress_path, "w") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)

    return {"status": "updated", "material": material_name, "database": database}


# ── merge ─────────────────────────────────────────────────────────────────────

def merge(progress_path, batch_paths):
    """Merge batch results into progress.json.

    Supports two formats:

    Format A — subagent output (flat array):
    [{"name": "...", "database": "...", "dataset_name": "...", "region": "...",
      "gwp": 1.23, "system_model": "cut-off", "is_proxy": false}]

    Format B — batch_search_lca_datasets output (candidates array):
    [{"name": "...", "status": "found", "candidates": [{"name": "...", "key": "...",
      "loc": "CN", "gwp": 1.23, ...}]}]
    For Format B, the database is inferred from the source field in candidates,
    or from the filename (e.g., batch-hiqlcd.json → HiQLCD).
    """
    with open(progress_path) as f:
        p = json.load(f)

    name_map = {m["name"].lower().strip(): m for m in p["materials"]}
    merged = 0
    not_found = []

    def _db_from_filename(path):
        """Infer database name from batch filename like 'batch-hiqlcd.json'."""
        import os
        base = os.path.splitext(os.path.basename(path))[0].lower()
        aliases = {"hiqlcd": "HiQLCD", "ecoinvent": "Ecoinvent", "carbonminds": "CarbonMinds", "tiangong": "TianGong"}
        for alias, db_name in aliases.items():
            if alias in base:
                return db_name
        return None

    for bp in batch_paths:
        with open(bp) as f:
            batch = json.load(f)

        inferred_db = _db_from_filename(bp)

        for entry in batch:
            key = entry.get("name", "").lower().strip()
            if not key or key not in name_map:
                not_found.append(entry.get("name", "?"))
                continue

            mat = name_map[key]

            # Format B: batch_search output with candidates
            if "candidates" in entry:
                candidates = entry.get("candidates", [])
                if not candidates:
                    continue
                top = candidates[0]
                db = top.get("src") or inferred_db
                if not db:
                    continue
                mat["matches"][db] = {
                    "dataset_name": top.get("name", ""),
                    "key": top.get("key", ""),
                    "region": top.get("loc", ""),
                    "gwp": top.get("gwp"),
                    "system_model": top.get("model", ""),
                    "unit": top.get("unit", ""),
                    "is_proxy": False,
                }
                merged += 1
            # Format A: flat subagent output
            elif "database" in entry:
                db = entry["database"]
                mat["matches"][db] = {
                    k: v for k, v in entry.items() if k not in ("name", "database")
                }
                merged += 1
            else:
                continue

            # Recalculate status
            all_dbs_filled = all(
                bool(mat["matches"].get(d, {}).get("dataset_name"))
                for d in p["databases"]
            )
            if all_dbs_filled:
                has_proxy = any(mat["matches"].get(d, {}).get("is_proxy", False) for d in p["databases"])
                mat["status"] = "proxy" if has_proxy else "matched"
            merged += 1

    p["updated"] = datetime.now().isoformat()

    with open(progress_path, "w") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)

    result = {"status": "merged", "entries_merged": merged}
    if not_found:
        result["not_found"] = not_found
    return result


# ── fill ─────────────────────────────────────────────────────────────────────

def fill(progress_path, matches_path):
    """Fill progress.json from a matches JSON file (grep + lookup combined).

    matches.json format — flat array, one entry per material×database:
    [
      {"name": "Sodium hydroxide", "database": "HiQLCD",
       "dataset_name": "...", "region": "CN", "gwp": 1.02,
       "system_model": "cut_off", "link": "...", "dataset_key": "..."},
      {"name": "Sodium hydroxide", "database": "Ecoinvent",
       "dataset_name": "...", "region": "RER", "gwp": 1.54, ...},
      ...
    ]

    Optional fields: is_proxy (bool), notes (str), gwp_display (str)
    """
    with open(progress_path) as f:
        p = json.load(f)
    with open(matches_path) as f:
        matches = json.load(f)

    name_map = {m["name"].lower().strip(): m for m in p["materials"]}
    filled = 0
    not_found = []

    for entry in matches:
        key = entry.get("name", "").lower().strip()
        db = entry.get("database", "")
        if not key or not db:
            continue
        if key not in name_map:
            not_found.append(entry.get("name", "?"))
            continue

        mat = name_map[key]
        mat["matches"][db] = {
            k: v for k, v in entry.items()
            if k not in ("name", "database")
        }

        if entry.get("notes"):
            existing = mat.get("notes", "")
            mat["notes"] = f"{existing}; {entry['notes']}" if existing else entry["notes"]

        # Recalculate status
        has_any = any(
            bool(mat["matches"].get(d, {}).get("dataset_name"))
            for d in p["databases"]
        )
        all_filled = all(
            bool(mat["matches"].get(d, {}).get("dataset_name"))
            for d in p["databases"]
        )
        if all_filled:
            has_proxy = any(mat["matches"].get(d, {}).get("is_proxy", False) for d in p["databases"])
            mat["status"] = "proxy" if has_proxy else "matched"
        elif has_any:
            mat["status"] = "proxy"  # partial match

        filled += 1

    # Mark remaining pending as unmatched if they have no matches at all
    for mat in p["materials"]:
        if mat["status"] == "pending":
            has_any = any(bool(mat["matches"].get(d, {}).get("dataset_name")) for d in p["databases"])
            if not has_any:
                mat["status"] = "unmatched"

    p["updated"] = datetime.now().isoformat()
    with open(progress_path, "w") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)

    result = {"status": "filled", "entries": filled, "total_materials": len(p["materials"])}
    if not_found:
        result["not_found"] = not_found
    return result


# ── validate-bom ──────────────────────────────────────────────────────────────

VALID_CATEGORIES = {"ferrous", "non_ferrous", "plastics", "electronics", "chemicals", "energy", "water", "transport", "other"}

def validate_bom(bom_path):
    """Validate bom.json schema before initializing progress."""
    with open(bom_path) as f:
        bom = json.load(f)

    errors = []

    # Required top-level fields
    for field in ("file", "total_materials", "materials"):
        if field not in bom:
            errors.append(f"Missing required field: '{field}'")

    if "materials" not in bom:
        return {"status": "invalid", "errors": errors}

    materials = bom["materials"]
    if not isinstance(materials, list) or len(materials) == 0:
        errors.append("'materials' must be a non-empty array")
        return {"status": "invalid", "errors": errors}

    # Validate each material
    for i, m in enumerate(materials):
        if not m.get("name") or not isinstance(m["name"], str) or not m["name"].strip():
            errors.append(f"materials[{i}]: missing or empty 'name'")
        cat = m.get("category", "")
        if cat not in VALID_CATEGORIES:
            errors.append(f"materials[{i}] '{m.get('name', '?')}': invalid category '{cat}' — must be one of {sorted(VALID_CATEGORIES)}")
        # Quantity: must be number or null
        qty = m.get("quantity")
        if qty is not None and not isinstance(qty, (int, float)):
            errors.append(f"materials[{i}] '{m.get('name', '?')}': quantity must be a number or null, got '{type(qty).__name__}'")

    # Check total_materials matches
    declared = bom.get("total_materials", 0)
    actual = len(materials)
    if declared != actual:
        errors.append(f"total_materials says {declared} but materials array has {actual} items")

    # Check for duplicate names
    names = [m["name"].lower().strip() for m in materials if m.get("name")]
    seen = set()
    for n in names:
        if n in seen:
            errors.append(f"Duplicate material name: '{n}'")
        seen.add(n)

    if errors:
        return {"status": "invalid", "errors": errors}
    return {"status": "valid", "total_materials": actual}


# ── qa ────────────────────────────────────────────────────────────────────────

def qa(progress_path):
    """Run QA checks on progress.json before exporting.

    Returns pass/fail for each check with details.
    """
    with open(progress_path) as f:
        p = json.load(f)

    materials = p["materials"]
    databases = p["databases"]
    system_model = p.get("system_model", "cut-off")
    checks = []

    # 1. Coverage — every material accounted for?
    pending = [m["name"] for m in materials if m["status"] == "pending"]
    checks.append({
        "check": "coverage",
        "passed": len(pending) == 0,
        "message": f"{len(pending)} materials still pending" if pending else "All materials matched or proxied",
        "details": pending[:10] if pending else None,
    })

    # 2. GWP completeness — matched materials have GWP values?
    missing_gwp = []
    for m in materials:
        if m["status"] in ("matched", "proxy"):
            for db in databases:
                match = m["matches"].get(db, {})
                if match.get("dataset_name") and match.get("gwp") is None:
                    gwp_display = match.get("gwp_display", "")
                    if gwp_display != "Licensed":
                        missing_gwp.append(f"{m['name']} ({db})")
    checks.append({
        "check": "gwp_completeness",
        "passed": len(missing_gwp) == 0,
        "message": f"{len(missing_gwp)} matches missing GWP values" if missing_gwp else "All matches have GWP values",
        "details": missing_gwp[:10] if missing_gwp else None,
    })

    # 3. System model consistency
    models_found = set()
    inconsistent = []
    for m in materials:
        for db in databases:
            match = m["matches"].get(db, {})
            sm = match.get("system_model")
            if sm:
                models_found.add(sm)
                if sm != system_model:
                    inconsistent.append(f"{m['name']} ({db}): {sm}")
    checks.append({
        "check": "system_model_consistency",
        "passed": len(inconsistent) == 0,
        "message": f"{len(inconsistent)} datasets use wrong system model (expected: {system_model})" if inconsistent else f"All datasets use {system_model}",
        "details": inconsistent[:10] if inconsistent else None,
    })

    # 4. Unit consistency
    units_found = set()
    for m in materials:
        for db in databases:
            match = m["matches"].get(db, {})
            u = match.get("unit")
            if u:
                units_found.add(u)
    checks.append({
        "check": "unit_consistency",
        "passed": len(units_found) <= 1,
        "message": f"Multiple units found: {sorted(units_found)}" if len(units_found) > 1 else f"Consistent unit: {units_found.pop() if units_found else 'N/A'}",
    })

    # 5. Outlier detection (if quantities available)
    has_qty = any(m.get("quantity") for m in materials)
    if has_qty:
        contributions = []
        for m in materials:
            qty = m.get("quantity") or 0
            # Use first database GWP for comparison
            for db in databases:
                gwp = m.get("matches", {}).get(db, {}).get("gwp")
                if gwp is not None:
                    contributions.append({"name": m["name"], "total": qty * gwp})
                    break
            else:
                contributions.append({"name": m["name"], "total": 0})

        grand_total = sum(c["total"] for c in contributions) or 1
        outliers = [
            f"{c['name']}: {c['total']/grand_total*100:.1f}% of total"
            for c in contributions if c["total"] / grand_total > 0.5
        ]
        checks.append({
            "check": "outlier_detection",
            "passed": len(outliers) == 0,
            "message": f"{len(outliers)} material(s) dominate total footprint (>50%)" if outliers else "No single material dominates",
            "details": outliers if outliers else None,
        })

    # Summary
    passed = sum(1 for c in checks if c["passed"])
    total_checks = len(checks)

    return {
        "status": "pass" if passed == total_checks else "issues_found",
        "passed": passed,
        "total_checks": total_checks,
        "checks": checks,
    }


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Commands:")
        print("  python progress.py init <bom.json> <db1,db2> [output.json]")
        print("  python progress.py stats <progress.json>")
        print("  python progress.py update <progress.json> <material> <db> '<json>'")
        print("  python progress.py merge <progress.json> <batch1.json> [batch2.json ...]")
        print("  python progress.py validate-bom <bom.json>")
        print("  python progress.py qa <progress.json>")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "init":
        dbs = sys.argv[3].split(",")
        out = sys.argv[4] if len(sys.argv) > 4 else "progress.json"
        print(json.dumps(init(sys.argv[2], dbs, out), indent=2))

    elif cmd == "stats":
        print(json.dumps(stats(sys.argv[2]), ensure_ascii=False, indent=2))

    elif cmd == "update":
        data = json.loads(sys.argv[5])
        print(json.dumps(update(sys.argv[2], sys.argv[3], sys.argv[4], data), indent=2))

    elif cmd == "merge":
        batch_files = sys.argv[3:]
        print(json.dumps(merge(sys.argv[2], batch_files), indent=2))

    elif cmd == "fill":
        print(json.dumps(fill(sys.argv[2], sys.argv[3]), indent=2))

    elif cmd == "validate-bom":
        print(json.dumps(validate_bom(sys.argv[2]), indent=2))

    elif cmd == "qa":
        print(json.dumps(qa(sys.argv[2]), ensure_ascii=False, indent=2))

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
