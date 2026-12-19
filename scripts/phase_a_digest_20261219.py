#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase A: 2026-12-19 (周六) 数据采集 digest — 12-18 收盘冻结口径。
打印每只候选股的行情/技术/财务/板块胜率摘要, 供定性层 (BUSINESS/RISKS) 撰写。"""
import sys, os, json, re, time
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests
import data_sources as ds
from deep_analysis_20261022 import kline, tech_score, val_score, rating_of
from deep_analysis_20261203 import fin_extract, quality_metrics, fund_score_with, yoy_disp

POOL = {"600660": "福耀玻璃", "601888": "中国中免", "603088": "宁波精达", "603978": "深圳新星",
        "603990": "麦迪科技", "600352": "浙江龙盛", "601298": "青岛港", "002364": "中恒电气",
        "000969": "安泰科技", "002931": "锋龙股份"}
INDICES = {"sh000001": "上证", "sz399001": "深成", "sz399006": "创业板", "sh000688": "科创50"}

def idx_quote(sym):
    r = requests.get(f"https://qt.gtimg.cn/q={sym}", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    m = re.search(r'v_(?:sh|sz)\d+="([^"]+)"', r.text)
    p = m.group(1).split("~")
    return float(p[3]), float(p[32]), p[30]

print("=== 指数冻结核验 (周六=周五 12-18 收盘) ===")
for sym, nm in INDICES.items():
    px, chg, ts = idx_quote(sym)
    print(f"{nm} {sym}: {px} {chg:+.2f}% (ts {ts})")

print("\n=== 逐股采集 ===")
for code, name in POOL.items():
    try:
        q = ds.tencent_quote([code]).get(code, {})
    except Exception as e:
        q = {}; print(f"{code} quote fail: {e}"); continue
    price, pe, pb = q.get("price"), q.get("pe_ttm"), q.get("pb")
    try:
        kl = kline(code)
        ts_, tnotes, tstat = tech_score(kl, price)
    except Exception as e:
        ts_, tnotes, tstat = None, [f"kline fail: {e}"], {}
    try:
        fin = fin_extract(code)
    except Exception as e:
        fin = {"error": str(e)[:80]}
    qm = quality_metrics(fin)
    try:
        ind = ds.industry_for_code(code)
    except Exception as e:
        ind = f"FAIL {e}"
    print(f"\n--- {code} {name} ---")
    print(f"  行情: 12-18收 {price} | PE {pe} PB {pb} | 总市值 {q.get('mcap_yi')}亿 流通 {q.get('float_mcap_yi')}亿 "
          f"| 换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
    print(f"  技术({ts_}/55): {'; '.join(tnotes)[:300]}")
    if "error" in fin:
        print(f"  财务: FAIL {fin['error']}")
        continue
    print(f"  财务[{fin['period']}]: 营收 {fin['rev_cum']/1e8:.2f}亿 {fin['rev_yoy']:+.2f}% | "
          f"归母 {fin['gm_cum']/1e8:.2f}亿 ({yoy_disp(fin['gm_cum'], fin['gm_prior_cum'])}) | "
          f"扣非 {fin['kf_cum']/1e8:.2f}亿 ({yoy_disp(fin['kf_cum'], fin['kf_prior_cum'])})")
    print(f"    Q3单季: 营收 {(qm.get('q_rev') or 0)/1e8:.2f}亿 ({(qm.get('q_rev_yoy') or 0):+.1f}%) | "
          f"归母 {(qm.get('q_gm') or 0)/1e8:.3f}亿 vs prior {(qm.get('q_gm_prior') or 0)/1e8:.3f}亿 | "
          f"扣非 {(qm.get('q_kf') or 0)/1e8:.3f}亿 vs prior {(qm.get('q_kf_prior') or 0)/1e8:.3f}亿")
    print(f"    ROE {fin['roe']}% 负债率 {fin['debt_ratio']}% BPS {fin['bps']} | "
          f"OCF {'%.2f亿' % (fin['ocf_cum']/1e8) if fin['ocf_cum'] is not None else '缺失'} | "
          f"TTM比 {(qm['ttm_ratio'] or 0):.3f}")
    flags = [k for k in ("loss_cum", "distorted", "pe_trap", "triggered") if qm.get(k)]
    print(f"    修正旗标: {flags or '无'} | gap {(qm['gap'] or 0):+.1f}pp")
    print(f"  板块(sina): {ind}")
print("\n=== 板块胜率库 (rec_tuning.json) ===")
with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
    rt = json.load(f)
ss = rt.get("sector_stats", {})
print(f"库: {rt.get('generated_at','')[:10]} | {len(ss)} 板块 | 整体胜率 {rt.get('overall_win_rate')}% "
      f"({rt.get('total_records')} 笔) | 阈值 {rt.get('threshold')}")
for code, name in POOL.items():
    try:
        ind = ds.industry_for_code(code)
    except Exception:
        ind = None
    if ind and ind in ss:
        s = ss[ind]
        print(f"{code} {name}: [{ind}] {s.get('win_rate')}% ({s.get('win_count')}/{s.get('count')})")
    else:
        print(f"{code} {name}: [{ind}] 无记录(冷启动)")
