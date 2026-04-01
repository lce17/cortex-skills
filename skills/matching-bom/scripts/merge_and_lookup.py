#!/usr/bin/env python3
"""
Merge batch results and apply GWP lookup data.

Usage:
    python merge_and_lookup.py [--lookup work/lookup_results.json]

Steps:
  1. Merge all work/batch_*_matches.json → work/all_matches.json
  2. If --lookup is provided, read the lookup file and fill gwp + link into matches
  3. Print summary (total, matched, gaps, with-gwp)

Exit code 0 = success. Writes work/all_matches.json in place.
"""

import json
import glob
import sys


def merge_batches() -> list:
    all_matches = []
    for path in sorted(glob.glob("work/batch_*_matches.json")):
        with open(path) as f:
            all_matches.extend(json.load(f))
    return all_matches


def apply_lookup(all_matches: list, lookup_path: str) -> int:
    """Apply GWP and link from lookup results. Returns count of updated entries."""
    with open(lookup_path) as f:
        data = json.load(f)
    gwp_map = {r["key"]: r for r in data.get("results", [])}

    updated = 0
    for m in all_matches:
        info = gwp_map.get(m.get("dataset_key", ""))
        if info:
            m["gwp"] = info.get("gwp")
            m["link"] = info.get("link", "")
            updated += 1
    return updated


def main():
    all_matches = merge_batches()

    matched = [m for m in all_matches if m.get("dataset_key")]
    gaps = [m for m in all_matches if not m.get("dataset_key")]

    # Apply lookup if provided
    lookup_path = None
    if "--lookup" in sys.argv:
        idx = sys.argv.index("--lookup")
        if idx + 1 < len(sys.argv):
            lookup_path = sys.argv[idx + 1]

    gwp_count = 0
    if lookup_path:
        gwp_count = apply_lookup(all_matches, lookup_path)

    # Write merged result
    with open("work/all_matches.json", "w") as f:
        json.dump(all_matches, f, ensure_ascii=False, indent=2)

    print(f"Merged: {len(all_matches)} total | {len(matched)} matched | {len(gaps)} gaps")
    if lookup_path:
        print(f"GWP applied: {gwp_count} datasets updated from {lookup_path}")


if __name__ == "__main__":
    main()
