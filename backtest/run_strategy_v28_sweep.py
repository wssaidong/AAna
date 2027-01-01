#!/usr/bin/env python3
"""
backtest/run_strategy_v28_sweep.py — 特征扫描：找 T+3 胜率 > 80% 的可执行条件组合

背景（AAna 策略 v2.7 实测基线，data/rec_feedback.csv + ~/.aana/market_store.db）：
    全市场无条件 T+3（随机买的水平）      47.9%   n=100,765 / 363 日
    AAna 现状（v2.4 尾盘评分池）          41.5%   n=615    / 83 日
    策略B（封板+振幅≤8%，T+1开盘买）      55.3%   n=730    / 252 日
    策略B + 环境闸门（上涨家数≥50）        58.6%   n=389    / 103 日
    策略B + 闸门（上涨家数≥70）           67.6%   n=179    / 43 日

目标：T+3 胜率 > 80%。做法不是猜阈值，而是**扫描 T 日可知的特征**，
找出真正有区分度的那些，再做组合搜索 + 前/后半段稳定性检验。

可执行性纪律（本脚本的三条红线）：
  1. **只用 T 日收盘时已知的信息**做筛选（振幅、收盘位置、量比、连板数、
     开盘涨幅、涨停家数、昨日涨停今日溢价等）—— 不用任何未来数据。
  2. **买入用 T+1 开盘价**（封板股收盘买不进），且显式排除"次日一字板"
     这类实际买不到的情况。
  3. **T+1 开盘时的信息可以用**（开盘价与开盘涨幅在 09:30 已知），
     例如"次日高开超过 X% 不追高"是真实可执行规则，不是未来函数。

用法：
    cd ~/code/AAna && .venv/bin/python backtest/run_strategy_v28_sweep.py --stage scan
    .venv/bin/python backtest/run_strategy_v28_sweep.py --stage frontier
"""
from __future__ import annotations

import argparse
import itertools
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

DB = os.path.expanduser("~/.aana/market_store.db")
SEAL_PCT = 9.8          # 封板阈值（收盘涨幅）
LIMIT_DOWN_PCT = -9.8   # 跌停阈值
MIN_SAMPLE = 100        # 最小样本
MIN_DAYS = 60           # 最少覆盖交易日


class Market:
    """market_store 日线 → (1) 市场级情绪特征  (2) 扁平候选记录表"""

    def __init__(self, db_path: str = DB, panel_size: int = 120):
        self.panel_size = panel_size
        self.db_path = db_path
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        rows = con.execute(
            "SELECT symbol, date, open, high, low, close, volume FROM stock_daily "
            "WHERE adjust='qfq' ORDER BY symbol, date"
        ).fetchall()
        con.close()

        self.sym_dates: dict[str, list[str]] = {}
        self.sym_open: dict[str, list[float]] = {}
        self.sym_high: dict[str, list[float]] = {}
        self.sym_low: dict[str, list[float]] = {}
        self.sym_close: dict[str, list[float]] = {}
        self.sym_vol: dict[str, list[float]] = {}
        self.pos: dict[tuple[str, str], int] = {}

        cur = None
        for sym, d, o, h, l, c, v in rows:
            if sym != cur:
                cur = sym
                for k in (self.sym_dates, self.sym_open, self.sym_high,
                          self.sym_low, self.sym_close, self.sym_vol):
                    k[sym] = []
            self.pos[(sym, d)] = len(self.sym_dates[sym])
            self.sym_dates[sym].append(d)
            self.sym_open[sym].append(o)
            self.sym_high[sym].append(h)
            self.sym_low[sym].append(l)
            self.sym_close[sym].append(c)
            self.sym_vol[sym].append(v)

        self.symbols = list(self.sym_dates)
        self.dates = sorted({d for ds in self.sym_dates.values() for d in ds})
        self.date_idx = {d: i for i, d in enumerate(self.dates)}
        self._build_market_features()
        self._build_records()

    # ---- 市场级情绪特征（固定成分池口径 = 生产口径）----
    # ⚠️ 为什么要固定池：v2.7 的教训 —— 池子随时间漂移会让"宽度"失真
    #    （换固定池后 corr(当日胜率, 上涨家数占比) 只有 +0.018）。
    #    生产用的 market_regime.py 也是固定池（前 120 只），
    #    所以扫描必须用**同一口径**标定阈值，否则上线即失效。
    def _build_market_features(self) -> None:
        n = len(self.dates)
        self.m_limit_up = [0] * n
        self.m_limit_down = [0] * n
        self.m_breadth = [0.0] * n
        self.m_prev_premium = [0.0] * n   # 昨日涨停股今日平均涨幅（打板赚钱效应）
        self.m_max_streak = [0] * n        # 市场最高连板高度
        self.m_total = [0] * n

        # 固定成分池：**直接复用生产的 market_regime._fixed_panel**
        # ⚠️ 必须一致：生产用"距 MAX(date) 的 240 天窗口内覆盖度前 N 只"，
        #    扫描若用"全期覆盖度"会得到另一个池子 → 阈值平移不上线。
        try:
            from market_regime import _fixed_panel as _prod_panel
            _con = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
            try:
                self.panel = list(_prod_panel(_con, self.panel_size))
            finally:
                _con.close()
        except Exception:
            cover = {s: len(self.sym_dates[s]) for s in self.symbols}
            self.panel = sorted(cover, key=lambda s: (-cover[s], s))[:self.panel_size]
        panel_set = set(self.panel)
        # 只在**固定池有行情**的日期上算市场级特征（与生产 compute_regime 同口径：
        # 池外日期不做统计，否则宽度分母不一致）
        self.panel_days: set[int] = set()
        for sym in self.panel:
            for d in self.sym_dates[sym]:
                self.panel_days.add(self.date_idx[d])

        per_day_lu: dict[int, list[str]] = defaultdict(list)
        for sym in self.symbols:
            ds = self.sym_dates[sym]
            cl, hi, lo, op, vo = (self.sym_close[sym], self.sym_high[sym], self.sym_low[sym],
                                   self.sym_open[sym], self.sym_vol[sym])
            in_panel = sym in panel_set
            streak = 0
            for i, d in enumerate(ds):
                di = self.date_idx[d]
                pc = cl[i - 1] if i > 0 else 0.0
                if not pc:
                    streak = 0
                    continue
                change = (cl[i] - pc) / pc * 100
                if in_panel:
                    self.m_total[di] += 1
                    if change > 0:
                        self.m_breadth[di] += 1
                    if change >= SEAL_PCT:
                        self.m_limit_up[di] += 1
                        per_day_lu[di].append(sym)
                    elif change <= LIMIT_DOWN_PCT:
                        self.m_limit_down[di] += 1
                    streak = streak + 1 if change >= SEAL_PCT else 0
                    if streak > self.m_max_streak[di]:
                        self.m_max_streak[di] = streak
                else:
                    streak = streak + 1 if change >= SEAL_PCT else 0
        for i in range(n):
            self.m_breadth[i] = (self.m_breadth[i] / self.m_total[i] * 100) if self.m_total[i] else 0.0

        # ⚠️ 宽度分母必须与生产 compute_regime 完全一致：
        #    生产是"用 closes_of(day) 与 closes_of(prev_day) 的交集"算涨跌，
        #    不是用个股自身上一根 bar（停牌缺位时两者不同 → 阈值平移失效）。
        try:
            from market_regime import _panel_close_history as _hist
            _con = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
            try:
                hist = _hist(_con, self.panel)
            finally:
                _con.close()
            pdays = sorted(hist)
            for k in range(1, len(pdays)):
                d, pd_ = pdays[k], pdays[k - 1]
                cur, prev = hist[d], hist[pd_]
                rets = [(cur[s] - prev[s]) / prev[s] * 100
                        for s in cur if s in prev and prev[s]]
                di = self.date_idx.get(d)
                if di is None:
                    continue
                self.m_breadth[di] = (sum(1 for r in rets if r > 0) / len(rets) * 100) if rets else 0.0
                self.m_total[di] = len(rets)
        except Exception:
            pass
        # 连板高度也按固定池算（池外股票的情绪不该影响闸门）
        self.m_max_streak = [0] * n
        for sym in self.panel:
            ds = self.sym_dates[sym]
            cl = self.sym_close[sym]
            streak = 0
            for i, d in enumerate(ds):
                pc = cl[i - 1] if i > 0 else 0.0
                if not pc:
                    streak = 0
                    continue
                change = (cl[i] - pc) / pc * 100
                streak = streak + 1 if change >= SEAL_PCT else 0
                if streak > self.m_max_streak[self.date_idx[d]]:
                    self.m_max_streak[self.date_idx[d]] = streak

        for di in range(1, n):
            syms = per_day_lu[di - 1]
            tot = cnt = 0.0
            cnt = 0
            for sym in syms:
                try:
                    i_prev = self.pos[(sym, self.dates[di - 1])]
                    i_now = self.pos[(sym, self.dates[di])]
                except KeyError:
                    continue
                if i_now != i_prev + 1:
                    continue
                pc = self.sym_close[sym][i_prev]
                if pc:
                    tot += (self.sym_close[sym][i_now] - pc) / pc * 100
                    cnt += 1
            if cnt:
                self.m_prev_premium[di] = tot / cnt

    # ---- 扁平候选记录表（只保留 T 日封板的股票）----
    def _build_records(self) -> None:
        """每条记录 = (di, sym, 特征..., 未来收益)"""
        self.records: list[dict] = []
        for sym in self.symbols:
            ds = self.sym_dates[sym]
            cl, hi, lo, op, vo = (self.sym_close[sym], self.sym_high[sym], self.sym_low[sym],
                                   self.sym_open[sym], self.sym_vol[sym])
            streak = 0
            for i in range(len(ds)):
                pc = cl[i - 1] if i > 0 else 0.0
                if not pc:
                    streak = 0
                    continue
                change = (cl[i] - pc) / pc * 100
                high_pct = (hi[i] - pc) / pc * 100
                amp = (hi[i] - lo[i]) / pc * 100
                gap = (op[i] - pc) / pc * 100
                cpos = (cl[i] - lo[i]) / (hi[i] - lo[i]) if hi[i] > lo[i] else 0.5
                if i >= 5:
                    base = [vo[j] for j in range(i - 5, i) if vo[j]]
                    vr = (vo[i] / (sum(base) / len(base))) if base and vo[i] else 0.0
                else:
                    vr = 0.0
                streak = streak + 1 if change >= SEAL_PCT else 0
                if change < SEAL_PCT:
                    continue
                di = self.date_idx[ds[i]]
                # T+1 开盘买入
                if i + 1 >= len(ds):
                    continue
                entry = op[i + 1]
                if not entry:
                    continue
                next_gap = (entry / cl[i] - 1) * 100
                # 一字板：T+1 开盘即涨停且全天未开板 → 实际买不到
                next_open_limit = next_gap >= SEAL_PCT and abs(hi[i + 1] - op[i + 1]) < 1e-6
                # T+3 收盘卖出（持有 3 根 bar）
                j = i + 3
                if j >= len(ds):
                    continue
                exit_c = cl[j]
                if not exit_c:
                    continue
                ret = (exit_c / entry - 1) * 100
                self.records.append({
                    "di": di, "sym": sym, "ch": change, "hp": high_pct, "amp": amp,
                    "gap": gap, "cpos": cpos, "vr": vr, "streak": streak,
                    "next_gap": next_gap, "next_limit": next_open_limit,
                    "ret": ret,
                    "score": cpos * 100 - amp * 3 + (change / high_pct * 100 if high_pct > 0 else 0) * 0.2,
                })

    def market_baseline(self, hold_days: int = 3) -> tuple[float, float, int]:
        """全市场无条件 T+hold（随机买的水平）"""
        rets = []
        for sym in self.symbols:
            ds = self.sym_dates[sym]
            cl, op = self.sym_close[sym], self.sym_open[sym]
            for i in range(len(ds) - hold_days):
                if i + 1 >= len(ds) or not op[i + 1] or not cl[i + hold_days]:
                    continue
                rets.append((cl[i + hold_days] / op[i + 1] - 1) * 100)
        if not rets:
            return 0.0, 0.0, 0
        return (round(sum(1 for r in rets if r > 0) / len(rets) * 100, 1),
                round(statistics.mean(rets), 2), len(rets))


BASE = dict(
    max_amplitude=8.0, min_change=SEAL_PCT, min_close_pos=0.0,
    min_gap=-99.0, max_gap=99.0, min_vol_ratio=0.0, max_vol_ratio=999.0,
    min_streak=1, max_streak=99, min_breadth=0.0, min_limit_up=0,
    min_prev_premium=-99.0, min_max_streak=0, max_next_gap=99.0,
    skip_next_open_limit=True, top_n=99,
)


def evaluate(mk: Market, cfg: dict) -> dict:
    rows: list[tuple[int, float]] = []
    per_day: dict[int, list[tuple[float, str, float]]] = defaultdict(list)
    for r in mk.records:
        di = r["di"]
        # 与生产同口径：固定池当天没行情的日期不做统计（生产会回退到最新交易日）
        if mk.m_total[di] == 0:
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

    for di in sorted(per_day):
        items = sorted(per_day[di], key=lambda x: (-x[0], x[1]))[: cfg["top_n"]]
        for _s, _sym, ret in items:
            rows.append((di, ret))

    if not rows:
        return {"n": 0, "days": 0, "win_rate": 0.0, "mean": 0.0}
    wins = sum(1 for _, r in rows if r > 0)
    days = sorted({d for d, _ in rows})
    half = len(days) // 2
    tr_days, te_days = set(days[:half]), set(days[half:])
    tr = [r for d, r in rows if d in tr_days]
    te = [r for d, r in rows if d in te_days]
    return {
        "n": len(rows), "days": len(days),
        "win_rate": round(wins / len(rows) * 100, 1),
        "mean": round(statistics.mean(r for _, r in rows), 2),
        "median": round(statistics.median(r for _, r in rows), 2),
        "train_win": round(sum(1 for r in tr if r > 0) / len(tr) * 100, 1) if tr else None,
        "test_win": round(sum(1 for r in te if r > 0) / len(te) * 100, 1) if te else None,
        "train_n": len(tr), "test_n": len(te),
        "per_day": round(len(rows) / len(days), 2) if days else 0,
    }


def show(label: str, s: dict) -> None:
    if not s.get("n"):
        print(f"  {label:<44} 无样本")
        return
    flag = "  ⚠️样本不足" if (s["n"] < MIN_SAMPLE or s["days"] < MIN_DAYS) else ""
    print(f"  {label:<44} 胜率 {s['win_rate']:5.1f}%  均值 {s['mean']:+6.2f}%  "
          f"n={s['n']:<5}{s['days']:>3}日  前{s.get('train_win')}% / 后{s.get('test_win')}%{flag}")


def stage_scan(mk: Market) -> None:
    print("=" * 104)
    print("Stage 1 · 单特征边际扫描（基线 = 封板 + 振幅≤8% + T+1开盘买）")
    print("=" * 104)
    show("基线：封板 + 振幅≤8%", evaluate(mk, BASE))

    print("\n── 收盘位置（(close-low)/(high-low)，越接近 1 越强）──")
    for v in (0.0, 0.5, 0.7, 0.8, 0.9, 0.95):
        show(f"收盘位置 ≥ {v}", evaluate(mk, dict(BASE, min_close_pos=v)))

    print("\n── 振幅上限 ──")
    for v in (3, 4, 5, 6, 8, 10, 12):
        show(f"振幅 ≤ {v}%", evaluate(mk, dict(BASE, max_amplitude=v)))

    print("\n── 连板高度 ──")
    for v in (2, 3):
        show(f"连板 ≥ {v}", evaluate(mk, dict(BASE, min_streak=v)))
    show("连板 = 1（首板）", evaluate(mk, dict(BASE, max_streak=1)))

    print("\n── 量比（当日量 / 前5日均量）──")
    for v in (0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 3.0):
        show(f"量比 ≥ {v}", evaluate(mk, dict(BASE, min_vol_ratio=v)))
    for v in (1.0, 2.0, 3.0, 5.0):
        show(f"量比 ≤ {v}", evaluate(mk, dict(BASE, max_vol_ratio=v)))

    print("\n── T 日开盘涨幅（不高开透支）──")
    for v in (0.0, 2.0, 4.0, 6.0, 8.0):
        show(f"T日开盘 ≤ {v}%", evaluate(mk, dict(BASE, max_gap=v)))
    for v in (-3.0, -2.0, 0.0):
        show(f"T日开盘 ≥ {v}%", evaluate(mk, dict(BASE, min_gap=v)))

    print("\n── 市场级：涨停家数（打板情绪）──")
    for v in (10, 20, 30, 40, 50, 70, 90):
        show(f"当日涨停家数 ≥ {v}", evaluate(mk, dict(BASE, min_limit_up=v)))

    print("\n── 市场级：昨日涨停股今日溢价（打板赚钱效应）──")
    for v in (-3.0, -2.0, -1.0, 0.0, 1.0, 2.0):
        show(f"昨日涨停今日溢价 ≥ {v}%", evaluate(mk, dict(BASE, min_prev_premium=v)))

    print("\n── 市场级：市场最高连板高度 ──")
    for v in (3, 4, 5, 6, 7):
        show(f"最高连板 ≥ {v}", evaluate(mk, dict(BASE, min_max_streak=v)))

    print("\n── 市场级：上涨家数占比（环境闸门）──")
    for v in (30, 40, 50, 60, 70, 80):
        show(f"上涨家数占比 ≥ {v}%", evaluate(mk, dict(BASE, min_breadth=v)))

    print("\n── 执行细节：次日高开不追高（T+1 开盘已知）──")
    for v in (0.0, 1.0, 2.0, 3.0, 5.0):
        show(f"次日开盘 ≤ {v}%", evaluate(mk, dict(BASE, max_next_gap=v)))

    print("\n── 每日前 N 只 ──")
    for v in (1, 2, 3, 5, 10):
        show(f"每日前 {v} 只", evaluate(mk, dict(BASE, top_n=v)))


GRID = dict(
    max_amplitude=[3, 4, 5, 6, 8],
    min_close_pos=[0.0, 0.7],
    max_streak=[1, 2],
    min_limit_up=[0, 10, 20, 30],
    min_prev_premium=[-99.0, 0.0],
    min_breadth=[0, 50, 60, 70, 80],
    min_max_streak=[0, 4, 5, 6],
    max_next_gap=[99.0, 2.0],
    top_n=[1, 3, 99],
)


def _search(mk: Market, grid: dict) -> list[tuple[dict, dict]]:
    keys = list(grid)
    out = []
    for combo in itertools.product(*(grid[k] for k in keys)):
        cfg = dict(BASE)
        cfg.update(dict(zip(keys, combo)))
        s = evaluate(mk, cfg)
        out.append((s, cfg))
    return out


def stage_combo(mk: Market, top: int = 30) -> None:
    print("=" * 104)
    print("Stage 2 · 组合搜索（要求 n≥%d、覆盖≥%d 日）" % (MIN_SAMPLE, MIN_DAYS))
    print("=" * 104)
    rows = _search(mk, GRID)
    ok = [(s, c) for s, c in rows
          if s.get("n", 0) >= MIN_SAMPLE and s.get("days", 0) >= MIN_DAYS and s["win_rate"] >= 70]
    ok.sort(key=lambda x: (-x[0]["win_rate"], -x[0]["n"]))
    print(f"  共评估 {len(rows)} 个组合；满足 n≥{MIN_SAMPLE}、覆盖≥{MIN_DAYS}日、胜率≥70% 的有 {len(ok)} 个\n")
    keys = list(GRID)
    for s, cfg in ok[:top]:
        desc = ", ".join(f"{k}={cfg[k]}" for k in keys)
        print(f"  胜率 {s['win_rate']:5.1f}%  均值 {s['mean']:+6.2f}%  n={s['n']:<5}{s['days']:>3}日  "
              f"前{s.get('train_win')}% / 后{s.get('test_win')}%   {desc}")


def stage_frontier(mk: Market) -> None:
    print("=" * 104)
    print("Stage 3 · 胜率 × 样本 前沿（要 80% 胜率，代价是什么）")
    print("=" * 104)
    grid = dict(
        max_amplitude=[2, 3, 4, 5, 6, 8],
        min_close_pos=[0.0, 0.7],
        max_streak=[1, 2],
        min_limit_up=[0, 10, 20, 30],
        min_prev_premium=[-99.0, 0.0],
        min_breadth=[0, 50, 60, 70, 80],
        min_max_streak=[0, 4, 5, 6, 7],
        max_next_gap=[99.0, 2.0],
        top_n=[1, 2, 3, 99],
    )
    keys = list(grid)
    rows = _search(mk, grid)
    print(f"\n  共评估 {len(rows)} 个组合\n")
    print("  ── 胜率 ≥80% 的组合，按样本量降序（前 25）──")
    hits = [(s, c) for s, c in rows if s.get("n") and s["win_rate"] >= 80.0]
    hits.sort(key=lambda x: -x[0]["n"])
    for s, cfg in hits[:25]:
        desc = ", ".join(f"{k}={cfg[k]}" for k in keys)
        print(f"  胜率 {s['win_rate']:5.1f}%  均值 {s['mean']:+6.2f}%  n={s['n']:<5}{s['days']:>3}日  "
              f"前{s.get('train_win')}% / 后{s.get('test_win')}%   {desc}")
    print(f"\n  共 {len(hits)} 个组合达到 80%+")
    if hits:
        bn = max(hits, key=lambda x: x[0]["n"])
        print(f"\n  样本量最大的 80%+ 组合：胜率 {bn[0]['win_rate']}%  n={bn[0]['n']}  {bn[0]['days']}日  "
              f"前{bn[0].get('train_win')}% / 后{bn[0].get('test_win')}%")
        print("    " + ", ".join(f"{k}={bn[1][k]}" for k in keys))
        stable = [(s, c) for s, c in hits
                  if (s.get("train_win") or 0) >= 70 and (s.get("test_win") or 0) >= 70]
        print(f"\n  其中前/后两段都 ≥70% 的（不算过拟合尖峰）：{len(stable)} 个")
        stable.sort(key=lambda x: -x[0]["n"])
        for s, cfg in stable[:12]:
            desc = ", ".join(f"{k}={cfg[k]}" for k in keys)
            print(f"  胜率 {s['win_rate']:5.1f}%  n={s['n']:<5}{s['days']:>3}日  "
                  f"前{s.get('train_win')}% / 后{s.get('test_win')}%   {desc}")

    print("\n  ── 前沿表：不同胜率阈值下的最大样本 / 最大覆盖 ──")
    for thr in (60, 65, 70, 75, 80, 85):
        sub = [(s, c) for s, c in rows if s.get("n") and s["win_rate"] >= thr]
        if not sub:
            print(f"  ≥{thr}%: 无满足组合")
            continue
        bn = max(sub, key=lambda x: x[0]["n"])
        bd = max(sub, key=lambda x: x[0]["days"])
        print(f"  ≥{thr}%: {len(sub):>5} 个组合 | 最大样本 n={bn[0]['n']}（{bn[0]['days']}日, "
              f"前{bn[0].get('train_win')}%/后{bn[0].get('test_win')}%） | "
              f"最大覆盖 {bd[0]['days']}日（n={bd[0]['n']}, 胜率{bd[0]['win_rate']}%）")

    os.makedirs(os.path.expanduser("~/.aana"), exist_ok=True)
    with open(os.path.expanduser("~/.aana/backtest_v28_frontier.json"), "w", encoding="utf-8") as f:
        json.dump([{"stats": s, "config": c} for s, c in rows], f, ensure_ascii=False, indent=1)
    print("\n  全量组合已存 ~/.aana/backtest_v28_frontier.json")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="scan", choices=["scan", "combo", "frontier", "all"])
    args = ap.parse_args()
    print("加载 market_store …")
    mk = Market()
    print(f"标的池 {len(mk.symbols)} 只 / {len(mk.dates)} 个交易日 "
          f"/ {mk.dates[0]} ~ {mk.dates[-1]}")
    print(f"封板候选记录 {len(mk.records)} 条")
    wr, mean, n = mk.market_baseline(3)
    print(f"参照：全市场无条件 T+3（随机买的水平）  胜率 {wr}%  均值 {mean:+}%  n={n}\n")
    if args.stage in ("scan", "all"):
        stage_scan(mk)
    if args.stage in ("combo", "all"):
        stage_combo(mk)
    if args.stage in ("frontier", "all"):
        stage_frontier(mk)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
