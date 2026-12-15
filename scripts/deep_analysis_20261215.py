#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-15 (周二交易日盘前 08:4x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261215ZZ
当日报告 = reports/2026-12-15-选股报告.md (2026-12-15 08:02:03 盘前版, 涨跌幅=昨收=12-14 周一收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  600438 通威股份 (Top10#1+强势榜, 报告综合 65, 技术分 78, +4.55%, 软止损 11.59, MA多头MACD金叉)
  605577 龙版传媒 (Top10#2+强势榜, 报告综合 65, 技术分 78, +4.41%, 软止损 19.04, MA多头MACD金叉)
  603305 旭升集团 (Top10#3+活跃榜, 报告综合 65, 技术分 78, +4.26%, 软止损 12.36, MA多头MACD金叉)
  600085 同仁堂   (Top10#4+活跃榜, 报告综合 65, 技术分 78, +3.91%, 软止损 24.98, MA多头MACD金叉)
  600096 云天化   (Top10#5+活跃榜, 报告综合 65, 技术分 78, +3.59%, 软止损 26.29, MA多头MACD金叉)
  600150 中国船舶 (Top10#6+潜力榜, 报告综合 65, 技术分 78, +3.10%, 软止损 35.76, MA多头MACD金叉)
  002268 电科网安 (Top10#7+强势榜, 报告综合 64, 技术分 78, +4.68%, 软止损 24.96, MA多头MACD金叉)
  000888 峨眉山Ａ (Top10#8+活跃榜, 报告综合 64, 技术分 78, +4.30%, 软止损 14.59, MA多头MACD金叉)
  002128 电投能源 (Top10#9+活跃榜, 报告综合 64, 技术分 78, +3.90%, 软止损 26.07, MA多头MACD金叉)
  002603 以岭药业 (Top10#10+活跃榜, 报告综合 64, 技术分 78, +3.90%, 软止损 15.49, MA多头MACD金叉)
基准 = 12-14 周一收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612141614xx 口径):
      上证 3632.59 +0.10% · 深成 10748.88 +0.60% · 创业板 2322.64 +0.25% · 科创50 1333.12 -1.10%
      → 四均 -0.038% · 大盘平均 +0.29% (报告口径) · 涨停 50/跌停 6 · 情绪 63 回暖/仓位 70%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-14 回暖分化日 (科创50 -1.10% 唯一下跌), 报告池 10 只全部红盘
      +3.10%~+4.68% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件)
      无法自动触发 — 背离仅定性层标出; ②600438 通威 -67.59 亿 / 002268 电科网安 -2.13 亿
      → 累计亏损硬约束触发 净利分支记 0; ③600150 中国船舶 gap -79.3pp / 002128 电投能源
      gap -15.6pp 系「扣非增速快于归母」的有利方向背离 (非经常损益为负拖累表观, 主业更硬),
      与增收不增利相反; ④000888 峨眉山Ａ 换手 31.88% 超级爆量 + 002268 换手 16.66% 情绪特征;
      ⑤600438 PE -4.87 负值 / 002268 PE 373 失真
在途敞口 (ZZ 腿): 603025 大豪科技 (20261214ZZ gid=2316 昨日 Top1, 软止损 14.02, 12-14 收 14.15
      -2.08% 浮盈 -2.1% 未破但距止损仅 0.9% ⚠️) + 002517 恺英网络 (20261211ZZ, 软止损 14.64, 12-14
      收 15.34 -0.20% 浮盈 +1.7% 未破 ✅) + 601225 陕西煤业 (20261210ZZ, 软止损 28.13, 12-14 收
      29.15 -0.85% 浮盈 -0.2% 未破 ✅) + 000657 中钨高新 (20261209ZZ, 软止损 36.30, 12-14 收 35.66
      -1.14% 持续已破 🔴) + 002414 高德红外 (20261204ZZ, 软止损 10.84, 12-14 收 10.30 -0.19%
      连续第 4 日已破 🔴) — 破位判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests
import data_sources as ds
from deep_analysis_20261022 import kline, tech_score, val_score, rating_of
from deep_analysis_20261203 import fin_extract, quality_metrics, fund_score_with, yoy_disp

TODAY = "2026-12-15"
BASE_DATE = "2026-12-14"   # K 线末日 / 收盘基准 (12-14 周一, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261215.json")
RUN_ID = "01a2771b-c657-76fb-8740-d56b3eb4f396"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-14 收盘基准 (腾讯快照 202612141614xx 冻结口径, 与报告头部互证: 上证 3632.59 +0.10% ✓)
IDX_CLOSE = {"sh000001": 0.10, "sz399001": 0.60, "sz399006": 0.25, "sh000688": -1.10}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -0.038
SH_CLOSE = 0.10            # 上证 收 3632.59
MK_AVG_ALL = 0.29          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 63, "label": "回暖", "position": 0.70, "zt_count": 50, "dt_count": 6,
        "trade_advice": "正常交易"}

NAMES = {"600438": "通威股份", "605577": "龙版传媒", "603305": "旭升集团", "600085": "同仁堂",
         "600096": "云天化", "600150": "中国船舶", "002268": "电科网安", "000888": "峨眉山Ａ",
         "002128": "电投能源", "002603": "以岭药业"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "600438": "光伏设备 + 农业 (高纯多晶硅产能全球前列: 四川永祥, 通威农业水产饲料龙头, "
              "2026 光伏产业链价格战/产能出清期, 多晶硅价格低位 \"反内卷\"减产预期)",
    "605577": "出版传媒 (黑龙江出版集团教材教辅出版发行龙头, 区域垄断性教材教辅现金流, "
              "黑龙江国资; 出版传媒+数字教育转型)",
    "603305": "汽车零部件 (精密铝合金压铸: 车身结构件/底盘系统/电池盒壳体, 特斯拉产业链核心"
              "供应商, 新能源轻量化, 浙江宁波)",
    "600085": "中药 (老字号龙头: 安宫牛黄丸/同仁牛黄清心丸/六味地黄丸, 350 年品牌, 北京国资"
              "同仁堂集团)",
    "600096": "化工 (磷化工一体化龙头: 云南磷矿储量+磷肥/复合肥+磷酸铁锂原料, 亚洲最大磷肥"
              "生产企业之一, 云天化集团)",
    "600150": "船舶制造 (全球造船龙头: 中国船舶集团旗下江南造船/外高桥造船/沪东中华核心船厂"
              "上市主体, 新造船周期量价齐升, LNG 船/大型集装箱船高端船型)",
    "002268": "计算机 (网络安全: 中国电科旗下网安平台, 原卫士通重组更名, 密码/保密通信/安全"
              "整柜, 三十所背景)",
    "000888": "旅游 (自然景点: 峨眉山景区索道+门票+宾馆酒店, 世界文化与自然双遗产, 乐山市国资)",
    "002128": "煤炭开采 + 电解铝 (煤电铝一体化: 蒙东霍林河褐煤露天矿 + 电解铝 86 万吨 + 绿电"
              "自供, 国家电投旗下, 电解铝价格高位受益)",
    "002603": "中药 (中药创新药: 连花清瘟/络病理论+通心络/参松养心, 河北石家庄, 创新中药研发"
              "管线)",
}

BUSINESS = {
    "600438": ("通威股份 —— 光伏硅料+水产饲料双龙头 (四川永祥高纯多晶硅产能全球前列 + 通威农业"
               "水产饲料): 2026 光伏产业链价格战/产能过剩, 多晶硅价格低位, 行业 \"反内卷\" 减产"
               "预期是唯一期权。2026 前三季营收 583.37 亿 (-9.70%), 归母 -67.59 亿 (亏损收窄 "
               "28.2%, 去年同期 -52.70 亿), 扣非 -68.68 亿 (收窄 25.5%) — 🔴 累计亏损硬约束触发"
               " (净利分支记 0), Q3 单季归母 -16.39 亿 (同比亏扩, 去年同期 -3.15 亿)。ROE -22.04% "
               "全池最低, 负债率 75.60% 全池最高 — 12-14 换手 1.93% 量比 3.85 全池最高放量"),
    "605577": ("龙版传媒 —— 黑龙江出版传媒龙头 (黑龙江出版集团教材教辅出版发行, 黑龙江国资): "
               "区域教材教辅垄断性现金流, 出版传媒+数字教育转型。2026 前三季营收 13.32 亿 "
               "(+3.80%), 归母 2.65 亿 (-9.80%), 扣非 2.32 亿 (+0.10%) — 归母扣非背离 9.9pp "
               "(未达 15pp 修正阈值), Q3 单季归母 1.87 亿 (+7.2%) 但扣非 +0.0% 持平 — 增长靠"
               "非经常损益。ROE 6.47%, 负债率 32.72% 稳。PE_TTM 44.69 偏高 / PB 2.13 — 12-14 "
               "换手 10.63% 全池第二高"),
    "603305": ("旭升集团 —— 汽车精密铝合金压铸龙头 (浙江宁波, 特斯拉产业链核心): 车身结构件/"
               "底盘系统/电池盒壳体, 新能源轻量化。2026 前三季营收 36.62 亿 (+13.50%), 归母 3.15 "
               "亿 (+4.90%), 扣非 2.67 亿 (-0.10%) — 增收不增利倾向 (gap 5.1pp 未达修正阈值), "
               "Q3 单季归母 0.77 亿 (-22.5%) 扣非 -29.4% 单季明显恶化。ROE 3.36% 全池偏低 "
               "(募投扩产摊薄), 负债率 28.17% 低。PE_TTM 38.76 / PB 1.57 — 汽车零部件板块 "
               "76.0% (38/50) 全库样本最厚强正"),
    "600085": ("同仁堂 —— 中药老字号龙头 (安宫牛黄丸/同仁牛黄清心丸/六味地黄丸, 350 年品牌, "
               "北京国资): 品牌中药+医药商业。2026 前三季营收 110.59 亿 (-16.90%), 归母 8.66 亿 "
               "(-26.50%), 扣非 8.42 亿 (-27.60%) — 双降, Q3 单季营收 -24.3% 归母 -39.9% 加速"
               "恶化 (医药反腐+渠道去库存+高毛利品类消化)。ROE 6.30%, 负债率 27.48%。PE_TTM "
               "40.24 / PB 2.57 — 12-14 换手 2.20% 量比 1.67"),
    "600096": ("云天化 —— 磷化工一体化龙头 (云南: 磷矿储量+磷肥/复合肥+磷酸铁锂原料): 2026 磷肥/"
               "磷矿价格从 2025 高位回落。2026 前三季营收 317.11 亿 (-15.80%), 归母 36.78 亿 "
               "(-22.30%), 扣非 35.20 亿 (-23.80%) — 双降, Q3 单季归母 7.44 亿 (-62.2%) 扣非 "
               "-66.4% 大幅恶化。ROE 14.27% 仍优秀, 负债率 47.57%。PE_TTM 12.05 全池次低 / "
               "PB 1.92 — 12-14 换手 2.14% 量比 1.61; 低估值 vs 盈利下行并存"),
    "600150": ("中国船舶 —— 全球造船龙头 (中国船舶集团旗下江南造船/外高桥造船/沪东中华核心船厂"
               "上市主体): 新造船周期量价齐升, 高价订单结转+钢价低位利润弹性, LNG 船/大型集装箱"
               "船高端船型在手订单饱满 (订单排至 2028+)。2026 前三季营收 1311.18 亿 (+22.10%), "
               "归母 134.40 亿 (+129.70%), 扣非 135.41 亿 (+209.00%) — 三驾马车同向大增且扣非"
               "增速更快 (gap -79.3pp 方向有利: 非经常损益为负拖累表观, 主业更硬), Q3 单季归母 "
               "34.87 亿 (+68.1%) 扣非 +154.7%。ROE 8.74% (重资产改善中), 负债率 63.46% (船厂"
               "预收款特性) — 12-14 换手 1.10% 量比 1.29 温和"),
    "002268": ("电科网安 —— 中国电科旗下网络安全平台 (原卫士通重组更名, 三十所背景): 密码/"
               "保密通信/安全整柜。2026 前三季营收 6.46 亿 (-14.70%), 归母 -2.13 亿 (同比持平 "
               "-0.3%), 扣非 -2.32 亿 (持平 -0.1%) — 🔴 累计亏损硬约束触发 (净利分支记 0); 网安"
               "行业收入确认集中 Q4, 前三季亏损系季节性但硬约束规则不看季节性。Q3 单季营收 -34.1% "
               "萎缩。ROE -3.92%, 负债率 21.98% 低。PE_TTM 373.44 失真 / PB 4.01 — 12-14 换手 "
               "16.66% 高 + 量比 0.86 缩量, 情绪股特征"),
    "000888": ("峨眉山Ａ —— 四川峨眉山景区运营商 (索道+门票+宾馆酒店, 世界文化与自然双遗产, 乐山"
               "市国资): 区域自然景区。2026 前三季营收 6.66 亿 (-9.10%), 归母 2.13 亿 (-9.00%), "
               "扣非 2.14 亿 (-7.70%) — 客流回落双降, Q3 单季营收 -19.0% 归母 -19.8%。ROE "
               "7.61%, 负债率 25.44% 低。PE_TTM 39.83 / PB 2.83 — 12-14 换手 31.88% 全池最高"
               "超级爆量 + 量比 3.61 全池第二, 疑似情绪资金炒作 (文旅题材), 基本面不支持"),
    "002128": ("电投能源 —— 国家电投旗下煤电铝一体化 (蒙东霍林河褐煤露天矿 + 电解铝 86 万吨 + "
               "绿电自供): 2026 电解铝价格高位 + 煤价稳健双击。2026 前三季营收 371.21 亿 "
               "(+19.60%), 归母 76.85 亿 (+43.60%), 扣非 64.16 亿 (+59.20%) — 三驾马车同向高增"
               "且扣非更快 (gap -15.6pp 方向有利), Q3 单季归母 23.92 亿 (+32.6%) 扣非 +82.2%。"
               "ROE 13.92%, 负债率 27.94% 低。PE_TTM 10.84 全池最低 / PB 1.52 — 12-14 换手 "
               "1.08% 量比 1.05 平量"),
    "002603": ("以岭药业 —— 中药创新药龙头 (连花清瘟/络病理论+通心络/参松养心/芪苈强心, 河北"
               "石家庄): 创新中药研发管线+中药集采适应期。2026 前三季营收 59.68 亿 (+1.70%), "
               "归母 10.96 亿 (+9.50%), 扣非 10.60 亿 (+9.70%) — 干净稳健微增 (gap -0.2pp 无"
               "背离), Q3 单季归母 3.39 亿 (+2.0%) 延续。ROE 9.74%, 负债率 20.57% 最低之一。"
               "PE_TTM 19.31 / PB 2.37 — 12-14 换手 2.51% 量比 2.17 放量"),
}

NEIGHBORS = {
    "600438": ["饲料"],
    "605577": ["传媒"],
    "603305": [],
    "600085": ["化学制药"],
    "600096": ["磷化工及磷酸盐", "复合肥"],
    "600150": [],
    "002268": ["软件开发", "计算机设备"],
    "000888": [],
    "002128": ["有色金属"],
    "002603": ["化学制药"],
}

RISKS = {
    "600438": [
        "🔴 **累计亏损硬约束**: 归母 -67.59 亿 / 扣非 -68.68 亿仍巨额亏损, 净利分支记 0",
        "🔴 **ROE -22.04% 全池最低 + 负债率 75.60% 全池最高**: 硅料价格战下现金流与偿债双压",
        "🟡 **光伏周期未见底**: 多晶硅价格低位, \"反内卷\" 减产预期能否落地尚不确定",
        "🟢 缓释项: 亏损收窄 28.2% / PB 1.75 净资产附近 / 邻近 饲料 100% (1/1) 薄正 / 量比 3.85 "
        "放量 (短线资金关注)",
    ],
    "605577": [
        "🟡 **归母 -9.8% 下滑**: 增长靠非经常损益 (扣非 +0.1% 持平), 背离 9.9pp 未达修正阈值 "
        "但定性标出",
        "🟡 **PE 44.69 偏高**: 出版业稳态现金流估值锚通常 15-25x, 溢价缺乏基本面支撑",
        "🟡 **换手 10.63% 全池第二**: 教材教辅股异常放量, 情绪退潮回撤风险",
        "🟢 缓释项: 营收 +3.8% 回暖 / Q3 单季归母 +7.2% / 教材教辅区域垄断现金流 / 本键 平面媒体 "
        "100% (1/1) + 邻近 传媒 100% (2/2) 板块双正 (样本均薄)",
    ],
    "603305": [
        "🟡 **增收不增利**: 营收 +13.5% vs 归母 +4.9% / 扣非 -0.1%, Q3 单季归母 -22.5% 扣非 "
        "-29.4% 单季明显恶化",
        "🟡 **ROE 3.36% 全池偏低 + PE 38.76**: 扩产摊薄期盈利效率未跟上估值",
        "🟡 **特斯拉链依赖**: 单一大客户占比高, 特斯拉销量波动直接传导",
        "🟢 缓释项: 营收 +13.5% 双位数 / 负债率 28.17% 低 / 汽车零部件板块 76.0% (38/50) 全库样本"
        "最厚强正 / 轻量化+机器人执行器第二曲线叙事",
    ],
    "600085": [
        "🔴 **双降加速**: 营收 -16.9% / 归母 -26.5% / 扣非 -27.6%, Q3 单季营收 -24.3% 归母 "
        "-39.9% 加速恶化",
        "🟡 **PE 40.24 与基本面背离**: 双降背景下 40x 估值缺乏支撑",
        "🟡 **中药板块中性**: 中药键 50% (2/4) 无方向",
        "🟢 缓释项: 安宫牛黄丸品牌稀缺性 (提价权期权) / 负债率 27.48% 低 / 老字号渠道韧性",
    ],
    "600096": [
        "🔴 **盈利加速恶化**: 归母 -22.3% / 扣非 -23.8%, Q3 单季 -62.2% 大幅恶化 (磷肥价格回落)",
        "🟡 **化工板块弱**: 本键 化工 0% (0/2) 薄负 + 邻近 磷化工及磷酸盐 0% (0/1) / 复合肥 "
        "40% (2/5) — 板块维度全负",
        "🟡 **周期下行**: 磷肥/磷矿价格从 2025 高位回落, 2026 磷酸铁锂需求支撑尚不足对冲",
        "🟢 缓释项: ROE 14.27% 仍优秀 / PE 12.05 全池次低 / 磷矿资源壁垒 (储量+采矿权)",
    ],
    "600150": [
        "🟡 **背离修正不可自动触发**: gap -79.3pp 系有利方向 (扣非 +209% 快于归母 +129.7%, 非经常"
        "损益为负拖累), OCF 摘要行缺失 → 增长质量修正无法自动触发, 定性层确认为质量增强而非恶化",
        "🟡 **重资产周期兑现风险**: 造船周期 2026-2027 高点预期已在估值部分定价, 订单交付节奏波动",
        "🟡 **换手 1.10% 全池最低**: 量能温和, 短线爆发力可能弱于情绪股",
        "🟢 缓释项: 三驾马车 +22.1%/+129.7%/+209% 全池最强 / 船舶制造板块 100% (3/3) 强正 / "
        "PE 17.97 合理 / 高端船型 (LNG/集装箱) 在手订单饱满",
    ],
    "002268": [
        "🔴 **累计亏损硬约束**: 归母 -2.13 亿 / 扣非 -2.32 亿仍负, 净利分支记 0 (Q4 收入确认"
        "季节性规则不看)",
        "🔴 **PE 373 失真 + 营收萎缩**: Q3 单季营收 -34.1%, PE_TTM 失去锚定意义",
        "🟡 **情绪股特征**: 换手 16.66% 高 + 量比 0.86 缩量上涨, 筹码博弈主导, 退潮风险大",
        "🟢 缓释项: 中国电科网安平台稀缺地位 (密码/保密牌照壁垒) / 负债率 21.98% 低 / 邻近 软件"
        "开发 60% (3/5) 弱正",
    ],
    "000888": [
        "🔴 **超级爆量异常**: 换手 31.88% 全池最高 + 量比 3.61, 疑似情绪资金炒作 (文旅题材), "
        "基本面 (-9% 双降) 完全不支持, 退潮回撤风险全池最大",
        "🔴 **双降**: 营收 -9.1% / 归母 -9.0% / 扣非 -7.7%, Q3 单季 -19%~-19.8% 恶化 (客流回落)",
        "🟡 **PE 39.83 高**: 景区稳态现金流估值锚通常 20-25x",
        "🟢 缓释项: 自然景点板块 100% (3/3) 强正 / 峨眉山双遗产稀缺资源 / 负债率 25.44% 低 / "
        "Q4 春节文旅日历效应",
    ],
    "002128": [
        "🟡 **煤炭开采板块偏负**: 本键 42.9% (3/7) 低于库整体 51.6%, 板块维度弱 (但公司实为煤电铝"
        "一体, 电解铝属性更强)",
        "🟡 **背离修正不可自动触发**: gap -15.6pp 系有利方向 (扣非 +59.2% 快于归母 +43.6%), 定性"
        "层确认为质量增强",
        "🟡 **电解铝价格周期**: 铝价高位若回落, 利润弹性反向放大; 煤价政策敏感",
        "🟢 缓释项: 三驾马车 +19.6%/+43.6%/+59.2% 高增 / PE 10.84 全池最低 / ROE 13.92% / 负债率 "
        "27.94% 低 / 绿电自供成本优势",
    ],
    "002603": [
        "🟡 **增长温和**: 营收 +1.7% 仅微增, Q3 单季 +2.0% 无加速, 中药集采压价常态化",
        "🟡 **中药板块中性**: 中药键 50% (2/4) 无方向",
        "🟡 **连花清瘟基数依赖**: 呼吸类大单品流感季弹性与集采降价并存",
        "🟢 缓释项: 归母/扣非干净 +9.5%/+9.7% (gap -0.2pp 无背离) / ROE 9.74% / 负债率 20.57% "
        "最低之一 / PE 19.31 合理 / 邻近 化学制药 100% (2/2) + 量比 2.17 放量",
    ],
}

SECTOR_VERDICT = {
    "600438": ("本键 光伏设备 0.0% (0/1) 薄负 (样本薄); 邻近 饲料 100% (1/1) 薄正 — 板块维度中性, "
               "个股累计亏损硬约束主导 (板块 ≠ 个股)"),
    "605577": ("本键 平面媒体 100.0% (1/1) 薄正 (样本极薄); 邻近 传媒 100.0% (2/2) — 板块维度正"
               "但样本均薄, 参考价值有限; 个股归母下滑主导"),
    "603305": ("本键 汽车零部件 76.0% (38/50) 全库样本最厚强正 (库整体 51.6% 上方 +24pp) — 板块"
               "维度强正, 但个股 Q3 单季双位数恶化部分抵消 (板块 ≠ 个股)"),
    "600085": ("本键 中药 50.0% (2/4) 中性无方向; 邻近 化学制药 100% (2/2) 薄正 — 板块维度中性, "
               "个股双降加速主导"),
    "600096": ("本键 化工 0.0% (0/2) 薄负; 邻近 磷化工及磷酸盐 0.0% (0/1) / 复合肥 40.0% (2/5) — "
               "板块维度弱, 与个股盈利下行同向叠加"),
    "600150": ("本键 船舶制造 100.0% (3/3) 强正 (库整体 51.6% 上方 +48pp) — 板块维度强正, 与三驾"
               "马车基本面同向, 全池板块+个股共振最佳"),
    "002268": ("本键 计算机 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 软件开发 60% (3/5) "
               "弱正 / 计算机设备 40% (2/5) 弱负; 个股累计亏损硬约束主导"),
    "000888": ("本键 自然景点 100.0% (3/3) 强正 (库整体 51.6% 上方 +48pp) — 板块维度强正, 但样本"
               "仅 3 笔薄; 个股爆量炒作 vs 双降基本面背离主导"),
    "002128": ("本键 煤炭开采 42.9% (3/7) 偏负 (库整体 51.6% 下方 -9pp) — 板块维度弱, 但公司煤电铝"
               "一体属性板块键错位; 邻近 有色金属 50% (1/2) 中性; 个股高增基本面主导"),
    "002603": ("本键 中药 50.0% (2/4) 中性无方向; 邻近 化学制药 100.0% (2/2) 薄正 — 板块维度中性"
               "偏正, 与个股干净微增基本面不冲突"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261214)。"""
    m = re.search(r'重点关注 Top 10(.*?)(?=\n###|\Z)', text, re.S)
    rows = []
    for line in (m.group(1) if m else text).split("\n"):
        ls = line.strip()
        if not ls.startswith("|") or ls.startswith("|:"):
            continue
        cells = [c.strip() for c in ls.strip("|").split("|")]
        if len(cells) >= 8 and re.fullmatch(r"\d{6}", cells[2]):
            try:
                rank = int(cells[0])
            except ValueError:
                continue
            rows.append({"rank": rank, "code": cells[2], "name_raw": cells[1],
                         "v24_total": re.sub(r"\*", "", cells[7]) if len(cells) > 7 else None,
                         "stop_raw": cells[10] if len(cells) > 10 else None})
    return rows


def tencent_quotes(codes):
    """腾讯快照: 盘前=12-14 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
    syms = ",".join(("sh" if c.startswith(("6", "9")) else "sz") + c for c in codes)
    r = requests.get(f"https://qt.gtimg.cn/q={syms}", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    out = {}
    for m in re.finditer(r'v_(?:sh|sz)(\d{6})="([^"]+)"', r.text):
        p = m.group(2).split("~")
        try:
            out[m.group(1)] = (float(p[3]), float(p[32]), p[30], float(p[4]))
        except (ValueError, IndexError):
            continue
    return out


def sh_index_quote():
    """上证指数 sh000001 (指数必须显式 sh 前缀, 否则 sz000001=平安银行)。"""
    r = requests.get("https://qt.gtimg.cn/q=sh000001", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    m = re.search(r'v_sh000001="([^"]+)"', r.text)
    if not m:
        return None
    p = m.group(1).split("~")
    return float(p[3]), float(p[32]), p[30]


def trading_day_verify():
    """交易日三副腿核验 (周二: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 15)
    legs = {"weekday": "周二" if d.weekday() == 1 else f"非周二?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-15 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (eastmoney_pool) = 12-14 收盘口径。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(盘前): {e}")
    snap = check_ice_point_guard(sent={"score": SNAP["score"], "label": SNAP["label"],
                                       "zt_count": SNAP["zt_count"], "dt_count": SNAP["dt_count"]})
    return live, snap


def briefing_check():
    """早盘简报核验 (12-02 曾发生价格列代码碰撞事故, 必须复核)。"""
    brief = os.path.join(REPORT_DIR, TODAY, "盘前", f"{TODAY}_0830_早盘简报.md")
    ev = {"brief": brief, "exists": os.path.isfile(brief),
          "sh_price_claimed": None, "sh_change_claimed": None,
          "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在 (今日无早盘简报)"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(3)
    if ev["sh_price_claimed"] == 3632.59 and ev["sh_change_claimed"] == "+0.10%":
        ev["verdict"] = "简报上证 3632.59 +0.10% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3632.59 +0.10% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-14-深度分析-*.md)。"""
    code = rec["code"]
    t = rec["tech_stat"]; q = rec["quality"]; f = rec["fin"]
    sec_wr = rec["sector_win_rate"]
    nb = rec["neighbor_sectors"]
    nb_str = " · ".join(f"{k} {v}" for k, v in nb.items()) or "无邻近键"
    ocf_line = (f"{q['ocf_cum']/1e8:+.2f} 亿 (OCF/归母 {q['ocf_ratio']:.2f})"
                if q["ocf_cum"] is not None else "缺失 (摘要表无该行, 修正链不因此触发)")
    law = out["law_detail"][code]
    chg = rec["chg_pct"] or 0
    ttm_s = f"{q['ttm_ratio']:.3f}" if q["ttm_ratio"] is not None else "n/a"
    q_rev_s = f"{q['q_rev']/1e8:.1f}" if q["q_rev"] is not None else "n/a"
    q_gm_s = f"{q['q_gm']/1e8:.2f}" if q["q_gm"] is not None else "n/a"
    q_kf_s = f"{q['q_kf']/1e8:.2f}" if q["q_kf"] is not None else "n/a"
    q_rev_yoy_s = f"{q['q_rev_yoy']:+.1f}" if q["q_rev_yoy"] is not None else "n/a"
    loss_note = ("⚠️ **累计亏损**: 前三季扣非仍负, 净利分支记 0"
                 if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周一收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:03 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

## 一、投资评级与关键位

| 项目 | 值 |
|---|---|
| 投资评级 | **{rec['rating']}** |
| 综合评分 | **{rec['total']}** (0-100) |
| 分项 | 技术 {rec['tech_score']}/55 · 基本面 {rec['fund_score']}/30 · 估值 {rec['val_score']}/15 |
| 现价 | ¥{rec['price']} ({BASE_DATE} 收盘, 当日 {chg:+.2f}%) |
| 目标价 | ¥{rec['target']} (20日高 {t.get('hi20')} / +5%) |
| 止损价 | ¥{rec['report_stop']} (报告软止损, 距现价 {(rec['price']/rec['report_stop']-1)*100:+.1f}%) |
| 市值 | {rec['mcap_yi']} 亿 (流通 {rec['float_mcap_yi']} 亿) · PE_TTM {rec['pe_ttm']} · PB {rec['pb']} |

## 二、核心逻辑 (主营业务)

{BUSINESS[code]}

## 三、基本面快照 (2026 三季报, akshare 财务摘要, 官方口径)

| 指标 | 值 |
|---|---|
| 营业收入 | {f['rev_cum']/1e8:.2f} 亿 ({f['rev_yoy']:+.2f}%) |
| 归母净利 | {f['gm_cum']/1e8:.2f} 亿 ({yoy_disp(f['gm_cum'], f['gm_prior_cum'])}) |
| 扣非净利 | {f['kf_cum']/1e8:.2f} 亿 ({yoy_disp(f['kf_cum'], f['kf_prior_cum'])}) |
| Q3 单季 营收 | {q_rev_s} 亿 ({q_rev_yoy_s}%) |
| Q3 单季 归母 | {q_gm_s} 亿 ({yoy_disp(q['q_gm'], q['q_gm_prior'])}) |
| Q3 单季 扣非 | {q_kf_s} 亿 ({yoy_disp(q['q_kf'], q['q_kf_prior'])}) |
| 经营现金流 | {ocf_line} |
| ROE (摊薄) | {f['roe']:.2f}% |
| 资产负债率 | {f['debt_ratio']:.2f}% |
| 每股净资产 | ¥{f['bps']:.2f} |
| 增长质量 | {rec['quality_verdict']} |

{loss_note}

## 四、估值

PE_TTM {rec['pe_ttm']} / PB {rec['pb']} / 总市值 {rec['mcap_yi']} 亿

估值面 **{rec['val_score']}/15**: {'; '.join(rec['val_notes'])}。修正规则核验: 估值失真修正{'触发' if q['distorted'] else '未触发'} / PE 过低陷阱{'触发' if q['pe_trap'] else '未触发'} (TTM 归母/营收 = {ttm_s})。

## 五、技术面 (120 日)

{chr(10).join('- ' + n for n in rec['tech_notes'])}
- {BASE_DATE} {chg:+.2f}% (K线末日 {t.get('last_date')}, K线 {t.get('kline_len')} 根) | 换手 {rec['turnover_pct']}% 量比 {rec['vol_ratio']}

## 六、板块胜率 (策略回测样本)

- **本板块键: {rec['industry_sina']}** —— {sec_wr}
- 邻近: {nb_str}
- 结论: {rec['sector_verdict']}

## 七、风险提示

{chr(10).join('- ' + l for l in rec['risk_lines'])}

## 八、结论

**铁律核验 (基准 {BASE_DATE}: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}**

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周二交易日盘前, 数据基准 {BASE_DATE} 周一收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:03 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3632.59 | 热点: 数据获取中")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周二" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3632.59 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3632.59 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.10/深成+0.60/创业板+0.25/科创50-1.10) | 大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 ----
    with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
        rt = json.load(f)
    sector_stats = rt.get("sector_stats", {})
    rt_meta = {"generated": rt.get("generated_at", "")[:10], "sectors": len(sector_stats),
               "records": rt.get("total_records"),
               "overall": rt.get("overall_win_rate")}
    print(f"📊 板块胜率库 ({rt_meta['generated']}): {rt_meta['sectors']} 板块 | "
          f"整体胜率 {rt_meta['overall']:.1f}% ({rt_meta['records']} 笔)")

    # ---- 冰点守卫 ----
    live, snap = guard_check()
    print(f"\n🛡 P0 冰点守卫: 快照口径 情绪{snap['sentiment_score']}({snap['sentiment_label']}) "
          f"仓位{snap.get('position_ratio', SNAP['position'])*100:.0f}% is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 情绪{live['sentiment_score']}({live['sentiment_label']}) is_ice_point="
              f"{live['is_ice_point']} fallback={live['data_source_fallback']}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (技术50%+基本面30%+估值20%, 引擎 deep_analysis_20261022 + 全部修正规则) ===")
    for p in pool:
        code = p["code"]
        stop = float(p["stop_raw"]) if p.get("stop_raw") else None
        try:
            q = ds.tencent_quote([code]).get(code, {})
        except Exception as e:
            q = {}; print(f"  quote fail: {e}")
        price, pe, pb = q.get("price"), q.get("pe_ttm"), q.get("pb")
        try:
            kl = kline(code)
            ts_, tnotes, tstat = tech_score(kl, price)
        except Exception as e:
            ts_, tnotes, tstat = 25, [f"K线失败: {e}"], {}
        try:
            fin = fin_extract(code)
        except Exception as e:
            fin = {"period": None, "gm_cum": None, "gm_prior_cum": None, "gm_h1": None,
                   "gm_prior_h1": None, "kf_cum": None, "kf_prior_cum": None, "kf_h1": None,
                   "kf_prior_h1": None, "rev_cum": None, "rev_prior_cum": None, "rev_h1": None,
                   "rev_prior_h1": None, "gm_fy": None, "rev_fy": None, "ocf_cum": None,
                   "roe": None, "bps": None, "debt_ratio": None,
                   "gm_yoy": None, "kf_yoy": None, "rev_yoy": None, "error": str(e)[:80]}
        qm = quality_metrics(fin)
        # 累计亏损硬约束 v1: 双负 → 净利分支 0
        if qm["loss_cum"]:
            loss_note = (f"累计亏损: 归母 {fin['gm_cum']/1e8:.2f} 亿 / 扣非 {fin['kf_cum']/1e8:.2f} 亿 "
                         f"(增速% 失真, 记 0)")
            fs_, fnotes = fund_score_with(fin["kf_yoy"], fin["roe"], fin["rev_yoy"], loss_note=loss_note)
        elif qm["triggered"]:
            fs_, fnotes = fund_score_with(fin["kf_yoy"], fin["roe"], fin["rev_yoy"])
            fnotes = fnotes + [f"[{qm['trigger_reason']}] 归母 {fin['gm_yoy']:+.1f}% → 扣非 {fin['kf_yoy']:+.1f}%"]
        else:
            fs_, fnotes = fund_score_with(fin["gm_yoy"], fin["roe"], fin["rev_yoy"])
            fnotes = fnotes + ["无修正触发 (gap<15pp 或 OCF非负/缺失, 归母口径有效)"]
        vs_, vnotes = val_score(pe, pb)
        vs_adj = vs_
        if qm["distorted"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append("估值面失真修正: 单季归母转亏 → PE 记 0 只留 PB")
        if qm["pe_trap"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append(f"PE过低陷阱: 归母TTM/营收TTM = {qm['ttm_ratio']:.2f}x (>3) → PE 记 0 只留 PB")
        total = round(ts_ / 55 * 50 + fs_ / 30 * 30 + vs_adj / 15 * 20, 1)
        rating = rating_of(total)
        try:
            hi20 = tstat.get("hi20") or price * 1.05
            target = round(max(hi20, price * 1.05), 2)
        except Exception:
            target = round(price * 1.05, 2)
        # 板块: sina 主键 + 邻近键
        try:
            ind_sina = ds.industry_for_code(code)
        except Exception:
            ind_sina = None
        stat_key = ind_sina if ind_sina in sector_stats else None
        sec = sector_stats.get(stat_key, {}) if stat_key else {}
        sec_wr = (f"{sec.get('win_rate'):.1f}% ({sec.get('win_count')}/{sec.get('count')})"
                  if sec else "无记录(冷启动)")
        neighbors = {k: (f"{sector_stats[k]['win_rate']:.1f}% "
                         f"({sector_stats[k]['win_count']}/{sector_stats[k]['count']})")
                     for k in NEIGHBORS.get(code, []) if k in sector_stats}
        # 增长质量定性
        if qm["loss_cum"]:
            quality_verdict = (f"🔴 **累计亏损** (扣非前三季仍负): 增速% 失真失真, 修正规则由 "
                               f"累计亏损硬约束 v1 处理")
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
            if qm["gap"] < 0:
                quality_verdict = (f"🟢 归母/扣非增速差 {qm['gap']:+.1f}pp 系**有利方向** (扣非增速快于"
                               f"归母, 非经常损益为负拖累表观, 主业更硬), 增长质量修正不适用; "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 需跟踪"
                               if qm["q_gm_yoy"] is not None
                               else "🟢 有利方向背离, 修正不适用")
            else:
                quality_verdict = (f"🟡 归母/扣非增速背离 {qm['gap']:+.1f}pp (增收不增利/质量背离), 修正因 "
                               f"OCF 行缺失未自动触发 — 定性层标出; "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 需跟踪")
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp, 归母口径有效); "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 增速需跟踪"
                               if qm["q_gm_yoy"] is not None
                               else "🟢 无修正触发, 归母口径有效")
        results.append({
            "code": code, "name": NAMES[code], "rank": p["rank"], "price": price,
            "pe_ttm": pe, "pb": pb, "mcap_yi": q.get("mcap_yi"),
            "float_mcap_yi": q.get("float_mcap_yi"), "turnover_pct": q.get("turnover_pct"),
            "vol_ratio": q.get("vol_ratio"), "v24_score": p.get("v24_total"),
            "report_stop": stop,
            "tech_score": ts_, "fund_score": fs_, "val_score_raw": vs_, "val_score": vs_adj,
            "total": total, "rating": rating, "target": target,
            "tech_notes": tnotes, "fund_notes": fnotes, "val_notes": vnotes,
            "tech_stat": tstat, "fin": fin, "quality": qm,
            "quality_verdict": quality_verdict,
            "risk_lines": RISKS.get(code, []),
            "sector_verdict": SECTOR_VERDICT.get(code, "邻近键样本极薄, 中性参考"),
            "chg_pct": tstat.get("chg_1d", (q.get("change_pct"))), "chg_date": tstat.get("last_date"),
            "industry_sina": ind_sina, "sector_stat_key": stat_key, "sector_win_rate": sec_wr,
            "neighbor_sectors": neighbors})
        print(f"\n--- {code} {NAMES[code]} (Top10#{p['rank']}, 报告综合 {p.get('v24_total')}, 软止损 {stop}) ---")
        print(f"  {BASE_DATE} 收盘 {price} {(tstat.get('chg_1d') or 0):+.2f}% (K线末日 {tstat.get('last_date')}, "
              f"K线 {tstat.get('kline_len')} 根) | PE {pe} PB {pb} 市值 {q.get('mcap_yi')}亿 "
              f"换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
        print(f"  技术面 {ts_}/55: {'; '.join(tnotes)}")
        print(f"  基本面 {fs_}/30: {'; '.join(fnotes)}")
        ocf_s = (f"OCF {qm['ocf_cum']/1e8:.2f}亿 (OCF/归母 {qm['ocf_ratio']:.2f})"
                 if qm["ocf_cum"] is not None else "OCF 缺失 (摘要表无该行, 修正链不触发)")
        gm_disp = yoy_disp(fin["gm_cum"], fin["gm_prior_cum"])
        kf_disp = yoy_disp(fin["kf_cum"], fin["kf_prior_cum"])
        qgm_disp = yoy_disp(qm["q_gm"], qm["q_gm_prior"])
        qkf_disp = yoy_disp(qm["q_kf"], qm["q_kf_prior"])
        print(f"  财务质量: 累计归母 {fin['gm_cum']/1e8:.2f}亿 ({gm_disp}) / 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf_disp}) / "
              f"营收 {fin['rev_yoy']:+.2f}% | Q3单季 归母 {(qm['q_gm'] or 0)/1e8:.2f}亿 ({qgm_disp}) "
              f"扣非 {(qm['q_kf'] or 0)/1e8:.2f}亿 ({qkf_disp}) | {ocf_s} | "
              f"TTM 归母/营收 {(qm['ttm_ratio'] or 0):.3f} (陷阱阈值 3)")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop} "
              f"(距止损 {(price/stop-1)*100:+.1f}%)")
        print(f"  板块: sina[{ind_sina}] → 库键[{stat_key or '冷启动'}] {sec_wr} | "
              f"邻近: " + " · ".join(f"{k} {v}" for k, v in neighbors.items()))

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 ----
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE}: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%+大盘均{MK_AVG_ALL}% "
          f"+ 正盈利 + 评级≥增持65 + 未破止损 + 守卫放行) ===")
    law_detail, eligible = {}, []
    for r in results:
        chg = r["chg_pct"] or 0
        r["beat_four"] = chg > MK_FOUR_AVG
        r["beat_sh"] = chg > SH_CLOSE
        r["beat_mkt_avg"] = chg > MK_AVG_ALL
        r["pos"] = chg > 0
        r["stop_broken"] = r["price"] < (r["report_stop"] or 0)
        r["rating_ok"] = r["total"] >= 65
        ok = all([r["pos"], r["beat_four"], r["beat_sh"], r["beat_mkt_avg"],
                  r["rating_ok"], not r["stop_broken"], guard_pass])
        r["law_pass"] = ok
        law_detail[r["code"]] = [
            f"{'✅' if r['beat_four'] else '❌'} 胜四均: {chg:+.2f}% vs {MK_FOUR_AVG:+.3f}%",
            f"{'✅' if r['beat_sh'] else '❌'} 胜上证: vs {SH_CLOSE}%",
            f"{'✅' if r['beat_mkt_avg'] else '❌'} 胜大盘均: vs {MK_AVG_ALL}%",
            f"{'✅' if r['pos'] else '❌'} 正盈利",
            f"{'✅' if r['rating_ok'] else '❌'} 深度评级 ≥增持: {r['total']} {r['rating']}",
            f"{'✅' if not r['stop_broken'] else '❌'} 未破止损 {r['report_stop']}",
            f"{'✅' if guard_pass else '❌'} 守卫放行 (情绪 {SNAP['score']} {SNAP['label']})",
        ]
        if ok:
            eligible.append(r)
        print(f"  {r['code']} {r['name']}: {chg:+.2f}% → "
              f"{'✅' if r['beat_four'] else '❌'}四均 {'✅' if r['beat_sh'] else '❌'}上证 "
              f"{'✅' if r['beat_mkt_avg'] else '❌'}大盘均 {'✅' if r['pos'] else '❌'}正盈利 "
              f"深度{r['total']} {'✅' if r['rating_ok'] else '❌'}≥增持 "
              f"{'✅' if not r['stop_broken'] else '❌'}未破止损 {'✅' if guard_pass else '❌'}守卫 "
              f"→ {'✅达标' if ok else '❌未达标'}")
    recommend = eligible[0] if eligible else None
    if recommend:
        print(f"\n🏆 Top1 推荐: {recommend['code']} {recommend['name']} 深度 {recommend['total']} "
              f"{recommend['rating']} | 板块[{recommend['sector_stat_key'] or '冷启动'}] "
              f"{recommend['sector_win_rate']}")
    else:
        deep_top = results[0] if results else None
        print(f"\n🏁 0 推荐 (铁律无候选达标)")
        if deep_top:
            print(f"   深度排名 Top1 (仅排名, 非推荐): {deep_top['code']} {deep_top['name']} "
                  f"深度 {deep_top['total']} {deep_top['rating']} | 板块"
                  f"[{deep_top['sector_stat_key'] or '冷启动'}] {deep_top['sector_win_rate']}")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 在途敞口跟踪 (ZZ 腿: 603025 / 002517 / 601225 / 000657 / 002414) ----
    held_codes = ["603025", "002517", "601225", "000657", "002414"]
    held_quotes = tencent_quotes(held_codes)
    p0, c0, ts0, _ = held_quotes.get("603025", (None, None, None, None))
    p5, c5, ts5, _ = held_quotes.get("002517", (None, None, None, None))
    p1, c1, ts1, _ = held_quotes.get("601225", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    brk0 = p0 is not None and p0 < 14.02
    brk5 = p5 is not None and p5 < 14.64
    brk1 = p1 is not None and p1 < 28.13
    brk7 = p7 is not None and p7 < 36.30
    brk2 = p2 is not None and p2 < 10.84
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p0:
        print(f"   大豪科技 603025 (20261214ZZ gid=2316 昨日Top1): {BASE_DATE} 收 {p0} {c0:+.2f}% | "
              f"软止损 14.02 {'🔴已破' if brk0 else '⚠️未破但距止损仅0.9%'} (12-11 买入基准 14.45, 浮盈 "
              f"{(p0/14.45-1)*100:+.1f}%)")
    if p5:
        print(f"   恺英网络 002517 (20261211ZZ): {BASE_DATE} 收 {p5} {c5:+.2f}% | "
              f"软止损 14.64 {'🔴已破' if brk5 else '✅未破'} (12-10 买入基准 15.09, 浮盈 "
              f"{(p5/15.09-1)*100:+.1f}%)")
    if p1:
        print(f"   陕西煤业 601225 (20261210ZZ gid=2271): {BASE_DATE} 收 {p1} {c1:+.2f}% | "
              f"软止损 28.13 {'🔴已破' if brk1 else '✅未破'} (12-10 收 29.20, 浮盈 "
              f"{(p1/29.20-1)*100:+.1f}%)")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ gid=2251): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破(持续)' if brk7 else '✅已回上'} → 开盘后以实时价执行")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴已破(连续第4日)' if brk2 else '未破'} → 开盘后以实时价执行")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261214") or k.startswith("20261215")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261214*/20261215* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261215.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261215.py (sync_zz_20261214 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261215 gid={occ.get('20261215')} (今晨主链建, 暂空) 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:03 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-14)口径",
           "report_size": sz, "report_mtime": mt,
           "trading_day": True, "session": "trading_day_premarket",
           "generated": time.strftime("%H:%M:%S"), "run_id": RUN_ID,
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live["sentiment_score"], "label": live["sentiment_label"],
                           "is_ice_point": live["is_ice_point"],
                           "data_source_fallback": live["data_source_fallback"]} if live else None),
           "briefing_check": ev,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "engine_caveats": [
               "池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, 背离仅定性层标出",
               "600438 通威 -67.59亿 / 002268 电科网安 -2.13亿 → 累计亏损硬约束触发 净利分支记 0",
               "600150 中国船舶 gap -79.3pp / 002128 电投能源 gap -15.6pp 系有利方向背离 (扣非更快)",
               "000888 峨眉山Ａ 换手 31.88% 超级爆量 / 002268 换手 16.66% 情绪特征",
               "600438 PE -4.87 负值 / 002268 PE 373 失真"],
           "results": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                        if k not in ("fin", "quality")} for r in results],
           "eligible_pool": [r["code"] for r in eligible],
           "law_detail": law_detail,
           "recommend": ({"code": recommend["code"], "name": recommend["name"],
                          "total": recommend["total"], "rating": recommend["rating"],
                          "price": recommend["price"], "chg_pct": recommend["chg_pct"],
                          "target": recommend["target"], "stop": recommend["report_stop"],
                          "sector_stat_key": recommend["sector_stat_key"],
                          "sector_win_rate": recommend["sector_win_rate"],
                          "neighbor_sectors": recommend["neighbor_sectors"]} if recommend else None),
           "eastmoney_sync": {"action": sync_action, "result": sync_result,
                              "groups_20261214_20261215_occupied": occ}}
    # law_detail 补进 results 视图
    for r in out["results"]:
        r["law_detail"] = law_detail[r["code"]]
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    # ---- 生成单股深度分析 md ----
    for r in results:
        out_md = os.path.join(REPORT_DIR, f"{TODAY}-深度分析-{r['code']}.md")
        try:
            with open(out_md, "w") as f:
                f.write(md_report(r, rt_meta, out))
            print(f"MD: {out_md}")
        except Exception as e:
            print(f"MD FAIL {out_md}: {str(e)[:120]}")

    return out, recommend, ev


if __name__ == "__main__":
    main()