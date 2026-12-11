#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-11 (周五交易日盘前 08:3x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261211ZZ
当日报告 = reports/2026-12-11-选股报告.md (2026-12-11 08:02:11 盘前版, 涨跌幅=昨收=12-10 周四收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  603025 大豪科技 (Top10#1+强势榜, 报告综合 65, 技术分 78, +4.55%, 软止损 13.6, MA多头MACD金叉)
  603486 科沃斯   (Top10#2+强势榜, 报告综合 65, 技术分 78, +4.37%, 软止损 55.17, MA多头MACD金叉)
  600861 北京人力 (Top10#3+潜力榜, 报告综合 65, 技术分 78, +4.97%, 软止损 13.52, MA多头MACD金叉)
  603589 口子窖   (Top10#4+潜力榜, 报告综合 65, 技术分 78, +4.78%, 软止损 17.43, MA多头MACD金叉)
  600559 老白干酒 (Top10#5+潜力榜, 报告综合 65, 技术分 78, +4.62%, 软止损 11.42, MA多头MACD金叉)
  603477 巨星农牧 (Top10#6+潜力榜, 报告综合 65, 技术分 78, +4.55%, 软止损 16.72, MA多头MACD金叉)
  002304 洋河股份 (Top10#7+强势榜, 报告综合 64, 技术分 78, +4.10%, 软止损 37.7, MA多头MACD金叉)
  002268 电科网安 (Top10#8+活跃榜, 报告综合 64, 技术分 78, +3.95%, 软止损 22.7, MA多头MACD金叉)
  002517 恺英网络 (Top10#9+活跃榜, 报告综合 64, 技术分 78, +3.29%, 软止损 14.64, MA多头MACD金叉)
  002568 百润股份 (Top10#10+活跃榜, 报告综合 64, 技术分 78, +3.19%, 软止损 19.48, MA多头MACD金叉)
基准 = 12-10 周四收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612101614xx 口径):
      上证 3652.71 +0.49% · 深成 10795.10 +1.20% · 创业板 2339.31 +1.52% · 科创50 1387.14 +0.44%
      → 四均 +0.912% · 大盘平均 +0.94% (报告口径) · 涨停 59/跌停 1 · 情绪 68 回暖/仓位 70%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-10 大盘回暖日, 报告池 10 只全部红盘 +3.19%~+4.97% —
      全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件)
      无法自动触发 — 603486 归母-3.5% vs 扣非-19.7% 背离 16.2pp 仅定性层标出; ②603477 巨星农牧
      归母 -11.51 亿 / 002268 电科网安 -2.13 亿 → 累计亏损硬约束触发 净利分支记 0;
      ③002304 洋河 Q3 单季归母 -7.71 亿 (单季转亏) → 估值失真修正触发 PE 记 0 只留 PB;
      ④603477 sina 板块键「辅料」系借壳遗留分类 (主业生猪养殖), 板块胜率不反映猪周期
在途敞口 (ZZ 腿): 002414 高德红外 (20261204ZZ gid=2206, 软止损 10.84, 12-10 收 10.59 连续第2日已破 🔴) +
      000657 中钨高新 (20261209ZZ gid=2251, 软止损 36.30, 12-10 收 37.14 +2.43% 已回上未破) +
      601225 陕西煤业 (20261210ZZ gid=2271 昨日 Top1, 软止损 28.13, 12-10 收 29.20 +0.69% 未破) —
      002414 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell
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

TODAY = "2026-12-11"
BASE_DATE = "2026-12-10"   # K 线末日 / 收盘基准 (12-10 周四, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261211.json")
RUN_ID = "01a26282-5007-71f9-b05e-1f920f4c530d"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-10 收盘基准 (腾讯快照 202612101614xx 冻结口径, 与报告头部互证: 上证 3652.71 +0.49% ✓)
IDX_CLOSE = {"sh000001": 0.49, "sz399001": 1.20, "sz399006": 1.52, "sh000688": 0.44}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # 0.912
SH_CLOSE = 0.49            # 上证 收 3652.71
MK_AVG_ALL = 0.94          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 68, "label": "回暖", "position": 0.70, "zt_count": 59, "dt_count": 1,
        "trade_advice": "正常交易"}

NAMES = {"603025": "大豪科技", "603486": "科沃斯", "600861": "北京人力", "603589": "口子窖",
         "600559": "老白干酒", "603477": "巨星农牧", "002304": "洋河股份", "002268": "电科网安",
         "002517": "恺英网络", "002568": "百润股份"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603025": "智能装备电控 + 白酒 (电脑刺绣机/缝制设备电控系统全球市占率领先, 2021 重组注入红星股份: 红星二锅头, 北京一轻控股旗下)",
    "603486": "服务业机器人制造 (扫地机器人品牌科沃斯 + 添可智能生活电器, 全球家用服务机器人龙头)",
    "600861": "商务服务业 (人力资源服务: 北京外企 FESCO, 人事代理/薪酬福利/灵活用工/业务外包, 北京国资委旗下)",
    "603589": "白酒制造 (兼香型: 口子窖系列, 安徽淮北, 徽酒第二梯队)",
    "600559": "白酒制造 (老白干香型: 衡水老白干/十八酒坊, 河北龙头, 含武陵酒酱酒)",
    "603477": "畜牧业 (生猪养殖: 四川巨星集团旗下, 自繁自养+代养, 前身振静股份皮革)",
    "002304": "白酒制造 (洋河蓝色经典/梦之蓝, 江苏宿迁, 全国化次高端龙头)",
    "002268": "软件和信息技术服务业 (网络安全/商用密码: 原卫士通, 中国电科旗下, 密码技术/电子认证/数据安全)",
    "002517": "互联网游戏服务 (传奇 IP 系列《热血传奇》《传奇世界》+ 奇迹 MU + 斗罗大陆 IP + 小游戏, 研运一体)",
    "002568": "酒、饮料和精制茶制造业 (预调鸡尾酒 RIO 锐澳龙头 + 香精香料, 威士忌产能第二成长曲线)",
}

BUSINESS = {
    "603025": ("大豪科技 —— 智能装备电控龙头 + 白酒双主业 (北京一轻控股旗下): 电脑刺绣机/缝制设备"
               "电控系统全球市占率领先, 2021 重组注入红星股份 (红星二锅头/龙徽白酒)。2026 前三季营收 "
               "27.3 亿 (+22.4%), 归母 7.72 亿 (+28.5%), 扣非 +25.7% — 三驾马车同向双位数增长且干净 "
               "(gap 2.8pp 无修正触发), Q3 单季归母 2.40 亿 (+18.7%) 持续正增长。ROE 25.68% 全池最高, "
               "负债率 40.02%。PE_TTM 17.76 / PB 5.21, 市值 155.5 亿 — 12-10 换手 4.48% 量比 2.64 "
               "放量上攻, +4.55% 涨幅居前, RSI 74 偏热 / pos20 90% 突破区"),
    "603486": ("科沃斯 —— 全球家用服务机器人龙头 (扫地机器人品牌科沃斯 + 添可 Tineco 智能生活电器 "
               "(洗地机品类开创者)): 双品牌矩阵, 海外收入占比高。2026 前三季营收 149.9 亿 (+16.4%), "
               "归母 13.69 亿 (-3.5%), 扣非 10.31 亿 (-19.7%) — ⚠️ 增收不增利: 归母/扣非增速背离 "
               "16.2pp (价格战/买量费用挤压利润, 主业扣非实际下滑近两成), 增长质量修正 (OCF<0 条件) "
               "因摘要表 OCF 行缺失未自动触发 — 定性层标出。ROE 14.04% 尚可, 负债率 49.6%。"
               "PE_TTM 19.34 / PB 3.39, 市值 328.5 亿 — 12-10 换手 2.27% 量比 1.25 温和放量"),
    "600861": ("北京人力 —— 人力资源服务龙头 (北京外企 FESCO, 北京国资委旗下): 人事代理/薪酬福利/"
               "招聘及灵活用工/业务外包, A 股稀缺人力资源服务标的, 客户以世界 500 强在华企业为主。"
               "2026 前三季营收 339.2 亿 (+0.3%), 归母 5.14 亿 (-48.9%), 扣非 2.62 亿 (-39.7%) — "
               "外包营收体量大但净利率极薄 (约 1.5%), 归母腰斩 (上年同期或有非经常收益高基数), 主业"
               "扣非下滑近四成。ROE 7.11%, 负债率 48.2%。PE_TTM 11.66 / PB 1.09 全池最低, 市值 "
               "78.9 亿全池最小 — 低估值 + 国企改革概念, 但盈利趋势向下"),
    "603589": ("口子窖 —— 安徽兼香型白酒 (口子窖系列, 淮北): 徽酒第二梯队 (古井贡之后), 省内大众"
               "价位带 + 兼香 518 次高端。2026 前三季营收 26.1 亿 (-17.6%), 归母 3.84 亿 (-48.2%), "
               "扣非 3.79 亿 (-47.7%) — 白酒深度调整期量价双杀利润腰斩。ROE 3.66% 全池偏低, 负债率 "
               "15.6% 低。PE_TTM 34.07 / PB 1.02 全池最低 (净资产价), 市值 107.5 亿 — 低 PB 与利润"
               "塌方并存, 典型白酒周期底部形态"),
    "600559": ("老白干酒 —— 河北白酒龙头 (衡水老白干/十八酒坊): 老白干香型光瓶酒 + 次高端, 多品牌 "
               "(武陵酒酱酒/孔府家), 河北省内市占率领先。2026 前三季营收 30.3 亿 (-8.9%), 归母 "
               "3.28 亿 (-18.0%), 扣非 3.15 亿 (-13.2%) — 下滑幅度小于徽酒同行 (省内竞争格局相对"
               "温和)。ROE 5.96%, 负债率 36.0%。PE_TTM 30.08 / PB 1.95, 市值 107.7 亿 — 12-10 "
               "量比 1.58 温和放量"),
    "603477": ("巨星农牧 —— 生猪养殖 (四川巨星集团旗下): 自繁自养 + 农户代养 (巨星模式), PS 种猪 + "
               "商品猪出栏, 四川生猪养殖龙头之一; 前身振静股份 (皮革), sina 行业键「辅料」系借壳遗留"
               "分类, 板块胜率键不反映猪周期。2026 前三季营收 52.3 亿 (-7.3%), 归母 -11.51 亿 (巨亏, "
               "同比 -1173%), 扣非 -10.96 亿 — 猪周期底部量价双杀巨亏 (猪价低迷 + 成本刚性好), ROE "
               "-52.42% 全池最差, 负债率 72.6% 高杠杆。PE_TTM -7.35 失真 / PB 4.11 (净资产被亏损"
               "侵蚀), 市值 90.0 亿 — 累计亏损硬约束触发 (净利分支记 0)"),
    "002304": ("洋河股份 —— 苏酒龙头 (洋河蓝色经典/梦之蓝): 全国化布局最广的次高端白酒 (茅五泸洋), "
               "绵柔浓香 + 手工班高端线。2026 前三季营收 118.2 亿 (-34.7%) 全池最大跌幅, 归母 "
               "18.31 亿 (-53.9%), 扣非 17.98 亿 (-52.2%) — 白酒深度调整重灾区 (渠道去库存 + 商务"
               "需求疲弱), Q3 单季归母 -7.71 亿单季转亏 → 估值失真修正触发 (PE 记 0 只留 PB)。"
               "ROE 3.94% (曾长期 20%+) 全池偏低, 负债率 16.3% 低。PE_TTM 946.58 失真 / PB 1.26 "
               "接净资产, 市值 585.5 亿 — 深度周期底部形态, 反转需行业景气拐点"),
    "002268": ("电科网安 —— 网络安全/商用密码龙头 (中国电科旗下, 原卫士通): 密码技术/电子认证/"
               "数据安全/安全保密, 电科体系网安资产整合平台。2026 前三季营收 6.5 亿 (-14.7%), 归母 "
               "-2.13 亿 (亏损, 同比基本持平微幅收窄), 扣非 -2.32 亿 — 累计亏损 (硬约束: 净利分支"
               "记 0), 政企网安预算收缩 + 行业亏损面大。ROE -3.92%, 负债率 22.0% 低。PE_TTM "
               "339.62 失真 / PB 3.65, 市值 197.8 亿 — 12-10 换手 20.88% 全池最高超级爆量, 纯情绪/"
               "电科系整合叙事驱动, 基本面不支持"),
    "002517": ("恺英网络 —— 游戏研发运营商 (传奇 IP 系列《热血传奇》《传奇世界》+ 奇迹 MU + 斗罗"
               "大陆 IP + 小游戏赛道): 研运一体, 海外发行 + 小游戏放量。2026 前三季营收 72.6 亿 "
               "(+78.1%) 全池最高增速, 归母 20.69 亿 (+30.7%), 扣非 17.91 亿 (+17.8%) — 强增长 "
               "(营收爆发系小游戏 + 新品, 归母扣非增速差 12.9pp 系买量费用投放, gap<15 未触发修正)。"
               "ROE 18.62% 全池优秀, 负债率 28.5% 低。PE_TTM 13.49 全池最低 PE / PB 2.96, 市值 "
               "283.7 亿 — 低估值 + 强增长组合, 传奇 IP 授权依赖是核心风险"),
    "002568": ("百润股份 —— 预调鸡尾酒龙头 (RIO 锐澳市占率领先) + 香精香料第二主业, 威士忌产能落地 "
               "(邛崃) 打开第二成长曲线。2026 前三季营收 25.0 亿 (+10.3%), 归母 6.62 亿 (+20.4%), "
               "扣非 6.33 亿 (+22.4%) — 干净双位数增长, 归母扣非同向同幅无修正触发。ROE 12.78% "
               "良好, 负债率 41.6%。PE_TTM 27.88 / PB 4.05, 市值 152.4 亿 — 12-10 量比 1.1 平量, "
               "全池基本面干净度最高的消费标的 (同昨日口径)"),
}

NEIGHBORS = {
    "603025": ["白酒", "专用设备"],
    "603486": ["小家电"],
    "600861": [],
    "603589": [],
    "600559": [],
    "603477": [],
    "002304": [],
    "002268": ["软件开发", "计算机设备"],
    "002517": [],
    "002568": ["白酒"],
}

RISKS = {
    "603025": [
        "🟡 **短线过热**: RSI 74 偏热 + pos20 90% 突破区 + 量比 2.64 放量, 追高回调风险 (报告禁追 >7%, 本股 +4.55% 尚在温和区)",
        "🟡 **PB 5.21 偏高**: 估值面 PB 分支受压; 双主业 (电控 + 白酒) 估值锚复杂, 分部价值待拆解",
        "🟢 缓释项: 归母 +28.5%/扣非 +25.7%/营收 +22.4% 三驾马车干净同向 / ROE 25.68% 全池最高 / PE 17.76 合理 / 本键 工控自动化 100% (6/6) + 邻近白酒 100% (5/5) 板块强正双击",
    ],
    "603486": [
        "🟡 **增收不增利 (增长质量背离)**: 归母 -3.5% vs 扣非 -19.7% 背离 16.2pp (价格战/费用挤压), 增长质量修正因 OCF 行缺失未自动触发 — 定性标出, 净利分支按归母口径计",
        "🟡 **海外风险**: 海外收入占比高, 关税/汇率波动直接压利润",
        "🟡 **竞争加剧**: 石头科技/小米生态链价格战, 国内清洁电器景气下行",
        "🟢 缓释项: 营收 +16.4% 双位数扩张 / ROE 14.04% / 邻近 小家电 100.0% (8/8) 样本最厚全正 / 本键 其它通用机械 100% (2/2)",
    ],
    "600861": [
        "🔴 **主业下滑**: 归母 -48.9% / 扣非 -39.7% 双大幅下滑, 净利率仅约 1.5% 薄利模式, 宏观就业景气直接关联",
        "🟡 **板块冷启动**: 商业贸易键无胜率记录, 板块维度无参考",
        "🟢 缓释项: PE 11.66 / PB 1.09 全池最低估值组合 / 营收 339 亿体量稳定 (+0.3%) / 国企改革概念 / FESCO 龙头地位",
    ],
    "603589": [
        "🔴 **利润腰斩**: 归母 -48.2% / 扣非 -47.7%, 白酒深度调整量价双杀",
        "🟡 **省内竞争**: 古井贡挤压 + 全国化不及预期, 兼香品类弱势",
        "🟢 缓释项: PB 1.02 全池最低 (净资产价) / 负债率 15.6% 低 / 本键 白酒 100.0% (5/5) 强正",
    ],
    "600559": [
        "🟡 **温和下滑**: 营收 -8.9% / 归母 -18.0% / 扣非 -13.2%, 幅度小于同行但方向仍向下",
        "🟡 **区域依赖**: 河北市场容量有限, 全国化 (武陵酒酱酒) 尚在培育",
        "🟢 缓释项: 本键 白酒 100.0% (5/5) 强正 / PB 1.95 合理 / 12-10 量比 1.58 温和放量",
    ],
    "603477": [
        "🔴 **累计亏损硬约束**: 归母 -11.51 亿 / 扣非 -10.96 亿巨亏, 净利分支记 0, ROE -52.42% 全池最差",
        "🔴 **猪周期底部**: 猪价低迷 + 负债率 72.6% 高杠杆 + PB 4.11 (净资产被侵蚀), 偿债压力真实存在",
        "🟡 **板块键错位**: sina 键「辅料」系借壳遗留分类, 板块胜率 (2/2) 不反映猪周期, 参考价值低",
        "🟢 缓释项: 猪周期反转期权 (左侧布局逻辑, 产能去化 + 猪价企稳则弹性大) / 辅料键表观 100% (2/2)",
    ],
    "002304": [
        "🔴 **营收全池最大跌幅**: -34.7%, 归母 -53.9% 腰斩, Q3 单季转亏 (-7.71 亿) → 估值失真修正触发 (PE 记 0)",
        "🔴 **行业调整重灾区**: 渠道去库存未完成, 商务需求疲弱, 反转时点不可知",
        "🟢 缓释项: PB 1.26 接净资产 / 负债率 16.3% 低 / 本键 白酒 100.0% (5/5) 强正 / 全国化龙头地位 + 品牌存续力",
    ],
    "002268": [
        "🔴 **累计亏损硬约束**: 归母 -2.13 亿 / 扣非 -2.32 亿双负, 净利分支记 0",
        "🔴 **超级爆量过热**: 换手 20.88% 全池最高, 纯情绪/电科系整合叙事驱动, 退潮回撤风险全池最大",
        "🔴 **估值失真**: PE 339.62, 业绩与估值完全脱节",
        "🟢 缓释项: 商用密码龙头地位 / 邻近 软件开发 60% (3/5) 偏正 / 负债率 22% 低 / 亏损同比微幅收窄",
    ],
    "002517": [
        "🟡 **传奇 IP 授权依赖**: 核心流水系授权 IP, 存在授权到期/诉讼纠纷风险 (历史 IP 纠纷多次)",
        "🟡 **游戏监管**: 版号节奏/未成年人保护/小游戏平台政策, 监管不确定性长存",
        "🟡 **买量费用投放**: 归母 +30.7% vs 扣非 +17.8% 增速差 12.9pp (销售费用投放, gap<15 未触发修正 — 定性跟踪)",
        "🟢 缓释项: PE 13.49 全池最低 + 归母 +30.7% + ROE 18.62% + 营收 +78.1% 全池最高增速, 低估值强增长组合 / 本键 移动互联网服务 55.6% (5/9) 偏正",
    ],
    "002568": [
        "🟡 **消费场景依赖**: 预调酒消费依赖餐饮/夜场恢复节奏, 需求端波动风险",
        "🟡 **板块冷启动**: 食品饮料键无胜率记录, 板块维度仅邻近白酒 100% (5/5) 支撑",
        "🟢 缓释项: 归母 +20.4%/扣非 +22.4% 干净增长同向 / ROE 12.78% / PE 27.88 合理 / 量比 1.1 平量不追高",
    ],
}

SECTOR_VERDICT = {
    "603025": ("本键 工控自动化 100.0% (6/6) 全池样本较厚全正; 邻近 白酒 100.0% (5/5) 强正 (红星酒"
               "业务同板块逻辑) / 专用设备 0% (0/1) 薄负 — 板块维度强正双击, 与三驾马车基本面同向"),
    "603486": ("本键 其它通用机械 100.0% (2/2) 薄正 (样本薄); 邻近 小家电 100.0% (8/8) 样本最厚全正 — "
               "板块维度强正, 但个股增长质量背离 (扣非 -19.7%) 部分抵消板块优势 (板块 ≠ 个股)"),
    "600861": ("本键 商业贸易 冷启动无胜率记录 (胜率库 157 板块无此键); 邻近 无可用键 — 板块维度中性, "
               "不加分不扣分"),
    "603589": ("本键 白酒 100.0% (5/5) 强正 — 板块维度强正, 但个股利润腰斩 (归母 -48.2%) 主导, "
               "板块 ≠ 个股"),
    "600559": ("本键 白酒 100.0% (5/5) 强正 — 板块维度强正, 个股温和下滑 (-18%), 板块支撑 + 个股弱基本"
               "面并存"),
    "603477": ("本键 辅料 100.0% (2/2) 表观薄正, 但系借壳遗留分类 (主业生猪养殖), 键位错位不反映猪周期 — "
               "板块维度参考价值低, 猪周期风险由个股基本面主导"),
    "002304": ("本键 白酒 100.0% (5/5) 强正; 但个股营收 -34.7% 全池最大跌幅 + Q3 单季转亏主导 — "
               "板块 ≠ 个股, 板块支撑不足以对冲个股基本面塌方"),
    "002268": ("本键 计算机 冷启动无胜率记录; 邻近 软件开发 60.0% (3/5) 偏正 / 计算机设备 50.0% (2/4) "
               "中性 — 板块中性偏正, 但个股累计亏损 + 换手 20.9% 爆量过热主导"),
    "002517": ("本键 移动互联网服务 55.6% (5/9) 中性偏正 (库整体 49.6% 上方, 样本 9 笔全池较厚) — 板块"
               "中性偏正, 与个股强增长基本面同向"),
    "002568": ("本键 食品饮料 冷启动无胜率记录; 邻近 白酒 100.0% (5/5) 样本较厚强正 — 板块维度偏正 "
               "(邻近), 本键冷启动不加分不扣分"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261210)。"""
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
    """腾讯快照: 盘前=12-10 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周五: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 11)
    legs = {"weekday": "周五" if d.weekday() == 4 else f"非周五?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-11 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-10 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3652.71 and ev["sh_change_claimed"] == "+0.49%":
        ev["verdict"] = "简报上证 3652.71 +0.49% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3652.71 +0.49% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-10-深度分析-*.md)。"""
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
    loss_note = ("⚠️ **累计亏损**: 前三季归母/扣非双负, 净利分支记 0"
                 if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:3x | 数据基准: **{BASE_DATE} 周四收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:11 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"AAna 深度分析 — {TODAY} (周五交易日盘前, 数据基准 {BASE_DATE} 周四收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:11 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3652.71 | 热点: 旅游零售Ⅲ +8.0%")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周五" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3652.71 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3652.71 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.49/深成+1.20/创业板+1.52/科创50+0.44) | 大盘均 {MK_AVG_ALL}%")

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
            loss_note = (f"累计亏损: 归母 {fin['gm_cum']/1e8:.2f} 亿 / 扣非 {fin['kf_cum']/1e8:.2f} 亿 双负 "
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
            quality_verdict = (f"🔴 **累计亏损** (归母/扣非双负): 修正规则形式上未触发但亏损事实已由"
                               f" 累计亏损硬约束 v1 处理")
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

    # ---- 在途敞口跟踪 (ZZ 腿: 002414 / 000657 / 601225) ----
    held_codes = ["002414", "000657", "601225"]
    held_quotes = tencent_quotes(held_codes)
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    p1, c1, ts1, _ = held_quotes.get("601225", (None, None, None, None))
    brk2 = p2 is not None and p2 < 10.84
    brk7 = p7 is not None and p7 < 36.30
    brk1 = p1 is not None and p1 < 28.13
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴已破(连续第2日)' if brk2 else '未破'} → 开盘后以实时价执行")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ gid=2251): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破' if brk7 else '✅已回上(12-09曾破)'} → 开盘后以实时价执行")
    if p1:
        print(f"   陕西煤业 601225 (20261210ZZ gid=2271 昨日Top1): {BASE_DATE} 收 {p1} {c1:+.2f}% | "
              f"软止损 28.13 {'🔴已破' if brk1 else '未破'} (12-09 收 29.00 → 12-10 收 29.20 浮盈 +0.7%)")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261210") or k.startswith("20261211")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261210*/20261211* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261211.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261211.py (sync_zz_20261210 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261211 gid={occ.get('20261211')} 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:11 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-10)口径",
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
               "603486 归母-3.5% vs 扣非-19.7% 背离 16.2pp 仅定性层标出",
               "603477 巨星农牧 归母 -11.51 亿 / 002268 电科网安 -2.13 亿 → 累计亏损硬约束触发",
               "002304 洋河 Q3 单季归母 -7.71 亿 (单季转亏) → 估值失真修正触发 PE 记 0 只留 PB",
               "603477 sina 板块键「辅料」系借壳遗留分类 (主业生猪养殖), 板块胜率不反映猪周期"],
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
                              "groups_20261210_20261211_occupied": occ}}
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
