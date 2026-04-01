#!/bin/bash
# BOM Skill Real-MCP Eval — 在你本地的 cortex 项目目录下运行
# 用法: bash run_eval_local.sh
#
# 前提: 在 cortex 项目目录里有 .mcp.json 配置了 cortex MCP

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_MD="$SCRIPT_DIR/../skills/bom/SKILL.md"
EVAL_FILES="$SCRIPT_DIR/eval-files"
OUT="$SCRIPT_DIR/real-result"
mkdir -p "$OUT"

# ── 切到 cortex 项目目录（有 .mcp.json 的地方）─────────────────────────────
# 修改这个路径为你本地 cortex 项目的实际路径
CORTEX_DIR="$HOME/Downloads/warehouse/cortex"
cd "$CORTEX_DIR" || { echo "ERROR: $CORTEX_DIR not found"; exit 1; }

echo "=== BOM Skill Eval with Real MCP ==="
echo "Working dir: $(pwd)"
echo "Output dir:  $OUT"
echo ""

# ── Eval 1: Key Material List ────────────────────────────────────────────────
echo "[1/2] Key Material List (edge cases: silver, PBT, PWB, PA66+GF30...)"
echo ""

PROMPT1="请按照 BOM/LCA 匹配技能处理这个 Key Material List。
文件：$EVAL_FILES/Key_material_list.xlsx
数据库：HiQLCD:1.4.0 和 Ecoinvent:3.12.0，系统边界：cut_off
把 Excel 输出和搜索 JSON 保存到：$OUT/eval1/"

mkdir -p "$OUT/eval1"
echo "$PROMPT1" | claude -p \
  --system "$(cat "$SKILL_MD")" \
  2>&1 | tee "$OUT/eval1/transcript.md"

echo ""
echo "[2/2] Paper Pulp Scope 3 (triage: 原材料 vs 能源 vs 运输)"
echo ""

PROMPT2="这是浙江造纸企业 Scope 3 原始数据清单。
请先分类（哪些需要查数据库、哪些用标准因子），然后对需要数据库查询的材料执行搜索，输出 Excel。
文件：$EVAL_FILES/Scope3_RawData_Inventory_PaperPulp_ZJ.xlsx
数据库：HiQLCD:1.4.0 和 Ecoinvent:3.12.0，系统边界：cut_off
保存 Excel 到：$OUT/eval2/"

mkdir -p "$OUT/eval2"
echo "$PROMPT2" | claude -p \
  --system "$(cat "$SKILL_MD")" \
  2>&1 | tee "$OUT/eval2/transcript.md"

echo ""
echo "=== Done. Results in: $OUT ==="
echo ""
echo "关键验证点:"
echo "  grep 'batch_search_lca_datasets\|search_lca_datasets' $OUT/eval1/transcript.md"
echo "  grep '474\|market for silver' $OUT/eval1/transcript.md"
echo "  grep 'PBT\|PET.*proxy' $OUT/eval1/transcript.md"
echo "  grep 'standard.*factor\|tkm\|能源' $OUT/eval2/transcript.md"
