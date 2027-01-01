#!/usr/bin/env python3
"""
strategy_v28.py — AAna 策略 v2.8「情绪高潮 + 首板结构」

目标：把 T+3 胜率从 v2.7 的 58.6% 提到 80%+。
做法：不是猜阈值，而是**扫描 T 日可知的特征** + **多种分割做样本外检验**
      （backtest/run_strategy_v28_sweep.py + run_strategy_v28_validate.py）。

实测结论（2026-12-30，market_store.db 414 只 × 372 交易日，
         **固定 120 成分池 = 生产口径**，走线上同一套函数 run_backtest 复现）：

    档位            条件                                                 T+3 胜率   均值     n   出手日  前/后段
    ------------------------------------------------------------------------------------------------------------
    全市场无条件    随机买的水平                                          48.7%   +0.24%  114,983  372      —
    策略B(v2.7)     封板 + 振幅≤8% + T+1开盘买                            53.1%   +1.34%      710  244   52.3/53.8
    v2.8-relaxed    再加 宽度≥70% + 连板≤2                                56.9%   +1.76%      218   69   49.3/60.4
    **v2.8**        再加 最高连板≥4 + 次日开盘不追高(≤2%)                  81.5%   +4.65%       27   10   85.7/76.9
    **v2.8-tight**  把宽度门槛提到 ≥80%                                  92.3%   +4.44%       13    4   66.7/100.0

    → **80% 目标达成在 v2.8 主档（81.5%）**，但必须同时说清代价：
      · 一年只出手 **10 个交易日**（372 日的 2.7%），其余时间空仓
      · 样本 n=27 → 胜率本身带 ±8pp 统计误差（27 笔里错 1 笔 = -3.7pp）
      · v2.8-tight 的 92.3% 只有 4 个出手日、前段仅 66.7% → **不建议当主档**
      · 常态可用的反而是 v2.8-relaxed（56.9%，69 日）或环境闸门（宽度≥50% / 61%）

⚠️ **口径对齐（踩过的坑，别再犯）**：
  · 宽度/连板必须用**生产的固定 120 成分池**（market_regime._fixed_panel），
    扫描若用"全期覆盖度"或"全市场 414 只"→ 另一个池子 → 阈值平移不上线
  · 宽度分母必须是"当日与上一交易日均在池"的交集（生产 compute_regime 的写法），
    用个股自身上一根 bar 会在停牌缺位时算错（实测差 0.89pp）
  · 连板高度要**完整历史**向前数，按 N 天窗口取数会截断（实测差 14 板）
  · 复权口径、T+1 开盘买入、排除次日一字板 —— 都在实现里落实了

设计约束：
  · fail-closed —— 情绪/环境数据取不到 → 不开仓
  · 只用 T 日已知信息 + T+1 开盘已知信息（不含未来数据）
  · 复用既有抽象层（market_regime 的闸门 + strong_structure 的选股），不另建平行实现
"""

from __future__ import annotations

import os
import sqlite3
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
if os.path.join(PROJECT, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(PROJECT, "scripts"))

from market_regime import (  # noqa: E402
    MarketRegime, MarketSentiment, compute_regime, compute_sentiment, evaluate_gate,
)
from strong_structure import (  # noqa: E402
    StructureCandidate, filter_by_next_open_gap, pick_structure_candidates,
)

# ── 档位参数（阈值来自固定成分池口径的实测标定）────────────────────
@dataclass
class V28Profile:
    """一档 v2.8 策略配置"""

    name: str
    min_breadth: float          # 上涨家数占比下限（固定池口径）
    min_max_streak: int         # 市场最高连板高度下限（情绪高潮标志）
    max_amplitude: float = 8.0  # 个股当日振幅上限 %
    max_streak: int = 2         # 个股连板数上限（1=首板，2=含二板）
    min_close_pos: float = 0.0  # 收盘位置下限
    max_next_gap: float = 99.0  # T+1 开盘涨幅上限（>此值不追高）
    top_n: int = 10
    hold_days: int = 3

    def describe(self) -> str:
        return (f"{self.name}: 宽度≥{self.min_breadth:.0f}% + 最高连板≥{self.min_max_streak} "
                f"+ 振幅≤{self.max_amplitude:.0f}% + 连板≤{self.max_streak}"
                + (f" + 收盘位置≥{self.min_close_pos:.2f}" if self.min_close_pos else "")
                + (f" + 次日开盘≤{self.max_next_gap:.0f}%" if self.max_next_gap < 100 else ""))


# 三档：v2.8（最高胜率主档）/ v2.8-tight（更严）/ v2.8-relaxed（样本更大、胜率更低）
# 阈值全部来自**固定 120 成分池 = 生产口径**的标定（backtest/run_strategy_v28_sweep.py），
# 并已用 backtest/run_strategy_v28_validate.py 做过分段检验。
PROFILES: dict[str, V28Profile] = {
    "v2.8-tight": V28Profile(
        name="v2.8-tight", min_breadth=80.0, min_max_streak=4,
        max_amplitude=8.0, max_streak=2, min_close_pos=0.0, max_next_gap=2.0,
    ),
    "v2.8": V28Profile(
        name="v2.8", min_breadth=70.0, min_max_streak=4,
        max_amplitude=8.0, max_streak=2, min_close_pos=0.0, max_next_gap=2.0,
    ),
    "v2.8-relaxed": V28Profile(
        name="v2.8-relaxed", min_breadth=70.0, min_max_streak=0,
        max_amplitude=8.0, max_streak=2, min_close_pos=0.0, max_next_gap=99.0,
    ),
}

DEFAULT_PROFILE = "v2.8"


@dataclass
class V28Decision:
    """一次 v2.8 决策的完整结论（可审计）"""

    date: str
    profile: str
    allow: bool = False
    position_ratio: float = 0.0
    reason: str = ""
    candidates: list[StructureCandidate] = field(default_factory=list)
    regime: Optional[MarketRegime] = None
    sentiment: Optional[MarketSentiment] = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.date, "profile": self.profile, "allow": self.allow,
            "position_ratio": self.position_ratio, "reason": self.reason,
            "candidates": [c.to_dict() for c in self.candidates],
            "regime": self.regime.to_dict() if self.regime else None,
            "sentiment": self.sentiment.to_dict() if self.sentiment else None,
            "notes": self.notes,
        }


def evaluate_v28(
    date: Optional[str] = None,
    profile: str = DEFAULT_PROFILE,
    db_path: Optional[str] = None,
    top_n: Optional[int] = None,
) -> V28Decision:
    """对指定交易日跑一次 v2.8 决策（实盘与回测共用）

    流程：
      1. 环境闸门（market_regime.compute_regime）—— 宽度不够直接不开仓
      2. 情绪高潮闸门（market_regime.compute_sentiment）—— 最高连板高度不够不开仓
      3. 结构选股（strong_structure.pick_structure_candidates）—— 封板 + 振幅 + 连板 + 收盘位置
      4. 执行过滤（filter_by_next_open_gap）—— T+1 开盘高开过多则不追高
    """
    prof = PROFILES.get(profile)
    if prof is None:
        raise ValueError(f"未知档位 {profile}，可用: {', '.join(PROFILES)}")
    day = date or datetime.now().strftime("%Y-%m-%d")
    dec = V28Decision(date=day, profile=prof.name)

    reg = compute_regime(date=day, db_path=db_path)
    dec.regime = reg
    gate = evaluate_gate(reg)
    if not gate["allow"]:
        dec.reason = f"环境闸门拦截：{gate['reason']}"
        dec.notes.append("未进入情绪判定")
        return dec

    sent = compute_sentiment(date=day, db_path=db_path)
    dec.sentiment = sent
    if sent.source == "unavailable":
        dec.reason = "情绪数据不可用，按 fail-closed 不开仓: " + ("; ".join(sent.notes) or "未知原因")
        return dec

    breadth = reg.breadth_up_pct or 0.0
    if breadth < prof.min_breadth:
        dec.reason = (f"环境未达标的：上涨家数占比 {breadth:.1f}% < {prof.min_breadth:.0f}% → 不开仓")
        return dec
    if sent.max_streak_height < prof.min_max_streak:
        dec.reason = (f"情绪未达高潮：市场最高连板 {sent.max_streak_height} < {prof.min_max_streak} → 不开仓")
        return dec

    cands = pick_structure_candidates(
        date=day, top_n=top_n or prof.top_n,
        max_amplitude=prof.max_amplitude, max_streak=prof.max_streak,
        min_close_pos=prof.min_close_pos, db_path=db_path,
    )
    if prof.max_next_gap < 100:
        cands = filter_by_next_open_gap(cands, prof.max_next_gap)
    dec.candidates = cands

    if not cands:
        dec.reason = "情绪达标但当日无结构合格标的（封板/振幅/连板过滤后为空）"
        return dec

    dec.allow = True
    dec.position_ratio = 1.0
    dec.reason = (f"v2.8 建仓：{len(cands)} 只候选 | 宽度 {breadth:.1f}% "
                  f"最高连板 {sent.max_streak_height} | 涨停 {sent.limit_up_count} 家")
    return dec


# ── 回测：按 T+1 开盘买入、T+N 收盘卖出统计真实可执行口径 ────────────
def _load_series(db_path: str) -> dict[str, list[tuple]]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT symbol, date, open, high, low, close FROM stock_daily "
        "WHERE adjust='qfq' ORDER BY symbol, date"
    ).fetchall()
    con.close()
    series: dict[str, list[tuple]] = defaultdict(list)
    for sym, d, o, h, l, c in rows:
        series[sym].append((d, o, h, l, c))
    return series


def run_backtest(
    profile: str = DEFAULT_PROFILE,
    hold_days: int = 3,
    db_path: Optional[str] = None,
    breadth_block: float = 44.0,
    breadth_full: float = 60.0,
) -> dict[str, Any]:
    """生产口径回测（走的是**线上同一套函数**，不是另写一套逻辑）"""
    prof = PROFILES[profile]
    path = db_path or os.path.expanduser("~/.aana/market_store.db")
    series = _load_series(path)

    rows: list[tuple[str, float]] = []
    days_hit: list[str] = []
    for day in sorted({d for seq in series.values() for d, *_ in seq}):
        reg = compute_regime(date=day, db_path=path)
        if reg.source == "unavailable" or not evaluate_gate(
            reg, breadth_block=breadth_block, breadth_full=breadth_full)["allow"]:
            continue
        sent = compute_sentiment(date=day, db_path=path)
        if sent.source == "unavailable":
            continue
        if (reg.breadth_up_pct or 0) < prof.min_breadth:
            continue
        if sent.max_streak_height < prof.min_max_streak:
            continue
        cands = pick_structure_candidates(
            date=day, top_n=prof.top_n, max_amplitude=prof.max_amplitude,
            max_streak=prof.max_streak, min_close_pos=prof.min_close_pos, db_path=path,
        )
        if prof.max_next_gap < 100:
            cands = filter_by_next_open_gap(cands, prof.max_next_gap)
        if not cands:
            continue
        days_hit.append(day)
        for c in cands:
            seq = series.get(c.code)
            if not seq or c.next_open is None:
                continue
            try:
                i = next(k for k, x in enumerate(seq) if x[0] == day)
            except StopIteration:
                continue
            j = i + 1 + hold_days - 1
            if j >= len(seq):
                continue
            ret = (seq[j][4] / c.next_open - 1) * 100
            rows.append((day, ret))

    if not rows:
        return {"profile": prof.name, "n": 0, "days": 0, "win_rate": 0.0, "mean": 0.0}
    wins = sum(1 for _, r in rows if r > 0)
    days = sorted({d for d, _ in rows})
    half = len(days) // 2
    tr = [r for d, r in rows if d in set(days[:half])]
    te = [r for d, r in rows if d in set(days[half:])]
    return {
        "profile": prof.name, "config": prof.describe(),
        "n": len(rows), "days": len(days),
        "win_rate": round(wins / len(rows) * 100, 1),
        "mean": round(statistics.mean(r for _, r in rows), 2),
        "median": round(statistics.median(r for _, r in rows), 2),
        "train_win": round(sum(1 for r in tr if r > 0) / len(tr) * 100, 1) if tr else None,
        "test_win": round(sum(1 for r in te if r > 0) / len(te) * 100, 1) if te else None,
        "hit_days": days_hit[:5],
    }


if __name__ == "__main__":
    import json
    prof = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PROFILE
    p = PROFILES.get(prof)
    if p is None:
        print(f"可用档位: {', '.join(PROFILES)}")
        raise SystemExit(2)
    print("=" * 96)
    print(f"AAna v2.8 回测 · 档位 {p.name} · {p.describe()}")
    print("=" * 96)
    res = run_backtest(profile=prof)
    if not res.get("n"):
        print("  无样本")
    else:
        print(f"  胜率 {res['win_rate']:.1f}%  均值 {res['mean']:+.2f}%  中位 {res['median']:+.2f}%  "
              f"n={res['n']}  {res['days']}个出手日  前{res.get('train_win')}%/后{res.get('test_win')}%")
        print(f"  出手日样例: {', '.join(res['hit_days'])}")
    print(json.dumps({k: v for k, v in res.items() if k != "hit_days"}, ensure_ascii=False, indent=2))
