#!/usr/bin/env python3
"""Manage BOM matching progress — survives context compression.

Commands:
    init   <bom.json> <db1,db2> [output.json]  — Create progress.json from read_bom output
    stats  <progress.json>                      — Print match statistics
    update <progress.json> <material> <db> <json_data> — Update a single match

progress.json is the source of truth across the entire matching session.
Write after every batch, read before every batch.
"""

import json
import sys
from datetime import datetime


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


def update(progress_path, material_name, database, match_data):
    with open(progress_path) as f:
        p = json.load(f)

    found = False
    for m in p["materials"]:
        if m["name"].lower().strip() == material_name.lower().strip():
            m["matches"][database] = match_data
            # Recalculate status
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


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Commands:")
        print("  python progress.py init <bom.json> <db1,db2> [output.json]")
        print("  python progress.py stats <progress.json>")
        print("  python progress.py update <progress.json> <material> <db> '<json>'")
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

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
