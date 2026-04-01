#!/bin/bash
# BOM Skill Real-Tool Evaluation Runner
# Run this script in your local Claude Code environment where cortex MCP is connected.
#
# Prerequisites:
#   - Claude Code CLI installed (claude)
#   - cortex MCP configured in ~/.claude/settings.json or .mcp.json
#   - Test BOM files available (edit paths below if needed)
#
# Usage:
#   chmod +x run_bom_evals.sh
#   ./run_bom_evals.sh

set -e

SKILL_PATH="$(dirname "$0")/../skills/bom"
EVAL_FILES_DIR="$(dirname "$0")/../bom-eval-scripts/eval-files"
RESULTS_DIR="$(dirname "$0")/../bom-eval-scripts/results-$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RESULTS_DIR"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== BOM Skill Eval Runner ===${NC}"
echo "Skill: $SKILL_PATH"
echo "Results: $RESULTS_DIR"
echo ""

# ── EVAL 1: Key Material List (edge cases) ──────────────────────────────────
echo -e "${YELLOW}[Eval 1] Key Material List — edge cases (silver, PBT, PWB, PA66...)${NC}"
mkdir -p "$RESULTS_DIR/eval-1-with-skill" "$RESULTS_DIR/eval-1-baseline"

EVAL1_PROMPT="请帮我处理这个Key Material List，匹配LCA数据库并输出碳足迹对比表。\
文件在 ${EVAL_FILES_DIR}/Key_material_list.xlsx。\
使用 HiQLCD:1.4.0 和 Ecoinvent:3.12.0 两个数据库，cut_off 系统边界。\
保存所有输出文件（Excel、JSON中间结果）到 ${RESULTS_DIR}/eval-1-with-skill/"

# With skill
echo "  Running WITH skill..."
echo "$EVAL1_PROMPT" | claude -p \
  --system "You have access to a BOM skill. Read it first: $(cat "$SKILL_PATH/SKILL.md")" \
  > "$RESULTS_DIR/eval-1-with-skill/transcript.md" 2>&1
echo "  ✓ With-skill done"

# Baseline (no skill)
echo "  Running baseline (no skill)..."
echo "$EVAL1_PROMPT" | claude -p \
  > "$RESULTS_DIR/eval-1-baseline/transcript.md" 2>&1
echo "  ✓ Baseline done"

# ── EVAL 2: Paper Pulp Scope 3 (triage) ─────────────────────────────────────
echo ""
echo -e "${YELLOW}[Eval 2] Paper Pulp Scope 3 — triage (energy vs chemicals vs transport)${NC}"
mkdir -p "$RESULTS_DIR/eval-2-with-skill" "$RESULTS_DIR/eval-2-baseline"

EVAL2_PROMPT="这是一份浙江造纸企业的Scope 3原始数据清单，帮我识别哪些项目需要查LCA数据库，\
哪些用标准排放因子，执行数据库搜索，输出结果Excel。\
文件路径：${EVAL_FILES_DIR}/Scope3_RawData_Inventory_PaperPulp_ZJ.xlsx。\
使用 HiQLCD:1.4.0 和 Ecoinvent:3.12.0，cut_off 系统边界。\
保存所有输出到 ${RESULTS_DIR}/eval-2-with-skill/"

echo "  Running WITH skill..."
echo "$EVAL2_PROMPT" | claude -p \
  --system "You have access to a BOM skill. Read it first: $(cat "$SKILL_PATH/SKILL.md")" \
  > "$RESULTS_DIR/eval-2-with-skill/transcript.md" 2>&1
echo "  ✓ With-skill done"

echo "  Running baseline..."
echo "$EVAL2_PROMPT" | claude -p \
  > "$RESULTS_DIR/eval-2-baseline/transcript.md" 2>&1
echo "  ✓ Baseline done"

echo ""
echo -e "${GREEN}All evals complete. Results in: $RESULTS_DIR${NC}"
echo ""
echo "Key things to check in transcripts:"
echo "  1. Did the agent actually CALL batch_search_lca_datasets or search_lca_datasets?"
echo "  2. Were real GWP values returned (not hallucinated)?"
echo "  3. Silver GWP ~474.94 (Ecoinvent 'market for silver')?"
echo "  4. PBT marked as gap / proxied with PET?"
echo "  5. PWB unit=m² flagged?"
echo "  6. Energy items in PaperPulp NOT sent to database search?"
