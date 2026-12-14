#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-14 (周一交易日盘前 08:3x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261214ZZ
当日报告 = reports/2026-12-14-选股报告.md (2026-12-14 08:02:00 盘前版, 涨跌幅=昨收=12-11 周五收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  603486 科沃斯   (Top10#1+强势榜, 报告综合 65, 技术分 78, +4.96%, 软止损 57.91, MA多头MACD金叉)
  603379 三美股份 (Top10#2+强势榜, 报告综合 65, 技术分 78, +4.79%, 软止损 45.88, MA多头MACD金叉)
  603040 新坐标   (Top10#3+活跃榜, 报告综合 65, 技术分 78, +3.95%, 软止损 47.53, MA多头MACD金叉)
  600505 西昌电力 (Top10#4+活跃榜, 报告综合 65, 技术分 78, +3.94%, 软止损 11.0, MA多头MACD金叉)
  603708 家家悦   (Top10#5+活跃榜, 报告综合 65, 技术分 78, +3.94%, 软止损 10.75, MA多头MACD金叉)
  600895 张江高科 (Top10#6+活跃榜, 报告综合 65, 技术分 78, +3.28%, 软止损 29.36, MA多头MACD金叉)
  603025 大豪科技 (Top10#7+活跃榜, 报告综合 65, 技术分 78, +3.07%, 软止损 14.02, MA多头MACD金叉)
  603711 香飘飘   (Top10#8+潜力榜, 报告综合 65, 技术分 78, +4.92%, 软止损 12.19, MA多头MACD金叉)
  603915 国茂股份 (Top10#9+潜力榜, 报告综合 65, 技术分 78, +4.51%, 软止损 15.52, MA多头MACD金叉)
  600694 大商股份 (Top10#10+潜力榜, 报告综合 65, 技术分 78, +4.49%, 软止损 14.9, MA多头MACD金叉)
基准 = 12-11 周五收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612111614xx 口径):
      上证 3629.10 -0.65% · 深成 10684.36 -1.03% · 创业板 2316.96 -0.96% · 科创50 1347.97 -2.82%
      → 四均 -1.365% · 大盘平均 -0.83% (报告口径) · 涨停 57/跌停 6 · 情绪 45 分歧/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-11 大盘分歧下跌日 (科创50 -2.82%), 报告池 10 只全部红盘
      +3.07%~+4.96% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件)
      无法自动触发 — 603486 背离 16.2pp / 600505 背离 24.1pp 仅定性层标出; ②603711 香飘飘扣非
      -0.04 亿仍负 → 累计亏损硬约束触发 净利分支记 0; ③600505 PE 320 失真 + 换手 12.12% 全池最高
      纯情绪; ④603694 大商股份 PB 0.65 全池唯一破净但 Q3 单季 -66.4% 恶化
在途敞口 (ZZ 腿): 002517 恺英网络 (20261211ZZ gid=2296 上周五 Top1, 软止损 14.64, 12-11 收 15.37
      +1.86% 浮盈 ~+1.9% 未破 ✅) + 601225 陕西煤业 (20261210ZZ gid=2271, 软止损 28.13, 12-11 收
      29.40 +0.68% 浮盈 ~+0.7% 未破 ✅) + 000657 中钨高新 (20261209ZZ gid=2251, 软止损 36.30,
      12-11 收 36.07 -2.88% 再破 🔴) + 002414 高德红外 (20261204ZZ gid=2206, 软止损 10.84, 12-11
      收 10.32 -2.55% 连续第 3 日已破 🔴) — 破位判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell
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

TODAY = "2026-12-14"
BASE_DATE = "2026-12-11"   # K 线末日 / 收盘基准 (12-11 周五, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261214.json")
RUN_ID = "01a271f5-44f5-754f-8294-9052d38545fa"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-11 收盘基准 (腾讯快照 202612111614xx 冻结口径, 与报告头部互证: 上证 3629.10 -0.65% ✓)
IDX_CLOSE = {"sh000001": -0.65, "sz399001": -1.03, "sz399006": -0.96, "sh000688": -2.82}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -1.365
SH_CLOSE = -0.65           # 上证 收 3629.10
MK_AVG_ALL = -0.83         # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 45, "label": "分歧", "position": 0.50, "zt_count": 57, "dt_count": 6,
        "trade_advice": "正常交易"}

NAMES = {"603486": "科沃斯", "603379": "三美股份", "603040": "新坐标", "600505": "西昌电力",
         "603708": "家家悦", "600895": "张江高科", "603025": "大豪科技", "603711": "香飘飘",
         "603915": "国茂股份", "600694": "大商股份"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603486": "服务业机器人制造 (扫地机器人品牌科沃斯 + 添可智能生活电器, 全球家用服务机器人龙头)",
    "603379": "氟化工 (无水氢氟酸 + 第三代制冷剂 HFCs: R32/R134a/R125, 浙江金华, 制冷剂配额制下"
              "景气上行周期, 前身萤石-氢氟酸一体化)",
    "603040": "汽车零部件 (精密冷锻件: 发动机气门传动组液压挺柱/滚轮摇臂全球市占率领先, "
              "新能源热管理电子水泵/开关第二曲线, 浙江新昌)",
    "600505": "电力供应 (四川凉山彝族自治州地方独立电网: 水电+光伏+售电, 凉山州国资)",
    "603708": "零售 (山东生鲜超市龙头: 区域密集布点 + 生鲜直采供应链, 威海起家山东+河北+北京布局)",
    "600895": "园区开发 (上海张江科学城开发运营: 集成电路/生物医药/AI 产业载体 + 产业投资 "
              "\"基金+基地\"模式, 上海浦东国资)",
    "603025": "智能装备电控 + 白酒 (电脑刺绣机/缝制设备电控系统全球市占率领先, 2021 重组注入"
              "红星股份: 红星二锅头, 北京一轻控股旗下)",
    "603711": "软饮料 (冲泡奶茶龙头: 香飘飘杯装奶茶市占率领先 + Meco 果汁茶/兰芳园, Q4-Q1 冲泡旺季)",
    "603915": "通用设备 (减速机龙头: 齿轮减速机/蜗轮蜗杆, 下游起重/物流/工业自动化, 江苏常州)",
    "600694": "零售 (东北多业态零售龙头: 大商集团百货/超市/购物中心, 大连起家东北+河南)",
}

BUSINESS = {
    "603486": ("科沃斯 —— 全球家用服务机器人龙头 (扫地机器人品牌科沃斯 + 添可 Tineco 智能生活电器 "
               "(洗地机品类开创者)): 双品牌矩阵, 海外收入占比高。2026 前三季营收 149.88 亿 (+16.39%), "
               "归母 13.69 亿 (-3.47%), 扣非 10.31 亿 (-19.71%) — ⚠️ 增收不增利: 归母/扣非增速背离 "
               "16.2pp (价格战/买量费用挤压), 且 Q3 单季归母 1.21 亿 (-72.43%) 单季大幅恶化。ROE "
               "14.04% 尚可, 负债率 49.57%。PE_TTM 20.3 / PB 3.56, 市值 344.83 亿 — 12-11 换手 "
               "2.37% 量比 1.23 温和放量"),
    "603379": ("三美股份 —— 氟化工/制冷剂龙头 (浙江金华): 无水氢氟酸-萤石一体化 + 第三代制冷剂 "
               "HFCs (R32/R134a/R125), 制冷剂配额制下供给刚性 + 涨价周期, 2026 景气上行核心标的。"
               "2026 前三季营收 53.22 亿 (+20.16%), 归母 16.29 亿 (+2.38%), 扣非 15.95 亿 (+0.94%) "
               "— 营收高增 + 利润微增 (gap 1.4pp 干净无背离), 但 Q3 单季归母 5.59 亿 (-6.34%) 环比"
               "增速转弱需跟踪。ROE 18.67% 全池优秀, 负债率 19.46% 全池最低之一。PE_TTM 13.76 全池"
               "最低 / PB 3.31, 市值 288.76 亿 — 12-11 换手 2.37% 量比 2.94 全池最高放量"),
    "603040": ("新坐标 —— 汽车精密冷锻件龙头 (浙江新昌): 发动机气门传动组液压挺柱/滚轮摇臂全球"
               "市占率领先, 单车价值量低但壁垒高 (冷锻工艺), 新能源热管理电子水泵/开关总成第二"
               "曲线。2026 前三季营收 5.97 亿 (+0.65% 停滞), 归母 1.73 亿 (-17.42%), 扣非 1.62 亿 "
               "(-17.70%) — 双降, Q3 单季归母 0.46 亿 (-32.09%) 加速恶化。ROE 10.91%, 负债率 "
               "12.06% 全池最低。PE_TTM 41.97 高估 / PB 6.18, 市值 96.7 亿 — 12-11 换手 6.86% "
               "量比 1.47; 汽车零部件板块 76.6% (36/47) 全池样本最厚强正"),
    "600505": ("西昌电力 —— 四川凉山州地方独立电网 (凉山州国资): 水电+光伏发电 + 供售电一体, "
               "州内电力供应主导。2026 前三季营收 10.33 亿 (-9.92%), 归母 0.13 亿 (+8.09%) vs 扣非 "
               "0.09 亿 (-16.03%) — 归母扣非背离 24.1pp 全池最大 (非经常损益撑表观), Q3 单季归母 "
               "0.07 亿 (-25.54%)。ROE 1.09% 全池最低之一, 负债率 65.6% 高。PE_TTM 320.18 失真 / "
               "PB 3.36, 市值 41.34 亿全池最小 — 12-11 换手 12.12% 全池最高超级爆量, 纯情绪小盘股, "
               "基本面不支持当前估值"),
    "603708": ("家家悦 —— 山东生鲜超市龙头 (威海起家): 区域密集布点 + 生鲜直采供应链 (胶东半岛"
               "根据地), 山东+河北+北京扩张, 含折扣店业态探索。2026 前三季营收 132.97 亿 (-2.14%), "
               "归母 2.18 亿 (+6.04%), 扣非 2.00 亿 (+1.56%) — 微增, Q3 单季归母 0.32 亿 (+40.35%) "
               "改善。ROE 9.18%, 负债率 80.81% 全池最高 (零售预收+租赁模式特性)。PE_TTM 32.19 / "
               "PB 2.89, 市值 68.6 亿 — 12-11 换手 8.39% 量比 0.98 平量"),
    "600895": ("张江高科 —— 上海张江科学城开发运营 (浦东国资): 集成电路/生物医药/AI 产业载体租赁"
               "+ 产业投资 \"基金+基地\"模式, 硬科技地产稀缺标的。2026 前三季营收 21.70 亿 (+8.28%), "
               "归母 4.93 亿 (-19.97%), 扣非 4.88 亿 (-20.48%) — 双降 (结转节奏+投资收益波动), Q3 "
               "单季归母 1.64 亿 (-33.70%)。ROE 3.60% 偏低, 负债率 63.44% 高。PE_TTM 54.32 / PB "
               "3.42, 市值 468.79 亿全池最大 — 12-11 换手 4.78% 量比 0.8 缩量"),
    "603025": ("大豪科技 —— 智能装备电控龙头 + 白酒双主业 (北京一轻控股旗下): 电脑刺绣机/缝制设备"
               "电控系统全球市占率领先, 2021 重组注入红星股份 (红星二锅头/龙徽白酒)。2026 前三季营收 "
               "27.27 亿 (+22.40%), 归母 7.72 亿 (+28.49%), 扣非 7.74 亿 (+25.68%) — 三驾马车同向"
               "双位数增长且干净 (gap 2.8pp 无修正触发), Q3 单季归母 2.40 亿 (+18.70%) 持续正增长。"
               "ROE 25.68% 全池最高, 负债率 40.02%。PE_TTM 18.31 / PB 5.37, 市值 160.28 亿 — "
               "12-11 换手 3.91% 量比 1.75 放量, +3.07% 涨幅温和, RSI 偏高 / pos20 高位突破区"),
    "603711": ("香飘飘 —— 冲泡奶茶龙头 (香飘飘杯装奶茶市占率领先): Meco 果汁茶/兰芳园液态第二"
               "曲线, Q4-Q1 冲泡旺季备货期。2026 前三季营收 18.60 亿 (+10.47%), 归母 0.12 亿 (扭亏, "
               "去年同期 -0.89 亿), 扣非 -0.04 亿 (亏损收窄 96.5%) — 🔴 扣非仍负 → 累计亏损硬约束"
               "触发 (净利分支记 0), Q3 单季归母 0.01 亿 (-88.09%) 微利。ROE 0.34% 全池最低, 负债率 "
               "37.25%。PE_TTM 26.44 / PB 1.5, 市值 51.9 亿 — 12-11 换手 7.48% 量比 1.18; 扭亏"
               "系低基数, 盈利能力尚未真实修复"),
    "603915": ("国茂股份 —— 通用减速机龙头 (江苏常州): 齿轮减速机/蜗轮蜗杆/工业齿轮箱, 下游起重/"
               "物流/工业自动化, 国产替代 SEW 等外资。2026 前三季营收 22.74 亿 (+14.46%), 归母 2.24 亿 "
               "(+20.80%), 扣非 1.90 亿 (+22.51%) — 干净双位数增长 (gap -1.7pp 无背离), Q3 单季归母 "
               "0.86 亿 (+9.11%) 延续。ROE 5.84% 偏低 (重资产扩张期), 负债率 34.45%。PE_TTM 39.06 / "
               "PB 2.78, 市值 105.06 亿 — 12-11 换手 4.03% 量比 1.88 放量; 机械基础件板块 85.7% "
               "(6/7) 强正"),
    "600694": ("大商股份 —— 东北多业态零售龙头 (大连起家): 大商集团百货/超市/购物中心, 东北+河南 "
               "网络, 含天狗电商/酒类经销。2026 前三季营收 48.43 亿 (+0.25% 停滞), 归母 4.06 亿 "
               "(-8.88%), 扣非 3.77 亿 (-7.24%) — 下滑, Q3 单季归母 0.21 亿 (-66.44%) 大幅恶化。"
               "ROE 4.54%, 负债率 45.91%。PE_TTM 12.9 低 / PB 0.65 全池唯一破净, 市值 58.18 亿 — "
               "12-11 换手 6.83% 量比 2.58 放量; 低估值 vs 基本面下行并存"),
}

NEIGHBORS = {
    "603486": ["小家电"],
    "603379": ["化工", "其他化学原料"],
    "603040": [],
    "600505": [],
    "603708": [],
    "600895": [],
    "603025": ["白酒", "专用设备"],
    "603711": ["食品综合"],
    "603915": [],
    "600694": [],
}

RISKS = {
    "603486": [
        "🟡 **增收不增利 (增长质量背离)**: 归母 -3.47% vs 扣非 -19.71% 背离 16.2pp, 且 Q3 单季归母 "
        "-72.43% 单季大幅恶化 (价格战/费用挤压), 增长质量修正因 OCF 行缺失未自动触发 — 定性标出",
        "🟡 **海外风险**: 海外收入占比高, 关税/汇率波动直接压利润",
        "🟡 **竞争加剧**: 石头科技/小米生态链价格战, 国内清洁电器景气下行",
        "🟢 缓释项: 营收 +16.39% 双位数扩张 / ROE 14.04% / 邻近 小家电 100.0% (8/8) 样本最厚全正 / "
        "本键 其它通用机械 100% (2/2)",
    ],
    "603379": [
        "🟡 **Q3 单季增速转弱**: 归母 5.59 亿 (-6.34%), 制冷剂涨价动能边际趋缓, 需跟踪 Q4 价格",
        "🟡 **配额政策依赖**: 制冷剂景气系配额制供给刚性驱动, 政策变量敏感",
        "🟡 **板块冷启动**: 氟化工及制冷剂键无胜率记录, 板块维度仅邻近化工 0% (0/2) 薄负",
        "🟢 缓释项: 营收 +20.16% 高增 / ROE 18.67% 全池优秀 / 负债率 19.46% 全池最低之一 / PE 13.76 "
        "全池最低 / 量比 2.94 全池最高放量",
    ],
    "603040": [
        "🔴 **主业双降**: 营收停滞 (+0.65%) / 归母 -17.42% / 扣非 -17.70%, Q3 单季 -32.09% 加速恶化",
        "🟡 **高估值**: PE 41.97 / PB 6.18, 基本面不支撑估值",
        "🟡 **燃油车依赖**: 气门传动组主业绑定燃油车市场, 新能源渗透率提升长期压制主业空间",
        "🟢 缓释项: 负债率 12.06% 全池最低 / 汽车零部件板块 76.6% (36/47) 全池样本最厚强正 / 热管理"
        "第二曲线",
    ],
    "600505": [
        "🔴 **估值失真**: PE 320.18, ROE 1.09% 全池最低之一, 基本面与估值完全脱节",
        "🔴 **归母扣非背离 24.1pp 全池最大**: 非经常损益撑表观 (+8.09% vs -16.03%), OCF 缺失修正未"
        "自动触发 — 定性标出",
        "🔴 **超级爆量过热**: 换手 12.12% 全池最高, 纯情绪小盘股, 退潮回撤风险全池最大",
        "🟢 缓释项: 凉山州水电/绿电叙事 (电改/电价政策期权) / 负债率 65.6% 高但电网类现金流稳定",
    ],
    "603708": [
        "🟡 **营收下滑**: -2.14%, 商超行业景气整体承压 (线上分流/即时零售冲击)",
        "🟡 **高杠杆**: 负债率 80.81% 全池最高 (预收+租赁模式特性, 真实偿债压力可控但表观高)",
        "🟡 **板块弱**: 超市键 0% (0/1) 薄负, 板块维度无支撑",
        "🟢 缓释项: Q3 单季归母 +40.35% 改善 / 归母 +6.04% 正增长 / 生鲜直采供应链壁垒 / 换手 8.39% "
        "活跃",
    ],
    "600895": [
        "🔴 **利润双降**: 归母 -19.97% / 扣非 -20.48%, Q3 单季 -33.70%, 结转节奏 + 投资收益波动",
        "🟡 **高估值低回报**: PE 54.32 / ROE 3.60% 偏低, 产业投资收益波动大",
        "🟡 **量能弱**: 量比 0.8 全池最低缩量, +3.28% 涨幅缺乏量能支撑",
        "🟢 缓释项: 张江科学城稀缺性 (硬科技地产 + AI/半导体产业叙事) / 营收 +8.28% / 浦东国资背景",
    ],
    "603025": [
        "🟡 **短线过热**: pos20 高位突破区 + 量比 1.75 放量, 追高回调风险 (报告禁追 >7%, 本股 +3.07% "
        "涨幅全池最低温和)",
        "🟡 **PB 5.37 偏高**: 估值面 PB 分支受压; 双主业 (电控 + 白酒) 估值锚复杂",
        "🟢 缓释项: 三驾马车干净同向 (营收+22.4/归母+28.5/扣非+25.7) / ROE 25.68% 全池最高 / PE 18.31 "
        "合理 / 本键 工控自动化 100% (6/6) + 邻近白酒 100% (5/5) 板块强正双击",
    ],
    "603711": [
        "🔴 **累计亏损硬约束**: 扣非 -0.04 亿仍负, 净利分支记 0; 归母 0.12 亿扭亏系低基数",
        "🔴 **盈利能力未修复**: ROE 0.34% 全池最低, Q3 单季归母 0.01 亿 (-88.09%), 冲泡品类萎缩"
        "(现制茶饮替代) 长期压制",
        "🟡 **第二曲线不确定**: Meco 果汁茶/兰芳园液态业务投入期, 盈利贡献有限",
        "🟢 缓释项: PB 1.5 全池次低 / Q4-Q1 冲泡旺季备货期 (日历效应) / 营收 +10.47% 回暖 / 邻近 "
        "食品综合 77.8% (7/9) 强正",
    ],
    "603915": [
        "🟡 **ROE 偏低**: 5.84% (重资产扩张期), PE 39.06 高于增长匹配度",
        "🟡 **通用设备周期**: 下游起重/物流资本开支周期波动, 减速机需求与制造业景气强相关",
        "🟢 缓释项: 三驾马车干净增长 (营收+14.5/归母+20.8/扣非+22.5) / 机械基础件 85.7% (6/7) 全池"
        "强正 / 量比 1.88 放量 / 国产替代逻辑",
    ],
    "600694": [
        "🔴 **利润加速恶化**: 归母 -8.88% / 扣非 -7.24%, Q3 单季 -66.44% 大幅恶化",
        "🟡 **营收停滞**: +0.25%, 东北零售市场容量收缩 + 电商/即时零售分流",
        "🟡 **板块冷启动**: 多业态零售键无胜率记录, 板块维度无参考",
        "🟢 缓释项: PE 12.9 低 / PB 0.65 全池唯一破净 (清算价值安全垫) / 量比 2.58 放量 / 国企改革"
        "预期",
    ],
}

SECTOR_VERDICT = {
    "603486": ("本键 其它通用机械 100.0% (2/2) 薄正 (样本薄); 邻近 小家电 100.0% (8/8) 样本最厚全正 — "
               "板块维度强正, 但个股增长质量背离 (扣非 -19.71% + Q3 -72.4%) 部分抵消板块优势 (板块 ≠ "
               "个股)"),
    "603379": ("本键 氟化工及制冷剂 冷启动无胜率记录 (胜率库 158 板块无此键); 邻近 化工 0% (0/2) 薄负 / "
               "其他化学原料 50% (1/2) 中性 — 板块维度中性偏负, 但制冷剂配额周期系个股独立景气, 板块键"
               "错位参考价值低"),
    "603040": ("本键 汽车零部件 76.6% (36/47) 全池样本最厚强正 (库整体 50.1% 上方 +26pp) — 板块维度"
               "强正, 但个股双降基本面主导 (板块 ≠ 个股)"),
    "600505": ("本键 水电 50.0% (1/2) 中性 (样本薄) — 板块维度中性无方向, 个股 PE 320 + 背离 24.1pp "
               "+ 爆量主导"),
    "603708": ("本键 超市 0.0% (0/1) 薄负 (样本薄) — 板块维度中性偏负无方向, 个股 Q3 改善 vs 行业"
               "承压并存"),
    "600895": ("本键 园区开发 冷启动无胜率记录 — 板块维度中性, 不加分不扣分; 个股基本面双降主导"),
    "603025": ("本键 工控自动化 100.0% (6/6) 全池样本较厚全正; 邻近 白酒 100.0% (5/5) 强正 (红星酒"
               "业务同板块逻辑) / 专用设备 0% (0/1) 薄负 — 板块维度强正双击, 与三驾马车基本面同向"),
    "603711": ("本键 软饮料 50.0% (1/2) 中性 (样本薄); 邻近 食品综合 77.8% (7/9) 强正 — 板块维度中性"
               "偏正, 但个股累计亏损硬约束主导"),
    "603915": ("本键 机械基础件 85.7% (6/7) 全池强正 (库整体 50.1% 上方 +36pp, 样本 7 笔较厚) — 板块"
               "维度强正, 与干净增长基本面同向"),
    "600694": ("本键 多业态零售 冷启动无胜率记录 — 板块维度中性, 不加分不扣分; 个股利润加速恶化主导, "
               "破净估值是唯一安全垫"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261211)。"""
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
    """腾讯快照: 盘前=12-11 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周一: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 14)
    legs = {"weekday": "周一" if d.weekday() == 0 else f"非周一?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-14 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-11 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3629.10 and ev["sh_change_claimed"] == "-0.65%":
        ev["verdict"] = "简报上证 3629.10 -0.65% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3629.10 -0.65% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-11-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:3x | 数据基准: **{BASE_DATE} 周五收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:00 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"AAna 深度分析 — {TODAY} (周一交易日盘前, 数据基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:00 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3629.10 | 热点: 数据获取中")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周一" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3629.10 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3629.10 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.65/深成-1.03/创业板-0.96/科创50-2.82) | 大盘均 {MK_AVG_ALL}%")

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
            quality_verdict = (f"🔴 **累计亏损** (扣非前三季仍负): 归母微利扭亏系低基数, 修正规则由 "
                               f"累计亏损硬约束 v1 处理")
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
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

    # ---- 在途敞口跟踪 (ZZ 腿: 002517 / 601225 / 000657 / 002414) ----
    held_codes = ["002517", "601225", "000657", "002414"]
    held_quotes = tencent_quotes(held_codes)
    p5, c5, ts5, _ = held_quotes.get("002517", (None, None, None, None))
    p1, c1, ts1, _ = held_quotes.get("601225", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    brk5 = p5 is not None and p5 < 14.64
    brk1 = p1 is not None and p1 < 28.13
    brk7 = p7 is not None and p7 < 36.30
    brk2 = p2 is not None and p2 < 10.84
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p5:
        print(f"   恺英网络 002517 (20261211ZZ gid=2296 上周五Top1): {BASE_DATE} 收 {p5} {c5:+.2f}% | "
              f"软止损 14.64 {'🔴已破' if brk5 else '✅未破'} (12-10 买入基准 15.09, 浮盈 "
              f"{(p5/15.09-1)*100:+.1f}%)")
    if p1:
        print(f"   陕西煤业 601225 (20261210ZZ gid=2271): {BASE_DATE} 收 {p1} {c1:+.2f}% | "
              f"软止损 28.13 {'🔴已破' if brk1 else '未破'} (12-10 收 29.20, 浮盈 "
              f"{(p1/29.20-1)*100:+.1f}%)")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ gid=2251): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破(再破)' if brk7 else '✅已回上'} → 开盘后以实时价执行")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴已破(连续第3日)' if brk2 else '未破'} → 开盘后以实时价执行")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261211") or k.startswith("20261214")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261211*/20261214* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261214.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261214.py (sync_zz_20261211 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261214 gid={occ.get('20261214')} 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:00 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-11)口径",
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
               "池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, "
               "603486 背离 16.2pp / 600505 背离 24.1pp 仅定性层标出",
               "603711 香飘飘 扣非 -0.04 亿仍负 → 累计亏损硬约束触发 净利分支记 0",
               "600505 西昌电力 PE 320 失真 + 换手 12.12% 全池最高爆量纯情绪",
               "600694 大商股份 PB 0.65 全池唯一破净但 Q3 单季 -66.4% 恶化"],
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
                              "groups_20261211_20261214_occupied": occ}}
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
