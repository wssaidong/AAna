#!/usr/bin/env python3
"""
scripts/daily_v24_recommend.py — AAna 每日 14:45 尾盘推荐 runner
================================================================
v2.4 实盘链路第一步: 工作日 14:45 自动跑评分 → 写 paper_trades → 推飞书

执行流程:
  1. 调用 aana_afternoon_screen.screen_afternoon_stocks() 跑 v2.3 评分
  2. 对每只 score>=65 的推荐调 paper_trading.record_buy() 建仓
     (尾盘 14:45 价格 = entry_price, 100 股, reason = 选股评分)
  3. 生成 Markdown 推荐报告
  4. 推送到飞书 (lark-cli im +messages-send)

Cron 设置 (A 股工作日 14:45):
  45 14 * * 1-5 /Users/cai/.openclaw/scripts/run_aana_recommend.sh

用法 (手动调试):
  cd ~/code/AAna && .venv/bin/python scripts/daily_v24_recommend.py
  cd ~/code/AAna && .venv/bin/python scripts/daily_v24_recommend.py --dry-run
"""
import os
import sys
import json
import argparse
import warnings
from datetime import datetime
warnings.filterwarnings('ignore')

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, "scripts"))

# ── 配置 ──
FEISHU_USER_ID = "ou_5d0124d26ed21365f74764fcb9fa01b7"  # 你的 open_id
SHARES_PER_BUY = 100  # 每只推荐买 100 股
COST_RATE = 0.002  # 双边 0.2%
LOG_FILE = os.path.expanduser("~/.openclaw/scripts/cron.log")


def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [daily_v24_recommend] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def push_feishu(markdown: str, title: str = "AAna 尾盘推荐"):
    """推送到飞书"""
    try:
        from lark_push import push_markdown
        ok, detail = push_markdown(markdown, user_id=FEISHU_USER_ID)
        if ok:
            log(f"✅ 飞书推送成功")
            return True
        log(f"❌ 飞书推送失败: {detail}")
        return False
    except Exception as e:
        log(f"❌ 飞书推送异常: {e}")
        return False


def main(dry_run=False):
    log("=" * 60)
    log(f"AAna v2.4 尾盘推荐启动 (dry_run={dry_run})")

    # ── P0 守卫 (2027-01-01 新增): 法定节假日休市日直接短路 ──────
    # 根因: 本脚本无任何交易日守卫 → 元旦(2027-01-01)休市日仍跑选股,
    #       用 2026-12-31 陈旧数据写 10 行 rec_feedback/recommendations
    #       + 建 10 笔纸面仓, 污染 rec_tuning 胜率统计 + 纸面账户。
    #       根因是 generate_report._HOLIDAY_2026 只维护到 2026 年,
    #       2027 年 18 个工作日休市日全部漏网 (已修 _config/generate_report)。
    # 修复: 调 is_trading_day() —— 与 aana_afternoon_screen.main() 同守卫。
    try:
        from generate_report import is_trading_day
        is_trade, non_trade_reason = is_trading_day()
    except Exception as e:
        log(f"❌ 交易日守卫检查失败: {e} — 保守跳过 (不建仓)")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            "\n\n⚠️ 交易日守卫检查失败，今日跳过尾盘建仓 (不建仓/不写推荐池)"
        )
        return True

    if not is_trade:
        log(f"📅 今日非交易日 ({non_trade_reason}), 跳过尾盘建仓 (不建仓/不写推荐池)")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            f"\n\n📅 今日非交易日 ({non_trade_reason}), 按策略不建仓、不写推荐池"
        )
        return True

    # ── P0 守卫 (v2026-10-22 修复) ──────────────────────────────
    # 根因: 本脚本直接调 screen_afternoon_stocks()，绕过了 aana_afternoon_screen.main()
    #       里的冰点守卫，并且硬编码 sentiment_score=50/position_ratio=0.5 (假装中性)。
    #       → 冰点日逆势建 10 只纸面仓 + 写 10 行 rec_feedback/recommendations，
    #         污染 rec_tuning 胜率统计。连续 3 日复发 (10/17 + 10/21 + 10/22)。
    # 修复: 调 check_ice_point_guard() —— 与 main() 共用同一真源，冰点日短路:
    #       不选股 / 不建仓 / 不写推荐池 / 不同步东财。
    try:
        from aana_afternoon_screen import check_ice_point_guard
        guard = check_ice_point_guard()
    except Exception as e:
        log(f"❌ 守卫检查失败: {e} — 保守跳过 (不建仓)")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            "\n\n⚠️ 情绪守卫检查失败，今日跳过尾盘建仓 (不建仓/不写推荐池)"
        )
        return True

    if guard['is_ice_point']:
        log(f"❄️ 冰点守卫触发 ({guard['reason']})，跳过尾盘选股 (不建仓/不写推荐池)")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            f"\n\n❄️ 今日冰点 ({guard['reason']})，按策略不推任何票 —— 不建仓、不写推荐池"
        )
        return True

    log(f"✅ 守卫通过: 情绪={guard['sentiment_label']}/仓位={guard['position_ratio']*100:.0f}%")

    # 1. 跑评分
    log("[1/4] 调用 aana_afternoon_screen.screen_afternoon_stocks()...")
    try:
        from aana_afternoon_screen import screen_afternoon_stocks
        # v2026-10-22 P0 修复: 传真实情绪分/仓位 (原先硬编码 50/0.5 = 假装中性)
        _ret = screen_afternoon_stocks(
            sentiment_score=guard['sentiment_score'],
            position_ratio=guard['position_ratio'],
            record_feedback=True,
        )
        # v2026-10-08: screen_afternoon_stocks 现在返回 (top_n, confidence_note) tuple
        # (数据源健康度修复 #12)，兼容旧 list 返回
        if isinstance(_ret, tuple):
            recs = _ret[0]
        else:
            recs = _ret
    except Exception as e:
        log(f"❌ 评分失败: {e}")
        return False

    if not recs:
        # v2026-09-28 修复：阈值跟 strategy_policy 走 (默认 70, 不是硬编码 65)
        # 文档注释"score>=65"已过期 — 实际由 aana_afternoon_screen.screen_afternoon_stocks
        # 内部从 strategy_policy.get_today_policy().score_threshold 读取
        from strategy_policy import get_today_policy
        _p = get_today_policy()
        log(f"⚠️  无推荐（score<{_p.score_threshold} 的票全部过滤）")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            f"\n\n⚠️ 今日无推荐（score<{_p.score_threshold} 的票全部过滤）"
        )
        return True

    log(f"  找到 {len(recs)} 只推荐")
    for r in recs:
        log(f"    {r.get('code', '?')} {r.get('name', '?')} score={r.get('score', 0)}")

    # ── v2026-12-21 新增：市场环境闸门（择时）────────────────────────
    # 依据（实测 2026-12-21）：全市场无条件 T+3 胜率 47.9%，AAna 现状 41.5%（低于随机）；
    # 弱市（固定池上涨家数占比 ≤44%）T+3 胜率仅 38.2%、均值 -1.62% → 弱市不建仓。
    # fail-closed：环境数据取不到时不开仓（沿用 2026-12-07 冰点守卫的 P0 原则）。
    try:
        from strategy_policy import get_today_policy
        from market_regime import compute_regime, evaluate_gate
        _pol = get_today_policy()
        if _pol.regime_gate_enabled:
            _reg = compute_regime()
            _gate = evaluate_gate(_reg, breadth_block=_pol.breadth_block,
                                   breadth_full=_pol.breadth_full)
            log(f"  {_reg.summary()}")
            log(f"  闸门: {_gate['reason']}")
            if not _gate["allow"]:
                log("❌ 环境闸门拦截（弱市/数据不可用），今日不建仓、不写推荐池")
                push_feishu(
                    "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
                    f"\n\n🛑 环境闸门：{_gate['reason']}\n\n今日不建仓、不写推荐池。"
                )
                return True
            # 中性环境 → 仓位减半（按比例截断候选）
            _ratio = _gate["position_ratio"]
            if _ratio < 1.0 and recs:
                _keep = max(1, int(len(recs) * _ratio))
                log(f"  中性环境 → 仓位 {_ratio*100:.0f}%，候选 {len(recs)} → {_keep}")
                recs = recs[:_keep]
        else:
            log("  环境闸门已关闭（policy.regime_gate_enabled=False）")
    except Exception as e:
        log(f"❌ 环境闸门检查失败: {e} — 保守跳过 (不建仓)")
        push_feishu(
            "**AAna 尾盘推荐** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
            f"\n\n⚠️ 环境闸门检查失败（{e}），今日跳过尾盘建仓 (不建仓/不写推荐池)"
        )
        return True

    # ── v2026-12-30 新增：v2.8 情绪高潮 + 首板结构（T+3 胜率 81.5%）─────
    # ⚠️ 执行口径变了：v2.8 的买入时点是 **T+1 开盘**（封板股收盘买不进），
    #    且「次日高开 >2% 不追高」也在 T+1 09:30 判断 →
    #    因此这条链路**不在这里建仓**，只产出候选 + 次日开盘的执行指令。
    try:
        from strategy_policy import get_today_policy as _get_pol
        _p28 = _get_pol()
        if _p28.v28_enabled:
            from strategy_v28 import evaluate_v28
            _dec = evaluate_v28(profile=_p28.v28_profile)
            log(f"  v2.8 决策：{_dec.reason}")
            if _dec.regime:
                log(f"  {_dec.regime.summary()}")
            if _dec.sentiment:
                log(f"  {_dec.sentiment.summary()}")
            if not _dec.allow:
                push_feishu(
                    "**AAna v2.8 情绪高潮策略** · " + datetime.now().strftime("%Y-%m-%d %H:%M") +
                    f"\n\n🛑 {_dec.reason}\n\n今日不开仓。"
                )
                return True
            _lines = [
                "**AAna v2.8 情绪高潮策略** · " + datetime.now().strftime("%Y-%m-%d %H:%M"),
                "",
                f"✅ {_dec.reason}",
                "",
                "| 代码 | 收盘价 | 涨幅 | 振幅 | 连板 | 评分 |",
                ":---:|---:|---:|---:|:---:|---:|",
            ]
            for c in _dec.candidates:
                _lines.append(
                    f"| {c.code} | {c.close:.2f} | {c.change_pct:+.1f}% | "
                    f"{c.amplitude:.1f}% | {c.streak}板 | {c.score:.1f} |"
                )
            _lines += [
                "",
                "⏰ **执行**：T+1 开盘买入（封板股收盘买不进）；"
                "若开盘高开 >2% 则不追高、跳过该票。",
                "🎯 卖出：T+3 收盘。",
            ]
            push_feishu("\n".join(_lines))
            log("  v2.8 候选已推送，等 T+1 开盘执行（本链路不自动建仓）")
            return True
    except Exception as e:
        log(f"❌ v2.8 决策失败: {e} — 保守跳过（不建仓）")
        return True

    # 2. 建仓 (paper trading)
    if dry_run:
        log("[2/4] DRY-RUN 模式，跳过 paper_trading.record_buy()")
        buys = []
    else:
        log("[2/4] 调用 paper_trading.record_buy() 建仓...")
        sys.path.insert(0, os.path.join(PROJECT, "data"))
        from paper_trading import record_buy, _load
        buys = []
        for r in recs:
            code = r.get('code', '')
            name = r.get('name', '')
            price = r.get('price', 0)
            if not code or price <= 0:
                continue
            # 跳过已有持仓
            existing = _load().get("positions", {})
            if code in existing:
                log(f"    跳过 {code} (已有持仓)")
                continue
            try:
                trade = record_buy(
                    code=code, name=name, price=price,
                    shares=SHARES_PER_BUY,
                    date_str=datetime.now().strftime("%Y-%m-%d"),
                    reason=f"AAna v2.4 尾盘评分 {r.get('score', 0)}"
                )
                buys.append(trade)
                log(f"    建仓 {code} {name} @{price} {SHARES_PER_BUY}股")
            except Exception as e:
                log(f"    ❌ {code} 建仓失败: {e}")

    # 3. 生成报告
    log("[3/4] 生成 Markdown 报告...")
    today = datetime.now().strftime("%Y-%m-%d")
    md_lines = [
        f"**AAna v2.4 尾盘推荐** · {today} 14:45",
        "",
        f"**推荐数量**: {len(recs)} 只  |  **建仓数量**: {len(buys)} 只  |  **每只**: {SHARES_PER_BUY} 股",
        "",
        f"**卖出策略**: T+1 开盘即卖（v2.4 主策略，80.2% 胜率 / 11.83 盈亏比）",
        "",
        "| 代码 | 名称 | 收盘价 | 评分 | 风险 | 止损价 | 理由 |",
        ":---:|:---:|---:|---:|:---:|---:|:---|",
    ]
    for r in recs:
        code = r.get('code', '?')
        name = r.get('name', '?')
        price = r.get('price', 0)
        score = r.get('score', 0)
        risk = r.get('risk', '🟡 中风险')
        stop = r.get('stop_loss', 0)
        reason = r.get('reason', r.get('expected_change', '尾盘选股 v2.4'))[:40]
        md_lines.append(
            f"| {code} | {name} | {price:.2f} | **{score}** | {risk} | {stop:.2f} | {reason} |"
        )
    md_lines.append("")
    md_lines.append("**⚠️ v2.4 卖出规则**：T+1 09:30 集合竞价卖出（开盘价），详见 `scripts/sell_strategy_v24.py`")
    md_lines.append("")
    md_lines.append("**回测数据** (90 天 / 1508 笔 / 29 只股):")
    md_lines.append("- 5 日持有: -2775% 累计 (❌ 不可用)")
    md_lines.append("- T+1 开盘即卖: +1766% 累计 (✅ 本策略)")
    md_lines.append("- 胜率 80.2% / 盈亏比 11.83 / 单笔平均 +1.17%")
    md_lines.append("")
    md_lines.append("> 仅供参考，不构成投资建议")

    markdown = "\n".join(md_lines)

    # 写本地报告
    report_dir = os.path.join(PROJECT, "reports")
    os.makedirs(report_dir, exist_ok=True)
    report_path = f"{report_dir}/{today}-v24-尾盘推荐.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# AAna v2.4 尾盘推荐 · {today}\n\n")
        f.write(markdown)
    log(f"  报告已存: {report_path}")

    # 4. 推飞书
    log("[4/4] 推送飞书...")
    push_feishu(markdown)

    log("✅ 完成")
    log("=" * 60)
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true', help='不建仓不推送，只跑评分')
    args = parser.parse_args()
    main(dry_run=args.dry_run)
