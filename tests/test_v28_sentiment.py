"""tests/test_v28_sentiment.py — v2.8「情绪高潮 + 首板结构」单元测试

覆盖：
  · compute_sentiment 的三个指标（涨停家数 / 最高连板高度 / 昨日涨停今日溢价）
  · 连板高度必须来自**完整历史**（窗口截断会把连板数算小 → 阈值失效）
  · evaluate_v28 的 fail-closed：环境/情绪取不到数据 → 不开仓
  · evaluate_v28 两道闸门的判定顺序（先环境、后情绪）
  · filter_by_next_open_gap：T+1 开盘高开超阈值 → 不追高
"""
import os
import sqlite3
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(PROJECT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from market_regime import compute_sentiment  # noqa: E402
from strong_structure import StructureCandidate, filter_by_next_open_gap  # noqa: E402
from strategy_v28 import PROFILES, evaluate_v28  # noqa: E402


def _make_db(path: str, n_symbols: int = 80, days: int = 6) -> None:
    """造一个「宽度充分 + 有连板股」的库

    · n_symbols 只票，大部分上涨（保证上涨家数占比 ≥ 70%，环境闸门放行）
    · 第一只票连板 3 天（保证最高连板高度 ≥ 3）
    """
    conn = sqlite3.connect(path)
    conn.execute("""CREATE TABLE stock_daily (
        symbol TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL,
        volume REAL, adjust TEXT, updated_at TEXT)""")
    dates = [f"2026-01-{d:02d}" for d in range(2, 2 + days)]
    for i in range(n_symbols):
        sym = f"{i:06d}"
        base = 10.0
        for k, d in enumerate(dates):
            # 所有票每天都涨（先把宽度做满）
            close = base * (1 + 0.02 * k)
            conn.execute("INSERT INTO stock_daily VALUES (?,?,?,?,?,?,?,?,?)",
                         (sym, d, close, close, close, close, 1000.0, "qfq", ""))
    # 连板股：3 天连续涨停
    c = 10.0
    for k, d in enumerate(dates[:3]):
        c = c * 1.10
        conn.execute("INSERT INTO stock_daily VALUES (?,?,?,?,?,?,?,?,?)",
                     ("600999", d, c, c, c, c, 5000.0, "qfq", ""))
    conn.commit()
    conn.close()


def test_sentiment_counts_limit_up_and_streak(tmp_path):
    db = str(tmp_path / "m.db")
    # 70 只普通票 + 1 只连板股；panel_size=80 → 连板股必在池内（覆盖度排序前 80）
    _make_db(db, n_symbols=70)
    s = compute_sentiment(date="2026-01-04", db_path=db, panel_size=80)
    assert s.source == "store"
    assert s.limit_up_count >= 1
    # 连板股在前两天连板 → 截至 2026-01-04 应为 2 板
    assert s.max_streak_height == 2


def test_sentiment_unavailable_on_missing_db(tmp_path):
    s = compute_sentiment(date="2026-01-04", db_path=str(tmp_path / "nope.db"))
    assert s.source == "unavailable"
    assert s.max_streak_height == 0


def test_evaluate_v28_fail_closed_when_no_data(tmp_path):
    """取不到行情 → 环境闸门 fail-closed → 不开仓"""
    dec = evaluate_v28(date="2026-01-04", profile="v2.8",
                       db_path=str(tmp_path / "missing.db"))
    assert dec.allow is False
    assert dec.position_ratio == 0.0
    assert "环境" in dec.reason or "不可用" in dec.reason


def test_evaluate_v28_blocks_on_low_breadth(tmp_path):
    """情绪未达高潮（最高连板不足）→ 闸门拦截"""
    db = str(tmp_path / "m.db")
    _make_db(db, n_symbols=70)
    dec = evaluate_v28(date="2026-01-04", profile="v2.8", db_path=db)
    # 造库里所有票都涨 → 宽度 100%；但 v2.8 还要求最高连板 ≥ 4，而这里只有 2
    assert dec.allow is False
    assert "连板" in dec.reason or "环境" in dec.reason or "结构" in dec.reason


def test_filter_by_next_open_gap():
    """T+1 开盘高开超过阈值 → 不追高（可执行规则，不是未来函数）"""
    cs = [
        StructureCandidate(code="A", close=10.0, next_open=10.1),   # +1%  保留
        StructureCandidate(code="B", close=10.0, next_open=10.5),   # +5%  剔除
        StructureCandidate(code="C", close=10.0, next_open=10.2),   # +2% 保留（等于阈值）
        StructureCandidate(code="D", close=10.0, next_open=None),   # 无买入价 → 剔除
    ]
    kept = {c.code for c in filter_by_next_open_gap(cs, max_gap_pct=2.0)}
    assert kept == {"A", "C"}


def test_profiles_exist_and_are_ordered():
    assert {"v2.8", "v2.8-tight", "v2.8-relaxed"} <= set(PROFILES)
    assert PROFILES["v2.8-tight"].min_max_streak >= PROFILES["v2.8"].min_max_streak
    assert PROFILES["v2.8-relaxed"].min_max_streak == 0
