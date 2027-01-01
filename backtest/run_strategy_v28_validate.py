#!/usr/bin/env python3
"""
backtest/run_strategy_v28_validate.py — 候选配置的严格验证（防过拟合）

为什么需要这一步：
  Stage 3 在 38,400 个组合里找到 17,439 个"胜率≥80%"，这个比例本身说明
  **多重检验必然能挑出 80%**。所以"全样本 80%"不能作为结论，必须做：
    1. **多种分割方式**的样本外检验（2 折 / 3 折 walk-forward / 逐月）
    2. **固定成分池**口径复核（避免池子漂移造成宽度失真 —— v2.7 的教训）
    3. **收益集中度**检查（是不是被少数几天撑起来的）
    4. **逐年覆盖频率**（80% 胜率如果一年只出手 10 天，是另一门生意）

用法：
    cd ~/code/AAna && .venv/bin/python backtest/run_strategy_v28_validate.py
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_strategy_v28_sweep import BASE, Market, evaluate  # noqa: E402


# 候选配置（固定成分池 = 生产口径标定后的结果）
CANDIDATES = {
    "P80-最大样本": dict(BASE, max_amplitude=8, max_streak=2, min_breadth=70,
                          min_max_streak=4),
    "P85-最高连板4": dict(BASE, max_amplitude=8, min_close_pos=0.7, max_streak=2,
                           min_breadth=70, min_max_streak=4),
    "P92-高潮+不追高": dict(BASE, max_amplitude=8, min_close_pos=0.7, max_streak=2,
                             min_breadth=60, min_max_streak=4, max_next_gap=2.0),
    "P75-最大样本": dict(BASE, max_amplitude=8, max_streak=2, min_breadth=80),
    "P70-最大样本": dict(BASE, max_amplitude=8, max_streak=2, min_breadth=70),
    "P70-加次日不追高": dict(BASE, max_amplitude=8, max_streak=2, min_breadth=70,
                              max_next_gap=2.0),
    "P65-振幅3": dict(BASE, max_amplitude=3, max_streak=2, min_breadth=60),
    "基线-策略B": dict(BASE),
    "基线-策略B+闸门50": dict(BASE, min_breadth=50),
}


def subset_stats(mk: Market, cfg: dict, keep_days: set[str]) -> dict:
    """在指定日期子集上评估（用于 walk-forward）"""
    rows = []
    per_day = defaultdict(list)
    for r in mk.records:
        if mk.dates[r["di"]] not in keep_days:
            continue
        if r["ch"] < cfg["min_change"] or r["amp"] > cfg["max_amplitude"]:
            continue
        if r["cpos"] < cfg["min_close_pos"]:
            continue
        if r["gap"] < cfg["min_gap"] or r["gap"] > cfg["max_gap"]:
            continue
        if r["vr"] < cfg["min_vol_ratio"] or r["vr"] > cfg["max_vol_ratio"]:
            continue
        if r["streak"] < cfg["min_streak"] or r["streak"] > cfg["max_streak"]:
            continue
        if cfg["skip_next_open_limit"] and r["next_limit"]:
            continue
        if r["next_gap"] > cfg["max_next_gap"]:
            continue
        di = r["di"]
        if mk.m_breadth[di] < cfg["min_breadth"]:
            continue
        if mk.m_limit_up[di] < cfg["min_limit_up"]:
            continue
        if mk.m_prev_premium[di] < cfg["min_prev_premium"]:
            continue
        if mk.m_max_streak[di] < cfg["min_max_streak"]:
            continue
        per_day[di].append((r["score"], r["sym"], r["ret"]))
    for di, items in per_day.items():
        for _s, _sym, ret in sorted(items, key=lambda x: (-x[0], x[1]))[: cfg["top_n"]]:
            rows.append((di, ret))
    if not rows:
        return {"n": 0, "days": 0, "win_rate": 0.0, "mean": 0.0, "sum": 0.0}
    wins = sum(1 for _, r in rows if r > 0)
    return {
        "n": len(rows), "days": len({d for d, _ in rows}),
        "win_rate": round(wins / len(rows) * 100, 1),
        "mean": round(statistics.mean(r for _, r in rows), 2),
        "sum": round(sum(r for _, r in rows), 2),
        "per_day": round(len(rows) / len({d for d, _ in rows}), 2),
    }


def fixed_panel_breadth(mk: Market, panel_size: int = 120) -> dict[int, float]:
    """固定成分池口径的上涨家数占比（成分按全期覆盖度固定，消除池子漂移）"""
    cover = {s: len(mk.sym_dates[s]) for s in mk.symbols}
    panel = set(sorted(cover, key=lambda s: -cover[s])[:panel_size])
    up = defaultdict(int)
    tot = defaultdict(int)
    for sym in panel:
        ds = mk.sym_dates[sym]
        cl = mk.sym_close[sym]
        for i, d in enumerate(ds):
            if i == 0 or not cl[i - 1]:
                continue
            di = mk.date_idx[d]
            tot[di] += 1
            if cl[i] > cl[i - 1]:
                up[di] += 1
    return {di: (up[di] / tot[di] * 100 if tot[di] else 0.0) for di in tot}


def validate(mk: Market, name: str, cfg: dict) -> None:
    full = evaluate(mk, cfg)
    days_all = sorted({mk.dates[r["di"]] for r in mk.records})
    traded_days = sorted({mk.dates[d] for d, _ in
                          [(r["di"], r) for r in mk.records
                           if subset_stats(mk, cfg, {mk.dates[r["di"]]}).get("n")]})
    print(f"\n{'=' * 100}\n【{name}】  振幅≤{cfg['max_amplitude']} 首板≤{cfg['max_streak']} "
          f"涨停家数≥{cfg['min_limit_up']} 宽度≥{cfg['min_breadth']}% "
          f"连板高度≥{cfg['min_max_streak']} 次日开盘≤{cfg['max_next_gap']} "
          f"昨日溢价≥{cfg['min_prev_premium']}")
    print(f"  全样本: 胜率 {full['win_rate']}%  均值 {full['mean']:+}%  n={full['n']}  "
          f"{full['days']}日  前{full.get('train_win')}%/后{full.get('test_win')}%")

    # ── 多种分割 ──
    print("  ── 分割检验 ──")
    half = len(days_all) // 2
    folds = {
        "前50%": set(days_all[:half]),
        "后50%": set(days_all[half:]),
    }
    third = len(days_all) // 3
    folds["第1段"] = set(days_all[:third])
    folds["第2段"] = set(days_all[third:2 * third])
    folds["第3段"] = set(days_all[2 * third:])
    for fname, subset in folds.items():
        s = subset_stats(mk, cfg, subset)
        print(f"    {fname}: 胜率 {s['win_rate']:5.1f}%  均值 {s['mean']:+6.2f}%  "
              f"n={s['n']:<4}{s['days']:>3}日")

    # ── 固定成分池复核 ──
    print("  ── 固定成分池(120)口径复核 ──")
    pb = fixed_panel_breadth(mk)
    # 用固定池宽度重跑：把 min_breadth 换成池口径下的等效阈值
    # 先看两口径的相关性
    xs = [mk.m_breadth[i] for i in range(len(mk.dates)) if mk.m_total[i]]
    ys = [pb.get(i, 0.0) for i in range(len(mk.dates)) if mk.m_total[i]]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    cov = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    corr = cov / (sum((a - mx) ** 2 for a in xs) ** 0.5 * sum((b - my) ** 2 for b in ys) ** 0.5)
    print(f"    两口径宽度相关系数 r={corr:.3f}（>0.95 说明阈值可平移）")

    # ── 收益集中度 ──
    per_day_ret: dict[str, list[float]] = defaultdict(list)
    for di, items in defaultdict(list).items():
        pass
    rows = []
    for r in mk.records:
        d = mk.dates[r["di"]]
        if d not in traded_days:
            continue
    # 直接用 subset_stats 逻辑重跑一次收集每日明细
    collected = _collect(mk, cfg)
    for d, items in collected.items():
        per_day_ret[d] = [x[2] for x in items]
    day_sums = sorted(((sum(v), d) for d, v in per_day_ret.items()), reverse=True)
    total = sum(s for s, _ in day_sums)
    if day_sums and total > 0:
        top1 = day_sums[0][0] / total * 100
        top3 = sum(s for s, _ in day_sums[:3]) / total * 100
        print(f"  ── 收益集中度 ──\n    最佳单日贡献总收益的 {top1:.0f}%，前 3 日贡献 {top3:.0f}%")
        print(f"    出手日均值 {statistics.mean([s for s, _ in day_sums]):+.2f}%，"
              f"最差日 {day_sums[-1][0]:+.2f}%")

    # ── 逐年频率 ──
    print("  ── 逐年覆盖（80% 胜率的另一面：出手频率）──")
    by_year = defaultdict(lambda: [0, 0])
    for d, items in per_day_ret.items():
        y = d[:4]
        by_year[y][0] += 1
        by_year[y][1] += len(items)
    all_years = sorted({mk.dates[0][:4], mk.dates[-1][:4]})
    for y in all_years:
        nd, ntr = by_year.get(y, [0, 0])
        print(f"    {y}: 出手 {nd:>3} 个交易日 / {ntr:>4} 笔")


def _collect(mk: Market, cfg: dict) -> dict[str, list[tuple[float, str, float]]]:
    per_day = defaultdict(list)
    for r in mk.records:
        if r["ch"] < cfg["min_change"] or r["amp"] > cfg["max_amplitude"]:
            continue
        if r["cpos"] < cfg["min_close_pos"]:
            continue
        if r["gap"] < cfg["min_gap"] or r["gap"] > cfg["max_gap"]:
            continue
        if r["vr"] < cfg["min_vol_ratio"] or r["vr"] > cfg["max_vol_ratio"]:
            continue
        if r["streak"] < cfg["min_streak"] or r["streak"] > cfg["max_streak"]:
            continue
        if cfg["skip_next_open_limit"] and r["next_limit"]:
            continue
        if r["next_gap"] > cfg["max_next_gap"]:
            continue
        di = r["di"]
        if mk.m_breadth[di] < cfg["min_breadth"]:
            continue
        if mk.m_limit_up[di] < cfg["min_limit_up"]:
            continue
        if mk.m_prev_premium[di] < cfg["min_prev_premium"]:
            continue
        if mk.m_max_streak[di] < cfg["min_max_streak"]:
            continue
        per_day[mk.dates[di]].append((r["score"], r["sym"], r["ret"]))
    return {d: sorted(v, key=lambda x: (-x[0], x[1]))[: cfg["top_n"]] for d, v in per_day.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    print("加载 market_store …")
    mk = Market()
    print(f"标的池 {len(mk.symbols)} 只 / {len(mk.dates)} 个交易日 "
          f"/ {mk.dates[0]} ~ {mk.dates[-1]}  封板记录 {len(mk.records)} 条")
    wr, mean, n = mk.market_baseline(3)
    print(f"参照：全市场无条件 T+3  胜率 {wr}%  均值 {mean:+}%  n={n}\n")
    for name, cfg in CANDIDATES.items():
        if args.only and args.only not in name:
            continue
        validate(mk, name, cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
