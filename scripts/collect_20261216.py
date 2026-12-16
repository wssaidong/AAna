#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-16 盘前数据采集: 10 只候选池 → JSON 供深度分析定性层与 LLM 分析使用。"""
import sys, os, json, time
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, '/Users/cai/code/AAna/scripts')

import data_sources as ds
from deep_analysis_20261022 import kline, tech_score
from deep_analysis_20261203 import fin_extract, quality_metrics, tencent_quotes

POOL = ["603626", "603112", "600201", "600710", "605068",
        "603298", "600428", "603396", "002603", "002139"]
NAMES = {"603626": "科森科技", "603112": "华翔股份", "600201": "生物股份",
         "600710": "苏美达", "605068": "明新旭腾", "603298": "杭叉集团",
         "600428": "中远海特", "603396": "金辰股份", "002603": "以岭药业",
         "002139": "拓邦股份"}
OUT = os.path.expanduser("~/code/AAna/data/collect_20261216.json")

out = {}
for code in POOL:
    rec = {}
    try:
        q = ds.tencent_quote([code]).get(code, {})
        rec["quote"] = {k: q.get(k) for k in
                        ("price", "pe_ttm", "pb", "mcap_yi", "float_mcap_yi",
                         "turnover_pct", "vol_ratio", "change_pct")}
    except Exception as e:
        rec["quote_err"] = str(e)[:100]
    try:
        kl = kline(code)
        ts_, tnotes, tstat = tech_score(kl, rec.get("quote", {}).get("price"))
        rec["tech"] = {k: tstat.get(k) for k in
                       ("last_date", "kline_len", "chg_1d", "chg_5d", "chg_20d", "chg_60d",
                        "pos20", "rsi14", "hi20", "lo20", "ma5", "ma10", "ma20", "ma60")}
        rec["tech_notes"] = tnotes
    except Exception as e:
        rec["tech_err"] = str(e)[:100]
    try:
        fin = fin_extract(code)
        rec["fin"] = fin
        rec["qm"] = quality_metrics(fin)
    except Exception as e:
        rec["fin_err"] = str(e)[:100]
    try:
        rec["industry_sina"] = ds.industry_for_code(code)
    except Exception as e:
        rec["industry_err"] = str(e)[:100]
    out[code] = rec
    print(f"{code} {NAMES[code]}: done ({len(rec)} keys)", flush=True)
    time.sleep(0.5)

# 基准指数 (盘前 = 12-15 收盘冻结)
try:
    r = tencent_quotes(["sh000001", "sz399001", "sz399006", "sh000688"])
    out["_idx"] = {k.split("0")[0] + ("000001" if "000001" in k else k.replace("sh", "").replace("sz", "")):
                   {"price": v[0], "chg": v[1], "ts": v[2]} for k, v in r.items()}
except Exception as e:
    out["_idx_err"] = str(e)[:100]

with open(OUT, "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=str)
print("JSON:", OUT)
