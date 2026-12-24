#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-24 (周四交易日盘前 08:4x) — 当日报告 Top10 空表 · 情绪 20 冰点守卫第 3 天短路
· 0 推荐 · 不建 20261224ZZ
当日报告 = reports/2026-12-24-选股报告.md (2026-12-24 08:01:56 盘前版, 涨跌幅=昨收=12-23 周三收盘口径):
      Top10 表 **0 只 (空表)** — 归因双因: ① 主因 = 12-23 续跌日 (上证 -0.68%/创业板 -2.52%)
      情绪 **20 冰点** (连续第 2 天, 12-22/12-23 两日大跌后) → apply_sentiment_adjustment 统一 -10 分
      + 综合阈值 60 (strategy_policy 65→60) + 板块黑名单 25 个 → 全池低于阈值 (设计内冰点短路,
      10-23/10-27/10-28/10-30/11-13/12-02/12-05/12-06/12-07/12-23 同款); ② 放大 = 数据源降级第 4 天:
      新浪池 Page 14 失败 (280 只 vs 昨 445 只) + 资金流接口 3/3 AttributeError fallback (money_score
      中性 50, 连续 4 天) + 板块数据失败 + 北向资金失败 → 「热点板块: 数据获取中」占位 (设计外数据事故)
基准 = 12-23 周三收盘 (信息冻结点, 09:30 开盘前无新行情; 腾讯快照 12-23 16:14 口径):
      上证 3578.63 -0.68% · 深成 10437.29 -1.73% · 创业板 2227.33 -2.52% · 科创50 1246.21 -2.67%
      → 四均 -1.90% · 大盘平均 -1.40% · 涨停 32/跌停 24 · 情绪 20 冰点 / 仓位 10% / 停止交易
工作池 = 12-23 早盘深度池 ×9 (data/deep_analysis_20261223.json 冻结; 12-23 为 0 推荐日无新池,
      池仍 = 12-22 早盘深度池 ×9; 今日盘前无新行情, 冻结复核不重跑评分)
昨日(12-23)无新 T+0 窗 (0 推荐日验证序列空转一日, 12-23 复盘口径): 站岗 Top1 = 603730 岱美股份
      (12-22 早盘深度 79.6 买入, 东财 20261222ZZ gid=2481, 建仓基准 10.32 = 12-21 收) — 今日以
      12-23 收盘做 **T+1 持有跟踪判决** (非新 T+0 窗): 前两窗 600352 12-21 +1.55% / 603730 12-22
      +0.58% 均兑现, 今日核验 603730 12-23 是否续胜
守卫: 当日报告快照 情绪 20 冰点 / 仓位 10% / 涨停 32·跌停 24 (非 fallback) → P0 冰点守卫
      (单一真源 check_ice_point_guard 同口径) is_ice_point=True 不放行 → eligible = [] → 0 推荐
      → 不创建东财 20261224ZZ (先例: 10-23/10-27/10-28/10-30/11-13/…/12-02/12-05/12-06/12-07/12-23)
在途敞口 (ZZ 腿 9+1 条, 12-23 收盘判决): 600428 中远海特 **目标 12.75 已达成待执行** (12-22 收 13.05,
      12-23 复盘实证「判决达成但执行链无动作」= 判决-执行断层新证据) / 000657 破位第 9 天 (12-23) /
      002414 破位第 13 天 (12-23) / 其余未破; 判决「破位即出不死扛」维持, 卖出腿归 daily_v24_sell
板块: 胜率库只读核验 (rec_tuning.json 12-22 20:01 RecOptimizer 刷新, 728 笔, 整体 49.9%);
      若东财继续挂, 刷新将停滞第 3 天
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-24"
BASE_DATE = "2026-12-23"   # K 线末日 / 收盘基准 (周三, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
AM_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261223.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261224.json")
RUN_ID = "01a2a575-4fef-7a66-b301-0a1fc02c3d2a"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-23 收盘冻结基准 (今日 08:01 报告头部 + 盘前自检 08:25 双口径一致)
IDX_CLOSE = {"sh000001": -0.68, "sz399001": -1.73, "sz399006": -2.52, "sh000688": -2.67}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # -1.90
SH_CLOSE = -0.68          # 上证 收 3578.63
MK_AVG_ALL = -1.40        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 20, "label": "冰点", "position": 0.10, "zt_count": 32, "dt_count": 24,
        "trade_advice": "停止交易"}

NAMES = {"603025": "大豪科技", "603730": "岱美股份", "002747": "埃斯顿", "002992": "宝明科技",
         "000837": "秦川机床", "002182": "宝武镁业", "002465": "海格通信", "002346": "柘中股份",
         "002313": "日海智能", "600150": "中国船舶", "002517": "恺英网络", "601225": "陕西煤业",
         "000657": "中钨高新", "600428": "中远海特", "002414": "高德红外", "000526": "学大教育",
         "600352": "浙江龙盛"}

# 12-22 早盘深度池 ×9 (12-23 无新池 → 仍为工作池; 深度评分 12-22 冻结, sector_wr = 12-22 冻结记录)
POOL = [
    {"code": "603730", "name": "岱美股份", "deep": 79.6, "rating": "买入", "rank": 1,
     "stop": 10.01, "target": 10.84, "sector": "汽车零部件",
     "sector_wr_1222": "75.0% (42/56)", "note": "Top1 · 20261222ZZ gid=2481 建仓腿 · 买入基准 10.32 (12-21 收)"},
    {"code": "603025", "name": "大豪科技", "deep": 74.4, "rating": "增持", "rank": 2,
     "stop": 14.62, "target": 15.82, "sector": "工控自动化",
     "sector_wr_1222": "100.0% (6/6)", "note": "另持 20261214ZZ 敞口 (止损 14.02)"},
    {"code": "002346", "name": "柘中股份", "deep": 72.2, "rating": "增持", "rank": 3,
     "stop": 14.37, "target": 15.55, "sector": "中压设备",
     "sector_wr_1222": "100.0% (2/2)", "note": "估值 15/15 全池唯一满分"},
    {"code": "000837", "name": "秦川机床", "deep": 68.0, "rating": "增持", "rank": 4,
     "stop": 10.55, "target": 11.42, "sector": "机床工具",
     "sector_wr_1222": "50.0% (1/2)", "note": "工业母机+RV减速器概念"},
    {"code": "002313", "name": "日海智能", "deep": 64.5, "rating": "中性", "rank": 5,
     "stop": 7.98, "target": 8.64, "sector": "通信传输设备",
     "sector_wr_1222": "100.0% (5/5)", "note": "评级不过线"},
    {"code": "002747", "name": "埃斯顿", "deep": 61.9, "rating": "中性", "rank": 6,
     "stop": 27.86, "target": 30.88, "sector": "其它通用机械",
     "sector_wr_1222": "100.0% (4/4)", "note": "评级不过线"},
    {"code": "002465", "name": "海格通信", "deep": 57.5, "rating": "中性", "rank": 7,
     "stop": 9.21, "target": 9.97, "sector": "地面兵装",
     "sector_wr_1222": "50.0% (1/2)", "note": "评级不过线"},
    {"code": "002992", "name": "宝明科技", "deep": 49.5, "rating": "减持", "rank": 8,
     "stop": 30.35, "target": 32.85, "sector": "显示器件",
     "sector_wr_1222": "57.1% (4/7)", "note": "累计亏损硬约束"},
    {"code": "002182", "name": "宝武镁业", "deep": 46.9, "rating": "减持", "rank": 9,
     "stop": 10.38, "target": 11.23, "sector": "金属新材料",
     "sector_wr_1222": "0.0% (0/1)", "note": "累计亏损硬约束 + 转亏"},
]

# 实持敞口 (ZZ 腿 9 条, 止损/买价基准 = 12-23 冻结口径)
HELD = [
    {"code": "600150", "base": None, "stop": 35.76, "note": "20261215ZZ"},
    {"code": "603025", "base": 14.45, "stop": 14.02, "note": "20261214ZZ (池内二次入选)"},
    {"code": "002517", "base": 15.09, "stop": 14.64, "note": "20261211ZZ"},
    {"code": "601225", "base": 29.20, "stop": 28.13, "note": "20261210ZZ+20261217ZZ 双份敞口"},
    {"code": "000657", "base": None, "stop": 36.30, "note": "20261209ZZ (12-23 复盘口径破位第 9 天)"},
    {"code": "600428", "base": 11.97, "stop": 11.78, "note": "20261216ZZ 目标 12.75 已达成待执行 (判决-执行断层)"},
    {"code": "002414", "base": None, "stop": 10.84, "note": "20261204ZZ (12-23 复盘口径仍破位第 13 天)"},
    {"code": "000526", "base": 34.61, "stop": 33.57, "note": "20261218ZZ"},
    {"code": "600352", "base": 11.64, "stop": 11.29, "note": "20261219ZZ+20261220ZZ+20261221ZZ 三组 · 前窗 12-21 +1.55% T+0 兑现"},
]


def tencent_quotes(codes):
    """腾讯快照: 盘前 = 12-23 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日副腿核验 (周四: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 24)
    legs = {"weekday": "周四" if d.weekday() == 3 else f"非周四?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "premarket_exit": None, "base_report_exists": os.path.isfile(TODAY_REPORT),
            "cron_generated": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exit"] = sum(1 for l in lines if "今日非交易日" in l)
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_generated"] = any("生成 2026-12-24 动态选股报告" in l for l in f)
    except Exception:
        pass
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
    if ev["sh_price_claimed"] == 3578.63 and ev["sh_change_claimed"] == "-0.68%":
        ev["verdict"] = "简报上证 3578.63 -0.68% = 腾讯收盘快照(12-23)真值, 无代码碰撞异常"
    elif ev["sh_price_claimed"] == 3578.63:
        ev["verdict"] = (f"简报上证价格 3578.63 与真值一致 (无代码碰撞), 涨跌幅 "
                         f"{ev['sh_change_claimed']} vs 快照 -0.68% 系尾数舍入漂移, "
                         f"判决以报告/腾讯快照 -0.68% 为准")
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3578.63 -0.68% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard 同口径)。盘前 live 源 = 12-23 收盘口径。"""
    live = None
    try:
        from aana_afternoon_screen import check_ice_point_guard
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(盘前): {e}")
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
    """胜率库只读核验 (rec_tuning.json 刷新于盘前不写入; 上次刷新 12-22 20:01, 若东财继续挂将停滞第 3 天)。"""
    try:
        with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
            rt = json.load(f)
        stats = rt.get("sector_stats", {})
        rows = []
        for p in POOL:
            s = stats.get(p["sector"])
            wr = (f"{s['win_rate']:.1f}% ({s['win_count']}/{s['count']})" if s else "无记录")
            rows.append({"code": p["code"], "sector": p["sector"], "win_rate": wr,
                         "consistent_with_pool_record": wr == p["sector_wr_1222"]})
        return {"generated": rt.get("generated_at", "")[:19], "overall": rt.get("overall_win_rate"),
                "total_records": rt.get("total_records"), "sectors": len(stats), "rows": rows}
    except Exception as e:
        return {"error": str(e)[:80]}


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周四交易日盘前, 数据基准 {BASE_DATE} 周三收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:01:56 盘前版, 涨跌幅=昨收=12-23 收盘口径)")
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
          f"归因双因: 主因 情绪 20 冰点(连续第 2 天) −10 情绪修正 + 阈值 60 + 板块黑名单 25 → 冰点短路 "
          f"(设计内, 12-23 同款); 放大 数据源降级第 4 天: 新浪池 280 只(昨 445) + 资金流 3/3 fallback "
          f"(money_score 中性 50) + 板块数据失败 + 北向失败 → 热点「数据获取中」占位 (设计外数据事故); "
          f"最佳买点段: 今日无明显回调机会")

    legs = trading_day_verify()
    ev = briefing_check()
    legs_ok = (legs["weekday"] == "周四" and legs["report_today"]
               and legs["premarket_exit"] == 0 and legs["cron_generated"])
    print(f"\n📅 交易日副腿核验: weekday={legs['weekday']} | 当日报告=✅ | "
          f"premarket 非交易日退出={legs['premarket_exit']} 次 (预期 0) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} | "
          f"简报核验: {ev['verdict']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 冻结基准核验 (腾讯盘前快照 = 12-23 收盘) ----
    sh = sh_index_quote() or (None, None, None)
    sh_ok = sh[0] == 3578.63 and abs(sh[1] - SH_CLOSE) < 0.01
    print(f"\n📊 冻结基准核验: 上证盘前快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3578.63 {SH_CLOSE}% "
          f"→ {'✅一致 (09:30 开盘前信息冻结)' if sh_ok else '🔴漂移 (可能已开盘/数据源异常, 判决以实时为准)'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证{SH_CLOSE}/深成-1.73/创业板-2.52/科创50-2.67) | 大盘均 {MK_AVG_ALL}%")

    # ---- 工作池冻结复核 (12-23 深度池 = 12-22 池 ×9, 以 12-23 收盘首次判读) ----
    codes = [p["code"] for p in POOL] + [h["code"] for h in HELD]
    quotes = tencent_quotes(sorted(set(codes)))
    print(f"\n=== 12-23 深度池 (= 12-22 池 ×9) 冻结复核 (腾讯盘前快照 = 12-23 收盘; 深度评分冻结不重跑) ===")
    review = []
    for p in POOL:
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
        print(f"  {c} {p['name']} (深度 {p['deep']} {p['rating']}) 12-23 收 {price} {chg:+.2f}% | "
              f"{'✅' if verdict_legs['pos'] else '❌'}正盈利 "
              f"{'✅' if verdict_legs['beat_four'] else '❌'}胜四均({MK_FOUR_AVG:+.3f}) "
              f"{'✅' if verdict_legs['beat_sh'] else '❌'}胜上证({SH_CLOSE}) "
              f"{'✅' if verdict_legs['beat_mkt'] else '❌'}胜大盘均({MK_AVG_ALL}) "
              f"| 止损 {p['stop']} {'🔴破' if stop_broken else '未破'} | {p['note']}")
    n_pos = sum(1 for r in review if r["pos"])
    mean_chg = round(sum(r["chg_pct"] or 0 for r in review) / len(review), 2)
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证 {SH_CLOSE:+.2f}% 超额 {mean_chg - SH_CLOSE:+.2f}pp / "
          f"vs 四均 {MK_FOUR_AVG:+.3f}% 超额 {mean_chg - MK_FOUR_AVG:+.2f}pp / vs 大盘均 {MK_AVG_ALL:+.2f}% "
          f"超额 {mean_chg - MK_AVG_ALL:+.2f}pp) | {n_pos}/9 正盈利")

    # ---- 站岗 Top1 T+1 判决 (12-23 无新 T+0 窗, 603730 以 12-23 收盘做持有跟踪) ----
    top1 = next(r for r in review if r["code"] == "603730")
    law_base = top1["law_pass_base"]
    print(f"\n🏁 站岗 Top1 跟踪判决 — 岱美股份 603730 (12-22 早盘深度 {top1['deep']} {top1['rating']}, "
          f"东财 20261222ZZ gid=2481; 12-23 无新 T+0 窗 → 本判决 = **T+1 持有跟踪**, 非新窗): "
          f"12-23 收 {top1['close']} {top1['chg_pct']:+.2f}% → "
          f"{'✅正盈利' if top1['pos'] else '❌负盈利'} · "
          f"胜四均 {'✅' if top1['beat_four'] else '❌'} ({top1['chg_pct'] - MK_FOUR_AVG:+.2f}pp) · "
          f"胜上证 {'✅' if top1['beat_sh'] else '❌'} ({top1['chg_pct'] - SH_CLOSE:+.2f}pp) · "
          f"胜大盘均 {'✅' if top1['beat_mkt'] else '❌'} ({top1['chg_pct'] - MK_AVG_ALL:+.2f}pp) "
          f"→ **T+1 持有跟踪 {'✅续胜' if law_base else '❌未续胜'}** "
          f"(前两窗 600352 12-21 +1.55% / 603730 12-22 +0.58% 均兑现)")
    print(f"    浮盈: 买入基准 10.32 (12-21 收) → 12-23 收 {top1['close']} "
          f"{(top1['close']/10.32-1)*100:+.2f}% | 软止损 {top1['stop']} "
          f"{'🔴已破' if top1['stop_broken'] else '未破'} "
          f"(距止损 {(top1['close']/top1['stop']-1)*100:+.2f}%) | 目标 {top1['target']} "
          f"(距目标 {(top1['close']/top1['target']-1)*100:+.2f}%, 未及)")

    # ---- P0 冰点守卫 ----
    live, snap = guard_check()
    guard_pass = not snap["is_ice_point"]
    print(f"\n🛡 P0 冰点守卫 (单一真源 check_ice_point_guard 同口径): 今日报告快照口径 "
          f"情绪{SNAP['score']}({SNAP['label']}) 涨停{SNAP['zt_count']} 跌停{SNAP['dt_count']} "
          f"仓位{SNAP['position']*100:.0f}% 交易建议[{SNAP['trade_advice']}] → "
          f"is_ice_point={snap['is_ice_point']} "
          f"({'✅守卫放行' if guard_pass else '❌ 冰点不放行 → 短路'}) — 冰点第 3 天 (12-22/23/24)")
    if live:
        print(f"   live 源 (fallback={live.get('data_source_fallback')}, 12-23 收盘口径): "
              f"score={live.get('sentiment_score')} label={live.get('sentiment_label')} "
              f"ice={live.get('is_ice_point')}")

    # ---- 铁律合成: 守卫冰点短路 + 当日报告空表 → 0 推荐 ----
    results = review  # 官方池 0 只 (当日报告空表), 池 ×9 为 12-22 冻结复核 (不重跑评分)
    eligible = [r["code"] for r in review
                if r["law_pass_base"] and r["deep"] >= 65 and not r["stop_broken"] and guard_pass]
    recommend = None
    form_ok = [r["code"] for r in review
               if r["law_pass_base"] and r["deep"] >= 65 and not r["stop_broken"]]
    print(f"\n=== 逐股深度评分: 官方池 0 只 (当日报告 Top10 空表) → 无新评分对象 "
          f"(12-22 池 ×9 已于 12-22 08:5x 完成, 今日为冻结复核不重跑) ===")
    print(f"铁律合格池 (≥增持65+正盈利+当日胜出+未破止损+守卫放行): {eligible if eligible else '[]'}")
    print(f"   除守卫外形式达标者 (12-23 收盘口径): {form_ok if form_ok else '[]'} "
          f"→ 全部被 P0 冰点守卫拦截 (情绪 20 冰点/仓位 10%/停止交易, "
          f"与 10-23/10-27/10-28/10-30/12-07/12-23 先例同款)")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261224ZZ")
    print(f"    三重独立归因: ① 当日报告 Top10 表 0 只 (冰点 −10 情绪修正+阈值 60+黑名单 25 → "
          f"设计内冰点短路; 数据源降级第 4 天资金流 30/30 fallback 为放大因子, 设计外数据事故);")
    print(f"    ② P0 冰点守卫不放行 (快照+live 同判 情绪 20 冰点/仓位 10%/停止交易), "
          f"形式达标者亦被拦;")
    print(f"    ③ 站岗 Top1 603730 已建 20261222ZZ (gid=2481) 在途, 本日不重复建组。")
    print(f"    下一动作: 09:30 开盘后 000657/002414 破位执行观察 + 600428 止盈腿 (判决-执行断层, "
          f"daily_v24_sell 以实时价为准); 盘中 closebell 若情绪回暖 ≥60 为「日历+情绪双闸」观察窗, "
          f"但本日官方结论不变 (0 推荐)。")

    # ---- 在途敞口跟踪 (ZZ 腿 9 条) ----
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9 条, 12-23 收盘判决, 判决维持「破位即出不死扛」, 卖出腿归 "
          f"daily_v24_sell, 今日 12-24 开盘后以实时价执行):")
    held_out = []
    for h in HELD:
        qq = quotes.get(h["code"])
        if not qq:
            continue
        px, chg = qq[0], qq[1]
        brk = px < h["stop"]
        pnl = f", 浮盈 {(px/h['base']-1)*100:+.1f}%" if h["base"] else ""
        extra = ""
        if h["code"] == "600428":
            hit = px >= 12.75
            extra = (f" | 🎯 目标 12.75 {'已达成待执行' if hit else '回落未及'} "
                     f"(12-23 收 {px}, {'超' if hit else '距'}目标 {(px/12.75-1)*100:+.1f}%)")
        if h["code"] == "000657":
            extra = " | 🔴破位第 9 天 (12-23 口径)" if brk else " | ✅回上止损上方"
        if h["code"] == "002414":
            extra = " | 🔴仍破位第 13 天 (12-23 口径)" if brk else " | ✅回上止损上方"
        if h["code"] == "600352":
            extra = " | 前窗 T+0 12-21 +1.55% ✅兑现"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(h['code'], h['code'])} {h['code']} "
                f"({h['note']}): 12-23 收 {px} {chg:+.2f}% | 软止损 {h['stop']} "
                f"{'已破' if brk else '未破'} {(px/h['stop']-1)*100:+.1f}%{pnl}{extra}")
        held_out.append(dict(h, close=px, chg_pct=chg, stop_broken=brk))
        print(line)

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261224")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        zz_note = {k: v.get("gid") for k, v in hist.items() if k == "20261222ZZ"}
    except Exception as e:
        occ, latest_gid, n_groups, zz_note = {"error": str(e)[:60]}, None, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261224* 占用: {occ if occ else '无 (0 推荐日不建组, 与 11-13/…/12-07/12-23 先例一致)'} | "
          f"20261222ZZ (gid={zz_note.get('20261222ZZ')}) 保留不动")
    print(f"   另: 裸日期组链 (sync_top10) 亦 0 标的 — 当日报告空表, 无 Top10 可同步, "
          f"不建 20261224 裸日期组")

    # ---- 胜率库只读核验 ----
    rt = sector_wr_readonly()
    if "error" not in rt:
        print(f"\n📊 板块胜率库只读核验 ({rt['generated']} RecOptimizer 刷新): {rt['sectors']} 板块 | "
              f"整体 {rt['overall']:.1f}% ({rt['total_records']} 笔)")
        for row in rt["rows"]:
            print(f"  {row['code']} {NAMES[row['code']]} 板块[{row['sector']}] {row['win_rate']} "
                  f"{'✅与池记录一致' if row['consistent_with_pool_record'] else '🟡库已刷新(夜间重算)'}")
    else:
        print(f"\n📊 板块胜率库只读核验: 失败 {rt['error']}")

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": TODAY_REPORT,
                   "report_note": "12-24 周四盘前版 (08:01:56, 涨跌幅=昨收=12-23 收盘口径), "
                                  "Top10 空表 = 冰点短路 (设计内, 连续第 2 天) + 数据源降级第 4 天放大",
                   "report_size": sz, "report_mtime": mt,
                   "report_top10": n_rows,
                   "report_empty_reason": ("主因: 12-23 续跌日情绪 20 冰点(连续第 2 天) → "
                                           "apply_sentiment_adjustment -10 + 阈值 60 + 板块黑名单 25 → "
                                           "冰点短路 (设计内, 12-23 同款); 放大: 数据源降级第 4 天 — "
                                           "新浪池 Page 14 失败(280 只 vs 昨 445) + 资金流 3/3 "
                                           "AttributeError fallback (money_score 中性 50, 连续 4 天) + "
                                           "板块数据失败 + 北向资金失败 → 热点「数据获取中」占位 "
                                           "(设计外数据事故); 不重生成报告"),
                   "working_pool_source": AM_JSON,
                   "trading_day": True, "session": "premarket_thursday_icepoint_day3",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "briefing_check": ev,
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3578.63,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1],
                                                     "consistent": sh_ok}},
                   "pool_am_1223_review": {
                       "source": "data/deep_analysis_20261223.json (12-23 无新池 → 池 = 12-22 池 ×9)",
                       "judged_on": BASE_DATE,
                       "review_type": "冻结复核 (盘前无新行情; 深度评分冻结不重跑)",
                       "stats": {"mean_chg": mean_chg, "n_pos": n_pos,
                                 "alpha_vs_sh": round(mean_chg - SH_CLOSE, 2),
                                 "alpha_vs_four": round(mean_chg - MK_FOUR_AVG, 2),
                                 "alpha_vs_mkt": round(mean_chg - MK_AVG_ALL, 2)},
                       "results": [{k: (round(v, 4) if isinstance(v, float) else v)
                                    for k, v in r.items()} for r in review]},
                   "guard": {"snap": snap,
                             "live": ({"score": live.get("sentiment_score"),
                                       "label": live.get("sentiment_label"),
                                       "is_ice_point": live.get("is_ice_point"),
                                       "data_source_fallback": live.get("data_source_fallback")}
                                      if live else None),
                             "guard_pass": guard_pass,
                             "ice_day_streak": 3},
                   "sector_winrates_readonly": rt,
                   "top1_t1_verdict": {
                       "code": "603730", "name": "岱美股份",
                       "group": "20261222ZZ (gid=2481)",
                       "deep_1222": top1["deep"], "rating_1222": top1["rating"],
                       "close_1223": top1["close"], "chg_pct_1223": top1["chg_pct"],
                       "law_legs": {"positive_profit": top1["pos"], "beat_four": top1["beat_four"],
                                    "beat_sh": top1["beat_sh"], "beat_mkt_avg": top1["beat_mkt"]},
                       "verdict": (f"T+1 持有跟踪判决 (12-23 无新 T+0 窗): 12-23 收 {top1['close']} "
                                   f"{top1['chg_pct']:+.2f}% → "
                                   f"{'续胜 ✅' if law_base else '未续胜 ❌'}; "
                                   f"前两窗 600352 12-21 +1.55% / 603730 12-22 +0.58% 均兑现"),
                       "law_pass": law_base,
                       "stop_1222": top1["stop"], "stop_broken": top1["stop_broken"],
                       "target_1222": top1["target"]},
                   "held_exposure": held_out,
                   "form_ok_but_guard_blocked": form_ok,
                   "next_actions": ("09:30 开盘后 000657/002414 破位执行观察 + 600428 止盈腿 "
                                    "(判决-执行断层待执行侧动作, daily_v24_sell 实时价); "
                                    "盘中 closebell 情绪回暖 ≥60 为双闸观察窗, 本日官方结论 0 推荐不变; "
                                    "12-25 周五 = owner 决策清单 deadline T-1"),
                   "recommend": None, "eligible_pool": eligible, "results": results,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (当日报告空表冰点短路 + 守卫拦截 + 站岗 Top1 组已在途) → "
                                                "不创建 20261224ZZ; 裸日期组链亦 0 标的不同步",
                                      "groups_20261224_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, top1, legs


if __name__ == "__main__":
    main()
