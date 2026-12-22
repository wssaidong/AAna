"""
AAna 数据源 Provider 契约层 — 跨源交叉校验（crosscheck）

版本: v2.0 (2026-12-22)

为什么需要它（这是既有契约层缺失的关键能力）
--------------------------------------------------------------------------------
providers/base.py 的硬规则是「请求失败必须抛 ProviderRequestError，不许伪装成空数据」。
但那只能抓住 **显式失败**。真正危险的是 **静默错误**：

    上游改版 → 接口仍然返回 200 → 但字段含义变了 / 数值错了 / 复权口径变了
    → AAna 把它当正常数据写进 market_store
    → 回测胜率、推荐结果全错，而且**没有任何告警**

抓静默错误的唯一手段就是**多源比对**：同一个标的、同一个交易日，
让两个以上独立来源的收盘价互相比对，差异超阈值就报警。

口径纪律（最容易踩的坑）
--------------------------------------------------------------------------------
只比较**同复权口径**的源。qfq 与 raw 混比必然出假差异 —— quotes.py 里记录过
实测案例 002178：腾讯 qfq 10-21→10-22 = 0.00%，新浪 raw = -3.73%，差 0.19 元
纯属分红除权缺口。因此本模块按 bar 上的 `adjust` 字段分组后再比。

⚠️ 另一个必须知道的边界：**前复权序列的"最新一根"在数值上等于不复权价**
（前复权以最新价为基准回推）。所以拿**最近交易日**做交叉校验，qfq 与 raw 会
给出完全相同的数（实测 2026-12-21 三个标的 tencent == sina 精确到分），
**看不出口径差异**。要检验口径正确性，必须取**除权日之前**的日期来比对。

遗留三源（tencent / sina / eastmoney）的 bar 没有 adjust 字段 → 归入 "unknown" 组：
  · unknown 组内部的差异照样报出来，但会被标记 `unknown_caliber=True`
  · 只在 unknown 组得出结论时，结论降级为"一致（口径未知）"，不当作强证据

用法
--------------------------------------------------------------------------------
    import sys; sys.path.insert(0, "scripts")
    from providers.crosscheck import cross_check_daily, audit_codes
    print(cross_check_daily("000001", "2026-12-18"))
    report = audit_codes(["000001", "600519"], "2026-12-18")
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from .base import ProviderRequestError
from .registry import get_provider, list_providers

__all__ = ["cross_check_daily", "audit_codes", "CrossCheckResult"]


class CrossCheckResult(dict):
    """交叉校验结果（dict 子类，方便直接 JSON 序列化）"""

    @property
    def ok(self) -> bool:
        return bool(self.get("ok"))


def _daily_providers(providers: Optional[list[str]] = None) -> list[str]:
    """取声明了 daily 能力的 provider 名（跳过探测已知不可用的）"""
    names = providers if providers is not None else list_providers()
    out = []
    for n in names:
        try:
            p = get_provider(n)
        except KeyError:
            continue
        caps = getattr(p, "capabilities", None)
        if caps is not None and caps.get("daily"):
            out.append(n)
    return out


def _pct_diff(a: float, b: float) -> float:
    lo = min(a, b)
    if not lo:
        return 0.0
    return (abs(a - b) / lo) * 100.0


def cross_check_daily(
    code: str,
    date_str: str,
    providers: Optional[list[str]] = None,
    tolerance_pct: float = 0.5,
    min_sources: int = 2,
) -> dict[str, Any]:
    """比对某标的在某交易日的多源收盘价

    Args:
        code: 标的代码（6 位）
        date_str: 交易日 YYYY-MM-DD
        providers: 参与比对的 provider 名（默认全部声明 daily 的）
        tolerance_pct: 收盘价差异容忍（%）
        min_sources: 最少有效源数（不足则判为"源数不足"，不算一致）

    Returns:
        {code, date, sources, groups, n_ok, max_diff_pct, ok, verdict, ...}
    """
    names = _daily_providers(providers)
    per_source: dict[str, dict] = {}

    for name in names:
        try:
            provider = get_provider(name)
            rows = provider.get_daily([str(code)[:6]], "", date_str, "stock")
        except ProviderRequestError as e:
            per_source[name] = {"close": None, "adjust": "unknown",
                                "error": str(e) or e.__class__.__name__,
                                "latency_ms": 0}
            continue
        except Exception as e:
            per_source[name] = {"close": None, "adjust": "unknown",
                                "error": f"{e.__class__.__name__}: {e}",
                                "latency_ms": 0}
            continue

        t0 = datetime.now()
        hit = None
        for r in rows or []:
            if str(r.get("date", ""))[:10] == date_str:
                hit = r
                break
        latency = int((datetime.now() - t0).total_seconds() * 1000)
        if hit is None:
            latest = ""
            try:
                latest = str((rows or [])[-1].get("date", ""))[:10]
            except Exception:
                pass
            per_source[name] = {"close": None, "adjust": "unknown",
                                "error": f"无 {date_str} 的 bar（最新 {latest or '-'}）",
                                "latency_ms": latency}
            continue
        try:
            close = float(hit.get("close"))
        except (TypeError, ValueError):
            per_source[name] = {"close": None, "adjust": hit.get("adjust", "unknown"),
                                "error": "close 非数值", "latency_ms": latency}
            continue
        per_source[name] = {
            "close": close,
            "adjust": str(hit.get("adjust", "unknown")),
            "error": "",
            "latency_ms": latency,
            "volume": hit.get("volume"),
        }

    # ── 按复权口径分组后比对（qfq 与 raw 不能混比）──
    groups: dict[str, list[dict]] = {}
    for name, info in per_source.items():
        if info.get("close") is None:
            continue
        groups.setdefault(info["adjust"], []).append(
            {"source": name, "close": info["close"]})

    max_diff = 0.0
    worst_group = ""
    group_diffs: dict[str, float] = {}
    for adj, items in groups.items():
        if len(items) < 2:
            continue
        closes = [i["close"] for i in items]
        d = (max(closes) - min(closes)) / min(closes) * 100 if min(closes) else 0.0
        group_diffs[adj] = round(d, 4)
        if d > max_diff:
            max_diff = d
            worst_group = adj

    n_ok = sum(1 for i in per_source.values() if i.get("close") is not None)
    known_groups = [g for g in groups if g != "unknown" and len(groups[g]) >= 2]
    unknown_only = not known_groups and "unknown" in group_diffs

    if n_ok < min_sources:
        verdict = "源数不足"
        ok = False
    elif max_diff > tolerance_pct:
        verdict = f"口径不一致(差 {max_diff:.2f}%)"
        ok = False
    elif unknown_only:
        verdict = "一致（口径未知）"
        ok = True
    else:
        verdict = "一致"
        ok = True

    return {
        "code": str(code)[:6],
        "date": date_str,
        "sources": per_source,
        "groups": groups,
        "group_diffs_pct": group_diffs,
        "n_ok": n_ok,
        "min_sources": min_sources,
        "max_diff_pct": round(max_diff, 4),
        "worst_group": worst_group,
        "unknown_caliber": unknown_only,
        "ok": ok,
        "verdict": verdict,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


def audit_codes(
    codes: list[str],
    date_str: str,
    providers: Optional[list[str]] = None,
    tolerance_pct: float = 0.5,
    min_sources: int = 2,
) -> dict[str, Any]:
    """批量交叉校验 —— 返回汇总报告"""
    results = [cross_check_daily(c, date_str, providers=providers,
                                  tolerance_pct=tolerance_pct, min_sources=min_sources)
               for c in codes]
    mismatched = [r for r in results if r["n_ok"] >= min_sources and not r["ok"]]
    insufficient = [r for r in results if r["n_ok"] < min_sources]
    return {
        "date": date_str,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
        "n_codes": len(codes),
        "n_ok": sum(1 for r in results if r["ok"]),
        "n_mismatched": len(mismatched),
        "n_insufficient": len(insufficient),
        "mismatched": [{"code": r["code"], "max_diff_pct": r["max_diff_pct"],
                        "worst_group": r["worst_group"]} for r in mismatched],
        "insufficient": [{"code": r["code"], "n_ok": r["n_ok"]} for r in insufficient],
        "results": results,
        "verdict": ("全部一致" if not mismatched and not insufficient
                    else f"{len(mismatched)} 个不一致 / {len(insufficient)} 个源数不足"),
    }
