#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-22 (周二·交易日·盘前) — 当日报告 Top10 表 9 只 · 新池首评 · 昨日 Top1 600352 T+1 验证窗判决
当日报告 = reports/2026-12-22-选股报告.md (2026-12-22 08:01:58 盘前版, 主链 cron 生成)
基准 = 12-21 周一收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 报告涨跌幅=昨收=12-21 口径):
      上证 3624.26 +0.12% · 深成 10833.03 +1.03% · 创业板 2365.32 +1.15% · 科创50 1329.98 -1.04%
      → 四均 +0.315% · 大盘平均 +0.55% (报告口径) · 涨停 86/跌停 10 · 情绪 68 回暖/仓位 70%
候选池 = 9 只 (报告「🏆 重点关注 Top 10」表, 满编):
  603025 大豪科技 (Top10#1+潜力榜, 报告综合 65, +4.58%, 软止损 14.62)
  603730 岱美股份 (Top10#2+潜力榜, 报告综合 65, +4.45%, 软止损 10.01)
  002747 埃斯顿   (Top10#3+强势/活跃榜, 报告综合 64, +4.86%, 软止损 27.86)
  002992 宝明科技 (Top10#4+强势/活跃榜, 报告综合 64, +4.89%, 软止损 30.35)
  000837 秦川机床 (Top10#5+潜力榜, 报告综合 64, +4.51%, 软止损 10.55)
  002182 宝武镁业 (Top10#6+潜力榜, 报告综合 64, +4.49%, 软止损 10.38)
  002465 海格通信 (Top10#7+潜力榜, 报告综合 64, +4.97%, 软止损 9.21)
  002346 柘中股份 (Top10#8+潜力榜, 报告综合 64, +4.96%, 软止损 14.37)
  002313 日海智能 (Top10#9+潜力榜, 报告综合 64, +4.97%, 软止损 7.98)
铁律: 最值得购买者需基准交易日 (12-21 周一) 当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65)
      + 未破止损 + 守卫放行; 12-21 普涨日 (四均 +0.315%, 大盘均 +0.55%), 报告池 9 只全部
      +4.45%~+4.97% 红盘 — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级;
昨日 Top1 600352 浙江龙盛 T+1 验证窗 (12-21) 判决: 收 11.82 +1.55% 胜四均 0.315% + 胜上证 0.12%
      + 胜大盘均 0.55% + 正盈利 → **当日胜出+正盈利 ✅ 兑现** (20261219ZZ/20261220ZZ/20261221ZZ
      三窗同一判决窗), 12-18 买入基准 11.64 → 12-21 收 11.82 浮盈 +1.55%
在途敞口 (ZZ 腿 9 条): 600150 中国船舶 (20261215ZZ, 软止损 35.76) / 603025 大豪科技 (20261214ZZ,
      软止损 14.02, 本日池内 Top10#1 二次入选) / 002517 恺英网络 (20261211ZZ) / 601225 陕西煤业
      (20261210ZZ + 20261217ZZ 双份敞口) / 000657 中钨高新 (20261209ZZ, 12-18 破位后 12-21 回上) /
      600428 中远海特 (20261216ZZ, 目标 12.75) / 002414 高德红外 (20261204ZZ, 12-21 回上 10.84) /
      000526 学大教育 (20261218ZZ) / 600352 浙江龙盛 (20261219ZZ+20261220ZZ+20261221ZZ 三组, 12-21 T+1 胜出)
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
from deep_analysis_20261221 import parse_top10_full, tencent_quotes, sh_index_quote

TODAY = "2026-12-22"
BASE_DATE = "2026-12-21"   # K 线末日 / 收盘基准 (周一, 信息冻结点)
NEXT_TRADING_DAY = "今日 2026-12-22 (T+0 验证窗 · 亦是昨日组 20261221ZZ 的 T+2 持有日)"
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
BASE_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 今日 08:01:58 盘前版
TODAY_REPORT = BASE_REPORT   # autopilot 口径: 打印防错
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261222.json")
RUN_ID = "01a29b28-779b-71bd-b7ef-fb7133e4e29a"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-21 收盘基准 (腾讯收盘快照 + 早盘简报互证:
# 上证 3624.26 +0.12% ✓ 深成 10833.03 +1.03% ✓ 创业板 2365.32 +1.15% ✓ 科创50 1329.98 -1.04% ✓)
IDX_CLOSE = {"sh000001": 0.12, "sz399001": 1.03, "sz399006": 1.15, "sh000688": -1.04}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # +0.315
SH_CLOSE = 0.12            # 上证 收 3624.26
MK_AVG_ALL = 0.55          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 68, "label": "回暖", "position": 0.70, "zt_count": 86, "dt_count": 10,
        "trade_advice": "正常交易"}

NAMES = {"603025": "大豪科技", "603730": "岱美股份", "002747": "埃斯顿", "002992": "宝明科技",
         "000837": "秦川机床", "002182": "宝武镁业", "002465": "海格通信", "002346": "柘中股份",
         "002313": "日海智能"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603025": "工控自动化/缝制机械电控 (上海 大豪科技: 缝制设备电控系统龙头 (刺绣机/缝纫机电控)"
              "+ 智能装备 + 酒/饮料智能包装产线, 缝制机械行业景气+设备更新驱动)",
    "603730": "汽车零部件/汽车饰件 (浙江嘉兴 岱美股份: 全球汽车遮阳板龙头 (市占率全球第一)"
              "+ 头枕+顶棚+中央控制系统, 客户全球主流 OEM, 美元收入占比高汇率敏感)",
    "002747": "工业机器人/运动控制 (上海 埃斯顿: 国产工业机器人龙头 (SCARA 国产第一梯队)"
              "+ 运动控制系统 + 焊接/折弯工作站, 人形机器人概念核心标的)",
    "002992": "显示器件/LED背光+复合铜箔 (广东深圳 宝明科技: LED背光模组 (手机/车载) +"
              "锂电池复合铜箔 (PET铜箔) 新业务转型, 双主业)",
    "000837": "机床工具/工业母机 (陕西宝鸡-秦川 秦川机床: 陕西国资, 齿轮磨床龙头 + 五轴"
              "联动加工中心 + 机器人关节减速器 (RV减速器), 工业母机+机器人概念)",
    "002182": "金属新材料/镁合金 (山西-宝武 宝武镁业: 中国宝武旗下镁全产业链龙头 (原镁/"
              "镁合金/镁压铸件), 镁价周期+人形机器人轻量化概念)",
    "002465": "地面兵装/军工通信+北斗 (广东广州 海格通信: 广州国资, 军工无线通信龙头"
              "+ 北斗导航 + 航空无线电台, 军工订单恢复+AI+北斗概念)",
    "002346": "中压设备/输配电 (上海 柘中股份: 35kV及以下中压成套开关设备 + 参投产业基金"
              "(半导体/新能源股权投资), 主业输配电设备+投资收益双轮)",
    "002313": "通信传输设备/AIoT (广东珠海 日海智能: AIoT 模组与解决方案 (AI+物联网),"
              "超小市值 30亿级+高换手, AI应用概念投机属性强)",
}

BUSINESS = {
    "603025": ("大豪科技 —— 缝制设备电控龙头 (上海): 刺绣机/缝纫机电脑控制系统国内市占率第一,"
               "延伸智能装备 + 酒/饮料智能包装产线。2026 前三季营收 27.27 亿 (**+22.40%**),"
               "归母 7.72 亿 (**+28.49%**), 扣非 7.74 亿 (**+25.68%**) — 三驾马车同向高增,"
               "gap +2.81pp 干净 (归母/扣非口径一致, 无非经常损益依赖)。ROE **25.68% 全池最高**,"
               "负债率 40.02% 稳健 — PE 19.1 / PB 5.60, Q3 单季营收 +20.5% / 归母 +18.7% (2.40亿)"
               "延续双位数。12-21 换手 2.56% 量比 1.01, RSI 76 超买 + pos20 97% 突破区, 60日 +11%"
               "健康, 技术面 40/55 均线多头"),
    "603730": ("岱美股份 —— 全球汽车遮阳板龙头 (浙江嘉兴): 遮阳板全球市占率第一 + 头枕/顶棚/"
               "中央控制系统, 全球 OEM 客户 (通用/福特/大众等), 美元收入占比高。2026 前三季营收"
               "46.01 亿 (**-4.04%**), 归母 6.21 亿 (**+39.55%**), 扣非 4.99 亿 (**-16.76%**) —"
               "**归母/扣非背离 gap +56.30pp**: 归母高增主要靠非经常损益 (汇兑/理财收益等),"
               "主业扣非实际收缩 (年降+关税扰动)。ROE 12.83% 良好, 负债率 34.25% 稳健 —"
               "PE 26.5 / PB 4.58, Q3 单季营收 -2.5% / 归母 -1.5% 单季亦无增长。12-21 换手 1.61%"
               "量比 0.84 缩量, RSI 69 偏热 + pos20 92% 突破区, 技术面 48/55 均线多头"),
    "002747": ("埃斯顿 —— 国产工业机器人龙头 (上海): SCARA 机器人国产第一梯队 + 六轴机器人放量"
               "+ 运动控制系统自研, 人形机器人概念核心标的 (今日热点主线 人形机器人 +3.44%)。"
               "2026 前三季营收 36.99 亿 (**-2.96%**), 归母 1.71 亿 (2025 同期低基数, **+1984%**"
               "扭亏后放量), 扣非 1.16 亿 (+5537%), ROE 5.85% 修复初期, 负债率 70.36% 偏高 —"
               "PE 134 / PB 9.54 高估值计入未来放量预期, Q3 单季营收 **-11.2%** 收缩 + 归母 0.09亿"
               "微利。12-21 换手 7.01% 量比 0.97, RSI 45 健康 + pos20 63% 中上 + 60日 -4%, "
               "技术面 49/55 均线多头"),
    "002992": ("宝明科技 —— LED背光+复合铜箔双主业 (广东深圳): LED 背光模组 (手机/车载) 传统"
               "主业 + 锂电池复合铜箔 (PET铜箔) 转型新业务。2026 前三季营收 8.40 亿 (**-15.95%**),"
               "归母 **-0.32亿 亏损** (同比缩亏 +546%), 扣非 -0.34亿 — **累计亏损硬约束触发**, "
               "ROE -4.52% 负, 负债率 66.32% 高 — PE -365 失真 / PB 7.89 贵, Q3 单季营收 -16.3%"
               "+ 归母 -0.11亿 仍亏。12-21 换手 2.57% 量比 0.83, RSI 61 健康 + pos20 94% 突破区,"
               "技术面 53/55 均线多头 (技术强但基本面弱)"),
    "000837": ("秦川机床 —— 工业母机/齿轮磨床龙头 (陕西): 陕西国资, 齿轮磨床国内龙头 + 五轴联动"
               "加工中心 + 机器人关节减速器 (RV减速器), 工业母机+人形机器人概念。2026 前三季营收"
               "34.34 亿 (**+10.05%**), 归母 0.69 亿 (**+45.80%**), 但扣非仅 0.14 亿 (**-1198%**"
               "近盈亏线) — **gap +1243.8pp 巨大背离**: 利润高度依赖非经常项, 主业盈利能力薄弱。"
               "ROE 1.39% 弱, 负债率 43.37% — PE 149 过高 / PB 2.24, Q3 单季营收 +8.4% + 归母"
               "0.23亿 (低基数 +594%)。12-21 换手 3.96% 量比 1.23, RSI 67 偏热 + pos20 97% 突破区,"
               "技术面 48/55 均线多头"),
    "002182": ("宝武镁业 —— 镁全产业链龙头 (宝武系): 原镁/镁合金/镁压铸一体化, 人形机器人轻量化"
               "概念 (镁合金结构件)。2026 前三季营收 70.63 亿 (**+1.34%**), 归母 **-0.81亿 转亏**"
               "(**-192.83%**), 扣非 -0.97亿 — **累计亏损硬约束触发**, 镁价低迷周期底部。ROE"
               " -1.56% 负, 负债率 60.04% — PE -57 失真 / PB 2.04, Q3 单季归母 -0.63亿 亏损扩大,"
               "估值失真修正触发 (单季转亏)。12-21 换手 2.69% 量比 1.66 放量, RSI 75 超买 +"
               " pos20 93% 突破区, 技术面 38/55 (超买+突破区扣分)"),
    "002465": ("海格通信 —— 军工无线通信+北斗 (广州国资): 军工无线通信整机龙头 + 北斗导航 +"
               " 航空无线电台, 军工订单恢复周期。2026 前三季营收 31.27 亿 (**-0.97%**), 归母"
               " **-1.24亿 亏损** (-29.03%), 扣非 -2.41亿 — **累计亏损硬约束触发**, ROE -1.11%。"
               "但 **Q3 单季转盈**: 归母 **+0.57亿 单季转正** (+14.7% 营收), 扣非"
               " +0.15亿 转正 — 单季边际改善显著, 军工订单恢复信号。PE -32 (TTM 亏) / PB 2.10。"
               "12-21 换手 2.43% 量比 1.91 放量, RSI 59 健康 + pos20 98% 突破区, 技术面 53/55"),
    "002346": ("柘中股份 —— 中压成套设备+产业投资 (上海): 35kV 及以下中压成套开关设备主业 +"
               " 参投产业基金 (半导体/新能源股权)。2026 前三季营收 7.89 亿 (**+32.05%**), 归母"
               " 3.03 亿 (-13.91%), 扣非 1.18 亿 (**+58.12%**) — **gap -72.03pp 有利方向**"
               "(扣非增速远快于归母, 主业改善真实, 归母受非经常项基数拖累), Q3 单季营收"
               " **+64.11% 大幅加速** + 扣非 +0.66亿。ROE 9.98% 良好, 负债率 37.66% 稳健 —"
               " PE 17.4 / PB 2.15 全池估值面满分。但 pos20 **100% 极值** + 60日 **-21% 弱势**"
               "(V型反转), RSI 66 偏热, 技术面 42/55"),
    "002313": ("日海智能 —— AIoT 模组与解决方案 (珠海): AI+物联网 (模组/平台/方案), 超小市值"
               " 30.8亿 + 换手 10.06% 全池最高投机活跃。2026 前三季营收 22.16 亿 (**+10.42%**),"
               "归母 0.18 亿 (2025 同期 -0.54亿 → **扭亏为盈**, 增速% 负基数失真), 扣非 0.09亿"
               " 同口径扭亏, ROE 19.57% 但系净资产极薄 (bps ¥0.25, **负债率 97.45% 极高杠杆**)"
               "所致。PE -20 (TTM 亏) / **PB 33.09 全池最高极贵** — Q3 单季营收 +9.4% + 归母"
               " 0.04亿 微利。12-21 换手 10.06% 全池最高投机盘, RSI 54 健康 + pos20 85%, "
               "技术面 53/55 均线多头"),
}

RISKS = {
    "603025": [
        "🔴 **RSI 76 超买 + pos20 97% 突破区**: 短线过热, 追高易深回调 (宜低吸分批勿追高)",
        "🟡 **PB 5.60 偏高**: 估值分仅 9/15, PE 19 合理但 PB 计入较高预期",
        "🟡 **缝制机械行业周期性**: 出口占比高, 外需波动传导",
        "🟢 缓释项: 三驾马车同向高增 (营收+22.4%/归母+28.5%/扣非+25.7%, gap +2.8pp 干净) + "
        "ROE 25.68% 全池最高 + 工控自动化板块 **100.0% (6/6) 全库强正** + Q3 单季延续双位数",
    ],
    "603730": [
        "🔴 **归母/扣非背离 gap +56.30pp**: 归母 +39.55% 系非经常损益驱动, 扣非 **-16.76% 主业"
        "实际收缩** — 增长质量打折 (引擎 OCF 缺失未自动触发, 定性层明示)",
        "🟡 **营收 -4.04% 负增长 + Q3 单季营收 -2.5%**: 收入端持续收缩 (年降+关税扰动)",
        "🟡 **RSI 69 偏热 + pos20 92% 突破区 + 量比 0.84 缩量**: 突破但量能不济",
        "🟢 缓释项: ROE 12.83% 良好 / 汽车零部件板块 **75.0% (42/56) 全库样本最厚强正** / "
        "PE 26.5 / 遮阳板全球龙头地位稳固 / 负债率 34.25% 稳健",
    ],
    "002747": [
        "🔴 **PE 134 / PB 9.54 高估值**: 估值分仅 1/15, 放量预期已充分计价",
        "🟡 **归母 +1984% 系低基数扭亏放量**: 2025 同期基数极低, 增速% 失真",
        "🟡 **Q3 单季营收 -11.2% 收缩**: 单季收入端走弱",
        "🟡 **负债率 70.36% 偏高 + ROE 5.85% 修复初期**",
        "🟢 缓释项: 人形机器人今日热点主线 (+3.44%) 核心标的 / 扣非转正放量 (+5537%) / "
        "其它通用机械板块 **100.0% (4/4)** + 工控自动化 100.0% (6/6) 邻近强正 / RSI 45 健康",
    ],
    "002992": [
        "🔴 **累计亏损硬约束**: 归母 -0.32亿 / 扣非 -0.34亿 仍亏, 净利分支记 0",
        "🔴 **PE -365 失真 + PB 7.89 贵**: 估值分仅 1/15",
        "🟡 **营收 -15.95% 收缩 + Q3 单季仍亏 (-0.11亿)**: 主业收缩未反转",
        "🟡 **负债率 66.32% 高**: 复合铜箔新业务资本开支压力",
        "🟢 缓释项: 技术面 53/55 强 (均线多头+RSI 61) / 显示器件板块 57.1% (4/7) 微正 / "
        "同比大幅缩亏 (+546%) 边际改善",
    ],
    "000837": [
        "🔴 **gap +1243.8pp 巨大背离**: 归母 +45.8% vs 扣非 0.14亿 (近盈亏线), 利润高度依赖"
        "非经常项, 主业盈利能力薄弱",
        "🔴 **PE 149 过高**: 估值分仅 7/15 (PB 2.24 合理撑分)",
        "🟡 **ROE 1.39% 弱**: 盈利质量低",
        "🟡 **RSI 67 偏热 + pos20 97% 突破区**: 追高回调风险",
        "🟢 缓释项: 营收 +10.05% + Q3 单季 +8.4% 收入端正增 / 工业母机+RV减速器概念契合今日"
        "机器人主线 / 机床工具板块 50.0% (1/2) 中性薄样本",
    ],
    "002182": [
        "🔴 **累计亏损硬约束 + 转亏**: 归母 -0.81亿 (-192.8%), 扣非 -0.97亿, 镁价低迷周期底部",
        "🔴 **估值失真修正触发**: Q3 单季归母 -0.63亿 亏损扩大, PE -57 失真",
        "🟡 **RSI 75 超买**: 技术面 38/55 全池最低 (超买+突破区双重扣分)",
        "🟡 **金属新材料板块 0.0% (0/1) 薄负 + 有色金属邻近 25.0% (1/4)**: 板块维度偏负",
        "🟢 缓释项: PB 2.04 全池最低级 / 营收 +1.34% 稳 / 镁价周期回升+人形机器人轻量化期权",
    ],
    "002465": [
        "🔴 **累计亏损硬约束**: 归母 -1.24亿 / 扣非 -2.41亿 前三季仍亏, 净利分支记 0 (0/30)",
        "🟡 **营收 -0.97%**: 收入端尚未反转",
        "🟡 **PE -32 (TTM 亏) 失真**: 估值锚失效, PB 2.10 合理",
        "🟢 缓释项: **Q3 单季转盈** (归母 +0.57亿 / 扣非 +0.15亿 转正, 营收 +14.7%) 军工订单"
        "恢复信号明确 / gap -35.1pp 有利方向 / 技术面 53/55 (RSI 59 健康+放量 1.91) / "
        "地面兵装 50.0% (1/2) 中性 + 邻近 通信传输设备 100.0% (5/5)",
    ],
    "002346": [
        "🔴 **pos20 100% 极值 + 60日 -21% 弱势**: V型反转初期, 技术面 42/55, 追高回调风险大",
        "🟡 **Q3 单季归母 -0.17亿 转亏**: 单季波动大 (非经常项扰动), 归母累计 -13.9%",
        "🟡 **归母/扣非方向背离**: 归母 -13.9% vs 扣非 +58.1% (gap -72pp 有利方向但表观归母"
        "降速易引发误读)",
        "🟢 缓释项: **估值面 15/15 全池唯一满分** (PE 17.4/PB 2.15) / 扣非 +58.1% 主业真实改善"
        "+ Q3 营收 +64.1% 大幅加速 / 中压设备板块 **100.0% (2/2)** + 邻近 工控自动化 100.0% (6/6)"
        " / ROE 9.98% 良好",
    ],
    "002313": [
        "🔴 **PB 33.09 全池最高极贵 + PE -20 失真**: 估值分仅 1/15",
        "🔴 **负债率 97.45% 极高杠杆 + 净资产极薄 (bps ¥0.25)**: ROE 19.57% 系杠杆放大, 财务"
        "脆弱性高",
        "🟡 **扭亏系低基数**: 归母 0.18亿 vs 2025 同期 -0.54亿, 增速% 失真, 绝对盈利薄",
        "🟡 **超小市值 30.8亿 + 换手 10.06% 全池最高投机盘**: 流动性/波动风险",
        "🟢 缓释项: 技术面 53/55 (RSI 54 健康) / 通信传输设备板块 **100.0% (5/5)** / AI应用"
        "热点契合 / 营收 +10.4% + 扭亏为盈趋势",
    ],
}

SECTOR_VERDICT = {
    "603025": ("本键 工控自动化 100.0% (6/6) 全库强正 (样本 6 笔较厚) — 板块维度强正, 与个股"
               "三驾马车高增同向共振; 推荐板块关联度最高一档"),
    "603730": ("本键 汽车零部件 75.0% (42/56) 强正 (全库样本最厚) — 板块维度强正; 但个股扣非"
               "收缩背离主导, 板块强正被增长质量打折部分对冲"),
    "002747": ("本键 其它通用机械 100.0% (4/4) 强正; 邻近 工控自动化 100.0% (6/6) 强正 — 板块"
               "维度强正, 与人形机器人热点主线共振; 个股高估值+单季营收收缩主导"),
    "002992": ("本键 显示器件 57.1% (4/7) 微正; 邻近 元件 100% (1/1) / 被动元件 66.7% (2/3)"
               " 薄正 — 板块维度中性偏正; 个股累计亏损硬约束主导"),
    "000837": ("本键 机床工具 50.0% (1/2) 中性薄样本; 邻近 其它专用机械 50% (1/2) / 机械基础件"
               " 72.7% (8/11) 强正 — 板块维度中性; 个股扣非近零+PE 149 主导"),
    "002182": ("本键 金属新材料 0.0% (0/1) 薄负; 邻近 有色金属 25.0% (1/4) 负 / 非金属新材料 "
               "100.0% (2/2) — 板块维度分歧偏负; 个股累计亏损+转亏主导"),
    "002465": ("本键 地面兵装 50.0% (1/2) 中性薄样本; 邻近 通信传输设备 100.0% (5/5) 强正 / "
               "通信配套服务 33.3% (2/6) 偏负 — 板块维度中性; 个股累计亏损主导, Q3 单季转盈"
               "边际改善对冲"),
    "002346": ("本键 中压设备 100.0% (2/2) 强正; 邻近 工控自动化 100.0% (6/6) 强正 / 电网自动"
               "化 0.0% (0/3) 薄负 — 板块维度强正, 与估值满分+扣非高增同向; 技术面极值主导风险"),
    "002313": ("本键 通信传输设备 100.0% (5/5) 强正; 邻近 通信配套服务 33.3% (2/6) 偏负 — "
               "板块维度偏正; 个股极高杠杆+PB 33 极贵主导"),
}

SECTOR_CANDIDATES = {
    "603025": ["工控自动化", "缝制机械", "智能装备"],
    "603730": ["汽车零部件", "汽车配件"],
    "002747": ["其它通用机械", "工业机器人", "机械"],
    "002992": ["显示器件", "光学光电子", "电池"],
    "000837": ["机床工具", "工业母机"],
    "002182": ["金属新材料", "有色金属", "能源金属"],
    "002465": ["地面兵装", "军工电子", "通信传输设备"],
    "002346": ["中压设备", "电气设备", "电网自动化"],
    "002313": ["通信传输设备", "通信配套服务", "物联网"],
}

NEIGHBORS = {
    "603025": ["电网自动化", "通用机械", "机械基础件", "仪器仪表"],
    "603730": ["汽车", "机械基础件", "仪器仪表"],
    "002747": ["通用机械", "工程机械", "机床工具", "工控自动化"],
    "002992": ["元件", "被动元件", "光学元件", "电子零部件制造"],
    "000837": ["其它专用机械", "工程机械", "机械基础件", "磨具磨料"],
    "002182": ["有色金属", "金属制品", "其他稀有小金属", "非金属新材料"],
    "002465": ["通信传输设备", "通信配套服务"],
    "002346": ["电网自动化", "工控自动化", "电气设备"],
    "002313": ["通信配套服务", "互联网信息服务", "移动互联网服务"],
}


def trading_day_verify():
    """交易日副腿核验 (周二: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 22)
    legs = {"weekday": "周二" if d.weekday() == 1 else f"非周二?!({d.weekday()})",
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
            legs["cron_generated"] = any("生成 2026-12-22 动态选股报告" in l for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源读 12-21 收盘冻结数据。"""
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
          "sh_price_claimed": None, "sh_change_claimed": None, "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在 (今日无早盘简报)"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(3)
    if ev["sh_price_claimed"] == 3624.26 and ev["sh_change_claimed"] == "+0.12%":
        ev["verdict"] = "简报上证 3624.26 +0.12% = 腾讯收盘快照(12-21)真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3624.26 +0.12% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-21-深度分析-*.md)。"""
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
    loss_note = ("⚠️ **累计亏损**: 前三季扣非仍负, 净利分支记 0" if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:5x (周二盘前) | 数据基准: **{BASE_DATE} 周一收盘** (信息冻结点, 09:30 开盘前无新行情) | 目标事件: **T+0 今日实盘验证窗 (09:30 开盘后以实时价判决当日胜出+正盈利)**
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

**铁律核验 (基准 {BASE_DATE} 周一收盘: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (周二盘前新池首评, T+0 今日实盘验证窗)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周二交易日盘前, 数据基准 {BASE_DATE} 周一收盘冻结)")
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
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3624.26 | 普涨日 (深成 +1.03/创业板 +1.15)")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周二" and legs["report_today"] and \
        legs["premarket_exit"] == 0 and legs["base_report_exists"] and legs["cron_generated"]
    print(f"\n📅 交易日副腿核验: weekday={legs['weekday']} | 当日报告存在={legs['report_today']} "
          f"| premarket 非交易日退出={legs['premarket_exit']} 次 (预期 0) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} | "
          f"基准报告存在={legs['base_report_exists']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3624.26 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3624.26 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.12/深成+1.03/创业板+1.15/科创50-1.04) | 大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 (盘前只读核验) ----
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
          f"is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 (盘前读 12-21 冻结数据, 非实时): 情绪{live['sentiment_score']}"
              f"({live['sentiment_label']}) is_ice_point={live['is_ice_point']} "
              f"fallback={live['data_source_fallback']}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 09:30 前非实时建仓)")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (周二盘前新池首评: 技术50%+基本面30%+估值20%, 引擎 deep_analysis_20261022 + 全部修正规则) ===")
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
        print(f"  财务质量: 累计归母 {fin['gm_cum']/1e8:.2f}亿 ({gm_disp}) / 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf_disp}) / "
              f"营收 {fin['rev_yoy']:+.2f}% | Q3单季 归母 {(qm['q_gm'] or 0)/1e8:.2f}亿 / "
              f"扣非 {(qm['q_kf'] or 0)/1e8:.2f}亿 | {ocf_s}")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop} "
              f"(距止损 {(price/stop-1)*100:+.1f}%)")
        print(f"  板块: sina[{ind_sina}] → 库键[{stat_key or '冷启动'}] {sec_wr} | "
              f"邻近: " + " · ".join(f"{k} {v}" for k, v in neighbors.items()))

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 ----
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE} 周一收盘: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%"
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
    else:
        deep_top = results[0] if results else None
        print(f"\n🏁 0 推荐 (铁律无候选达标)")
        if deep_top:
            print(f"   深度排名 Top1 (仅排名, 非推荐): {deep_top['code']} {deep_top['name']} "
                  f"深度 {deep_top['total']} {deep_top['rating']} | 板块"
                  f"[{deep_top['sector_stat_key'] or '冷启动'}] {deep_top['sector_win_rate']}")

    # ---- 昨日 Top1 600352 T+1 验证窗判决 (12-21 实盘) ----
    prev_rec = None
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261221.json")) as f:
            prev = json.load(f)
        prev_rec = prev.get("recommend") or {}
    except Exception as e:
        prev = {"error": str(e)[:80]}
    t1 = {"prev_top1": prev_rec.get("code"), "prev_name": prev_rec.get("name"),
          "verify_date": "2026-12-21", "win": False, "detail": None}
    try:
        q352 = tencent_quotes(["600352"]).get("600352")
        if q352:
            chg21 = q352[1]; px21 = q352[0]
            t1["win"] = bool(chg21 > MK_FOUR_AVG and chg21 > SH_CLOSE and chg21 > MK_AVG_ALL and chg21 > 0)
            t1["detail"] = (f"12-21 收 {px21} {chg21:+.2f}% vs 四均 {MK_FOUR_AVG:+.3f}% / 上证 {SH_CLOSE}% / "
                            f"大盘均 {MK_AVG_ALL}% → "
                            f"{'✅当日胜出+正盈利' if t1['win'] else '❌未胜出'} | "
                            f"买入基准 11.64 (12-18) 浮盈 {(px21/11.64-1)*100:+.1f}%")
            print(f"\n🔁 昨日 Top1 {prev_rec.get('code')} {prev_rec.get('name')} T+1 验证窗 (12-21): {t1['detail']}")
    except Exception as e:
        t1["detail"] = f"验证失败: {e}"
        print(f"🔁 T+1 验证失败: {e}")

    # ---- 在途敞口跟踪 (ZZ 腿 9 条) ----
    held_codes = ["600150", "603025", "002517", "601225", "000657", "600428", "002414", "000526", "600352"]
    held_quotes = tencent_quotes(held_codes)
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9 条, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"今日 12-22 开盘后以实时价执行):")
    legs_out = {}
    for c, base, stop, note in [("600150", None, 35.76, "20261215ZZ"),
                                 ("603025", 14.45, 14.02, "20261214ZZ (本日池内二次入选)"),
                                 ("002517", 15.09, 14.64, "20261211ZZ"),
                                 ("601225", 29.20, 28.13, "20261210ZZ+20261217ZZ 双份敞口"),
                                 ("000657", None, 36.30, "20261209ZZ (12-18 破位后回上)"),
                                 ("600428", 11.97, 11.78, "20261216ZZ 目标 12.75"),
                                 ("002414", None, 10.84, "20261204ZZ (12-21 回上)"),
                                 ("000526", 34.61, 33.57, "20261218ZZ"),
                                 ("600352", 11.64, 11.29, "20261219ZZ+20261220ZZ+20261221ZZ 三组")]:
        qq = held_quotes.get(c)
        if not qq:
            continue
        px, chg = qq[0], qq[1]
        brk = px < stop
        pnl = f", 浮盈 {(px/base-1)*100:+.1f}%" if base else ""
        extra = ""
        if c == "600428":
            extra = f" | 距目标 12.75 {(px/12.75-1)*100:+.1f}%"
        if c == "600352":
            extra = f" | 12-21 T+1 验证窗: {'✅胜出+正盈利' if t1['win'] else '❌'}"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(c, c)} {c} ({note}): 12-21 收 {px} {chg:+.2f}% | "
                f"软止损 {stop} {'已破' if brk else '未破'}{(px/stop-1)*100:+.1f}%{pnl}{extra}")
        legs_out[c] = {"close": px, "chg": chg, "stop": stop, "broken": brk, "note": note}
        print(line)

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261221") or k.startswith("20261222")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261221*/20261222* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20261222.py 建组 {TODAY.replace('-', '')}ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261222.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261222 (今晨主链建, 缓存 gid={occ.get('20261222')}) 严禁触碰 / "
              f"groups.json 只新增 ZZ key / 不动 20261219ZZ (gid=2441)+20261220ZZ (gid=2446)"
              f"+20261221ZZ (gid=2456) / 交易日建组先例: 12-18/12-21 早盘 ZZ 组)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
           "report_note": ("08:01:58 盘前版 (2026-12-22), Top10 表 9 只 (满编), 涨跌幅=昨收(12-21)口径; "
                           "交易日盘前新池首评, 昨日 Top1 600352 T+1 验证窗 12-21 判决已核验"),
           "trading_day": True, "session": "trading_day_premarket_fresh_pool",
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live["sentiment_score"], "label": live["sentiment_label"],
                           "is_ice_point": live["is_ice_point"],
                           "data_source_fallback": live["data_source_fallback"]} if live else None),
           "briefing_check": ev,
           "prev_top1_t1_verify": t1,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "engine_caveats": [
               "周二盘前新池首评 (池=12-21 收盘冻结, K线窗已滚动至 12-21), 与昨日 12-18 池无复验关系",
               "OCF 摘要行全池缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, 背离仅定性层标出 (603730 gap +56.3pp / 000837 gap +1243.8pp 重点标注)",
               "累计亏损硬约束触发 2 只: 002992 宝明科技 (归母 -0.32亿) / 002182 宝武镁业 (-0.81亿) + 002465 海格通信 (-1.24亿)",
               "603730 岱美股份 归母 +39.5% 系非经常损益驱动, 扣非 -16.8% 主业收缩 — 引擎按归母口径评分 (规则一致), 定性层明示增长质量打折",
               "603025 大豪科技 三驾马车同向高增 (gap +2.8pp 干净) + ROE 25.68% 全池最高, 为池内基本面最干净候选",
               "002465 海格通信 Q3 单季转盈 (归母 +0.57亿/扣非 +0.15亿) 军工订单恢复信号, 但前三季累计仍亏",
               "002346 柘中股份 估值面 15/15 全池唯一满分 + 扣非 +58.1% 主业真实改善 + gap -72pp 有利方向, 但 pos20 100% 极值+60日 -21% 弱势",
               "002313 日海智能 负债率 97.45% 极高杠杆 + PB 33.09 极贵 + 换手 10.06% 投机盘"],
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
                              "groups_20261221_20261222_occupied": occ}}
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
