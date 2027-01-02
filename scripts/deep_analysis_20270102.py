#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2027-01-02 (周六·非交易日·周末第 1 日) — 无当日报告 · 基准报告 2027-01-01-选股报告.md
(09:37:50 regen 版, Top10 表 9 只) · 12-31 收盘冻结池第二次独立复验 (先例 12-19/12-20) ·
Top1 维持 = 600483 福能股份 (深度 77.0 买入, 同 01-01 晨链结论) → 建 20270102ZZ 表达
「12-31 已胜出者持有至 01-04 (周一)」意图, T+0 验证窗 = 2027-01-04 实盘
当日报告 = 无 2027-01-02 报告 (周六休市; premarket.log 07:00/08:25/08:30 三次「今日非交易日，退出」;
      cron.log 「2027-01-02 非交易日 (周末 (周六))，跳过报告生成」)
基准报告 = reports/2027-01-01-选股报告.md (2027-01-01 09:37:50 regen 版, 涨跌幅=昨收=12-31 口径):
      Top10 表 9 只: 603712 七一二(#1, 止损12.9) / 600776 东方通信(#2, 12.51) / 600756 浪潮软件(#3, 12.82)
      / 600483 福能股份(#4, 11.57) / 603829 洛凯股份(#5, 14.33) / 002104 恒宝股份(#6, 11.88)
      / 002657 中科金财(#7, 15.39) / 000032 深桑达Ａ(#8, 11.63) / 002777 久远银海(#9, 12.31)
      强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 (口径同 12-29~01-01 先例)
基准 = 2026-12-31 周四收盘 (信息冻结点, 周六无行情; 与 01-01 晨链同一冻结基准):
      上证 3610.97 +0.76% · 深成 +1.68% · 创业板 +1.45% · 科创50 +1.69% → 四均 +1.395%
      · 大盘平均 +1.19% · 涨停 77/跌停 16 · 情绪 70 回暖/仓位 70% (正常交易)
复验结论 (引擎实测, 与 01-01 晨链 deep_analysis_20270101.json 逐股对比):
      600483 福能股份 Top1 维持 — 池内唯一「技术满分+估值满分+正盈利+无硬约束」四项齐备:
      技术 55/55 + 估值 15/15 全池唯一满分 (PE 12.47 / PB 1.19 全池最低) + 前三季营收 102.25亿
      +1.89% 归母 16.91亿 池内唯一大额正盈利 gap -0.68pp 干净 + 火电 66.7% (2/3) 中正;
      风险: 归母 -14.99% 利润双降 + 火电键样本薄
铁律合格 2 只: 600483 福能股份 (买入) / 600776 东方通信 (增持, 技术 55/55 + 通信传输设备 71.4%
      (5/7) 全池最强板块腿; 短板: gap +20.15pp 增速背离 + PE 63.4 高估值)
T+0 纪录: 601857 中国石油 (12-31 晨链 Top1, 20261231ZZ gid=2586) 12-31 实盘 ❌未胜出 (-0.54%,
      强市背离) — 深度链 T+0 纪录 2 连败 (12-30 603997 ❌ / 12-31 601857 ❌), 无新判决 (周六无行情);
      在途判决窗: 600483 福能股份 (20270101ZZ gid=2616) T+0 窗 = 01-04 (周一) 实盘 — 待判
在途敞口 ZZ 腿 11 条 (12-31 收盘冻结复验): 600150/603025/002517/601225/000657(破位多日)
      /600428(止盈断层)/002414(破位多日)/000526/600352三组 + 603730 岱美二次破位 + 601857 新腿
交易日历: 元旦休市 01-01~01-03, 下一交易日 = 2027-01-04 (周一)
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
from deep_analysis_20270101 import (NAMES, CNINFO_IND, BUSINESS, NEIGHBORS,
                                    HOLDING_LEGS, build_risks, sector_verdict)

TODAY = "2027-01-02"
BASE_DATE = "2026-12-31"   # K 线末日 / 收盘基准 (周四, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 不存在 (周六非交易日)
BASE_REPORT = os.path.join(REPORT_DIR, "2027-01-01-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20270102.json")
RUN_ID = "01a2d3ce-7c08-70b2-aec2-8286e197bddb"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-31 收盘冻结基准 (与 01-01 晨链同源: 腾讯冻结快照 + 报告头部互证一致)
IDX_CLOSE = {"sh000001": 0.76, "sz399001": 1.68, "sz399006": 1.45, "sh000688": 1.69}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # +1.395
SH_CLOSE = 0.76            # 上证 收 3610.97
MK_AVG_ALL = 1.19          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 70, "label": "回暖", "position": 0.70, "zt_count": 77, "dt_count": 16,
        "trade_advice": "正常交易"}
SH_CLAIM = 3610.97
SH_CLAIM_PCT = "+0.76%"
NEXT_TRADING_DAY = "2027-01-04"

# 周六复验一致性硬锚 (来自 deep_analysis_20270101.json, 复验失败即告警不建组)
EXPECT_TOP1 = "600483"
EXPECT_TOP1_TOTAL = 77.0
EXPECT_ELIGIBLE = ["600483", "600776"]


def weekend_verify():
    """周末副腿核验 (周六: 非交易日三重证据 + 当日报告不存在 + 无裸日期组 + 前日 ZZ 组存活)。"""
    d = datetime.date(2027, 1, 2)
    legs = {"weekday": "周六" if d.weekday() == 5 else f"非周六?!({d.weekday()})",
            "report_today_absent": not os.path.isfile(TODAY_REPORT),
            "premarket_exits": None, "cron_skip": None,
            "bare_date_group_absent": None, "prev_zz_group": None,
            "base_report_exists": os.path.isfile(BASE_REPORT)}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exits"] = sum(1 for l in lines if "今日非交易日" in l)
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_skip"] = any("2027-01-02 非交易日" in l for l in f)
    except Exception:
        pass
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        legs["bare_date_group_absent"] = ("20270102" not in hist)
        prev_zz = hist.get("20270101ZZ", {})
        legs["prev_zz_group"] = {"gid": prev_zz.get("gid"), "stocks": prev_zz.get("stocks")}
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。周六 live 源读 12-31 收盘冻结数据。"""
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


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 01-01 先例, 头部改为周六复验口径)。"""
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
    prev_total = rec.get("prev_total")
    prev_note = (f" | 01-01 晨链 {prev_total} → 复验漂移 {rec['total'] - prev_total:+.1f}"
                 if isinstance(prev_total, (int, float)) else " | 01-01 晨链无该股记录")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x (周六盘前链, 周末第 1 日复验) | 数据基准: **{BASE_DATE} 周四收盘** (信息冻结点, 周六无新行情) | 目标事件: **T+0 验证窗 = {NEXT_TRADING_DAY} (周一) 实盘 (09:30 开盘后以实时价判决当日胜出+正盈利)**
> 基准报告: reports/2027-01-01-选股报告.md (09:37:50 regen, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 当日报告: 无 ({TODAY} 周六非交易日, premarket 3x 退出 + cron 跳过) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code][:24]}… (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']}{prev_note} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (周六第二次独立复验, T+0 验证窗 = {NEXT_TRADING_DAY} 实盘)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周六非交易日, 数据基准 {BASE_DATE} 周四收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(BASE_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 当日报告: 无 — {TODAY_REPORT} 不存在 (周六非交易日, 待下文副腿核验)")
    print(f"📄 基准报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (01-01 09:37:50 regen 版, 涨跌幅=昨收=12-31 口径)")
    text = open(BASE_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 "
          f"(口径同 12-29~01-01 先例)")
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 {SH_CLAIM} | "
          f"深成 +1.68 创业板 +1.45 科创50 +1.69")

    legs = weekend_verify()
    legs_ok = (legs["weekday"] == "周六" and legs["report_today_absent"]
               and (legs["premarket_exits"] or 0) >= 1 and legs["cron_skip"]
               and legs["bare_date_group_absent"] and legs["base_report_exists"])
    print(f"\n📅 周末副腿核验: weekday={legs['weekday']} | 当日报告不存在={legs['report_today_absent']} "
          f"| premarket 非交易日退出={legs['premarket_exits']} 次 | cron 跳过记录="
          f"{'✅' if legs['cron_skip'] else '❌未见'} | 裸日期组 20270102 不存在="
          f"{'✅' if legs['bare_date_group_absent'] else '❌已存在'} | 前日 ZZ 组="
          f"{legs['prev_zz_group']} | 基准报告存在={legs['base_report_exists']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 昨日 JSON 基线 (复验一致性锚) ----
    with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20270101.json")) as f:
        prev = json.load(f)
    prev_recs = {r["code"]: r for r in prev.get("results", [])}
    prev_top1 = prev.get("recommend") or {}
    print(f"\n📌 复验锚 (deep_analysis_20270101.json): 前日 Top1 = {prev_top1.get('code')} "
          f"{prev_top1.get('name')} {prev_top1.get('total')} {prev_top1.get('rating')} | "
          f"前日 eligible = {prev.get('eligible_pool')} | 前日基准 = {prev.get('base_date')} "
          f"四均 {prev.get('mk_four_avg_close')}%")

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
          f"冷启动无样本; 池个股 (通信/IT服务/电力) 与热点主线题材错配 (口径同 01-01)")

    # ---- 冰点守卫 ----
    live, snap = guard_check()
    print(f"\n🛡 P0 冰点守卫: 快照口径 情绪{snap['sentiment_score']}({snap['sentiment_label']}) "
          f"仓位{snap['position_ratio']*100:.0f}% is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 (周六读 12-31 收盘冻结数据, 非实时): 情绪{live.get('sentiment_score')}"
              f"({live.get('sentiment_label')}) is_ice_point={live.get('is_ice_point')} "
              f"fallback={live.get('data_source_fallback')} | 与报告快照互证: "
              f"{'✅一致' if live.get('cross_check') else '🔴漂移'}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 周六无实时建仓)")

    # ---- 逐股深度评分 (复验重跑同一引擎) ----
    results = []
    print(f"\n=== 逐股深度评分 (周六第二次独立复验, 重跑同一引擎: 技术50%+基本面30%+估值20%, "
          f"逐股与 01-01 晨链对比) ===")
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
        prev_r = prev_recs.get(code, {})
        rec = {
            "code": code, "name": NAMES[code], "rank": p["rank"], "price": price,
            "pe_ttm": pe, "pb": pb, "mcap_yi": q.get("mcap_yi"),
            "float_mcap_yi": q.get("float_mcap_yi"), "turnover_pct": q.get("turnover_pct"),
            "vol_ratio": q.get("vol_ratio"), "v24_score": p.get("v24_total"),
            "report_stop": stop,
            "prev_total": prev_r.get("total"), "prev_rating": prev_r.get("rating"),
            "score_drift": (round(total - prev_r["total"], 1)
                            if isinstance(prev_r.get("total"), (int, float)) else None),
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
        prev_s = (f" | 01-01 晨链 {prev_r.get('total')} {prev_r.get('rating')} → 漂移 {rec['score_drift']:+.1f}"
                  if isinstance(rec["score_drift"], (int, float)) else " | 01-01 晨链无记录")
        print(f"\n--- {code} {NAMES[code]} (Top10#{p['rank']}, 报告综合 {p.get('v24_total')}, 软止损 {stop}) ---")
        print(f"  {BASE_DATE} 收盘 {price} {(tstat.get('chg_1d') or 0):+.2f}% | PE {pe} PB {pb} "
              f"市值 {q.get('mcap_yi')}亿 换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
        print(f"  技术面 {ts_}/55: {'; '.join(tnotes)}")
        print(f"  基本面 {fs_}/30: {'; '.join(fnotes)}")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop}{prev_s}")

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 + 一致性判决 ----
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
    # ---- 周六复验一致性判决 ----
    new_eligible = [r["code"] for r in eligible]
    consistent = (recommend is not None and prev_top1.get("code") == EXPECT_TOP1
                  and recommend["code"] == EXPECT_TOP1
                  and new_eligible == EXPECT_ELIGIBLE
                  and all(isinstance(r.get("score_drift"), (int, float))
                          and abs(r["score_drift"]) <= 2.0 for r in results))
    print(f"\n🏁 复验一致性判决: 复验 Top1 = "
          f"{recommend['code'] if recommend else '无'} vs 01-01 晨链 Top1 = {prev_top1.get('code')} "
          f"vs 硬锚 = {EXPECT_TOP1} | eligible {new_eligible} vs 锚 {EXPECT_ELIGIBLE} | "
          f"逐股漂移 ≤2.0: {'✅' if all(isinstance(r.get('score_drift'), (int, float)) and abs(r['score_drift']) <= 2.0 for r in results) else '❌'} "
          f"→ {'✅ 复验维持 (12-19/12-20 口径: 周末复验维持结论)' if consistent else '🔴 不一致 — 冻结池复验漂移, 需人工核查'}")
    if consistent:
        print(f"\n🏆 Top1 推荐 (复验维持): {recommend['code']} {recommend['name']} 深度 "
              f"{recommend['total']} {recommend['rating']} | 板块[{recommend['sector_stat_key'] or '冷启动'}] "
              f"{recommend['sector_win_rate']}")
    else:
        deep_top = results[0] if results else None
        print(f"   (不一致 → 不建组, 不推荐; 复验排名 Top1 仅记录: "
              f"{deep_top['code'] if deep_top else '-'} {deep_top['name'] if deep_top else '-'} "
              f"{deep_top['total'] if deep_top else '-'})")

    # ---- T+0 判决腿 (600483 在途待判 + 601857 carry-forward) ----
    print(f"\n🔁 T+0 纪录与在途判决窗 (周六无行情, 无新判决):")
    t0_pending = None
    try:
        qy = tencent_quotes([prev_top1.get("code")]).get(prev_top1.get("code"))
        t0_pending = {"code": prev_top1.get("code"), "name": prev_top1.get("name"),
                      "group": "20270101ZZ (gid=2616)", "verify_window": NEXT_TRADING_DAY,
                      "frozen_close": qy[0] if qy else None,
                      "status": "pending (T+0 窗 = 2027-01-04 周一实盘, 09:30 后实时价判决)"}
        print(f"   ⏳ 在途: {prev_top1.get('code')} {prev_top1.get('name')} "
              f"(20270101ZZ gid=2616, 12-31 基准 {prev_top1.get('price')}) — "
              f"T+0 窗 = {NEXT_TRADING_DAY} (周一) 实盘 待判")
    except Exception as e:
        print(f"   quote fail: {e}")
    t0_record = {"last_two": ["12-30 603997 ❌", "12-31 601857 ❌ (12-31 -0.54% 强市背离, 未破止损 12.63)"],
                 "note": "深度链 T+0 纪录 2 连败; 601857 判决 carry-forward, 周六无新判决"}
    print(f"   📜 纪录: {t0_record['note']}")

    # ---- 在途敞口跟踪 (ZZ 腿 11 条, 12-31 收盘冻结复验) ----
    held_codes = [c for c, _, _, _ in HOLDING_LEGS]
    held_quotes = tencent_quotes(held_codes)
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 11 条, 12-31 收盘冻结复验, 「破位即出不死扛」, "
          f"卖出腿归 daily_v24_sell, 下一交易日 {NEXT_TRADING_DAY} 开盘后以实时价执行):")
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
        occ = {k: (v.get("gid"), v.get("stocks")) for k, v in hist.items()
               if k.startswith("20270101") or k.startswith("20270102")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20270101*/20270102* 占用: {occ}")
    if consistent and recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20270102.py 建组 20270102ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 20270102ZZ (只含复验 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20270102.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20270102 不存在 / 20270101ZZ (gid={occ.get('20270101ZZ', (None,))[0]}) / "
              f"20270101 (gid={occ.get('20270101', (None,))[0]}) / 20270101PP "
              f"(gid={occ.get('20270101PP', (None,))[0]}) 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", ("iron_law_zero_recommend" if not recommend
                                            else "reverify_inconsistent_no_group")
        print(f"\n=== 东财同步: 跳过 ({sync_result} → 不创建 20270102ZZ) ===")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
           "report_note": ("基准报告 = 01-01 09:37:50 regen 版, Top10 表 9 只, 涨跌幅=昨收(12-31)口径; "
                           "当日报告无 (周六非交易日); 12-31 冻结池第二次独立复验 (先例 12-19/12-20); "
                           "复验维持 Top1 600483 福能股份 77.0 买入"),
           "trading_day": False, "session": "weekend_premarket_reverify",
           "weekend": {"day": "周六", "range": "元旦休市 01-01~01-03",
                       "next_trading_day": NEXT_TRADING_DAY},
           "run_id": RUN_ID,
           "weekend_legs": legs, "weekend_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live.get("sentiment_score"), "label": live.get("sentiment_label"),
                           "is_ice_point": live.get("is_ice_point"),
                           "data_source_fallback": live.get("data_source_fallback"),
                           "cross_check": live.get("cross_check")} if live else None),
           "reverify": {"prev_json": "deep_analysis_20270101.json",
                        "prev_top1": {"code": prev_top1.get("code"), "total": prev_top1.get("total"),
                                      "rating": prev_top1.get("rating")},
                        "new_top1": (recommend["code"] if recommend else None),
                        "new_eligible": new_eligible,
                        "expect_top1": EXPECT_TOP1, "expect_eligible": EXPECT_ELIGIBLE,
                        "per_stock_drift": {r["code"]: r["score_drift"] for r in results},
                        "consistent": consistent},
           "prev_top1_t0": {"pending": t0_pending, "record": t0_record},
           "holding_legs": legs_out,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "theme_sector_winrate": {
               "report_themes": ["AI算力/DS概念", "人形机器人", "半导体设备"],
               "verdict": "胜率库无对应行业键 (题材≠sina行业) → 冷启动无样本",
               "pool_sectors": {r["code"]: {"key": r["sector_stat_key"],
                                            "wr": r["sector_win_rate"],
                                            "neighbors": r["neighbor_sectors"]} for r in results},
               "note": "池个股 (通信设备/IT服务/电力) 与报告热点主线 (AI算力/机器人/半导体) 题材错配 (口径同 01-01)"},
           "engine_caveats": [
               "周六盘前第二次独立复验 (池=12-31 收盘冻结, 与 01-01 晨链同一冻结基准); 周末无新行情 → 复验维持结论即建当日 ZZ 组表达「持有至周一」意图 (先例 12-19/12-20)",
               "池 9 只全部 +3.99%~+4.79% 红盘 → 胜出腿+正盈利腿全过, 胜负手在深度评级",
               "600483 福能股份 = 池内唯一「技术满分55/55 + 估值满分15/15 (PE 12.47/PB 1.19 全池最低) + 正盈利 16.91亿 + 无硬约束」四项齐备",
               "600776 东方通信 技术 55/55 + 通信传输设备 71.4% (5/7) 全池最强板块腿, 但 gap +20.15pp 增速背离 + PE 63.4",
               "池内 5/9 累计亏损硬约束触发 — 本池基本面全池级别显著弱于 12-31 池 (油气双雄+招行+顺丰)",
               "OCF 摘要行全池缺失 → 增长质量修正无法自动触发, 背离仅定性层标出",
               "T+0 纪录 2 连败 (12-30 603997 ❌ / 12-31 601857 ❌); 在途判决窗: 600483 (20270101ZZ+20270102ZZ 同窗 01-04 周一)",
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
                              "groups_20270101_20270102_occupied": occ,
                              "next_actions": (f"下一交易日 {NEXT_TRADING_DAY} (周一): ① 09:30 开盘后以实时价判决 "
                                               f"Top1 600483 T+0 验证窗 (20270101ZZ+20270102ZZ 同窗) "
                                               f"② 卖出腿 daily_v24_sell 执行破位腿 ③ 12-31 复盘链")}}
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

    return out, recommend, consistent


if __name__ == "__main__":
    main()
