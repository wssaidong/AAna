#!/usr/bin/env python3
"""
scripts/data_source_audit.py — AAna 数据源健康审计 + 跨源交叉校验

版本: v2.0 (2026-12-22)

为什么需要这个脚本（2026-12-22 实测依据）
--------------------------------------------------------------------------------
1. **上游会限流**：当天实测 akshare（走东财 push2）直接抛 `Push2RateLimitError`
   —— "东方财富 push2 行情服务器断开了连接…当前 IP 被临时限流，首次限流一般约
   5 分钟恢复，反复触发后可能需要 40 分钟以上"。AAna 自研的东财直连同一时刻一起挂。
2. **静默错误比断流更可怕**：某个源改版后不抛错、而是返回错的数 → 回测/推荐全错
   且无告警。只有**多源比对**才能发现（providers/crosscheck.py）。
3. **免费源维护速度差 10 倍**（PyPI 实测）：akshare 2026-12-21 仍在发版（312 版）
   / efinance 2026-07-17 / adata 2025-12-26 / easyquotation 2025-03-25。
   断流后"多久有人修"才是选型依据。

用法
--------------------------------------------------------------------------------
    cd ~/code/AAna && .venv/bin/python scripts/data_source_audit.py
    .venv/bin/python scripts/data_source_audit.py --codes 000001,600519
    .venv/bin/python scripts/data_source_audit.py --date 2026-12-18 --no-probe
    .venv/bin/python scripts/data_source_audit.py --json state/source_health.json

输出
--------------------------------------------------------------------------------
    1) 各源探活结果（延迟 / 可用性 / 错误原因）
    2) 每个标的的跨源收盘价比对（按复权口径分组，差异超阈值报警）
    3) 落盘 JSON，供定时任务与告警消费
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
if os.path.join(PROJECT, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(PROJECT, "scripts"))

from providers.capabilities import capability_report  # noqa: E402
from providers.crosscheck import audit_codes  # noqa: E402
from providers.registry import (  # noqa: E402
    build_capability_matrix,
    get_probe_errors,
    list_providers,
    probe_all,
)

DEFAULT_CODES = ["000001", "600519", "000002", "300750", "601318"]
# 落盘到用户目录（项目边界铁律：运行时产物不落 git 项目目录）
DEFAULT_OUT = os.path.expanduser("~/.aana/source_health.json")


def _last_stored_date() -> str:
    """最后一个**已完成**的交易日（本地库口径）。

    ⚠️ 不能用 MAX(date)：如果今天已经同步过盘中的部分 bar（实测 2026-12-22 有 131 只
       当日 bar），拿今天做校验日会导致所有源都"无当日 bar"→ 全判源数不足。
       规则：若库内最大日期 == 今天，回退到上一个交易日。
    """
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        from data.market_store import default_db_path
        import sqlite3
        conn = sqlite3.connect(f"file:{default_db_path()}?mode=ro", uri=True)
        rows = [r[0] for r in
                conn.execute("SELECT DISTINCT date FROM stock_daily "
                             "ORDER BY date DESC LIMIT 5").fetchall()]
        conn.close()
        for d in rows:
            if d and d < today:
                return d
        if rows and rows[0]:
            return rows[0]
    except Exception:
        pass
    return today


def _proxy_diagnostic() -> str:
    """检测系统代理 —— requests 会透明跟随 macOS 系统设置里的代理。

    实测 2026-12-22：环境变量里没有任何 proxy 变量，但 requests 仍报
    ProxyError（东财 / efinance 全挂），根因是系统设置里还留着已失效的
    HTTP 代理。这条诊断能省掉整轮排查。
    """
    try:
        import urllib.request
        proxies = urllib.request.getproxies()
    except Exception as exc:
        return f"代理检测失败: {exc}"
    if not proxies:
        return "无系统代理（requests 直连）"
    return "⚠️ 检测到系统代理 → " + ", ".join(f"{k}={v}" for k, v in proxies.items())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", default=",".join(DEFAULT_CODES),
                    help="参与交叉校验的标的（逗号分隔）")
    ap.add_argument("--date", default="", help="校验日期 YYYY-MM-DD（默认取本地库最后交易日）")
    ap.add_argument("--tolerance", type=float, default=0.5, help="收盘价差异容忍 %")
    ap.add_argument("--no-probe", action="store_true", help="跳过探活，只做交叉校验")
    ap.add_argument("--json", default=DEFAULT_OUT, help="结果落盘路径")
    args = ap.parse_args()

    codes = [c.strip() for c in args.codes.split(",") if c.strip()]
    date_str = args.date or _last_stored_date()

    print("=" * 94)
    print(f"AAna 数据源审计 · {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · 校验日 {date_str}")
    print(f"网络环境: {_proxy_diagnostic()}")
    print("=" * 94)

    names = list_providers()
    probes: dict = {}
    errors: dict = {}
    if not args.no_probe:
        print(f"\n[1] 源探活（共 {len(names)} 个源）")
        caps = probe_all()
        errors = get_probe_errors()
        for name in names:
            c = caps.get(name)
            if c is None:
                continue
            err = errors.get(name, {})
            avail = sum(1 for cap in ("daily", "realtime", "minute", "instruments")
                        if c.get(cap))
            flag = "✅" if avail else "❌"
            detail = " ".join(f"{cap}:{'✓' if c.get(cap) else '✗'}"
                               for cap in ("daily", "realtime", "minute", "instruments"))
            first_err = next(iter(err.values()), "")
            print(f"  {flag} {name:<16} {detail}"
                  + (f"   错误: {first_err[:64]}" if first_err else ""))
            probes[name] = {"capabilities": {k: v for k, v in c.__dict__.items()},
                            "errors": err}
        print("\n  能力矩阵:")
        for cap_id, info in build_capability_matrix().items():
            print(f"    {cap_id:<12} provider={str(info['provider']):<12} usable={info['usable']}")

    print(f"\n[2] 跨源交叉校验（{len(codes)} 个标的，容忍 ±{args.tolerance}%）")
    report = audit_codes(codes, date_str, tolerance_pct=args.tolerance)
    for r in report["results"]:
        flag = "✅" if r["ok"] else ("⚠️ " if r["n_ok"] >= 2 else "·  ")
        print(f"  {flag} {r['code']}  {r['verdict']}（有效源 {r['n_ok']}）")
        for name, info in r["sources"].items():
            c = info.get("close")
            mark = "  " if c is not None else "× "
            print(f"      {mark}{name:<14} close={('%.3f' % c) if c is not None else '—':>10} "
                  f"adjust={info.get('adjust', '?'):<8} {info.get('latency_ms', 0):>5}ms"
                  + (f"  {info['error'][:56]}" if info.get("error") else ""))

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "check_date": date_str,
        "providers": names,
        "probes": probes,
        "probe_errors": errors,
        "cross_check": {k: v for k, v in report.items() if k != "results"},
        "cross_results": report["results"],
    }
    try:
        os.makedirs(os.path.dirname(args.json), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"\n[3] 结果已落盘: {args.json}")
    except Exception as exc:
        print(f"\n[3] 落盘失败: {exc}")

    print("\n════ 结论 ════")
    print(f"  已注册源 {len(names)} 个：{', '.join(names)}")
    print(f"  交叉校验: {report['n_ok']}/{report['n_codes']} 一致 · "
          f"{report['n_mismatched']} 个不一致 · {report['n_insufficient']} 个源数不足")
    if report["mismatched"]:
        print("  ⚠️ 差异明细:")
        for m in report["mismatched"]:
            print(f"     {m['code']}  最大差异 {m['max_diff_pct']:.2f}%（{m['worst_group']} 口径组）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
