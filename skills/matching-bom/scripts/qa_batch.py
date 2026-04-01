#!/usr/bin/env python3
"""
BOM Batch QA — validates a worker's batch_NN_matches.json against batch_NN_items.json.

Usage:
    python qa_batch.py <batch_index>

Checks:
  1. Coverage — every item in items.json has a corresponding match entry
  2. Gap rate — flags if >40% items are unmatched (likely search strategy failure)
  3. Plausibility — flags matches where item name and dataset name share zero words

Exit code 0 = pass, exit code 1 = issues found (printed to stdout).
"""

import json
import sys


def qa_batch(batch_idx: int) -> list[str]:
    with open(f"work/batch_{batch_idx:02d}_items.json") as f:
        items = json.load(f)
    with open(f"work/batch_{batch_idx:02d}_matches.json") as f:
        matches = json.load(f)

    issues = []
    matched_names = {m["name"] for m in matches}
    item_names = {it["name"] for it in items}

    # 1. Coverage
    missing = item_names - matched_names
    if missing:
        issues.append(f"MISSING {len(missing)} items: {list(missing)[:5]}")

    # 2. Gap rate
    n_matched = sum(1 for m in matches if m.get("dataset_key"))
    gap_rate = 1 - n_matched / len(matches) if matches else 1
    if gap_rate > 0.40:
        issues.append(f"HIGH GAP RATE {gap_rate:.0%} — possible search failure")

    # 3. Plausibility
    suspicious = []
    for m in matches:
        if not m.get("dataset_key"):
            continue
        item_words = set(m["name"].lower().split())
        ds_words = set(m.get("dataset_name", "").lower().split())
        if not item_words & ds_words and m.get("category") not in ("energy", "transport", "water"):
            suspicious.append(f"  '{m['name']}' → '{m.get('dataset_name', '')}'")
    if suspicious:
        issues.append("SUSPICIOUS MATCHES (name overlap = 0):\n" + "\n".join(suspicious[:5]))

    return issues


if __name__ == "__main__":
    idx = int(sys.argv[1])
    issues = qa_batch(idx)
    if issues:
        print(f"BATCH {idx:02d} QA FAILED:")
        for issue in issues:
            print(f"  - {issue}")
        sys.exit(1)
    else:
        print(f"BATCH {idx:02d} QA PASSED")
