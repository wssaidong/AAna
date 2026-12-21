#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-21 (周一·交易日·盘前) — 当日报告 Top10 表 10 只满编 · 12-18 池第三次独立复验 + T+1 验证窗今日开启 · 铁律裁定后建 20261221ZZ
当日报告 = reports/2026-12-21-选股报告.md (2026-12-21 08:01:58 盘前版, 涨跌幅=昨收=12-18 周五收盘口径)
基准 = 12-18 周五收盘 (信息冻结点, 今日 09:30 开盘前无新行情); Top10 表 10 只满编 = 12-18 收盘冻结池,
      与 12-19/12-20 周末双日复验同池; 本日 = 第三次独立复验, 重跑引擎预期与周末复验逐股一致
      (K线窗未滚动); T+1 验证窗 = 今日 12-21 实盘 (09:30 开盘后以实时价验证是否今日继续胜出+正盈利)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 满编):
  600660 福耀玻璃 (Top10#1+强势榜, 报告综合 65, 技术分 78, +1.75%, 软止损 55.29, MA多头MACD金叉)
  601888 中国中免 (Top10#2+活跃榜, 报告综合 65, 技术分 78, +1.22%, 软止损 50.70, MA多头MACD金叉)
  603088 宁波精达 (Top10#3+活跃榜, 报告综合 65, 技术分 78, +1.91%, 软止损 10.86, MA多头MACD金叉)
  603978 深圳新星 (Top10#4+潜力榜, 报告综合 65, 技术分 78, +1.62%, 软止损 20.11, MA多头MACD金叉)
  603990 麦迪科技 (Top10#5+潜力榜, 报告综合 65, 技术分 78, +1.60%, 软止损 20.90, MA多头MACD金叉)
  600352 浙江龙盛 (Top10#6+潜力榜, 报告综合 65, 技术分 78, +1.57%, 软止损 11.29, MA多头MACD金叉)
  601298 青岛港   (Top10#7+潜力榜, 报告综合 65, 技术分 78, +1.50%, 软止损 10.49, MA多头MACD金叉)
  002364 中恒电气 (Top10#8+强势榜, 报告综合 64, 技术分 78, +1.93%, 软止损 27.15, MA多头MACD金叉)
  000969 安泰科技 (Top10#9+强势榜, 报告综合 64, 技术分 78, +1.65%, 软止损 14.96, MA多头MACD金叉)
  002931 锋龙股份 (Top10#10+强势榜, 报告综合 64, 技术分 78, +1.40%, 软止损 50.05, MA多头MACD金叉)
基准 = 12-18 周五收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照口径 ts 20261218xxxx):
      上证 3619.74 +0.10% · 深成 10722.55 -0.84% · 创业板 2338.39 -1.19% · 科创50 1343.90 +0.28%
      → 四均 -0.4125% · 大盘平均 -0.49% (报告口径) · 涨停 50/跌停 12 · 情绪 50 分歧/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-18 沪强深弱分化日 (上证 +0.10% 微涨, 四均 -0.41%, 大盘均 -0.49%),
      报告池 10 只全部红盘 +1.22%~+1.93% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级;
      本日 = 第三次独立复验: 重跑引擎验证与周末双日复验一致 (12-19 全池重评分 + 12-20 逐股一致),
      周末双日结论 Top1 浙江龙盛 600352 88.0 买入; 建组 20261221ZZ 表达「12-18 已胜出者持有至
      今日 12-21 实盘验证」意图, T+1 验证窗 = 今日 12-21 (09:30 开盘后以实时价判决)
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则, 周一盘前
      第三次独立复验重跑同一引擎 (12-19 全池重评分 + 12-20 逐股一致 先例 10-25), 数据源冻结
      12-18 末日 (K线窗未滚动), 预期与 12-19/12-20 结果一致; 周末复验已知要点: ①600352 浙江龙盛 三驾马车同向高增 (营收+15.1%/
      归母+18.1%/扣非+39.8%, gap -21.7pp 有利方向 扣非快于归母) + Q3 单季扣非 +60.8% 加速 + PE 18.19/
      PB 1.16 低估值 + 技术 55/55 ②000969 安泰科技 三驾马车高增 (营收+40.4%/归母+32.1%/扣非+33.8%)
      + Q3 营收 +42.3% 加速 ③600660 福耀玻璃 归母 -15.0% 双降但 ROE 16.03% 优秀 + 板块 75% 全库最强
      ④603978 深圳新星 前三季扭亏但 Q3 单季归母 -0.14亿 仍亏 + TTM 亏 (PE -390 失真, 估值失真修正
      触发) ⑤603990 麦迪科技 Q3 营收 -35.5% + 单季归母转亏 + PE 586 全池最高失真 (PB 7.82) ⑥002931
      锋龙股份 扣非 -0.05亿 转亏 → 累计亏损硬约束 + gap +113.6pp 巨大背离 + PB 10.98 全池最高
      ⑦603088 宁波精达 Q3 归母 +269% (0.108→0.398亿 真实放量非低基数) 但 RSI 80 超买 ⑧601888
      中国中免 减收增利 (营收 -2.6% vs 归母 +20.3%) ⑨002364 中恒电气 增收不增利 + PE 116.77 +
      60日 -21% 弱势 + 换手 18.27% 全池最高 ⑩601298 青岛港 增收平利 (归母 -0.76%) + PE 13.39
      低估值 + 换手 0.20% 极缩量
在途敞口 (ZZ 腿 9 条): 600150 中国船舶 (20261215ZZ gid=2346, 软止损 35.76) / 603025 大豪科技
      (20261214ZZ, 软止损 14.02, 12-18 转负) / 002517 恺英网络 (20261211ZZ, 软止损 14.64) /
      601225 陕西煤业 (20261210ZZ 软止损 28.13 + 20261217ZZ gid=2401 软止损 28.11 双份敞口) /
      000657 中钨高新 (20261209ZZ, 软止损 36.30 破位判决在途) / 600428 中远海特 (20261216ZZ
      gid=2371, 软止损 11.78 目标 12.75) / 002414 高德红外 (20261204ZZ, 软止损 10.84, 破位判决
      在途第 9 天) / 000526 学大教育 (20261218ZZ gid=2426, 软止损 33.57, 12-18 首日 -0.81% 未达标) /
      600352 浙江龙盛 (20261219ZZ gid=2441, 软止损 11.29, 12-19 建组, T+1 验证窗 12-21 周一)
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

TODAY = "2026-12-21"
BASE_DATE = "2026-12-18"   # K 线末日 / 收盘基准 (最后交易日=周五, 周末信息冻结点)
NEXT_TRADING_DAY = "今日 2026-12-21 (T+0 验证窗 · 亦是周末组 T+1 验证窗)"
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
BASE_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 今日 08:01:58 盘前版 = 分析对象 (交易日: 当日报告存在)
TODAY_REPORT = BASE_REPORT   # 今日 08:01:58 盘前版 = BASE_REPORT 同一路径 (autopilot 口径: 打印防错)
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261221.json")
RUN_ID = "01a29601-fbef-7c22-856e-0f28d8be22fe"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-18 收盘基准 (腾讯快照冻结口径, 与报告头部互证:
# 上证 3619.74 +0.10% ✓ 深成 10722.55 -0.84% ✓ 创业板 2338.39 -1.19% ✓ 科创50 1343.90 +0.28% ✓)
IDX_CLOSE = {"sh000001": 0.10, "sz399001": -0.84, "sz399006": -1.19, "sh000688": 0.28}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # -0.4125
SH_CLOSE = 0.10            # 上证 收 3619.74
MK_AVG_ALL = -0.49         # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 50, "label": "分歧", "position": 0.50, "zt_count": 50, "dt_count": 12,
        "trade_advice": "正常交易"}

NAMES = {"600660": "福耀玻璃", "601888": "中国中免", "603088": "宁波精达", "603978": "深圳新星",
         "603990": "麦迪科技", "600352": "浙江龙盛", "601298": "青岛港", "002364": "中恒电气",
         "000969": "安泰科技", "002931": "锋龙股份"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "600660": "汽车零部件/汽车玻璃 (福建福清 福耀玻璃: 全球汽车级玻璃龙头 (前挡/侧窗/天窗) +"
              "浮法玻璃自供+SAM 饰条, 客户全球主流 OEM, 美国俄亥俄+欧洲产能全球化, 高附加值"
              "HUD/镀膜/隔音玻璃升级)",
    "601888": "旅游零售/免税 (北京 中国中免: 免税龙头, 三亚国际免税城+海口国际免税城+机场"
              "口岸免税店+市内店, 中旅集团旗下, 离岛免税+口岸客流+消费力三因子)",
    "603088": "机床工具/换热器装备 (浙江宁波 宁波精达: 换热器装备+精密压力机, 汽车换热器"
              "(微通道/翅片)装备+新能源车热管理装备+工业母机概念, 出口+内销双轮)",
    "603978": "有色金属/铝加工 (广东深圳 深圳新星: 铝晶粒细化剂全球龙头 (铝合金熔铸功能"
              "中间合金) + 铝箔 (电池箔/电子箔), 铝钛硼中间合金, 上下游一体化)",
    "603990": "软件开发/医疗信息化 (海南海口 麦迪科技: 临床信息系统 CIS 医疗信息化 + 辅助"
              "生殖 (海口玛丽医院) + AI 医疗概念, 双主业)",
    "600352": "纺织化学用品/染料 (浙江上虞 浙江龙盛: 染料全球龙头 (分散染料/活性染料市占率"
              "全球第一梯队) + 中间体 (间苯二胺等自供一体化) + 减水剂 + 房地产, 产业链一体化"
              "成本优势)",
    "601298": "港口/综合枢纽 (山东青岛 青岛港: 综合性国际化港口 (集装箱/原油/干散货/矿石"
              "装卸+物流+液体散货仓储), A+H 上市, 世界级枢纽港, 腹地山东产业+沿黄流域)",
    "002364": "储能设备/电力信息化 (浙江杭州 中恒电气: 电力信息化软件+通信电源系统 (5G/"
              "数据中心 HVDC 高压直流) + 虚拟电厂概念, AIDC 电源新叙事)",
    "000969": "金属新材料/钨钼稀土 (北京 安泰科技: 中国钢研旗下央企, 钨钼难熔金属深加工 +"
              "稀土永磁 (安泰北方稀土永磁产业园, 机器人/AIDC 硬盘磁材概念) + 核聚变材料概念)",
    "002931": "机械基础件/园林机械零部件 (浙江温州 锋龙股份: 园林机械零部件 (割草机/油锯"
              "液压+机械件, 出口欧美) + 汽车轻量化零部件 + 液压件)",
}

BUSINESS = {
    "600660": ("福耀玻璃 —— 全球汽车玻璃龙头 (福建福清): 汽车级玻璃 (前挡/侧窗/天窗) 全球市占率"
               "第一 + 浮法玻璃自供 + SAM 饰条, HUD/镀膜/隔音/调光等高附加值产品升级单车玻璃价值量。"
               "2026 前三季营收 341.23 亿 (+2.46%), 归母 60.06 亿 (**-14.97%**), 扣非 58.79 亿 "
               "(-15.06%) — 双降, Q3 单季营收 121.52 亿 +2.5%, 归母 20.36 亿 vs 22.59 (**-9.9%**), "
               "扣非 20.00 vs 22.15 (-9.7%) 降幅收窄。ROE **16.03% 优秀**, 负债率 49.98% — PE 18.02 "
               "/ PB 3.97 合理, 12-18 换手 0.46% 量比 0.79 缩量, RSI 60 健康 + pos20 78% 中上 + "
               "60日 +7% 健康, 技术面 51/55 均线多头"),
    "601888": ("中国中免 —— 免税零售龙头 (北京): 三亚国际免税城+海口国际免税城+机场口岸店+市内店"
               "全渠道, 中旅集团旗下。2026 前三季营收 388.21 亿 (-2.61%), 归母 36.70 亿 (**+20.25%**), "
               "扣非 36.44 亿 (+20.00%) — **减收增利** (毛利率修复+费用管控+汇率受益)。Q3 单季营收 "
               "111.66 亿 -4.7%, 归母 5.64 亿 vs 4.52 (**+24.6%**), 扣非 5.65 vs 4.41 (+28.1%) 利润"
               "端持续修复。ROE 6.36%, 负债率 26.12% — PE 25.83 / PB 1.91, 12-18 换手 1.24% 量比 "
               "0.85, RSI 62 健康 + pos20 57% 中位 + 60日 +3%, 技术面 44/55 (价>MA20 无均线多头)"),
    "603088": ("宁波精达 —— 换热器装备+精密压力机 (浙江宁波): 汽车换热器 (微通道/翅片) 高速冲床"
               "装备 + 新能源车/储能热管理装备 + 工业母机概念。2026 前三季营收 7.03 亿 (**+27.99%**), "
               "归母 0.90 亿 (+18.28%), 扣非 0.90 亿 (**+24.92%**) — 三驾马车同向增长。⚠️ Q3 单季营收 "
               "2.54 亿 (**+70.7% 大幅加速**), 归母 0.398 亿 vs 0.108 (**+269%**), 扣非 0.392 vs "
               "0.107 (+266%) — 基数 0.108 亿系真实放量非纯低基数。ROE 8.48%, 负债率 47.23% — PE "
               "41.99 / PB 5.32 偏高, 12-18 换手 4.32% 量比 1.08, 🔴 RSI **80 超买** + pos20 88% "
               "突破区 + 60日 +9%"),
    "603978": ("深圳新星 —— 铝晶粒细化剂全球龙头 (广东深圳): 铝合金熔铸功能中间合金 (铝钛硼) 全球"
               "市占率第一 + 铝箔 (电池箔/电子箔) 一体化。2026 前三季营收 30.73 亿 (**+32.24%**), "
               "归母 0.06 亿 (**扭亏**, prior -0.62 亿), 扣非 0.04 亿 (扭亏, prior -0.67 亿) — 前三季"
               "扭亏系上半年贡献。🔴 **Q3 单季归母 -0.137 亿 仍亏** (prior -0.395 缩亏), 扣非 -0.145 "
               "(prior -0.410 缩亏) — 单季重新转亏, TTM 归母/营收 -0.003 (**TTM 微亏**)。ROE 0.38% "
               "极低, 负债率 66.41% 高 — PE -390.08 (**TTM 亏失真**) / PB 2.64, 12-18 换手 3.24% 量比 "
               "1.0, RSI 61 健康 + pos20 89% 突破区 + 60日 -6%"),
    "603990": ("麦迪科技 —— 医疗信息化+辅助生殖 (海南海口): 临床信息系统 CIS + 海口玛丽医院辅助"
               "生殖 (牌照稀缺) + AI 医疗概念, 双主业。2026 前三季营收 1.80 亿 (**-19.37%**), 归母 "
               "0.06 亿 (**-81.55%**), 扣非 0.05 亿 (-28.34%) — 双降。🔴 Q3 单季营收 0.57 亿 "
               "(**-35.5%**), 归母 **-0.003 亿 转亏** (prior +0.059), 扣非 -0.004 转亏 (prior +0.035)。"
               "gap -53.2pp (归母降速远超扣非, 主业相对硬但幅度失真)。ROE 0.75% 极低, 负债率 27.20% "
               "— PE 586.65 (**全池最高失真**) / PB 7.82 高, 12-18 换手 4.81% 量比 1.14, RSI 55 健康 "
               "+ pos20 89% 突破区 + 60日 +10%, 技术面 55/55 全池满分"),
    "600352": ("浙江龙盛 —— 染料全球龙头 (浙江上虞): 分散染料/活性染料市占率全球第一梯队, 中间体"
               " (间苯二胺等) 自供一体化 + 减水剂 + 房地产, 产业链一体化成本优势。2026 前三季营收 "
               "111.32 亿 (**+15.11%**), 归母 16.50 亿 (**+18.09%**), 扣非 12.89 亿 (**+39.76%**) — "
               "三驾马车同向增长且扣非增速远超归母 (gap -21.7pp **有利方向**, 主业更硬)。Q3 单季营收 "
               "38.38 亿 +21.2%, 归母 6.46 亿 vs 4.69 (**+37.6%**), 扣非 5.47 vs 3.40 (**+60.8% 单季"
               "加速**)。ROE 5.04% (染料周期底部回升中), 负债率 56.55% (含地产) — PE 18.19 / **PB 1.16 "
               "全池最低级**, 12-18 换手 0.71% 量比 0.93, RSI 63 健康 + pos20 97% 突破区 + 60日 +1%, "
               "技术面 55/55 全池满分"),
    "601298": ("青岛港 —— 综合性国际化港口 (山东青岛): 集装箱/原油/干散货/矿石装卸+物流+液体散货"
               "仓储, A+H 上市世界级枢纽港, 腹地山东制造+沿黄流域。2026 前三季营收 154.74 亿 "
               "(+8.68%), 归母 41.49 亿 (-0.76%), 扣非 41.06 亿 (**+2.97%**) — 增收平利。Q3 单季营收 "
               "50.18 亿 +4.4%, 归母 13.86 亿 vs 13.39 (+3.6%), 扣非 13.61 vs 12.98 (+4.8%) 单季微增。"
               "ROE 8.70%, 负债率 26.77% — PE 13.39 / PB 1.47 低估值, 12-18 换手 0.20% 极低量 (大盘股"
               "常态) 量比 0.73, 🟡 RSI **75 偏热** + pos20 94% 突破区 + 60日 +12%"),
    "002364": ("中恒电气 —— 电力信息化+电源 (浙江杭州): 电力软件/调度系统 + 通信电源系统 (5G/"
               "数据中心 HVDC 高压直流) + 虚拟电厂概念, AIDC 电源新叙事。2026 前三季营收 18.46 亿 "
               "(**+30.14%**), 归母 0.81 亿 (+12.00%), 扣非 0.75 亿 (+7.80%) — **增收不增利** (利润"
               "增速远低于营收)。Q3 单季营收 5.83 亿 +10.7%, 归母 0.263 vs 0.251 (+4.8%), 扣非 0.247 "
               "vs 0.245 (**+0.8% 单季停滞**)。ROE 3.25% 低, 负债率 51.37% — PE **116.77 全池最高级** "
               "/ PB 6.31 高估值, 12-18 换手 **18.27% 全池最高** 量比 1.83, 🟡 RSI 71 偏热 + pos20 81% "
               "+ 60日 **-21% 弱势**"),
    "000969": ("安泰科技 —— 钨钼稀土新材料央企 (北京, 中国钢研旗下): 钨钼难熔金属深加工 + 稀土"
               "永磁 (安泰北方稀土永磁产业园, 机器人/AIDC 硬盘磁材) + 核聚变材料概念。2026 前三季营收 "
               "81.70 亿 (**+40.42%**), 归母 3.72 亿 (**+32.08%**), 扣非 3.43 亿 (+33.80%) — 三驾"
               "马车同向高增。Q3 单季营收 29.94 亿 (**+42.3% 加速**), 归母 1.28 亿 vs 0.94 (+35.9%), "
               "扣非 1.10 vs 0.89 (+23.7% 单季延续)。ROE 6.24%, 负债率 49.07% — PE 35.59 / PB 2.72 "
               "中高, 12-18 换手 3.57% 量比 1.96, RSI 64 健康 + pos20 81% 突破区 + 60日 -9% 回调"),
    "002931": ("锋龙股份 —— 园林机械零部件 (浙江温州): 割草机/油锯液压+机械零部件 (出口欧美) + "
               "汽车轻量化零部件 + 液压件。2026 前三季营收 3.98 亿 (+6.75%), 归母 0.19 亿 (-13.91%), "
               "🔴 扣非 **-0.05 亿 (-127.56% 转亏)** — **累计亏损硬约束触发** (主业扣非前三季亏损)。"
               "Q3 单季营收 1.31 亿 +7.3%, 归母 0.205 亿 vs 0.062 (+230% 单季改善), 扣非 **-0.033 vs "
               "+0.061 单季转亏**。gap **+113.6pp 巨大背离** (非经常损益撑表观)。ROE 1.80% 低, 负债率 "
               "**10.95% 全池最低** — PE 572.47 (**失真**) / **PB 10.98 全池最高**, 12-18 换手 "
               "**13.02% 高** 量比 1.2, RSI 43 全池最弱 + pos20 76% + 60日 +26%"),
}
RISKS = {
    "600660": [
        "🔴 **双降**: 归母 -14.97% / 扣非 -15.06%, Q3 单季归母 -9.9% 降幅收窄但未转正",
        "🟡 **汽车玻璃年降压力**: 整车价格战传导, 高附加值产品对冲尚需时间",
        "🟡 **量比 0.79 缩量**: 换手 0.46% 大盘蓝筹常态, 短线弹性弱",
        "🟡 **PB 3.97**: 对周期制造股不便宜, 估值分依赖 ROE 16% 持续性",
        "🟢 缓释项: ROE 16.03% 优秀 / PE 18.02 合理 / 汽车零部件板块 75.0% (42/56) 全库最强板块胜率 "
        "/ 技术面 51/55 均线多头 + 全球化产能+高附加值升级",
    ],
    "601888": [
        "🔴 **营收连续收缩**: 前三季 -2.61% / Q3 单季 -4.7%, 免税客流与消费力承压",
        "🟡 **减收增利可持续性**: 利润修复靠毛利率/费用/汇率, 收入端未反转前弹性有限",
        "🟡 **旅游综合板块冷启动无胜率记录**: 板块维度无方向",
        "🟢 缓释项: 归母 +20.25% / 扣非 +20.00% 双增, Q3 归母 +24.6% 延续 / PB 1.91 / 邻近 多业态"
        "零售 100.0% (1/1) 薄正 / ROE 6.36% 修复中 / 免税龙头格局稳固",
    ],
    "603088": [
        "🔴 **RSI 80 超买 + pos20 88% 突破区**: 短线极度过热, 追高易深回调",
        "🟡 **PE 41.99 / PB 5.32 偏高**: 装备股估值已计入高增预期",
        "🟡 **Q3 归母 +269% 放量真实性**: 0.108→0.398 亿基数不算极低, 系真实放量但持续性待验证",
        "🟡 **机床工具板块 50.0% (1/2) 薄样本**: 板块维度无方向",
        "🟢 缓释项: 三驾马车同向 (营收+28.0%/归母+18.3%/扣非+24.9%) + Q3 营收 +70.7% 真实加速 / "
        "邻近 机械基础件 72.7% (8/11) 强正 + 其它通用机械 100.0% (4/4) + 汽车零部件 75.0% (42/56)",
    ],
    "603978": [
        "🔴 **Q3 单季归母转亏 -0.137亿 + TTM 微亏**: 前三季扭亏系上半年贡献, 单季重新亏损",
        "🔴 **估值失真修正触发**: PE -390.08 失真 (TTM 亏), 估值锚失效",
        "🟡 **ROE 0.38% 极低 + 负债率 66.41% 高**: 盈利能力薄弱+杠杆高",
        "🟡 **有色金属板块 50.0% (1/2) 薄样本**: 板块维度无方向",
        "🟢 缓释项: 营收 +32.24% 高增 / Q3 单季缩亏 (-0.137 vs -0.395) 边际改善 / 铝晶粒细化剂全球"
        "龙头地位 / RSI 61 健康 / 邻近 其他稀有小金属 50% (1/2) / 金属制品 50% (1/2)",
    ],
    "603990": [
        "🔴 **Q3 单季营收 -35.5% + 归母/扣非双双转亏**: 主业加速收缩",
        "🔴 **PE 586.65 全池最高失真 + PB 7.82 高**: 估值全池最贵, 估值失真修正触发",
        "🟡 **ROE 0.75% 极低 + 营收 -19.37%**: 全年维度盈利能力极弱",
        "🟡 **gap -53.2pp**: 归母降速 (-81.6%) 远超扣非 (-28.3%), 非经常损益大幅拖累表观",
        "🟢 缓释项: 技术面 55/55 全池满分 (均线多头+RSI 55 健康+量能正常) / 软件开发板块 66.7% (4/6) "
        "正 + 邻近 医疗服务 66.7% (4/6) / 辅助生殖牌照稀缺",
    ],
    "600352": [
        "🟡 **pos20 97% 突破区**: 20 日区间顶部, 短线追高有回调风险, 宜分批不追高",
        "🟡 **ROE 5.04% 偏低**: 染料周期底部回升初期, 盈利弹性尚待价格验证",
        "🟡 **纺织化学用品板块冷启动无胜率记录**: 板块维度无方向",
        "🟡 **负债率 56.55%**: 含地产业务拖累",
        "🟢 缓释项: **三驾马车同向高增且扣非加速** (营收+15.1%/归母+18.1%/扣非+39.8%, gap -21.7pp "
        "有利方向, Q3 扣非 +60.8% 单季加速) / **PE 18.19 / PB 1.16 全池最低级** / 技术面 55/55 全池"
        "满分 / 邻近 化学制品 100.0% (1/1) 薄正",
    ],
    "601298": [
        "🟡 **增收平利**: 归母 -0.76%, 盈利增速几近停滞 (扣非 +2.97% 微增)",
        "🟡 **RSI 75 偏热 + pos20 94% 突破区 + 换手 0.20% 极缩量**: 短线过热但量能萎缩, 上攻动力弱",
        "🟡 **港口板块冷启动无胜率记录**: 板块维度无方向",
        "🟢 缓释项: PE 13.39 / PB 1.47 低估值 / 扣非 +2.97% 稳增 + Q3 单季 +4.8% / ROE 8.70% / 现金"
        "流稳定枢纽港资产 / 邻近 航运 66.7% (2/3) 正 + 物流 62.5% (5/8) 正",
    ],
    "002364": [
        "🔴 **PE 116.77 全池最高级 + PB 6.31**: 高估值溢价已计入 AIDC 叙事, 兑现压力大",
        "🔴 **60日 -21% 弱势**: 中期趋势全池最弱, 与短线反弹背离",
        "🟡 **增收不增利**: 营收 +30.1% vs 归母 +12.0%, Q3 扣非 +0.8% 单季停滞",
        "🟡 **换手 18.27% 全池最高 + RSI 71 偏热**: 投机属性强, 波动大",
        "🟢 缓释项: 营收 +30.14% 高增 / 均线多头 / 邻近 通信传输设备 100.0% (5/5) 强正 (HVDC 数据"
        "中心电源叙事相关) / ROE 3.25% 低",
    ],
    "000969": [
        "🟡 **PE 35.59 偏高**: 新材料成长股口径合理但绝对值不低",
        "🟡 **金属新材料板块 0.0% (0/1) 薄负 + 钨 0% (0/3) 薄负**: 本板块维度偏负",
        "🟡 **60日 -9% 回调 + Q3 扣非增速 (+23.7%) 低于累计 (+33.8%)**: 中期趋势弱于短线",
        "🟢 缓释项: **三驾马车同向高增** (营收+40.4%/归母+32.1%/扣非+33.8%) + Q3 营收 +42.3% 加速 / "
        "邻近 稀土 100.0% (3/3) 强正 + 非金属新材料 100.0% (2/2) 强正 / 央企钢研背景",
    ],
    "002931": [
        "🔴 **累计亏损硬约束触发**: 扣非前三季 -0.05亿 (-127.56% 转亏), 净利分支记 0",
        "🔴 **gap +113.6pp 巨大背离**: 归母正/扣非亏, 非经常损益撑表观",
        "🔴 **PB 10.98 全池最高 + PE 572.47 失真**: 估值全池最贵",
        "🟡 **换手 13.02% 高投机 + RSI 43 全池最弱**: 高换手与弱动能并存, 波动大",
        "🟢 缓释项: Q3 归母 +230% (0.062→0.205 亿) 单季改善 / 机械基础件板块 72.7% (8/11) 强正 / "
        "负债率 10.95% 全池最低",
    ],
}
SECTOR_VERDICT = {
    "600660": ("本键 汽车零部件 75.0% (42/56) 强正 (库整体 50.1% 上方 +25pp, 全库样本最厚) — "
               "板块维度强正, 与个股 ROE 优秀同向; 个股归母双降主导"),
    "601888": ("本键 旅游综合 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 多业态零售 100.0% "
               "(1/1) 薄正 — 参考有限; 个股减收增利背离主导"),
    "603088": ("本键 机床工具 50.0% (1/2) 中性薄样本; 邻近 机械基础件 72.7% (8/11) 强正 / 其它通用"
               "机械 100.0% (4/4) / 汽车零部件 75.0% (42/56) — 板块维度邻近强正; 个股 RSI 80 超买主导"),
    "603978": ("本键 有色金属 50.0% (1/2) 中性薄样本; 邻近 其他稀有小金属 50.0% (1/2) / 金属制品 "
               "50.0% (1/2) — 板块维度中性; 个股 Q3 单季转亏+TTM 微亏主导"),
    "603990": ("本键 软件开发 66.7% (4/6) 正; 邻近 医疗服务 66.7% (4/6) 正 — 板块维度偏正, 与个股"
               "技术面满分同向; 个股 Q3 崩塌+估值失真主导"),
    "600352": ("本键 纺织化学用品 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 化学制品 100.0% "
               "(1/1) 薄正 / 其他化学原料 50.0% (1/2) / 房地产开发 33.3% (1/3) 薄负 (地产业务映射) — "
               "板块维度中性偏正参考; 个股基本面+估值+技术三硬主导"),
    "601298": ("本键 港口 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 航运 66.7% (2/3) / "
               "物流 62.5% (5/8) — 板块维度中性偏正; 个股增收平利主导"),
    "002364": ("本键 储能设备 50.0% (1/2) 中性薄样本; 邻近 电气设备 0% (0/1) 薄负 / 通信配套服务 "
               "33.3% (2/6) 偏负 — 板块维度中性偏负; 个股高估值+60日弱势主导"),
    "000969": ("本键 金属新材料 0.0% (0/1) 薄负; 邻近 稀土 100.0% (3/3) 强正 / 非金属新材料 100.0% "
               "(2/2) 强正 / 其他稀有小金属 50% (1/2) — 板块维度分歧 (本键薄负 vs 邻近强正); 个股"
               "三驾马车高增主导"),
    "002931": ("本键 机械基础件 72.7% (8/11) 强正 (样本 11 笔较厚) — 板块维度强正, 与个股累计扣非"
               "亏损对冲; 累计亏损硬约束主导"),
}
NEIGHBORS = {
    "600660": ["汽车", "电子零部件制造", "玻纤"],
    "601888": ["多业态零售", "航空运输", "物流"],
    "603088": ["机械基础件", "其它通用机械", "汽车零部件"],
    "603978": ["其他稀有小金属", "金属制品", "金属新材料"],
    "603990": ["医疗服务", "计算机应用"],
    "600352": ["化学制品", "其他化学原料", "房地产开发"],
    "601298": ["航运", "物流"],
    "002364": ["电气设备", "通信配套服务", "通信传输设备"],
    "000969": ["稀土", "非金属新材料", "其他稀有小金属", "钨"],
    "002931": ["汽车零部件", "汽车", "园林工程"],
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261218)。"""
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
    """腾讯快照: 周一盘前=12-18 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周一: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 21)
    legs = {"weekday": "周一" if d.weekday() == 0 else f"非周一?!({d.weekday()})",
            "report_today": os.path.isfile(os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")),
            "premarket_exit": None, "base_report_exists": os.path.isfile(BASE_REPORT),
            "cron_generated": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exit"] = sum(1 for l in lines if "今日非交易日" in l)
        legs["exit_lines"] = [l.strip()[:60] for l in lines if "今日非交易日" in l]
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_generated"] = any("生成 2026-12-21 动态选股报告" in l for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。周一盘前 live 源读 12-18 收盘冻结数据 —
    与快照口径同为 12-18 基准, 09:30 开盘前非实时; 判定基准显式声明 (复盘链幽灵风险规避)。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(周一盘前): {e}")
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
    if ev["sh_price_claimed"] == 3619.74 and ev["sh_change_claimed"] == "+0.10%":
        ev["verdict"] = "简报上证 3619.74 +0.10% = 腾讯收盘快照(12-18)真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3619.74 +0.10% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-19-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:5x (周一盘前) | 数据基准: **{BASE_DATE} 周五收盘** (周末信息冻结点, 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策 · 周末组 T+1 验证窗开启**
> 报告: reports/{TODAY}-选股报告.md (08:01:58 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code][:24]}… (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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

**铁律核验 (基准 {BASE_DATE} 周五收盘: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (盘前复验口径: 维持周末双日复验结论, T+0 今日实盘验证)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周一交易日盘前, 数据基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(BASE_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 当日报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:01:58 盘前版, 主链 cron 生成)")
    text = open(BASE_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3619.74 | 沪强深弱 (深成 -0.84/创业板 -1.19)")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周一" and legs["report_today"] and \
        legs["premarket_exit"] == 0 and legs["base_report_exists"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 当日报告存在={legs['report_today']} "
          f"(预期 True) | premarket 非交易日退出={legs['premarket_exit']} 次 (预期 0) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} | "
          f"基准报告存在={legs['base_report_exists']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3619.74 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3619.74 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.10/深成-0.84/创业板-1.19/科创50+0.28) | 大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 (盘前只读核验, rec_tuning.json 盘前不更新) ----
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
        print(f"   live 口径 (周一盘前读 12-18 冻结数据, 非实时): 情绪{live['sentiment_score']}"
              f"({live['sentiment_label']}) is_ice_point={live['is_ice_point']} "
              f"fallback={live['data_source_fallback']}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 周一 09:30 前非实时建仓)")

    # ---- 逐股深度评分 (周一盘前第三次独立复验, 重跑同一引擎) ----
    results = []
    print(f"\n=== 逐股深度评分 (第三次复验重跑: 技术50%+基本面30%+估值20%, 引擎 deep_analysis_20261022 + 全部修正规则) ===")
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
        except Exception as t_e:
            ts_, tnotes, tstat = 25, [f"K线失败: {t_e}"], {}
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
                               f"⚠️ Q3 单季归母 {qm.get('q_gm_yoy') if qm.get('q_gm_yoy') is not None else '需跟踪'}"
                               f" 已列基本面快照")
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
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE} 周五收盘: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%"
          f"+大盘均{MK_AVG_ALL}% + 正盈利 + 评级≥增持65 + 未破止损 + 守卫放行) ===")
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
        if recommend["code"] == "600352":
            print("   ⚠️ Top1=浙江龙盛 与在途 20261219ZZ (gid=2441) + 20261220ZZ (gid=2446) 周末双组同标的: 建组 20261221ZZ 将形成第 3 份敞口, 引擎排名如实执行, 风险明示")
    else:
        deep_top = results[0] if results else None
        print(f"\n🏁 0 推荐 (铁律无候选达标)")
        if deep_top:
            print(f"   深度排名 Top1 (仅排名, 非推荐): {deep_top['code']} {deep_top['name']} "
                  f"深度 {deep_top['total']} {deep_top['rating']} | 板块"
                  f"[{deep_top['sector_stat_key'] or '冷启动'}] {deep_top['sector_win_rate']}")

    # ---- 第三次复验一致性核验: 与 12-20 第二次复验冻结结论对表 ----
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261220.json")) as f:
            prev = json.load(f)
        prev_rec = prev.get("recommend") or {}
        prev_rank = {r["code"]: r["total"] for r in prev.get("results", [])}
        cur_rank = {r["code"]: r["total"] for r in results}
        rank_match = prev_rank == cur_rank
        rec_match = (recommend or {}).get("code") == prev_rec.get("code")
        consistency = ({"prev_top1": prev_rec.get("code"), "cur_top1": (recommend or {}).get("code"),
                        "rec_match": rec_match, "rank_match": rank_match,
                        "score_delta": {c: round(cur_rank.get(c, 0) - prev_rank.get(c, 0), 4)
                                        for c in set(prev_rank) | set(cur_rank) if
                                        cur_rank.get(c) != prev_rank.get(c)}})
        print(f"\n🔁 第三次复验一致性 (vs 12-20): Top1 {'✅一致' if rec_match else '🔴漂移'} "
              f"({prev_rec.get('code')} vs {(recommend or {}).get('code')}) | "
              f"全池评分 {'✅逐股一致' if rank_match else '🔴有漂移: ' + json.dumps(consistency['score_delta'])}")
    except Exception as e:
        consistency = {"error": str(e)[:80]}
        print(f"🔁 第三次复验一致性: 核验失败 {e}")

    # ---- 周末简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 在途敞口跟踪 (ZZ 腿 9 条) ----
    held_codes = ["600150", "603025", "002517", "601225", "000657", "600428", "002414", "000526", "600352"]
    held_quotes = tencent_quotes(held_codes)
    q6 = held_quotes.get("600150"); q0 = held_quotes.get("603025")
    q5 = held_quotes.get("002517"); q1 = held_quotes.get("601225")
    q7 = held_quotes.get("000657"); q4 = held_quotes.get("600428")
    q2 = held_quotes.get("002414"); q8 = held_quotes.get("000526")
    q9 = held_quotes.get("600352")
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9 条, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"今日 12-21 开盘后以实时价执行, 周末双组 T+1 验证窗开启):")
    if q6:
        brk = q6[0] < 35.76
        print(f"   中国船舶 600150 (20261215ZZ gid=2346): 12-18 收 {q6[0]} {q6[1]:+.2f}% | "
              f"软止损 35.76 {'🔴已破' if brk else '✅未破'} (12-17 收 35.84 参考, {(q6[0]/35.84-1)*100:+.1f}%)")
    if q0:
        brk = q0[0] < 14.02
        print(f"   大豪科技 603025 (20261214ZZ gid=2316): 12-18 收 {q0[0]} {q0[1]:+.2f}% | "
              f"软止损 14.02 {'🔴已破' if brk else '✅未破'} (12-17 收 14.76 参考, 12-18 -2.37% 转负, "
              f"12-11 买入基准 14.45 浮盈 {(q0[0]/14.45-1)*100:+.1f}%)")
    if q5:
        brk = q5[0] < 14.64
        print(f"   恺英网络 002517 (20261211ZZ): 12-18 收 {q5[0]} {q5[1]:+.2f}% | "
              f"软止损 14.64 {'🔴已破' if brk else '✅未破'} (12-10 买入基准 15.09, 浮盈 "
              f"{(q5[0]/15.09-1)*100:+.1f}%)")
    if q1:
        brk = q1[0] < 28.13
        print(f"   陕西煤业 601225 (20261210ZZ 止损28.13 + 20261217ZZ gid=2401 止损28.11 双份敞口): "
              f"12-18 收 {q1[0]} {q1[1]:+.2f}% | "
              f"{'🔴已破双止损' if brk else '✅未破 (距 28.13 ' + format((q1[0]/28.13-1)*100, '+.1f') + '%)'} "
              f"(12-10 收 29.20 基准, 浮盈 {(q1[0]/29.20-1)*100:+.1f}%)")
    if q7:
        brk = q7[0] < 36.30
        print(f"   中钨高新 000657 (20261209ZZ): 12-18 收 {q7[0]} {q7[1]:+.2f}% | "
              f"软止损 36.30 {'🔴已破 (判决在途第7天)' if brk else '✅未破'}")
    if q4:
        brk = q4[0] < 11.78
        print(f"   中远海特 600428 (20261216ZZ gid=2371, 12-16 Top1): 12-18 收 {q4[0]} {q4[1]:+.2f}% "
              f"(序列最大单日 +4.49%) | 软止损 11.78 {'🔴已破' if brk else '✅未破'} | 目标 12.75 "
              f"(浮盈 {(q4[0]/11.97-1)*100:+.1f}% vs 12-16 基准)")
    if q2:
        brk = q2[0] < 10.84
        print(f"   高德红外 002414 (20261204ZZ): 12-18 收 {q2[0]} {q2[1]:+.2f}% | "
              f"软止损 10.84 {'🔴持续已破 (判决在途第10天)' if brk else '✅已回上'}")
    if q8:
        brk = q8[0] < 33.57
        print(f"   学大教育 000526 (20261218ZZ gid=2426, 12-18 Top1): 12-18 收 {q8[0]} {q8[1]:+.2f}% "
              f"→ **首日未达标** (负盈利 {q8[1]:+.2f}% + 败大盘均 -0.49% + 败上证 +0.10%) | "
              f"软止损 33.57 {'🔴已破' if brk else '✅未破'} (12-17 收 34.61 基准)")
    if q9:
        brk = q9[0] < 11.29
        print(f"   浙江龙盛 600352 (20261219ZZ gid=2441 + 20261220ZZ gid=2446, 周末双组同标的, 买入基准 11.64): 12-18 收 {q9[0]} {q9[1]:+.2f}% | "
              f"软止损 11.29 {'🔴已破' if brk else '✅未破'} (距止损 {(q9[0]/11.29-1)*100:+.1f}%) | "
              f"T+1 验证窗 = 今日 12-21 实盘")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261220") or k.startswith("20261221")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261220*/20261221* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20261221.py 建组 {TODAY.replace('-', '')}ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261221.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261221 (今晨主链建, 缓存 gid=2451) 严禁触碰 / groups.json 只新增 ZZ key / "
              f"不动周末双组 20261219ZZ (gid=2441) + 20261220ZZ (gid=2446) / "
              f"交易日建组先例: 12-18 早盘 ZZ 组 (gid=2426 学大教育 000526))")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-28/12-05/12-06 周末空表 0 推荐日不建组 + 11-13/…/12-07 0 推荐交易日不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
                      "report_note": ("08:01:58 盘前版 (2026-12-21), Top10 表 10 只 (满编), 涨跌幅=昨收(12-18)口径; "
                           "交易日盘前分析, 周末双日复验后第三次独立复验, T+0 今日实盘验证窗"),
           "trading_day": True, "session": "trading_day_premarket_third_reverify",
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live["sentiment_score"], "label": live["sentiment_label"],
                           "is_ice_point": live["is_ice_point"],
                           "data_source_fallback": live["data_source_fallback"]} if live else None),
           "briefing_check": ev,
           "reverify_consistency": consistency,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "engine_caveats": [
               "周一盘前第三次复验重跑同一引擎 (deep_analysis_20261022 + 全部修正规则), 数据源冻结 12-18 末日 (K线窗未滚动), 预期与 12-19/12-20 全池评分一致",
               "OCF 摘要行全池缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, 背离仅定性层标出",
               "600352 浙江龙盛 三驾马车同向高增+扣非+39.8%加速 (gap -21.7pp 有利方向) + PB 1.16 全池最低级 — 池内最强候选",
               "000969 安泰科技 三驾马车高增 (营收+40.4% Q3+42.3%加速) 但 PE 35.59 偏高 + 本板块 0% (0/1) 薄负",
               "600660 福耀玻璃 归母 -15.0% 双降但 ROE 16.03% 优秀 + 汽车零部件 75% (42/56) 全库最强板块",
               "603978 深圳新星 前三季扭亏系上半年贡献, Q3 单季归母 -0.14亿 仍亏 + TTM 微亏 → 估值失真修正触发 (PE -390)",
               "603990 麦迪科技 Q3 营收 -35.5% + 单季归母转亏 + PE 586 全池最高失真 (PB 7.82) → 估值失真触发; 技术面 55/55 全池满分",
               "002931 锋龙股份 扣非 -0.05亿 转亏 → 累计亏损硬约束 + gap +113.6pp 巨大背离 + PB 10.98 全池最高",
               "002364 中恒电气 增收不增利 + PE 116.77 + 60日 -21% 弱势 + 换手 18.27% 全池最高",
               "601888 中国中免 减收增利 (营收 -2.6% vs 归母 +20.3%) — 收入端未反转",
               "603088 宁波精达 Q3 营收 +70.7% 加速 + 归母 +269% 真实放量, 但 RSI 80 超买 + PE 42/PB 5.32 偏高",
               "601298 青岛港 增收平利 (归母 -0.76%) + PE 13.39 低估值 + 换手 0.20% 极缩量"],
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
                              "groups_20261220_20261221_occupied": occ}}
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
