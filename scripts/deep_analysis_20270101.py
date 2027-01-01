#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2027-01-01 (周五·元旦休市日·盘前链 fail-open 照跑) — 当日报告 Top10 表 9 只 · 全部 +3.99%~+4.79% 红盘
当日报告 = reports/2027-01-01-选股报告.md (2027-01-01 08:03:36, 主链 cron 生成; is_trading_day 对 2027
      fail-open (节假日表只维护到 2026) → 元旦休市日照跑, 记录系统盲点)
基准 = 2026-12-31 周四收盘 (信息冻结点; 报告涨跌幅=昨收=12-31 口径):
      上证 3610.97 +0.76% · 深成 +1.68% · 创业板 +1.45% · 科创50 +1.69% → 四均 +1.395%
      · 大盘平均 +1.19% · 涨停 77/跌停 16 · 情绪 70 回暖/仓位 70% (正常交易)
候选池 = Top10 表 9 只: 603712 七一二(#1, 止损12.9) / 600776 东方通信(#2, 12.51)
      / 600756 浪潮软件(#3, 12.82) / 600483 福能股份(#4, 11.57) / 603829 洛凯股份(#5, 14.33)
      / 002104 恒宝股份(#6, 11.88) / 002657 中科金财(#7, 15.39) / 000032 深桑达Ａ(#8, 11.63)
      / 002777 久远银海(#9, 12.31)
      强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 (口径同 12-29~12-31 先例)
深度结论 (引擎实测): 600483 福能股份 Top1 — 池内唯一「技术满分+估值满分+正盈利+无硬约束」四项齐备:
      技术 55/55 (均线多头/RSI 60/pos20 84%/60日 +7%/量比 1.60) + 估值 15/15 全池唯一满分
      (PE 12.47 / PB 1.19 全池最低) + 前三季营收 102.25亿 +1.89% 归母 16.91亿 池内唯一大额正盈利
      gap -0.68pp 干净 + 火电 66.7% (2/3) 中正; 风险: 归母 -14.99% 利润双降 + 火电键样本薄
铁律合格 2 只: 600483 福能股份 (买入) / 600776 东方通信 (增持, 技术 55/55 + 通信传输设备 71.4%
      (5/7) 全池最强板块腿; 短板: gap +20.15pp 增速背离 + PE 63.4 高估值)
昨日 Top1 601857 中国石油 (12-31 晨链 82.6 买入, 20261231ZZ gid=2586) → T+0 验证窗 = 12-31 实盘,
      今日以 12-31 收盘判决: 12-30 基准 13.02 → 12-31 收 12.95 -0.54% → ❌未胜出+负盈利 (强市背离,
      未破软止损 12.63) — 深度链 T+0 纪录 2 连败 (12-30 603997 ❌ / 12-31 601857 ❌)
在途敞口 ZZ 腿 11 条: 601857 (20261231ZZ 新腿, -0.54% 未破止损) + 600150/603025/002517/601225
      /000657(破位多日)/600428(止盈断层)/002414(破位多日)/000526/600352三组 + 603730 岱美二次破位
交易日历: 元旦休市 01-01~01-03 (akshare sina 交易日历实测: 01-01 非交易日), 下一交易日 = 2027-01-04
      (修正 12-31 链记录的"01-05"笔误)
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import data_sources as ds
from deep_analysis_20261022 import kline, tech_score, val_score, rating_of
from deep_analysis_20261203 import fin_extract, quality_metrics, fund_score_with, yoy_disp
from deep_analysis_20261221 import parse_top10_full, tencent_quotes, sh_index_quote

TODAY = "2027-01-01"
BASE_DATE = "2026-12-31"   # K 线末日 / 收盘基准 (周四, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
BASE_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
TODAY_REPORT = BASE_REPORT   # autopilot 要求打印报告名防错
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20270101.json")
RUN_ID = "01a2cea8-1fe6-7321-b044-83595c051021"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-31 收盘基准 (腾讯冻结快照 ts 202612311614xx + 今日报告头部互证一致)
IDX_CLOSE = {"sh000001": 0.76, "sz399001": 1.68, "sz399006": 1.45, "sh000688": 1.69}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # +1.395
SH_CLOSE = 0.76            # 上证 收 3610.97
MK_AVG_ALL = 1.19          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 70, "label": "回暖", "position": 0.70, "zt_count": 77, "dt_count": 16,
        "trade_advice": "正常交易"}
SH_CLAIM = 3610.97
SH_CLAIM_PCT = "+0.76%"
NEXT_TRADING_DAY = "2027-01-04"

NAMES = {"603712": "七一二", "600776": "东方通信", "600756": "浪潮软件", "600483": "福能股份",
         "603829": "洛凯股份", "002104": "恒宝股份", "002657": "中科金财", "000032": "深桑达Ａ",
         "002777": "久远银海", "601857": "中国石油", "603997": "继峰股份",
         "600150": "中国船舶", "603025": "大豪科技", "002517": "恺英网络", "601225": "陕西煤业",
         "000657": "中钨高新", "600428": "中远海特", "002414": "高德红外", "000526": "学大教育",
         "600352": "浙江龙盛", "603730": "岱美股份"}

CNINFO_IND = {
    "603712": "通信设备/无线通信终端 (天津: 军用+民用无线通信设备与铁路调度通信, 专网通信)",
    "600776": "通信设备/专网通信+金融电子 (杭州: 移动通信/专网通信设备与自助金融设备, 中国电科系)",
    "600756": "IT服务/行业应用软件 (济南: 电子政务/烟草信息化, 山东国资浪潮集团旗下)",
    "600483": "电力/综合能源运营 (福州: 福建省属能源龙头, 风电+火电+气电, 清洁能源转型)",
    "603829": "电力设备/中低压电器零部件 (常州: 配电电器/断路器关键部件, 电网产业链)",
    "002104": "计算机/智能卡与金融科技 (江苏丹阳: 金融IC卡/数币硬件钱包/物联网, 老牌卡类龙头)",
    "002657": "IT服务/金融科技 (北京: 智能银行/数据中心服务, 中科院系背景)",
    "000032": "计算机/高科技产业服务 (深圳: 中国电子CEC旗下, 洁净室工程+中国电子云)",
    "002777": "IT服务/医保智慧民生IT (成都: 医保信息系统龙头, 中物院背景)",
}

BUSINESS = {
    "603712": ("七一二 —— 无线通信设备 (天津): 军用+民用无线通信终端与铁路调度通信, 专网通信。"
               "2026 前三季营收 12.53 亿 (+5.06%), 归母 -1.40亿 (亏损收窄 31.9%, 仍连亏), 扣非 "
               "-1.76亿 (收窄 23.1%) — 累计亏损硬约束触发。ROE -3.74% 负, 负债率 53.99% 中等 — "
               "PE 失真 / PB 2.74 (估值 7/15)。RSI 70 偏热 + pos20 67% 中上 + 60日 +18% 健康 + "
               "量比 0.75 缩量, 技术 37/55 — 上涨动能在收窄"),
    "600776": ("东方通信 —— 专网通信+金融电子 (杭州, 中国电科系): 移动通信/专网通信设备与自助金融设备。"
               "2026 前三季营收 18.84亿 (+15.80% 高增), 归母 2.62亿 (-28.13%), 扣非 0.20亿 (-48.29% "
               "腰斩) — 增收不增利 + 归母/扣非增速背离 gap +20.15pp (≥15pp 阈值): 表观归母靠非经常"
               "损益支撑, 主业盈利大幅下滑。ROE 6.59% 一般, 负债率 18.09% 低 — PE 63.4 高 / PB 4.08 "
               "(估值 6/15)。RSI 64 健康 + pos20 80% 突破区 + 60日 +6% 健康 + 量比 1.11, 技术 "
               "55/55 全池并列满分"),
    "600756": ("浪潮软件 —— 行业应用软件 (济南, 山东国资浪潮集团旗下): 电子政务/烟草信息化/智慧城市。"
               "2026 前三季营收 7.44亿 (+2.33%), 归母 -2.00亿 (亏损微幅收窄 5.5%, 仍亏), 扣非 -2.00亿 "
               "(收窄 4.9%) — 累计亏损硬约束触发。ROE -9.40% 负, 负债率 45.27% — PE 失真 / "
               "PB 2.18 (估值修正后 7/15)。RSI 60 健康 + pos20 98% 突破区顶部 + 60日 -2% 回调 + "
               "量比 1.75 放量, 技术 53/55 — 价格贴近 20 日箱顶, 突破失败即回落风险"),
    "600483": ("福能股份 —— 综合能源运营 (福州, 福建省属能源龙头): 风电+火电+气电, 清洁能源装机转型。"
               "2026 前三季营收 102.25亿 (+1.89%), 归母 16.91亿 (-14.99%), 扣非 16.64亿 (-14.31%) — "
               "池内唯一大额正盈利, gap -0.68pp 干净 (归母扣非同步)。ROE 6.04% 一般, 负债率 39.50% "
               "稳健 — 估值 15/15 全池唯一满分 (PE 12.47 / PB 1.19 全池最低)。RSI 60 健康 + pos20 "
               "84% 突破区 + 60日 +7% 健康 + 量比 1.60 放量, 技术 55/55 全池并列满分 — 池内唯一"
               "「技术满分+估值满分+正盈利+无硬约束」四项齐备"),
    "603829": ("洛凯股份 —— 中低压电器零部件 (常州): 配电电器/断路器关键部件, 电网产业链。2026 前三季"
               "营收 16.77亿 (+0.10% 持平), 归母 0.34亿 (-51.84% 腰斩), 扣非 0.34亿 (-50.88%) — "
               "利润腰斩。ROE 2.30% 弱, 负债率 51.01% — PE 64.46 高 / PB 1.84 (估值 9/15)。RSI 82 "
               "全池最超买 + pos20 93% + 60日 -4% 回调 + 量比 1.11, 技术 38/55 — 短线超买+利润腰斩"
               "双重约束"),
    "002104": ("恒宝股份 —— 智能卡/金融科技 (江苏丹阳): 金融IC卡/数币硬件钱包/物联网。2026 前三季营收 "
               "4.35亿 (-29.18% 全池收缩最重), 归母 -0.72亿 由盈转亏 (同比 -292%), 扣非 -0.90亿 "
               "(由盈转亏 -549%) — 累计亏损硬约束触发 + 估值失真修正触发 (PE 记 0 只留 PB)。ROE -3.50% 负, "
               "负债率 11.55% 低 — PE 失真 / PB 4.23 (估值修正后 4/15)。RSI 57 健康 + pos20 75% 中上 "
               "+ 60日 +23% 偏热 + 量比 1.05, 技术 44/55"),
    "002657": ("中科金财 —— 金融科技 (北京, 中科院系): 智能银行/数据中心服务。2026 前三季营收 5.02亿 "
               "(+11.00%), 归母 -2.16亿 (亏损扩大 93.3%), 扣非 -2.23亿 (扩大 100.6%) — 累计亏损硬"
               "约束触发。ROE -14.15% 全池最弱, 负债率 "
               "32.45% — PE 失真 / PB 3.52 (估值 4/15)。RSI 52 健康 + pos20 72% 中上 + 60日 +11% "
               "健康 + 量比 1.39, 技术 51/55"),
    "000032": ("深桑达Ａ —— 高科技产业服务 (深圳, 中国电子CEC旗下): 洁净室工程/系统工程+中国电子云。"
               "2026 前三季营收 386.08亿 (+16.93% 高增), 归母 -2.70亿 (亏损收窄 9.6%), 扣非 -4.73亿 "
               "(亏损扩大 4.5%) — 累计亏损硬约束触发 (工程主业增收不增利)。ROE -3.78% 负, 负债率 82.81% "
               "全池最高 — PE 失真 / PB 2.04 (估值 7/15)。RSI 59 健康 + pos20 83% 突破区 + 60日 -7% "
               "回调 + 量比 1.09, 技术 53/55"),
    "002777": ("久远银海 —— 医保智慧民生IT (成都, 中物院背景): 医保信息系统龙头+数字政务。2026 前三季"
               "营收 6.30亿 (-8.26%), 归母 0.35亿 (-18.63%), 扣非 0.26亿 (-18.08%) — 池内唯二正盈利"
               "之一, 但营收收缩+利润下滑双弱。ROE 2.07% 弱, 负债率 30.53% 稳健 — PE 75.19 高 / "
               "PB 3.08 (估值 6/15)。RSI 65 健康 + pos20 84% 突破区 + 60日 +2% 平淡 + 量比 2.50 "
               "全池最大放量, 技术 53/55"),
}

NEIGHBORS = {
    "603712": ["通信传输设备", "软件开发"],
    "600776": ["终端设备", "IT服务"],
    "600756": ["软件开发", "计算机设备"],
    "600483": ["火电", "电力"],
    "603829": ["电网自动化", "电力"],
    "002104": ["通信传输设备", "软件开发"],
    "002657": ["软件开发", "计算机设备"],
    "000032": ["IT服务", "软件开发"],
    "002777": ["软件开发", "计算机设备"],
}

# 昨日腿表 (12-31 晨链口径延续, 今日以 12-31 收盘核验; 卖出腿归 daily_v24_sell)
HOLDING_LEGS = [
    ("600150", None, 35.76, "20261215ZZ (12-25 贴线后回离)"),
    ("603025", 14.45, 14.02, "20261214ZZ"),
    ("002517", 15.09, 14.64, "20261211ZZ"),
    ("601225", 29.20, 28.13, "20261210ZZ+20261217ZZ 双份敞口"),
    ("000657", None, 36.30, "20261209ZZ (破位多日, 口径=晨链+1)"),
    ("600428", 11.97, 11.78, "20261216ZZ (止盈断层, 目标 12.75)"),
    ("002414", None, 10.84, "20261204ZZ (破位多日, 口径=晨链+1)"),
    ("000526", 34.61, 33.57, "20261218ZZ"),
    ("600352", 11.64, 11.29, "20261219+20261220+20261221ZZ 三组"),
    ("603730", 10.32, 10.01, "20261222ZZ 站岗 Top1 (二次破位)"),
    ("601857", 13.02, 12.63, "20261231ZZ 新腿 (12-31 晨链 Top1, 跨年持仓)"),
]


def holiday_verify():
    """休市日副腿核验 (周五元旦: akshare sina 交易日历实测非交易日 + 报告存在 + cron fail-open 照跑)。"""
    d = datetime.date(2027, 1, 1)
    legs = {"weekday": "周五" if d.weekday() == 4 else f"非周五?!({d.weekday()})",
            "holiday": "元旦 (akshare sina 交易日历 08:3x 实测: 2027-01-01 非交易日)",
            "next_trading_day": NEXT_TRADING_DAY,
            "report_today": os.path.isfile(os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")),
            "base_report_exists": os.path.isfile(BASE_REPORT),
            "premarket_ran": None, "cron_generated": None, "bare_date_group_gid": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_ran"] = any("08:30 盘前简报生成" in l for l in lines)
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_generated"] = any("生成 2027-01-01 动态选股报告" in l for l in f)
    except Exception:
        pass
    try:
        with open(GROUPS_FILE) as f:
            legs["bare_date_group_gid"] = json.load(f).get("20270101", {}).get("gid")
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。休市日 live 源读 12-31 收盘冻结数据。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
        live["cross_check"] = (live.get("sentiment_score") == SNAP["score"] and
                               live.get("sentiment_label") == SNAP["label"])
    except Exception as e:
        print(f"  live 情绪源异常(休市日): {e}")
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
    if ev["sh_price_claimed"] == SH_CLAIM and ev["sh_change_claimed"] == SH_CLAIM_PCT:
        ev["verdict"] = (f"简报上证 {SH_CLAIM} {SH_CLAIM_PCT} = 腾讯冻结快照(12-31)真值, 无代码碰撞异常")
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 {SH_CLAIM} {SH_CLAIM_PCT} → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def build_risks(rec):
    """运行时生成风险行 (数据取自 fin/qm/tstat/板块胜率, 口径同 12-31 手写版)。"""
    code = rec["code"]; fin = rec["fin"]; qm = rec["quality"]; t = rec["tech_stat"]
    rsi = t.get("rsi14"); pos = t.get("pos20"); d60 = t.get("chg_60d")
    r, hard = [], []
    if qm.get("loss_cum"):
        hard.append(f"累计亏损硬约束: 归母 {fin['gm_cum']/1e8:.2f}亿 ({yoy_disp(fin['gm_cum'], fin['gm_prior_cum'])}), "
                    f"扣非 {fin['kf_cum']/1e8:.2f}亿 ({yoy_disp(fin['kf_cum'], fin['kf_prior_cum'])})")
    elif (fin.get("gm_yoy") or 0) < 0:
        hard.append(f"利润双降: 归母 {fin.get('gm_yoy'):+.2f}% / 扣非 {fin.get('kf_yoy'):+.2f}%")
    if qm.get("gap") is not None and abs(qm["gap"]) >= 15 and qm["gap"] > 0:
        hard.append(f"归母/扣非增速背离 gap {qm['gap']:+.2f}pp (≥15pp): 扣非 {fin.get('kf_yoy'):+.2f}% "
                    "主业盈利大幅下滑, 表观归母靠非经常损益")
    if (fin.get("rev_yoy") or 0) < -20:
        hard.append(f"营收收缩最重 {fin.get('rev_yoy'):+.2f}%")
    if qm.get("distorted"):
        hard.append("估值失真修正触发 (单季归母转亏, PE 记 0 只留 PB)")
    for h in hard:
        r.append("🔴 " + h)
    if rsi is not None and rsi >= 75:
        r.append(f"🟡 RSI {rsi:.0f} 全池最超买 + pos20 {pos:.0f}%: 追高深回调风险大")
    elif rsi is not None and rsi >= 68:
        r.append(f"🟡 RSI {rsi:.0f} 偏热: 短线回调风险")
    if pos is not None and pos >= 95:
        d60_s = f"{d60:+.0f}%" if d60 is not None else "n/a"
        r.append(f"🟡 pos20 {pos:.0f}% 突破区顶部 + 60日 {d60_s}: 价格贴箱顶, 突破失败即回落")
    if (rec.get("pe_ttm") or 0) > 60:
        r.append(f"🟡 PE {rec['pe_ttm']:.1f} 高估值 + PB {rec.get('pb')}: 估值 {rec['val_score']}/15")
    if (fin.get("debt_ratio") or 0) >= 70:
        r.append(f"🟡 负债率 {fin.get('debt_ratio'):.2f}% 全池最高 + 工程主业垫资属性")
    rel = []
    if (rec.get("pb") or 9) <= 3:
        rel.append(f"PB {rec['pb']:.2f} 合理")
    if d60 is not None and 0 <= d60 <= 25:
        rel.append(f"60日 {d60:+.0f}% 健康")
    if (fin.get("rev_yoy") or -9) > 0:
        rev_yoy = fin.get("rev_yoy")
        rel.append(f"营收 {rev_yoy:+.2f}% 正增")
    if (fin.get("debt_ratio") or 99) < 55:
        rel.append(f"负债 {fin.get('debt_ratio'):.2f}% 稳健")
    if rec.get("sector_stat_key"):
        rel.append(f"{rec['sector_stat_key']} {rec['sector_win_rate']}")
    if rel:
        r.append("🟢 缓释项: " + " + ".join(rel))
    return r


def sector_verdict(rec):
    """板块胜率结论 (运行时, 口径同 12-31 手写版)。"""
    key = rec.get("sector_stat_key")
    if not key:
        return "本键 冷启动无样本 (库无记录) — 板块维度中性; 以个股基本面/估值主导"
    wr = rec["sector_win_rate"]
    nbs = " · ".join(f"{k} {v}" for k, v in rec.get("neighbor_sectors", {}).items()) or "无邻近键"
    return f"本键 {key} {wr}; 邻近 {nbs} — 板块维度见键值; 个股基本面/估值腿主导排序"


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 12-31 先例)。"""
    code = rec["code"]
    t = rec["tech_stat"]; q = rec["quality"]; f = rec["fin"]
    nb = rec["neighbor_sectors"]
    nb_str = " · ".join(f"{k} {v}" for k, v in nb.items()) or "无邻近键"
    ocf_line = (f"{q['ocf_cum']/1e8:+.2f} 亿 (OCF/归母 {q['ocf_ratio']:.2f})"
                if q["ocf_cum"] is not None else "缺失 (摘要表无该行, 修正链不因此触发)")
    law = out["law_detail"][code]
    chg = rec["chg_pct"] or 0
    ttm_s = f"{q['ttm_ratio']:.3f}" if q["ttm_ratio"] is not None else "n/a"
    loss_note = ("⚠️ **累计亏损**: 前三季扣非仍负, 净利分支记 0" if q["loss_cum"] else "")
    gm_disp = yoy_disp(f["gm_cum"], f["gm_prior_cum"])
    kf_disp = yoy_disp(f["kf_cum"], f["kf_prior_cum"])
    q_rev_s = f"{q['q_rev']/1e8:.1f}" if q["q_rev"] is not None else "n/a"
    q_gm_s = f"{q['q_gm']/1e8:.2f}" if q["q_gm"] is not None else "n/a"
    q_kf_s = f"{q['q_kf']/1e8:.2f}" if q["q_kf"] is not None else "n/a"
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x (周五元旦休市日盘前链, fail-open 照跑) | 数据基准: **{BASE_DATE} 周四收盘** (信息冻结点, 今日休市无新行情) | 目标事件: **T+0 验证窗 = {NEXT_TRADING_DAY} (周一) 实盘 (09:30 开盘后以实时价判决当日胜出+正盈利)**
> 报告: reports/{TODAY}-选股报告.md (08:03:36, 主链 cron fail-open 生成, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code][:24]}… (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
| 归母净利 | {f['gm_cum']/1e8:.2f} 亿 ({gm_disp}) |
| 扣非净利 | {f['kf_cum']/1e8:.2f} 亿 ({kf_disp}) |
| Q3 单季 营收 | {q_rev_s} 亿 |
| Q3 单季 归母 | {q_gm_s} 亿 |
| Q3 单季 扣非 | {q_kf_s} 亿 |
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
- {BASE_DATE} {chg:+.2f}% (K线末日 {t.get('last_date')}, K线 {t.get('kline_len')} 根)

## 六、板块胜率 (策略回测样本)

- **本板块键: {rec['industry_sina']}** —— {rec['sector_win_rate']}
- 邻近: {nb_str}
- 结论: {rec['sector_verdict']}

## 七、风险提示

{chr(10).join('- ' + l for l in rec['risk_lines'])}

## 八、结论

**铁律核验 (基准 {BASE_DATE} 周四收盘: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (元旦休市日盘前全池复评, T+0 验证窗 = {NEXT_TRADING_DAY} 实盘)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周五元旦休市日, 数据基准 {BASE_DATE} 周四收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(BASE_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 当日报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:03:36, 主链 cron fail-open 生成)")
    text = open(BASE_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 "
          f"(口径同 12-29~12-31 先例)")
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 {SH_CLAIM} | "
          f"深成 +1.68 创业板 +1.45 科创50 +1.69")

    legs = holiday_verify()
    legs_ok = (legs["weekday"] == "周五" and legs["report_today"] and legs["base_report_exists"]
               and legs["premarket_ran"] and legs["cron_generated"])
    print(f"\n📅 休市日副腿核验: weekday={legs['weekday']} | 元旦休市={legs['holiday']} "
          f"| 下一交易日={legs['next_trading_day']} | 当日报告存在={legs['report_today']} "
          f"| premarket fail-open 照跑={legs['premarket_ran']} | cron 生成记录="
          f"{'✅' if legs['cron_generated'] else '❌未见'} | 裸日期组 gid={legs['bare_date_group_gid']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == SH_CLAIM and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 {SH_CLAIM} {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.76/深成+1.68/创业板+1.45/科创50+1.69) | "
          f"大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 (只读核验) ----
    with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
        rt = json.load(f)
    sector_stats = rt.get("sector_stats", {})
    rt_meta = {"generated": rt.get("generated_at", "")[:10], "sectors": len(sector_stats),
               "records": rt.get("total_records"), "overall": rt.get("overall_win_rate")}
    print(f"\n📊 板块胜率库 ({rt_meta['generated']}): {rt_meta['sectors']} 板块 | "
          f"整体胜率 {rt_meta['overall']:.1f}% ({rt_meta['records']} 笔)")
    print(f"   报告推荐主线板块 (AI算力/人形机器人/半导体设备): 胜率库无对应行业键 → 题材≠行业, "
          f"冷启动无样本; 早盘简报强势题材 (网络安全×8/AI安全×6/数据安全×6) 同样无行业键 → "
          f"池个股 (通信/IT服务/电力) 与热点主线题材错配")

    # ---- 冰点守卫 ----
    live, snap = guard_check()
    print(f"\n🛡 P0 冰点守卫: 快照口径 情绪{snap['sentiment_score']}({snap['sentiment_label']}) "
          f"仓位{snap['position_ratio']*100:.0f}% is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 (休市日读 12-31 收盘冻结数据, 非实时): 情绪{live.get('sentiment_score')}"
              f"({live.get('sentiment_label')}) is_ice_point={live.get('is_ice_point')} "
              f"fallback={live.get('data_source_fallback')} | 与报告快照互证: "
              f"{'✅一致' if live.get('cross_check') else '🔴漂移'}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 休市日无实时建仓)")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (元旦休市日盘前全池复评: 技术50%+基本面30%+估值20%, "
          f"引擎 deep_analysis_20261022 + 全部修正规则) ===")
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
            fin = {"period": None, "gm_cum": None, "gm_prior_cum": None, "kf_cum": None,
                   "kf_prior_cum": None, "rev_cum": None, "rev_prior_cum": None, "ocf_cum": None,
                   "roe": None, "bps": None, "debt_ratio": None, "gm_yoy": None, "kf_yoy": None,
                   "rev_yoy": None, "error": str(e)[:80]}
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
        if qm["distorted"] or qm["pe_trap"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append("估值失真修正: 单季归母转亏/PE过低陷阱 → PE 记 0 只留 PB")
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
        if qm["loss_cum"]:
            quality_verdict = "🔴 **累计亏损** (扣非前三季仍负): 增速% 失真, 由累计亏损硬约束 v1 处理"
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
            if qm["gap"] < 0:
                quality_verdict = (f"🟢 归母/扣非增速差 {qm['gap']:+.1f}pp 系**有利方向** (扣非快于"
                                   f"归母, 主业更硬)")
            else:
                quality_verdict = (f"🟡 归母/扣非增速背离 {qm['gap']:+.1f}pp (增收不增利/质量背离), "
                                   f"OCF 行缺失未自动触发 — 定性层标出")
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp, 归母口径有效)")
        rec = {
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
            "chg_pct": tstat.get("chg_1d", (q.get("change_pct"))), "chg_date": tstat.get("last_date"),
            "industry_sina": ind_sina, "sector_stat_key": stat_key, "sector_win_rate": sec_wr,
            "neighbor_sectors": neighbors}
        rec["risk_lines"] = build_risks(rec)
        rec["sector_verdict"] = sector_verdict(rec)
        results.append(rec)
        print(f"\n--- {code} {NAMES[code]} (Top10#{p['rank']}, 报告综合 {p.get('v24_total')}, 软止损 {stop}) ---")
        print(f"  {BASE_DATE} 收盘 {price} {(tstat.get('chg_1d') or 0):+.2f}% | PE {pe} PB {pb} "
              f"市值 {q.get('mcap_yi')}亿 换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
        print(f"  技术面 {ts_}/55: {'; '.join(tnotes)}")
        print(f"  基本面 {fs_}/30: {'; '.join(fnotes)}")
        gm_disp = yoy_disp(fin["gm_cum"], fin["gm_prior_cum"])
        kf_disp = yoy_disp(fin["kf_cum"], fin["kf_prior_cum"])
        print(f"  财务质量: 累计归母 {fin['gm_cum']/1e8:.2f}亿 ({gm_disp}) / 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf_disp}) / "
              f"营收 {fin['rev_yoy']:+.2f}%")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop} "
              f"(距止损 {(price/stop-1)*100:+.1f}%)")
        print(f"  板块: sina[{ind_sina}] → 库键[{stat_key or '冷启动'}] {sec_wr} | "
              f"邻近: " + " · ".join(f"{k} {v}" for k, v in neighbors.items()))

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 ----
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE} 周四收盘: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%"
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
                  r["stop_broken"] is False, guard_pass, r["rating_ok"]])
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
                  f"深度 {deep_top['total']} {deep_top['rating']}")

    # ---- 昨日 Top1 T+0 验证窗判决 (601857 中国石油, 12-31 实盘) ----
    t1 = {"prev_top1": None, "prev_name": None, "verify_date": BASE_DATE, "win": None,
          "detail": None, "note": None}
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261231.json")) as f:
            prev = json.load(f)
        prev_rec = prev.get("recommend")
        if prev_rec:
            t1.update({"prev_top1": prev_rec["code"], "prev_name": prev_rec["name"],
                       "prev_total": prev_rec.get("total"), "prev_rating": prev_rec.get("rating"),
                       "prev_base_price": prev_rec["price"],
                       "prev_stop": prev_rec.get("stop")})
            qy = tencent_quotes([prev_rec["code"]]).get(prev_rec["code"])
            if qy:
                px, chg = qy[0], qy[1]
                base = prev_rec["price"]
                win = (chg or 0) > MK_AVG_ALL and (chg or 0) > 0
                beat4 = (chg or 0) > MK_FOUR_AVG
                t1["win"] = bool(win)
                t1["close_base"] = px
                t1["close_chg"] = chg
                t1["detail"] = (f"{prev_rec['code']} {prev_rec['name']} 12-31 晨链 "
                                f"{prev_rec.get('total')} {prev_rec.get('rating')} "
                                f"(20261231ZZ gid=2586), 12-30 收盘基准 {base}, 12-31 收 {px} "
                                f"{chg:+.2f}% (浮盈 {(px/base-1)*100:+.1f}%, "
                                f"未破软止损 {prev_rec.get('stop')}: "
                                f"{'✅' if px >= (prev_rec.get('stop') or 0) else '❌'}) → "
                                f"T+0 判决: {'✅胜出+正盈利' if win else '❌未胜出'} "
                                f"({'✅' if beat4 else '❌'}四均)")
        else:
            t1["note"] = "12-31 JSON 无 recommend"
    except Exception as e:
        t1["note"] = f"12-31 JSON 读取失败: {str(e)[:60]}"
    print(f"\n🔁 昨日 Top1 T+0 验证窗判决: {t1.get('prev_top1')} {t1.get('prev_name')} "
          f"→ {t1.get('detail') or t1.get('note')}")

    # ---- 在途敞口跟踪 (ZZ 腿 11 条) ----
    held_codes = [c for c, _, _, _ in HOLDING_LEGS]
    held_quotes = tencent_quotes(held_codes)
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 11 条, 「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"下一交易日 {NEXT_TRADING_DAY} 开盘后以实时价执行):")
    legs_out = {}
    for c, base, stop, note in HOLDING_LEGS:
        qq = held_quotes.get(c)
        if not qq:
            continue
        px, chg = qq[0], qq[1]
        brk = px < stop
        pnl = f", 浮盈 {(px/base-1)*100:+.1f}%" if base else ""
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(c, c)} {c} ({note}): 12-31 收 {px} {chg:+.2f}% | "
                f"软止损 {stop} {'已破' if brk else '未破'}{(px/stop-1)*100:+.1f}%{pnl}")
        legs_out[c] = {"close": px, "chg": chg, "stop": stop, "broken": brk, "note": note}
        print(line)

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261231") or k.startswith("20270101")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261231*/20270101* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20270101.py 建组 20270101ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 20270101ZZ (只含深度 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20270101.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20270101 (今晨主链建, 缓存 gid={occ.get('20270101')}, 缓存 stocks 空) 与 "
              f"20261231ZZ (gid={occ.get('20261231ZZ')}) / 20261231 (gid={occ.get('20261231')}) "
              f"严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 20270101ZZ) ===")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
           "report_note": ("08:03:36 版 (2027-01-01), Top10 表 9 只, 涨跌幅=昨收(12-31)口径; "
                           "元旦休市日盘前全池复评 (is_trading_day 对 2027 fail-open 照跑, 系统盲点已记录); "
                           "昨日 Top1 601857 T+0 判决=12-31 收盘 ❌未胜出"),
           "trading_day": False, "session": "holiday_premarket_full_pool",
           "holiday": {"name": "元旦", "range": "2027-01-01~2027-01-03",
                       "next_trading_day": NEXT_TRADING_DAY,
                       "source": "akshare calendar_trade_date_hist_sina 08:3x 实测"},
           "run_id": RUN_ID,
           "holiday_legs": legs, "holiday_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live.get("sentiment_score"), "label": live.get("sentiment_label"),
                           "is_ice_point": live.get("is_ice_point"),
                           "data_source_fallback": live.get("data_source_fallback"),
                           "cross_check": live.get("cross_check")} if live else None),
           "briefing_check": ev,
           "prev_top1_t0_verify": t1,
           "holding_legs_1231": legs_out,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "theme_sector_winrate": {
               "report_themes": ["AI算力/DS概念", "人形机器人", "半导体设备"],
               "verdict": "胜率库无对应行业键 (题材≠sina行业) → 冷启动无样本",
               "briefing_themes": ["网络安全×8", "AI安全×6", "数据安全×6", "铜价上涨×4"],
               "pool_sectors": {r["code"]: {"key": r["sector_stat_key"],
                                            "wr": r["sector_win_rate"],
                                            "neighbors": r["neighbor_sectors"]} for r in results},
               "note": "池个股 (通信设备/IT服务/电力) 与报告热点主线 (AI算力/机器人/半导体) 题材错配"},
           "engine_caveats": [
               "元旦休市日盘前全池复评 (池=12-31 收盘冻结, K线窗已滚动至 12-31); 池 9 只全部 +3.99%~+4.79% 红盘 → 胜出腿+正盈利腿全过, 胜负手在深度评级",
               "强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股",
               "池内 5/9 累计亏损硬约束触发 (603712 由盈转亏 -1.40亿 / 600756 -2.00亿 / 002104 -0.72亿+失真 / 002657 -2.16亿 / 000032 -2.70亿) — 本池基本面全池级别显著弱于 12-31 池 (油气双雄+招行+顺丰)",
               "600483 福能股份 = 池内唯一「技术满分55/55 + 估值满分15/15 (PE 12.47/PB 1.19 全池最低) + 正盈利 16.91亿 + 无硬约束」四项齐备",
               "600776 东方通信 技术 55/55 + 通信传输设备 71.4% (5/7) 全池最强板块腿, 但 gap +20.15pp 增速背离 + PE 63.4",
               "OCF 摘要行全池缺失 → 增长质量修正无法自动触发, 背离仅定性层标出",
               "603829 洛凯股份 RSI 82 全池最超买 + 归母 -51.84% 腰斩; 002104 恒宝股份 估值失真修正触发 + 营收 -29.18% 收缩最重",
               "胜率库 12-31 20:00 正常刷新, 177 板块 / 778 笔 / 整体 49.7%"],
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
                              "groups_20261231_20270101_occupied": occ,
                              "next_actions": (f"下一交易日 {NEXT_TRADING_DAY} (周一): ① 09:30 开盘后以实时价判决 "
                                               f"Top1 600483 T+0 验证窗 (当日胜出+正盈利) ② 卖出腿 daily_v24_sell "
                                               f"执行破位腿 ③ 跨年持仓复核 (元旦休市 01-01~01-03) ④ 12-31 复盘链")}}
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
