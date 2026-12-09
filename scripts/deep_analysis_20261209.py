#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-09 (周三交易日盘前 08:4x) — 报告 Top10 表共 7 只 · 铁律裁定后建 20261209ZZ
当日报告 = reports/2026-12-09-选股报告.md (2026-12-09 08:02:07 盘前版, 涨跌幅=昨收=12-08 周二收盘口径)
候选池 = 7 只 (报告「🏆 重点关注 Top 10」表):
  603608 天创股份 (Top10#1, 报告综合 69, 技术分 77, +6.74%, 软止损 18.74, MA多头MACD金叉)
  600520 三佳科技 (Top10#2+活跃榜, 报告综合 69, 技术分 77, +6.13%, 软止损 22.67, MA多头MACD金叉)
  000975 山金国际 (Top10#3+强势榜, 报告综合 68, 技术分 77, +6.57%, 软止损 25.01, MA多头MACD金叉)
  003029 吉大正元 (Top10#4+活跃榜, 报告综合 68, 技术分 77, +6.08%, 软止损 22.52, MA多头MACD金叉)
  603306 华懋科技 (Top10#5+活跃榜, 报告综合 64, 技术分 67, +6.30%, 软止损 43.03, MA多头)
  000657 中钨高新 (Top10#6+强势榜, 报告综合 63, 技术分 67, +6.98%, 软止损 36.30, MA多头)
  002625 光启技术 (Top10#7+强势榜, 报告综合 63, 技术分 67, +6.42%, 软止损 17.37, MA多头)
基准 = 12-08 周二收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612081614xx 口径):
      上证 3639.59 +1.08% · 深成 10768.18 +1.59% · 创业板 2335.84 +1.51% · 科创50 1366.16 +2.84%
      → 四均 +1.755% · 大盘平均 +1.17% (报告口径) · 涨停 108/跌停 4 · 放量普涨日 · 情绪 80 亢奋/仓位 85%
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 12-08 普涨日 7 只全部 +6.08%~+6.98% 全胜出腿+正盈利 → 胜负手在深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25); 本日修正: 603608 估值失真触发 (Q3 归母转亏) / 003029 累计亏损硬约束
在途敞口 (ZZ 腿): 002414 高德红外 (20261204ZZ gid=2206, 软止损 10.84) + 600520 三佳科技
      (20261203ZZ gid=2181, 止损 24.50) — 判决维持, 卖出腿归 daily_v24_sell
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

TODAY = "2026-12-09"
BASE_DATE = "2026-12-08"   # K 线末日 / 收盘基准 (12-08 周二, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261209.json")
RUN_ID = "01a25835-72a5-7145-960b-0ccc55f1c5a3"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-08 收盘基准 (腾讯快照 202612081614xx 冻结口径, 与报告头部互证: 上证 3639.59 +1.08% ✓)
IDX_CLOSE = {"sh000001": 1.08, "sz399001": 1.59, "sz399006": 1.51, "sh000688": 2.84}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # +1.755
SH_CLOSE = 1.08          # 上证 收 3639.59
MK_AVG_ALL = 1.17        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 80, "label": "亢奋", "position": 0.85, "zt_count": 108, "dt_count": 4,
        "trade_advice": "正常交易"}

NAMES = {"603608": "天创股份", "600520": "三佳科技", "000975": "山金国际", "003029": "吉大正元",
         "603306": "华懋科技", "000657": "中钨高新", "002625": "光启技术"}
# 巨潮行业副源 (定性口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603608": "纺织服装、服饰业 (中高端时尚女鞋 KISSCAT 品牌矩阵, 健康功能鞋/数字化供应链转型)",
    "600520": "专用设备制造业 (半导体塑料封装模具/设备 + 切割设备, 封测装备耗材)",
    "000975": "有色金属矿采选业 (金矿采选+银铅锌多金属, 山东黄金集团旗下)",
    "003029": "软件和信息技术服务业 (电子认证 CA/PKI 商用密码, 信创安全, 吉林大学背景)",
    "603306": "汽车零部件及配件制造业 (汽车安全材料: 气囊布/安全带原丝, 参股光刻胶产业链)",
    "000657": "有色金属冶炼及合金制造业 (钨全产业链: 硬质合金/刀具 + 柿竹园钨矿, 五矿旗下)",
    "002625": "超材料/智能结构 (军工战机超材料结构件主力供应商 + 民用智能结构)",
}

BUSINESS = {
    "603608": ("天创股份 —— 中高端时尚女鞋企业 (KISSCAT 珂卡芙等品牌矩阵, 原天创时尚), 主营女鞋"
               "研发设计/生产零售, 近年向健康功能鞋 (扁平足矫形/足弓支撑) 与数字化供应链转型。"
               "2026 前三季营收 7.20 亿 (-2.9%), 归母 0.16 亿 (去年同期 -0.05 亿, 扭亏), 扣非 "
               "0.14 亿 (去年同期 -0.11 亿, 扭亏) — 扭亏但体量极小 (归母率 2.2%)。ROE 1.28% 极弱, "
               "负债率 23.9% 低。上半年盈利+Q3 单季转亏 (归母 -0.12 亿, 与去年同期 -0.12 亿基本持平) "
               "→ 全年盈利靠上半年, Q3 亏损拖累。PE_TTM 228.3 (Q3 转亏 → 估值失真修正触发) / PB 6.47, "
               "市值 82 亿 — 涨幅由情绪/资金驱动, 基本面支撑弱"),
    "600520": ("三佳科技 —— 半导体塑料封装模具/设备龙头 (铜陵, 国内封测模具市占率领先) + 切割设备/"
               "耗材, 封测装备国产化小市值标的。2026 前三季营收 3.70 亿 (+56.4%), 归母 0.22 亿 "
               "(+333.7%), 扣非 0.20 亿 (+512.0%) — 三线爆发但绝对体量小 (低基数)。ROE 5.29% "
               "仍低, 负债率 52.6%。Q3 单季营收 1.43 亿 (+65.8%) / 归母 0.16 亿 (+417.1%) / "
               "扣非 0.16 亿 (+596.3%) 增速再加速。PE_TTM 152.2 / PB 8.64, 市值 37 亿小盘 — "
               "业绩爆发+小盘弹性+封测国产化叙事, 但估值/体量双弱, 12-08 换手 19.4% 爆量"),
    "000975": ("山金国际 —— 山东黄金集团旗下黄金矿业公司 (原银泰黄金), 主营金矿采选冶炼 "
               "(内蒙古/青海矿山) + 玉龙矿业银铅锌多金属。2026 前三季营收 136.2 亿 (-9.1%, 贸易"
               "收缩聚焦主业), 归母 32.01 亿 (+30.2%), 扣非 32.98 亿 (+34.9%) — 利润端高增与金价"
               "上行共振。ROE 19.2% 优秀, 负债率 26.9% 稳健。Q3 单季营收 39.66 亿 (-31.0%) / 归母 "
               "7.85 亿 (-9.1%) / 扣非 9.13 亿 (+7.7%) — 单季归母同比转降需跟踪 (上年同期基数高)。"
               "PE_TTM 19.25 / PB 4.29, 市值 650 亿 — 全池最优估值组合, 金价高位利润弹性标的"),
    "003029": ("吉大正元 —— 电子认证/商用密码龙头 (吉林大学背景), PKI 基础设施/电子签名/身份认证, "
               "信创+密码安全+数字人民币概念交集。2026 前三季营收 2.20 亿 (-5.1%), 归母 -0.71 亿 "
               "(亏损收窄 3.1%), 扣非 -0.75 亿 (亏损收窄 3.6%) — 仍亏损 (累计亏损硬约束: 净利分支 0)。"
               "ROE -6.80%, 负债率 33.6%。Q3 单季营收 0.77 亿 (+40.9%) / 归母 -0.36 亿 (亏损收窄 "
               "18.8%) — 单季收入回暖但盈利未拐。PE 负 (亏损) / PB 4.29, 市值 41 亿 — 12-08 换手 "
               "28.3% 超级爆量 + RSI 82 过热 + 60日 +33.8% — 纯情绪/概念驱动, 基本面不支持"),
    "603306": ("华懋科技 —— 汽车安全材料龙头 (安全气囊布/安全带原丝国内市占率领先, 客户延锋/奥托"
               "立夫等), 参股光刻胶产业链 (徐州博康)。2026 前三季营收 17.3 亿 (-3.3%), 归母 0.39 亿 "
               "(-77.5%), 扣非 0.19 亿 (-88.1%) — 业绩崩塌 (气囊布量价承压+光刻胶参股公司亏损拖累)。"
               "ROE 1.06% 极弱, 负债率 34.4%。Q3 单季营收 6.34 亿 (-6.1%) / 归母 0.16 亿 (-56.7%) "
               "— 未现拐点。PE_TTM 173.8 / PB 4.00, 市值 146 亿 — 60 日 -41.4% 深跌后超跌反弹 "
               "(12-08 +6.30%), 板块汽车零部件 74.4% (32/43) 全池最强, 但基本面不支持高估值"),
    "000657": ("中钨高新 —— 五矿旗下钨全产业链龙头: 硬质合金全球市占率领先 (株洲硬质合金/自贡"
               "硬质合金) + 数控刀片 (株洲钻石) + 柿竹园钨矿资源 (重组并表), 钨战略金属涨价核心"
               "标的。2026 前三季营收 237.0 亿 (+85.6%, 柿竹园并表+钨价上行), 归母 29.79 亿 "
               "(+227.9%), 扣非 29.66 亿 (+279.9%) — 全池最强基本面: 量价齐升三线爆发。ROE 24.3% "
               "全池最高, 负债率 55.5%。Q3 单季营收 73.14 亿 (+48.9%) / 归母 9.03 亿 (+148.8%) / "
               "扣非 9.14 亿 (+207.8%) 增速持续。PE_TTM 25.44 / PB 6.95, 市值 543 亿 — 钨价管制"
               "出口涨价+硬质合金量利齐升, 60 日 -37.6% 深跌后修复空间大"),
    "002625": ("光启技术 —— 超材料龙头 (军工战机超材料结构件主力供应商, 909 基地量产) + 智能结构"
               "(同时布局民用)。2026 前三季营收 13.1 亿 (-18.2%), 归母 3.19 亿 (-47.3%), 扣非 "
               "2.97 亿 (-49.7%) — 交付节奏放缓业绩大幅下滑。ROE 3.26% 弱, 负债率 17.9% 低。"
               "Q3 单季营收 1.77 亿 (-72.9%) / 归母 0.003 亿 (-99.9%, 几近归零) / 扣非 -0.08 亿 "
               "(转亏) — 单季业绩崩塌最严重。PE_TTM 96.4 / PB 3.95, 市值 386 亿 — 军工超材料叙事"
               "仍在, 但当期业绩无法支撑估值, 60 日 -36.2% 中期弱势"),
}

NEIGHBORS = {
    "603608": ["纺织服装", "家纺", "服装家纺"],
    "600520": ["机械基础件", "专用设备", "半导体设备"],
    "000975": ["有色金属", "珠宝首饰", "工业金属"],
    "003029": ["IT服务", "计算机设备", "互联网信息服务", "计算机应用"],
    "603306": ["汽车电子", "汽车服务", "胎压监测"],
    "000657": ["机床工具", "有色金属", "小金属", "工业金属"],
    "002625": ["军工", "航天航空", "新材料", "汽车电子"],
}

RISKS = {
    "603608": [
        "🔴 **Q3 单季转亏 → 估值失真修正触发**: 单季归母 -0.12 亿, PE_TTM 228 分母失真, 估值面记 0 只留 PB",
        "🔴 **盈利能力极弱**: ROE 1.28%, 归母仅 0.16 亿扭亏微量, 全年盈利依赖上半年",
        "🟡 **情绪驱动涨幅**: +6.74% 涨幅与基本面 (营收 -2.9%) 脱节, 退潮回撤风险",
        "🟢 缓释项: 扭亏为正 (去年同期双亏) / 负债率 23.9% 低 / 技术 38/55 (RSI 64.9 中性) / 服装家纺冷启动无板块拖累",
    ],
    "600520": [
        "🔴 **估值高企**: PE_TTM 152.2 / PB 8.64, 小盘 37 亿, 利润体量 0.22 亿撑不起估值",
        "🟡 **低基数高增长**: 归母 +333.7% 系上年同期 0.05 亿低基数, ROE 5.29% 仍低, 持续性待验证",
        "🟡 **爆量追高**: 12-08 换手 19.4% + 60 日区间高位, 情绪退潮波动大",
        "🟡 **在途敞口破位**: 20261203ZZ 止损 24.50 已破 (12-08 收 23.37), ZZ 腿「破位即出」判决维持",
        "🟢 缓释项: Q3 增速再加速 (+417%/+596%) / 机械基础件 85.7% (6/7) 邻近强正 / 技术 42/55 全池最高",
    ],
    "000975": [
        "🟡 **追高风险**: RSI 77.1 偏热 + pos20 95% (价贴 20 日高 26.10), 短线情绪偏满",
        "🟡 **单季归母转降**: Q3 归母 7.85 亿 (-9.1%) 同比下滑 (上年基数高), 单季动能减弱需跟踪",
        "🟡 **营收收缩**: 营收 -9.1% (贸易收缩聚焦主业), 量减价增模式",
        "🟢 缓释项: ROE 19.2% 优秀 / PE 19.25·PB 4.29 全池最优估值 / 扣非 +34.9% 稳健高增 / 金价高位利润弹性",
    ],
    "003029": [
        "🔴 **累计亏损硬约束**: 归母 -0.71 亿 / 扣非 -0.75 亿双负, 净利分支记 0",
        "🔴 **超级爆量过热**: 换手 28.3% 全池最高 + RSI 82 过热 + pos20 95% — 纯情绪驱动, 退潮风险全池最大",
        "🟡 **估值失真**: PE 负 (亏损), PB 4.29 无基本面锚",
        "🟢 缓释项: 亏损收窄 (3.1%/3.6%) + Q3 营收 +40.9% 回暖 / 软件开发 60% (3/5) 邻近偏正",
    ],
    "603306": [
        "🔴 **业绩崩塌**: 归母 -77.5% / 扣非 -88.1%, ROE 1.06%, Q3 续弱 (-56.7%) 无拐点",
        "🔴 **高估值无支撑**: PE_TTM 173.8, 业绩与估值严重背离",
        "🟡 **深跌反弹**: 60 日 -41.4%, 现价 44.36 仍低于 MA60 56.91 (中期弱势修复初期)",
        "🟢 缓释项: 汽车零部件 74.4% (32/43) 全池最强板块样本 / 气囊布主业份额稳固 / 技术 38/55",
    ],
    "000657": [
        "🟡 **PB 偏高**: PB 6.95, 估值面受压 (PE 25.4 合理但 PB 分支低分)",
        "🟡 **板块冷启动薄负**: 钨键 0% (0/1) 无统计力, 60 日 -37.6% 深跌后修复初期",
        "🟡 **并表+涨价双因**: 营收 +85.6% 含柿竹园并表因素, 剔除并表的内生增速待拆分; 钨价周期回落风险",
        "🟢 缓释项: ROE 24.3% 全池最高 + 归母 +227.9% 全池最强基本面 / RSI 54 健康 pos20 48% 中位 (非追高) / 有色金属邻近 100% (1/1)",
    ],
    "002625": [
        "🔴 **单季业绩崩塌**: Q3 归母 0.003 亿 (-99.9%) 几近归零, 扣非转亏 (-103.8%), 全池最弱单季",
        "🔴 **估值背离**: PE_TTM 96.4 vs 归母 -47.3%, 业绩无法支撑",
        "🟡 **中期弱势**: 60 日 -36.2%, 价 17.91 < MA60 21.76, 超材料叙事依赖订单恢复",
        "🟢 缓释项: 负债率 17.9% 低 / 汽车零部件 74.4% (32/43) 板块强 / 技术 38/55 中性",
    ],
}

SECTOR_VERDICT = {
    "603608": ("本键 服装家纺 冷启动无胜率记录 (胜率库 151 板块无此键); 邻近 纺织服装 0% (0/2) 薄负 / "
               "家纺 100% (1/1) 薄正 — 样本薄无统计力, 板块胜率不构成方向约束 (冷启动不加分不扣分)"),
    "600520": ("本键 机械设备 50.0% (1/2) 薄样本中性; 邻近 机械基础件 85.7% (6/7) 强正 (样本最厚) / "
               "专用设备 0% (0/1) 薄负 — 板块维度偏正, 与封测国产化主线同向"),
    "000975": ("本键 黄金 50.0% (1/2) 薄样本中性; 邻近 有色金属 100% (1/1) 正 / 珠宝首饰 100% (1/1) "
               "正 (均薄样本) — 板块胜率不构成约束, 金价上行周期方向中性偏正"),
    "003029": ("本键 软件开发 60.0% (3/5) 偏正; 邻近 IT服务 66.7% (2/3) / 计算机设备 66.7% (2/3) / "
               "互联网信息服务 100% (1/1) 偏正, 计算机应用 0% (0/1) 薄负 — 板块中性偏正, 但个股累计"
               "亏损+过热抵消板块优势"),
    "603306": ("本键 汽车零部件 74.4% (32/43) 全池最强板块样本 (胜率库整体 50.1% 显著上方, 样本 43 "
               "笔最厚) — 板块强支撑, 但个股业绩崩塌抵消板块优势 (板块 ≠ 个股)"),
    "000657": ("本键 钨 0.0% (0/1) 薄负无统计力; 邻近 有色金属 100% (1/1) / 机床工具 50.0% (1/2) "
               "中性 — 板块胜率不构成约束 (薄样本), 钨战略金属涨价主线由个股基本面驱动"),
    "002625": ("本键 汽车零部件 74.4% (32/43) 强正 — 但系误映射口径 (sina 行业分类), 个股真实主业"
               "超材料/军工, 板块胜率仅形式参考不构成约束"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261208)。"""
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
    """腾讯快照: 盘前=12-08 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    d = datetime.date(2026, 12, 9)
    legs = {"weekday": "周三" if d.weekday() == 2 else f"非周三?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-09 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-08 收盘口径。"""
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
    if ev["sh_price_claimed"] == 3639.59 and ev["sh_change_claimed"] == "+1.08%":
        ev["verdict"] = "简报上证 3639.59 +1.08% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3639.59 +1.08% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-08-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周二收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:07 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:07 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 3639.59")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周三" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3639.59 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3639.59 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+1.08/深成+1.59/创业板+1.51/科创50+2.84) | 大盘均 {MK_AVG_ALL}%")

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

    # ---- 在途敞口跟踪 (ZZ 腿: 002414 / 600520) ----
    held_codes = ["002414"]
    held_quotes = tencent_quotes(held_codes)
    p2, c2, ts2, _ = held_quotes.get("002414", (None, None, None, None))
    p5 = next((r for r in results if r["code"] == "600520"), None)
    brk2 = p2 is not None and p2 < 10.84
    print(f"\n📉 在途敞口执行观察 (ZZ 腿, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell):")
    if p2:
        print(f"   高德红外 002414 (20261204ZZ gid=2206): {BASE_DATE} 收 {p2} {c2:+.2f}% | "
              f"软止损 10.84 {'🔴已破' if brk2 else '未破'} → 开盘后以实时价执行")
    if p5:
        print(f"   三佳科技 600520 (20261203ZZ gid=2181): {BASE_DATE} 收 {p5['price']} {p5['chg_pct']:+.2f}% | "
              f"ZZ 腿止损 24.50 {'🔴已破' if p5['price'] < 24.50 else '未破'} "
              f"(报告软止损 22.67 {'未破' if not p5['stop_broken'] else '已破'}) → 开盘后以实时价执行")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261208") or k.startswith("20261209")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261208*/20261209* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261209.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261209.py (sync_zz_20261204 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期空占位组 20261209 gid={occ.get('20261209')} 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/…/12-02/12-05/12-06/12-07 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:07 盘前版, Top10 表 7 只, 涨跌幅=昨收(12-08)口径",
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
                              "groups_20261208_20261209_occupied": occ}}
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
