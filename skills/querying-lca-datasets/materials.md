# 材料参考表

## 目录
- [钢铁](#钢铁)
- [铝](#铝)
- [塑料](#塑料)
- [化工](#化工)
- [能源](#能源)
- [运输](#运输)
- [地区敏感度](#地区敏感度)
- [常见单位错配](#常见单位错配)
- [产品拆解示例](#产品拆解示例)

---

## 钢铁

| 用户说 | 行业术语 | 工艺含义 | 搜索词 | GWP |
|--------|---------|---------|--------|-----|
| 长流程/转炉钢 | BF-BOF | 铁矿石→高炉→转炉→粗钢 | blast furnace, basic oxygen furnace | 1.7-2.5 |
| 短流程/电炉钢 | EAF | 废钢→电弧炉→粗钢 | electric arc furnace, steel scrap | 0.4-0.8 |
| 半长流程 | DRI+EAF | 天然气直接还原+电弧炉 | direct reduced iron, electric arc furnace | 1.2-1.8 |
| 绿氢直还 | H-DRI+EAF | 绿氢还原铁+电弧炉 | hydrogen-based DRI, green steel | 0.3-0.6 |
| 热轧 | 热轧卷/板/型材 | 粗钢→加热→轧制 | hot rolling, steel coil/sheet/plate | 粗钢+0.1-0.3 |
| 冷轧 | 冷轧板/带 | 热轧→酸洗→冷轧 | cold rolling, steel sheet | 热轧+0.1-0.2 |
| 镀锌 | 热镀锌/电镀锌 | 冷轧板→镀锌 | galvanized steel, zinc coating | 冷轧+0.3-0.5 |
| 螺纹钢/钢筋 | 热轧棒材 | 长流程→热轧 | reinforcing steel, steel rebar | 2.0-2.5 |
| 不锈钢 | 304/316/430 | 电弧炉+AOD精炼 | stainless steel, chromium steel 18/8 | 4.5-6.5 |
| 球团/烧结矿 | 炼铁原料 | 铁矿粉造球/烧结 | iron ore pellet / sinter | 0.1-0.3 |

中国 ~90% 长流程。用户不指定时默认按长流程搜。

## 铝

| 用户说 | 工艺含义 | 搜索词 | GWP |
|--------|---------|--------|-----|
| 原铝/电解铝 | 氧化铝→电解 | primary aluminium, electrolysis | CN:14-20, EU:8-10 |
| 再生铝/二次铝 | 废铝→重熔 | secondary aluminium, scrap | 0.5-1.5 |
| 铝型材 | 挤压成型 | aluminium extrusion, profile | 基础铝+0.5-1.0 |
| 铝板/铝卷 | 轧制 | aluminium sheet, rolling | 基础铝+0.3-0.5 |
| 铝箔 | 极薄轧制(6-200μm) | aluminium foil | 基础铝+1.0-2.0 |
| 压铸铝 | ADC12等铸造合金 | aluminium die casting | 多用再生铝+铸造 |

原铝 vs 再生铝差 4-10 倍，**必须问**。

## 塑料

| 用户说 | 需要进一步区分 | 搜索词 | GWP |
|--------|--------------|--------|-----|
| PE/聚乙烯 | HDPE vs LDPE vs LLDPE | polyethylene, high/low density | 1.8-2.5 |
| PP/聚丙烯 | — (直接搜) | polypropylene, granulate | 1.5-2.5 |
| PVC/聚氯乙烯 | 硬质(管材) vs 软质(膜) | PVC suspension / PVC emulsion | 1.8-2.8 |
| PET | 瓶级 vs 纤维级 | PET bottle grade / PET fibre | 2.5-3.5 |
| ABS | — (直接搜) | acrylonitrile butadiene styrene | 3.0-4.0 |
| PC/聚碳酸酯 | — (直接搜) | polycarbonate | 5-7 |
| PA/尼龙 | PA6 vs PA66 | polyamide 6 / polyamide 6.6 | 6-9 |
| 改性/GF | 基材+玻纤比例 | glass fibre reinforced + 基材名 | 基材+10-30% |
| 再生塑料 | 哪种塑料的再生 | recycled + 具体塑料名 | 原生的30-70% |

用户说"塑料"必须问是哪种。说了具体名称(PP/ABS等)直接搜。

## 化工

| 用户说 | 歧义 | 关键区分 |
|--------|------|---------|
| NaOH/烧碱 | 氯碱联产，分配方法影响巨大 | 膜法 vs 隔膜法，分配方式 |
| 乙醇 | 石化法 vs 发酵法 = 2-3x | 合成 vs 生物基 |
| 氢气 | 灰氢 vs 蓝氢 vs 绿氢 = 5-10x | 天然气制氢 / 电解水 |
| 氨 | 天然气合成 vs 绿氨 = 3-5x | 常规 vs 绿色 |
| "助剂"/"添加剂" | 完全不知道是什么 | 必须问具体化学名或CAS号 |

## 能源

| 用户说 | 搜索词 | 关键变量 |
|--------|--------|---------|
| 电力/市电/网电 | electricity, grid mix | **地区** |
| 绿电 | electricity, wind/solar/hydro | 具体可再生类型 |
| 蒸汽 | steam, [pressure], from [fuel] | 压力等级 + 燃料类型 |
| 天然气(燃烧) | natural gas, burned in | 直接搜 |
| 天然气(原料) | natural gas, at plant | 上游开采 |
| 柴油(燃烧) | diesel, burned in | 直接搜 |

## 运输

| 用户说 | 需要区分 | 搜索词 |
|--------|---------|--------|
| 运输/物流 | 必须问运输方式 | — |
| 海运 | 集装箱 vs 散货 | container ship / bulk carrier |
| 公路/陆运 | 卡车吨位 | lorry, 16-32t / 3.5-7.5t |
| 铁路 | 电力 vs 内燃 | freight train, electric/diesel |
| 空运 | 客机腹舱 vs 货机 | air freight, long-haul |

---

## 地区敏感度

| 敏感度 | 材料 | 处理 |
|--------|------|------|
| 极高 | 电力、电解铝 | **必须问** |
| 高 | 钢铁、水泥 | 建议问 |
| 中 | 玻璃、纸 | 可以问 |
| 低 | 大宗塑料、基础化工品 | 不用问，GLO 可用 |

常用地区选项：中国/CN、全球平均/GLO、欧洲/RER、不限

---

## 常见单位错配

| 用户期望 | 数据库常用 | 换算提示 |
|---------|-----------|---------|
| 每米管材 | per kg | 需要线密度(kg/m) |
| 每平方米板材 | per kg | 需要面密度 = 密度×厚度 |
| 每个零件 | per kg | 需要单件重量 |
| 每 kWh 电池 | per kg | 需要能量密度(kWh/kg) |
| 每 tkm 运输 | per kg·km | 1 tkm = 1000 kg·km |
| 每升液体 | per kg | 需要密度 |

搜索用数据库原始单位(通常 per kg)，结果中提示用户换算方式。

---

## 产品拆解示例

用户说产品名时，先理解组成再决定搜什么。

**排水管**：PVC 管体 90-95% + 碳酸钙填料 3-5% + 稳定剂 2-3% → 数据库有 PVC pipe extrusion 完整数据集

**电缆**：铜导体 + XLPE/PVC 绝缘 + 钢带铠装 + PVC 护套 → 4 种材料分别搜

**瓦楞纸箱**：面纸 55-65% + 瓦楞芯纸 35-45% → 数据库有 corrugated board 聚合数据集

**锂电池包**：正极(NMC/LFP) + 负极石墨 + 电解液 + 铜箔/铝箔 + 壳体 → 先问化学体系

**太阳能板**：玻璃 65-70% + 硅电池 + EVA + 铝框 → Ecoinvent 有聚合数据集

**LED 灯泡**：铝散热器 + PC 灯罩 + PCB 驱动 + LED 芯片 → 按组件分别搜

**T 恤(棉)**：棉纤维 85-92% + 涤纶缝线 + 染整化学品 → 湿法加工占碳足迹 30-50%

拆解知识不够时，用 web search 查产品组成。
