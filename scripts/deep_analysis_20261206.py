#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-06 (周日·非交易日·周末第 2 日) — 无当日报告 · 0 推荐 · 不建 20261206ZZ · 12-04 深度池二次冻结复核
当日报告 = 无 2026-12-06 报告 (周日休市; premarket.log 07:00/08:25/08:30 三次「今日非交易日，退出」)
基准报告 = reports/2026-12-04-选股报告.md (17:02 收盘终版): Top10 表 **0 只 (空表)** —
      归因 = 12-04 大跌日 (上证 -1.24%/创业板 -4.48%) 情绪 **20 冰点** / 建议仓位 10% / 交易建议 ⚠️停止交易,
      冰点短路不产出标的 (设计内行为); 12-05 周六复盘报告前瞻已预判本日「0 推荐 + 不建 20261206ZZ + 12-04 池二次冻结复核」
工作池 = 12-04 早盘深度池 ×5 (data/deep_analysis_20261204.json, 12-04 08:30 产出):
      002414 高德红外 80.2 买入 (Top1, 东财 20261204ZZ gid=2206) / 002026 山东威达 75.4 买入 /
      603109 神驰机电 67.2 增持 / 605378 野马电池 51.7 中性 / 000409 云鼎科技 44.4 减持
      (12-04 尾盘选股 14:46 情绪冰点无符合条件标的 → 无 PM 池)
12-04 收盘冻结基准 (17:02 收盘终版报告口径): 上证 3618.69 -1.24% / 深成 10701.06 -3.03% /
      创业板 2354.09 -4.48% / 科创50 1361.08 -1.60% → 四均 -2.59% · 大盘均 -2.52% · 涨停 39/跌停 4 ·
      情绪 20 冰点 / 仓位 10%
铁律: 最值得购买者需验证交易日当日胜出 (胜四均+上证+大盘均) + 正盈利 — 周日无行情 → 判决维持周六 (12-05)
      冻结结论: Top1 高德红外 002414 12-04 实际 -4.03% 负盈利 + 未胜出三腿全败 → 铁律未达标;
      且收 10.73 破软止损 10.84 → 破位即出; 三佳科技 600520 亦破止损 24.50 — 双腿破位判决归
      daily_v24_sell, 12-07 (周一) 执行观察 (与 12-05 复盘报告前瞻一致)
评分: 池 ×5 深度评分已于 12-04 08:30 完成 (引擎 deep_analysis_20261022 + 全部修正规则), 周日无新
      基本面/行情 → 二次冻结复核不重跑评分 (口径同 12-05 周六先例)
板块: 胜率库只读核验 (rec_tuning.json), 池 5 板块键: 汽车零部件 73.2% (30/41) / 储能设备 50% (1/2) /
      其他电子 80.0% (4/5) / 综合 100% (2/2) / 机械基础件 85.7% (6/7)
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
东财: 0 推荐日不同步, 不创建 20261206ZZ; groups.json 只读预检 20261206* 占用 (预期无)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-06"
BASE_DATE = "2026-12-04"   # K 线末日 / 收盘基准 (最后交易日, 周末信息冻结点)
NEXT_TRADING_DAY = "2026-12-07 (周一, 盘前报告 08:0x → 深度分析按当日铁律重裁; next_day_strategy 阈值 60/仓位 50%)"
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
LATEST_REPORT = os.path.join(REPORT_DIR, f"{BASE_DATE}-选股报告.md")
AM_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261204.json")
SAT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261205.json")  # 周六冻结复核 (零漂移对照)
OUT_JSON = os.path.expanduser(f"~/code/AAna/data/deep_analysis_{TODAY.replace('-', '')}.json")
RUN_ID = "01a248c2-7a32-7b23-95c4-802275d132a9"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-04 收盘冻结基准 (17:02 收盘终版报告口径)
IDX_CLOSE = {"sh000001": -1.24, "sz399001": -3.03, "sz399006": -4.48, "sh000688": -1.60}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 2)   # -2.59
SH_CLOSE = -1.24         # 上证 收 3618.69
MK_AVG_ALL = -2.52       # 全市场大盘平均涨跌 (17:02 报告口径)
SNAP = {"score": 20, "label": "冰点", "position": 0.10, "zt_count": 39, "dt_count": 4,
        "trade_advice": "停止交易"}

NAMES = {"603109": "神驰机电", "605378": "野马电池", "002414": "高德红外",
         "000409": "云鼎科技", "002026": "山东威达", "600520": "三佳科技"}

# 12-04 早盘深度池 (冻结: 深度评分 12-04 08:30 产出)
POOL = [
    {"code": "002414", "name": "高德红外", "deep": 80.2, "rating": "买入", "rank": 1,
     "stop": 10.84, "target": 11.74, "sector": "其他电子", "sector_wr": "80.0% (4/5)",
     "expect_chg": -4.03, "note": "Top1 · 20261204ZZ gid=2206 建仓腿"},
    {"code": "002026", "name": "山东威达", "deep": 75.4, "rating": "买入", "rank": 2,
     "stop": 14.18, "target": None, "sector": "机械基础件", "sector_wr": "85.7% (6/7)",
     "expect_chg": 9.99, "note": "达标次之, 未建组仅观察"},
    {"code": "603109", "name": "神驰机电", "deep": 67.2, "rating": "增持", "rank": 3,
     "stop": 16.74, "target": None, "sector": "汽车零部件", "sector_wr": "73.2% (30/41)",
     "expect_chg": -8.29, "note": "达标次之 · 12-04 全池最弱 -8.29"},
    {"code": "605378", "name": "野马电池", "deep": 51.7, "rating": "中性", "rank": 4,
     "stop": 16.18, "target": None, "sector": "储能设备", "sector_wr": "50.0% (1/2)",
     "expect_chg": -5.28, "note": "累计亏损硬约束, 不过线"},
    {"code": "000409", "name": "云鼎科技", "deep": 44.4, "rating": "减持", "rank": 5,
     "stop": 9.70, "target": None, "sector": "综合", "sector_wr": "100.0% (2/2)",
     "expect_chg": 4.80, "note": "爆量情绪股, 不过线"},
]

# 周六 12-05 冻结复核对照值 (data/deep_analysis_20261205.json): 零漂移基准
SAT_FREEZE = {
    "002414": {"close": 10.73, "chg": -4.03},
    "002026": {"close": 16.08, "chg": 9.99},
    "603109": {"close": 15.83, "chg": -8.29},
    "605378": {"close": 15.80, "chg": -5.28},
    "000409": {"close": 10.48, "chg": 4.80},
    "600520": {"close": 23.30, "chg": -4.15},
}

# 实持敞口 (东财 groups.json 实录; ZZ 腿 = autopilot 深度分析链)
HELD = {
    "002414": [{"group": "20261204ZZ", "gid": 2206, "leg": "12-04 早盘腿", "stop": 10.84}],
    "600520": [{"group": "20261203ZZ", "gid": 2181, "leg": "12-03 早盘腿", "stop": 24.50}],
}


def tencent_quotes(codes):
    """腾讯快照: 周日 = 12-04 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """上证指数 sh000001 (指数必须显式 sh 前缀)。"""
    r = requests.get("https://qt.gtimg.cn/q=sh000001", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    m = re.search(r'v_sh000001="([^"]+)"', r.text)
    if not m:
        return None
    p = m.group(1).split("~")
    return float(p[3]), float(p[32]), p[30]


def weekend_verify():
    """非交易日四副腿核验 (周日第 2 日, 承接 11-21/11-22/11-28/12-05 周末先例)。"""
    d = datetime.date(2026, 12, 6)
    legs = {
        "weekday": ("周日" if d.weekday() == 6 else f"非周日?!({d.weekday()})"),
        "report_today": bool([f for f in os.listdir(REPORT_DIR)
                              if f.startswith(TODAY) and os.path.isfile(os.path.join(REPORT_DIR, f))]),
        "cron_skip_line": None,
        "premarket_exit_lines": 0,
        "last_trading_day": BASE_DATE,
    }
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if TODAY in line and "非交易日" in line:
                    legs["cron_skip_line"] = line.strip()[:80]
    except Exception:
        pass
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            for line in f:
                if "非交易日" in line and TODAY[5:] in line:
                    legs["premarket_exit_lines"] += 1
    except Exception:
        pass
    return legs


def sector_wr_readonly():
    """胜率库只读核验 (rec_tuning.json, 周日不写入)。"""
    try:
        with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
            rt = json.load(f)
        stats = rt.get("sector_stats", {})
        rows = []
        for p in POOL:
            key = p["sector"]
            s = stats.get(key)
            rows.append({"code": p["code"], "sector": key,
                         "win_rate": (f"{s['win_rate']:.1f}% ({s['win_count']}/{s['count']})"
                                      if s else "无记录"),
                         "consistent_with_pool_record": None})
        return {"generated": rt.get("generated_at", "")[:10], "overall": rt.get("overall_win_rate"),
                "total_records": rt.get("total_records"), "sectors": len(stats), "rows": rows}
    except Exception as e:
        return {"error": str(e)[:80]}


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周日非交易日·周末第 2 日, 数据基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(LATEST_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(LATEST_REPORT)))
    print(f"📄 当日报告: 无 ({TODAY} 周日休市)")
    print(f"📄 基准报告: {LATEST_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (17:02 收盘终版)")
    base_text = open(LATEST_REPORT).read()
    m_top = re.search(r'重点关注 Top 10(.*?)(?=\n#{2,3} |\Z)', base_text, re.S)
    n_rows = 0
    for line in (m_top.group(1) if m_top else "").split("\n"):
        ls = line.strip()
        if not ls.startswith("|") or ls.startswith("|:"):
            continue
        cells = [c.strip() for c in ls.strip("|").split("|")]
        if len(cells) >= 8 and re.fullmatch(r"\d{6}", cells[2]):
            n_rows += 1
    print(f"   基准报告 Top10 表: {n_rows} 只 ({'空表' if n_rows == 0 else '非空'}) — 归因 = 12-04 大跌日情绪 20 冰点 / 仓位 10% / "
          f"交易建议 停止交易 → 冰点短路 (设计内, 非守卫缺陷)")

    legs = weekend_verify()
    legs_ok = (legs["weekday"] == "周日" and not legs["report_today"]
               and legs["cron_skip_line"] and legs["premarket_exit_lines"] >= 3)
    print(f"\n📅 非交易日四副腿核验: weekday={legs['weekday']} | 今日无报告={not legs['report_today']} "
          f"| cron跳过={'✅' if legs['cron_skip_line'] else '❌未见'} ({legs['cron_skip_line']}) "
          f"| premarket非交易日退出×{legs['premarket_exit_lines']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 冻结基准核验 (腾讯周日快照 = 12-04 收盘) ----
    sh = sh_index_quote() or (None, None, None)
    sh_ok = sh[0] == 3618.69 and abs(sh[1] - SH_CLOSE) < 0.01
    print(f"\n📊 冻结基准核验: 上证周日快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3618.69 {SH_CLOSE}% "
          f"→ {'✅一致' if sh_ok else '🔴漂移'} | 四均 {MK_FOUR_AVG:+.2f}% "
          f"(上证{SH_CLOSE}/深成-3.03/创业板-4.48/科创50-1.60) | 大盘均 {MK_AVG_ALL}%")

    # ---- 工作池二次冻结复核 (12-04 早盘深度池 ×5, 对照周六 12-05 冻结值) ----
    codes = [p["code"] for p in POOL] + ["600520"]
    quotes = tencent_quotes(codes)
    print(f"\n=== 12-04 早盘深度池 ×5 二次冻结复核 (腾讯周日快照 = 12-04 收盘; 对照周六 12-05 冻结复核) ===")
    review = []
    for p in POOL:
        c = p["code"]
        price, chg, ts, prev = quotes.get(c, (None, None, None, None))
        drift = (abs(chg - p["expect_chg"]) > 0.30) if chg is not None else True
        sat = SAT_FREEZE.get(c, {})
        sat_drift = (price is not None and sat.get("close") is not None
                     and abs(price - sat["close"]) > 0.001)
        verdict_legs = {
            "pos": (chg or 0) > 0,
            "beat_four": (chg or 0) > MK_FOUR_AVG,
            "beat_sh": (chg or 0) > SH_CLOSE,
            "beat_mkt": (chg or 0) > MK_AVG_ALL,
        }
        stop_broken = price is not None and price < p["stop"]
        row = dict(p, close=price, chg_pct=chg, ts=ts, drift=drift, sat_drift=sat_drift,
                   law_pass_base=verdict_legs["pos"] and verdict_legs["beat_four"]
                   and verdict_legs["beat_sh"] and verdict_legs["beat_mkt"],
                   stop_broken=stop_broken, **verdict_legs)
        review.append(row)
        d_ok = "✅" if not drift else f"🔴漂移(战报 {p['expect_chg']:+.2f})"
        s_ok = "✅零漂移" if not sat_drift else f"🔴周六漂移({sat.get('close')})"
        print(f"  {c} {p['name']} (深度 {p['deep']} {p['rating']}) 12-04 收 {price} {chg:+.2f}% "
              f"({d_ok} | {s_ok}) | {'✅' if verdict_legs['pos'] else '❌'}正盈利 "
              f"{'✅' if verdict_legs['beat_four'] else '❌'}胜四均({MK_FOUR_AVG:+.2f}) "
              f"{'✅' if verdict_legs['beat_sh'] else '❌'}胜上证({SH_CLOSE}) "
              f"{'✅' if verdict_legs['beat_mkt'] else '❌'}胜大盘均({MK_AVG_ALL}) "
              f"| 止损 {p['stop']} {'🔴破' if stop_broken else '未破'} | {p['note']}")
    n_pos = sum(1 for r in review if r["pos"])
    n_beat4 = sum(1 for r in review if r["beat_four"])
    n_beatsh = sum(1 for r in review if r["beat_sh"])
    n_beatmkt = sum(1 for r in review if r["beat_mkt"])
    mean_chg = round(sum(r["chg_pct"] or 0 for r in review) / len(review), 2)
    sat_stats = {"mean_chg": -0.56, "n_pos": 2, "alpha_vs_sh": 0.68}
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证 {SH_CLOSE:+.2f}% 超额 {mean_chg - SH_CLOSE:+.2f}pp / "
          f"vs 四均 {MK_FOUR_AVG:+.2f}% 超额 {mean_chg - MK_FOUR_AVG:+.2f}pp / vs 大盘均 {MK_AVG_ALL:+.2f}% "
          f"超额 {mean_chg - MK_AVG_ALL:+.2f}pp) | {n_pos}/5 正盈利 · {n_beat4}/5 胜四均 · "
          f"{n_beatsh}/5 胜上证 · {n_beatmkt}/5 胜大盘均 | vs 周六复核 "
          f"{('✅零漂移' if (mean_chg, n_pos) == (sat_stats['mean_chg'], sat_stats['n_pos']) else '🔴漂移')}")

    # ---- Top1 铁律判决 (20261204ZZ 跟踪判决: 验证交易日 = 12-04, 周六已定格, 周日维持) ----
    top1 = next(r for r in review if r["code"] == "002414")
    law_base = top1["law_pass_base"]
    print(f"\n🏁 Top1 铁律判决 — 高德红外 002414 (12-04 早盘深度 {top1['deep']} {top1['rating']}, "
          f"东财 20261204ZZ gid=2206): 12-04 收 {top1['close']} {top1['chg_pct']:+.2f}% → "
          f"{'✅正盈利' if top1['pos'] else '❌负盈利'} · "
          f"胜四均 {'✅' if top1['beat_four'] else '❌'} ({top1['chg_pct'] - MK_FOUR_AVG:+.2f}pp) · "
          f"胜上证 {'✅' if top1['beat_sh'] else '❌'} ({top1['chg_pct'] - SH_CLOSE:+.2f}pp) · "
          f"胜大盘均 {'✅' if top1['beat_mkt'] else '❌'} ({top1['chg_pct'] - MK_AVG_ALL:+.2f}pp) "
          f"→ **铁律{'✅达标' if law_base else '❌未达标 (当日未胜出 + 负盈利, 大跌日高位回吐) — 维持周六判决'}**")
    print(f"    ⚠️ 软止损 {top1['stop']} {'🔴已破' if top1['stop_broken'] else '未破'} "
          f"(收 {top1['close']} 距止损 {(top1['close']/top1['stop']-1)*100:+.2f}%) → "
          f"{'破位即出, 处置归 daily_v24_sell; 周一 12-07 执行观察 (复盘报告前瞻一致)' if top1['stop_broken'] else '持仓继续跟踪'}"
          f"; 目标 {top1['target']} (未及)")

    # ---- 前日组跟踪 (20261203ZZ 三佳科技) ----
    price5, chg5, ts5, prev5 = quotes.get("600520", (None, None, None, None))
    stop5 = HELD["600520"][0]["stop"]
    brk5 = price5 is not None and price5 < stop5
    if price5:
        print(f"\n📉 前日组跟踪 — 三佳科技 600520 (20261203ZZ gid=2181, 12-03 早盘腿): "
              f"12-04 收 {price5} {chg5:+.2f}% | 软止损 {stop5} {'🔴已破' if brk5 else '未破'} "
              f"(距止损 {(price5/stop5-1)*100:+.2f}%)")
    else:
        print("\n  quotes 缺 600520")

    # ---- 铁律合成: 非交易日 + 无当日池 → 0 推荐 ----
    results = []  # 官方池 0 只 (无当日报告 + 基准报告空表), 无逐股深度评分对象
    eligible = []
    recommend = None

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261206")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        held_note = {k: v.get("gid") for k, v in hist.items() if k in ("20261204ZZ", "20261203ZZ")}
    except Exception as e:
        occ, latest_gid, n_groups, held_note = {"error": str(e)[:60]}, None, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261206* 占用: {occ if occ else '无 (0 推荐日不建组, 与 11-13/.../12-02/12-05 先例一致)'} | "
          f"在途敞口: {held_note}")

    # ---- 胜率库只读核验 ----
    rt = sector_wr_readonly()
    if "error" not in rt:
        print(f"\n📊 板块胜率库只读核验 ({rt['generated']}): {rt['sectors']} 板块 | "
              f"整体 {rt['overall']:.1f}% ({rt['total_records']} 笔)")
        for row in rt["rows"]:
            rec = next((p["sector_wr"] for p in POOL if p["code"] == row["code"]), None)
            row["consistent_with_pool_record"] = (rec == row["win_rate"])
            print(f"  {row['code']} {NAMES[row['code']]} 板块[{row['sector']}] {row['win_rate']} "
                  f"{'✅与池记录一致' if row['consistent_with_pool_record'] else '🔴与池记录漂移'}")
    else:
        print(f"\n📊 板块胜率库只读核验: 失败 {rt['error']}")

    print(f"\n=== 逐股深度评分: 官方池 0 只 → 无评分对象 (12-04 池 ×5 已于 12-04 08:30 完成, 二次冻结不重跑) ===")
    print(f"铁律合格池 (≥增持65+正盈利+当日胜出+未破止损+守卫放行): [] (非交易日, 「当日」不可验证)")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261206ZZ")
    print(f"    三重独立归因: ① 12-06 周日非交易日, 铁律「当日胜出+正盈利」无验证基准;")
    print(f"    ② 当日无报告 (premarket ×3 + cron 跳过核验 PASS), 基准报告 (12-04 收盘终版) Top10 空表 = 冰点短路;")
    print(f"    ③ 12-04 早盘池 ×5 已建 20261204ZZ (gid=2206), 周日不重复建组; Top1 铁律判决未达标维持。")
    print(f"    下一动作: {NEXT_TRADING_DAY}")

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": None,
                   "report_note": "12-06 周日无报告, 基准 = 12-04 收盘终版 (17:02, Top10 空表·冰点短路)",
                   "base_report": LATEST_REPORT, "report_size": sz, "report_mtime": mt,
                   "base_report_top10": n_rows,
                   "base_report_empty_reason": "12-04 大跌日情绪 20 冰点 / 仓位 10% / 停止交易 → 冰点短路 (设计内)",
                   "working_pool_source": AM_JSON,
                   "trading_day": False, "session": "weekend_day2",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3618.69,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1], "consistent": sh_ok}},
                   "pool_am_1204_freeze_review2": {
                       "source": "data/deep_analysis_20261204.json 早盘深度池 ×5 (12-04 08:30)",
                       "judged_on": BASE_DATE,
                       "review_type": "二次冻结复核 (周日无新行情; 对照周六 12-05 冻结复核, 零漂移核验)",
                       "sat_zero_drift": all(not r["sat_drift"] for r in review),
                       "stats": {"mean_chg": mean_chg, "n_pos": n_pos, "n_beat_four": n_beat4,
                                 "n_beat_sh": n_beatsh, "n_beat_mkt": n_beatmkt,
                                 "alpha_vs_sh": round(mean_chg - SH_CLOSE, 2),
                                 "alpha_vs_four": round(mean_chg - MK_FOUR_AVG, 2),
                                 "alpha_vs_mkt": round(mean_chg - MK_AVG_ALL, 2)},
                       "results": review},
                   "sector_winrates_readonly": rt,
                   "top1_verdict": {
                       "code": "002414", "name": "高德红外",
                       "group": "20261204ZZ (gid=2206)",
                       "deep_1204": top1["deep"], "rating_1204": top1["rating"],
                       "close_1204": top1["close"], "chg_pct_1204": top1["chg_pct"],
                       "law_legs": {"positive_profit": top1["pos"], "beat_four": top1["beat_four"],
                                    "beat_sh": top1["beat_sh"], "beat_mkt_avg": top1["beat_mkt"]},
                       "verdict": ("铁律未达标 (维持周六判决): 当日未胜出 (vs 四均/上证/大盘均 三腿全败) + 负盈利 — "
                                   "深度 Top1 次日大跌日高位回吐, 评分与实盘背离已由当日成绩证伪"),
                       "law_pass": law_base, "top1_law_verdict": ("fail_1204" if not law_base else "pass_1204"),
                       "stop_1204": top1["stop"], "stop_broken": top1["stop_broken"],
                       "stop_action": ("破位即出, 卖出腿归 daily_v24_sell; 周一 12-07 执行观察" if top1["stop_broken"]
                                       else "持仓继续跟踪")},
                   "prev_group_tracking": {
                       "code": "600520", "name": "三佳科技", "group": "20261203ZZ (gid=2181)",
                       "close_1204": price5, "chg_pct_1204": chg5,
                       "stop": stop5, "stop_broken": brk5},
                   "held_exposure": [
                       {"code": "002414", "name": "高德红外", "channels": HELD["002414"],
                        "close": top1["close"], "chg_pct": top1["chg_pct"],
                        "stop_state": "破位 (10.84 已破, 收 10.73)"},
                       {"code": "600520", "name": "三佳科技", "channels": HELD["600520"],
                        "close": price5, "chg_pct": chg5,
                        "stop_state": ("未破" if not brk5 else f"破位 ({stop5} 已破, 收 23.30)")}],
                   "next_trading_day": NEXT_TRADING_DAY,
                   "recommend": None, "eligible_pool": [], "results": results,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (非交易日 + 无当日报告/基准收盘终版空表冰点短路 + 12-04 池已建 ZZ 组) → 不创建 20261206ZZ",
                                      "groups_20261206_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, top1, legs


if __name__ == "__main__":
    main()
