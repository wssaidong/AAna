#!/usr/bin/env python3
"""
market_regime.py — AAna 市场环境闸门（择时过滤）

为什么需要它（2026-12-21 实测依据）
--------------------------------------------------------------------------------
数据源：data/rec_feedback.csv（716 条历史推荐，83 个有效交易日）+ ~/.aana/market_store.db
       （10.7 万行日线，362 只 × 363 个交易日）

· 全市场无条件 T+3 胜率 = 47.9%（100,765 样本）→ 这是"随机买"的水平
· AAna 当前推荐 T+3 胜率 = 41.5%（615 条，剔除周末幽灵行后）→ **低于随机**
· 弱市里必亏：全市场上涨家数占比 ≤44% 的交易日 → T+3 胜率 38.2%、均值 -1.62%（26 日）
· 已排除的伪信号（都实测过，胜率不升反降）：
    - 动量分层：ret5 最高档 T+3 胜率 46.8%（比平均还低）
    - Top-K 选股：Top1 只有 37.3%（score 并列过多，打分无区分度）
    - 止盈止损：+2% 止盈把均值从 -0.70% 打到 -2.08%（截断赢家 = 负期望特征）
    - 「等权指数 > MA20」叠加条件：胜率反而掉到 28~37%（**成分漂移造成的假象**，
      换成固定成分池后 corr(当日胜率, 上涨家数占比) 仅 +0.018）
→ 结论：**弱市减仓**是唯一被大样本验证过的有效过滤，但**它只能值几个百分点**，
  真正抬胜率的是"选对结构"（见 strong_structure.py）。

闸门口径（固定成分池 = 覆盖率前 120 只，成分稳定，消除漂移）：
    risk_off   上涨家数占比 ≤ 44%              → 不开仓
    neutral    上涨家数占比 45~59%             → 半仓
    risk_on    上涨家数占比 ≥ 60%              → 满仓
    数据不可用（fail-closed）                  → 不开仓

设计约束：
· fail-closed —— 取不到数据时**不开仓**（沿用 2026-12-07 冰点守卫的 P0 修复原则）
· 只读，不写 market_store；历史回放与实盘共用同一套代码
· 固定成分池 + 缓存（按 DB mtime 失效），保证回测与实盘口径一致
"""

from __future__ import annotations

import os
import sqlite3
import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

# ── 默认阈值（可被 strategy_policy 覆盖）──────────────────────────────
DEFAULT_BREADTH_BLOCK = 44.0     # ≤ 此值 → risk_off（不开仓）
DEFAULT_BREADTH_FULL = 60.0      # ≥ 此值 → risk_on（满仓）
DEFAULT_INDEX_MA = 20            # 等权指数均线周期（仅用于展示/日志）
DEFAULT_MIN_UNIVERSE = 60        # 宽度计算所需最少样本（固定池 120 的 50%）
DEFAULT_PANEL_SIZE = 120         # 固定成分池大小
PANEL_LOOKBACK_DAYS = 240        # 成分池覆盖度统计窗口

_DB_CANDIDATES = (os.path.expanduser("~/.aana/market_store.db"),)

# 涨停/跌停判定阈值（百分比）
LIMIT_UP_PCT = 9.8
LIMIT_DOWN_PCT = -9.8

_panel_cache: dict[str, tuple[float, list[str]]] = {}
# 固定池等权指数序列缓存（按 DB mtime 失效）—— 回测按日循环时避免反复全表扫描
_index_cache: dict[str, tuple[float, list[str], list[str], dict[str, float]]] = {}


@dataclass
class MarketRegime:
    """市场环境快照 —— 闸门判定的唯一输入"""

    date: str
    regime: str = "unavailable"          # risk_on | neutral | risk_off | unavailable
    breadth_up_pct: Optional[float] = None      # 上涨家数占比 %
    breadth_limit_up_pct: Optional[float] = None
    breadth_limit_down_pct: Optional[float] = None
    index_close: Optional[float] = None         # 固定池等权指数点位
    index_ma: Optional[float] = None
    index_above_ma: Optional[bool] = None
    universe_size: int = 0
    panel_size: int = 0
    source: str = "store"                # store | unavailable
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.date, "regime": self.regime,
            "breadth_up_pct": self.breadth_up_pct,
            "breadth_limit_up_pct": self.breadth_limit_up_pct,
            "breadth_limit_down_pct": self.breadth_limit_down_pct,
            "index_close": self.index_close, "index_ma": self.index_ma,
            "index_above_ma": self.index_above_ma,
            "universe_size": self.universe_size, "panel_size": self.panel_size,
            "source": self.source, "notes": self.notes,
        }

    def summary(self) -> str:
        if self.regime == "unavailable":
            return f"[环境] ❌ 数据不可用 ({self.date}) → {'; '.join(self.notes) or '未知原因'}"
        b = "—" if self.breadth_up_pct is None else f"{self.breadth_up_pct:.1f}%"
        idx = "—"
        if self.index_close is not None and self.index_ma:
            idx = f"{self.index_close:.1f} vs MA{DEFAULT_INDEX_MA} {self.index_ma:.1f}"
        return (f"[环境] {self.regime} | 上涨家数 {b} | 涨停 {self.breadth_limit_up_pct or 0:.1f}% "
                f"跌停 {self.breadth_limit_down_pct or 0:.1f}% | 固定池等权指数 {idx} "
                f"| 样本 {self.universe_size}/{self.panel_size}")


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


def _fixed_panel(conn: sqlite3.Connection, size: int = DEFAULT_PANEL_SIZE) -> list[str]:
    """固定成分池 —— 覆盖率前 N 只（成分稳定，避免逐日池子漂移导致宽度失真）"""
    path = conn.execute("PRAGMA database_list").fetchone()[2]
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = 0.0
    cached = _panel_cache.get(path)
    if cached and cached[0] == mtime and len(cached[1]) == size:
        return cached[1]

    rows = conn.execute(
        """
        SELECT symbol, COUNT(*) AS c FROM stock_daily
        WHERE adjust='qfq'
          AND date >= date((SELECT MAX(date) FROM stock_daily), ?)
        GROUP BY symbol ORDER BY c DESC LIMIT ?
        """,
        (f"-{PANEL_LOOKBACK_DAYS} days", size),
    ).fetchall()
    panel = [r[0] for r in rows]
    _panel_cache[path] = (mtime, panel)
    return panel


def _panel_series(conn: sqlite3.Connection, panel: list[str]) -> tuple[list[str], dict[str, float]]:
    """固定池的每日等权指数（各成分按自身首个价格归一后取均值）"""
    if not panel:
        return [], {}
    path = conn.execute("PRAGMA database_list").fetchone()[2]
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = 0.0
    cached = _index_cache.get(path)
    if cached and cached[0] == mtime and cached[1] == panel:
        return cached[2], cached[3]

    ph = ",".join("?" * len(panel))
    rows = conn.execute(
        f"SELECT date, symbol, close FROM stock_daily WHERE adjust='qfq' AND symbol IN ({ph}) "
        "ORDER BY date, symbol", panel,
    ).fetchall()
    by_date: dict[str, list[tuple[str, float]]] = {}
    for d, s, c in rows:
        if c:
            by_date.setdefault(d, []).append((s, c))
    dates = sorted(by_date)
    if not dates:
        return [], {}
    base = {}
    for d in dates:
        for s, c in by_date[d]:
            base.setdefault(s, c)
    idx: dict[str, float] = {}
    need = len(panel) * 0.8
    for d in dates:
        vals = []
        for s, c in by_date[d]:
            b = base.get(s)
            if b:
                vals.append(c / b)
        if len(vals) >= need:
            idx[d] = statistics.mean(vals) * 1000.0
    _index_cache[path] = (mtime, panel, dates, idx)
    return dates, idx


def compute_regime(
    date: Optional[str] = None,
    db_path: Optional[str] = None,
    breadth_block: float = DEFAULT_BREADTH_BLOCK,
    breadth_full: float = DEFAULT_BREADTH_FULL,
    index_ma: int = DEFAULT_INDEX_MA,
    min_universe: int = DEFAULT_MIN_UNIVERSE,
    panel_size: int = DEFAULT_PANEL_SIZE,
) -> MarketRegime:
    """计算指定交易日的市场环境（固定成分池口径）

    date 缺省 = 今天；今天不在库中时回退到库内最新交易日并在 notes 里标注。
    """
    day = date or datetime.now().strftime("%Y-%m-%d")
    path = _resolve_db_path(db_path)
    if not path:
        return MarketRegime(date=day, source="unavailable",
                            notes=["market_store.db 不存在，无法计算宽度"])

    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return MarketRegime(date=day, source="unavailable", notes=[f"打开 market_store 失败: {exc}"])

    try:
        panel = _fixed_panel(conn, panel_size)
        if not panel:
            return MarketRegime(date=day, source="unavailable", notes=["固定成分池为空"])

        ph = ",".join("?" * len(panel))
        avail = [r[0] for r in conn.execute(
            f"SELECT DISTINCT date FROM stock_daily WHERE adjust='qfq' AND symbol IN ({ph}) "
            "ORDER BY date DESC LIMIT 400", panel).fetchall()]
        if not avail:
            return MarketRegime(date=day, source="unavailable", notes=["固定池无行情"])

        note = ""
        if day not in avail:
            day = avail[0]
            note = f"请求日无行情，回退到库内最新交易日 {day}"

        # 前一交易日（注意：IN(...) 的占位在前，date 的占位在后 —— 参数顺序不能反）
        prev_day = conn.execute(
            f"SELECT MAX(date) FROM stock_daily WHERE adjust='qfq' AND symbol IN ({ph}) AND date < ?",
            panel + [day],
        ).fetchone()[0]

        def closes_of(d: str) -> dict[str, float]:
            if not d:
                return {}
            return {s: c for s, c in conn.execute(
                f"SELECT symbol, close FROM stock_daily WHERE adjust='qfq' AND symbol IN ({ph}) AND date=?",
                panel + [d]).fetchall() if c}

        closes = closes_of(day)
        prev_closes = closes_of(prev_day) if prev_day else {}
        rets = [(c - prev_closes[s]) / prev_closes[s] * 100
                for s, c in closes.items() if s in prev_closes and prev_closes[s]]

        if len(rets) < min_universe:
            return MarketRegime(
                date=day, source="unavailable", universe_size=len(rets), panel_size=len(panel),
                notes=[f"样本不足 ({len(rets)} < {min_universe})，按 fail-closed 处理"]
                      + ([note] if note else []),
            )

        up_pct = sum(1 for r in rets if r > 0) / len(rets) * 100
        lu_pct = sum(1 for r in rets if r >= LIMIT_UP_PCT) / len(rets) * 100
        ld_pct = sum(1 for r in rets if r <= LIMIT_DOWN_PCT) / len(rets) * 100

        # 固定池等权指数 + 均线
        idx_close = idx_ma_v = None
        above = None
        try:
            _, idx = _panel_series(conn, panel)
            ks = sorted(k for k in idx if k <= day)
            if ks:
                idx_close = idx[ks[-1]]
                if len(ks) >= index_ma:
                    idx_ma_v = statistics.mean(idx[k] for k in ks[-index_ma:])
                    above = idx_close > idx_ma_v
        except Exception as exc:
            note = (note + "; " if note else "") + f"指数序列计算失败: {exc}"

        if up_pct <= breadth_block:
            regime = "risk_off"
        elif up_pct >= breadth_full:
            regime = "risk_on"
        else:
            regime = "neutral"

        return MarketRegime(
            date=day, regime=regime,
            breadth_up_pct=round(up_pct, 2),
            breadth_limit_up_pct=round(lu_pct, 2),
            breadth_limit_down_pct=round(ld_pct, 2),
            index_close=round(idx_close, 2) if idx_close else None,
            index_ma=round(idx_ma_v, 2) if idx_ma_v else None,
            index_above_ma=above,
            universe_size=len(rets), panel_size=len(panel),
            source="store", notes=[note] if note else [],
        )
    finally:
        conn.close()


def position_ratio_for(regime: str) -> float:
    """环境 → 建议仓位比例"""
    return {"risk_on": 1.0, "neutral": 0.5, "risk_off": 0.0}.get(regime, 0.0)


def evaluate_gate(
    regime: MarketRegime,
    breadth_block: float = DEFAULT_BREADTH_BLOCK,
    breadth_full: float = DEFAULT_BREADTH_FULL,
) -> dict[str, Any]:
    """闸门判定 —— 建仓入口唯一应该问的问题

    返回 {allow, position_ratio, regime, reason}
    """
    if regime.regime == "unavailable":
        return {
            "allow": False, "position_ratio": 0.0, "regime": "unavailable",
            "reason": "环境数据不可用，按 fail-closed 不开仓: " + ("; ".join(regime.notes) or "未知原因"),
        }

    ratio = position_ratio_for(regime.regime)
    if regime.regime == "risk_off":
        reason = (f"弱市闸门：上涨家数占比 {regime.breadth_up_pct:.1f}% ≤ {breadth_block:.0f}% → 不开仓")
    elif regime.regime == "neutral":
        reason = (f"中性环境：上涨家数占比 {regime.breadth_up_pct:.1f}% "
                  f"→ 半仓 {ratio*100:.0f}%")
    else:
        reason = (f"强势环境：上涨家数占比 {regime.breadth_up_pct:.1f}% ≥ {breadth_full:.0f}% "
                  f"→ 满仓")
    return {"allow": ratio > 0, "position_ratio": ratio, "regime": regime.regime, "reason": reason}


if __name__ == "__main__":
    import json
    reg = compute_regime()
    print(reg.summary())
    print(json.dumps(evaluate_gate(reg), ensure_ascii=False, indent=2))
