#!/usr/bin/env python3
"""
BOM Skill Real-MCP Evaluation
Run this from your local machine where cortex MCP is configured.

Usage:
    python3 eval_with_real_mcp.py

Requirements:
    - claude CLI installed and authenticated
    - cortex MCP in ~/.claude/settings.json
    - openpyxl: pip install openpyxl
"""

import subprocess
import json
import os
import sys
from pathlib import Path
from datetime import datetime

SKILL_DIR = Path(__file__).parent.parent / "skills" / "bom"
EVAL_FILES = Path(__file__).parent / "eval-files"
RESULTS_DIR = Path(__file__).parent / f"real-results-{datetime.now().strftime('%Y%m%d_%H%M%S')}"
RESULTS_DIR.mkdir(exist_ok=True)

# ── Eval definitions ─────────────────────────────────────────────────────────

EVALS = [
    {
        "id": "eval-1-key-materials",
        "name": "Key Material List — edge cases",
        "file": EVAL_FILES / "Key_material_list.xlsx",
        "prompt": lambda out: f"""请帮我处理这个Key Material List，匹配LCA数据库并输出碳足迹对比表。
文件：{EVAL_FILES / 'Key_material_list.xlsx'}
使用 HiQLCD:1.4.0 和 Ecoinvent:3.12.0，cut_off 系统边界。
保存 Excel 输出到：{out}/result.xlsx
保存搜索中间结果 JSON 到：{out}/""",
        "assertions": [
            ("Excel文件已创建", lambda out: (Path(out) / "result.xlsx").exists()),
            ("transcript中出现batch_search_lca_datasets调用",
             lambda out: "batch_search_lca_datasets" in open(Path(out) / "transcript.md").read()
             if (Path(out) / "transcript.md").exists() else False),
            ("transcript中出现search_lca_datasets调用（任一search工具）",
             lambda out: any(t in open(Path(out) / "transcript.md").read()
                             for t in ["batch_search_lca_datasets", "search_lca_datasets"])
             if (Path(out) / "transcript.md").exists() else False),
        ],
    },
    {
        "id": "eval-2-paper-pulp",
        "name": "Paper Pulp Scope 3 — triage",
        "file": EVAL_FILES / "Scope3_RawData_Inventory_PaperPulp_ZJ.xlsx",
        "prompt": lambda out: f"""这是浙江造纸企业Scope 3清单，帮我区分哪些需要LCA数据库查询、哪些用标准因子，
执行数据库搜索，输出结果Excel。
文件：{EVAL_FILES / 'Scope3_RawData_Inventory_PaperPulp_ZJ.xlsx'}
使用 HiQLCD:1.4.0 和 Ecoinvent:3.12.0，cut_off 系统边界。
保存 Excel 到：{out}/result.xlsx""",
        "assertions": [
            ("Excel文件已创建", lambda out: (Path(out) / "result.xlsx").exists()),
            ("transcript中出现真实MCP工具调用",
             lambda out: any(t in open(Path(out) / "transcript.md").read()
                             for t in ["batch_search_lca_datasets", "search_lca_datasets"])
             if (Path(out) / "transcript.md").exists() else False),
        ],
    },
]

# ── Runner ───────────────────────────────────────────────────────────────────

def run_eval(eval_def, with_skill: bool):
    tag = "with_skill" if with_skill else "baseline"
    out_dir = RESULTS_DIR / eval_def["id"] / tag
    out_dir.mkdir(parents=True, exist_ok=True)
    transcript_path = out_dir / "transcript.md"

    prompt = eval_def["prompt"](str(out_dir))

    if with_skill:
        skill_content = (SKILL_DIR / "SKILL.md").read_text()
        system_msg = f"You have a BOM/LCA matching skill available. Follow these instructions:\n\n{skill_content}"
        cmd = ["claude", "-p", "--system", system_msg, prompt]
    else:
        cmd = ["claude", "-p", prompt]

    print(f"  Running {tag}... ", end="", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    transcript = f"# Eval: {eval_def['name']} ({tag})\n\n"
    transcript += f"## Prompt\n{prompt}\n\n"
    transcript += f"## Response\n{result.stdout}\n"
    if result.stderr:
        transcript += f"\n## Stderr\n{result.stderr}\n"

    transcript_path.write_text(transcript)
    print("done")

    # Run assertions
    results = []
    for assertion_text, check_fn in eval_def["assertions"]:
        try:
            passed = check_fn(str(out_dir))
        except Exception as e:
            passed = False
        results.append({"text": assertion_text, "passed": passed})
        status = "✓" if passed else "✗"
        print(f"    {status} {assertion_text}")

    return results


def main():
    # Copy eval files if not present
    if not EVAL_FILES.exists():
        print(f"ERROR: eval-files directory not found at {EVAL_FILES}")
        print("Please copy your BOM test files there:")
        print(f"  mkdir -p {EVAL_FILES}")
        print(f"  cp 'Key material  list.xlsx' {EVAL_FILES}/Key_material_list.xlsx")
        print(f"  cp 'Scope3_RawData_Inventory_PaperPulp_ZJ.xlsx' {EVAL_FILES}/")
        sys.exit(1)

    print(f"Results directory: {RESULTS_DIR}\n")

    summary = {}
    for eval_def in EVALS:
        print(f"\n{'='*60}")
        print(f"EVAL: {eval_def['name']}")
        print(f"{'='*60}")

        with_results = run_eval(eval_def, with_skill=True)
        base_results = run_eval(eval_def, with_skill=False)

        with_pass = sum(1 for r in with_results if r["passed"])
        base_pass = sum(1 for r in base_results if r["passed"])
        total = len(with_results)

        summary[eval_def["id"]] = {
            "with_skill": f"{with_pass}/{total}",
            "baseline": f"{base_pass}/{total}",
        }

    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for eval_id, s in summary.items():
        print(f"{eval_id}:")
        print(f"  with_skill: {s['with_skill']}")
        print(f"  baseline:   {s['baseline']}")

    # Key manual check: did the MCP tools get called with real results?
    print(f"\n{'='*60}")
    print("MANUAL CHECKS — open transcripts and verify:")
    print(f"{'='*60}")
    print("""
1. Check transcript for REAL MCP calls:
   grep "batch_search_lca_datasets" results-*/eval-1-key-materials/with_skill/transcript.md

2. Check silver GWP — should be ~474.94:
   grep -i "silver\|474\|market for silver" results-*/eval-1-key-materials/with_skill/transcript.md

3. Check PBT is gap/proxy:
   grep -i "PBT\|proxy\|PET" results-*/eval-1-key-materials/with_skill/transcript.md

4. Check energy items are NOT in search (paper pulp eval):
   grep -i "coal\|natural gas\|diesel\|standard factor\|tkm" results-*/eval-2-paper-pulp/with_skill/transcript.md
""")


if __name__ == "__main__":
    main()
