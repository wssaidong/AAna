"""tests/test_market_regime.py — 市场环境闸门单元测试

覆盖：
  · 宽度计算（固定成分池口径）
  · risk_on / neutral / risk_off 分档
  · fail-closed：数据不足 / 库不存在 → 不开仓
  · 参数占位符顺序回归（曾把 date 绑到 symbol IN(...) 的第一个占位上，导致宽度全错）
"""
import os
import sqlite3
import sys

import pytest

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(PROJECT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from market_regime import (  # noqa: E402
    MarketRegime,
    compute_regime,
    evaluate_gate,
    position_ratio_for,
)


def _make_db(path, n_symbols=80, n_days=40, up_ratio=0.7, start="2026-01-05"):
    """造一个可控的行情库：up_ratio 控制每日上涨家数占比"""
    import datetime as dt
    conn = sqlite3.connect(path)
    conn.execute("""CREATE TABLE stock_daily (
        symbol TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL,
        volume REAL, adjust TEXT, updated_at TEXT)""")
    d0 = dt.date.fromisoformat(start)
    dates = []
    cur = d0
    while len(dates) < n_days:
        if cur.weekday() < 5:
            dates.append(cur.isoformat())
        cur += dt.timedelta(days=1)
    for i in range(n_symbols):
        price = 10.0 + i * 0.1
        n_rising = max(1, round(n_symbols * up_ratio))
        for j, d in enumerate(dates):
            # 前半段固定交替，后半段按 up_ratio 决定上涨家数
            rising = (i % 2 == 0) if j < n_days // 2 else (i < n_rising)
            ch = 0.01 if rising else -0.01
            price = price * (1 + ch)
            conn.execute(
                "INSERT INTO stock_daily VALUES (?,?,?,?,?,?,?,?,?)",
                (f"{i:06d}", d, price, price * 1.01, price * 0.99, price, 1000.0, "qfq", ""),
            )
    conn.commit()
    conn.close()


def test_breadth_and_regime_classification(tmp_path):
    db = str(tmp_path / "m.db")
    _make_db(db, n_symbols=80, n_days=40, up_ratio=0.75)
    reg = compute_regime(db_path=db)
    assert reg.source == "store"
    assert reg.regime in ("risk_on", "neutral", "risk_off")
    # 后半段 75% 的股票上涨 → 宽度应在 70~80 之间
    assert reg.breadth_up_pct is not None
    assert 60 <= reg.breadth_up_pct <= 90
    assert reg.universe_size > 0
    assert reg.panel_size > 0


def test_weak_market_is_risk_off(tmp_path):
    db = str(tmp_path / "m.db")
    _make_db(db, n_symbols=80, n_days=40, up_ratio=0.15)
    reg = compute_regime(db_path=db)
    assert reg.regime == "risk_off"
    gate = evaluate_gate(reg)
    assert gate["allow"] is False
    assert gate["position_ratio"] == 0.0


def test_gate_ratio_mapping():
    assert position_ratio_for("risk_on") == 1.0
    assert position_ratio_for("neutral") == 0.5
    assert position_ratio_for("risk_off") == 0.0
    assert position_ratio_for("unavailable") == 0.0


def test_fail_closed_when_db_missing(tmp_path):
    reg = compute_regime(db_path=str(tmp_path / "nope.db"))
    assert reg.regime == "unavailable"
    gate = evaluate_gate(reg)
    assert gate["allow"] is False
    assert "fail-closed" in gate["reason"]


def test_fail_closed_when_sample_too_small(tmp_path):
    db = str(tmp_path / "small.db")
    _make_db(db, n_symbols=10, n_days=30, up_ratio=0.8)
    reg = compute_regime(db_path=db, min_universe=60)
    assert reg.regime == "unavailable"
    assert not evaluate_gate(reg)["allow"]


def test_prev_day_placeholder_order(tmp_path):
    """回归：prev_day 查询的占位符顺序必须是 symbol IN(...) 在前、date 在后

    曾把 day 绑到 IN(...) 的第一个占位上 → prev_day 取到当天 → 所有收益=0
    → 宽度恒为 0%（误判 risk_off）。
    """
    db = str(tmp_path / "m.db")
    _make_db(db, n_symbols=80, n_days=40, up_ratio=0.75)
    reg = compute_regime(db_path=db)
    assert reg.breadth_up_pct != 0.0, "宽度不应恒为 0（占位符顺序回归）"
    assert reg.breadth_up_pct > 0


def test_evaluate_gate_reason_mentions_breadth():
    reg = MarketRegime(date="2026-01-05", regime="risk_off", breadth_up_pct=30.0)
    gate = evaluate_gate(reg)
    assert "上涨家数占比" in gate["reason"]
    assert gate["allow"] is False
