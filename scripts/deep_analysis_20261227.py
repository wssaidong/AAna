#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-27 (周日·非交易日·预期零动作日) — 无当日报告 · 基准 12-25 收盘冻结 · 0 推荐
· 不建 20261227ZZ · 周日待验项核验 (12-26 复盘遗留) · 12-26 判决 Carry-forward + 腾讯快照一致性复核
当日报告 = 无 2026-12-27 报告 (周日休市; premarket.log 07:00/08:25/08:30 三次「今日非交易日，退出」;
      cron.log 「2026-12-27 非交易日 (周末 (周日))，跳过报告生成」)
基准报告 = reports/2026-12-25-选股报告.md (2026-12-25 17:01:54 收盘正式版, 涨跌幅=12-25 当日收盘口径):
      Top10 表 **0 只 (空表)** — 12-25 大跌日 (上证 -0.72%/涨停 24 vs 跌停 66) 情绪 5 冰点
      (早盘 58 回暖 → 收盘崩至 5, 单日反转) → 引擎冰点短路 (设计内, episode 第 1 天 → 周末冻结延续)
基准 = 12-25 周五收盘 (信息冻结点, 周末无行情; 腾讯快照 12-25 16:14 口径, 周日复核时间戳一致):
      上证 3557.74 -0.72% · 深成 10310.05 -1.60% · 创业板 2189.33 -2.18% · 科创50 1234.62 -2.25%
      → 四均 -1.6875% · 大盘平均 -1.29% · 涨停 24/跌停 66 · 情绪 5 冰点 / 仓位 0% / 停止交易
守卫: 基准报告快照 情绪 5 冰点 / 仓位 0% / 涨停 24·跌停 66 (非 fallback) → P0 冰点守卫不放行
      → eligible = [] → 0 推荐 → 不创建东财 20261227ZZ; 非交易日无 T+0 窗, 双重短路
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-27"
BASE_DATE = "2026-12-25"   # K 线末日 / 收盘基准 (周五, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 不存在 (非交易日)
BASE_REPORT = os.path.join(REPORT_DIR, f"{BASE_DATE}-选股报告.md")
AM_REPORT = os.path.join(REPORT_DIR, f"{BASE_DATE}-选股报告-盘前版.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261227.json")
RUN_ID = "01a2b4e8-6850-7402-a3a4-3779cf656394"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-25 收盘冻结基准 (基准报告 17:01:54 头部 + 腾讯快照 16:14 双口径一致)
IDX_CLOSE = {"sh000001": -0.72, "sz399001": -1.60, "sz399006": -2.18, "sh000688": -2.25}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # -1.6875
SH_CLOSE = -0.72          # 上证 收 3557.74
MK_AVG_ALL = -1.29        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 5, "label": "冰点", "position": 0.0, "zt_count": 24, "dt_count": 66,
        "trade_advice": "停止交易"}

NAMES = {"600699": "均胜电子", "600933": "爱柯迪", "603305": "旭升集团", "603809": "豪能股份",
         "603039": "泛微网络", "600366": "宁波韵升", "600776": "东方通信", "603051": "鹿山新材",
         "002439": "启明星辰", "003013": "地铁设计", "603730": "岱美股份", "000657": "中钨高新",
         "002414": "高德红外", "600428": "中远海特", "002346": "柘中股份", "600150": "中国船舶",
         "603025": "大豪科技", "002517": "恺英网络", "601225": "陕西煤业", "000526": "学大教育", "600352": "浙江龙盛",
         "600570": "恒生电子"}

# 12-25 盘前版池 ×10 (12-25 08:01:50 报告「🏆 重点关注 Top 10」满编; T+0 窗 = 12-25 实盘,
# 当日深度链空转未跑, 本日以 12-25 收盘做回顾判决)
POOL_1225 = [
    {"code": "600699", "name": "均胜电子", "rank": 1, "stop": 20.10, "sector": "汽车零部件",
     "note": "Top10#1 报告涨跌幅 +4.91%"},
    {"code": "600933", "name": "爱柯迪", "rank": 2, "stop": 18.37, "sector": "汽车零部件",
     "note": "Top10#2 报告涨跌幅 +4.76%"},
    {"code": "603305", "name": "旭升集团", "rank": 3, "stop": 13.12, "sector": "汽车零部件",
     "note": "Top10#3 报告涨跌幅 +4.72%"},
    {"code": "603809", "name": "豪能股份", "rank": 4, "stop": 10.60, "sector": "汽车零部件",
     "note": "Top10#4 报告涨跌幅 +4.69%"},
    {"code": "603039", "name": "泛微网络", "rank": 5, "stop": 34.06, "sector": "协同办公",
     "note": "Top10#5 报告涨跌幅 +3.42%"},
    {"code": "600366", "name": "宁波韵升", "rank": 6, "stop": 9.94, "sector": "金属新材料",
     "note": "Top10#6 报告涨跌幅 +2.71%"},
    {"code": "600776", "name": "东方通信", "rank": 7, "stop": 12.01, "sector": "通信传输设备",
     "note": "Top10#7 报告涨跌幅 +2.57%"},
    {"code": "603051", "name": "鹿山新材", "rank": 8, "stop": 34.12, "sector": "胶粘材料",
     "note": "Top10#8 报告涨跌幅 +2.57%"},
    {"code": "002439", "name": "启明星辰", "rank": 9, "stop": 15.36, "sector": "网络安全",
     "note": "Top10#9 报告涨跌幅 +4.97% = 12-24 PM 链 Top1 同股"},
    {"code": "003013", "name": "地铁设计", "rank": 10, "stop": 24.83, "sector": "基建设计",
     "note": "Top10#10 报告涨跌幅 +4.75%"},
]

# 实持敞口 (ZZ 腿 9+1 条, 止损/买价基准 = 12-25 冻结口径; 破位天计数锚定 12-24 分析 12-23 口径)
HELD = [
    {"code": "600150", "base": None, "stop": 35.76, "note": "20261215ZZ"},
    {"code": "603025", "base": 14.45, "stop": 14.02, "note": "20261214ZZ (池内二次入选)"},
    {"code": "002517", "base": 15.09, "stop": 14.64, "note": "20261211ZZ"},
    {"code": "601225", "base": 29.20, "stop": 28.13, "note": "20261210ZZ+20261217ZZ 双份敞口"},
    {"code": "000657", "base": None, "stop": 36.30, "note": "20261209ZZ (12-23 口径破位第 9 天)"},
    {"code": "600428", "base": 11.97, "stop": 11.78, "note": "20261216ZZ 目标 12.75 已达成待执行 (判决-执行断层)"},
    {"code": "002414", "base": None, "stop": 10.84, "note": "20261204ZZ (12-23 口径破位第 13 天)"},
    {"code": "000526", "base": 34.61, "stop": 33.57, "note": "20261218ZZ"},
    {"code": "600352", "base": 11.64, "stop": 11.29, "note": "20261219ZZ+20261220ZZ+20261221ZZ 三组"},
]
STANDING_TOP1 = {"code": "603730", "base": 10.32, "stop": 10.01, "target": 10.84,
                 "note": "20261222ZZ gid=2481 站岗 Top1 (12-23 首破, 12-24 收复, 12-25 二次破位)"}


def tencent_quotes(codes):
    """腾讯快照: 周日 = 12-25 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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


def trading_day_verify():
    """非交易日核验 (周日: 周末 + 无当日报告 + premarket 3 次退出 + cron 跳过记录)。"""
    d = datetime.date(2026, 12, 27)
    legs = {"weekday": f"周日(wday={d.weekday()})" if d.weekday() == 6 else f"非周日?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "premarket_exit": None, "cron_skip": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exit"] = sum(1 for l in lines if "今日非交易日" in l)
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_skip"] = any("2026-12-27 非交易日" in l for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard 同口径)。周日 live 源不做网络判定,
    以基准报告快照 (12-25 收盘口径) 传入 sent, 与 12-24/12-26 深度链同判法。"""
    sent = {"label": SNAP["label"], "score": SNAP["score"], "position_ratio": SNAP["position"],
            "zt_count": SNAP["zt_count"], "dt_count": SNAP["dt_count"]}
    fallback = sent["zt_count"] == -1 or sent["dt_count"] == -1
    is_ice = (sent["label"] in ("冰点", "极冷", "恐慌") or sent["position_ratio"] < 0.1) and not fallback
    snap = {"is_ice_point": is_ice, "sentiment_label": sent["label"],
            "sentiment_score": sent["score"], "position_ratio": sent["position_ratio"],
            "zt_count": sent["zt_count"], "dt_count": sent["dt_count"],
            "data_source_fallback": fallback,
            "reason": (f"情绪={sent['label']}/仓位={sent['position_ratio']*100:.0f}%/停止交易"
                       if is_ice else "")}
    return snap


def parse_top10(report_path):
    """解析报告「重点关注 Top 10」表行数与标的。"""
    if not os.path.isfile(report_path):
        return 0, []
    text = open(report_path).read()
    m = re.search(r'重点关注 Top 10(.*?)(?=\n#{2,3} |\Z)', text, re.S)
    rows = []
    for line in (m.group(1) if m else "").split("\n"):
        ls = line.strip()
        if not ls.startswith("|") or ls.startswith("|:"):
            continue
        cells = [c.strip() for c in ls.strip("|").split("|")]
        if len(cells) >= 8 and re.fullmatch(r"\d{6}", cells[2]):
            rows.append(cells)
    return len(rows), rows


def sector_wr_readonly(pool_codes):
    """胜率库只读核验 (rec_tuning.json 最后刷新 12-24 20:00, 12-25/26/27 连续 3 晚夜间刷新缺失 — 观察)。"""
    try:
        with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
            rt = json.load(f)
        stats = rt.get("sector_stats", {})
        rows = []
        for c in pool_codes:
            sec = None
            for p in POOL_1225:
                if p["code"] == c:
                    sec = p["sector"]
            s = stats.get(sec)
            rows.append({"code": c, "sector": sec,
                         "win_rate": (f"{s['win_rate']:.1f}% ({s['win_count']}/{s['count']})"
                                      if s else "无记录")})
        top = sorted(stats.items(), key=lambda kv: -kv[1].get("count", 0))[:1]
        top_row = (f"{top[0][0]} {top[0][1]['win_rate']:.1f}% ({top[0][1]['win_count']}/"
                   f"{top[0][1]['count']})" if top else "-")
        auto_wr = stats.get("汽车零部件")
        return {"generated": rt.get("generated_at", "")[:19], "overall": rt.get("overall_win_rate"),
                "total_records": rt.get("total_records"), "sectors": len(stats),
                "thickest_sample": top_row,
                "auto_parts": (f"{auto_wr['win_rate']:.1f}% ({auto_wr['win_count']}/"
                               f"{auto_wr['count']})" if auto_wr else "无记录"),
                "rows": rows}
    except Exception as e:
        return {"error": str(e)[:80]}


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周日·非交易日·预期零动作日, 数据基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → {'不存在' if not os.path.isfile(TODAY_REPORT) else '存在?!'} "
          f"(周日休市, 主链不生成 — cron.log 「2026-12-27 非交易日 (周末 (周日))，跳过报告生成」)")
    bsz = os.path.getsize(BASE_REPORT)
    bmt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 基准报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {bsz} 字节 | 修改: {bmt} (17:01:54 收盘正式版, 涨跌幅=12-25 当日收盘口径)")
    n_top, _ = parse_top10(BASE_REPORT)
    print(f"   基准报告 Top10 表: {n_top} 只 ({'空表' if n_top == 0 else '非空'}) — "
          f"归因: 12-25 大跌日 (上证 -0.72%/涨停 24 vs 跌停 66) 情绪 5 冰点 (早盘 58 回暖 → "
          f"收盘 5 单日反转) → 冰点短路 (设计内, 先例同款)")
    n_am, _ = parse_top10(AM_REPORT)
    print(f"📄 12-25 盘前版 (08:01:50, 已被收盘版留档覆盖链路): Top10 表 {n_am} 只 — "
          f"为 12-25 T+0 窗池, 本日回顾判决 (12-25 深度链空转未跑, 以 12-25 收盘补判)")

    legs = trading_day_verify()
    legs_ok = (legs["weekday"].startswith("周日") and not legs["report_today"]
               and legs["premarket_exit"] == 3 and legs["cron_skip"])
    print(f"\n📅 非交易日核验: weekday={legs['weekday']} | 当日报告="
          f"{'无 ✅(预期)' if not legs['report_today'] else '存在 ❌'} | "
          f"premarket 非交易日退出={legs['premarket_exit']} 次 (预期 3: 07:00/08:25/08:30) | "
          f"cron 跳过记录={'✅' if legs['cron_skip'] else '❌未见'} → "
          f"{'PASS (非交易日链路正常)' if legs_ok else 'FAIL'}")

    # ---- 冻结基准核验 (腾讯周日快照 = 12-25 收盘) ----
    sh = sh_index_quote() or (None, None, None)
    sh_ok = sh[0] == 3557.74 and abs(sh[1] - SH_CLOSE) < 0.01
    print(f"\n📊 冻结基准核验: 上证周日快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3557.74 {SH_CLOSE}% "
          f"→ {'✅一致 (12-25 收盘信息冻结)' if sh_ok else '🔴漂移 (数据源异常, 判决以报告口径为准)'} | "
          f"四均 {MK_FOUR_AVG:+.4f}% (上证{SH_CLOSE}/深成-1.60/创业板-2.18/科创50-2.25) | "
          f"大盘均 {MK_AVG_ALL}% | 涨停 24/跌停 66 · 情绪 5 冰点 / 仓位 0% / 停止交易")

    # ---- 12-25 盘前池 ×10 回顾判决 (T+0 窗 = 12-25 实盘, 12-25 收盘口径) ----
    codes = [p["code"] for p in POOL_1225] + [h["code"] for h in HELD] + [STANDING_TOP1["code"]]
    quotes = tencent_quotes(sorted(set(codes)))
    print(f"\n=== 12-25 盘前池 ×10 判决 Carry-forward (12-26 补判 → 同一冻结数据同判; 腾讯快照复核) ===")
    review = []
    for p in POOL_1225:
        c = p["code"]
        price, chg, ts, prev = quotes.get(c, (None, None, None, None))
        verdict_legs = {
            "pos": (chg or 0) > 0,
            "beat_four": (chg or 0) > MK_FOUR_AVG,
            "beat_sh": (chg or 0) > SH_CLOSE,
            "beat_mkt": (chg or 0) > MK_AVG_ALL,
        }
        stop_broken = price is not None and price < p["stop"]
        row = dict(p, close=price, chg_pct=chg, ts=ts,
                   law_pass_base=verdict_legs["pos"] and verdict_legs["beat_four"]
                   and verdict_legs["beat_sh"] and verdict_legs["beat_mkt"],
                   stop_broken=stop_broken, **verdict_legs)
        review.append(row)
        print(f"  #{p['rank']:>2} {c} {p['name']} 12-25 收 {price} {chg:+.2f}% | "
              f"{'✅' if verdict_legs['pos'] else '❌'}正盈利 "
              f"{'✅' if verdict_legs['beat_four'] else '❌'}胜四均({MK_FOUR_AVG:+.4f}) "
              f"{'✅' if verdict_legs['beat_sh'] else '❌'}胜上证({SH_CLOSE}) "
              f"{'✅' if verdict_legs['beat_mkt'] else '❌'}胜大盘均({MK_AVG_ALL}) "
              f"| 止损 {p['stop']} {'🔴破' if stop_broken else '未破'} | {p['note']}")
    n_pos = sum(1 for r in review if r["pos"])
    mean_chg = round(sum(r["chg_pct"] or 0 for r in review) / len(review), 2)
    n_win = sum(1 for r in review if r["law_pass_base"])
    n_brk = sum(1 for r in review if r["stop_broken"])
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证 {SH_CLOSE:+.2f}% 超额 {mean_chg - SH_CLOSE:+.2f}pp / "
          f"vs 四均 {MK_FOUR_AVG:+.4f}% 超额 {mean_chg - MK_FOUR_AVG:+.2f}pp / vs 大盘均 {MK_AVG_ALL:+.2f}% "
          f"超额 {mean_chg - MK_AVG_ALL:+.2f}pp) | {n_pos}/10 正盈利 | {n_win}/10 全胜出腿 | "
          f"{n_brk}/10 破自身软止损")
    winners = [r["code"] for r in review if r["law_pass_base"]]
    print(f"  → 当日胜出+正盈利: {winners} (启明星辰涨停/宁波韵升/东方通信) — "
          f"教训重演: 池重仓汽车零部件 4 只 (均胜/爱柯迪/旭升/豪能) 全崩 -3.2%~-6.2%, "
          f"板块胜率 75.4% 全库最厚仍挡不住板块级大跌")

    # ---- 12-26 判决 Carry-forward 一致性复核 (读 12-26 JSON 记录 vs 腾讯冻结快照) ----
    carry_agree = []
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261226.json")) as fc:
            cj = json.load(fc)
        carry_map = {r.get("code"): (r.get("close"), r.get("chg_pct"),
                                     r.get("law_pass_base"), r.get("stop_broken"))
                     for r in cj.get("pool_1225_retrospective", {}).get("results", [])}
        for r in review:
            c0 = carry_map.get(r["code"])
            if c0 and r["close"] is not None:
                ok = (abs(c0[0] - r["close"]) < 0.01 and abs(c0[1] - r["chg_pct"]) < 0.01
                      and bool(c0[2]) == bool(r["law_pass_base"])
                      and bool(c0[3]) == bool(r["stop_broken"]))
                r["carry_agree"] = ok
                if ok:
                    carry_agree.append(r["code"])
    except Exception as e:
        print(f"  ⚠️ 12-26 JSON 读取失败: {str(e)[:60]}")
    diff = [r["code"] for r in review if not r.get("carry_agree")]
    print(f"  🔁 12-26 判决一致性复核: {len(carry_agree)}/{len(review)} 一致"
          + ("" if not diff else f" | 差异: {diff}"))

    # ---- 12-24 PM 链 Top1 启明星辰 T+1 窗判决 (12-25 实盘) ----
    qd = next(r for r in review if r["code"] == "002439")
    print(f"\n🏁 12-24 PM 链 Top1 启明星辰 002439 · T+1 窗 (12-25 实盘) 判决 (12-26 Carry-forward 复核): 收 {qd['close']} "
          f"{qd['chg_pct']:+.2f}% 涨停 → {'✅胜出+正盈利兑现' if qd['law_pass_base'] else '❌未兑现'} "
          f"(胜四均 {qd['chg_pct'] - MK_FOUR_AVG:+.2f}pp / 胜上证 {qd['chg_pct'] - SH_CLOSE:+.2f}pp / "
          f"胜大盘均 {qd['chg_pct'] - MK_AVG_ALL:+.2f}pp); 但盘前区间单 15.00-15.40 未触及 "
          f"(12-25 开盘即走强全日未回踩) + 无东财组在途 → **对而未吃** "
          f"(12-24 复盘判 R:R 0.88<1 现价不追, 执行正确, 结果踏空)")

    # ---- 站岗 Top1 岱美股份跟踪判决 (12-25 收盘) ----
    q730 = quotes.get("603730")
    px730, chg730 = (q730[0], q730[1]) if q730 else (None, None)
    brk730 = px730 is not None and px730 < STANDING_TOP1["stop"]
    pnl730 = (px730 / STANDING_TOP1["base"] - 1) * 100 if px730 else None
    print(f"\n🏁 站岗 Top1 岱美股份 603730 (20261222ZZ gid=2481, 买入基准 10.32 = 12-21 收) · "
          f"12-25 收盘跟踪判决: 收 {px730} {chg730:+.2f}% → 浮盈 {pnl730:+.2f}% | "
          f"软止损 {STANDING_TOP1['stop']} {'🔴二次破位' if brk730 else '未破'} "
          f"(12-23 首破 9.99 → 12-24 收 10.28 短暂收复 +2.90% → 12-25 收 {px730} 二次破位, "
          f"低于止损 {(px730 / STANDING_TOP1['stop'] - 1) * 100:+.2f}%) | 目标 {STANDING_TOP1['target']} "
          f"未及 ({(px730 / STANDING_TOP1['target'] - 1) * 100:+.2f}%) → "
          f"**判决「破位即出不死扛」维持, 卖出腿归 daily_v24_sell 12-28 开盘后执行**")

    # ---- P0 冰点守卫 ----
    snap = guard_check()
    guard_pass = not snap["is_ice_point"]
    print(f"\n🛡 P0 冰点守卫 (单一真源 check_ice_point_guard 同口径, 周日以基准报告快照传入): "
          f"12-25 收盘口径 情绪 {SNAP['score']}({SNAP['label']}) 涨停 {SNAP['zt_count']} "
          f"跌停 {SNAP['dt_count']} 仓位 {SNAP['position']*100:.0f}% "
          f"交易建议[{SNAP['trade_advice']}] → is_ice_point={snap['is_ice_point']} "
          f"({'✅守卫放行' if guard_pass else '❌ 冰点不放行 → 短路'}) — "
          f"12-25 早盘 58 回暖单日反转崩至 5, 新冰点 episode 第 1 天")
    print(f"    另重短路腿: 非交易日 (周日) 无 T+0 窗 → 即使守卫放行亦无当日判决窗口, 双重短路")

    # ---- 铁律合成: 守卫冰点短路 + 非交易日 + 基准报告空表 → 0 推荐 ----
    eligible = [r["code"] for r in review
                if r["law_pass_base"] and not r["stop_broken"] and guard_pass]
    print(f"\n=== 逐股深度评分: 官方池 0 只 (基准报告 Top10 空表) → 无新评分对象 "
          f"(12-25 盘前池 ×10 为回顾判决, 深度链未跑不补评分) ===")
    print(f"铁律合格池 (当日胜出+正盈利+未破止损+守卫放行): {eligible if eligible else '[]'}")
    print(f"   行情腿全胜者 {winners} → 但深度评分缺失 (12-25 深度链空转) + P0 冰点守卫拦截 "
          f"(情绪 5 冰点/仓位 0%/停止交易) + 非交易日无窗 → 全部不成立")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261227ZZ")
    print(f"    三重独立归因: ① 基准报告 Top10 表 0 只 (12-25 大跌日情绪 5 冰点 → 设计内冰点短路);")
    print(f"    ② P0 冰点守卫不放行 (快照口径同判, 仓位 0%/停止交易);")
    print(f"    ③ 非交易日 (周日) 无 T+0 窗, 无建组表达窗口 (下一窗 = 12-28 周一 08:01 盘前版)。")
    print(f"    下一动作: 12-28 周一盘前看 ① 情绪是否回暖 (≥60 双闸观察) ② 603730/000657/002414 "
          f"破位执行 + 600428 止盈腿 (daily_v28 以实时价为准) ③ 600150 距止损 +0.7% 贴线观察。")

    # ---- 在途敞口跟踪 (ZZ 腿 9+1 条) ----
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9+1 条, 12-25 收盘判决, 判决「破位即出不死扛」, "
          f"卖出腿归 daily_v24_sell, 12-28 周一开盘后以实时价执行):")
    held_out = []
    for h in HELD + [dict(STANDING_TOP1)]:
        qq = quotes.get(h["code"])
        if not qq:
            continue
        px, chg = qq[0], qq[1]
        brk = px < h["stop"]
        pnl = f", 浮盈 {(px / h['base'] - 1) * 100:+.1f}%" if h.get("base") else ""
        extra = ""
        if h["code"] == "000657":
            extra = " | 🔴破位第 11 天 (12-23 口径第 9 天 + 2 交易日)"
        if h["code"] == "002414":
            extra = (" | 🔴破位第 15 天 (12-23 口径第 13 天 + 2 交易日) — 12-25 +5.95% 反弹仍 "
                     f"收 {px} < 止损 {h['stop']}")
        if h["code"] == "600428":
            hit = px >= 12.75
            extra = (f" | 🎯 目标 12.75 {'已达成断层第 4 天' if hit else '回落未及'} "
                     f"(收 {px} {'超' if hit else '距'}目标 {(px / 12.75 - 1) * 100:+.1f}%)")
        if h["code"] == "600150":
            extra = f" | ⚠️距止损仅 {(px / h['stop'] - 1) * 100:+.1f}% 贴线"
        if h["code"] == "600352":
            extra = " | 前窗 T+0 12-21 +1.55% ✅兑现"
        if h["code"] == "603730":
            extra = " | 🔴二次破位 (12-23 首破 → 12-24 收复 → 12-25 再破)"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(h['code'], h['code'])} {h['code']} "
                f"({h['note']}): 12-25 收 {px} {chg:+.2f}% | 软止损 {h['stop']} "
                f"{'已破' if brk else '未破'} {(px / h['stop'] - 1) * 100:+.1f}%{pnl}{extra}")
        held_out.append(dict(h, close=px, chg_pct=chg, stop_broken=brk))
        print(line)
    n_broken = sum(1 for x in held_out if x["stop_broken"])
    print(f"  → {n_broken}/{len(held_out)} 破位 (603730 二次破/000657 第 11 天/002414 第 15 天), "
          f"600428 止盈断层第 4 天, 600150 贴线 +0.7%")

    # ---- 周日专项核验 (12-26 复盘「周日待验」项) ----
    print(f"\n=== 周日专项核验 (12-26 复盘「周日待验」) ===")
    print(f"  ⏳ 盘中 4 腿 (13:30/14:00/14:30/14:45) + 复盘 4 腿 (21:30/21:35/21:40/21:45) 今日待跑 — "
          f"周日全绿判定归周一 21:35 链扫")
    print(f"  ⚠️ T1卖出 周日 09:32 照跑预期 no-op (账本 0 持仓; is_trading_day 守卫缺失挂账, "
          f"决策权 owner)")
    print(f"  ⚠️ 幽灵处置 (旧批 ~82 笔 / rec_feedback 周末行 ~56 行 / 幽灵 md ×3+) 周日夜零成本窗口 — "
          f"决策权 owner, 本链不越权")

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261227")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        zz_note = {k: v.get("gid") for k, v in hist.items() if k == "20261222ZZ"}
        main_1225 = {k: v.get("gid") for k, v in hist.items() if k == "20261225"}
    except Exception as e:
        occ, latest_gid, n_groups, zz_note, main_1225 = ({"error": str(e)[:60]}, None, 0, {}, {})
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261227* 占用: {occ if occ else '无 (0 推荐日+非交易日不建组, 先例一致)'} | "
          f"20261225 主链组 (gid={main_1225.get('20261225')}) 保留不动 | "
          f"20261222ZZ (gid={zz_note.get('20261222ZZ')}) 保留不动 (卖出腿归 daily_v24_sell)")

    # ---- 胜率库只读核验 ----
    rt = sector_wr_readonly(winners)
    if "error" not in rt:
        print(f"\n📊 板块胜率库只读核验 ({rt['generated']} RecOptimizer 最后刷新, "
              f"12-25/26/27 连续 3 晚夜间刷新缺失, 观察): "
              f"{rt['sectors']} 板块 | 整体 {rt['overall']:.1f}% ({rt['total_records']} 笔)")
        print(f"  样本最厚: {rt['thickest_sample']} | 汽车零部件: {rt['auto_parts']} (12-25 盘前池 "
              f"重仓板块, 当日板块级大跌 — 胜率高≠当日免疫)")
        for row in rt["rows"]:
            print(f"  {row['code']} {NAMES.get(row['code'], row['code'])} 板块[{row['sector']}] "
                  f"{row['win_rate']}")
    else:
        print(f"\n📊 板块胜率库只读核验: 失败 {rt['error']}")

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": BASE_REPORT,
                   "report_note": "无 2026-12-27 当日报告 (周日非交易日, 主链跳过, 12-26 复盘预判「周日预期零动作日」); "
                                  "基准 = 12-25 收盘正式版 (17:01:54, 涨跌幅=12-25 当日收盘口径), "
                                  "Top10 空表 = 12-25 大跌日情绪 5 冰点短路 (设计内, 周末冻结延续); "
                                  "12-26 深度链已同判, 本日 Carry-forward + 腾讯快照一致性复核",
                   "report_size": bsz, "report_mtime": bmt,
                   "report_top10": n_top, "am_report_top10": n_am,
                   "trading_day": False, "session": "weekend_sunday_no_report",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3557.74,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1],
                                                     "consistent": sh_ok}},
                   "pool_1225_carry_forward": {
                       "source": "reports/2026-12-25-选股报告-盘前版.md Top10 ×10",
                       "judged_on": BASE_DATE,
                       "review_type": "12-26 判决 Carry-forward (同一冻结数据同判 + 腾讯快照一致性复核)",
                       "stats": {"mean_chg": mean_chg, "n_pos": n_pos, "n_win": n_win,
                                 "n_stop_broken": n_brk,
                                 "alpha_vs_sh": round(mean_chg - SH_CLOSE, 2),
                                 "alpha_vs_four": round(mean_chg - MK_FOUR_AVG, 2),
                                 "alpha_vs_mkt": round(mean_chg - MK_AVG_ALL, 2)},
                       "winners": winners,
                       "results": [{k: (round(v, 4) if isinstance(v, float) else v)
                                    for k, v in r.items()} for r in review]},
                   "pm_chain_top1_t1_verdict": {
                       "code": "002439", "name": "启明星辰",
                       "deep_1224": 74.3, "rating_1224": "增持",
                       "plan": "盘前区间单 15.00-15.40 止损 14.7 (12-24 PM 链)",
                       "close_1225": qd["close"], "chg_pct_1225": qd["chg_pct"],
                       "law_legs": {"positive_profit": qd["pos"], "beat_four": qd["beat_four"],
                                    "beat_sh": qd["beat_sh"], "beat_mkt_avg": qd["beat_mkt"]},
                       "filled": False,
                       "verdict": ("T+1 窗 12-25 涨停 +9.98% 胜出+正盈利 ✅兑现, 但区间单未触及 "
                                   "(开盘即走强全日未回踩) + 无东财组在途 → 对而未吃; "
                                   "12-24 复盘判 R:R 0.88<1 现价不追, 执行正确, 结果踏空"),
                       "law_pass": qd["law_pass_base"]},
                   "guard": {"snap": snap, "guard_pass": guard_pass,
                             "ice_day_streak_note": "新冰点 episode 第 1 天 (12-25 早盘 58 回暖单日反转崩至 5)"},
                   "sector_winrates_readonly": rt,
                   "standing_top1_verdict": {
                       "code": "603730", "name": "岱美股份",
                       "group": "20261222ZZ (gid=2481)",
                       "close_1225": px730, "chg_pct_1225": chg730, "pnl": round(pnl730, 2),
                       "stop_broken": brk730,
                       "verdict": ("12-24 收 10.28 短暂收复止损上方 → 12-25 收 9.73 -5.35% 二次破位 "
                                   "(< 软止损 10.01, 破 -2.8%), 浮盈 -5.7%; 判决「破位即出不死扛」维持, "
                                   "卖出腿归 daily_v24_sell 12-28 开盘后执行"),
                       "target": STANDING_TOP1["target"]},
                   "held_exposure": held_out,
                   "form_ok_but_guard_blocked": winners,
                   "next_actions": ("12-28 周一盘前: ① 08:01 盘前版情绪是否回暖 (≥60 双闸观察, 冰点先例大概率延续 0 推荐) "
                                    "② 603730/000657/002414 破位执行 + 600428 止盈腿 "
                                    "(daily_v_sell 实时价) ③ 600150 距止损 +0.7% 贴线观察 "
                                    "④ 板块胜率库刷新恢复核查 ⑤ t1sell 周日 09:32 no-op 日志核验 (is_trading_day 守卫缺失挂账)"),
                   "recommend": None, "eligible_pool": eligible, "results": review,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (基准报告空表冰点短路 + 守卫拦截) + 非交易日无窗 → "
                                                "不创建 20261227ZZ; 裸日期组链亦 0 标的不同步",
                                      "groups_20261227_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, snap, legs


if __name__ == "__main__":
    main()
