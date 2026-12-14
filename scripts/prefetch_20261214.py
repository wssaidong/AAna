#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预拉 2026-12-14 池 10 只: 财务摘要 + sina 行业 + 腾讯快照 + 板块胜率, 供定性层编写。"""
import sys, os, json, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import data_sources as ds
from deep_analysis_20261203 import fin_extract, quality_metrics, yoy_disp

CODES = ["603486", "603379", "603040", "600505", "603708",
         "600895", "603025", "603711", "603915", "600694"]
NAMES = {"603486": "科沃斯", "603379": "三美股份", "603040": "新坐标", "600505": "西昌电力",
         "603708": "家家悦", "600895": "张江高科", "603025": "大豪科技", "603711": "香飘飘",
         "603915": "国茂股份", "600694": "大商股份"}

with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
    rt = json.load(f)
sector_stats = rt.get("sector_stats", {})

for code in CODES:
    print(f"\n===== {code} {NAMES[code]} =====")
    try:
        q = ds.tencent_quote([code]).get(code, {})
        print(f"行情: 价 {q.get('price')} chg {q.get('change_pct')}% PE {q.get('pe_ttm')} PB {q.get('pb')} "
              f"市值 {q.get('mcap_yi')}亿 流通 {q.get('float_mcap_yi')}亿 换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
    except Exception as e:
        print(f"行情 fail: {e}")
    try:
        ind = ds.industry_for_code(code)
        print(f"sina行业: {ind}")
        sec = sector_stats.get(ind)
        if sec:
            print(f"板块胜率: {sec.get('win_rate'):.1f}% ({sec.get('win_count')}/{sec.get('count')})")
        else:
            print("板块胜率: 无记录(冷启动)")
    except Exception as e:
        print(f"行业 fail: {e}")
    try:
        fin = fin_extract(code)
        gm = yoy_disp(fin['gm_cum'], fin['gm_prior_cum'])
        kf = yoy_disp(fin['kf_cum'], fin['kf_prior_cum'])
        print(f"财务({fin.get('period')}): 营收 {fin['rev_cum']/1e8:.2f}亿 ({fin['rev_yoy']:+.2f}%) | "
              f"归母 {fin['gm_cum']/1e8:.2f}亿 ({gm}) | 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf}) | "
              f"ROE {fin['roe']}% | 负债率 {fin['debt_ratio']}% | BPS {fin['bps']}")
        qm = quality_metrics(fin)
        print(f"质量: gap {qm['gap']} loss_cum {qm['loss_cum']} distorted {qm['distorted']} pe_trap {qm['pe_trap']} | "
              f"Q3归母 {(qm['q_gm'] or 0)/1e8:.2f}亿 ({yoy_disp(qm['q_gm'], qm['q_gm_prior'])}) | "
              f"OCF {(qm['ocf_cum'] or 0)/1e8:.2f}亿")
    except Exception as e:
        print(f"财务 fail: {str(e)[:100]}")
