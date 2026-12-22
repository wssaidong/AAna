"""
data/ak_compat.py — akshare 版本兼容层（2026-12-22 引入）

背景
--------------------------------------------------------------------------------
AAna 原先使用 akshare 1.18.81。2026-12-22 升级到 1.20.88（累计 312 个版本，
上游 AKShare 每天仍在发版 —— 这是所有开源数据源里修复最快的一个）。

但新版做了**破坏性重命名**（实测确认）：

    ak.stock_zh_a_hist        ❌ 已移除（1.20.46 起更名）
    ak.stock_zh_a_hist_em     ✅ 新名字
    ak.stock_zh_index_daily   ❌ 已移除
    ak.stock_zh_index_daily_em❌ 不存在
    ak.stock_financial_abstract ✅ 仍在（仓库里 52 处调用，不受影响）
    ak.stock_zyjs_ths         ✅ 仍在（17 处调用，不受影响）

受影响的项目内调用点（4 + 1 处）：
    analysis_tools/data_fetcher.py:231   ak.stock_zh_a_hist
    backtest/runner.py:107               ak.stock_zh_a_hist
    backtest/engine.py:384               ak.stock_zh_a_hist
    tests/test_backtest.py:97            ak.stock_zh_a_hist
    backtest/engine.py:460               ak.stock_zh_index_daily

做法
--------------------------------------------------------------------------------
本模块在 import 时把旧名字**别名回填**到 akshare 模块对象上（monkeypatch），
这样所有 `import akshare as ak` 的既有代码无需改动即可继续工作 —— 改 5 个调用点
不如改 1 个模块，且未来还能兼容更多重命名。

同时提供 `index_daily()` 适配器：把旧的 `stock_zh_index_daily(symbol="000300")`
语义（东财指数日线）映射到新版的 `index_zh_daily_em`，并把列名归一化回旧 shape。

⚠️ 列名差异风险：新版返回列可能比旧版多/少（新版多一列「股票代码」），
   所以归一化时按「旧列名是否存在」判断，而不是按位置。
"""

from __future__ import annotations

import importlib
from typing import Any, Optional

import akshare as ak  # noqa: E402  (被 patch 的目标模块)

# 旧接口 → 新接口
_RENAMED = {
    "stock_zh_a_hist": "stock_zh_a_hist_em",
    "stock_zh_a_daily": "stock_zh_a_hist_em",      # 同族改名
}

# 指数日线：旧 stock_zh_index_daily(symbol="000300") → 新 index_zh_daily_em(symbol="sh000300")
_INDEX_OLD_COLS = ["日期", "开盘", "收盘", "最高", "最低", "成交量", "成交额"]


def _em_symbol(symbol: str) -> str:
    """000300 → sh000300；已经是 sh/sz 前缀的原样返回"""
    s = str(symbol).strip().lower()
    if s.startswith(("sh", "sz", "bj")):
        return s
    if s.startswith(("000", "880", "999")) and s in ("000300", "000905", "000001"):
        return f"sh{s}"
    return f"sh{s}" if s.startswith(("000", "88")) else f"sz{s}"


def index_daily(symbol: str = "000300", start_date: str = "19900101",
                end_date: str = "20500101") -> Any:
    """替代已移除的 ak.stock_zh_index_daily —— 返回列名对齐旧接口"""
    fn = getattr(ak, "index_zh_daily_em", None)
    if fn is None:
        raise AttributeError("当前 akshare 版本没有 index_zh_daily_em")
    df = fn(symbol=_em_symbol(symbol), start_date=start_date, end_date=end_date)
    if df is None or len(df) == 0:
        return df
    # 归一化：只保留旧接口用到的列，并保证列名是旧名字
    for col in _INDEX_OLD_COLS:
        if col not in df.columns:
            # 新版可能用英文/别名，尝试常见映射
            alias = {"日期": "date", "开盘": "open", "收盘": "close",
                     "最高": "high", "最低": "low", "成交量": "volume",
                     "成交额": "amount"}.get(col)
            if alias and alias in df.columns:
                df = df.rename(columns={alias: col})
    keep = [c for c in _INDEX_OLD_COLS if c in df.columns]
    return df[keep] if keep else df


def patch_akshare() -> list[str]:
    """把旧接口名回填到 akshare 模块；返回实际补上的接口名列表"""
    patched: list[str] = []
    for old, new in _RENAMED.items():
        if hasattr(ak, old):
            continue
        fn = getattr(ak, new, None)
        if fn is not None:
            setattr(ak, old, fn)
            patched.append(f"{old} -> {new}")

    if not hasattr(ak, "stock_zh_index_daily"):
        setattr(ak, "stock_zh_index_daily", index_daily)
        patched.append("stock_zh_index_daily -> index_zh_daily_em(适配器)")
    return patched


PATCHED = patch_akshare()


def _selftest() -> Optional[str]:
    """检查兼容后的接口是否齐备（不发网络请求）"""
    missing = [n for n in ("stock_zh_a_hist", "stock_zh_index_daily")
               if not hasattr(ak, n)]
    return "缺失: " + ", ".join(missing) if missing else None


if __name__ == "__main__":
    print(f"akshare {ak.__version__}")
    print("已补齐:", PATCHED or "（无需补齐）")
    print("自检:", _selftest() or "OK")
