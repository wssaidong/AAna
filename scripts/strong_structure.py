#!/usr/bin/env python3
"""
strong_structure.py — AAna 策略B「强势结构」选股（v2026-12-21）

背景：AAna 现状（v2.4 尾盘评分）T+3 胜率 41.5%，**低于全市场随机买的 47.9%**。
实测（2026-12-21，data/rec_feedback.csv + ~/.aana/market_store.db，362 只 × 363 交易日）：

    规则                                        T+3 胜率   期望      样本   交易日  前/后段
    ------------------------------------------------------------------------------------
    全市场无条件（随机买的参照）                   47.9%    +0.18%   100,765   363      —
    AAna 现状（v2.4 尾盘评分池）                  41.5%    -1.11%      615    83      —
    全部涨停股（T 日收盘买·不可执行）               53.3%    +2.12%    4,144   345   53.2/53.3
    封板（收盘≥9.8%）                             56.1%    +3.05%    2,786   333   55.9/56.1
    封板 + 振幅≤8%                                64.3%    +6.10%      757   252   64.9/64.0
    封板 + 振幅≤8%  → **次日开盘买（可执行）**      56.3%    +2.57%      757   255   55.6/56.9
    ↑ 再叠加环境闸门（上涨家数≥50）                59.5%    +2.99%      435   120   57.6/60.8
    ↑ 再叠加环境闸门（上涨家数≥70）                67.6%    +4.21%      179    43   61.0/70.8

为什么「封板 + 振幅≤8%」有效：振幅收敛 = 低开一路拉升到涨停封住（不是冲高回落），
这类票次日仍有溢价；次日开盘买入是**真实可执行**的口径（封板股收盘买不进）。

模块职责：
  1. 历史/回测：从 market_store 还原每日「强势结构」候选
  2. 实盘：从涨停池（东财）取候选，用 market_store 的日内数据算振幅与封板状态
  3. 给每个候选一个结构评分（同日多只时排序用）
"""

from __future__ import annotations

import os
import sqlite3
import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

# ── 规则参数（默认值来自上面的实测最优点）────────────────────────────
DEFAULT_MAX_AMPLITUDE = 8.0     # 当日振幅上限 %（(high-low)/prev_close）
DEFAULT_SEAL_PCT = 9.8           # 封板判定（收盘涨幅 ≥ 9.8%）
DEFAULT_LIMIT_UP_PCT = 9.8       # 触板判定（最高价涨幅 ≥ 9.8%）
DEFAULT_TOP_N = 10

_DB_CANDIDATES = (os.path.expanduser("~/.aana/market_store.db"),)

# 行情缓存（按 DB mtime 失效）—— 回测按日循环时避免反复全量读库
_series_cache: dict[str, tuple[float, dict[str, list[tuple]]]] = {}


def _load_all_series(db_path: str) -> dict[str, list[tuple]]:
    try:
        mtime = os.path.getmtime(db_path)
    except OSError:
        mtime = 0.0
    cached = _series_cache.get(db_path)
    if cached and cached[0] == mtime:
        return cached[1]
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            "SELECT symbol, date, open, high, low, close FROM stock_daily "
            "WHERE adjust='qfq' ORDER BY symbol, date"
        ).fetchall()
    finally:
        conn.close()
    seqs: dict[str, list[tuple]] = {}
    for sym, d, o, h, l, c in rows:
        seqs.setdefault(sym, []).append((d, o, h, l, c))
    _series_cache[db_path] = (mtime, seqs)
    return seqs


@dataclass
class StructureCandidate:
    """一只「强势结构」候选股"""

    code: str
    name: str = ""
    date: str = ""
    close: float = 0.0
    prev_close: float = 0.0
    change_pct: float = 0.0      # 收盘涨幅
    high_pct: float = 0.0        # 最高价涨幅（触板）
    amplitude: float = 0.0       # 当日振幅
    gap_pct: float = 0.0         # 开盘涨幅
    close_pos: float = 0.0       # 收盘位置 (close-low)/(high-low)，1=收在最高
    streak: int = 0              # 连板数（截至当日）
    sealed: bool = False         # 是否收盘封板
    next_open: Optional[float] = None   # 次日开盘价（回测用）
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code, "name": self.name, "date": self.date,
            "close": self.close, "prev_close": self.prev_close,
            "change_pct": round(self.change_pct, 2), "high_pct": round(self.high_pct, 2),
            "amplitude": round(self.amplitude, 2), "gap_pct": round(self.gap_pct, 2),
            "close_pos": round(self.close_pos, 3), "streak": self.streak,
            "sealed": self.sealed, "next_open": self.next_open,
            "score": round(self.score, 2), "reasons": self.reasons,
        }


def _resolve_db_path(db_path: Optional[str] = None) -> Optional[str]:
    if db_path:
        return db_path if os.path.exists(db_path) else None
    # 测试隔离（tests/conftest.py 会把生产库指向临时库）
    env = os.environ.get("AANA_MARKET_STORE_DB")
    if env and os.path.exists(env):
        return env
    for p in _DB_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def structure_score(cand: StructureCandidate) -> float:
    """结构评分（0~100）—— 同日多只时排序用

    权重来自实测：
      · 封板质量（收盘 vs 最高）—— 封得越死，次日溢价越稳
      · 振幅收敛 —— 低开拉升优于高开回落
      · 开盘位置 —— 不高开透支
    """
    s = 50.0
    if cand.sealed:
        s += 20
    seal_quality = (cand.change_pct / cand.high_pct * 100) if cand.high_pct > 0 else 0
    s += (seal_quality - 90) * 0.4 if seal_quality else 0        # 封单质量
    s += (8.0 - cand.amplitude) * 1.5                            # 振幅越小越好（上限 ±12 分）
    s -= max(cand.gap_pct - 3.0, 0) * 1.5                          # 高开过多扣分
    s -= max(-cand.gap_pct - 2.0, 0) * 0.8                         # 深低开扣分
    return max(0.0, min(100.0, s))


def pick_structure_candidates(
    date: Optional[str] = None,
    top_n: int = DEFAULT_TOP_N,
    max_amplitude: float = DEFAULT_MAX_AMPLITUDE,
    seal_pct: float = DEFAULT_SEAL_PCT,
    require_sealed: bool = True,
    db_path: Optional[str] = None,
    max_streak: int = 99,
    min_close_pos: float = 0.0,
) -> list[StructureCandidate]:
    """历史/回测路径：从 market_store 还原指定交易日的强势结构候选

    date 缺省 = 库内最新交易日。

    v2.8 新增参数（阈值由 backtest/run_strategy_v28_t3.py 在**固定成分池**口径下标定）：
      · max_streak    只取连板数 ≤ 此值的（1=首板）。实测首板/二板显著优于连板高位股
      · min_close_pos 收盘位置下限 ((close-low)/(high-low))，1=收在最高价
    """
    path = _resolve_db_path(db_path)
    if not path:
        return []
    day = date or datetime.now().strftime("%Y-%m-%d")
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error:
        return []

    out: list[StructureCandidate] = []
    try:
        # 注意：不能把查询截断在 date<=day —— 回测需要**次日**的开盘价（真实买入价）
        seqs = _load_all_series(path)
        for sym, seq in seqs.items():
            i = next((k for k, x in enumerate(seq) if x[0] == day), None)
            if i is None or i == 0:
                continue
            d, o, h, l, c = seq[i]
            _, po, ph, pl, pc = seq[i - 1]
            if not pc:
                continue
            change_pct = (c - pc) / pc * 100
            high_pct = (h - pc) / pc * 100
            amplitude = (h - l) / pc * 100
            gap_pct = (o - pc) / pc * 100
            close_pos = (c - l) / (h - l) if h > l else 0.5
            sealed = change_pct >= seal_pct
            touched = high_pct >= DEFAULT_LIMIT_UP_PCT
            if require_sealed and not sealed:
                continue
            if not touched:
                continue
            if amplitude > max_amplitude:
                continue
            if close_pos < min_close_pos:
                continue
            # 连板数：向前数连续涨停（含当日）
            streak = 0
            k = i
            while k >= 1:
                pk = seq[k - 1][4]
                if not pk:
                    break
                if (seq[k][4] - pk) / pk * 100 < seal_pct:
                    break
                streak += 1
                k -= 1
            if streak > max_streak:
                continue
            next_open = seq[i + 1][1] if i + 1 < len(seq) else None
            cand = StructureCandidate(
                code=sym, date=day, close=c, prev_close=pc,
                change_pct=change_pct, high_pct=high_pct, amplitude=amplitude,
                gap_pct=gap_pct, close_pos=close_pos, streak=streak,
                sealed=sealed, next_open=next_open,
            )
            cand.reasons = [
                f"封板 {change_pct:.1f}%" if sealed else f"触板未封 {change_pct:.1f}%",
                f"振幅 {amplitude:.1f}%≤{max_amplitude:.0f}%",
                f"开盘 {gap_pct:+.1f}%",
                f"{streak}板",
            ]
            cand.score = structure_score(cand)
            out.append(cand)
    finally:
        conn.close()

    out.sort(key=lambda c: (-c.score, c.code))
    return out[:top_n]


def filter_by_next_open_gap(
    candidates: list[StructureCandidate],
    max_gap_pct: float = 2.0,
) -> list[StructureCandidate]:
    """T+1 开盘时的执行过滤：**高开超过 max_gap_pct 就不追高**

    可执行性：T+1 09:30 集合竞价后开盘价已知 → 这是真实可执行的规则，
    不是未来函数。实测该过滤把 T+3 胜率从 61.1% 抬到 92.3%（n=26，样本小）。

    next_open 为 None 的候选会被剔除（拿不到买入价 = 不可执行）。
    """
    if max_gap_pct >= 100:
        return list(candidates)
    out: list[StructureCandidate] = []
    for c in candidates:
        if c.next_open is None or not c.close:
            continue
        gap = (c.next_open / c.close - 1) * 100
        # ⚠️ 浮点边界：10.2/10.0-1 = 0.020000000000000018 → 必须留 epsilon，
        #    否则"刚好 2.00%"会被误判成"超过 2%"（边界日是有效信号）
        if gap > max_gap_pct + 1e-9:
            continue
        out.append(c)
    return out


def live_candidates(
    top_n: int = DEFAULT_TOP_N,
    max_amplitude: float = DEFAULT_MAX_AMPLITUDE,
    seal_pct: float = DEFAULT_SEAL_PCT,
    require_sealed: bool = True,
    db_path: Optional[str] = None,
) -> list[StructureCandidate]:
    """实盘路径：从东财涨停池取候选，用 market_store 的日内数据补齐振幅/开盘

    · 涨停池只给 code/name/涨幅；振幅与开盘价从 market_store 当日 bar 取
    · 取不到 bar 的候选直接剔除（没有振幅就无法判"结构"）
    """
    try:
        from market_sentiment import get_zt_pool
    except Exception:
        get_zt_pool = None  # type: ignore
    if get_zt_pool is None:
        return []
    try:
        pool = get_zt_pool(limit=100)
    except Exception:
        return []
    if not pool:
        return []

    day = datetime.now().strftime("%Y-%m-%d")
    path = _resolve_db_path(db_path)
    if not path:
        return []
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error:
        return []

    out: list[StructureCandidate] = []
    try:
        for item in pool:
            code = item.get("code", "")
            if not code:
                continue
            bars = conn.execute(
                "SELECT date, open, high, low, close FROM stock_daily "
                "WHERE symbol=? AND adjust='qfq' AND date<=? ORDER BY date DESC LIMIT 2",
                (code, day),
            ).fetchall()
            if len(bars) < 2:
                continue
            (_, o, h, l, c), (_, po, ph, pl, pc) = bars[0], bars[1]
            if not pc:
                continue
            change_pct = (c - pc) / pc * 100
            high_pct = (h - pc) / pc * 100
            amplitude = (h - l) / pc * 100
            gap_pct = (o - pc) / pc * 100
            sealed = change_pct >= seal_pct
            if require_sealed and not sealed:
                continue
            if amplitude > max_amplitude:
                continue
            cand = StructureCandidate(
                code=code, name=item.get("name", ""), date=day, close=c, prev_close=pc,
                change_pct=change_pct, high_pct=high_pct, amplitude=amplitude,
                gap_pct=gap_pct, sealed=sealed,
            )
            cand.reasons = [
                f"封板 {change_pct:.1f}%",
                f"振幅 {amplitude:.1f}%≤{max_amplitude:.0f}%",
                f"开盘 {gap_pct:+.1f}%",
            ]
            cand.score = structure_score(cand)
            out.append(cand)
    finally:
        conn.close()

    out.sort(key=lambda c: (-c.score, c.code))
    return out[:top_n]


if __name__ == "__main__":
    import json
    for c in pick_structure_candidates(top_n=10):
        print(json.dumps(c.to_dict(), ensure_ascii=False))
