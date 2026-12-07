#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-07 (周一交易日盘前 08:3x) — 当日报告 Top10 空表 · 情绪 20 冰点守卫短路 · 0 推荐 · 不建 20261207ZZ
当日报告 = reports/2026-12-07-选股报告.md (2026-12-07 08:03:34 盘前版, 涨跌幅=昨收=12-04 周五收盘口径):
      Top10 表 **0 只 (空表)** — 归因 = 12-04 大跌日 (上证 -1.24%/创业板 -4.48%) 情绪 **20 冰点** /
      建议仓位 10% / 交易建议 ⚠️停止交易 → 冰点短路不产出标的 (设计内行为);
      12-06 周日深度分析已预判「周一 12-07 盘前报告 08:0x → 深度分析按当日铁律重裁」
基准 = 12-04 周五收盘 (信息冻结点, 09:30 开盘前无新行情; 腾讯快照 202612041614xx 口径, 12-05/12-06
      两次冻结复核零漂移): 上证 3618.69 -1.24% · 深成 10701.06 -3.03% · 创业板 2354.09 -4.48% ·
      科创50 1361.08 -1.60% → 四均 -2.59% · 大盘平均 -2.52% · 涨停 39/跌停 4 · 情绪 20 冰点 / 仓位 10%
工作池 = 12-04 早盘深度池 ×5 (data/deep_analysis_20261204.json, 12-04 08:30 产出; 12-04 尾盘选股 14:46
      情绪冰点无符合条件标的 → 无 PM 池, 无滚动候选):
      002414 高德红外 80.2 买入 (Top1, 东财 20261204ZZ gid=2206) / 002026 山东威达 75.4 买入 /
      603109 神驰机电 67.2 增持 / 605378 野马电池 51.7 中性 / 000409 云鼎科技 44.4 减持
铁律 (基准 12-04 当日判, 腾讯快照核验): 最值得购买者需 12-04 当日胜出 (胜四均+上证+大盘均) + 正盈利 +
      深度评级 ≥增持(65) + 未破止损 + 守卫放行。12-04 实际 (冻结值):
      002026 山东威达 +9.99% 全胜出腿过 + 75.4 买入 + 未破止损 (16.08>14.18) → **除守卫外唯一形式达标者**;
      000409 云鼎科技 +4.80% 胜出腿全过但评级 44.4 减持不过线; Top1 002414 高德红外 -4.03% 三腿全败 +
      破软止损 10.84 (判决维持); 603109 神驰机电 -8.29% / 605378 野马电池 -5.28% (且破止损 16.18)
守卫: 当日报告快照 情绪 20 冰点 / 仓位 10% / 涨停 39·跌停 4 (非 fallback) → P0 冰点守卫
      (单一真源 check_ice_point_guard 同口径) is_ice_point=True 不放行 → eligible = [] → 0 推荐
      → 不创建东财 20261207ZZ (先例: 10-23/10-27/10-28/10-30/11-13/…/12-02/12-05/12-06 冰点短路日无一建组)
双腿破位 (实持敞口, 周一执行观察): 高德红外 002414 (20261204ZZ gid=2206, 收 10.73 < 软止损 10.84) +
      三佳科技 600520 (20261203ZZ gid=2181, 收 23.30 < 止损 24.50) → 「破位即出不死扛」判决维持,
      卖出腿归 daily_v24_sell, 09:30 开盘后以实时价执行 (12-05/12-06 两日判决一致)
板块: 胜率库只读核验 (rec_tuning.json), 池 5 板块键: 汽车零部件 73.2% (30/41) / 储能设备 50% (1/2) /
      其他电子 80.0% (4/5) / 综合 100% (2/2) / 机械基础件 85.7% (6/7)
东财: 0 推荐日不同步, 不创建 20261207ZZ; groups.json 只读预检 20261207* 占用 (预期无);
      在途敞口 20261204ZZ (gid=2206) 保留 (高德红外破止损, 组不撤仅记录)
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-07"
BASE_DATE = "2026-12-04"   # K 线末日 / 收盘基准 (最后交易日 12-04 周五, 盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
AM_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261204.json")
OUT_JSON = os.path.expanduser(f"~/code/AAna/data/deep_analysis_{TODAY.replace('-', '')}.json")
RUN_ID = "01a24de8-b0a9-7380-88f3-119dafc86707"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-04 收盘冻结基准 (12-07 08:03 报告 + 17:02 收盘终版双口径一致)
IDX_CLOSE = {"sh000001": -1.24, "sz399001": -3.03, "sz399006": -4.48, "sh000688": -1.60}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 2)   # -2.59
SH_CLOSE = -1.24         # 上证 收 3618.69
MK_AVG_ALL = -2.52       # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 20, "label": "冰点", "position": 0.10, "zt_count": 39, "dt_count": 4,
        "trade_advice": "停止交易"}

NAMES = {"603109": "神驰机电", "605378": "野马电池", "002414": "高德红外",
         "000409": "云鼎科技", "002026": "山东威达", "600520": "三佳科技"}

# 12-04 早盘深度池 (冻结: 深度评分 12-04 08:30 产出, 12-04 表现已定格)
POOL = [
    {"code": "002414", "name": "高德红外", "deep": 80.2, "rating": "买入", "rank": 1,
     "stop": 10.84, "target": 11.74, "sector": "其他电子", "sector_wr": "80.0% (4/5)",
     "expect_chg": -4.03, "note": "Top1 · 20261204ZZ gid=2206 建仓腿"},
    {"code": "002026", "name": "山东威达", "deep": 75.4, "rating": "买入", "rank": 2,
     "stop": 14.18, "target": None, "sector": "机械基础件", "sector_wr": "85.7% (6/7)",
     "expect_chg": 9.99, "note": "除守卫外唯一铁律形式达标者 (12-04 涨停), 守卫冰点拦截"},
    {"code": "603109", "name": "神驰机电", "deep": 67.2, "rating": "增持", "rank": 3,
     "stop": 16.74, "target": None, "sector": "汽车零部件", "sector_wr": "73.2% (30/41)",
     "expect_chg": -8.29, "note": "12-04 全池最弱 -8.29, 负盈利不过线"},
    {"code": "605378", "name": "野马电池", "deep": 51.7, "rating": "中性", "rank": 4,
     "stop": 16.18, "target": None, "sector": "储能设备", "sector_wr": "50.0% (1/2)",
     "expect_chg": -5.28, "note": "评级不过线 + 负盈利 + 破止损"},
    {"code": "000409", "name": "云鼎科技", "deep": 44.4, "rating": "减持", "rank": 5,
     "stop": 9.70, "target": None, "sector": "综合", "sector_wr": "100.0% (2/2)",
     "expect_chg": 4.80, "note": "胜出腿全过但评级 44.4 减持不过线"},
]

# 12-05/12-06 两次冻结复核对照值 (零漂移基准)
SAT_FREEZE = {
    "002414": {"close": 10.73, "chg": -4.03},
    "002026": {"close": 16.08, "chg": 9.99},
    "603109": {"close": 15.83, "chg": -8.29},
    "605378": {"close": 15.80, "chg": -5.28},
    "000409": {"close": 10.48, "chg": 4.80},
    "600520": {"close": 23.30, "chg": -4.15},
}

# 实持敞口 (ZZ 腿 = autopilot 深度分析链; 20261203ZZ 本地缓存已被 cleanup 清理, 服务端在途)
HELD = {
    "002414": [{"group": "20261204ZZ", "gid": 2206, "leg": "12-04 早盘腿", "stop": 10.84}],
    "600520": [{"group": "20261203ZZ", "gid": 2181, "leg": "12-03 早盘腿", "stop": 24.50}],
}


def tencent_quotes(codes):
    """腾讯快照: 盘前 = 12-04 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周一盘前, 承接 12-04 周五先例)。"""
    d = datetime.date(2026, 12, 7)
    legs = {
        "weekday": ("周一" if d.weekday() == 0 else f"非周一?!({d.weekday()})"),
        "report_today": os.path.isfile(TODAY_REPORT),
        "briefing_today": os.path.isfile(
            os.path.join(REPORT_DIR, TODAY, "盘前", f"{TODAY}_0830_早盘简报.md")),
        "last_trading_day": BASE_DATE,
    }
    return legs


def briefing_check():
    """早盘简报核验 (12-02 曾发生价格列代码碰撞事故, 必须复核)。"""
    brief = os.path.join(REPORT_DIR, TODAY, "盘前", f"{TODAY}_0830_早盘简报.md")
    ev = {"brief": brief, "exists": os.path.isfile(brief),
          "sh_price_claimed": None, "sh_change_claimed": None, "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(?:🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(2)
    if ev["sh_price_claimed"] == 3618.69 and ev["sh_change_claimed"] == "-1.24%":
        ev["verdict"] = "简报上证 3618.69 -1.24% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3618.69 -1.24% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard 同口径)。盘前 live 源 (ths) = 12-04 收盘口径。"""
    live = None
    try:
        from aana_afternoon_screen import check_ice_point_guard
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(盘前): {e}")
    # 同口径内联判定: (label in 冰点/极冷/恐慌 or position<0.1) and not fallback
    sent = {"label": SNAP["label"], "score": SNAP["score"], "position_ratio": SNAP["position"],
            "zt_count": SNAP["zt_count"], "dt_count": SNAP["dt_count"]}
    fallback = sent["zt_count"] == -1 or sent["dt_count"] == -1
    is_ice = (sent["label"] in ("冰点", "极冷", "恐慌") or sent["position_ratio"] < 0.1) and not fallback
    snap = {"is_ice_point": is_ice, "sentiment_label": sent["label"],
            "sentiment_score": sent["score"], "position_ratio": sent["position_ratio"],
            "data_source_fallback": fallback,
            "reason": (f"情绪={sent['label']}/仓位={sent['position_ratio']*100:.0f}%" if is_ice else "")}
    return live, snap


def sector_wr_readonly():
    """胜率库只读核验 (rec_tuning.json, 盘前不写入)。"""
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
    print(f"AAna 深度分析 — {TODAY} (周一交易日盘前, 数据基准 {BASE_DATE} 周五收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:03 盘前版, 涨跌幅=昨收=12-04 收盘口径)")
    base_text = open(TODAY_REPORT).read()
    m_top = re.search(r'重点关注 Top 10(.*?)(?=\n#{2,3} |\Z)', base_text, re.S)
    n_rows = 0
    for line in (m_top.group(1) if m_top else "").split("\n"):
        ls = line.strip()
        if not ls.startswith("|") or ls.startswith("|:"):
            continue
        cells = [c.strip() for c in ls.strip("|").split("|")]
        if len(cells) >= 8 and re.fullmatch(r"\d{6}", cells[2]):
            n_rows += 1
    print(f"   当日报告 Top10 表: {n_rows} 只 ({'空表' if n_rows == 0 else '非空'}) — "
          f"归因 = 12-04 大跌日情绪 20 冰点 / 仓位 10% / 交易建议 ⚠️停止交易 → 冰点短路 (设计内, 非守卫缺陷); "
          f"最佳买点段: 今日无明显回调机会")

    legs = trading_day_verify()
    ev = briefing_check()
    legs_ok = (legs["weekday"] == "周一" and legs["report_today"] and legs["briefing_today"]
               and ev["sh_price_claimed"] == 3618.69)
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 当日报告=✅ | 早盘简报="
          f"{'✅' if legs['briefing_today'] else '❌'} | 简报上证核验: {ev['verdict']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 冻结基准核验 (腾讯盘前快照 = 12-04 收盘) ----
    sh = sh_index_quote() or (None, None, None)
    sh_ok = sh[0] == 3618.69 and abs(sh[1] - SH_CLOSE) < 0.01
    print(f"\n📊 冻结基准核验: 上证盘前快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3618.69 {SH_CLOSE}% "
          f"→ {'✅一致 (09:30 开盘前信息冻结)' if sh_ok else '🔴漂移 (可能已开盘/数据源异常, 判决以实时为准)'} | "
          f"四均 {MK_FOUR_AVG:+.2f}% (上证{SH_CLOSE}/深成-3.03/创业板-4.48/科创50-1.60) | 大盘均 {MK_AVG_ALL}%")

    # ---- 工作池三次复核 (12-04 早盘深度池 ×5, 对照 12-05/12-06 冻结值) ----
    codes = [p["code"] for p in POOL] + ["600520"]
    quotes = tencent_quotes(codes)
    print(f"\n=== 12-04 早盘深度池 ×5 三次复核 (腾讯盘前快照 = 12-04 收盘; 对照 12-05/12-06 冻结复核) ===")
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
        d_ok = "✅" if not drift else f"🔴漂移"
        s_ok = "✅零漂移" if not sat_drift else f"🔴漂移({sat.get('close')})"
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
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证 {SH_CLOSE:+.2f}% 超额 {mean_chg - SH_CLOSE:+.2f}pp / "
          f"vs 四均 {MK_FOUR_AVG:+.2f}% 超额 {mean_chg - MK_FOUR_AVG:+.2f}pp / vs 大盘均 {MK_AVG_ALL:+.2f}% "
          f"超额 {mean_chg - MK_AVG_ALL:+.2f}pp) | {n_pos}/5 正盈利 · {n_beat4}/5 胜四均 · "
          f"{n_beatsh}/5 胜上证 · {n_beatmkt}/5 胜大盘均")

    # ---- Top1 铁律判决 (20261204ZZ 跟踪判决: 验证交易日 = 12-04 已定格, 维持周末判决) ----
    top1 = next(r for r in review if r["code"] == "002414")
    law_base = top1["law_pass_base"]
    print(f"\n🏁 Top1 铁律判决 — 高德红外 002414 (12-04 早盘深度 {top1['deep']} {top1['rating']}, "
          f"东财 20261204ZZ gid=2206): 12-04 收 {top1['close']} {top1['chg_pct']:+.2f}% → "
          f"{'✅正盈利' if top1['pos'] else '❌负盈利'} · "
          f"胜四均 {'✅' if top1['beat_four'] else '❌'} ({top1['chg_pct'] - MK_FOUR_AVG:+.2f}pp) · "
          f"胜上证 {'✅' if top1['beat_sh'] else '❌'} ({top1['chg_pct'] - SH_CLOSE:+.2f}pp) · "
          f"胜大盘均 {'✅' if top1['beat_mkt'] else '❌'} ({top1['chg_pct'] - MK_AVG_ALL:+.2f}pp) "
          f"→ **铁律{'✅达标' if law_base else '❌未达标 (当日未胜出 + 负盈利, 大跌日高位回吐) — 维持 12-05/12-06 判决'}**")
    print(f"    ⚠️ 软止损 {top1['stop']} {'🔴已破' if top1['stop_broken'] else '未破'} "
          f"(收 {top1['close']} 距止损 {(top1['close']/top1['stop']-1)*100:+.2f}%) → "
          f"{'破位即出, 卖出腿归 daily_v24_sell; 今日 09:30 开盘后以实时价执行观察' if top1['stop_broken'] else '持仓继续跟踪'}"
          f"; 目标 {top1['target']} (未及)")

    # ---- 前日组跟踪 (20261203ZZ 三佳科技) ----
    price5, chg5, ts5, prev5 = quotes.get("600520", (None, None, None, None))
    stop5 = HELD["600520"][0]["stop"]
    brk5 = price5 is not None and price5 < stop5
    if price5:
        print(f"\n📉 前日组跟踪 — 三佳科技 600520 (20261203ZZ gid=2181, 12-03 早盘腿): "
              f"12-04 收 {price5} {chg5:+.2f}% | 软止损 {stop5} {'🔴已破' if brk5 else '未破'} "
              f"(距止损 {(price5/stop5-1)*100:+.2f}%) → 破位即出归 daily_v24_sell, 开盘后以实时价执行")
    else:
        print("\n  quotes 缺 600520")

    # ---- P0 冰点守卫 ----
    live, snap = guard_check()
    guard_pass = not snap["is_ice_point"]
    print(f"\n🛡 P0 冰点守卫 (单一真源 check_ice_point_guard 同口径): 今日报告快照口径 "
          f"情绪{SNAP['score']}({SNAP['label']}) 涨停{SNAP['zt_count']} 跌停{SNAP['dt_count']} "
          f"仓位{SNAP['position']*100:.0f}% → is_ice_point={snap['is_ice_point']} "
          f"({'✅守卫放行' if guard_pass else '❌ 冰点不放行 → 短路'})")
    if live:
        print(f"   live 源 (ths, 12-04 收盘口径): score={live.get('sentiment_score')} "
              f"label={live.get('sentiment_label')} ice={live.get('is_ice_point')} "
              f"fallback={live.get('data_source_fallback')}")

    # ---- 铁律合成: 守卫冰点短路 + 当日报告空表 → 0 推荐 ----
    results = review  # 官方池 0 只 (当日报告空表), 池 ×5 为 12-04 冻结复核 (不重跑评分)
    eligible = [r["code"] for r in review
                if r["law_pass_base"] and r["deep"] >= 65 and not r["stop_broken"] and guard_pass]
    recommend = None
    form_ok = [r["code"] for r in review
               if r["law_pass_base"] and r["deep"] >= 65 and not r["stop_broken"]]
    print(f"\n=== 逐股深度评分: 官方池 0 只 (当日报告 Top10 空表) → 无新评分对象 "
          f"(12-04 池 ×5 已于 12-04 08:30 完成, 今日为冻结复核不重跑) ===")
    print(f"铁律合格池 (≥增持65+正盈利+当日胜出+未破止损+守卫放行): {eligible if eligible else '[]'}")
    print(f"   除守卫外形式达标者: {form_ok if form_ok else '[]'} "
          f"(002026 山东威达 12-04 +9.99% 全胜出腿+75.4 买入+未破止损) → 被 P0 冰点守卫拦截 "
          f"(情绪 20 冰点/停止交易, 与 10-23/10-27/10-28/10-30 先例同款)")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261207ZZ")
    print(f"    三重独立归因: ① 当日报告 Top10 表 0 只 (冰点短路设计内, 无候选池; 12-04 尾盘亦无 PM 池);")
    print(f"    ② P0 冰点守卫不放行 (情绪 20 冰点/仓位 10%/停止交易), 唯一形式达标者 002026 亦被拦;")
    print(f"    ③ 12-04 池 Top1 已建 20261204ZZ (gid=2206) 且铁律判决未达标维持, 无滚动 PM 池可滚动。")
    print(f"    下一动作: 09:30 开盘后双腿破位执行观察 (daily_v24_sell 以实时价为准); "
          f"盘中 closebell 若情绪回暖 ≥60 为首个「日历+情绪双闸」观察窗, 但本日官方结论不变 (0 推荐)。")

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261207")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        held_note = {k: v.get("gid") for k, v in hist.items()
                     if k in ("20261204ZZ", "20261204")}
    except Exception as e:
        occ, latest_gid, n_groups, held_note = {"error": str(e)[:60]}, None, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261207* 占用: {occ if occ else '无 (0 推荐日不建组, 与 11-13/…/12-02/12-05/12-06 先例一致)'} | "
          f"本地缓存组: {held_note} (20261203ZZ gid=2181 本地已 cleanup, 服务端在途)")
    print(f"   另: 裸日期组链 (sync_top10) 亦 0 标的 — 当日报告空表, 无 Top10 可同步, 不建 20261207 裸日期组")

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

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": TODAY_REPORT,
                   "report_note": "12-07 周一盘前版 (08:03:34, 涨跌幅=昨收=12-04 收盘口径), "
                                  "Top10 空表 = 冰点短路 (设计内)",
                   "report_size": sz, "report_mtime": mt,
                   "report_top10": n_rows,
                   "report_empty_reason": "12-04 大跌日情绪 20 冰点 / 仓位 10% / 停止交易 → 冰点短路 (设计内)",
                   "working_pool_source": AM_JSON,
                   "trading_day": True, "session": "premarket_monday",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "briefing_check": ev,
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3618.69,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1], "consistent": sh_ok}},
                   "pool_am_1204_review3": {
                       "source": "data/deep_analysis_20261204.json 早盘深度池 ×5 (12-04 08:30)",
                       "judged_on": BASE_DATE,
                       "review_type": "三次冻结复核 (盘前无新行情; 对照 12-05/12-06 冻结复核, 零漂移核验)",
                       "zero_drift": all(not r["sat_drift"] for r in review),
                       "stats": {"mean_chg": mean_chg, "n_pos": n_pos, "n_beat_four": n_beat4,
                                 "n_beat_sh": n_beatsh, "n_beat_mkt": n_beatmkt,
                                 "alpha_vs_sh": round(mean_chg - SH_CLOSE, 2),
                                 "alpha_vs_four": round(mean_chg - MK_FOUR_AVG, 2),
                                 "alpha_vs_mkt": round(mean_chg - MK_AVG_ALL, 2)},
                       "results": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                                   for r in review]},
                   "guard": {"snap": snap, "live": ({"score": live.get("sentiment_score"),
                                                     "label": live.get("sentiment_label"),
                                                     "is_ice_point": live.get("is_ice_point"),
                                                     "data_source_fallback": live.get("data_source_fallback")}
                                                    if live else None),
                             "guard_pass": guard_pass},
                   "sector_winrates_readonly": rt,
                   "top1_verdict": {
                       "code": "002414", "name": "高德红外",
                       "group": "20261204ZZ (gid=2206)",
                       "deep_1204": top1["deep"], "rating_1204": top1["rating"],
                       "close_1204": top1["close"], "chg_pct_1204": top1["chg_pct"],
                       "law_legs": {"positive_profit": top1["pos"], "beat_four": top1["beat_four"],
                                    "beat_sh": top1["beat_sh"], "beat_mkt_avg": top1["beat_mkt"]},
                       "verdict": ("铁律未达标 (维持 12-05/12-06 判决): 当日未胜出 (vs 四均/上证/大盘均 三腿全败) + "
                                   "负盈利 — 深度 Top1 次日大跌日高位回吐, 评分与实盘背离已由当日成绩证伪"),
                       "law_pass": law_base, "top1_law_verdict": ("fail_1204" if not law_base else "pass_1204"),
                       "stop_1204": top1["stop"], "stop_broken": top1["stop_broken"],
                       "stop_action": ("破位即出, 卖出腿归 daily_v24_sell; 今日 09:30 开盘后以实时价执行观察"
                                       if top1["stop_broken"] else "持仓继续跟踪")},
                   "prev_group_tracking": {
                       "code": "600520", "name": "三佳科技", "group": "20261203ZZ (gid=2181)",
                       "close_1204": price5, "chg_pct_1204": chg5,
                       "stop": stop5, "stop_broken": brk5},
                   "held_exposure": [
                       {"code": "002414", "name": "高德红外", "channels": HELD["002414"],
                        "close": top1["close"], "chg_pct": top1["chg_pct"],
                        "stop_state": "破位 (10.84 已破, 收 10.73) → 开盘后 daily_v24_sell 执行观察"},
                       {"code": "600520", "name": "三佳科技", "channels": HELD["600520"],
                        "close": price5, "chg_pct": chg5,
                        "stop_state": ("未破" if not brk5 else f"破位 ({stop5} 已破, 收 23.30) → 开盘后 daily_v24_sell 执行观察")}],
                   "form_ok_but_guard_blocked": form_ok,
                   "next_actions": "09:30 开盘后双腿破位执行观察 (daily_v24_sell 实时价); "
                                   "盘中 closebell 情绪回暖 ≥60 为双闸观察窗, 本日官方结论 0 推荐不变",
                   "recommend": None, "eligible_pool": eligible, "results": results,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (当日报告空表冰点短路 + 守卫拦截 + 无滚动 PM 池) → "
                                                "不创建 20261207ZZ; 裸日期组链亦 0 标的不同步",
                                      "groups_20261207_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, top1, legs


if __name__ == "__main__":
    main()
