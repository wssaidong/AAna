#!/usr/bin/env python3
"""
backtest/run_strategy_v27_t3.py — AAna 策略B（强势结构 + 环境闸门）回测

口径（全部用真实历史数据，不做模拟）：
  · 标的池：~/.aana/market_store.db（362 只 × 363 个交易日的日线，qfq 口径）
  · 买入：T 日收盘封板 → **T+1 开盘买入**（封板股收盘买不进，必须用可执行口径）
  · 卖出：持有 N 日（默认 3 日）在收盘卖出
  · 参照 1：全市场无条件 T+3（随机买的水平）
  · 参照 2：AAna 现状（data/rec_feedback.csv 的历史推荐，剔除周末幽灵行）
  · 参照 3：环境闸门单独作用（对 AAna 现状池加闸门）
  · 策略B：强势结构（封板 + 振幅≤8%），可选叠加环境闸门

用法：
    cd ~/code/AAna && .venv/bin/python backtest/run_strategy_v27_t3.py
    .venv/bin/python backtest/run_strategy_v27_t3.py --hold-days 3 --json ~/.aana/backtest_v27.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
import statistics
import sys
from collections import defaultdict
from datetime import datetime

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, "scripts"))

from market_regime import compute_regime, evaluate_gate  # noqa: E402
from strong_structure import pick_structure_candidates  # noqa: E402

DB = os.path.expanduser("~/.aana/market_store.db")
FEEDBACK = os.path.join(PROJECT, "data", "rec_feedback.csv")


# ── 工具 ─────────────────────────────────────────────────────────────
def load_series() -> dict[str, list[tuple]]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT symbol, date, open, high, low, close FROM stock_daily "
        "WHERE adjust='qfq' ORDER BY symbol, date"
    ).fetchall()
    con.close()
    series: dict[str, list[tuple]] = defaultdict(list)
    for sym, d, o, h, l, c in rows:
        series[sym].append((d, o, h, l, c))
    return series


def stat(rows: list[tuple[str, float]], label: str, min_days: int = 30) -> dict:
    if not rows:
        return {"label": label, "n": 0}
    wins = sum(1 for _, r in rows if r > 0)
    days = sorted({d for d, _ in rows})
    half = len(days) // 2
    tr = {d for d in days[:half]}
    te = {d for d in days[half:]}
    t = [r for d, r in rows if d in tr]
    e = [r for d, r in rows if d in te]
    return {
        "label": label,
        "n": len(rows),
        "days": len(days),
        "win_rate": round(wins / len(rows) * 100, 1),
        "mean": round(statistics.mean(r for _, r in rows), 2),
        "median": round(statistics.median(r for _, r in rows), 2),
        "train_win": round(sum(1 for r in t if r > 0) / len(t) * 100, 1) if t else None,
        "test_win": round(sum(1 for r in e if r > 0) / len(e) * 100, 1) if e else None,
        "sufficient": len(days) >= min_days,
    }


def show(s: dict) -> None:
    if not s.get("n"):
        print(f"  {s['label']:<46} 无样本")
        return
    flag = "" if s.get("sufficient") else "  ⚠️覆盖不足30日"
    print(f"  {s['label']:<46} 胜率 {s['win_rate']:5.1f}%  均值 {s['mean']:+6.2f}%  "
          f"n={s['n']:<5}{s['days']:>3}日  前{s.get('train_win')}% / 后{s.get('test_win')}%{flag}")


# ── 主流程 ───────────────────────────────────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hold-days", type=int, default=3)
    ap.add_argument("--max-amplitude", type=float, default=8.0)
    ap.add_argument("--min-breadth", type=float, default=50.0,
                    help="环境闸门：上涨家数占比下限（达标才开仓）")
    ap.add_argument("--json", default=os.path.expanduser("~/.aana/backtest_v27.json"))
    args = ap.parse_args()

    print("=" * 96)
    print(f"AAna 策略B 回测 · 持有 {args.hold_days} 日 · 振幅上限 {args.max_amplitude}% · "
          f"闸门(上涨家数≥{args.min_breadth:.0f}%)")
    print("=" * 96)

    series = load_series()
    sym_dates = {s: [x[0] for x in seq] for s, seq in series.items()}
    all_dates = sorted({d for seq in series.values() for d, *_ in seq})
    print(f"标的池 {len(series)} 只 / {len(all_dates)} 个交易日 / {all_dates[0]} ~ {all_dates[-1]}")

    # ── 参照 1：全市场无条件 ──
    fwd_rows: list[tuple[str, float]] = []
    for sym, seq in series.items():
        for i in range(len(seq) - args.hold_days):
            p0 = seq[i][4]
            if p0:
                fwd_rows.append((seq[i][0], (seq[i + args.hold_days][4] / p0 - 1) * 100))
    print("\n════ 参照组 ════")
    base_market = stat(fwd_rows, f"全市场无条件 T+{args.hold_days}（随机买的水平）")
    show(base_market)

    # ── 参照 2/3：AAna 现状池（含/不含闸门）──
    feedback_rows: list[tuple[str, float]] = []
    if os.path.exists(FEEDBACK):
        seen_pairs: set[tuple[str, str]] = set()
        with open(FEEDBACK, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rec_date = (r.get("rec_date") or "")[:10]
                code = (r.get("code") or "").strip()
                try:
                    dt = datetime.strptime(rec_date, "%Y-%m-%d")
                except ValueError:
                    continue
                if dt.weekday() >= 5:      # 剔除周末幽灵行
                    continue
                try:
                    ret = float(r.get(f"ret_{args.hold_days}d") or "")
                except ValueError:
                    continue
                key = (rec_date, code)      # 同一 (推荐日, 代码) 只算一次
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                feedback_rows.append((rec_date, ret))
    cur = stat(feedback_rows, f"AAna 现状（v2.4 尾盘评分池）T+{args.hold_days}")
    show(cur)

    # 闸门：对 AAna 现状池按市场环境过滤
    gate_cache: dict[str, dict] = {}
    def gate_of(d: str) -> dict:
        if d not in gate_cache:
            reg = compute_regime(date=d)
            gate_cache[d] = evaluate_gate(reg)
        return gate_cache[d]

    gated_cur = [(d, r) for d, r in feedback_rows
                 if gate_of(d)["position_ratio"] > 0 and
                 (compute_regime(date=d).breadth_up_pct or 0) >= args.min_breadth]
    g = stat(gated_cur, f"AAna 现状 + 环境闸门（上涨≥{args.min_breadth:.0f}%）")
    show(g)

    # ── 策略B：强势结构 ──
    print("\n════ 策略B：强势结构（封板 + 振幅收敛）════")
    struct_rows: list[tuple[str, float]] = []
    struct_gated: list[tuple[str, float]] = []
    n_days_with_cand = 0
    for d in all_dates:
        cands = pick_structure_candidates(date=d, top_n=10, max_amplitude=args.max_amplitude)
        if not cands:
            continue
        n_days_with_cand += 1
        reg = compute_regime(date=d)
        gate_on = (reg.breadth_up_pct or 0) >= args.min_breadth
        for c in cands:
            sym = c.code
            seq = series.get(sym)
            if not seq or c.next_open is None:
                continue
            try:
                i = sym_dates[sym].index(d)
            except ValueError:
                continue
            j = i + 1 + args.hold_days - 1     # 次日开盘买入 → 持有 N 日后收盘卖
            if j >= len(seq):
                continue
            ret = (seq[j][4] / c.next_open - 1) * 100
            struct_rows.append((d, ret))
            if gate_on:
                struct_gated.append((d, ret))
    b = stat(struct_rows, f"策略B 纯 T+{args.hold_days}（T+1开盘买）")
    show(b)
    bg = stat(struct_gated, f"策略B + 闸门（上涨≥{args.min_breadth:.0f}%）")
    show(bg)
    print(f"  （有强势结构候选的交易日: {n_days_with_cand} / {len(all_dates)}）")

    # ── 汇总 ──
    print("\n════ 结论（按 T+%d 胜率排序）════" % args.hold_days)
    rows = [x for x in (base_market, cur, g, b, bg) if x.get("n")]
    rows.sort(key=lambda x: -x["win_rate"])
    for s in rows:
        show(s)

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "hold_days": args.hold_days,
        "max_amplitude": args.max_amplitude,
        "gate_min_breadth": args.min_breadth,
        "results": [x for x in (base_market, cur, g, b, bg) if x.get("n")],
    }
    os.makedirs(os.path.dirname(args.json), exist_ok=True)
    with open(args.json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"\n  结果已存: {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
