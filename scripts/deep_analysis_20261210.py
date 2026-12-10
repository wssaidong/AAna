#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-10 (周四交易日盘前 08:3x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261210ZZ
当日报告 = reports/2026-12-10-选股报告.md (2026-12-10 08:02:09 盘前版, 涨跌幅=昨收=12-09 周三收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  600619 海立股份 (Top10#1, 报告综合 65, 技术分 78, +1.76%, 软止损 15.13, MA多头MACD金叉)
  601225 陕西煤业 (Top10#2, 报告综合 65, 技术分 78, +1.68%, 软止损 28.13, MA多头MACD金叉)
  603220 中贝通信 (Top10#3+活跃榜, 报告综合 65, 技术分 78, +1.21%, 软止损 16.2, MA多头MACD金叉)
  603667 五洲新春 (Top10#4+活跃榜, 报告综合 65, 技术分 78, +1.17%, 软止损 50.24, MA多头MACD金叉)
  600111 北方稀土 (Top10#5+潜力榜, 报告综合 65, 技术分 78, +0.77%, 软止损 33.07, MA多头MACD金叉)
  600570 恒生电子 (Top10#6+潜力榜, 报告综合 65, 技术分 78, +0.68%, 软止损 22.94, MA多头MACD金叉)
  600536 中国软件 (Top10#7+潜力榜, 报告综合 65, 技术分 78, +0.52%, 软止损 29.92, MA多头MACD金叉)
  002439 启明星辰 (Top10#8+强势榜, 报告综合 64, 技术分 78, +1.46%, 软止损 14.79, MA多头MACD金叉)
  002568 百润股份 (Top10#9+活跃榜, 报告综合 64, 技术分 78, +1.09%, 软止损 18.88, MA多头MACD金叉)
  000158 常山北明 (Top10#10+活跃榜, 报告综合 64, 技术分 78, +1.00%, 软止损 24.49, MA多头MACD金叉)
基准 = 12-09 周三收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612091614xx 口径):
      上证 3635.07 -0.12% · 深成 10667.45 -0.94% · 创业板 2304.29 -1.35% · 科创50 1381.00 +1.09%
      → 四均 -0.33% · 大盘平均 -0.72% (报告口径) · 涨停 53/跌停 7 · 板块宽度塌陷日 (5/89 收涨,
      复盘报告口径) · 情绪 45 分歧/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-09 大盘回调日 (宽度塌陷), 报告池 10 只全部红盘 +0.49%~+1.76% —
      全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知引擎盲区: ①池内 10 只 OCF 摘要行全部缺失 → 增长质量修正
      (OCF<0 条件) 无法自动触发 — 603667 归母+898% vs 扣非-22.9% 巨幅背离仅定性层标出;
      ②022439 负基数扭亏 (prior -2.16亿 → +0.384亿) 增速显示 -117.8% 系分母负号 artifact,
      同 603608 9ca5864 P1 先例 (官方 +410.33% 扭亏被误读为大幅下滑), 净利分支被压低 — 定性标注不改分
在途敞口 (ZZ 腿): 002414 高德红外 (20261204ZZ gid=2206, 软止损 10.84, 12-09 收 10.55 已破 🔴) +
      000657 中钨高新 (20261209ZZ gid=2251, 软止损 36.30, 12-09 收 36.26 已破 🔴, 昨日建仓当日即破位) —
      判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell; 600520 三佳科技已于 12-09 T+1 轮动离场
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

TODAY = "2026-12-10"
BASE_DATE = "2026-12-09"   # K 线末日 / 收盘基准 (12-09 周三, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261210.json")
RUN_ID = "01a25d5b-f4a7-7b8f-b8b5-1009809d494d"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-09 收盘基准 (腾讯快照 202612091614xx 冻结口径, 与报告头部互证: 上证 3635.07 -0.12% ✓)
IDX_CLOSE = {"sh000001": -0.12, "sz399001": -0.94, "sz399006": -1.35, "sh000688": 1.09}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -0.33
SH_CLOSE = -0.12          # 上证 收 3635.07
MK_AVG_ALL = -0.72        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 45, "label": "分歧", "position": 0.50, "zt_count": 53, "dt_count": 7,
        "trade_advice": "正常交易"}

NAMES = {"600619": "海立股份", "601225": "陕西煤业", "603220": "中贝通信", "603667": "五洲新春",
         "600111": "北方稀土", "600570": "恒生电子", "600536": "中国软件", "002439": "启明星辰",
         "002568": "百润股份", "000158": "常山北明"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "600619": "电气机械和器材制造业 (空调压缩机: 家用转子压缩机全球出货领先, 车用电动压缩机切入新能源热管理, 上海电气集团旗下)",
    "601225": "煤炭开采和洗选业 (动力煤: 陕北矿区高热值低硫煤, 资源禀赋全国前列, 陕煤集团旗下, 高分红)",
    "603220": "通信服务业 (通信网络建设/维护 + 智算中心建设 EPC/液冷, 运营商客户)",
    "603667": "通用设备制造业 (轴承套圈龙头+成品轴承+汽车零部件, 人形机器人丝杠/滚珠丝杠国产化布局)",
    "600111": "稀土冶炼分离行业 (白云鄂博稀土资源, 包钢集团旗下, 稀土原料+功能材料全球龙头)",
    "600570": "软件和信息技术服务业 (金融 IT 龙头: 证券/基金核心交易系统市占率领先, LightAI + 金融)",
    "600536": "软件和信息技术服务业 (国产操作系统: 银河麒麟/中标麒麟, 中国电子 CEC 旗下信创 OS 龙头)",
    "002439": "软件和信息技术服务业 (网络安全: 安全运营/态势感知/信创安全, 中国移动集团实控)",
    "002568": "酒、饮料和精制茶制造业 (预调鸡尾酒 RIO 龙头 + 香精香料, 威士忌产能第二成长曲线)",
    "000158": "软件和信息技术服务业 (北明软件: 系统集成/华为生态鸿蒙鲲鹏核心伙伴, 石家庄国资背景)",
}

BUSINESS = {
    "600619": ("海立股份 —— 空调压缩机龙头 (上海电气集团旗下): 家用空调转子压缩机全球出货领先 "
               "(格力/美的等配套), 车用电动压缩机 (新能源车热管理) 第二成长曲线。2026 前三季营收 "
               "167.44 亿 (+1.5%), 归母 2.25 亿 (+306.6%), 扣非 2.08 亿 (+482.5%) — 扭亏后低基数修复型"
               "增长 (上年同期微量正基数), 体量尚小 (归母率 1.3%)。ROE 3.60% 弱, 负债率 66.34% 高。"
               "PE_TTM 69.35 / PB 2.68, 市值 123 亿 — 12-09 换手 7.28% 量比 0.75 缩量, +1.76% 全池最高"
               "涨幅, 业绩弹性与估值匹配度弱"),
    "601225": ("陕西煤业 —— 陕煤集团旗下动力煤龙头 (陕北矿区高热值低硫煤, 资源禀赋全国前列): 长协"
               "占比高 + 承诺 60% 分红率, 类债蓝筹。2026 前三季营收 1227.66 亿 (+4.0%), 归母 170.65 亿 "
               "(+34.2%), 扣非 155.14 亿 (+35.0%) — 量价稳健全池最强基本面组合之一。ROE 15.88% 优秀, "
               "负债率 41.38% 稳健。PE_TTM 13.31 / PB 2.63 — 全池唯一「PE+PB 双低」标的, 市值 2811.6 亿 "
               "全池最大。12-09 换手 0.42% 超低换手蓝筹, +1.68% 于宽度塌陷日 (5/89 板块收涨) 逆势上行"),
    "603220": ("中贝通信 —— 通信网络建设/维护商 (运营商客户), 智算中心建设 EPC/液冷概念标的。"
               "2026 前三季营收 22.48 亿 (-3.0%), 归母 0.179 亿 (-79.0%), 扣非 0.079 亿 (-90.4%) — "
               "业绩崩塌, 主业几乎无利润。ROE 0.47% 极弱, 负债率 68.41% 高。PE_TTM 630.7 失真 / "
               "PB 2.35, 市值 89.6 亿 — 智算中心叙事驱动, 基本面完全不支持估值"),
    "603667": ("五洲新春 —— 轴承套圈龙头 + 成品轴承 + 汽车零部件 (浙江新昌), 人形机器人丝杠/滚珠丝杠"
               "国产化布局 (特斯拉 Optimus 产业链预期)。2026 前三季营收 22.5 亿 (-15.4%), 归母 9.829 亿 "
               "(+898.0%), 扣非 0.704 亿 (-22.9%) — ⚠️ 归母/扣非巨幅背离: 归母大增系非经常性损益 "
               "(约 9.1 亿, 预计资产处置/搬迁补偿类), 主业扣非实际下滑。ROE 20.04% 表观高但扣非口径失真, "
               "负债率 28.18% 低。PE_TTM 20.34 / PB 4.05, 市值 198.4 亿 — 机器人丝杠叙事 + 非经常性"
               "利润美化报表, 增长质量修正条件 (OCF<0) 因摘要表 OCF 行缺失未自动触发, 定性层标出"),
    "600111": ("北方稀土 —— 全球稀土龙头 (包钢集团旗下, 白云鄂博稀土资源): 稀土原料 (氧化物/盐类)"
               "全球市占率领先, 稀土功能材料 (永磁/储氢/发光) 延伸, 稀土价格上行周期 + 配额增长弹性。"
               "2026 前三季营收 413.33 亿 (+36.4%), 归母 36.46 亿 (+136.6%), 扣非 36.56 亿 (+168.3%) — "
               "量价齐升强增长且归母扣非同向 (干净)。ROE 13.11% 良好, 负债率 33.13% 稳健。PE_TTM 28.29 / "
               "PB 4.43, 市值 1232.4 亿 — 12-09 换手 1.01% 量比 0.54 缩量温和上行, +0.77%"),
    "600570": ("恒生电子 —— 金融 IT 绝对龙头 (证券/基金核心交易系统市占率领先, 客户覆盖全金融机构), "
               "LightAI/光子实验室 AI+金融布局。2026 前三季营收 32.92 亿 (-5.7%), 归母 5.757 亿 (+26.5%), "
               "扣非 4.954 亿 (+70.2%) — 营收下滑但利润高增 (费用管控 + 高毛利产品占比提升), 营收与利润"
               "背离需跟踪。ROE 5.70% 中低, 负债率 29.01% 低。PE_TTM 33.18 / PB 4.44, 市值 448.6 亿 — "
               "金融 IT 龙头地位 + AI 叙事, 估值合理区间"),
    "600536": ("中国软件 —— 中国电子 (CEC) 旗下信创 OS 龙头 (麒麟软件: 银河麒麟/中标麒麟操作系统), "
               "国产操作系统核心标的。2026 前三季营收 26.86 亿 (-16.0%), 归母 -0.338 亿 (亏损, 同比 -67.5%), "
               "扣非 -0.484 亿 (亏损) — 累计亏损 (硬约束: 净利分支记 0)。ROE -0.95%, 负债率 41.42%。"
               "PE_TTM 999.32 失真 / PB 8.08, 市值 260.3 亿 — 信创订单节奏依赖政策, 当期业绩与估值完全"
               "脱节"),
    "002439": ("启明星辰 —— 网络安全龙头 (中国移动集团实控): 安全运营/态势感知/信创安全, 移动入主后"
               "政企渠道协同。2026 前三季营收 17.37 亿 (+12.2%), 归母 0.384 亿 (去年同期 -2.16 亿, "
               "扭亏为盈), 扣非 0.57 亿 (扭亏) — 双扭亏但体量小, 负基数扭亏被引擎增速显示为 -117.8% "
               "(分母负号 artifact, 同 603608 9ca5864 P1 先例), 定性层标注。ROE 0.35% 弱, 负债率 14.72% "
               "全池最低。PE_TTM -58.06 (TTM 仍亏, 2025 全年大亏拖累) / PB 1.70 全池最低, 市值 111.1 亿 — "
               "扭亏拐点 + 最低 PB 安全垫"),
    "002568": ("百润股份 —— 预调鸡尾酒龙头 (RIO 锐澳市占率领先) + 香精香料第二主业, 威士忌产能落地 "
               "(邛崃) 打开第二成长曲线。2026 前三季营收 25.03 亿 (+10.3%), 归母 6.616 亿 (+20.4%), "
               "扣非 6.328 亿 (+22.4%) — 干净双位数增长, 归母扣非同向同幅无修正触发。ROE 12.78% 良好, "
               "负债率 41.58%。PE_TTM 27.02 / PB 3.93, 市值 147.7 亿 — 12-09 量比 1.41 温和放量, "
               "全池基本面干净度最高的消费标的"),
    "000158": ("常山北明 —— 北明软件 (系统集成/华为生态: 鸿蒙/鲲鹏/昇腾核心伙伴) + 常山纺织 (老主业), "
               "石家庄国资背景, 华为概念核心情绪股。2026 前三季营收 53.07 亿 (+3.6%), 归母 -1.547 亿 "
               "(亏损), 扣非 -1.671 亿 (亏损) — 累计亏损 (硬约束: 净利分支记 0)。ROE -2.97%, 负债率 "
               "65.85% 高。PE_TTM 1185 失真 / PB 7.76, 市值 401.6 亿 — 12-09 换手 19.29% 全池最高"
               "超级爆量, 纯情绪/华为概念驱动, 基本面不支持"),
}

NEIGHBORS = {
    "600619": ["小家电"],
    "601225": ["公用事业"],
    "603220": ["计算机设备"],
    "603667": ["汽车零部件", "专用设备"],
    "600111": ["有色金属"],
    "600570": ["计算机设备", "IT服务"],
    "600536": ["软件开发", "计算机设备"],
    "002439": ["软件开发", "计算机设备"],
    "002568": ["白酒"],
    "000158": ["软件开发", "计算机设备"],
}

RISKS = {
    "600619": [
        "🟡 **扭亏低基数型增长**: 归母 +306.6% 系上年同期微量正基数放大, 归母率仅 1.3%, 持续性待验证",
        "🔴 **盈利能力弱**: ROE 3.60% + 负债率 66.34% 高杠杆, PE 69.35 估值与业绩弹性不匹配",
        "🟡 **缩量上涨**: 12-09 量比 0.75 缩量, +1.76% 全池最高涨幅但动能质量一般",
        "🟢 缓释项: 扣非双正扭亏 / PB 2.68 合理 / 家电零部件 100% (2/2) + 邻近小家电 100% (8/8) 板块强正",
    ],
    "601225": [
        "🟡 **煤价周期回落风险**: 动力煤价格若下行, 业绩弹性直接受压 (量价模式)",
        "🟡 **板块胜率薄负**: 煤炭开采 42.9% (3/7) 低于库整体 49.3%, 邻近公用事业 0% (0/1) 薄负",
        "🟡 **超低换手弹性弱**: 换手 0.42% 全池最低, 巨盘蓝筹 (2811 亿) 短线弹性有限, 涨幅兑现依赖行业 β",
        "🟢 缓释项: PE 13.31·PB 2.63 全池唯一双低估值 / ROE 15.88% + 归母 +34.2%/扣非 +35.0% 双高增 / 60% 分红率类债",
    ],
    "603220": [
        "🔴 **业绩崩塌**: 归母 -79.0% / 扣非 -90.4%, ROE 0.47%, 主业几乎无利润",
        "🔴 **估值完全失真**: PE_TTM 630.7, 负债率 68.41% 高杠杆",
        "🟡 **叙事与基本面脱节**: 智算中心 EPC 概念驱动, 订单兑现节奏未知",
        "🟢 缓释项: PB 2.35 低 / 邻近计算机设备 66.7% (2/3) 偏正 / 通信配套服务 50% (2/4) 中性",
    ],
    "603667": [
        "🔴 **归母/扣非巨幅背离 (增长质量陷阱)**: 归母 +898% vs 扣非 -22.9%, 约 9.1 亿利润系非经常性"
        "损益 (资产处置/搬迁补偿类), 主业实际下滑; 增长质量修正 (OCF<0 条件) 因摘要表 OCF 行缺失未自动"
        "触发 — 定性层标出, 引擎净利分支 +898% 满分系表观分",
        "🟡 **机器人叙事兑现待验证**: 丝杠/滚珠丝杠国产化尚处送样验证期, 订单未放量",
        "🟡 **PB 4.05 偏高**: 主业扣非口径下真实估值远高于表观 PE 20.34",
        "🟢 缓释项: 机械基础件 85.7% (6/7) 全池最强板块样本 / 负债率 28.18% 低 / 技术面强趋势",
    ],
    "600111": [
        "🟡 **稀土价格波动风险**: 2021 周期顶回落教训, 价格回落直接压利润",
        "🟡 **缩量温和上行**: 12-09 量比 0.54 缩量, 动能一般, +0.77% 全池涨幅偏低",
        "🟡 **PB 4.43 中高**: 估值面 PB 分支受压",
        "🟢 缓释项: 归母 +136.6%/扣非 +168.3% 强增长且干净 / ROE 13.11% / 稀土 100% (1/1) + 有色金属 100% (1/1) / 配额制+出口管制涨价逻辑",
    ],
    "600570": [
        "🟡 **营收利润背离**: 营收 -5.7% 下滑 (金融 IT 预算收缩), 利润高增靠费用管控非收入扩张, 持续性存疑",
        "🟡 **ROE 5.70% 中低**: 资产盈利能力一般",
        "🟢 缓释项: 归母 +26.5%/扣非 +70.2% / PE 33.18 合理 / 软件开发 60% (3/5) 偏正 / 金融 IT 龙头 + AI 叙事",
    ],
    "600536": [
        "🔴 **累计亏损硬约束**: 归母 -0.338 亿 / 扣非 -0.484 亿双负, 净利分支记 0",
        "🔴 **营收大幅下滑**: -16.0% 全池最大跌幅之一, 信创订单节奏依赖政策",
        "🔴 **估值失真**: PE 999 / PB 8.08, 业绩与估值完全脱节",
        "🟢 缓释项: 麒麟 OS 国产化叙事 / 邻近软件开发 60% (3/5)·计算机设备 66.7% (2/3) 偏正",
    ],
    "002439": [
        "🟡 **引擎负基数 artifact (已知 P1)**: 扭亏 (prior -2.16 亿 → +0.384 亿) 被增速显示 -117.8% "
        "压低净利分支, 同 603608 9ca5864 先例 — 实际基本面方向为改善, 引擎分数系统性偏低",
        "🟡 **扭亏体量小 + TTM 仍亏**: 归母 0.384 亿体量小, PE_TTM -58 (2025 全年大亏拖累), 扭亏持续性待验证",
        "🟢 缓释项: 营收 +12.2% 正增长 / 归母扣非双扭亏 / PB 1.70 全池最低安全垫 / 负债率 14.72% 全池最低 / 软件开发 60% (3/5)",
    ],
    "002568": [
        "🟡 **消费场景依赖**: 预调酒消费依赖餐饮/夜场恢复节奏, 需求端波动风险",
        "🟡 **板块冷启动**: 食品饮料键无胜率记录, 板块维度仅邻近白酒 100% (5/5) 支撑",
        "🟢 缓释项: 归母 +20.4%/扣非 +22.4% 干净增长同向 / ROE 12.78% / PE 27.02 合理 / 量比 1.41 温和放量",
    ],
    "000158": [
        "🔴 **累计亏损硬约束**: 归母 -1.547 亿 / 扣非 -1.671 亿双负, 净利分支记 0",
        "🔴 **超级爆量过热**: 换手 19.29% 全池最高, 纯情绪/华为概念驱动, 退潮回撤风险全池最大",
        "🔴 **估值失真**: PE 1185 / PB 7.76, 负债率 65.85% 高",
        "🟢 缓释项: 华为生态核心伙伴地位 / 邻近软件开发 60% (3/5) 偏正",
    ],
}

SECTOR_VERDICT = {
    "600619": ("本键 家电零部件 100.0% (2/2) 全正 (样本薄); 邻近 小家电 100.0% (8/8) 样本最厚全正 — "
               "板块维度强正, 与空调压缩机主业景气同向"),
    "601225": ("本键 煤炭开采 42.9% (3/7) 薄负 (库整体 49.3% 下方, 样本 7 笔); 邻近 公用事业 0% (0/1) "
               "薄负 — 板块维度偏负, 但个股基本面 (ROE 15.9%/归母 +34.2%/PE 13.3) 全池最强组合, 薄样本"
               "不构成硬约束 (板块胜率是回测参考非方向裁决)"),
    "603220": ("本键 通信配套服务 50.0% (2/4) 中性; 邻近 计算机设备 66.7% (2/3) 偏正 — 板块中性, "
               "个股业绩崩塌主导, 板块不构成支撑"),
    "603667": ("本键 机械基础件 85.7% (6/7) 全池最强板块样本 (库整体显著上方); 邻近 汽车零部件 75.0% "
               "(33/44) 强正 / 专用设备 0% (0/1) 薄负 — 板块维度强正, 但个股增长质量背离 (扣非 -22.9%) "
               "抵消板块优势 (板块 ≠ 个股)"),
    "600111": ("本键 稀土 100.0% (1/1) 薄正 (冷启动首笔); 邻近 有色金属 100.0% (1/1) 薄正 — 样本薄"
               "无统计力, 方向中性偏正, 稀土涨价主线由个股基本面驱动"),
    "600570": ("本键 软件开发 60.0% (3/5) 偏正; 邻近 计算机设备 66.7% (2/3) 偏正 / IT服务 50.0% (2/4) "
               "中性 — 板块中性偏正, 金融 IT 板块与个股 AI 叙事同向"),
    "600536": ("本键 IT服务 50.0% (2/4) 中性; 邻近 软件开发 60% (3/5) / 计算机设备 66.7% (2/3) 偏正 — "
               "板块中性偏正, 但个股累计亏损 + 营收 -16% 主导"),
    "002439": ("本键 软件开发 60.0% (3/5) 偏正; 邻近 计算机设备 66.7% (2/3) 偏正 — 板块偏正; 引擎负基数"
               "artifact 压低个股分数属已知 P1 (9ca5864 先例), 板块维度实际偏正"),
    "002568": ("本键 食品饮料 冷启动无胜率记录 (胜率库 155 板块无此键); 邻近 白酒 100.0% (5/5) 样本较厚"
               "强正 — 板块维度偏正 (邻近), 本键冷启动不加分不扣分"),
    "000158": ("本键 IT服务 50.0% (2/4) 中性; 邻近 软件开发 60% (3/5) 偏正 — 板块中性, 个股亏损 + "
               "换手 19.3% 爆量过热主导"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261209)。"""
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
    """腾讯快照: 盘前=12-09 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    d = datetime.date(2026, 12, 10)
    legs = {"weekday": "周四" if d.weekday() == 3 else f"非周四?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-10 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-09 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3635.07 and ev["sh_change_claimed"] == "-0.12%":
        ev["verdict"] = "简报上证 3635.07 -0.12% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3635.07 -0.12% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-09-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:3x | 数据基准: **{BASE_DATE} 周三收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:09 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:09 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3635.07 | 板块宽度塌陷日 (5/89 收涨)")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周四" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3635.07 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3635.07 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.12/深成-0.94/创业板-1.35/科创50+1.09) | 大盘均 {MK_AVG_ALL}%")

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
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp, 归母口径有效); "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 增速需跟踪"
                               if qm["gap"] is not None and qm["q_gm_yoy"] is not None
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

    # ---- 在途敞口跟踪 (ZZ 腿: 002414 / 000657) ----
    held_codes = ["002414", "000657"]
    held_quotes = tencent_quotes(held_codes)
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    p7, c7, ts7, _ = held_quotes.get("000657", (None, None, None, None))
    brk2 = p2 is not None and p2 < 10.84
    brk7 = p7 is not None and p7 < 36.30
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴已破' if brk2 else '未破'} → 开盘后以实时价执行")
    if p7:
        print(f"   中钨高新 000657 (20261209ZZ gid=2251): {BASE_DATE} 收 {p7} {c7:+.2f}% | "
              f"软止损 36.30 {'🔴已破' if brk7 else '未破'} (昨日建仓当日 -3.10% 即破位) → 开盘后以实时价执行")
    print(f"   三佳科技 600520 (20261203ZZ): 已于 {BASE_DATE} T+1 轮动离场 (12-08 买 23.39 → 12-09 卖 23.05, "
          f"-¥34), 不再在途")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261209") or k.startswith("20261210")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261209*/20261210* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261210.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261210.py (sync_zz_20261209 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261210 gid={occ.get('20261210')} 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:09 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-09)口径",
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
               "池内 10 只 OCF 摘要行全部缺失 → 增长质量修正 (OCF<0 条件) 无法自动触发, "
               "603667 归母+898% vs 扣非-22.9% 巨幅背离仅定性层标出",
               "002439 负基数扭亏 (prior -2.16亿 → +0.384亿) 增速显示 -117.8% 系分母负号 artifact "
               "(同 603608 9ca5864 P1 先例), 净利分支被压低 — 定性标注不改分"],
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
                              "groups_20261209_20261210_occupied": occ}}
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
