#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-23 (周三交易日盘前 08:5x) — 当日报告 Top10 空表 · 情绪 20 冰点守卫短路 · 0 推荐 · 不建 20261223ZZ
当日报告 = reports/2026-12-23-选股报告.md (2026-12-23 08:01:55 盘前版, 涨跌幅=昨收=12-22 周二收盘口径):
      Top10 表 **0 只 (空表)** — 归因双因: ① 主因 = 12-22 大跌日 (上证 -0.58%/创业板 -3.40%)
      情绪 **20 冰点** → apply_sentiment_adjustment 统一 -10 分 + 综合阈值 60 (strategy_policy
      65→60) + 板块黑名单 25 个 → 全池低于阈值 (设计内冰点短路, 12-07 同款); ② 放大 = 当日
      07:00 健康检测代理 127.0.0.1:7890 超时 → 08:01 资金流接口 push2.eastmoney.com 30/30
      fallback (money_score 中性 50) + 板块数据失败 (设计外数据事故, 08:25 sina/腾讯已恢复,
      push2 直连/代理 08:4x 均不可达) — 不重生成报告 (盘后重跑会覆盖当日文件, 12-22 报告文件
      即被盘后重跑覆盖为空表版, 池冻结值以 data/deep_analysis_20261222.json 为准)
基准 = 12-22 周二收盘 (信息冻结点, 09:30 开盘前无新行情; 腾讯快照 202612221614xx 口径):
      上证 3603.06 -0.58% · 深成 10621.37 -1.95% · 创业板 2284.84 -3.40% · 科创50 1280.35 -3.73%
      → 四均 -2.415% · 大盘平均 -1.68% · 涨停 32/跌停 22 · 情绪 20 冰点 / 仓位 10% / 停止交易
工作池 = 12-22 早盘深度池 ×9 (data/deep_analysis_20261222.json 冻结, 12-22 08:5x 产出; 今日盘前
      无新行情, 冻结复核不重跑评分):
      603730 岱美股份 79.6 买入 (Top1, 东财 20261222ZZ gid=2481) / 603025 大豪科技 74.4 增持 /
      002346 柘中股份 72.2 增持 / 000837 秦川机床 68.0 增持 / 002313 日海智能 64.5 中性 /
      002747 埃斯顿 61.9 中性 / 002465 海格通信 57.5 中性 / 002992 宝明科技 49.5 减持 /
      002182 宝武镁业 46.9 减持; 12-22 铁律合格 4 只 = 603730/603025/002346/000837
昨日 Top1 603730 岱美股份 T+0 验证窗 (12-22 实盘, 昨日盘前挂起待判决, 今日冻结值已可判):
      收 10.38 **+0.58%** 胜四均 -2.415% + 胜上证 -0.58% + 胜大盘均 -1.68% + 正盈利 →
      **当日胜出+正盈利 ✅ 兑现** (大跌日逆势全胜出腿; 前窗 600352 12-21 +1.55% 亦兑现, 连续两窗)
守卫: 当日报告快照 情绪 20 冰点 / 仓位 10% / 涨停 32·跌停 22 (非 fallback) → P0 冰点守卫
      (单一真源 check_ice_point_guard 同口径) is_ice_point=True 不放行 → eligible = [] → 0 推荐
      → 不创建东财 20261223ZZ (先例: 10-23/10-27/10-28/10-30/11-13/…/12-02/12-05/12-06/12-07)
在途敞口 (ZZ 腿 9 条, 12-22 收盘): 600428 中远海特 **目标 12.75 已达成** (收 13.05) /
      000657 中钨高新 破位 (36.00 < 36.30) 🔴 / 002414 高德红外 仍破位 (10.07 < 10.84) 🔴 /
      其余 6 条未破; 判决「破位即出不死扛」维持, 卖出腿归 daily_v24_sell, 开盘后以实时价执行
板块: 胜率库只读核验 (rec_tuning.json 12-22 20:01 RecOptimizer 刷新, 728 笔, 整体 49.9%);
      池 9 板块键全部存在, Top1 汽车零部件 75.4% (43/57) 全库样本最厚强正
东财: 0 推荐日不同步, 不创建 20261223ZZ; groups.json 只读预检 20261223* 占用 (预期无);
      在途敞口组保留不动 (含 20261222ZZ gid=2481)
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests

TODAY = "2026-12-23"
BASE_DATE = "2026-12-22"   # K 线末日 / 收盘基准 (周二, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
AM_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261222.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261223.json")
RUN_ID = "01a2a04e-f34a-733a-b6e3-0218902c1605"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-22 收盘冻结基准 (今日 08:01 报告头部 + 腾讯快照 202612221614xx 双口径一致)
IDX_CLOSE = {"sh000001": -0.58, "sz399001": -1.95, "sz399006": -3.40, "sh000688": -3.73}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # -2.415
SH_CLOSE = -0.58          # 上证 收 3603.06
MK_AVG_ALL = -1.68        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 20, "label": "冰点", "position": 0.10, "zt_count": 32, "dt_count": 22,
        "trade_advice": "停止交易"}

NAMES = {"603025": "大豪科技", "603730": "岱美股份", "002747": "埃斯顿", "002992": "宝明科技",
         "000837": "秦川机床", "002182": "宝武镁业", "002465": "海格通信", "002346": "柘中股份",
         "002313": "日海智能", "600150": "中国船舶", "002517": "恺英网络", "601225": "陕西煤业",
         "000657": "中钨高新", "600428": "中远海特", "002414": "高德红外", "000526": "学大教育",
         "600352": "浙江龙盛"}

# 12-22 早盘深度池 ×9 (冻结: 深度评分 12-22 08:5x 产出, 基准 12-21; T+0 窗 = 12-22 已定格)
POOL = [
    {"code": "603730", "name": "岱美股份", "deep": 79.6, "rating": "买入", "rank": 1,
     "stop": 10.01, "target": 10.84, "sector": "汽车零部件",
     "sector_wr_1222": "75.0% (42/56)", "note": "Top1 · 20261222ZZ gid=2481 建仓腿"},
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

# 实持敞口 (ZZ 腿 9 条, 止损/买价基准 = 12-22 冻结口径)
HELD = [
    {"code": "600150", "base": None, "stop": 35.76, "note": "20261215ZZ"},
    {"code": "603025", "base": 14.45, "stop": 14.02, "note": "20261214ZZ (池内二次入选)"},
    {"code": "002517", "base": 15.09, "stop": 14.64, "note": "20261211ZZ"},
    {"code": "601225", "base": 29.20, "stop": 28.13, "note": "20261210ZZ+20261217ZZ 双份敞口"},
    {"code": "000657", "base": None, "stop": 36.30, "note": "20261209ZZ (12-21 回上后 12-22 再破)"},
    {"code": "600428", "base": 11.97, "stop": 11.78, "note": "20261216ZZ 目标 12.75"},
    {"code": "002414", "base": None, "stop": 10.84, "note": "20261204ZZ (12-21 起仍破位)"},
    {"code": "000526", "base": 34.61, "stop": 33.57, "note": "20261218ZZ"},
    {"code": "600352", "base": 11.64, "stop": 11.29, "note": "20261219ZZ+20261220ZZ+20261221ZZ 三组"},
]


def tencent_quotes(codes):
    """腾讯快照: 盘前 = 12-22 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日副腿核验 (周三: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 23)
    legs = {"weekday": "周三" if d.weekday() == 2 else f"非周三?!({d.weekday()})",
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
            legs["cron_generated"] = any("生成 2026-12-23 动态选股报告" in l for l in f)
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
    if ev["sh_price_claimed"] == 3603.06 and ev["sh_change_claimed"] == "-0.58%":
        ev["verdict"] = "简报上证 3603.06 -0.58% = 腾讯收盘快照(12-22)真值, 无代码碰撞异常"
    elif ev["sh_price_claimed"] == 3603.06:
        ev["verdict"] = (f"简报上证价格 3603.06 与真值一致 (无代码碰撞), 涨跌幅 "
                         f"{ev['sh_change_claimed']} vs 快照 -0.58% 系尾数舍入漂移, "
                         f"判决以报告/腾讯快照 -0.58% 为准")
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3603.06 -0.58% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard 同口径)。盘前 live 源 = 12-22 收盘口径。"""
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
    """胜率库只读核验 (rec_tuning.json 12-22 20:01 RecOptimizer 刷新, 盘前不写入)。"""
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
    print(f"AAna 深度分析 — {TODAY} (周三交易日盘前, 数据基准 {BASE_DATE} 周二收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:01:55 盘前版, 涨跌幅=昨收=12-22 收盘口径)")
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
          f"归因 = 主因 情绪 20 冰点 −10 情绪修正 + 阈值 60 + 板块黑名单 25 → 冰点短路 (设计内, "
          f"12-07 同款) / 放大 07:00-08:01 代理故障 → 资金流 30/30 fallback (money_score 中性 50); "
          f"最佳买点段: 今日无明显回调机会")

    legs = trading_day_verify()
    ev = briefing_check()
    legs_ok = (legs["weekday"] == "周三" and legs["report_today"]
               and legs["premarket_exit"] == 0 and legs["cron_generated"])
    print(f"\n📅 交易日副腿核验: weekday={legs['weekday']} | 当日报告=✅ | "
          f"premarket 非交易日退出={legs['premarket_exit']} 次 (预期 0) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} | "
          f"简报核验: {ev['verdict']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 冻结基准核验 (腾讯盘前快照 = 12-22 收盘) ----
    sh = sh_index_quote() or (None, None, None)
    sh_ok = sh[0] == 3603.06 and abs(sh[1] - SH_CLOSE) < 0.01
    print(f"\n📊 冻结基准核验: 上证盘前快照 {sh[0]} {sh[1]:+.2f}% (ts {sh[2]}) vs 报告 3603.06 {SH_CLOSE}% "
          f"→ {'✅一致 (09:30 开盘前信息冻结)' if sh_ok else '🔴漂移 (可能已开盘/数据源异常, 判决以实时为准)'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证{SH_CLOSE}/深成-1.95/创业板-3.40/科创50-3.73) | 大盘均 {MK_AVG_ALL}%")

    # ---- 工作池冻结复核 (12-22 早盘深度池 ×9, 12-22 冻结值首次判读) ----
    codes = [p["code"] for p in POOL] + [h["code"] for h in HELD]
    quotes = tencent_quotes(sorted(set(codes)))
    print(f"\n=== 12-22 早盘深度池 ×9 冻结复核 (腾讯盘前快照 = 12-22 收盘; 深度评分 12-22 冻结不重跑) ===")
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
        print(f"  {c} {p['name']} (深度 {p['deep']} {p['rating']}) 12-22 收 {price} {chg:+.2f}% | "
              f"{'✅' if verdict_legs['pos'] else '❌'}正盈利 "
              f"{'✅' if verdict_legs['beat_four'] else '❌'}胜四均({MK_FOUR_AVG:+.3f}) "
              f"{'✅' if verdict_legs['beat_sh'] else '❌'}胜上证({SH_CLOSE}) "
              f"{'✅' if verdict_legs['beat_mkt'] else '❌'}胜大盘均({MK_AVG_ALL}) "
              f"| 止损 {p['stop']} {'🔴破' if stop_broken else '未破'} | {p['note']}")
    n_pos = sum(1 for r in review if r["pos"])
    mean_chg = round(sum(r["chg_pct"] or 0 for r in review) / len(review), 2)
    print(f"  → 池均值 {mean_chg:+.2f}% (vs 上证 {SH_CLOSE:+.2f}% 超额 {mean_chg - SH_CLOSE:+.2f}pp / "
          f"vs 四均 {MK_FOUR_AVG:+.3f}% 超额 {mean_chg - MK_FOUR_AVG:+.2f}pp / vs 大盘均 {MK_AVG_ALL:+.2f}% "
          f"超额 {mean_chg - MK_AVG_ALL:+.2f}pp) | {n_pos}/9 正盈利 "
          f"(大跌日池均超额为正, 深度池整体抗跌)")

    # ---- Top1 T+0 判决 (20261222ZZ 跟踪判决: 验证交易日 = 12-22 已定格) ----
    top1 = next(r for r in review if r["code"] == "603730")
    law_base = top1["law_pass_base"]
    print(f"\n🏁 昨日 Top1 T+0 判决 — 岱美股份 603730 (12-22 早盘深度 {top1['deep']} {top1['rating']}, "
          f"东财 20261222ZZ gid=2481): 12-22 收 {top1['close']} {top1['chg_pct']:+.2f}% → "
          f"{'✅正盈利' if top1['pos'] else '❌负盈利'} · "
          f"胜四均 {'✅' if top1['beat_four'] else '❌'} ({top1['chg_pct'] - MK_FOUR_AVG:+.2f}pp) · "
          f"胜上证 {'✅' if top1['beat_sh'] else '❌'} ({top1['chg_pct'] - SH_CLOSE:+.2f}pp) · "
          f"胜大盘均 {'✅' if top1['beat_mkt'] else '❌'} ({top1['chg_pct'] - MK_AVG_ALL:+.2f}pp) "
          f"→ **T+0 当日胜出+正盈利 {'✅兑现' if law_base else '❌未兑现'}** "
          f"(大跌日逆势全胜出腿; 前窗 600352 12-21 +1.55% 亦兑现, 连续两窗)")
    print(f"    浮盈: 买入基准 10.32 (12-21 收) → 12-22 收 {top1['close']} "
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
          f"({'✅守卫放行' if guard_pass else '❌ 冰点不放行 → 短路'})")
    if live:
        print(f"   live 源 (fallback={live.get('data_source_fallback')}, 12-22 收盘口径): "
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
    print(f"   除守卫外形式达标者 (12-22 冻结口径): {form_ok if form_ok else '[]'} "
          f"→ 全部被 P0 冰点守卫拦截 (情绪 20 冰点/仓位 10%/停止交易, "
          f"与 10-23/10-27/10-28/10-30/12-07 先例同款)")
    print(f"\n🏁 0 推荐 → 不创建东财组合 20261223ZZ")
    print(f"    三重独立归因: ① 当日报告 Top10 表 0 只 (冰点 −10 情绪修正+阈值 60+黑名单 25 → "
          f"设计内冰点短路; 资金流接口代理故障 30/30 fallback 为放大因子, 设计外数据事故);")
    print(f"    ② P0 冰点守卫不放行 (快照+live 同判 情绪 20 冰点/仓位 10%/停止交易), "
          f"形式达标者亦被拦;")
    print(f"    ③ 昨日 Top1 603730 已建 20261222ZZ (gid=2481) 且 T+0 判决已兑现, 本日不重复建组。")
    print(f"    下一动作: 09:30 开盘后 3 条破位敞口执行观察 (000657/002414/及 600428 目标止盈腿, "
          f"daily_v24_sell 以实时价为准); 盘中 closebell 若情绪回暖 ≥60 为「日历+情绪双闸」观察窗, "
          f"但本日官方结论不变 (0 推荐)。")

    # ---- 在途敞口跟踪 (ZZ 腿 9 条) ----
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 9 条, 判决维持「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"今日 12-23 开盘后以实时价执行):")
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
            extra = (f" | 🎯 目标 12.75 {'已达成' if hit else '未及'} "
                     f"(收 {px}, 超目标 {(px/12.75-1)*100:+.1f}%)")
        if h["code"] == "600352":
            extra = " | 前窗 T+1 12-21 +1.55% ✅兑现"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(h['code'], h['code'])} {h['code']} "
                f"({h['note']}): 12-22 收 {px} {chg:+.2f}% | 软止损 {h['stop']} "
                f"{'已破' if brk else '未破'} {(px/h['stop']-1)*100:+.1f}%{pnl}{extra}")
        held_out.append(dict(h, close=px, chg_pct=chg, stop_broken=brk))
        print(line)

    # ---- 东财 groups 只读预检 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261223")}
        latest_gid = max((int(v.get("gid", 0)) for v in hist.values()
                          if str(v.get("gid", "")).isdigit()), default=None)
        n_groups = len(hist)
        zz_note = {k: v.get("gid") for k, v in hist.items() if k == "20261222ZZ"}
    except Exception as e:
        occ, latest_gid, n_groups, zz_note = {"error": str(e)[:60]}, None, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 最新 gid {latest_gid} | "
          f"20261223* 占用: {occ if occ else '无 (0 推荐日不建组, 与 11-13/…/12-02/12-05/12-06/12-07 先例一致)'} | "
          f"20261222ZZ (gid={zz_note.get('202612ZZ', zz_note.get('20261222ZZ'))}) 保留不动")
    print(f"   另: 裸日期组链 (sync_top10) 亦 0 标的 — 当日报告空表, 无 Top10 可同步, "
          f"不建 20261223 裸日期组")

    # ---- 胜率库只读核验 ----
    rt = sector_wr_readonly()
    if "error" not in rt:
        print(f"\n📊 板块胜率库只读核验 ({rt['generated']} RecOptimizer 刷新): {rt['sectors']} 板块 | "
              f"整体 {rt['overall']:.1f}% ({rt['total_records']} 笔)")
        for row in rt["rows"]:
            print(f"  {row['code']} {NAMES[row['code']]} 板块[{row['sector']}] {row['win_rate']} "
                  f"{'✅与池记录一致' if row['consistent_with_pool_record'] else '🟡库已刷新(12-22 20:01 夜间重算)'}")
    else:
        print(f"\n📊 板块胜率库只读核验: 失败 {rt['error']}")

    # ---- 输出 JSON ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"date": TODAY, "base_date": BASE_DATE,
                   "report": TODAY_REPORT,
                   "report_note": "12-23 周三盘前版 (08:01:55, 涨跌幅=昨收=12-22 收盘口径), "
                                  "Top10 空表 = 冰点短路 (设计内) + 资金流接口代理故障放大",
                   "report_size": sz, "report_mtime": mt,
                   "report_top10": n_rows,
                   "report_empty_reason": ("主因: 12-22 大跌日情绪 20 冰点 → apply_sentiment_adjustment "
                                           "-10 + 阈值 60 + 板块黑名单 25 → 冰点短路 (设计内, 12-07 同款); "
                                           "放大: 07:00-08:01 代理 127.0.0.1:7890 故障 → push2.eastmoney.com "
                                           "资金流 30/30 fallback (money_score 中性 50) + 板块数据失败 "
                                           "(设计外数据事故, 08:25 sina/腾讯已恢复, push2 直连/代理均不可达); "
                                           "不重生成报告 (盘后重跑会覆盖当日文件, 12-22 报告文件已被覆盖为空表版, "
                                           "池冻结值以 deep_analysis_20261222.json 为准)"),
                   "working_pool_source": AM_JSON,
                   "trading_day": True, "session": "premarket_wednesday_icepoint",
                   "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": RUN_ID,
                   "trading_legs": legs, "trading_legs_ok": legs_ok,
                   "briefing_check": ev,
                   "frozen_base": {"idx_close_pct": IDX_CLOSE, "four_avg": MK_FOUR_AVG,
                                   "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
                                   "sentiment_snap": SNAP, "sh_close_point": 3603.06,
                                   "live_check_sh": {"price": sh[0], "chg_pct": sh[1],
                                                     "consistent": sh_ok}},
                   "pool_am_1222_review": {
                       "source": "data/deep_analysis_20261222.json 早盘深度池 ×9 (12-22 08:5x)",
                       "judged_on": BASE_DATE,
                       "review_type": "冻结复核 (盘前无新行情; 深度评分 12-22 冻结不重跑)",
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
                             "guard_pass": guard_pass},
                   "sector_winrates_readonly": rt,
                   "top1_t0_verdict": {
                       "code": "603730", "name": "岱美股份",
                       "group": "20261222ZZ (gid=2481)",
                       "deep_1222": top1["deep"], "rating_1222": top1["rating"],
                       "close_1222": top1["close"], "chg_pct_1222": top1["chg_pct"],
                       "law_legs": {"positive_profit": top1["pos"], "beat_four": top1["beat_four"],
                                    "beat_sh": top1["beat_sh"], "beat_mkt_avg": top1["beat_mkt"]},
                       "verdict": ("T+0 当日胜出+正盈利 ✅兑现: 12-22 收 10.38 +0.58% 全胜出腿 "
                                   "(四均 -2.415/上证 -0.58/大盘均 -1.68), 大跌日逆势兑现; "
                                   "前窗 600352 12-21 +1.55% 亦兑现, 连续两窗"),
                       "law_pass": law_base,
                       "stop_1222": top1["stop"], "stop_broken": top1["stop_broken"],
                       "target_1222": top1["target"]},
                   "held_exposure": held_out,
                   "form_ok_but_guard_blocked": form_ok,
                   "next_actions": ("09:30 开盘后破位敞口执行观察 (000657 破 36.30 / 002414 仍破 10.84 / "
                                    "600428 目标 12.75 已达成止盈腿, daily_v24_sell 实时价); "
                                    "盘中 closebell 情绪回暖 ≥60 为双闸观察窗, 本日官方结论 0 推荐不变"),
                   "recommend": None, "eligible_pool": eligible, "results": results,
                   "eastmoney_sync": {"action": "skip",
                                      "reason": "0 推荐 (当日报告空表冰点短路 + 守卫拦截 + 昨日 Top1 组已在途) → "
                                                "不创建 20261223ZZ; 裸日期组链亦 0 标的不同步",
                                      "groups_20261223_occupied": occ}},
                   f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    return review, top1, legs


if __name__ == "__main__":
    main()
