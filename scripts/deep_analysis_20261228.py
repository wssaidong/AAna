#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-28 (周一·交易日·关键执行日) — 当日报告存在但 Top10 空表 · 0 推荐 · 不建 20261228ZZ
· 12-25 盘前池 ×10 判决 3rd carry-forward · 破位执行窗开盘 (卖出腿归 daily_v24_sell) · 冰点 episode 第 2 天
当日报告 = reports/2026-12-28-选股报告.md (08:01:51 盘前版, 涨跌幅=昨收涨跌幅=12-25 收盘口径):
      Top10 表 **0 只 (空表)** — 12-25 大跌日 (上证 -0.72%/涨停 24 vs 跌停 66) 情绪 5 冰点
      (episode 第 2 天, 周末冻结延续) → 引擎冰点短路 (设计内)
基准 = 12-25 周五收盘 (信息冻结点; 盘前 08:3x 腾讯快照 = 昨收口径/开盘前重置态, 判决以冻结收盘为准):
      上证 3557.74 -0.72% · 深成 -1.60% · 创业板 -2.18% · 科创50 -2.25% → 四均 -1.6875%
      · 大盘平均 -1.29% · 涨停 24/跌停 66 · 情绪 5 冰点 / 仓位 0% / 停止交易
守卫: 当日报告快照 情绪 5 冰点 / 仓位 0% / 涨停 24·跌停 66 (非 fallback) → P0 冰点守卫不放行
      → eligible = [] → 0 推荐 → 不创建东财 20261228ZZ
      双重归因: ① 当日报告 Top10 空表 (冰点短路) ② P0 冰点守卫不放行 (仓位 0%/停止交易);
      今日为交易日有 T+0 窗, 但 0 标的无建组表达 (卖出窗另归 daily_v24_sell)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-28"
BASE_DATE = "2026-12-25"   # K 线末日 / 收盘基准 (周五, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
BASE_REPORT = os.path.join(REPORT_DIR, f"{BASE_DATE}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261228.json")
PREV_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261227.json")
REC_STATE = os.path.expanduser("~/code/AAna/state/recommendations/2026-12-28.json")
RUN_ID = "01a2ba0e-a68f-788b-8d67-3bf1d0ca38d4"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-25 收盘冻结基准 (12-25 报告 17:01:54 头部 + 12-26/12-27 两天腾讯冻结快照双复核一致)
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

# 实持敞口 (ZZ 腿 9+1 条, 止损/买价基准 = 12-25 冻结口径; 破位天计数锚定 12-23 分析口径)
HELD_META = [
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
    """腾讯快照。盘前 (09:15 集合竞价前) = 昨收口径重置态: price=昨收, chg≈0.00。
    返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日核验 (周一: 当日报告存在 + premarket 07:00/08:25/08:30 正常跑 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 28)
    legs = {"weekday": f"周一(wday={d.weekday()})" if d.weekday() == 0 else f"非周一?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "premarket_exits": None, "cron_generated": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exits"] = sum(1 for l in lines if "今日非交易日" in l)
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_generated"] = any(
                ("2026-12-28" in l and "选股报告已生成" in l) for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard 同口径)。盘前以当日报告快照
    (12-25 收盘口径, 涨跌幅=昨收) 传入 sent, 与 12-26/12-27 深度链同判法。"""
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


def sector_wr_readonly(codes):
    """胜率库只读核验 (rec_tuning.json 最后刷新 12-24 20:00, 12-25/26/27 连续 3 晚缺失 — 今晚 20:00 待刷新)。"""
    try:
        with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
            rt = json.load(f)
        stats = rt.get("sector_stats", {})
        sec_of = {"600366": "金属新材料", "600776": "通信传输设备", "002439": "网络安全"}
        rows = []
        for c in codes:
            s = stats.get(sec_of.get(c))
            rows.append({"code": c, "sector": sec_of.get(c),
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


def load_prev_frozen():
    """读 12-27 JSON: 冻结收盘判决 (12-26/12-27 腾讯冻结快照已双复核) 作今日判决基准。"""
    with open(PREV_JSON) as f:
        j = json.load(f)
    pool = j["pool_1225_carry_forward"]["results"]
    held = j["held_exposure"]
    return j, pool, held


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周一·交易日·关键执行日, 信息基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    tsz = os.path.getsize(TODAY_REPORT)
    tmt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {tsz} 字节 | 修改: {tmt} (08:01:51 盘前版, 涨跌幅=昨收涨跌幅=12-25 收盘口径)")
    n_top, top_rows = parse_top10(TODAY_REPORT)
    print(f"   当日报告 Top10 表: {n_top} 只 ({'空表' if n_top == 0 else '非空'}) — "
          f"归因: 12-25 大跌日 (上证 -0.72%/涨停 24 vs 跌停 66) 情绪 5 冰点 (episode 第 2 天, "
          f"周末冻结延续) → 冰点短路 (设计内)")
    bsz = os.path.getsize(BASE_REPORT)
    print(f"📄 基准报告: {BASE_REPORT} | {bsz} 字节 (12-25 17:01:54 收盘正式版, 同 12-26/27 深度链基准)")
    n_base, _ = parse_top10(BASE_REPORT)
    print(f"   基准报告 Top10 表: {n_base} 只 (空表, 与当日报告同因)")

    legs = trading_day_verify()
    legs_ok = (legs["weekday"].startswith("周一") and legs["report_today"]
               and legs["premarket_exits"] == 0 and legs["cron_generated"])
    print(f"\n📅 交易日核验: weekday={legs['weekday']} | 当日报告="
          f"{'存在 ✅' if legs['report_today'] else '缺失 ❌'} | "
          f"premarket 非交易日退出={legs['premarket_exits']} 次 (预期 0, 07:00/08:25/08:30 正常跑) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} → "
          f"{'PASS (交易日链路正常)' if legs_ok else 'FAIL'}")

    # ---- 盘前子Agent 08:30 简报推荐记录 (子链路, 不入深度链) ----
    try:
        rec = json.load(open(REC_STATE))
        n_rec = len(rec.get("recommended_stocks", []))
        rec_codes = [r["code"] for r in rec.get("recommended_stocks", [])][:8]
        print(f"\n📋 盘前子Agent 08:30 简报: 情绪[{rec.get('sentiment')}] {rec.get('market_prediction')} | "
              f"推荐记录 {n_rec} 只 {rec_codes} — 子Agent 链路非官方 Top10 "
              f"(官方报告空表+冰点守卫优先), 不入深度链评分对象")
    except Exception as e:
        print(f"\n📋 盘前子Agent 简报: 读取失败 {str(e)[:60]}")

    # ---- 冻结基准核验 (盘前腾讯快照 = 昨收口径/重置态 vs 报告口径) ----
    sh = sh_index_quote() or (None, None, None)
    frozen_ok = sh[0] == 3557.74 and abs((sh[1] or 0) - SH_CLOSE) < 0.01
    preopen_ok = sh[0] == 3557.74 and abs(sh[1] or 0) < 0.01
    if frozen_ok:
        live_state = "frozen (12-25 收盘涨跌幅保留)"
    elif preopen_ok:
        live_state = "pre-open reset (昨收口径, 涨跌幅归零 — 开盘前重置态)"
    else:
        live_state = "漂移?! (数据源异常, 判决以冻结收盘口径为准)"
    print(f"\n📊 冻结基准核验: 上证盘前快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3557.74 {SH_CLOSE}% "
          f"→ 状态: {live_state}")
    print(f"    四均 {MK_FOUR_AVG:+.4f}% (上证{SH_CLOSE}/深成-1.60/创业板-2.18/科创50-2.25) | "
          f"大盘均 {MK_AVG_ALL}% | 涨停 24/跌停 66 · 情绪 5 冰点 / 仓位 0% / 停止交易 — "
          f"判决统一以 12-25 收盘冻结口径 (12-26/27 已双复核)")

    # ---- 12-25 盘前池 ×10 判决 3rd carry-forward (冻结收盘口径, 与 12-27 JSON 一致性复核) ----
    prev_j, prev_pool, prev_held = load_prev_frozen()
    prev_map = {r["code"]: r for r in prev_pool}
    print(f"\n=== 12-25 盘前池 ×10 判决 3rd Carry-forward (12-26 补判 → 12-27 复核 → 本日 3rd; "
          f"同一冻结收盘数据同判) ===")
    review = []
    for p0 in prev_pool:
        c = p0["code"]
        price, chg = p0["close"], p0["chg_pct"]     # 12-25 冻结收盘 (两天前已双复核)
        verdict_legs = {
            "pos": (chg or 0) > 0,
            "beat_four": (chg or 0) > MK_FOUR_AVG,
            "beat_sh": (chg or 0) > SH_CLOSE,
            "beat_mkt": (chg or 0) > MK_AVG_ALL,
        }
        stop_broken = price is not None and price < p0["stop"]
        carry_agree = (bool(verdict_legs["pos"] and verdict_legs["beat_four"]
                            and verdict_legs["beat_sh"] and verdict_legs["beat_mkt"])
                       == bool(p0["law_pass_base"]) and stop_broken == bool(p0["stop_broken"]))
        row = {"code": c, "name": p0["name"], "rank": p0["rank"], "stop": p0["stop"],
               "sector": p0.get("sector"), "close": price, "chg_pct": chg,
               "law_pass_base": verdict_legs["pos"] and verdict_legs["beat_four"]
               and verdict_legs["beat_sh"] and verdict_legs["beat_mkt"],
               "stop_broken": stop_broken, "carry_agree": carry_agree, **verdict_legs}
        review.append(row)
        print(f"  #{p0['rank']:>2} {c} {p0['name']} 12-25 收 {price} {chg:+.2f}% | "
              f"{'✅' if verdict_legs['pos'] else '❌'}正盈利 "
              f"{'✅' if verdict_legs['beat_four'] else '❌'}胜四均({MK_FOUR_AVG:+.4f}) "
              f"{'✅' if verdict_legs['beat_sh'] else '❌'}胜上证({SH_CLOSE}) "
              f"{'✅' if verdict_legs['beat_mkt'] else '❌'}胜大盘均({MK_AVG_ALL}) "
              f"| 止损 {p0['stop']} {'🔴破' if stop_broken else '未破'} | "
              f"{'🔁一致' if carry_agree else '🔁差异?!'}")
    n_pos = sum(1 for r in review if r["pos"])
    mean_chg = round(sum(r["chg_pct"] or 0 for r in review) / len(review), 2)
    n_win = sum(1 for r in review if r["law_pass_base"])
    n_brk = sum(1 for r in review if r["stop_broken"])
    n_agree = sum(1 for r in review if r["carry_agree"])
    winners = [r["code"] for r in review if r["law_pass_base"]]
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证超额 {mean_chg - SH_CLOSE:+.2f}pp / vs 四均 "
          f"{mean_chg - MK_FOUR_AVG:+.2f}pp) | {n_pos}/10 正盈利 | {n_win}/10 全胜出腿 | "
          f"{n_brk}/10 破自身软止损 | 与 12-27 JSON 一致性 {n_agree}/{len(review)}")
    print(f"  → 当日胜出+正盈利: {winners} (启明星辰涨停/宁波韵升/东方通信)")

    # ---- 12-24 PM 链 Top1 启明星辰 T+1 窗判决 (carry) ----
    qd = next(r for r in review if r["code"] == "002439")
    print(f"\n🏁 12-24 PM 链 Top1 启明星辰 002439 · T+1 窗 (12-25 实盘) 判决 carry: 收 {qd['close']} "
          f"{qd['chg_pct']:+.2f}% 涨停 → {'✅胜出+正盈利兑现' if qd['law_pass_base'] else '❌未兑现'}; "
          f"区间单 15.00-15.40 未触及 + 无东财组在途 → **对而未吃** (维持)")

    # ---- 站岗 Top1 岱美股份跟踪判决 (12-25 收盘) + 今日卖出窗 ----
    h730 = next(h for h in prev_held if h["code"] == "603730")
    px730, chg730 = h730["close"], h730["chg_pct"]
    brk730 = px730 < STANDING_TOP1["stop"]
    pnl730 = (px730 / STANDING_TOP1["base"] - 1) * 100
    print(f"\n🏁 站岗 Top1 岱美股份 603730 (20261222ZZ gid=2481, 买入基准 10.32 = 12-21 收) · "
          f"12-25 收盘判决: 收 {px730} {chg730:+.2f}% → 浮盈 {pnl730:+.2f}% | "
          f"软止损 {STANDING_TOP1['stop']} {'🔴二次破位' if brk730 else '未破'} | "
          f"目标 {STANDING_TOP1['target']} 未及 → **判决「破位即出不死扛」维持, "
          f"卖出腿归 daily_v24_sell 今日 09:30 开盘后以实时价执行**")

    # ---- P0 冰点守卫 ----
    snap = guard_check()
    guard_pass = not snap["is_ice_point"]
    print(f"\n🛡 P0 冰点守卫 (单一真源 check_ice_point_guard 同口径, 以当日报告快照传入): "
          f"12-25 收盘口径 情绪 {SNAP['score']}({SNAP['label']}) 涨停 {SNAP['zt_count']} "
          f"跌停 {SNAP['dt_count']} 仓位 {SNAP['position']*100:.0f}% "
          f"交易建议[{SNAP['trade_advice']}] → is_ice_point={snap['is_ice_point']} "
          f"({'✅守卫放行' if guard_pass else '❌ 冰点不放行 → 短路'}) — "
          f"冰点 episode 第 2 天 (12-25 早盘 58 回暖单日反转崩至 5 → 周末冻结延续)")

    # ---- 铁律合成: 报告空表 + 守卫冰点短路 → 0 推荐 ----
    eligible = [r["code"] for r in review
                if r["law_pass_base"] and not r["stop_broken"] and guard_pass]
    print(f"\n=== 逐股深度评分: 官方池 0 只 (当日报告 Top10 空表) → 无新评分对象 ===")
    print(f"铁律合格池 (当日胜出+正盈利+未破止损+守卫放行): {eligible if eligible else '[]'}")
    print(f"   行情腿全胜者 {winners} → 但深度评分缺失 (12-25 深度链空转) + P0 冰点守卫拦截 "
          f"(情绪 5 冰点/仓位 0%/停止交易) → 全部不成立")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261228ZZ")
    print(f"    双重独立归因: ① 当日报告 Top10 表 0 只 (12-25 大跌日情绪 5 冰点 → 设计内冰点短路, "
          f"episode 第 2 天);")
    print(f"    ② P0 冰点守卫不放行 (当日报告快照同判, 仓位 0%/停止交易)。")
    print(f"    注: 今日为交易日有 T+0 窗, 但 0 标的无建组表达 (非交易日腿不适用); "
          f"卖出窗另归 daily_v24_sell 09:32。")

    # ---- 在途敞口执行观察 (ZZ 腿 9+1 条, 12-25 冻结判决; 今日 = 破位执行窗) ----
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9+1 条, 12-25 冻结判决, 「破位即出不死扛」, "
          f"卖出腿归 daily_v24_sell 今日开盘后以实时价执行):")
    held_out = []
    for h in HELD_META + [dict(STANDING_TOP1)]:
        ph = next((x for x in prev_held if x["code"] == h["code"]), None)
        if not ph:
            continue
        px, chg = ph["close"], ph["chg_pct"]
        brk = px < h["stop"]
        pnl = f", 浮盈 {(px / h['base'] - 1) * 100:+.1f}%" if h.get("base") else ""
        extra = ""
        if h["code"] == "000657":
            extra = (" | 🔴破位第 11 天 (12-25 口径) — 今日开盘执行 = 破位后第 12 个交易日, "
                     "止损挂账最深之一")
        if h["code"] == "002414":
            extra = (" | 🔴破位第 15 天 (12-25 口径) — 今日开盘执行 = 破位后第 16 个交易日 "
                     "(12-25 +5.95% 反弹仍收 10.50 < 10.84)")
        if h["code"] == "600428":
            extra = (" | 🎯 目标 12.75 已达成 → 止盈断层今日第 5 天 (收 13.77 超目标 +8.0%, "
                     "浮盈 +15.0%), 止盈腿今日执行")
        if h["code"] == "600150":
            extra = f" | ⚠️距止损仅 {(px / h['stop'] - 1) * 100:+.1f}% 贴线 — 今日开盘重点观察"
        if h["code"] == "600352":
            extra = " | 前窗 T+0 12-21 +1.55% ✅兑现"
        if h["code"] == "603730":
            extra = " | 🔴二次破位 — 今日卖出腿执行标的 (daily_v24_sell)"
        held_out.append(dict(h, close=px, chg_pct=chg, stop_broken=brk))
        print(f"   {'🔴' if brk else '✅'} {NAMES.get(h['code'], h['code'])} {h['code']} "
              f"({h['note']}): 12-25 收 {px} {chg:+.2f}% | 软止损 {h['stop']} "
              f"{'已破' if brk else '未破'} {(px / h['stop'] - 1) * 100:+.1f}%{pnl}{extra}")
    n_broken = sum(1 for x in held_out if x["stop_broken"])
    print(f"  → {n_broken}/{len(held_out)} 破位待执行 (603730 二次破/000657 第 11 天/002414 第 15 天), "
          f"600428 止盈断层第 5 天, 600150 贴线 +0.7% — 今日为 12-26/27 复盘预判的「关键执行日」")

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261228")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        main_1225 = {k: v.get("gid") for k, v in hist.items() if k == "20261225"}
    except Exception as e:
        occ, latest_gid, n_groups, main_1225 = ({"error": str(e)[:60]}, None, 0, {})
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261228* 占用: {occ if occ else '无 (0 推荐日不建组, 先例一致)'} | "
          f"20261225 主链组 (gid={main_1225.get('20261225')}) 保留不动 "
          f"(注: groups.json 12-28 08:01 刷新后仅存 20261225 一组, 旧组已归档 .bak — 清理链动作)")

    # ---- 胜率库只读核验 ----
    rt = sector_wr_readonly(winners)
    if "error" not in rt:
        print(f"\n📊 板块胜率库只读核验 ({rt['generated']} RecOptimizer 最后刷新, "
              f"12-25/26/27 连续 3 晚夜间刷新缺失 — 今晚 20:00 待刷新核查, 若再缺 = 连续 4 晚): "
              f"{rt['sectors']} 板块 | 整体 {rt['overall']:.1f}% ({rt['total_records']} 笔)")
        print(f"  样本最厚: {rt['thickest_sample']} | 汽车零部件: {rt['auto_parts']} "
              f"(12-25 盘前池重仓板块当日板块级大跌 — 胜率高≠当日免疫, 教训维持)")
        for row in rt["rows"]:
            print(f"  {row['code']} {NAMES.get(row['code'], row['code'])} 板块[{row['sector']}] "
                  f"{row['win_rate']}")
    else:
        print(f"\n📊 板块胜率库只读核验: 失败 {rt['error']}")

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": TODAY_REPORT,
                   "report_note": "当日报告存在 (08:01:51 盘前版, 涨跌幅=昨收涨跌幅=12-25 收盘口径), "
                                  "Top10 空表 0 只 = 12-25 大跌日情绪 5 冰点短路 (episode 第 2 天, "
                                  "周末冻结延续, 设计内); 基准同 12-26/27 = 12-25 收盘正式版",
                   "report_size": tsz, "report_mtime": tmt,
                   "report_top10": n_top, "base_report_top10": n_base,
                   "trading_day": True, "session": "premarket_trading_day_key_exec",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "premarket_subagent": {"rec_file": REC_STATE, "n_recs": n_rec,
                                          "codes": rec_codes,
                                          "note": "子Agent 链路非官方 Top10, 不入深度链评分对象"},
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3557.74,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1],
                                                     "state": live_state,
                                                     "frozen_consistent": frozen_ok}},
                   "pool_1225_carry_forward_3rd": {
                       "source": "12-26/12-27 JSON 冻结收盘判决 (腾讯冻结快照双复核)",
                       "judged_on": BASE_DATE,
                       "review_type": "3rd Carry-forward (同一冻结数据同判 + 与 12-27 JSON 一致性复核)",
                       "stats": {"mean_chg": mean_chg, "n_pos": n_pos, "n_win": n_win,
                                 "n_stop_broken": n_brk,
                                 "alpha_vs_sh": round(mean_chg - SH_CLOSE, 2),
                                 "alpha_vs_four": round(mean_chg - MK_FOUR_AVG, 2),
                                 "alpha_vs_mkt": round(mean_chg - MK_AVG_ALL, 2)},
                       "winners": winners, "carry_agree": f"{n_agree}/{len(review)}",
                       "results": [{k: (round(v, 4) if isinstance(v, float) else v)
                                    for k, v in r.items()} for r in review]},
                   "pm_chain_top1_t1_verdict_carry": {
                       "code": "002439", "name": "启明星辰",
                       "close_1225": qd["close"], "chg_pct_1225": qd["chg_pct"],
                       "law_pass": qd["law_pass_base"], "filled": False,
                       "verdict": "T+1 窗涨停胜出兑现但区间单未触及 → 对而未吃 (维持)"},
                   "guard": {"snap": snap, "guard_pass": guard_pass,
                             "ice_day_streak_note": "冰点 episode 第 2 天 (12-25 第 1 天)"},
                   "sector_winrates_readonly": rt,
                   "standing_top1_verdict": {
                       "code": "603730", "name": "岱美股份",
                       "group": "20261222ZZ (gid=2481)",
                       "close_1225": px730, "chg_pct_1225": chg730, "pnl": round(pnl730, 2),
                       "stop_broken": brk730,
                       "verdict": ("二次破位维持; 卖出腿归 daily_v24_sell 12-28 开盘后以实时价执行 — "
                                   "今日为判决-执行断层收敛日"),
                       "target": STANDING_TOP1["target"]},
                   "held_exposure": held_out,
                   "form_ok_but_guard_blocked": winners,
                   "next_actions": ("今日盘中: ① 09:30 开盘后 daily_v24_sell 执行 603730 卖出 + 000657/002414 "
                                    "破位腿 + 600428 止盈腿 ② 600150 距止损 +0.7% 贴线观察 ③ 盘中 4 腿 "
                                    "(13:30-14:45) 情绪回暖观察; 今晚: ④ 20:00 RecOptimizer 刷新核查 "
                                    "(连续 3 晚缺失, 再缺=4) ⑤ 21:30 复盘链扫 (卖出腿执行核验 + 12-25 零快照 "
                                    "异常周一复验) ⑥ 幽灵处置 (旧批 ~82 笔/rec ghost ~56 行/幽灵 md) 决策权 "
                                    "owner; 明日 12-29: ⑦ 08:01 报告情绪 episode 第 3 天观察 ⑧ 跨元旦周末 "
                                    "(01-02/03) 三件套窗口风险 ⚠️"),
                   "recommend": None, "eligible_pool": eligible, "results": review,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (当日报告空表冰点短路 + 守卫拦截) → 不创建 "
                                                "20261228ZZ; 交易日有窗但 0 标的无建组表达; "
                                                "groups 预检 20261228* 无占用",
                                      "groups_20261228_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, snap, legs


if __name__ == "__main__":
    main()
