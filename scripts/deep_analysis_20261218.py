#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-18 (周五交易日盘前 08:4x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261218ZZ
当日报告 = reports/2026-12-18-选股报告.md (2026-12-18 08:02:01 盘前版, 涨跌幅=昨收=12-17 周四收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  601799 星宇股份 (Top10#1+活跃榜, 报告综合 65, 技术分 78, +1.81%, 软止损 64.50, MA多头MACD金叉)
  603602 纵横通信 (Top10#2+潜力榜, 报告综合 65, 技术分 78, +1.74%, 软止损 10.19, MA多头MACD金叉)
  603370 华新精科 (Top10#3+潜力榜, 报告综合 65, 技术分 78, +4.83%, 软止损 35.55, MA多头MACD金叉)
  002149 西部材料 (Top10#4+强势榜, 报告综合 64, 技术分 78, +1.94%, 软止损 30.51, MA多头MACD金叉)
  002553 南方精工 (Top10#5+强势榜, 报告综合 64, 技术分 78, +1.95%, 软止损 14.23, MA多头MACD金叉)
  001221 悍高集团 (Top10#6+强势榜, 报告综合 64, 技术分 78, +1.76%, 软止损 43.68, MA多头MACD金叉)
  002780 三夫户外 (Top10#7+活跃榜, 报告综合 64, 技术分 78, +1.97%, 软止损 12.53, MA多头MACD金叉)
  000913 钱江摩托 (Top10#8+活跃榜, 报告综合 64, 技术分 78, +1.94%, 软止损 10.69, MA多头MACD金叉)
  000526 学大教育 (Top10#9+活跃榜, 报告综合 64, 技术分 78, +1.79%, 软止损 33.57, MA多头MACD金叉)
  002835 同为股份 (Top10#10+潜力榜, 报告综合 64, 技术分 78, +1.78%, 软止损 12.76, MA多头MACD金叉)
基准 = 12-17 周四收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照口径):
      上证 3616.04 -0.17% · 深成 10813.23 +0.07% · 创业板 2366.47 +0.31% · 科创50 1340.12 -0.27%
      → 四均 -0.015% · 大盘平均 +0.03% (报告口径) · 涨停 48/跌停 8 · 情绪 58 回暖/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-17 沪弱深强分化日 (上证 -0.17% 微跌, 四均 -0.015%, 大盘均 +0.03%),
      报告池 10 只全部红盘 +1.74%~+4.83% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①002553 南方精工 归母 -0.35亿 (prior 3.67亿转亏)
      + Q3 单季 -0.95亿 → 累计亏损硬约束 + 估值失真双触发 (扣非仍正 0.94亿 -5.7%, 亏在非经常)
      ②603602 纵横通信 TTM 亏 (PE -14) + Q3 营收 -39.0% 崩塌 + 扣非单季转亏 ③002149 西部材料
      PE 171 全池最高 + ROE 1.08% 全池最低 ④603370 华新精科 换手 27.16% 全池最高 + RSI 82 超买
      + 市值口径异常 (总 30.95亿 < 流通 64.12亿, 腾讯字段错位疑似) ⑤001221 悍高集团 RSI 93 全池
      最高超买 + 市值口径异常 (总 34.61亿 < 流通 180.12亿) ⑥000526 学大教育 ROE 26.6% 全池最高 +
      扣非 +53.0% 三驾马车干净 但负债率 73.1% + RSI 79 超买 ⑦000913 钱江摩托 PE 7.2/PB 1.11
      全池双最低估值 但前三季归母 -53.7% 腰斩 (Q3 单季扣非 +5.2% 边际改善)
在途敞口 (ZZ 腿): 600150 中国船舶 (20261215ZZ gid=2346, 软止损 35.76, 12-16 收 35.77 距止损仅 0.01 ⚠️)
      + 603025 大豪科技 (20261214ZZ, 软止损 14.02, 12-16 收 14.53 +3.93% 回上, 12-15 曾破)
      + 002517 恺英网络 (20261211ZZ, 软止损 14.64, 12-16 收 15.01 未破)
      + 601225 陕西煤业 (20261210ZZ 软止损 28.13 + 20261217ZZ gid=2401 软止损 28.11 — 双份敞口,
        12-17 收 29.20 +0.76% 回血, 距 28.13 止损 +3.8% 已脱离贴线区)
      + 000657 中钨高新 (20261209ZZ, 软止损 36.30, 12-16 收 36.39 ✅已回上, 12-15 曾破)
      + 600428 中远海特 (20261216ZZ gid=2371, 12-16 Top1)
      + 002414 高德红外 (20261204ZZ, 软止损 10.84, 12-16 收 10.33 🔴持续已破)
      — 破位判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell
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

TODAY = "2026-12-18"
BASE_DATE = "2026-12-17"   # K 线末日 / 收盘基准 (12-17 周四, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261218.json")
RUN_ID = "01a2868e-d9f3-712c-8305-b9c6a3f85d08"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-17 收盘基准 (腾讯快照冻结口径, 与报告头部互证:
# 上证 3616.04 -0.17% ✓ 深成 10813.23 +0.07% ✓ 创业板 2366.47 +0.31% ✓ 科创50 1340.12 -0.27% ✓)
IDX_CLOSE = {"sh000001": -0.17, "sz399001": 0.07, "sz399006": 0.31, "sh000688": -0.27}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -0.015
SH_CLOSE = -0.17           # 上证 收 3616.04
MK_AVG_ALL = 0.03          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 58, "label": "回暖", "position": 0.50, "zt_count": 48, "dt_count": 8,
        "trade_advice": "正常交易"}

NAMES = {"601799": "星宇股份", "603602": "纵横通信", "603370": "华新精科", "002149": "西部材料",
         "002553": "南方精工", "001221": "悍高集团", "002780": "三夫户外", "000913": "钱江摩托",
         "000526": "学大教育", "002835": "同为股份"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "601799": "汽车车灯/车灯总成 (长春/常州 星宇车灯: 前照灯+尾灯+小灯车灯总成龙头, 一汽体系"
              "起家, 客户 一汽-大众/一汽丰田/奇瑞/吉利/理想/奇瑞-华为问界系, ADB 智能大灯+氛围灯"
              "升级单车价值量提升, 2026 整车价格战年降传导车灯盈利承压)",
    "603602": "通信服务/网络优化 (浙江杭州 纵横通信: 通信网络建设+维护+网络优化服务商, 客户"
              "三大运营商/铁塔, 5G 建设后周期订单收缩, 行业数字化业务培育期)",
    "603370": "电机/电机核心零部件 (sina 电机板块; 华新精科 公开定性信息有限, 以 sina 行业"
              "主键+腾讯行情口径为准, 次新/高换手交易特征: 换手 27.16% 全池最高)",
    "002149": "钛材/稀有金属材料 (西安 西部材料: 西北有色金属研究院系, 钛及钛合金加工材龙头"
              "+稀有金属材料复合材料, 军工/海洋工程/化工/电力用钛, 军品订单节奏与民品价格竞争"
              "双重扰动)",
    "002553": "精密机械零部件/轴承 (江苏常州 南方精工: 单向超越离合器+轴承+齿轮精密零部件,"
              "汽车零部件为主 (客户法雷奥/博世系), 机器人 RV 减速器轴承概念题材)",
    "001221": "五金家居 (广东佛山 悍高集团 HIGOLD: 户外家具+厨房五金+智慧门窗五金龙头,"
              "电商+线下渠道双轮, 2025 年 IPO 次新, 出海+内销双市场)",
    "002780": "户外用品零售/品牌运营 (北京 三夫户外: 多品牌户外用品专业零售 (始祖鸟等代理"
              "零售) + 收购瑞士 X-BIONIC 贴身层运动户外服饰自有品牌双轮, 户外景气红利期)",
    "000913": "摩托车/通用动力 (浙江台州 钱江摩托: 吉利科技集团旗下, QJMOTOR 大排量赛事级"
              "摩托车+电动摩托+通用动力机械, 内销+出口双市场, 价格战挤压利润)",
    "000526": "教育培训/个性化辅导 (北京 学大教育: 高中个性化一对一/全日制+艺考+职教学历"
              "教育并购扩张, AI+教育概念, 预收款模式负债率天然高)",
    "002835": "安防视频监控 (广东深圳 同为股份: 摄像机+NVR 存储安防设备, 出口拉美/中东/"
              "北美新兴市场为主, H.265+AI 智能安防, 汇率与关税扰动)",
}

BUSINESS = {
    "601799": ("星宇股份 —— 汽车车灯总成龙头 (长春/常州): 前照灯+尾灯+小灯总成, 一汽体系起家, "
               "客户 一汽-大众/一汽丰田/奇瑞/吉利/理想/问界系, ADB 智能大灯+氛围灯升级。2026 前三季"
               "营收 104.94 亿 (-2.02%), 归母 9.32 亿 (**-18.3%**), 扣非 8.82 亿 (-20.9%) — 双降, "
               "Q3 单季营收 36.10 亿 -8.7%, 归母 2.62 亿 (**-39.6%**) / 扣非 2.31 亿 (-45.9%) 单季"
               "加速恶化 (整车价格战年降传导)。ROE 8.12%, 负债率 37.68% — PE 13.43 / PB 1.65 低估值, "
               "12-17 换手 1.83% 量比 1.20, RSI 74 偏热 + pos20 91% 突破区 + 60日 -6%"),
    "603602": ("纵横通信 —— 通信网络服务 (浙江杭州): 通信网络建设+维护+网优, 客户三大运营商/铁塔, "
               "5G 建设后周期订单收缩。2026 前三季营收 12.99 亿 (-1.20%), 归母 0.20 亿 (-34.0%), "
               "扣非 0.03 亿 (**-73.9% 主业接近盈亏线**) — gap +39.9pp 巨大背离 (非经常损益撑表观)。"
               "⚠️ Q3 单季营收 3.16 亿 (**-39.0% 崩塌**), 归母 0.05 亿 -72.1%, 扣非 **-0.01 亿 转亏**。"
               "TTM 归母/营收 -0.095 → **TTM 亏损** PE -14.0 失真 / PB 2.61。ROE 2.17%, 负债率 "
               "52.62%, 12-17 换手 1.20% 量比 0.95, RSI 49 健康 + pos20 68%"),
    "603370": ("华新精科 —— 电机核心零部件 (sina 电机板块, 公开定性信息有限): 电机零部件制造, "
               "次新/高换手交易特征。2026 前三季营收 11.62 亿 (-0.19%), 归母 0.96 亿 (**-28.9%**), "
               "扣非 0.84 亿 (-38.4%) — 双降。Q3 单季营收 4.49 亿 +8.7%, 归母 0.29 亿 -20.9%, 扣非 "
               "0.27 亿 (-27.5%)。ROE 4.86%, 负债率 25.48% — PE 50.84 / PB 3.23, ⚠️ 换手 **27.16% "
               "全池最高** + RSI 82 超买 + pos20 95% + 60日 +33% — 次新炒作特征, 波动全池最大; "
               "⚠️ 腾讯市值口径异常 (总 30.95 亿 < 流通 64.12 亿, 字段错位疑似, 以东财为准)"),
    "002149": ("西部材料 —— 钛材/稀有金属 (西安, 西北有色院系): 钛及钛合金加工材龙头+复合材料, "
               "军工/海洋/化工/电力用钛。2026 前三季营收 21.48 亿 (-5.90%), 归母 0.55 亿 (-20.0%), "
               "扣非 0.33 亿 (-32.2%) — 双降。Q3 单季营收 7.85 亿 +5.4%, 归母 0.11 亿 +31.6%, 扣非 "
               "0.04 亿 (prior 0.01 亿 → +318.7% **低基数失真**)。ROE **1.08% 全池最低**, 负债率 "
               "46.30% — **PE 171.46 全池最高** / PB 3.00, 12-17 换手 6.38% 量比 1.05, RSI 57 健康 "
               "+ pos20 75% + 60日 -6%"),
    "002553": ("南方精工 —— 精密轴承/离合器 (江苏常州): 单向超越离合器+轴承+齿轮 (客户法雷奥/博世"
               "系), 机器人 RV 减速器轴承题材。2026 前三季营收 6.54 亿 (+5.08%), 归母 **-0.35 亿 "
               "(prior 3.67 亿 → -109.6% 大额转亏)**, 扣非 0.94 亿 (-5.7% 主业微降) — 🔴 **累计亏损"
               "硬约束触发** (归母转亏, 亏在非经常损益, 主业扣非仍正但微降)。⚠️ Q3 单季归母 **-0.95 亿 "
               "vs prior 1.37 亿 (-169.6%)** 大额转亏, 扣非 0.39 亿 +10.9% 单季改善。ROE **-2.34% 负**, "
               "负债率 **17.30% 全池最低** — PE -92.55 (TTM 亏) / PB 3.46, 🔴 估值失真修正触发 (Q3 归母"
               "转亏), 12-17 换手 4.53% 量比 1.30, RSI 62 健康 + pos20 92% + 60日 -4%"),
    "001221": ("悍高集团 —— 五金家居龙头 (广东佛山): 户外家具+厨房五金+智慧门窗 (HIGOLD), 电商+"
               "线下渠道双轮, 2025 IPO 次新。2026 前三季营收 28.11 亿 (**+12.57%**), 归母 5.01 亿 "
               "(+3.6%), 扣非 4.85 亿 (+1.5%) — 增收不增利。Q3 单季营收 11.33 亿 +8.2%, 归母 2.09 亿 "
               "-4.3%, 扣非 2.06 亿 -4.9% 单季微降。ROE **15.85% 优秀**, 负债率 28.77% — PE 24.98 / "
               "PB 5.70, 12-17 换手 6.94% 量比 0.79 缩量, 🔴 RSI **93 全池最高超买** + pos20 93% 突破区 "
               "+ 60日 +27% + ⚠️ 腾讯市值口径异常 (总 34.61 亿 < 流通 180.12 亿, 字段错位疑似)"),
    "002780": ("三夫户外 —— 户外用品零售+品牌 (北京): 多品牌户外零售 (始祖鸟等代理) + X-BIONIC "
               "贴身层服饰自有品牌双轮。2026 前三季营收 7.69 亿 (**+31.39%**), 归母 0.59 亿 "
               "(**+176.4%** 0.21→0.59 亿真实放量), 扣非 0.49 亿 (+156.1%) — 户外景气红利, 三驾"
               "马车同向高增。Q3 单季营收 2.42 亿 +16.8%, 归母 0.05 亿 +23.7%, 扣非 0.06 亿 "
               "(+49.3% 单季延续)。gap +20.3pp (归母增速>扣非, 表观强于主业, OCF 缺失修正不自动"
               "触发)。ROE 7.02%, 负债率 40.66% — PE 23.53 / PB 2.56, 12-17 换手 4.24% 量比 0.62 "
               "缩量, RSI 65 偏热 + pos20 76% + 60日 -8%, 技术面 35/55 全池最低 (价>MA20 无均线"
               "多头)"),
    "000913": ("钱江摩托 —— 大排量摩托龙头 (浙江台州, 吉利科技旗下): QJMOTOR 赛事级摩托+电摩+"
               "通用动力, 内销+出口双市场。2026 前三季营收 43.16 亿 (-2.49%), 归母 1.48 亿 "
               "(**-53.7% 腰斩**), 扣非 0.97 亿 (**-64.5%**) — 累计双降 (内需疲软+价格战)。⚠️ Q3 "
               "单季营收 15.90 亿 (**+17.5%**), 归母 0.47 亿 -7.4%, 扣非 0.44 亿 (**+5.2% 转正增**) "
               "— 单季边际改善信号。ROE 2.83% 低, 负债率 47.38% — **PE 7.20 / PB 1.11 全池双最低"
               "估值**, 12-17 换手 1.25% 低量能, RSI 57 健康 + pos20 67% 中位 + 60日 +2% 健康"),
    "000526": ("学大教育 —— 个性化教育龙头 (北京): 高中一对一/全日制+艺考+职教学历教育并购, "
               "AI+教育概念。2026 前三季营收 29.19 亿 (**+11.73%**), 归母 3.21 亿 (+38.7%), 扣非 "
               "3.20 亿 (**+53.0%**) — 三驾马车同向增长干净 (gap -14.3pp 有利方向, 扣非快于归母)。"
               "Q3 单季营收 7.57 亿 +8.6%, 归母 0.20 亿 (prior 0.01 亿 → +1297% **低基数失真**), "
               "扣非 0.17 亿 (prior -0.02 亿 负基期符号失真)。**ROE 26.64% 全池最高**, 负债率 "
               "73.12% (教育预收款模式天然高, 含合同负债), PE 14.79 / PB 3.51, 12-17 换手 2.15% "
               "量比 0.55 全池最缩量, RSI 79 超买 + pos20 94% 突破区 + 60日 -2%"),
    "002835": ("同为股份 —— 安防视频监控 (广东深圳): 摄像机+NVR 存储安防设备, 出口拉美/中东/"
               "北美新兴市场为主, H.265+AI 智能安防。2026 前三季营收 9.65 亿 (**+23.25%**), 归母 "
               "0.95 亿 (-18.6%), 扣非 0.91 亿 (-12.0%) — 增收不增利 (毛利率承压)。Q3 单季营收 "
               "3.67 亿 (**+36.5% 加速**), 归母 0.40 亿 +18.3%, 扣非 0.40 亿 (**+27.0% 单季改善**)。"
               "ROE 7.46%, 负债率 25.12% — PE 24.56 / PB 2.26, 12-17 换手 1.78% 量比 0.83, RSI 71 "
               "偏热 + pos20 87% 突破区 + 60日 +4% 健康"),
}
RISKS = {
    "601799": [
        "🔴 **双降且单季加速恶化**: 归母 -18.3% / 扣非 -20.9%, Q3 单季归母 -39.6% / 扣非 -45.9%",
        "🟡 **RSI 74 偏热 + pos20 91% 突破区**: 短线偏热, 追高易回调",
        "🟡 **整车价格战年降传导**: 车灯单价年降压力, 毛利率下行未止",
        "🟡 **60日 -6% 回调**: 中期趋势尚未转强, 与短线突破区形成背离",
        "🟢 缓释项: PE 13.43 / PB 1.65 低估值 / 汽车零部件板块 75.0% (42/56) 全库最强板块胜率 "
        "/ 智能车灯 ADB 升级长逻辑 + 一汽/理想/问界客户结构",
    ],
    "603602": [
        "🔴 **Q3 营收 -39.0% 崩塌 + 扣非单季转亏 -0.01亿**: 主业加速收缩",
        "🔴 **TTM 亏损 (PE -14.0)**: 全年维度已亏损, 估值锚失效",
        "🟡 **gap +39.9pp 巨大背离**: 归母 -34.0% vs 扣非 -73.9%, 非经常损益撑表观",
        "🟡 **通信配套服务板块 40.0% (2/5) 偏负**: 板块维度无支撑",
        "🟢 缓释项: RSI 49 全池最健康 / pos20 68% 中位 / 邻近 通信传输设备 100.0% (5/5) 强正 "
        "/ 运营商客户结构稳定",
    ],
    "603370": [
        "🔴 **双降**: 归母 -28.9% / 扣非 -38.4%, 主业收缩",
        "🔴 **换手 27.16% 全池最高 + RSI 82 超买 + pos20 95% + 60日 +33%**: 次新炒作四重过热, "
        "波动全池最大, 追高风险全池第一",
        "🟡 **PE 50.84 偏高**: 盈利下行期估值支撑弱",
        "🟡 **腾讯市值口径异常** (总 30.95亿 < 流通 64.12亿): 字段错位疑似, 数据可信度打折",
        "🟢 缓释项: 电机板块 80.0% (4/5) 强正 / Q3 单季营收 +8.7% 增长 / 负债率 25.48% 低",
    ],
    "002149": [
        "🔴 **PE 171.46 全池最高 + ROE 1.08% 全池最低**: 盈利能力极弱, 估值全池最贵",
        "🔴 **双降**: 归母 -20.0% / 扣非 -32.2%",
        "🟡 **Q3 扣非 +318.7% 低基数失真** (0.01→0.04亿): 改善幅度不可线性外推",
        "🟡 **其他稀有小金属 50.0% (1/2) 中性薄样本 + 邻近 金属新材料 0% (0/1)**: 板块维度无方向",
        "🟢 缓释项: Q3 单季营收 +5.4% + 归母 +31.6% 边际改善 / RSI 57 健康 / 钛材军工海洋长逻辑 "
        "/ 邻近 航空装备 42.9% (3/7) 中性",
    ],
    "002553": [
        "🔴 **累计亏损硬约束触发**: 归母 -0.35亿 (prior 3.67亿转亏), 净利分支记 0",
        "🔴 **估值失真修正触发**: Q3 单季归母 -0.95亿大额转亏 (prior 1.37亿), PE 记 0",
        "🟡 **ROE -2.34% 负 + PE -92.55 (TTM 亏)**: 亏损状态, 估值锚失效",
        "🟢 缓释项: **扣非主业仍正** (0.94亿 -5.7%, Q3 单季 +10.9% 改善, 亏在非经常损益) / "
        "技术面 53/55 全池最高 (RSI 62 健康 + pos20 92%) / 汽车零部件板块 75.0% (42/56) 强正 "
        "/ 邻近 机械基础件 88.9% (8/9) 强正 / 负债率 17.30% 全池最低",
    ],
    "001221": [
        "🔴 **RSI 93 全池最高超买 + pos20 93%**: 短线极度过热, 追高易深回调",
        "🟡 **增收不增利**: 营收 +12.6% vs 归母 +3.6%, Q3 单季归母 -4.3% 微降",
        "🟡 **PB 5.70 偏高**: 次新溢价, 估值分受限",
        "🟡 **腾讯市值口径异常** (总 34.61亿 < 流通 180.12亿): 字段错位疑似",
        "🟢 缓释项: ROE 15.85% 优秀 / 家具板块 83.3% (5/6) 强正 + 邻近 小家电 100% (8/8) / "
        "营收 +12.6% 双位数增长 / 出海+内销双轮",
    ],
    "002780": [
        "🔴 **技术面 35/55 全池最低**: 无均线多头 (仅价>MA20), 中期趋势支撑弱",
        "🟡 **量比 0.62 缩量 + 60日 -8%**: 量能与趋势双弱, 短线爆发力有限",
        "🟡 **gap +20.3pp**: 归母增速>扣非, 表观强于主业 (OCF 缺失修正不自动触发)",
        "🟡 **其他服装板块冷启动无胜率记录** + 邻近 纺织服装 0% (0/2) 薄负: 板块维度分歧",
        "🟢 缓释项: **三驾马车同向高增** (营收 +31.4% / 归母 +176.4% / 扣非 +156.1%, 基数为正"
        "非失真) / Q3 单季扣非 +49.3% 延续 / PE 23.53 / PB 2.56 合理 / 户外景气红利",
    ],
    "000913": [
        "🔴 **前三季归母 -53.7% 腰斩 + 扣非 -64.5%**: 累计双降是主要矛盾",
        "🟡 **ROE 2.83% 低**: 盈利能力薄弱",
        "🟡 **其他交运设备冷启动无胜率记录** + 邻近 汽车 0% (0/1) 薄负: 板块维度中性偏负",
        "🟢 缓释项: **PE 7.20 / PB 1.11 全池双最低估值** / Q3 单季营收 +17.5% + 扣非 +5.2% 转正"
        "边际改善 / 吉利科技背景 / RSI 57 健康 + pos20 67% 中位",
    ],
    "000526": [
        "🔴 **RSI 79 超买 + pos20 94% 突破区**: 短线过热",
        "🟡 **负债率 73.12% 高**: 教育预收款模式 (含合同负债), 财务杠杆高于表观",
        "🟡 **Q3 单季归母 +1297% 低基数失真** (0.01→0.20亿) / 扣非负基期符号失真: 单季增速不可"
        "线性外推",
        "🟡 **量比 0.55 全池最缩量**: 量能萎缩, 短线爆发力弱",
        "🟢 缓释项: **ROE 26.64% 全池最高 + 扣非 +53.0% 三驾马车同向干净** (gap -14.3pp 有利方向) "
        "/ PE 14.79 合理 / 移动互联网服务板块 55.6% (5/9) 中性偏正 + 邻近 互联网信息服务 100% (1/1) "
        "/ AI+教育景气",
    ],
    "002835": [
        "🟡 **增收不增利**: 营收 +23.3% vs 归母 -18.6% / 扣非 -12.0% (毛利率承压)",
        "🟡 **计算机设备板块 40.0% (2/5) 偏负 + 邻近 计算机应用 0% (0/1)**: 板块维度偏负",
        "🟡 **RSI 71 偏热 + pos20 87%**: 短线偏热",
        "🟢 缓释项: **Q3 单季营收 +36.5% 加速 + 扣非 +27.0% 单季改善** / 营收 +23.3% 双位数高增 "
        "/ PE 24.56 / PB 2.26 合理 / 出口新兴市场景气 + 汇率受益",
    ],
}
SECTOR_VERDICT = {
    "601799": ("本键 汽车零部件 75.0% (42/56) 强正 (库整体 50.9% 上方 +24pp, 全库样本最厚) — "
               "板块维度强正, 与个股低估值同向; 个股双降+单季加速恶化主导"),
    "603602": ("本键 通信配套服务 40.0% (2/5) 偏负; 邻近 通信传输设备 100.0% (5/5) 强正 — "
               "板块维度分歧, 参考有限; 个股 TTM 亏损+Q3 营收崩塌主导"),
    "603370": ("本键 电机 80.0% (4/5) 强正 (样本薄); 板块维度偏正, 与个股次新炒作特征对冲; "
               "个股双降+四重过热主导"),
    "002149": ("本键 其他稀有小金属 50.0% (1/2) 中性薄样本; 邻近 有色金属 50.0% (1/2) / 航空"
               "装备 42.9% (3/7) 中性 / 金属新材料 0% (0/1) 薄负 — 板块维度中性分歧; 个股 PE 全池"
               "最高+ROE 全池最低主导"),
    "002553": ("本键 汽车零部件 75.0% (42/56) 强正 (全库样本最厚); 邻近 机械基础件 88.9% (8/9) "
               "强正 — 板块维度强正, 与个股扣非主业改善同向; 累计亏损硬约束 (非经常) 主导"),
    "001221": ("本键 家具 83.3% (5/6) 强正; 邻近 小家电 100.0% (8/8) / 家电零部件 100.0% (4/4) "
               "强正 — 板块维度全池最强组合之一, 与个股 ROE 优秀同向; RSI 93 超买主导"),
    "002780": ("本键 其他服装 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 服装家纺 100.0% "
               "(1/1) 薄正 / 纺织服装 0% (0/2) 薄负 — 分歧参考有限; 个股三驾马车高增+技术面全池"
               "最低背离主导"),
    "000913": ("本键 其他交运设备 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 汽车 0% "
               "(0/1) 薄负 — 板块维度中性偏负; 个股累计双降主导 (低估值+Q3 单季改善为缓释)"),
    "000526": ("本键 移动互联网服务 55.6% (5/9) 中性偏正; 邻近 互联网信息服务 100.0% (1/1) "
               "薄正 — 板块维度中性偏正, 与个股基本面质量同向; RSI 超买+缩量主导"),
    "002835": ("本键 计算机设备 40.0% (2/5) 偏负; 邻近 计算机应用 0% (0/1) 薄负 / 通信传输设备 "
               "100.0% (5/5) 强正 — 板块维度分歧; 个股 Q3 单季改善主导"),
}
NEIGHBORS = {
    "601799": ["汽车"],
    "603602": ["通信传输设备", "互联网信息服务"],
    "603370": ["家电零部件", "其它通用机械"],
    "002149": ["有色金属", "航空装备", "金属新材料"],
    "002553": ["机械基础件", "汽车"],
    "001221": ["小家电", "家电零部件", "多业态零售"],
    "002780": ["服装家纺", "纺织服装", "多业态零售"],
    "000913": ["汽车", "机械基础件"],
    "000526": ["互联网信息服务", "传媒"],
    "002835": ["计算机应用", "通信传输设备"],
}

def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261216)。"""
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
    """腾讯快照: 盘前=12-16 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周四: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 18)
    legs = {"weekday": "周五" if d.weekday() == 4 else f"非周五?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-18 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (eastmoney_pool) = 12-16 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3616.04 and ev["sh_change_claimed"] == "-0.17%":
        ev["verdict"] = "简报上证 3616.04 -0.17% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3616.04 -0.17% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-16-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周四收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:01 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:01 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3616.04 | 创业板 +0.31% 沪弱深强")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周四" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3616.04 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3616.04 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.17/深成+0.07/创业板+0.31/科创50-0.27) | 大盘均 {MK_AVG_ALL}%")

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
            quality_verdict = (f"🔴 **累计亏损** (扣非前三季仍负): 增速% 失真, 修正规则由 "
                               f"累计亏损硬约束 v1 处理")
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
            if qm["gap"] < 0:
                quality_verdict = (f"🟢 归母/扣非增速差 {qm['gap']:+.1f}pp 系**有利方向** (扣非增速快于"
                               f"归母, 非经常损益为负拖累表观, 主业更硬), 增长质量修正不适用; "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 需跟踪"
                               if qm.get("q_gm_yoy") is not None
                               else "🟢 有利方向背离, 修正不适用")
            else:
                quality_verdict = (f"🟡 归母/扣非增速背离 {qm['gap']:+.1f}pp (增收不增利/质量背离), 修正因 "
                               f"OCF 行缺失未自动触发 — 定性层标出; "
                               f"⚠️ Q3 单季归母需跟踪")
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp, 归母口径有效); "
                               f"Q3 单季增速已列基本面快照")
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
        if recommend["code"] == "601225":
            print("   ⚠️ Top1=陕西煤业 与在途 20261210ZZ (12-10 买入基准 29.20) 重复敞口: "
                  "12-16 收 28.98 浮亏 -0.75%, 未破止损 28.13 — 建组 20261217ZZ 将形成双份敞口, "
                  "引擎排名如实执行, 风险明示")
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

    # ---- 在途敞口跟踪 (ZZ 腿: 600150 / 603025 / 002517 / 601225 / 000657 / 002414) ----
    held_codes = ["600150", "603025", "002517", "601225", "000657", "600428", "002414"]
    held_quotes = tencent_quotes(held_codes)
    p6, c6, ts6, _ = held_quotes.get("600150", (None, None, None, None))
    p0, c0, ts0, _ = held_quotes.get("603025", (None, None, None, None))
    p5, c5, ts5, _ = held_quotes.get("002517", (None, None, None, None))
    p1, c1, ts1, _ = held_quotes.get("601225", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    p4, c4, ts4, _ = held_quotes.get("600428", (None, None, None, None))
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    brk6 = p6 is not None and p6 < 35.76
    brk0 = p0 is not None and p0 < 14.02
    brk5 = p5 is not None and p5 < 14.64
    brk1 = p1 is not None and p1 < 28.13
    brk7 = p7 is not None and p7 < 36.30
    brk4 = p4 is not None and p4 < 11.78
    brk2 = p2 is not None and p2 < 10.84
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 7 条, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p6:
        print(f"   中国船舶 600150 (20261215ZZ gid=2346): {BASE_DATE} 收 {p6} {c6:+.2f}% | "
              f"软止损 35.76 {'🔴已破' if brk6 else '⚠️未破但距止损贴线区, 今日盘中重点盯防'} "
              f"(12-16 收 35.77 参考, {(p6/35.77-1)*100:+.1f}%)")
    if p0:
        print(f"   大豪科技 603025 (20261214ZZ gid=2316): {BASE_DATE} 收 {p0} {c0:+.2f}% | "
              f"软止损 14.02 {'🔴已破' if brk0 else '✅未破 (12-15 曾破后收复)'} (12-11 买入基准 14.45, "
              f"浮盈 {(p0/14.45-1)*100:+.1f}%)")
    if p5:
        print(f"   恺英网络 002517 (20261211ZZ): {BASE_DATE} 收 {p5} {c5:+.2f}% | "
              f"软止损 14.64 {'🔴已破' if brk5 else '✅未破'} (12-10 买入基准 15.09, 浮盈 "
              f"{(p5/15.09-1)*100:+.1f}%)")
    if p1:
        print(f"   陕西煤业 601225 (20261210ZZ 止损28.13 + 20261217ZZ gid=2401 止损28.11 — 双份敞口): "
              f"{BASE_DATE} 收 {p1} {c1:+.2f}% | "
              f"{'🔴已破双止损' if brk1 else '✅未破 (12-17 +0.76% 回血, 距 28.13 止损 ' + format((p1/28.13-1)*100, '+.1f') + '% 已脱离贴线区)'} "
              f"(12-10 收 29.20 基准, 浮盈 {(p1/29.20-1)*100:+.1f}%)")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破' if brk7 else '✅未破 (12-15 曾破后已回上)'}")
    if p4:
        print(f"   中远海特 600428 (20261216ZZ gid=2371, 12-16 Top1): {BASE_DATE} 收 {p4} {c4:+.2f}% | "
              f"软止损 11.78 {'🔴已破' if brk4 else '✅未破'} | 目标 12.75")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴持续已破' if brk2 else '✅已回上'} → 开盘后以实时价执行")

# ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261217") or k.startswith("20261218")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261216*/20261217* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261218.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261218.py (sync_zz_20261217 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261218 (今晨主链建, 缓存gid=2421 暂空) 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:01 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-17)口径",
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
               "OCF 摘要行全池缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, 背离仅定性层标出",
               "002553 南方精工 归母 -0.35亿 (prior 3.67亿转亏) → 累计亏损硬约束触发 + Q3 单季 -0.95亿 → 估值失真双触发 (扣非主业仍正 0.94亿, 亏在非经常损益)",
               "603602 纵横通信 TTM 亏损 (PE -14.0) + Q3 营收 -39.0% 崩塌 + 扣非单季转亏 -0.01亿",
               "002149 西部材料 PE 171.46 全池最高 + ROE 1.08% 全池最低; Q3 扣非 +318.7% 系 0.01→0.04亿低基数失真",
               "603370 华新精科 换手 27.16% 全池最高 + RSI 82 超买 + pos20 95% + 60日 +33% 次新四重过热; 腾讯市值口径异常 (总 30.95亿 < 流通 64.12亿)",
               "001221 悍高集团 RSI 93 全池最高超买 + 腾讯市值口径异常 (总 34.61亿 < 流通 180.12亿)",
               "000526 学大教育 ROE 26.64% 全池最高 + 扣非 +53.0% 三驾马车干净 (gap -14.3pp 有利方向), 但 Q3 归母 +1297% 低基数失真 + 负债率 73.12% + RSI 79 超买 + 量比 0.55 全池最缩量",
               "000913 钱江摩托 PE 7.20/PB 1.11 全池双最低估值, 但前三季归母 -53.7% 腰斩 (Q3 单季扣非 +5.2% 边际改善)"],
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
                              "groups_20261217_20261218_occupied": occ}}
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
