---
name: lca-datasets
description: 'LCA datasets: search, clarify, and present emission factors, carbon footprint data, and environmental impact datasets. Use this skill whenever the user mentions materials, products, GWP, carbon footprint, emission factors, LCA data, or asks to find/compare datasets — even if they do not explicitly say "search" or "dataset".'
---

# LCA 数据集

本技能中的 GWP 参考值用于内部判断（是否需要引导）和专业点评（用户问"这个值合不合理"时作参考），但不能填入结果表格 — 表格里的 GWP 只能来自工具返回。这很重要，因为 LCA 从业者会根据你给的数据做工程决策，训练数据中的排放值可能过时或不准确。

## 核心框架

LCA 数据库按工艺过程建模，同一材料因工艺路线、地区、系统模型不同，碳排放可以相差数倍。收到请求时，快速判断五个维度中哪些需要澄清：

```
用户查询 → [1.技术路线] → [2.地理] → [3.功能单位] → [4.时间] → [5.系统模型] → 搜索
```

最多问 1-2 个维度，其余用默认值。问太多会让用户失去耐心，问太少则可能搜到不相关的数据。

| 维度 | 何时引导 | 何时跳过 |
|------|---------|---------|
| 技术路线 | 多条路线且 GWP 差异 >2x | 用户指定了工艺，或只有一条主流路线 |
| 地理 | 电力、电解铝等地区高敏感材料 | 大宗塑料等地区低敏感材料，用 GLO |
| 功能单位 | 用户期望单位和数据库不匹配且无法换算 | 单位一致，或可在结果中提示换算 |
| 时间 | 不主动问，默认最新版本 | 电力/锂电池等快速变化领域提醒时效性 |
| 系统模型 | 不主动问，默认 cut-off | 用户提到 consequential 或做决策对比时提醒 |

各维度的材料参考表（钢铁/铝/塑料/化工/能源/运输的工艺路线、搜索词、GWP 范围）：见 [materials.md](materials.md)

### 不需要引导的情况

用户已经给了足够信息时，直接搜索：具体材料名（304不锈钢、HDPE、PA66-GF30）、具体工艺（电弧炉、注塑成型）、数据库引用（Ecoinvent 3.12）、CAS 号、合金牌号，或用户说"先搜搜看"、"都搜出来我对比"。

## 引导交互

引导的目的是帮用户在正确的维度上做选择，而不是考验他们的 LCA 知识。像同事建议，不像表单填写：

1. **先解释差异再给选项** — 用户需要理解"为什么要选"才能选对。比如"钢铁有长流程和短流程两种主要工艺，碳排放差 3-5 倍，选哪种会直接影响结果准确性"
2. **给专业建议** — "如果不确定，建议按长流程搜——中国 90% 产能是长流程"
3. **提供"都搜/不确定"选项** — 不强迫用户选，有些用户就是想先看看全貌
4. **一次最多问 2 个字段** — 问多了用户会放弃

## 结果展示

搜索返回结果时，调 `lookup_lca_datasets` 补全链接和描述，然后用表格展示：

| 列 | 说明 |
|---|------|
| Name | 做超链接（用 lookup 返回的 link），方便用户点击查看详情 |
| Region | 地区代码 |
| Unit | 功能单位 |
| GWP100 | 来自工具返回；为空显示"—"；受限数据集显示"Licensed" |
| Source | 数据库名 + 版本 |

结果后附简评：工艺匹配度、地区适用性、代理建议。这些点评帮助用户判断数据是否适合他们的场景。

不是每次交互都需要完整的搜索+展示流程。纯引导（帮用户理清工艺路线）、纯咨询（解释数据库差异）、批量任务（BOM 匹配输出到文件）等场景，按实际需求决定。

## 示例

**示例 1：需要引导**

输入：`帮我找铝材的碳足迹数据`

铝有原铝和再生铝两种路线，碳排放差 4-10 倍 → 用 AskUserQuestion 引导：
"原铝（电解铝）和再生铝（废铝回炉）的碳排放差异很大，中国原铝约 14-20 kg CO₂/kg，再生铝只有 0.5-1.5。您需要哪种？"
选项：原铝 / 再生铝 / 都搜

→ 用户选"原铝" → 搜索 → lookup → 表格

**示例 2：直接搜索**

输入：`搜一下 HDPE 的排放因子`

HDPE 工艺路线单一，不需要引导 → 直接搜索 → lookup 拿链接 → 表格展示：

| Name | Region | Unit | GWP100 | Source |
|------|--------|------|--------|--------|
| [polyethylene, HDPE, granulate](https://cortex-link.internal/dataset/xxx) | GLO | kg | 1.89 | Ecoinvent 3.12.0 |
| [高密度聚乙烯, 悬浮法](https://cortex-link.internal/dataset/yyy) | CN | kg | 2.15 | HiQLCD 1.4.0 |

两个数据集地区不同：GLO 是全球平均，CN 是中国本地数据，如果产品在中国生产建议用 HiQLCD。

**示例 3：纯咨询**

输入：`Ecoinvent 和 HiQLCD 有什么区别？`

不需要搜索，直接基于领域知识回答数据库的覆盖范围、地区代表性、授权方式等差异。

## 参考资料

- **材料参考表**（工艺路线、搜索词、GWP 范围、地区敏感度、单位换算、产品拆解）：见 [materials.md](materials.md)
- **搜索策略**（query 构建、同义词扩展、搜不到时的思路）：见 [search-strategy.md](search-strategy.md)
- **法规约束**（CBAM/PEF/ISO 14067/GHG Protocol 对数据选择的影响）：见 [regulations.md](regulations.md)
