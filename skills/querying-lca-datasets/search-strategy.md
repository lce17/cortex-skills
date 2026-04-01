# LCA 数据库搜索策略

## 核心概念

LCA 数据库按**工艺过程**建模，不是按商品名索引。搜索本质是把用户说的"东西"翻译成数据库里的"工艺过程"。

每个数据集有 `name`（工艺活动名）和 `ref_product`（参考产品）。判断是否匹配看 ref_product，不是 name。

## 搜索策略

1. **query 必须用英文**，贴近数据库命名风格：`"hot rolling, steel coil"`, `"polyethylene production"`
2. **entity_terms 是关键**——放入双语同义词（中文名、英文名、缩写、化学名、商品名）扩大召回
3. **location_codes 是偏好不是过滤**——传 `CN*` 让中国数据靠前，不会排除全球数据
4. **多轮搜索是常态**——第一次搜不到换同义词、上位概念、上游原材料重试

## 搜不到时的思路

没有精确匹配是常态。LCA 工程师会想这个东西的本质是什么：

- 什么材料做的？→ 搜上游原材料（铜管 → cathode copper）
- 属于什么大类？→ 搜上位概念（AKD 施胶剂 → oleochemical）
- 最接近的工艺？→ 用近似工艺代理（中压蒸汽 → 低压蒸汽）
- 贡献有多大？→ 用量 <1% 的辅料可用通用化学品代理

代理是 LCA 标准做法，标注清楚代理关系和偏差方向即可。

## 工具

- `search_lca_datasets` — 搜索，返回 `{key, name, loc, unit, score, src, ref, uuid, gwp, model}`
- `lookup_lca_datasets` — 补全链接和描述

search 参数：`query`（英文）、`entity_terms`（双语同义词）、`location_codes`（地区偏好）、`dataset_uuid`（谱系探索）、`enable_deduplication`（去重开关）、`sources`、`size`

## 数据库别名

HaiKe / HiQ / 海科 → HiQLCD | EI → Ecoinvent | CM → CarbonMinds | 天工 → TianGong | EF → Environmental Footprints
