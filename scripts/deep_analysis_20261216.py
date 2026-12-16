#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-16 (周三交易日盘前 08:4x) — 报告 Top10 表共 10 只 · 铁律裁定后建 20261216ZZ
当日报告 = reports/2026-12-16-选股报告.md (2026-12-16 08:02:01 盘前版, 涨跌幅=昨收=12-15 周二收盘口径)
候选池 = 10 只 (报告「🏆 重点关注 Top 10」表, 本日满编 10 行):
  603626 科森科技 (Top10#1+强势榜, 报告综合 65, 技术分 78, +1.72%, 软止损 29.88, MA多头MACD金叉)
  603112 华翔股份 (Top10#2+活跃榜, 报告综合 65, 技术分 78, +1.56%, 软止损 22.70, MA多头MACD金叉)
  600201 生物股份 (Top10#3+活跃榜, 报告综合 65, 技术分 78, +1.94%, 软止损 12.75, MA多头MACD金叉)
  600710 苏美达   (Top10#4+活跃榜, 报告综合 65, 技术分 78, +1.89%, 软止损 12.04, MA多头MACD金叉)
  605068 明新旭腾 (Top10#5+潜力榜, 报告综合 65, 技术分 78, +1.75%, 软止损 18.59, MA多头MACD金叉)
  603298 杭叉集团 (Top10#6+潜力榜, 报告综合 65, 技术分 78, +1.68%, 软止损 23.45, MA多头MACD金叉)
  600428 中远海特 (Top10#7+潜力榜, 报告综合 65, 技术分 78, +1.68%, 软止损 11.78, MA多头MACD金叉)
  603396 金辰股份 (Top10#8+潜力榜, 报告综合 65, 技术分 78, +1.66%, 软止损 25.59, MA多头MACD金叉)
  002603 以岭药业 (Top10#9+强势榜, 报告综合 64, 技术分 78, +1.63%, 软止损 15.74, MA多头MACD金叉)
  002139 拓邦股份 (Top10#10+活跃榜, 报告综合 64, 技术分 78, +1.93%, 软止损 9.74, MA多头MACD金叉)
基准 = 12-15 周二收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612151614xx 口径):
      上证 3627.56 -0.14% · 深成 10771.87 +0.21% · 创业板 2329.16 +0.28% · 科创50 1343.80 +0.80%
      → 四均 +0.288% · 大盘平均 +0.04% (报告口径) · 涨停 40/跌停 31 · 情绪 48 分歧/仓位 50%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-15 分歧日 (上证 -0.14% 微跌, 大盘均 +0.04%), 报告池 10 只全部红盘
      +1.56%~+1.94% — 全池胜出腿+正盈利腿通过 → 胜负手全在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日已知要点: ①池内 OCF 摘要行缺失 → 增长质量修正 (OCF<0 条件)
      无法自动触发 — 背离仅定性层标出; ②603626 科森科技 扣非累计 -2.58 亿 / 605068 明新旭腾
      归母 -0.57 亿 → 累计亏损硬约束触发; ③603626 Q3 单季归母转亏 → 估值失真修正触发 (PE 记 0,
      PB 8.26>5 估值分近 0); ④600428 中远海特三驾马车 +36.3%/+96.9%/+91.4% 全池最强,
      Q3 单季 +147.1% 加速; ⑤603112 华翔 RSI 92 全池最高超买 / 换手 8.31% 全池最高,
      603626 60日 +54% 大涨后高位, 605068 量比 2.68 全池最高放量
在途敞口 (ZZ 腿): 600150 中国船舶 (20261215ZZ gid=2346 昨日 Top1, 12-15 盘中买入, 软止损 35.76)
      + 603025 大豪科技 (20261214ZZ, 软止损 14.02, 12-14 收 14.15 距止损仅 0.9% ⚠️)
      + 002517 恺英网络 (20261211ZZ, 软止损 14.64) + 601225 陕西煤业 (20261210ZZ, 软止损 28.13)
      + 000657 中钨高新 (20261209ZZ, 软止损 36.30, 12-14 已破 🔴)
      + 002414 高德红外 (20261204ZZ, 软止损 10.84, 12-14 已破连续第 4 日 🔴)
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

TODAY = "2026-12-16"
BASE_DATE = "2026-12-15"   # K 线末日 / 收盘基准 (12-15 周二, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261216.json")
RUN_ID = "01a27c42-11c3-74c7-afe8-d934a2516360"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-15 收盘基准 (腾讯快照 202612151614xx 冻结口径, 与报告头部/早盘简报互证:
# 上证 3627.56 -0.14% ✓ 深成 10771.87 +0.21% ✓ 创业板 2329.16 +0.28% ✓ 科创50 1343.80 +0.80% ✓)
IDX_CLOSE = {"sh000001": -0.14, "sz399001": 0.21, "sz399006": 0.28, "sh000688": 0.80}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # +0.288
SH_CLOSE = -0.14           # 上证 收 3627.56
MK_AVG_ALL = 0.04          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 48, "label": "分歧", "position": 0.50, "zt_count": 40, "dt_count": 31,
        "trade_advice": "正常交易"}

NAMES = {"603626": "科森科技", "603112": "华翔股份", "600201": "生物股份", "600710": "苏美达",
         "605068": "明新旭腾", "603298": "杭叉集团", "600428": "中远海特", "603396": "金辰股份",
         "002603": "以岭药业", "002139": "拓邦股份"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603626": "金属制品/消费电子精密结构件 (昆山: 手机/笔电精密金属结构件+医疗器械手术器械"
              "零组件, 折叠屏铰链MIM件+苹果链概念, 2026 消费电子复苏但公司主业收缩)",
    "603112": "家电零部件/精密铸件 (山西临汾 华翔集团: 汽车零部件铸件+家电精密件+工程机械铸件,"
              " 3D打印铸造产业化, 白电供应链)",
    "600201": "动物保健/兽用疫苗 (金宇生物 内蒙古: 口蹄疫灭活疫苗市场龙头, 猪用疫苗后周期"
              "放量+非瘟疫苗研发管线)",
    "600710": "贸易/供应链集成服务 (国机集团旗下江苏苏美达: 供应链+大消费+船舶制造三大板块,"
              " 苏美达船舶新造船+劳务输出, 央企混改标杆)",
    "605068": "汽车零部件/内饰材料 (浙江嘉兴: 中高档真皮座椅面料龙头, 客户一汽大众/上汽大众"
              "/比亚迪, 燃油车客户占比高承压)",
    "603298": "工程机械/叉车 (浙江杭州: 叉车国内市占率前二, 智能物流解决方案+国际化+锂电化,"
              " 逆周期稳健龙头)",
    "600428": "航运/特种船运输 (中远海运特运 广州: 多用途船/纸浆船/半潜船/汽车船/重吊船全球"
              "特种干散运输龙头, 纸浆+风电设备+汽车出口运输高景气)",
    "603396": "光伏设备 (辽宁营口: 光伏组件封装设备层压机龙头, HJT/0BB 电池组件设备延伸,"
              " 光伏周期底部设备需求萎缩)",
    "002603": "中药/创新中药 (河北石家庄: 连花清瘟/通心络/参松养心/芪苈强心, 络病理论体系,"
              " 创新中药研发管线+中药集采适应期)",
    "002139": "电子零部件/智能控制器 (深圳: 家电/电动工具/锂电智能控制器龙头, 机器人关节+"
              "AI硬件第二曲线, 增收不增利)",
}

BUSINESS = {
    "603626": ("科森科技 —— 精密金属结构件 (消费电子+医疗器械双线, 昆山): 手机/笔电精密结构件+"
               "折叠屏铰链 MIM 件+手术器械零组件。2026 前三季营收 17.43 亿 (-28.90%), 归母 1.82 亿"
               " (扭亏, 去年同期 -1.15 亿), 扣非 -2.58 亿 (收窄 44.0%) — 🔴 累计亏损硬约束触发 "
               "(扣非仍负, 归母扭亏靠非经常损益), Q3 单季归母转亏 -0.89 亿 → 估值失真修正触发"
               " (PE -317 记 0)。ROE 8.81%, 负债率 53.51% — 12-15 换手 5.82% 量比 0.81 缩量上涨, "
               "60 日 +54% 大涨后高位, PB 8.26 全池最高"),
    "603112": ("华翔股份 —— 精密铸件龙头 (山西临汾 华翔集团): 汽车零部件铸件+家电精密件+工程"
               "机械铸件+3D 打印铸造产业化。2026 前三季营收 32.42 亿 (+8.70%), 归母 3.34 亿 "
               "(-17.60%), 扣非 2.79 亿 (-24.10%) — 双降, Q3 单季归母 -36.9% 扣非 -43.0% 单季"
               "明显恶化。ROE 7.36%, 负债率 41.41%。PE_TTM 25.97 / PB 2.85 — 12-15 换手 8.31% "
               "全池最高 + RSI 92 全池最高超买 + 60 日 +49%, 短线过热最显著"),
    "600201": ("生物股份 —— 兽用疫苗龙头 (金宇生物, 内蒙古): 口蹄疫灭活疫苗市场龙头, 猪周期后"
               "周期疫苗放量+非瘟疫苗研发管线。2026 前三季营收 12.50 亿 (+19.90%), 归母 2.26 亿 "
               "(+40.10%), 扣非 2.11 亿 (+83.80%) — 三驾马车同向高增且扣非更快 (gap -43.8pp "
               "有利方向), Q3 单季归母 +20.7% 扣非 +46.9% 延续。ROE 4.29% 偏低 (盈利基数薄), "
               "负债率 18.57% 全池最低 — PE_TTM 87.74 全池次高 / PB 2.74, 12-15 换手 1.43% "
               "量比 1.29 温和"),
    "600710": ("苏美达 —— 供应链集成服务央企 (国机集团旗下江苏苏美达): 供应链贸易+大消费+船舶"
               "制造三大板块, 苏美达船舶新造船业务受益新造船周期。2026 前三季营收 1037.01 亿 "
               "(+17.30%), 归母 11.70 亿 (+5.20%), 扣非 10.84 亿 (+4.10%) — 营收双位数+利润"
               "温和, Q3 单季 +3.1%/+1.3% 无加速。ROE 13.19%, 负债率 72.49% (贸易资金密集特性) "
               "— PE_TTM 11.48 全池次低 / PB 1.87, 12-15 换手 0.76% 量比 0.87, RSI 82 超买 + "
               "pos20 96% 全池最高"),
    "605068": ("明新旭腾 —— 汽车内饰真皮龙头 (浙江嘉兴): 中高档真皮座椅面料, 客户一汽大众/"
               "上汽大众/比亚迪, 燃油车客户占比高承压, 新能源客户拓展中。2026 前三季营收 9.94 亿 "
               "(-4.80%), 归母 -0.57 亿 (亏损收窄 44.0%), 扣非 -0.73 亿 (收窄 37.6%) — 🔴 累计"
               "亏损硬约束触发 (净利分支记 0), Q3 单季营收 -20.6% 归母 -0.09 亿 继续亏。ROE "
               "-3.79% 负, PE_TTM -1208 失真 / PB 2.07 — 12-15 换手 4.96% 量比 2.68 全池最高"
               "放量"),
    "603298": ("杭叉集团 —— 叉车龙头 (浙江杭州): 叉车国内市占率前二, 智能物流解决方案+国际化"
               "+锂电化。2026 前三季营收 151.24 亿 (+8.20%), 归母 17.90 亿 (+2.10%), 扣非 17.80 亿 "
               "(+3.80%) — 累计稳健但 Q3 单季归母 -9.8% 扣非 -6.6% 单季下滑。ROE 14.06%, 负债率 "
               "38.56% — PE_TTM 14.21 低 / PB 2.54, 12-15 换手 0.51% 全池最低 (量能极度萎缩), "
               "RSI 76 超买 + pos20 89%"),
    "600428": ("中远海特 —— 特种船运输龙头 (中远海运特运, 广州): 多用途船/纸浆船/半潜船/汽车船/"
               "重吊船全球特种干散运输龙头, 纸浆进口+风电设备出口+汽车出口运输三线高景气。2026 "
               "前三季营收 226.35 亿 (+36.30%), 归母 26.17 亿 (+96.90%), 扣非 25.65 亿 (+91.40%) "
               "— 三驾马车全池最强爆发且同向, Q3 单季营收 +40.3% 归母 +147.1% 扣非 +142.8% "
               "加速。ROE 14.43%, 负债率 54.86% (航运船舶资产特性) — PE_TTM 10.86 全池最低 / "
               "PB 1.84, 12-15 换手 1.04% 量比 0.96 温和, 60 日 +7% 健康不透支"),
    "603396": ("金辰股份 —— 光伏组件设备 (辽宁营口): 组件封装层压机龙头, HJT/0BB 电池组件设备"
               "延伸。2026 前三季营收 15.85 亿 (-19.10%), 归母 0.46 亿 (-9.30%), 扣非 0.27 亿 "
               "(-42.70%) — 🔴 增长质量背离 (gap +33.4pp: 归母靠非经常损益, 扣非大幅下滑), "
               "Q3 单季扣非 -66.4% 大幅恶化。ROE 1.75% 全池最低, 负债率 39.88% — PE_TTM 71.4 高 / "
               "PB 1.39 全池最低 (净资产附近), 12-15 换手 4.56% 量比 0.92, RSI 62 全池最健康"),
    "002603": ("以岭药业 —— 中药创新药龙头 (连花清瘟/络病理论+通心络/参松养心/芪苈强心, 河北"
               "石家庄): 创新中药研发管线+中药集采适应期。2026 前三季营收 59.68 亿 (+1.70%), "
               "归母 10.96 亿 (+9.50%), 扣非 10.60 亿 (+9.70%) — 干净稳健微增 (gap -0.2pp 无"
               "背离), Q3 单季归母 3.39 亿 (+2.0%) 延续。ROE 9.74%, 负债率 20.57% 最低之一。"
               "PE_TTM 19.62 / PB 2.41 — 12-15 换手 2.71% 量比 2.04 放量 (流感季需求)"),
    "002139": ("拓邦股份 —— 智能控制器龙头 (深圳): 家电/电动工具/锂电智能控制器, 机器人关节+"
               "AI 硬件第二曲线。2026 前三季营收 90.75 亿 (+10.80%), 归母 1.98 亿 (-52.90%), "
               "扣非 1.78 亿 (-55.10%) — 🔴 增收不增利严重 (营收双位数 vs 利润腰斩), Q3 单季归母 "
               "-23.2% 扣非 -22.5% 延续恶化。ROE 2.81%, 负债率 55.52% — PE_TTM 87.97 全池最高 "
               "/ PB 1.78, 12-15 换手 2.06% 量比 1.47"),
}

NEIGHBORS = {
    "603626": [],
    "603112": ["小家电", "工程机械"],
    "600201": ["化学制药", "医疗服务"],
    "600710": ["物流", "船舶制造"],
    "605068": ["纺织服装"],
    "603298": ["通用机械", "物流"],
    "600428": ["船舶制造", "物流"],
    "603396": ["专用设备", "电气设备"],
    "002603": ["化学制药", "医疗服务"],
    "002139": ["家电零部件", "小家电"],
}

RISKS = {
    "603626": [
        "🔴 **累计亏损硬约束**: 扣非前三季 -2.58 亿 仍负 (归母扭亏靠非经常损益), 净利分支记 0",
        "🔴 **估值失真修正**: Q3 单季归母转亏 -0.89 亿 → PE 记 0, PB 8.26>5 → 估值分近 0",
        "🔴 **营收 -28.9% 大幅萎缩**: Q3 单季 -27.2%, 消费电子结构件主业收缩",
        "🟡 **60日 +54% 大涨后高位**: RSI 72 偏热 + 量比 0.81 缩量, 追高风险全池最大之一",
        "🟢 缓释项: 归母扭亏 +1.82 亿 / 扣非亏损收窄 44% / 板块 金属制品 100% (1/1) 薄正 / "
        "折叠屏铰链题材",
    ],
    "603112": [
        "🔴 **RSI 92 全池最高超买**: pos20 95% + 60日 +49%, 短线回撤风险全池最大",
        "🔴 **双降且单季加速恶化**: 归母 -17.6%/扣非 -24.1%, Q3 单季 -36.9%/-43.0%",
        "🟡 **换手 8.31% 全池最高**: 情绪放量筹码松动, PE 25.97 与双降基本面背离",
        "🟢 缓释项: 营收 +8.7% 增长 / 家电零部件 100% (3/3) + 邻近 小家电 100% (8/8) 板块双强正 / "
        "3D 打印铸造第二曲线",
    ],
    "600201": [
        "🟡 **PE 87.74 全池次高**: 疫苗股高估值, 兑现依赖业绩增速持续",
        "🟡 **ROE 4.29% 偏低**: 盈利基数薄 (前三季归母 2.26 亿), RSI 75 超买 + pos20 95% 偏热",
        "🟡 **板块 动物保健 0% (0/1) 薄负**: 板块维度无支撑",
        "🟢 缓释项: 三驾马车 +19.9%/+40.1%/+83.8% 高增且扣非更快 (有利方向) / Q3 单季 +20.7%"
        "/+46.9% 延续 / 负债率 18.57% 全池最低 / 猪周期后周期疫苗放量逻辑",
    ],
    "600710": [
        "🟡 **利润增速温和**: 归母 +5.2%/扣非 +4.1%, Q3 单季 +3.1%/+1.3% 无加速, 贸易模式利薄",
        "🟡 **RSI 82 超买 + pos20 96% 全池最高**: 突破区短线偏热",
        "🟡 **负债率 72.49% 高**: 供应链资金密集特性",
        "🟢 缓释项: 营收 +17.3% 双位数 / PE 11.48 全池次低 + ROE 13.19% / 央企 (国机集团) 背景 / "
        "邻近 船舶制造 100% (3/3) 强正 (苏美达船舶受益新造船周期) + 物流 62.5% (5/8)",
    ],
    "605068": [
        "🔴 **累计亏损硬约束**: 归母 -0.57 亿 / 扣非 -0.73 亿, 净利分支记 0",
        "🔴 **ROE -3.79% 负**: 亏损状态, PE -1208 失真",
        "🟡 **营收 -4.8% 萎缩 + Q3 单季 -20.6%**: 真皮内饰需求收缩, 燃油车客户占比高",
        "🟡 **量比 2.68 全池最高放量**: 异动特征, 情绪主导",
        "🟢 缓释项: 亏损收窄 44%/37.6% / 汽车零部件板块 77.4% (41/53) 全库样本最厚强正 / "
        "新能源客户拓展",
    ],
    "603298": [
        "🟡 **Q3 单季利润下滑**: 归母 -9.8%/扣非 -6.6%, 增长动能减弱",
        "🟡 **换手 0.51% 全池最低**: 量能极度萎缩, 短线爆发力弱, RSI 76 超买 + pos20 89% 偏热",
        "🟢 缓释项: 累计 +8.2%/+2.1%/+3.8% 稳健 / PE 14.21 低 + ROE 14.06% / 叉车龙头地位 / "
        "邻近 物流 62.5% (5/8) 偏正 (智能物流同源)",
    ],
    "600428": [
        "🟡 **航运周期波动**: 运价高位回落风险, 特种船运力交付节奏",
        "🟡 **RSI 73 偏热 + pos20 90%**: 突破区短线偏热 (但 60日 +7% 温和不透支)",
        "🟡 **航运板块 50% (1/2) 中性薄样本**: 板块胜率记录少",
        "🟢 缓释项: 三驾马车 +36.3%/+96.9%/+91.4% 全池最强 + Q3 单季 +147.1% 加速 / PE 10.86 "
        "全池最低 / ROE 14.43% / 邻近 船舶制造 100% (3/3) 造船周期同源共振 / 纸浆船+汽车船+风电"
        "运输需求高景气",
    ],
    "603396": [
        "🔴 **增长质量背离**: 归母 -9.3% vs 扣非 -42.7% (gap +33.4pp), 利润靠非经常损益",
        "🔴 **Q3 单季扣非 -66.4% 大幅恶化**: 光伏设备需求萎缩",
        "🟡 **营收 -19.1% 大幅萎缩 + ROE 1.75% 全池最低**: PE 71.4 高",
        "🟡 **板块 光伏设备 0% (0/1) 薄负**: 板块维度无支撑",
        "🟢 缓释项: PB 1.39 全池最低 (净资产附近) / RSI 62 全池最健康 / HJT/0BB 新设备期权",
    ],
    "002603": [
        "🟡 **增长温和**: 营收 +1.7% 微增, Q3 单季 +2.0% 无加速, 中药集采压价常态化",
        "🟡 **中药板块 50% (2/4) 中性无方向**: 连花清瘟基数依赖, 流感季弹性与集采降价并存",
        "🟢 缓释项: 归母/扣非干净 +9.5%/+9.7% (gap -0.2pp 无背离) / ROE 9.74% / PE 19.62 合理 / "
        "负债率 20.57% 最低之一 / 量比 2.04 放量 / 邻近 化学制药 100% (2/2) + 医疗服务 80% (4/5)",
    ],
    "002139": [
        "🔴 **增收不增利**: 营收 +10.8% vs 归母 -52.9%/扣非 -55.1% 大幅双降 (利润腰斩)",
        "🟡 **Q3 单季延续恶化**: 归母 -23.2%/扣非 -22.5%",
        "🟡 **PE 87.97 全池最高**: 与盈利下行背离, 板块 电子零部件制造 42.9% (3/7) 偏负",
        "🟢 缓释项: 营收 +10.8% 双位数 / PB 1.78 合理 / 邻近 家电零部件 100% (3/3) + 小家电 "
        "100% (8/8) / 机器人+AI 硬件第二曲线",
    ],
}

SECTOR_VERDICT = {
    "603626": ("本键 金属制品 100.0% (1/1) 薄正 (样本极薄); 无有效邻近键 — 板块维度中性偏正但"
               "参考有限; 个股扣非累计亏损+估值失真+大涨后高位主导"),
    "603112": ("本键 家电零部件 100.0% (3/3) 强正 (库整体 51.0% 上方 +49pp); 邻近 小家电 100.0% "
               "(8/8) 强正 — 板块维度双强正, 但个股双降+RSI 92 超买主导 (板块 ≠ 个股)"),
    "600201": ("本键 动物保健 0.0% (0/1) 薄负 (样本极薄); 邻近 化学制药 100% (2/2) / 医疗服务 "
               "80% (4/5) — 板块维度分歧, 参考有限; 个股高增基本面 vs 高估值并存主导"),
    "600710": ("本键 贸易 冷启动无胜率记录 — 板块维度中性不加分不扣分; 邻近 物流 62.5% (5/8) "
               "弱正 / 船舶制造 100% (3/3) 强正 (苏美达船舶新造船业务同源受益) — 板块维度中性偏正"),
    "605068": ("本键 汽车零部件 77.4% (41/53) 全库样本最厚强正 (库整体 51.0% 上方 +26pp) — 板块"
               "维度强正, 但个股累计亏损硬约束主导 (板块 ≠ 个股); 邻近 纺织服装 0% (0/2) 薄负"),
    "603298": ("本键 工程机械 50.0% (1/2) 中性薄样本; 邻近 物流 62.5% (5/8) 弱正 / 通用机械 "
               "0% (0/2) 薄负 — 板块维度中性; 个股稳健基本面与单季下滑并存"),
    "600428": ("本键 航运 50.0% (1/2) 中性薄样本; 邻近 船舶制造 100.0% (3/3) 强正 (造船周期与"
               "运价同源共振) / 物流 62.5% (5/8) 弱正 — 板块维度中性偏正, 与三驾马车基本面同向"),
    "603396": ("本键 光伏设备 0.0% (0/1) 薄负; 邻近 专用设备 0% (0/2) / 电气设备 0% (0/1) — "
               "板块维度偏负, 与个股盈利下行同向叠加"),
    "002603": ("本键 中药 50.0% (2/4) 中性无方向; 邻近 化学制药 100% (2/2) / 医疗服务 80% "
               "(4/5) — 板块维度中性偏正, 与个股干净微增基本面不冲突"),
    "002139": ("本键 电子零部件制造 42.9% (3/7) 偏负 (库整体 51.0% 下方 -8pp); 邻近 家电零部件 "
               "100% (3/3) / 小家电 100% (8/8) 强正 — 板块维度分歧; 个股增收不增利主导"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261215)。"""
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
    """腾讯快照: 盘前=12-15 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周三: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 16)
    legs = {"weekday": "周三" if d.weekday() == 2 else f"非周三?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-16 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (eastmoney_pool) = 12-15 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3627.56 and ev["sh_change_claimed"] == "-0.14%":
        ev["verdict"] = "简报上证 3627.56 -0.14% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3627.56 -0.14% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-15-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周二收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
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
    print(f"AAna 深度分析 — {TODAY} (周三交易日盘前, 数据基准 {BASE_DATE} 周二收盘冻结)")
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
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3627.56 | 热点: 数据获取中")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周三" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3627.56 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3627.56 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.14/深成+0.21/创业板+0.28/科创50+0.80) | 大盘均 {MK_AVG_ALL}%")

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
              f"{c6:+.2f}% | 软止损 35.76 {'🔴已破' if brk6 else '✅未破'} (12-14 收 36.87 参考, "
              f"{(p6/36.87-1)*100:+.1f}%)")
    if p0:
        print(f"   大豪科技 603025 (20261214ZZ gid=2316): {BASE_DATE} 收 {p0} {c0:+.2f}% | "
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
              f"软止损 10.84 {'🔴已破' if brk2 else '✅已回上'} → 开盘后以实时价执行")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261215") or k.startswith("20261216")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261215*/20261216* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261216.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261216.py (sync_zz_20261215 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261216 gid={occ.get('20261216')} (今晨主链建, 暂空) 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:01 盘前版, Top10 表 10 只 (满编), 涨跌幅=昨收(12-15)口径",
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
               "603626 科森科技 扣非累计 -2.58亿 / 605068 明新旭腾 归母 -0.57亿 → 累计亏损硬约束触发",
               "603626 科森科技 Q3 单季归母转亏 → 估值失真修正触发 (PE 记 0, PB 8.26>5 估值分近 0)",
               "600201 生物股份 gap -43.8pp / 600428 中远海特 gap +5.6pp 前者系有利方向 (扣非更快)",
               "603112 华翔 RSI 92 全池最高超买 / 换手 8.31% 全池最高; 603626 60日 +54% 大涨后高位",
               "603396 金辰 gap +33.4pp 背离 (归母靠非经常损益 扣非 -42.7%) — OCF 缺失仅定性层标出"],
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
                              "groups_20261215_20261216_occupied": occ}}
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
