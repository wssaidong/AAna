#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-17 (周四交易日盘前 08:3x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261217ZZ
当日报告 = reports/2026-12-17-选股报告.md (2026-12-17 08:02:01 盘前版, 涨跌幅=昨收=12-16 周三收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  603666 亿嘉和   (Top10#1+强势榜, 报告综合 65, 技术分 78, +1.82%, 软止损 31.41, MA多头MACD金叉)
  600114 东睦股份 (Top10#2+强势榜, 报告综合 65, 技术分 78, +1.81%, 软止损 21.79, MA多头MACD金叉)
  601898 中煤能源 (Top10#3+强势榜, 报告综合 65, 技术分 78, +1.66%, 软止损 13.68, MA多头MACD金叉)
  603799 华友钴业 (Top10#4+活跃榜, 报告综合 65, 技术分 78, +1.42%, 软止损 33.29, MA多头MACD金叉)
  603360 百傲化学 (Top10#5+活跃榜, 报告综合 65, 技术分 78, +1.39%, 软止损 11.29, MA多头MACD金叉)
  603051 鹿山新材 (Top10#6+活跃榜, 报告综合 65, 技术分 78, +1.31%, 软止损 28.52, MA多头MACD金叉)
  601225 陕西煤业 (Top10#7+潜力榜, 报告综合 65, 技术分 78, +1.15%, 软止损 28.11, MA多头MACD金叉)
  603608 天创股份 (Top10#8+潜力榜, 报告综合 65, 技术分 78, +1.03%, 软止损 22.84, MA多头MACD金叉)
  603307 扬州金泉 (Top10#9+潜力榜, 报告综合 65, 技术分 78, +1.97%, 软止损 25.62, MA多头MACD金叉)
  002268 电科网安 (Top10#10+活跃榜, 报告综合 64, 技术分 78, +1.50%, 软止损 22.94, MA多头MACD金叉)
基准 = 12-16 周三收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612161614xx 口径):
      上证 3622.14 -0.15% · 深成 10806.19 +0.32% · 创业板 2359.21 +1.29% · 科创50 1343.79 -0.00%
      → 四均 +0.365% · 大盘平均 +0.39% (报告口径) · 涨停 32/跌停 25 · 情绪 53 分歧/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-16 分歧日 (上证 -0.15% 微跌, 大盘均 +0.39%, 创业板 +1.29% 领涨结构分化),
      报告池 10 只全部红盘 +1.03%~+1.97% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①603666 亿嘉和 营收 -62.9% + 归母 -2.17 亿 /
      002268 电科网安 归母 -2.13 亿 → 累计亏损硬约束触发 ②603608 天创股份 / 603360 百傲化学
      Q3 单季归母转亏 → 估值失真修正触发 (PE 记 0) ③601225 陕西煤业 三驾马车 +4.0%/+34.2%/+35.0%
      + ROE 15.9% 全池唯一优秀 + PE 13.3/PB 2.6 双合理 — 基本面+估值全池最硬, 但与在途 20261210ZZ
      重复敞口 ⚠️ ④603799 华友钴业 营收 +37.0% 高增但 Q3 单季归母 8.03 亿 vs 15.05 亿 -46.6% 大幅
      恶化 ⑤603051 鹿山新材 归母 +430% 系 0.12→0.62 亿低基数扭亏失真 (引擎 11-09 修正不触发:
      扣非基期 -0.05 亿为负), TTM 仍亏 PE 负 ⑥OCF 摘要行全池缺失 → 增长质量修正 (OCF<0 条件)
      无法自动触发, 背离仅定性层标出
在途敞口 (ZZ 腿): 600150 中国船舶 (20261215ZZ gid=2346, 软止损 35.76, 12-16 收 35.77 距止损仅 0.01 ⚠️)
      + 603025 大豪科技 (20261214ZZ, 软止损 14.02, 12-16 收 14.53 +3.93% 回上, 12-15 曾破)
      + 002517 恺英网络 (20261211ZZ, 软止损 14.64, 12-16 收 15.01 未破)
      + 601225 陕西煤业 (20261210ZZ, 软止损 28.13, 12-16 收 28.98 未破, 距止损 +3.1% —
        ⚠️ 今日候选池 Top10#7 与本股重叠, 若成 Top1 建组 20261217ZZ 将形成双份敞口)
      + 000657 中钨高新 (20261209ZZ, 软止损 36.30, 12-16 收 36.39 ✅已回上, 12-15 曾破)
      + 002414 高德红外 (20261204ZZ, 软止损 10.84, 12-16 收 10.33 🔴持续已破第 5 日)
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

TODAY = "2026-12-17"
BASE_DATE = "2026-12-16"   # K 线末日 / 收盘基准 (12-16 周三, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261217.json")
RUN_ID = "01a28168-58f5-7134-beb4-1a5d26671016"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-16 收盘基准 (腾讯快照 202612161614xx 冻结口径, 与报告头部互证:
# 上证 3622.14 -0.15% ✓ 深成 10806.19 +0.32% ✓ 创业板 2359.21 +1.29% ✓ 科创50 1343.79 -0.00% ✓)
IDX_CLOSE = {"sh000001": -0.15, "sz399001": 0.32, "sz399006": 1.29, "sh000688": -0.00}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # +0.365
SH_CLOSE = -0.15           # 上证 收 3622.14
MK_AVG_ALL = 0.39          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 53, "label": "分歧", "position": 0.50, "zt_count": 32, "dt_count": 25,
        "trade_advice": "正常交易"}

NAMES = {"603666": "亿嘉和", "600114": "东睦股份", "601898": "中煤能源", "603799": "华友钴业",
         "603360": "百傲化学", "603051": "鹿山新材", "601225": "陕西煤业", "603608": "天创股份",
         "603307": "扬州金泉", "002268": "电科网安"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603666": "机器人/电力巡检机器人 (江苏南京 亿嘉和科技: 电力巡检机器人/带电作业机器人/"
              "消防机器人, 电网智能化设备商, 客户以国家电网系为主, 机器人+特种作业概念, "
              "2026 订单交付节奏下滑主业收缩)",
    "600114": "金属新材料/粉末冶金 (浙江宁波 东睦新材料: 粉末冶金压制成形+金属软磁材料SMC/"
              "MIM 注射成形+液态金属, AI 服务器电源电感软磁材料供应, 软磁+新能源车零部件)",
    "601898": "煤炭开采/煤化工 (央企 中国中煤能源集团: 煤炭开采+煤焦化+煤化工+装备, H+A "
              "两地上市, 动力煤长协占比高盈利稳健, 2026 煤价中枢下行承压但量增对冲)",
    "603799": "有色金属/镍钴锂新能源材料 (浙江桐乡 华友钴业: 钴镍资源+三元前驱体+正极材料"
              "一体化, 印尼镍冶炼产能+非洲钴矿, 锂电材料全球化布局, 2026 金属价格波动影响利润)",
    "603360": "农药/精细化工 (辽宁大连 百傲化学: 异噻唑啉酮类工业杀菌剂全球龙头+并购切入"
              "半导体电子化学品, 主业杀菌剂需求疲软, 半导体材料第二曲线培育期)",
    "603051": "改性塑料/光伏胶膜 (广东广州 鹿山新材: 光伏封装胶膜 EVA/POE+功能性热熔胶, "
              "光伏组件封装材料, 光伏周期底部胶膜环节盈利修复但 TTM 仍亏)",
    "601225": "煤炭开采/动力煤 (陕西国资 陕西煤业: 陕北/彬黄矿区优质低硫动力煤+智能化开采"
              "标杆, 资源禀赋全行业最优+长协占比高, 盈利稳健高分红, 2026 三季报量增价跌下利润"
              "仍高增)",
    "603608": "服装家纺/女鞋 (广东 天创时尚: 中高端女鞋自主品牌+ODM 代工双线, 主业需求疲软"
              "转型孵化期, 2026 微利状态 Q3 单季仍亏)",
    "603307": "旅游综合/户外用品代工 (江苏扬州 扬州金泉: 帐篷/睡袋/冲锋衣户外用品 ODM 代工"
              "出口欧美, 户外运动景气+客户补库周期, 汇率与关税扰动)",
    "002268": "计算机/网络安全 (中国电科旗下 电科网安 (原卫士通): 密码技术+网络安全+信创"
              "安全整机, 政企客户为主, 2026 收入下滑+持续亏损, 题材属性强于业绩)",
}

BUSINESS = {
    "603666": ("亿嘉和 —— 电力巡检机器人 (江苏南京): 电网智能化设备商, 电力巡检/带电作业/"
               "消防机器人。2026 前三季营收 1.32 亿 (**-62.9%** 腰斩再腰斩, 电网订单交付节奏"
               "下滑), 归母 **-2.17 亿** (上年同期 -0.42 亿, **亏损扩大**), 扣非 -2.20 亿 — "
               "🔴 累计亏损硬约束触发。Q3 单季营收 0.21 亿 -75.8%, 归母 -0.90 亿 (prior -0.23 亿"
               "亏损扩大)。ROE **-11.01%** 负, 负债率 20.52% 低 — PE -30.83 失真 / PB 3.38。"
               "技术面 55 分全池最高 (RSI 63 健康 + 60日 +28% + 换手 9.84%) — 纯机器人题材"
               "驱动, 基本面与股价严重背离"),
    "600114": ("东睦股份 —— 粉末冶金/金属软磁材料龙头 (浙江宁波): 压制成形粉末冶金+SMC 金属"
               "软磁 (AI 服务器电源电感材料)+MIM+液态金属。2026 前三季营收 46.62 亿 (+5.56%), "
               "归母 2.79 亿 (**-32.88%**), 扣非 2.60 亿 (-35.29%) — 双降, Q3 单季归母 0.78 亿 "
               "vs 1.54 亿 (**-49.4%** 单季恶化加速)。ROE 6.20%, 负债率 44.18%。PE 38.72 / "
               "PB 3.44 — 12-16 RSI **83 超买** + pos20 95% 突破区 + 60日 -16% (60日弱势与短线"
               "超买并存, 20日急拉后背离), 换手 4.65% 量比 0.87 缩量"),
    "601898": ("中煤能源 —— 央企煤炭龙头 (中国中煤能源集团, H+A): 煤炭开采+煤焦化+煤化工+"
               "煤矿装备。2026 前三季营收 1156.36 亿 (+4.56%), 归母 127.49 亿 (+2.13%), 扣非 "
               "131.34 亿 (+6.01%) — 煤价中枢下行期营收利润双正增稳健。Q3 单季营收 425.00 亿 "
               "**+17.6% 加速**, 归母 45.99 亿 -3.8% 微降 / 扣非 45.90 亿 -3.1%。ROE 7.57%, "
               "负债率 46.52% — **PE 10.30 / PB 1.11 全池最低估值**, 长协占比高盈利波动小, "
               "12-16 换手 0.49% 量比 1.63 温和放量"),
    "603799": ("华友钴业 —— 镍钴锂一体化新能源材料 (浙江桐乡): 印尼镍冶炼+非洲钴矿+三元前驱体"
               "+正极材料全球化。2026 前三季营收 807.76 亿 (**+37.05%** 高增), 归母 43.10 亿 "
               "(+2.23%), 扣非 40.50 亿 (+0.94%) — 增收不增利格局 (gap +1.3pp 口径干净, 但利润"
               "增速远低于营收)。⚠️ **Q3 单季归母 8.03 亿 vs 15.05 亿 -46.6% 大幅恶化** (金属"
               "价格回落+冶炼加工费下行), 扣非 7.39 亿 vs 14.25 亿 -48.2%。ROE 8.53%, 负债率 "
               "65.84% 偏高 — PE 10.47 / PB 1.29 低估值, 12-16 换手 2.22% 量比 1.17"),
    "603360": ("百傲化学 —— 工业杀菌剂龙头 (辽宁大连): 异噻唑啉酮类杀菌剂全球市占领先+并购"
               "切入半导体电子化学品。2026 前三季营收 8.10 亿 (**-26.13%**), 归母 0.61 亿 "
               "(**-53.59%**), 扣非 0.59 亿 (-49.14%) — 双降, Q3 单季归母 **-0.03 亿 转亏** "
               "(prior +0.33 亿)。ROE 4.39%, 负债率 47.15% — PE 59.11 / PB 5.89, 🔴 估值失真"
               "修正触发 (单季转亏 → PE 记 0, PB 5.89>5 估值分近 0), 12-16 换手 6.87% RSI 52 "
               "健康但基本面双降"),
    "603051": ("鹿山新材 —— 光伏封装胶膜 (广东广州): EVA/POE 胶膜+功能性热熔胶, 光伏组件"
               "封装材料商。2026 前三季营收 11.97 亿 (+2.52%), 归母 0.62 亿 (**+430%** — "
               "⚠️ 系 0.12→0.62 亿**低基数扭亏失真**, 11-09 低基数修正不触发因扣非基期 -0.05 亿"
               "为负), 扣非 0.47 亿 (prior -0.05 亿, **真实扭亏但幅度薄**)。Q3 单季归母 0.17 亿 "
               "(prior -0.04 亿 扭亏), 扣非 0.14 亿 (prior -0.07 亿 扭亏)。ROE 3.64% 偏低, "
               "负债率 27.26% — **PE -208.78 负值 (TTM 归母仍亏)** / PB 2.81, 12-16 换手 "
               "**12.08% 全池最高** + 量比 0.70 缩量 + 60日 +24%, 光伏周期底部修复但弹性依赖"
               "胶膜涨价兑现"),
    "601225": ("陕西煤业 —— 动力煤龙头 (陕西国资): 陕北/彬黄矿区优质低硫煤+智能化开采标杆, "
               "资源禀赋全行业最优+长协占比高+高分红。2026 前三季营收 1227.66 亿 (+3.97%), "
               "归母 170.65 亿 (**+34.23%**), 扣非 155.14 亿 (+34.98%) — **三驾马车同向高增且"
               "干净 (gap -0.7pp)**。Q3 单季营收 438.72 亿 +9.4%, 归母 57.93 亿 +14.1%, 扣非 "
               "57.78 亿 **+35.2% 单季加速**。ROE **15.88% 全池唯一≥15 优秀**, 负债率 41.38% "
               "— PE 13.31 / PB 2.63 双合理, 12-16 换手 0.27% 全池最低量能极度萎缩 (煤炭股"
               "特性), ⚠️ 与在途 20261210ZZ (12-10 买入基准 29.20) 重复敞口"),
    "603608": ("天创股份 —— 中高端女鞋 (天创时尚): 自主品牌+ODM 代工双线, 主业需求疲软。"
               "2026 前三季营收 7.22 亿 (-2.92%), 归母 0.16 亿 (vs prior -0.05 亿 扭亏, 引擎"
               "增速 -410% 系负基期符号 bug 实际扭亏), 扣非 0.14 亿 (prior -0.11 亿 扭亏)。"
               "⚠️ **Q3 单季归母 -0.12 亿 vs prior -0.12 亿 亏损持平 — 扭亏全系上半年, Q3 仍亏** "
               "→ 🔴 估值失真修正触发 (PE 记 0)。ROE 1.28% 微弱, 负债率 23.89% — PE 278.33 "
               "微利失真 / **PB 7.88 全池最高**, RSI 81 超买 + pos20 95% 突破区, 12-16 换手 "
               "6.48% 量比 0.87"),
    "603307": ("扬州金泉 —— 户外用品 ODM 代工 (江苏扬州): 帐篷/睡袋/冲锋衣代工出口欧美, "
               "户外运动景气+客户补库。2026 前三季营收 7.35 亿 (+9.15%), 归母 0.79 亿 (-8.15%), "
               "扣非 0.72 亿 (-2.09%) — 营收增长但利润微降 (gap -6.1pp 干净无背离)。Q3 单季"
               "营收 1.99 亿 +12.2%, 归母 0.17 亿 vs 0.20 亿 (-15% 单季放缓)。ROE 5.71%, "
               "**负债率 18.15% 全池最低** — PE 25.34 / PB 1.87 合理, 12-16 换手 5.07% 量比 "
               "1.93 放量, RSI 76 超买, 汇率与关税为主要扰动"),
    "002268": ("电科网安 —— 网络安全国家队 (中国电科旗下, 原卫士通): 密码技术+网络安全+信创"
               "安全整机, 政企客户为主。2026 前三季营收 6.46 亿 (**-14.73%**), 归母 **-2.13 亿** "
               "(prior -2.13 亿 亏损持平), 扣非 -2.32 亿 — 🔴 **累计亏损硬约束触发**。Q3 单季"
               "营收 1.77 亿 **-34.1%** 加速萎缩, 归母 -0.42 亿 持续亏损。ROE **-3.92%** 负, "
               "负债率 21.98% — PE 343.25 失真 / PB 3.69, 12-16 RSI **85 超买** + 60日 "
               "**+63% 严重透支** + 换手 **20.81% 全池最高** — 纯网安/信创题材驱动, 基本面"
               "与股价严重背离"),
}

RISKS = {
    "603666": [
        "🔴 **累计亏损硬约束**: 归母 -2.17 亿 / 扣非 -2.20 亿, 净利分支记 0",
        "🔴 **营收 -62.9% 崩塌 + Q3 单季 -75.8%**: 主业收缩速度全池最烈, 订单持续性存疑",
        "🟡 **ROE -11.01% 负**: 亏损状态且扩大, PE -30.83 失真",
        "🟡 **换手 9.84% 偏高 + pos20 86% 突破区**: 题材情绪主导, 波动大",
        "🟢 缓释项: 技术面 55 分全池最高 (RSI 63 健康 + 60日 +28%) / 其它通用机械板块 100% "
        "(4/4) 薄正 / 机器人产业趋势长逻辑",
    ],
    "600114": [
        "🔴 **双降且单季恶化**: 归母 -32.9% / 扣非 -35.3%, Q3 单季 -49.4% 加速下滑",
        "🟡 **RSI 83 超买 + pos20 95%**: 20日急拉后短线过热, 与 60日 -16% 弱势形成背离",
        "🟡 **PE 38.72 偏高 + PB 3.44**: 盈利下行期估值支撑弱",
        "🟡 **金属新材料板块 0% (0/1) 薄负**: 板块维度无支撑",
        "🟢 缓释项: 营收 +5.6% 微增 / AI 服务器电源软磁材料题材 / 邻近 非金属新材料 100% (2/2)",
    ],
    "601898": [
        "🟡 **Q3 单季利润微降**: 归母 -3.8% / 扣非 -3.1% (营收 +17.6% 增收不增利, 煤价下行)",
        "🟡 **煤炭开采板块 50.0% (4/8) 中性**: 板块维度无方向",
        "🟢 缓释项: **PE 10.30 / PB 1.11 全池最低估值** + 归母/扣非双正增 + 央企背景 + 长协"
        "占比高盈利波动小 + Q3 单季营收 +17.6% 加速 + 换手 0.49% 筹码稳定",
    ],
    "603799": [
        "🔴 **Q3 单季利润大幅恶化**: 归母 -46.6% / 扣非 -48.2% (金属价格回落+加工费下行)",
        "🟡 **增收不增利**: 营收 +37.0% vs 归母 +2.2%, 利润率被稀释",
        "🟡 **负债率 65.84% 偏高**: 重资产扩张期财务杠杆",
        "🟡 **有色金属板块 50.0% (1/2) 中性薄样本**: 板块维度无方向",
        "🟢 缓释项: **PE 10.47 / PB 1.29 低估值** + ROE 8.53% 良好 + 营收 +37.0% 双位数高增 "
        "/ 印尼镍一体化+锂电材料全球布局长逻辑",
    ],
    "603360": [
        "🔴 **估值失真修正触发**: Q3 单季归母转亏 -0.03 亿 (prior +0.33 亿), PE 记 0",
        "🔴 **双降**: 归母 -53.6% / 扣非 -49.1% / 营收 -26.1%, 主业收缩",
        "🟡 **PB 5.89>5 估值分近 0 + PE 59.11 高**: 盈利下行期双重估值压力",
        "🟡 **农药板块 50.0% (1/2) 中性薄样本**: 板块维度无方向",
        "🟢 缓释项: RSI 52 全池最健康之一 / 邻近 化学制药 100% (2/2) + 化学原料药 100% (1/1) "
        "/ 半导体电子化学品第二曲线",
    ],
    "603051": [
        "🔴 **归母 +430% 低基数失真**: 0.12→0.62 亿扭亏, 增速不可线性外推 (引擎 11-09 修正"
        "不触发因扣非基期为负, 已知盲区)",
        "🔴 **PE -208.78 负值**: TTM 归母仍亏, 扭亏真实性待年报验证",
        "🟡 **换手 12.08% 全池最高**: 短线情绪化交易特征, 量比 0.70 缩量背离",
        "🟢 缓释项: Q3 单季归母/扣非双双扭亏延续 / ROE 3.64% 转正 / 改性塑料板块 66.7% (2/3) "
        "弱正 / PB 2.81 合理 / 光伏胶膜周期底部修复逻辑",
    ],
    "601225": [
        "🟡 **换手 0.27% 全池最低**: 量能极度萎缩, 短线爆发力弱 (煤炭股低换手特性)",
        "🟡 **煤炭开采板块 50.0% (4/8) 中性**: 板块维度无方向",
        "🟡 **与在途 20261210ZZ 重复敞口**: 12-10 买入基准 29.20, 12-16 收 28.98 浮亏 -0.75%, "
        "今日若建 20261217ZZ 将形成双份敞口 ⚠️",
        "🟢 缓释项: **三驾马车 +4.0%/+34.2%/+35.0% 同向高增干净** + Q3 单季扣非 +35.2% 加速 "
        "/ ROE 15.88% 全池唯一优秀 / PE 13.31 / PB 2.63 双合理 / 高分红防御属性",
    ],
    "603608": [
        "🔴 **估值失真修正触发**: Q3 单季归母 -0.12 亿仍亏 (扭亏全系上半年), PE 记 0",
        "🔴 **PB 7.88 全池最高 + PE 278 微利失真**: 估值全池最贵",
        "🟡 **ROE 1.28% 微弱 + 营收 -2.9%**: 主业修复未验证",
        "🟡 **RSI 81 超买 + pos20 95% 突破区**: 短线过热",
        "🟢 缓释项: 上半年归母/扣非扭亏 / 服装家纺板块 100% (1/1) 薄正 / 负债率 23.89% 低",
    ],
    "603307": [
        "🟡 **利润微降**: 归母 -8.1% / 扣非 -2.1%, Q3 单季归母 -15% 放缓",
        "🟡 **RSI 76 超买 + pos20 89%**: 短线偏热",
        "🟡 **旅游综合板块冷启动无胜率记录**: 板块维度中性不加分不扣分",
        "🟢 缓释项: 营收 +9.2% + Q3 单季营收 +12.2% 增长 / **PE 25.34 / PB 1.87 合理** + "
        "**负债率 18.15% 全池最低** / 户外运动景气+补库周期 / 量比 1.93 放量",
    ],
    "002268": [
        "🔴 **累计亏损硬约束**: 归母 -2.13 亿 / 扣非 -2.32 亿, 净利分支记 0",
        "🔴 **营收 -14.7% + Q3 单季 -34.1% 加速萎缩**: 主业收缩",
        "🔴 **RSI 85 超买 + 60日 +63% 严重透支 + 换手 20.81% 全池最高**: 三重过热, 追高风险"
        "全池最大",
        "🟡 **PE 343 失真 + 计算机应用邻近 0% (0/1) / 计算机设备 40% (2/5) 偏负**: 板块维度"
        "无支撑",
        "🟢 缓释项: 网安/信创政策长逻辑 / 中国电科背景 / 软件开发邻近 66.7% (4/6) 偏正",
    ],
}

SECTOR_VERDICT = {
    "603666": ("本键 其它通用机械 100.0% (4/4) 强正 (库整体 51.2% 上方 +49pp, 样本薄); 邻近 "
               "机械基础件 87.5% (7/8) 强正 / 通用机械 0% (0/2) 薄负 — 板块维度中性偏正; "
               "个股累计亏损硬约束主导 (板块 ≠ 个股)"),
    "600114": ("本键 金属新材料 0.0% (0/1) 薄负 (样本极薄); 邻近 非金属新材料 100% (2/2) 强正 "
               "— 板块维度分歧, 参考有限; 个股双降+单季恶化主导"),
    "601898": ("本键 煤炭开采 50.0% (4/8) 中性 (库整体 51.2% 附近) — 板块维度中性不加分不扣分; "
               "个股低估值+稳健基本面主导"),
    "603799": ("本键 有色金属 50.0% (1/2) 中性薄样本; 板块维度中性; 个股 Q3 单季利润恶化主导 "
               "(低估值 + 营收高增为缓释)"),
    "603360": ("本键 农药 50.0% (1/2) 中性薄样本; 邻近 化学制药 100% (2/2) / 化学原料药 100% "
               "(1/1) 偏正 — 板块维度中性偏正; 个股双降+单季转亏+估值失真主导"),
    "603051": ("本键 改性塑料 66.7% (2/3) 弱正 (库整体上方 +15pp) — 板块维度弱正, 与个股周期"
               "底部修复同向; ⚠️ 样本薄 + 个股 TTM 仍亏主导"),
    "601225": ("本键 煤炭开采 50.0% (4/8) 中性 — 板块维度中性不加分不扣分; 个股三驾马车+ROE"
               "+估值三硬主导 (板块中性不拖累)"),
    "603608": ("本键 服装家纺 100.0% (1/1) 薄正 (样本极薄); 邻近 纺织服装 0% (0/2) 薄负 — "
               "板块维度分歧, 参考有限; 个股 Q3 仍亏+PB 全池最高主导"),
    "603307": ("本键 旅游综合 冷启动无胜率记录 — 板块维度中性不加分不扣分; 个股营收增长+估值"
               "合理+低负债主导"),
    "002268": ("本键 计算机 无记录 (冷启动); 邻近 计算机设备 40.0% (2/5) 偏负 / 计算机应用 "
               "0% (0/1) 薄负 / 软件开发 66.7% (4/6) 偏正 — 板块维度中性偏负, 与个股累计亏损"
               "同向叠加"),
}

NEIGHBORS = {
    "603666": ["机械基础件", "通用机械", "仪器仪表"],
    "600114": ["非金属新材料", "电子零部件制造"],
    "601898": ["能源金属", "其它专用机械"],
    "603799": ["能源金属", "化学原料"],
    "603360": ["化学制药", "化学原料药"],
    "603051": ["其他塑料制品", "化学制品"],
    "601225": ["能源金属", "电力"],
    "603608": ["纺织服装"],
    "603307": ["纺织服装", "医药商业"],
    "002268": ["计算机设备", "计算机应用", "软件开发", "通信传输设备"],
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
    d = datetime.date(2026, 12, 17)
    legs = {"weekday": "周四" if d.weekday() == 3 else f"非周四?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-17 动态选股报告" in line:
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
    if ev["sh_price_claimed"] == 3622.14 and ev["sh_change_claimed"] == "-0.15%":
        ev["verdict"] = "简报上证 3622.14 -0.15% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3622.14 -0.15% → 不采信, 候选池只认主链报告 Top10 表")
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

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周三收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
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
    print(f"AAna 深度分析 — {TODAY} (周四交易日盘前, 数据基准 {BASE_DATE} 周三收盘冻结)")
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
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3622.14 | 创业板 +1.29% 领涨结构分化")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周四" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3622.14 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3622.14 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.15/深成+0.32/创业板+1.29/科创50-0.00) | 大盘均 {MK_AVG_ALL}%")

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
    held_codes = ["600150", "603025", "002517", "601225", "000657", "002414"]
    held_quotes = tencent_quotes(held_codes)
    p6, c6, ts6, _ = held_quotes.get("600150", (None, None, None, None))
    p0, c0, ts0, _ = held_quotes.get("603025", (None, None, None, None))
    p5, c5, ts5, _ = held_quotes.get("002517", (None, None, None, None))
    p1, c1, ts1, _ = held_quotes.get("601225", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    brk6 = p6 is not None and p6 < 35.76
    brk0 = p0 is not None and p0 < 14.02
    brk5 = p5 is not None and p5 < 14.64
    brk1 = p1 is not None and p1 < 28.13
    brk7 = p7 is not None and p7 < 36.30
    brk2 = p2 is not None and p2 < 10.84
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p6:
        print(f"   中国船舶 600150 (20261215ZZ gid=2346 昨日Top1, 12-15 盘中买入): {BASE_DATE} 收 {p6} "
              f"{c6:+.2f}% | 软止损 35.76 {'🔴已破' if brk6 else '⚠️未破但仅差0.01 极贴线, 今日盘中重点盯防'} "
              f"(12-14 收 36.87 参考, {(p6/36.87-1)*100:+.1f}%)")
    if p0:
        print(f"   大豪科技 603025 (20261214ZZ gid=2316): {BASE_DATE} 收 {p0} {c0:+.2f}% | "
              f"软止损 14.02 {'🔴已破' if brk0 else '✅回上 (12-15 曾破, 12-16 +3.93% 回血)'} (12-11 买入基准 14.45, 浮盈 "
              f"{(p0/14.45-1)*100:+.1f}%) — 12-15 破位卖出判决是否已执行以券商实际成交为准")
    if p5:
        print(f"   恺英网络 002517 (20261211ZZ): {BASE_DATE} 收 {p5} {c5:+.2f}% | "
              f"软止损 14.64 {'🔴已破' if brk5 else '✅未破'} (12-10 买入基准 15.09, 浮盈 "
              f"{(p5/15.09-1)*100:+.1f}%)")
    if p1:
        print(f"   陕西煤业 601225 (20261210ZZ gid=2271): {BASE_DATE} 收 {p1} {c1:+.2f}% | "
              f"软止损 28.13 {'🔴已破' if brk1 else '✅未破'} (12-10 收 29.20, 浮盈 "
              f"{(p1/29.20-1)*100:+.1f}%) — ⚠️ 今日候选池 Top10#7 与本持仓重叠")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ gid=2251): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破(持续)' if brk7 else '✅已回上 (12-15 曾破)'} → 盘中以实时价执行")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴持续已破(第5日)' if brk2 else '✅已回上'} → 开盘后以实时价执行")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261216") or k.startswith("20261217")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261216*/20261217* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261217.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261217.py (sync_zz_20261216 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261217 (今晨主链建, 暂空) 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:01 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-16)口径",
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
               "OCF 摘要行全池缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, 背离仅定性层标出",
               "603666 亿嘉和 归母 -2.17亿 / 002268 电科网安 归母 -2.13亿 → 累计亏损硬约束触发",
               "603608 天创股份 / 603360 百傲化学 Q3 单季归母转亏 → 估值失真修正触发 (PE 记 0)",
               "601225 陕西煤业 三驾马车 +4.0%/+34.2%/+35.0% + ROE 15.9% 全池唯一优秀 + PE/PB 双合理 — 全池最硬, 但与在途 20261210ZZ 重复敞口 ⚠️",
               "603799 华友钴业 营收 +37.0% 高增但 Q3 单季归母 8.03亿 vs 15.05亿 -46.6% 大幅恶化",
               "603051 鹿山新材 归母 +430% 系 0.12→0.62亿低基数扭亏失真 (11-09 修正不触发: 扣非基期 -0.05亿为负), TTM 仍亏 PE 负",
               "603608 天创股份 归母增速 -410% 系负基期符号 bug (实际 -0.05→+0.16亿 上半年扭亏), Q3 单季仍亏 -0.12亿"],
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
                              "groups_20261216_20261217_occupied": occ}}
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
