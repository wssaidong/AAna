"""Regression tests for A-stock afterhours report correctness."""
from pathlib import Path
import importlib.util


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_afterhours.py"
spec = importlib.util.spec_from_file_location("run_afterhours", SCRIPT)
assert spec is not None and spec.loader is not None
run_afterhours = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_afterhours)


def test_parse_top10_stops_at_next_h3_and_deduplicates(tmp_path, monkeypatch):
    """Top10 解析边界（### 小节遇到同级标题即停 + 按代码去重）。

    ⚠️ v1.42 修订: 该测试原调用 `parse_top10_with_baseline()`，但 v1.41 起
    该函数已变成 `resolve_candidate_pool()` 的**兼容包装**（走 git 历史回捞
    + 腾讯日K 重建 baseline）→ 测试会真的打网络，且拿回的 baseline 是日K
    重建值而非报告列里的值 → 断言必然失败，且**测的不再是解析逻辑**。
    解析语义属于纯函数 `parse_top10_content()`，本测试改为直接测它。
    """
    report = tmp_path / "2026-08-04-选股报告.md"
    report.write_text(
        """### 🏆 重点关注 Top 10
| 排名 | 股票 | 代码 | 涨跌幅 |
| 1 | 📊甲 | 600001 | +4.00% |
| 2 | 📊乙 | 600002 | +3.00% |
| 3 | 📊甲重复 | 600001 | +4.00% |
### 🚀 强势股
| 股票 | 代码 | 涨跌幅 |
| 📊丙 | 600003 | +9.99% |
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))

    assert run_afterhours.parse_top10_content(
        report.read_text(encoding="utf-8")
    ) == [
        ("600001", "甲", 4.0),
        ("600002", "乙", 3.0),
    ]


def test_market_feature_distinguishes_tail_surge_from_tail_drop():
    surge = [("创业板指", -1.52, 5.64, 7.16)]
    drop = [("创业板指", 1.12, -3.23, -4.35)]

    assert "假平稳真急涨" in run_afterhours.classify_market_feature(
        3.33, 0.33, 5.64, 4.09, surge
    )
    assert "假突破后尾盘跳水" in run_afterhours.classify_market_feature(
        -1.71, 0.07, -3.23, -2.26, drop
    )


def test_previous_nonempty_hot_day_skips_empty_natural_yesterday(monkeypatch):
    calls = []

    def fake_hot(day):
        calls.append(day)
        if day == "2026-08-03":
            return []
        if day == "2026-08-02":
            return [{"code": "600001"}]
        return []

    monkeypatch.setattr(run_afterhours, "ths_hot", fake_hot)

    day, rows = run_afterhours.previous_nonempty_hot_day("2026-08-04")
    assert day == "2026-08-02"
    assert rows == [{"code": "600001"}]
    assert calls == ["2026-08-03", "2026-08-02"]


def test_dry_run_does_not_overwrite_report(tmp_path, monkeypatch):
    existing = tmp_path / "2026-08-04-盘后战报.md"
    existing.write_text("keep-me", encoding="utf-8")
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(run_afterhours, "generate_full_report", lambda _: ("preview", "new"))
    monkeypatch.setattr(
        run_afterhours.sys,
        "argv",
        ["run_afterhours.py", "2026-08-04", "--dry"],
    )

    run_afterhours.main()

    assert existing.read_text(encoding="utf-8") == "keep-me"


def _minimal_indices():
    return {
        "sh000001": {"current": 3822.28, "change_pct": 0.33},
        "sz399001": {"current": 13885.71, "change_pct": 3.25},
        "sz399006": {"current": 3488.97, "change_pct": 5.64},
        "sz399005": {"current": 8510.13, "change_pct": 2.68},
        "sz399300": {"current": 4600.93, "change_pct": 1.27},
        "sh000688": {"current": 1616.36, "change_pct": 4.09},
    }


def test_feishu_first_line_exposes_generation_and_target_close_time():
    md = run_afterhours.format_feishu(
        "2026-08-04", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 0.33, 5.64, 4.09, [], 0,
    )

    first_line = md.splitlines()[0]
    assert "生成时间" in first_line
    assert "目标交易日 2026-08-04 15:00 收盘" in first_line


def test_candidate_stats_include_baseline_continuation_and_core_alpha():
    hit_rows = [
        ("600001", "甲", 4.0, 1.0, -3.0),
        ("600002", "乙", 5.0, -1.0, -6.0),
    ]
    md = run_afterhours.format_feishu(
        "2026-08-04", _minimal_indices(), ["AI应用"], {"AI应用": 2}, {},
        hit_rows, [hit_rows[0]], [hit_rows[1]], 0.0, 1.0, -1.0,
        0.33, 5.64, 4.09, [], 10,
    )

    assert "baseline均值：+4.50%" in md
    assert "2/2 负延续" in md
    assert "vs 四大核心指数均值 +3.33% 超额：**-3.33pp**" in md


def test_final_report_has_no_internal_filesystem_path():
    gap_md = (
        "\n⚠️ **数据口径警示**\n"
        "> 数据源：/Users/cai/code/AAna/reports/2026-08-04/盘中/"
        "2026-08-04_1445_尾盘分析.md（共 4/6 指数）\n"
    )
    md = run_afterhours.format_feishu(
        "2026-08-04", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 0.33, 5.64, 4.09, [], 0, gap_md,
    )

    assert "/Users/cai/" not in md
    assert "2026-08-04_1445_尾盘分析.md" in md


# ── 2026-10-21 v1.28 回归测试（三个生产 bug 修复）────────────────────────

def test_industry_bottom_is_worst_first_not_best_first(monkeypatch):
    """东财行业榜：涨幅榜降序、跌幅榜升序（最差在前）。

    2026-10-21 生产 bug：push2 不带 fid=f3 时按板块代码序返回，
    战报"涨幅 Top5"显示的全是负数、"跌幅 Bottom5"全是正数 —— 标签与内容相反。
    """
    from scripts import data_sources as ds
    import requests as _rq

    order = [
        {"f3": -3.0, "f14": "甲", "f12": "BK1", "f104": 1, "f105": 9,
         "f136": 1.0, "f140": "x"},
        {"f3": 5.0, "f14": "乙", "f12": "BK2", "f104": 9, "f105": 1,
         "f136": 5.0, "f140": "y"},
        {"f3": -1.0, "f14": "丙", "f12": "BK3", "f104": 4, "f105": 6,
         "f136": 2.0, "f140": "z"},
    ]

    def fake_get(url, params=None, headers=None, timeout=None):
        return type("R", (), {"json": lambda self: {"data": {"total": 3, "diff": order}}})()

    monkeypatch.setattr(_rq, "get", fake_get)
    res = ds.industry_comparison(top_n=10)

    top_pcts = [r["change_pct"] for r in res["top"]]
    bottom_pcts = [r["change_pct"] for r in res["bottom"]]
    assert top_pcts == sorted(top_pcts, reverse=True), f"涨幅榜未降序: {top_pcts}"
    assert bottom_pcts == sorted(bottom_pcts), f"跌幅榜未升序: {bottom_pcts}"
    assert res["top"][0]["name"] == "乙"
    assert res["bottom"][0]["name"] == "甲"


def test_industry_comparison_requests_fid_f3_and_paginates(monkeypatch):
    """必须带 fid=f3（按涨跌幅排序）且按 total 分页拉全 496 个板块。"""
    from scripts import data_sources as ds
    import requests as _rq

    seen_params = []

    def fake_get(url, params=None, headers=None, timeout=None):
        seen_params.append(params)
        pn = int(params["pn"])
        # 第 1 页 100 条，第 2 页 50 条，total=150
        n = 100 if pn == 1 else 50
        diff = [{"f3": float(i), "f14": f"P{pn}_{i}", "f12": f"BK{pn}{i}",
                 "f104": 1, "f105": 1, "f136": 0.0, "f140": "L"} for i in range(n)]
        return type("R", (), {"json": lambda self: {"data": {"total": 150, "diff": diff}}})()

    monkeypatch.setattr(_rq, "get", fake_get)
    res = ds.industry_comparison(top_n=5)

    assert all(p.get("fid") == "f3" for p in seen_params), "缺 fid=f3 会导致榜单顺序错位"
    assert len({p["pn"] for p in seen_params}) == 2, "未按 total 分页拉全"
    assert res["total"] == 150
    assert res["fetched"] == 150
    assert res["universe"] == 150
    # top 是涨幅榜前 5，bottom 是跌幅榜前 5（最差在前）
    assert res["top"][0]["change_pct"] == 99.0
    assert res["bottom"][0]["change_pct"] == 0.0


def test_gap_alert_matches_short_index_label():
    """盘中报告写 "| 创业板 |" 时也要能解析（旧代码只认 "创业板指"）。"""
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "盘中.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(
                "| 指数 | 涨跌 |\n|---|---|\n"
                "| 上证指数 | 🟢 -0.26% |\n"
                "| 深证成指 | 🟢 -0.96% |\n"
                "| 创业板 | 🟢 -1.81% |\n"
                "| 科创50 | 🟢 -2.58% |\n"
            )
        indices = {
            "sh000001": {"change_pct": -0.60}, "sz399001": {"change_pct": -0.82},
            "sz399006": {"change_pct": -1.62}, "sz399005": {"change_pct": -0.50},
            "sz399300": {"change_pct": -0.97}, "sh000688": {"change_pct": 0.06},
        }
        md, has_alert, rows, used = run_afterhours.realtime_gap_alert(indices, [p])

    assert rows, "未抓到任何指数"
    names = [r[0] for r in rows]
    assert "创业板指" in names, f"创业板被静默跳过: {names}"
    assert len(rows) == 4, f"应抓到 4 个指数: {names}"
    assert has_alert is True
    # 科创50 -2.58% → +0.06% = +2.64pp，跨越零点
    kc = next(r for r in rows if r[0] == "科创50")
    assert abs(kc[3] - 2.64) < 0.01


def test_single_point_v_reversal_market_feature():
    """科创50 盘中 -2.58% → 收盘 +0.06%（跨越零点）应判为单点V型反转，而非"震荡"。"""
    gap_rows = [("上证指数", -0.26, -0.60, -0.34), ("深证成指", -0.96, -0.82, 0.14),
                ("创业板指", -1.81, -1.62, 0.19), ("科创50", -2.58, 0.06, 2.64)]
    feature = run_afterhours.classify_market_feature(
        -0.74, -0.60, -1.62, 0.06, gap_rows
    )
    assert "V型反转" in feature, feature
    assert "震荡" not in feature, feature


def test_small_candidate_pool_hit_rate_is_flagged():
    """上游只有 1 只时，命中率必须带 ⚠️ 前缀（v1.19/v1.24 降级评估）。"""
    hit_rows = [("600732", "爱旭股份", 1.89, 1.46, -0.43)]
    md = run_afterhours.format_feishu(
        "2026-10-21", _minimal_indices(), ["AI应用"], {"AI应用": 2}, {},
        hit_rows, hit_rows, [], 1.46, 1.46, 0.0, -0.60, -1.62, 0.06, [], 50,
    )
    assert "⚠️ 📊 **命中率：** 1/1" in md
    assert "上游 Top10 严重不完整" in md


def test_new_mover_theme_label_uses_specific_stock_tag():
    """priority 命中子串时，新晋异动标签应显示标的自身的更具体标签。

    2026-10-21 实战：利亚德 reason 含"人形机器人"，但硬编码 priority 里只有
    "机器人"（子串），旧代码输出"机器人"，丢掉了"人形机器人当日 ↓5"这一信息。
    """
    priority = ["AI应用", "算力", "半导体设备", "固态电池", "稀土永磁", "低空经济",
                "液冷服务器", "PCB概念", "先进封装", "MLCC", "存储芯片", "机器人",
                "商业航天", "数字科技", "央企", "一季报增长", "创新药", "可控核聚变",
                "分红", "黄金"]

    # 利亚德: reason 含"人形机器人"，priority 只命中子串"机器人" → 应显示"人形机器人"
    assert run_afterhours.resolve_theme_label(
        "物理AI+数据+人形机器人+Micro LED", priority) == "人形机器人"
    # 慧辰股份: priority 命中"AI应用"，自身标签也是"AI应用"
    assert run_afterhours.resolve_theme_label(
        "数据要素+数据分析+具身智能+AI应用", priority) == "AI应用"
    # 新题材未命中 priority → 取首个非 ST 标签
    assert run_afterhours.resolve_theme_label(
        "AI智能体+DeepSeek投资", priority) == "AI智能体"
    # ST板块 标签要被跳过
    assert run_afterhours.resolve_theme_label(
        "ST板块+重组", priority) == "重组"
    # 无标签 → None
    assert run_afterhours.resolve_theme_label("", priority) is None


# ── 2026-10-28 v1.31 回归测试（冰点守卫空池 + 成长领涨型）────────────────

def test_empty_premarket_pool_is_not_replaced_by_intraday_rerun(monkeypatch, tmp_path):
    """盘前版存在但 Top10 为空（冰点守卫 0 推荐）时，**必须返回空池**。

    2026-10-28 生产 bug：git 历史里 08:02 盘前版存在但 Top10 为空
    （冰点守卫短路，属设计行为）。旧实现 `if rows:` 把空表版本静默跳过，
    最终回落到 09:37 开盘后重跑版的 7 只池并标注"盘前口径"，
    战报输出虚假的"命中率 7/7 = 100.0% / vs 上证超额 +4.29pp"。
    """
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    # 工作区 = 开盘后重跑版（有 7 行，intraday 口径）
    (tmp_path / "2026-10-28-选股报告.md").write_text(
        "### 🏆 重点关注 Top 10\n"
        "| 排名 | 股票 | 代码 | 涨跌幅 |\n"
        "| 1 | 📊甲 | 600001 | +2.79% |\n"
        "| 2 | 📊乙 | 000002 | +1.92% |\n",
        encoding="utf-8",
    )
    # git 历史：盘前版存在但 Top10 为空 → found_prev_close=True, rows=[]
    monkeypatch.setattr(
        run_afterhours, "_git_history_premarket_top10",
        lambda d: ([], "abc1234", True),
    )
    monkeypatch.setattr(
        run_afterhours, "_git_head_top10_with_semantics", lambda d: ([], "unknown")
    )
    monkeypatch.setattr(
        run_afterhours, "_parse_top10_from_deep_analysis", lambda d: []
    )

    rows, source, note, sem = run_afterhours.resolve_candidate_pool("2026-10-28")

    assert rows == [], f"空盘前池不应回落到开盘后重跑版: {rows}"
    assert "空表" in source, source
    assert "Top10 为空" in note, note
    assert sem == "prev_close"


def test_empty_premarket_pool_reports_design_not_fault():
    """空池（冰点守卫）应标注"设计行为"，不能写成"上游报告缺失"。"""
    note = ("⚠️ 上游盘前版选股报告（git commit abc1234）**Top10 为空** —— "
            "冰点守卫短路（情绪冰点/仓位 10%/停止交易）时**有意**输出 0 推荐，"
            "属**设计行为**而非数据故障。")
    md = run_afterhours.format_feishu(
        "2026-10-28", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 0.91, 3.40, 2.45, [], 73,
        pool_note=note,
    )
    assert "上游冰点守卫短路（0 推荐·设计行为）" in md
    assert "上游报告缺失" not in md
    assert "无候选池命中率评估" in md


def test_growth_leading_market_feature_detected():
    """主板滞涨 + 成长集体走强，应判"成长领涨型"而非"震荡"。

    2026-10-28 实战：上证 +0.91% / 创业板 +3.40% / 科创50 +2.45%。
    旧代码只在 sh_pct > 1.5 时给"强势行情"，主板滞涨日一律回落成"震荡"，
    并给出方向完全相反的"央企/红利对冲"建议。
    """
    feature = run_afterhours.classify_market_feature(
        2.20, 0.91, 3.40, 2.45, [], other_5_avg=1.77
    )
    assert "成长领涨" in feature, feature
    assert "震荡" not in feature, feature

    # 普涨日（上证也 > 1.5%）仍走"强势行情"，不能被成长领涨层抢走
    broad = run_afterhours.classify_market_feature(
        2.50, 2.20, 3.40, 2.45, [], other_5_avg=2.50
    )
    assert broad == "📈 强势行情", broad


def test_growth_leading_day_defense_advice_not_red_hedge():
    """成长领涨日的防御建议不能是"央企/红利对冲"（当日红利全线下跌）。"""
    md = run_afterhours.format_feishu(
        "2026-10-28", _minimal_indices(), ["半导体"], {"半导体": 3}, {},
        [], [], [], 0, 0, 0, 0.91, 3.40, 2.45, [], 73,
    )
    assert "成长领涨型" in md
    assert "红利仅作低位观察而非对冲盘" in md
    assert "央企/红利股作为底仓对冲" not in md


def test_t1_closed_loop_section_rendered_when_pool_empty():
    """当日池为空时必须补 T+1 闭环段（否则战报失去与盘前情报的闭环）。"""
    t1 = {
        "rows": [("600085", "同仁堂", 1.95, 2.10, 0.15),
                 ("603883", "老百姓", 1.89, -0.50, -2.39)],
        "hits": 1, "n": 2, "hit_rate": 50.0, "avg": 0.80, "alpha_sh": -0.11,
        "avg_baseline": 1.92, "neg_continuation": 1,
        "best": ("600085", "同仁堂", 1.95, 2.10, 0.15),
        "worst": ("603883", "老百姓", 1.89, -0.50, -2.39),
        "prev_date": "2026-10-27",
    }
    md = run_afterhours.format_feishu(
        "2026-10-28", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 0.91, 3.40, 2.45, [], 73, t1=t1,
    )
    assert "T+1 闭环复核（2026-10-27 盘前池 → 2026-10-28 收盘）" in md
    assert "📊 **T+1 命中率：** 1/2 = 50.0%" in md
    assert "不代表今日新推荐" in md
    # 当日池为空时不应出现虚假的当日命中率
    assert "📊 **命中率：**" not in md


def test_t1_pool_evaluation_uses_today_close(monkeypatch):
    """T+1 评估必须用今日收盘涨跌与 baseline 做差（真实 T+1，不是自指）。"""
    monkeypatch.setattr(
        run_afterhours, "tencent_quote",
        lambda codes: {"sh600085": {"change_pct": 2.10},
                       "sh603883": {"change_pct": -0.50}},
    )
    rows = [("600085", "同仁堂", 1.95), ("603883", "老百姓", 1.89)]
    res = run_afterhours.evaluate_t1_pool(rows, "2026-10-27", _minimal_indices())

    assert res["n"] == 2
    assert res["hits"] == 1
    assert abs(res["avg"] - 0.80) < 0.01
    # baseline 与今日收盘比较 → delta 分别为 +0.15 / -2.39
    deltas = sorted(r[4] for r in res["rows"])
    assert abs(deltas[0] - (-2.39)) < 0.01
    assert abs(deltas[1] - 0.15) < 0.01
    assert res["prev_date"] == "2026-10-27"


def test_send_feishu_skipped_in_cron_auto_delivery(monkeypatch, capsys):
    """cron 自动投递环境下必须跳过手动 lark-cli 推送（避免重复消息）。

    2026-10-26 实战：本 cron 的回复由 Hermes 自动投递到 origin chat，
    脚本再手动推一遍 → 两条内容相同的战报。
    """
    import sys as _sys
    sent = []
    fake_lark = type("M", (), {
        "push_markdown": staticmethod(lambda md, user_id=None, **kw:
                                       sent.append(md) or (True, "ok")),
    })()
    monkeypatch.setitem(_sys.modules, "lark_push", fake_lark)
    monkeypatch.setenv("HERMES_CRON_AUTO_DELIVERY", "1")

    run_afterhours.send_feishu("body")

    assert sent == [], "cron 自动投递环境不应手动推送"
    assert "跳过飞书手动推送" in capsys.readouterr().out

    # AANA_FORCE_FEISHU=1 时强制推送
    monkeypatch.setenv("AANA_FORCE_FEISHU", "1")
    run_afterhours.send_feishu("body")
    assert sent == ["body"], "强制推送未生效"


def test_growth_collective_dump_layer7_detected():
    """v1.27 第七层「主板稳态 + 成长方向集体杀跌」必须有检测层。

    changelog v1.27 只写了检测条件（kc50/cyb 双破 -3%，主板未破），
    代码此前从未实现。2026-10-29 实战（创业板 -4.45% / 科创50 -4.27%、
    其余 4 指数未破 -3%）落在这个盲区。
    """
    # 成长双破 -3%，主板 4 指数全部 > -3% → 第七层
    feature = run_afterhours.classify_market_feature(
        -1.85, -0.85, -4.45, -4.27, [],
        other_idx_pcts=[-0.85, -1.10, -0.60, -0.90],
    )
    assert "成长方向集体杀跌" in feature, feature

    # 主板也破 -3%（普跌）→ 不能叫"主板稳态"
    broad = run_afterhours.classify_market_feature(
        -3.20, -3.10, -4.45, -4.27, [],
        other_idx_pcts=[-3.10, -3.50, -2.80, -3.00],
    )
    assert "主板稳态" not in broad, broad

    # 与模式⑤双层嵌套：4 核心均值破 -3% 由成长拖累造成（主板 4 指数未破 -3%）
    # → 模式⑤（外层）+ 第七层（内层结构）两个标签都要有
    nested = run_afterhours.classify_market_feature(
        -3.68, -1.00, -6.50, -6.00, [],
        other_idx_pcts=[-1.00, -1.20, -1.00, -1.10],
    )
    assert "模式⑤" in nested and "成长方向集体杀跌" in nested, nested


def test_pool_attribution_rendered_in_feishu():
    """候选池偏差归因必须出现在战报里（skill 交付物 #2）。"""
    hit_rows = [("603683", "海兴电力", 4.99, -6.20, -11.19),
                ("002242", "九阳股份", 4.62, -1.20, -5.82),
                ("000810", "创新维", 4.88, -7.30, -12.18),
                ("001233", "华兰生物", 4.74, 9.95, 5.21)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    md = run_afterhours.format_feishu(
        "2026-10-29", _minimal_indices(), ["医药"], {"医药": 3}, {},
        hit_rows, positives, negatives,
        avg, 9.95, -4.90, -0.85, -4.45, -4.27, [], 73,
        pool_mode="⑩-h", pool_label="模式⑩-h 极端情绪日 + 昨日+5%追高 + 全天单边杀跌",
        pool_attr="候选池 1/4 命中、整体均值 -4.04%（破 -3%）",
        pool_industries={"603683": "电网设备", "002242": "家电行业"},
    )
    assert "偏差归因" in md
    assert "⑩-h" in md
    assert "电网设备" in md  # 行业暴露行


def test_pool_failure_mode_10h_classified():
    """2026-10-29 实战形态: 25%命中 + 均值破 -3% + baseline +5% → 必须判 ⑩-h。"""
    hit_rows = [("603683", "海兴电力", 4.99, -9.90, -14.89),
                ("002242", "九阳股份", 4.62, -6.20, -10.82),
                ("000810", "创新维", 4.88, -8.30, -13.18),
                ("001233", "华兰生物", 4.74, 9.95, 5.21)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    # 注意 gap = |avg_pos| + |avg_neg| —— ⑧ 分支要求 gap < 10（高Beta特征），
    # ⑩-h 是"破 -3% + 追高"，要避免正负差距大到落进 ⑧。
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 9.95, -8.13,
        sh_pct=-0.85, market_avg=-3.20,
        tail_dive=False, in_hot_count=1, hot_count=73,
    )
    assert mode == "⑩-h", (mode, label)
    assert "全天单边杀跌" in label or "追高" in label, label
    assert "无 ≥3.5pp 尾盘跳水" in attr, attr
    # 极端情绪日 → 归因必须带大盘层
    assert "模式⑤" in attr, attr
    # 样本 N=4 < 5 → 必须降级标注
    assert "置信度低" in attr, attr


# ── v1.39（2026-11-12 实战）: 非极端情绪日的"池子局部崩盘"被误标成 ⑤ 系统性崩盘 ──

def test_pool_failure_mode_10j_pool_local_crash_not_systemic():
    """2026-11-12 实战形态: 候选池 2/10 命中、均值 -4.44%（破 -3%）、
    baseline 均值 +3.73%（未达追高门槛）、**大盘四大核心均值仅 -1.01%
    （科创50 还 +0.73%）** → 旧代码落 ⑤ 分支，标签写死
    "系统性崩盘（大盘系统性风险 + 题材错配）"，与归因正文自相矛盾
    （正文说"主因是大盘系统性风险"——但大盘没崩；又说"非题材错配"
    ——但标签里写着"题材错配"）。必须判 **⑩-j** 且**不得**出现
    "系统性崩盘"标签与"题材错配"预判。"""
    # 当日真实收盘: 001283 -7.73 / 002472 -5.67 / 000888 -2.93 / 603337 -9.49
    # 002553 -2.74 / 002979 -7.61 / 603009 -3.98 / 002911 +0.86 / 002009 -6.28 / 603990 +1.22
    hit_rows = [("001283", "豪鹏科技", 3.29, -7.73, -11.02),
                ("002472", "双环传动", 3.82, -5.67, -9.49),
                ("000888", "峨眉山Ａ", 3.22, -2.93, -6.15),
                ("603337", "杰克科技", 3.21, -9.49, -12.70),
                ("002553", "南方精工", 4.07, -2.74, -6.81),
                ("002979", "雷赛智能", 4.02, -7.61, -11.63),
                ("603009", "北特科技", 3.32, -3.98, -7.30),
                ("002911", "佛燃能源", 4.65, 0.86, -3.79),
                ("002009", "天奇股份", 3.48, -6.28, -9.76),
                ("603990", "麦迪科技", 4.24, 1.22, -3.02)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "001283", "themes": ["机器人"]},
              {"code": "002472", "themes": ["机器人"]},
              {"code": "603337", "themes": ["机器人"]},
              {"code": "002553", "themes": ["机器人"]},
              {"code": "002979", "themes": ["机器人"]},
              {"code": "603009", "themes": ["机器人"]},
              {"code": "002009", "themes": ["机器人"]},
              {"code": "603990", "themes": ["机器人"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 1.04, -5.80,
        sh_pct=-0.67, market_avg=-1.01,          # 大盘没崩
        tail_dive=False, in_hot_count=0, hot_count=37,
        theme_overlap_count=8, theme_overlap_detail=detail,
    )
    assert mode == "⑩-j", (mode, label)
    assert "系统性崩盘" not in label, label
    # 大盘未崩 → 不得预判"题材错配"（题材错配断言由证据分支生成）
    assert "题材错配" not in label, label
    # 归因必须显式说明大盘未崩 + 非系统性崩盘
    assert "未崩" in attr, attr
    assert "非系统性崩盘" in attr, attr
    # 组间拆分数字必须出现在归因里（当日实测: 命中组 -5.29% vs 未命中组 -1.04%）
    assert "-5.29%" in attr, attr
    assert "-1.04%" in attr, attr
    # 大盘层模式⑤后缀不得误加（extreme=False）
    assert "大盘层" not in attr, attr


def test_pool_failure_mode_5_label_only_on_true_extreme_day():
    """真·极端情绪日（四大核心均值 < -3%）仍判 ⑤，但标签不得再写死"题材错配"
    （v1.37 起"题材错配"必须由证据分支决定）。"""
    hit_rows = [("603683", "海兴电力", 1.49, -9.90, -11.39),
                ("002242", "九阳股份", 1.62, -6.20, -7.82),
                ("000810", "创新维", 1.88, -8.30, -10.18),
                ("001233", "华兰生物", 1.74, -5.00, -6.74),
                ("600056", "第三药", 1.55, -4.00, -5.55)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 0, -6.68,
        sh_pct=-3.20, market_avg=-3.50,          # 真·极端情绪日
        tail_dive=False, in_hot_count=0, hot_count=52,
    )
    assert mode == "⑤", (mode, label)
    assert "系统性崩盘" in label, label
    # v1.39: 标签不再写死"题材错配"
    assert "题材错配" not in label, label


# ── v1.33（2026-11-02 实战）: 盘前池空表未被 git 提交 → 虚假 100% 命中率 ──────

_EMPTY_DEEP_ANALYSIS = """# 深度分析 — 2026-11-02 (周一交易日盘前 · 冰点快照延续 · 0 推荐 · 空仓观望)

## 一、报告确认

| 项 | 值 |
|---|---|
| 采用报告 | **reports/2026-11-02-选股报告.md** (5464 字节, 2026-11-02T08:03:31 盘前版) |
| 采用报告 Top10 表 | ⛔ **0 只 (空表)** — 解析器正确排除 |
| 候选池 | **空 (0 只)** — 无标的可评分 |
| 链路状态 | is_ice_point=True 短路, 情绪 20 冰点 / 仓位 10% / 停止交易 |

## 二、候选池: 0 只 — 盘前报告空表 + 冰点守卫延续 (单一真源判定)

- P0 冰点守卫 (`check_ice_point_guard`): 情绪 20(冰点) · 仓位 10% · **is_ice_point=True**,
  短路原因 "情绪=冰点/仓位=10%"。
- 11-02 盘前报告 Top10 空表 = 冰点守卫短路设计行为。

## 三、逐股基本面

N/A — 候选池 0 只。
"""

_POPULATED_DEEP_ANALYSIS = """# 深度分析 — 2026-10-29 (周四交易日盘前 · 候选池 4 只)

## 一、报告确认

| 项 | 值 |
|---|---|
| 候选池 | **4 只** — 晶华新材 603683 / 九阳股份 002242 / 创维数字 000810 / 海安集团 001233 |

## 二、市场环境与守卫

盘前情绪偏暖, 冰点守卫未触发。
"""

# ⚠️ 2026-11-03 实战: 池表所在二级标题按日改名, 且**前一节还有一张同含"代码"
# 列的"昨日复核"表**(列名是"收盘/实收"而非基准日"涨跌")。旧实现只认"候选池"
# 标题 → 整张池表漏解析; 若只改成"任意含代码的表" → 会误取昨日复核表。
# 这里同时锁两条: (1) 新标题"逐股深度评分"必须能回捞; (2) 昨日复核表不得混入。
_RENAMED_SECTION_DEEP_ANALYSIS = """# 深度分析 — 2026-11-03 (周二交易日盘前 · 候选池 5 只)

## 一、报告确认

| 项 | 值 |
|---|---|
| 采用报告 Top10 表 | **5 只** (原始数据行 5 行) |

## 二、昨日 (11-02) 尾盘深度 Top5 当日实现复核 (11-02 收盘, 腾讯快照)

| 深度分 | 股票 | 代码 | 11-02 实收 | vs 大盘均 +1.34% | 快照日 |
|---|---|---|---|---|---|
| 60.0 中性 | 妙可蓝多 | 600882 | **+6.04%** | ✅ 胜 +4.70pp | 20261102 |

## 三、逐股深度评分 (技术50% + 基本面30% + 估值20%, 含失真修正 v1)

| 深度分 | 股票 | 代码 | 现价 | 11-02 涨跌 | 技术/55 | 基本面/30 | 估值/15 | 状态 |
|---|---|---|---|---|---|---|---|---|
| **85.6 买入** | **西麦食品** | **002956** | ¥20.25 | **+6.69%** (#2) | 48 | **26** | 12 | 未破 |
| 62.7 中性 | 力鼎光电 | 605118 | ¥37.20 | +6.99% (#1) | 36 | 26 | 3 | 未破 |
| 51.6 中性 | 汇顶科技 | 603160 | ¥59.96 | +5.69% (#3) | 48 | 0 | 6 | 未破 |
"""


def test_pool_table_parsed_when_section_renamed_from_candidate_pool(
    monkeypatch, tmp_path
):
    """池表二级标题改名后仍须回捞 (11-03 实战: "候选池" → "逐股深度评分")。

    2026-11-03 生产 bug: 08:03 盘前版选股报告从未入库 git, 而 09:37 开盘后
    重跑又覆盖了工作区那份 → 盘前池四源(工作区/HEAD/git 历史/深度分析表)
    全落空, 盘后战报输出"三源均无候选池", 真实 5 只盘前池被整个丢弃。
    根因: _parse_top10_from_deep_analysis 只认"候选池"标题, 漏掉新标题。
    """
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    (tmp_path / "2026-11-03-深度分析.md").write_text(
        _RENAMED_SECTION_DEEP_ANALYSIS, encoding="utf-8"
    )
    rows = run_afterhours._parse_top10_from_deep_analysis("2026-11-03")
    codes = [r[0] for r in rows]
    assert codes == ["002956", "605118", "603160"], rows
    # 基准日涨跌幅 (prev_close 口径), 不是现价也不是昨日复核表的实收
    assert rows[0][2] == 6.69, rows


def test_pool_table_excludes_yesterday_review_table(monkeypatch, tmp_path):
    """池表回捞不得混入"昨日复核"表 (列名是收盘/实收, 非基准日涨跌)。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    (tmp_path / "2026-11-03-深度分析.md").write_text(
        _RENAMED_SECTION_DEEP_ANALYSIS, encoding="utf-8"
    )
    rows = run_afterhours._parse_top10_from_deep_analysis("2026-11-03")
    assert "600882" not in [r[0] for r in rows], rows


def test_resolve_candidate_pool_recovers_pool_via_renamed_deep_analysis_section(
    monkeypatch, tmp_path
):
    """端到端: 盘前池四源全落空时, 深度分析(改名章节)仍能救回 prev_close 池。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    (tmp_path / "2026-11-03-深度分析.md").write_text(
        _RENAMED_SECTION_DEEP_ANALYSIS, encoding="utf-8"
    )
    # 工作区 = 开盘后重跑版 (intraday 口径, 空表) → 口径不符必须拒绝
    (tmp_path / "2026-11-03-选股报告.md").write_text(
        "# A股选股报告 — 2026-11-03 v2.5\n\n"
        "> **生成时间：** 2026-11-03 09:37:55\n\n"
        "### 🏆 重点关注 Top 10\n\n"
        "| 排名 | 股票 | 代码 | 价格 | 涨跌幅 | 技术分 | 综合评分 |\n"
        "|:----:|:----:|:----:|:----:|:------:|:------:|:--------:|\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        run_afterhours, "_git_head_top10_with_semantics", lambda d: ([], "unknown")
    )
    monkeypatch.setattr(
        run_afterhours, "_git_history_premarket_top10", lambda d: ([], None, False)
    )

    rows, source, note, sem = run_afterhours.resolve_candidate_pool("2026-11-03")

    assert sem == "prev_close", sem
    assert len(rows) == 3, rows
    assert "深度分析" in source, source
    assert rows[0][0] == "002956", rows


def test_empty_pool_detected_from_deep_analysis_when_premarket_never_committed(
    monkeypatch, tmp_path
):
    """盘前版**从未入库 git**时，深度分析的空池声明是真源。

    2026-11-02 生产 bug：08:03 盘前版选股报告从未被 git 提交（git log 只有
    09:38 开盘后重跑版那条），于是 v1.31 的三源回捞全部落空：
      工作区=intraday 口径拒绝 / git HEAD=intraday 口径拒绝 /
      git 历史无 prev_close 版本 / 深度分析候选池**表**是空表解析 0 行
    结果回落到兜底分支，把 09:38 的 6 只当"盘前池"评估，战报输出虚假的
    「命中率 6/6 = 100.0% / vs 上证超额 +4.08pp」。
    """
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    # 工作区 = 09:38 开盘后重跑版（intraday 口径，6 只）
    (tmp_path / "2026-11-02-选股报告.md").write_text(
        "# A股选股报告 — 2026-11-02 v2.5\n\n"
        "> **生成时间：** 2026-11-02 09:38:23\n\n"
        "### 🏆 重点关注 Top 10\n\n"
        "| 排名 | 股票 | 代码 | 价格 | 涨跌幅 | 技术分 | 综合评分 |\n"
        "|:----:|:----:|:----:|:----:|:------:|:------:|:--------:|\n"
        "| 1 | 📊襄阳轴承 | 000678 | ¥18.48 | 🔴 +2.21% | 78 | **64** |\n"
        "| 2 | 📊润建股份 | 002929 | ¥50.77 | 🔴 +2.40% | 78 | **64** |\n"
        "| 3 | 📊云南白药 | 000538 | ¥54.44 | 🔴 +1.36% | 78 | **64** |\n"
        "| 4 | 📊完美世界 | 002624 | ¥10.04 | 🔴 +1.31% | 78 | **64** |\n"
        "| 5 | 📊三一重工 | 600031 | ¥17.95 | 🔴 +1.07% | 68 | **60** |\n"
        "| 6 | 📊中创智领 | 601717 | ¥14.77 | 🔴 +1.86% | 68 | **60** |\n",
        encoding="utf-8",
    )
    # 深度分析（盘前时段生成）声明空池
    (tmp_path / "2026-11-02-深度分析.md").write_text(
        _EMPTY_DEEP_ANALYSIS, encoding="utf-8"
    )
    # git 历史无盘前版本（盘前版从未入库）
    monkeypatch.setattr(
        run_afterhours, "_git_history_premarket_top10", lambda d: ([], None, False)
    )
    monkeypatch.setattr(
        run_afterhours, "_git_head_top10_with_semantics",
        lambda d: ([("000678", "襄阳轴承", 2.21)], "intraday"),
    )
    monkeypatch.setattr(
        run_afterhours, "_parse_top10_from_deep_analysis", lambda d: []
    )

    rows, source, note, sem = run_afterhours.resolve_candidate_pool("2026-11-02")

    assert rows == [], f"空盘前池不应回落到开盘后重跑版: {rows}"
    assert "空池" in source, source
    assert "设计行为" in note, note
    assert "冰点守卫" in note, note
    assert sem == "prev_close"


def test_populated_deep_analysis_is_not_mistaken_for_empty_pool(monkeypatch, tmp_path):
    """有池的日子（10-29，4 只）不能被误判为空池。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    (tmp_path / "2026-10-29-深度分析.md").write_text(
        _POPULATED_DEEP_ANALYSIS, encoding="utf-8"
    )
    is_empty, evidence = run_afterhours.detect_empty_premarket_pool_from_deep_analysis(
        "2026-10-29"
    )
    assert is_empty is False, evidence


def test_empty_pool_renders_design_behavior_not_fault():
    """空池标注必须是"冰点守卫·设计行为"，不能写成"上游报告缺失"。"""
    md = run_afterhours.format_feishu(
        "2026-11-02", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 1.08, 1.87, 3.11, [], 131,
        pool_note=(
            "⚠️ 深度分析报告（盘前时段生成）确认 2026-11-02 盘前候选池为空"
            "（冰点守卫短路，**设计行为而非数据故障**）"
        ),
    )
    assert "上游冰点守卫短路（0 推荐·设计行为）" in md
    assert "上游报告缺失" not in md
    assert "无候选池命中率评估" in md
    # 关键: 不得出现虚假的高命中率
    assert "100.0%" not in md


# ── v1.33: 成长领涨价差口径（v1.31 窄口径漏判） ──────────────────────────

def test_growth_lead_detected_by_spread_not_only_absolute_thresholds():
    """2026-11-02 实战: 科创50 +3.11% 领先上证 +1.08% 达 2.03pp。

    v1.31 窄口径 (cyb>=2.0 and kc50>=1.5 and sh<1.0) 不命中
    （创业板 +1.87% < 2.0，上证 +1.08% ≥ 1.0），战报误标"震荡"并给出
    "央企/红利股对冲"建议，而当日红利防御全线下跌 —— 方向完全相反。
    """
    feature = run_afterhours.classify_market_feature(
        1.92, 1.08, 1.87, 3.11, [], other_5_avg=1.33
    )
    assert "成长领涨型" in feature, feature


def test_growth_lead_spread_does_not_fire_on_broad_rally():
    """普涨日（科创50 与上证同步涨）不应被误判为成长领涨。"""
    feature = run_afterhours.classify_market_feature(
        2.00, 2.10, 2.30, 2.00, [], other_5_avg=2.00
    )
    assert "成长领涨型" not in feature, feature


def test_growth_lead_spread_does_not_fire_on_weak_market():
    """全市场下跌中的科创50相对抗跌，不是"结构性走强"。"""
    feature = run_afterhours.classify_market_feature(
        -1.50, -0.20, -1.00, 0.30, [], other_5_avg=-0.80
    )
    assert "成长领涨型" not in feature, feature


def test_growth_lead_advice_uses_real_industry_data_not_hardcoded_sectors():
    """成长领涨日的建议必须引用**当日真实**板块，不得写死其他日期的板块名。"""
    industry = {
        "top": [
            {"name": "影视院线", "change_pct": 9.36},
            {"name": "游戏", "change_pct": 8.91},
            {"name": "文化传媒", "change_pct": 8.31},
        ],
        "bottom": [
            {"name": "贵金属", "change_pct": -1.45},
            {"name": "银行", "change_pct": -0.83},
            {"name": "煤炭开采加工", "change_pct": -0.35},
        ],
    }
    md = run_afterhours.format_feishu(
        "2026-11-02", _minimal_indices(), ["三季报增长"], {"三季报增长": 22}, {},
        [], [], [], 0, 0, 0, 1.08, 1.87, 3.11, [], 131,
        industry=industry,
    )
    assert "影视院线" in md, md
    assert "贵金属" in md, md
    # 旧代码写死的 10-28 板块名不应出现在 11-02 的战报里
    assert "电子化学品" not in md, md


def test_gap_source_warning_trusts_same_day_intraday_snapshot(tmp_path):
    """同日 14:4x 生成的尾盘报告是可信盘中快照，不该挂"历史失真"警示。

    2026-11-02 实战: 旧代码按**文件名**一刀切警告"该源历史已连续确认失真"，
    但当日文件生成于 14:46:55（真实盘中快照，Δ 仅 0.19pp），误伤可信数据源。
    """
    src = tmp_path / "2026-11-02-尾盘选股.md"
    src.write_text(
        "# A股尾盘选股建议 — 2026-11-02 14:46\n\n"
        "> **生成时间：** 2026-11-02 14:46:55\n\n"
        "| 上证指数 | 🔴 +0.89% | 上涨 |\n",
        encoding="utf-8",
    )
    warn = run_afterhours._gap_source_warning(str(src), "2026-11-02")
    assert "历史已连续确认失真" not in warn, warn
    assert "真实盘中快照" in warn, warn


def test_gap_source_warning_flags_stale_or_undated_source(tmp_path):
    """非目标交易日 / 无生成时间字段的源必须保留失真警示。"""
    stale = tmp_path / "stale-尾盘选股.md"
    stale.write_text(
        "> **生成时间：** 2026-07-02 08:03:10\n\n| 上证指数 | 🔴 +1.18% | 上涨 |\n",
        encoding="utf-8",
    )
    warn = run_afterhours._gap_source_warning(str(stale), "2026-11-02")
    assert "疑为陈旧快照" in warn, warn

    undated = tmp_path / "undated-尾盘选股.md"
    undated.write_text("| 上证指数 | 🔴 +1.18% | 上涨 |\n", encoding="utf-8")
    warn2 = run_afterhours._gap_source_warning(str(undated), "2026-11-02")
    assert "历史已连续确认失真" in warn2, warn2


def test_dragon_tiger_note_distinguishes_trading_day_from_non_trading(monkeypatch):
    """交易日但龙虎榜未发布，不能写成"非交易日"（事实性错误）。"""
    monkeypatch.setattr(run_afterhours, "ths_hot", lambda d: [{"code": "000001"}])

    def _fake_ds(trade_date=None, **kw):
        return {"date": trade_date, "total_records": 0, "stocks": [],
                "note": "无数据（非交易日或盘后未更新）"}

    monkeypatch.setattr(run_afterhours.ds, "daily_dragon_tiger", _fake_ds)
    res = run_afterhours.get_daily_dragon_tiger("2026-11-02")
    assert "非交易日" not in res["note"], res["note"]
    assert "尚未发布" in res["note"], res["note"]

    monkeypatch.setattr(run_afterhours, "ths_hot", lambda d: [])
    res2 = run_afterhours.get_daily_dragon_tiger("2026-11-02")
    assert "非交易日" in res2["note"], res2["note"]


# ── v1.34（2026-11-03 实战）: 成长方向单边杀跌被判成"震荡" + 建议写死旧数据 ────

def test_growth_dump_detected_by_spread_not_only_absolute_thresholds():
    """2026-11-03 实战: 上证 -0.82% / 创业板 -2.73% / 科创50 -3.81%。

    v1.29 窄口径 (kc50<-2.0 and cyb<-1.5 and sh>-0.5) 不命中
    （上证 -0.82% 不 > -0.5%），v1.27 第七层也不命中
    （创业板 -2.73% 未破 -3.0%），战报误标"震荡"并丢掉
    "成长方向被单边绞杀"这一当天最重要的结构信息。
    """
    feature = run_afterhours.classify_market_feature(
        -2.143, -0.82, -2.73, -3.81, [], other_5_avg=-1.158,
        other_idx_pcts=[-0.82, -1.21, -0.83, -0.20],
    )
    assert "成长方向杀跌" in feature, feature
    assert "震荡" not in feature.replace("主板稳态", ""), feature


def test_growth_dump_spread_does_not_fire_on_broad_market_selloff():
    """全市场普跌（上证也重挫）不是"主板稳态+成长杀跌"，应走极端情绪/模式⑦。"""
    feature = run_afterhours.classify_market_feature(
        -3.40, -2.60, -4.00, -4.30, [], other_5_avg=-3.00,
        other_idx_pcts=[-2.60, -3.00, -2.80, -3.20],
    )
    assert "成长方向杀跌" not in feature, feature
    assert "极端情绪日" in feature, feature


def test_growth_dump_spread_does_not_fire_when_growth_leads():
    """成长领涨日不应被"成长杀跌"价差口径误伤。"""
    assert not run_afterhours._growth_dump_spread(1.87, 3.11, 1.08)


def test_growth_dump_advice_uses_real_pool_and_industry_data():
    """v1.29 建议分支写死了 2026-10-26 当天的"+1.01pp 超额 / 9/10 负延续"
    和"半导体/元件"板块名 —— 必须改为当日实测数据。"""
    industry = {
        "top": [
            {"name": "保险", "change_pct": 2.67},
            {"name": "机场航运", "change_pct": 2.01},
            {"name": "养殖业", "change_pct": 1.89},
        ],
        "bottom": [
            {"name": "元件", "change_pct": -5.13},
            {"name": "半导体", "change_pct": -5.09},
            {"name": "电子化学品", "change_pct": -5.05},
        ],
    }
    hit_rows = [
        ("002956", "西麦食品", 6.69, 2.22, -4.47),
        ("605118", "力鼎光电", 6.99, -10.00, -16.99),
        ("603160", "汇顶科技", 5.69, -1.92, -7.61),
        ("000860", "顺鑫农业", 5.59, -1.14, -6.73),
        ("002242", "九阳股份", 5.37, -1.93, -7.30),
    ]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    md = run_afterhours.format_feishu(
        "2026-11-03", _minimal_indices(), ["固态电池"], {"固态电池": 4}, {},
        hit_rows, positives, negatives, avg, 2.22, -4.40,
        -0.82, -2.73, -3.81, [], 52,
        industry=industry,
    )
    # 写死的旧快照数字必须消失
    assert "+1.01pp" not in md, md
    assert "9/10 负延续" not in md, md
    # 当日实测候选池数据必须出现
    assert "1/5 命中" in md, md
    assert "5/5 负延续" in md, md
    # 板块名必须来自当日数据
    assert "保险 +2.67%" in md, md
    assert "元件 -5.13%" in md, md
    # 防御建议按当日红利防御真实涨跌给出
    assert "红利防御今日领涨" in md, md


def test_pool_attribution_alpha_zone_is_data_driven():
    """v1.34: "模式①"分支硬编码"（中性区间）"，与实测 Alpha -1.73pp 自相矛盾。

    2026-11-03 实测: 1/5 命中、均值 -2.55%、Alpha -1.73pp、baseline 全部
    +5.37%~+6.99%（昨日强势股）→ 应判 ⑩-i（追高 + 全天单边杀跌），
    而不是"模式① 风格切换 + 中性区间"。
    """
    hit_rows = [
        ("002956", "西麦食品", 6.69, 2.22, -4.47),
        ("605118", "力鼎光电", 6.99, -10.00, -16.99),
        ("603160", "汇顶科技", 5.69, -1.92, -7.61),
        ("000860", "顺鑫农业", 5.59, -1.14, -6.73),
        ("002242", "九阳股份", 5.37, -1.93, -7.30),
    ]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 2.22, -4.40,
        sh_pct=-0.82, market_avg=-2.143,
        tail_dive=False, in_hot_count=0, hot_count=52,
    )
    assert mode == "⑩-i", (mode, label)
    assert "追高" in label, label
    assert "5/5 负延续" in attr, attr
    # 极端情绪日标签不能误加（大盘均值 -2.14% 未破 -3%）
    assert "模式⑤" not in attr, attr
    # "中性区间" 措辞不得出现在显著负 Alpha 上
    assert "中性区间" not in attr, attr


def test_alpha_zone_describes_sign_magnitude():
    """Alpha 措辞必须由数值决定，不得硬编码。"""
    assert run_afterhours._alpha_zone(1.2) == "正 Alpha"
    assert run_afterhours._alpha_zone(0.2) == "中性区间"
    assert run_afterhours._alpha_zone(-0.7) == "小幅负 Alpha"
    assert run_afterhours._alpha_zone(-1.73) == "显著负 Alpha"


# ── v1.35: 深度分析 JSON 快照 = 盘前池第 5 真源（虚假 100% 命中率修复）─────

def _make_pre_market_json(path, *, session="pre_market", base_date="2026-11-04",
                          results=None, guard_ice=False, pool_size=None):
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "date": path.stem.replace("deep_analysis_", ""),
        "session": session,
        "base_date": base_date,
        "pool_size": pool_size if pool_size is not None else len(results or []),
        "guard_ice": guard_ice,
        "results": results if results is not None else [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_deep_analysis_json_snapshot_restores_premarket_pool(monkeypatch, tmp_path):
    """2026-11-05 实战: 盘前版选股报告从未入 git + 工作区被 09:37 重跑覆盖 +
    深度分析.md 消失 → 四源全落空，旧代码兜底用重跑版（9/9=100% 虚假命中率）。
    JSON 快照（session=pre_market）是盘前池真值，必须被回捞为 prev_close 口径。
    """
    import json
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path / "reports"))
    # 工作区 = 开盘后重跑版（intraday 口径）
    (tmp_path / "reports").mkdir(parents=True)
    (tmp_path / "reports" / "2026-11-05-选股报告.md").write_text(
        "**生成时间：** 2026-11-05 09:37\n"
        "### 🏆 重点关注 Top 10\n"
        "| 排名 | 股票 | 代码 | 价格 | 涨跌幅 |\n"
        "| 1 | 📊甲 | 600506 | 18.97 | +4.35% |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(run_afterhours, "_git_head_top10_with_semantics",
                        lambda d: ([], "unknown"))
    monkeypatch.setattr(run_afterhours, "_git_history_premarket_top10",
                        lambda d, max_commits=12: ([], None, False))
    monkeypatch.setattr(run_afterhours, "_parse_top10_from_deep_analysis", lambda d: [])

    results = [
        {"code": "001287", "name": "中电港", "price": 20.75, "chg_pct": 6.74},
        {"code": "600118", "name": "中国卫星", "price": 56.19, "chg_pct": 6.66},
    ]
    _make_pre_market_json(tmp_path / "data" / "deep_analysis_20261105.json",
                          results=results, pool_size=10)

    rows, source, note, sem = run_afterhours.resolve_candidate_pool("2026-11-05")

    assert [c for c, _, _ in rows] == ["001287", "600118"], rows
    assert rows[0][2] == 6.74, rows  # baseline = base_date 收盘涨跌
    assert sem == "prev_close", (source, sem)
    assert "JSON快照" in source, source
    assert "重跑版" not in source, source


def test_deep_analysis_json_snapshot_empty_confirms_empty_pool(monkeypatch, tmp_path):
    """盘前 JSON 快照存在且 results 为空（冰点守卫）→ 明确返回空池，
    绝不回落到口径未确认的开盘后重跑版。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path / "reports"))
    (tmp_path / "reports").mkdir(parents=True)
    (tmp_path / "reports" / "2026-11-05-选股报告.md").write_text(
        "**生成时间：** 2026-11-05 09:37\n"
        "### 🏆 重点关注 Top 10\n"
        "| 排名 | 股票 | 代码 | 涨跌幅 |\n| 1 | 📊甲 | 600506 | +4.35% |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(run_afterhours, "_git_head_top10_with_semantics",
                        lambda d: ([], "unknown"))
    monkeypatch.setattr(run_afterhours, "_git_history_premarket_top10",
                        lambda d, max_commits=12: ([], None, False))
    monkeypatch.setattr(run_afterhours, "_parse_top10_from_deep_analysis", lambda d: [])
    _make_pre_market_json(tmp_path / "data" / "deep_analysis_20261105.json",
                          results=[], guard_ice=True, pool_size=0)

    rows, source, note, sem = run_afterhours.resolve_candidate_pool("2026-11-05")

    assert rows == [], f"空池不得回落到重跑版: {rows}"
    assert "空池" in source, source
    assert "冰点守卫" in note, note
    assert sem == "prev_close"


def test_deep_analysis_json_snapshot_rejects_non_premarket_and_self_ref(monkeypatch, tmp_path):
    """防自指纪律: ① pm/旧版快照（无 session）不认; ② base_date ≥ 当日不认;
    ③ 文件不存在返回 ([], None) —— 调用方继续走后续来源。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path / "reports"))
    data = tmp_path / "data"
    # ① 无 session（2026-10 及更早的历史 JSON）
    _make_pre_market_json(data / "deep_analysis_20261020.json",
                          session=None, base_date=None,
                          results=[{"code": "600001", "name": "甲", "chg_pct": 1.0}])
    rows, meta = run_afterhours._deep_analysis_json_top10("2026-10-20")
    assert rows == [] and meta is None
    # ② base_date == 当日（自指）
    _make_pre_market_json(data / "deep_analysis_20261105.json",
                          base_date="2026-11-05",
                          results=[{"code": "600001", "name": "甲", "chg_pct": 1.0}])
    rows, meta = run_afterhours._deep_analysis_json_top10("2026-11-05")
    assert rows == [] and meta is None
    # ③ 文件不存在
    rows, meta = run_afterhours._deep_analysis_json_top10("2026-11-06")
    assert rows == [] and meta is None


# ── v1.35: 成长领涨价差口径防御条件修正（0.1%~0.5% 平盘滞涨日漏判）─────────

def test_growth_lead_spread_fires_on_flat_positive_mainboard():
    """2026-11-05 实战: 上证 +0.10%（平盘微红）/ 创业板 +0.87% / 科创50 +1.68%
    （领先 1.58pp）。旧防御条件 sh_pct < 0.5 把平盘微红误当"全市场偏弱"，
    成长领涨被误杀 → 战报标"震荡"且"红利对冲"建议买在当日最弱的
    煤炭/油气/电信运营商。上证 > 0 即应放行。"""
    assert run_afterhours._growth_lead_spread(0.87, 1.68, 0.10) is True


def test_growth_lead_spread_still_rejected_when_sh_down():
    """防御本意保留: 上证真正下跌（< 0）时，科创50 相对抗跌≠结构性走强。"""
    assert run_afterhours._growth_lead_spread(-1.00, 0.30, -0.20) is False
    assert run_afterhours._growth_lead_spread(0.87, 1.68, -0.10) is False


def test_2026_11_05_market_feature_is_growth_lead_not_oscillation():
    """当日实战数字端到端: classify_market_feature 必须输出"成长领涨型"。"""
    feature = run_afterhours.classify_market_feature(
        0.96, 0.10, 0.87, 1.68, [], other_5_avg=0.79,
        other_idx_pcts=[0.10, 1.19, 1.67, 0.29],
    )
    assert "成长领涨型" in feature, feature
    assert "震荡" not in feature, feature


# ── v1.36: 名称派生伪题材过滤 + 行业层级去重 + 兜底防御建议数据驱动 ─────────

def test_pseudo_theme_detected_by_chinese_quote():
    """同花顺「名称派生伪题材」必须被识别。

    2026-11-09 实战: "“东方”"(7 次) / "“羊”字辈"(4 次) 是同花顺按**股票名称**
    归的类目（东方创业/东方环宇/东方通信/大东方/东方嘉盛/日出东方/东方新能；
    红太阳/光洋股份/盛洋科技…），不是板块主线，却分列题材热度榜 #2/#4，
    把真实主线（商业航天/人形机器人）挤到后面，并把 "“东方”" 通过
    dynamic_top → final_priority 泄漏进新晋异动标签和"明日观察要点"的主线句。
    """
    assert run_afterhours.is_pseudo_theme("“东方”") is True
    assert run_afterhours.is_pseudo_theme("“羊”字辈") is True
    assert run_afterhours.is_pseudo_theme("“羊字辈”") is True
    # 真实题材不得被误杀
    for real in ("商业航天", "人形机器人", "三季报扭亏", "回购", "PCB", "冰雪经济"):
        assert run_afterhours.is_pseudo_theme(real) is False, real
    # ST板块 是投机类目，同样不是主线（但不是引号伪题材）
    assert run_afterhours.is_pseudo_theme("ST板块") is False


def test_filter_real_themes_removes_pseudo_and_st():
    """题材热度榜必须同时剔除 ST板块 与 名称派生伪题材。"""
    from collections import Counter
    ct = Counter({
        "“东方”": 7, "商业航天": 7, "“羊”字辈": 4, "人形机器人": 5,
        "ST板块": 3, "三季报扭亏": 3,
    })
    themes = run_afterhours.filter_real_themes(ct, 10)
    assert "“东方”" not in themes
    assert "“羊”字辈" not in themes
    assert "ST板块" not in themes
    assert themes[0] == "商业航天"
    assert themes[1] == "人形机器人"
    assert "三季报扭亏" in themes


def test_resolve_theme_label_skips_pseudo_theme():
    """新晋异动标签不得落到名称派生伪题材上。

    2026-11-09: 东方创业 reason="“东方”+货物贸易+现代物流+上海国企"，
    若 dynamic_top 含 "“东方”"，旧实现会把它当主线标签展示。
    """
    # 伪题材在 priority 里（dynamic_top 场景）也不能被选中
    assert run_afterhours.resolve_theme_label(
        "“东方”+货物贸易+现代物流+上海国企", ["“东方”", "商业航天"]) == "货物贸易"
    # priority 未命中 → 跳过伪题材取首个真实标签
    assert run_afterhours.resolve_theme_label(
        "“羊”字辈+百草枯+农业无人机", ["商业航天"]) == "百草枯"


def test_industry_hierarchy_dedupe_removes_same_sector_levels():
    """东财行业榜同一板块的多个层级必须去重。

    2026-11-09 实战: 涨幅 Top10 里 "焦炭Ⅲ +5.39%" 与 "焦炭Ⅱ +5.39%" 是
    同一板块的两个申万层级，占掉 2 个席位；燃气Ⅲ/燃气Ⅱ 同理。
    全量实测 456 基名 / 496 记录 → 39 个基名存在层级重复。
    """
    rows = [
        {"name": "焦炭Ⅲ", "change_pct": 5.39},
        {"name": "焦炭Ⅱ", "change_pct": 5.39},
        {"name": "卫浴电器", "change_pct": 5.10},
        {"name": "燃气Ⅲ", "change_pct": 3.25},
        {"name": "燃气Ⅱ", "change_pct": 3.25},
        {"name": "综合Ⅱ", "change_pct": -0.04},
        {"name": "综合Ⅲ", "change_pct": -0.04},
    ]
    out = run_afterhours.dedupe_industry_hierarchy(rows)
    names = [r["name"] for r in out]
    assert names == ["焦炭Ⅲ", "卫浴电器", "燃气Ⅲ", "综合Ⅱ"]
    # 去重后同一基名不再出现两次
    bases = [run_afterhours._industry_base_name(n) for n in names]
    assert len(bases) == len(set(bases))


def test_industry_base_name_strips_roman_level_suffix():
    assert run_afterhours._industry_base_name("焦炭Ⅲ") == "焦炭"
    assert run_afterhours._industry_base_name("燃气Ⅱ") == "燃气"
    assert run_afterhours._industry_base_name("银行") == "银行"
    assert run_afterhours._industry_base_name("银行Ⅱ") == "银行"


def test_industry_ranking_dedupes_and_still_fills_top_n(monkeypatch):
    """去重后仍必须填满 top_n 条（不能因为层级重复导致榜单缺条）。

    2026-11-09 实战: 涨幅 Top10 被焦炭Ⅱ/Ⅲ + 燃气Ⅱ/Ⅲ 占掉 4 席，
    实际只有 6 个不同板块。修复后应给出 10 个**不同**板块。
    """
    # 构造 60 行：前 20 行里有 4 行是同板块的层级重复
    rows = []
    for i in range(60):
        if i == 1:
            rows.append({"name": "焦炭Ⅱ", "change_pct": 5.39, "code": f"c{i}"})
        elif i == 2:
            rows.append({"name": "燃气Ⅱ", "change_pct": 3.25, "code": f"c{i}"})
        elif i == 3:
            rows.append({"name": "燃气Ⅲ", "change_pct": 3.25, "code": f"c{i}"})
        elif i == 0:
            rows.append({"name": "焦炭Ⅲ", "change_pct": 5.39, "code": f"c{i}"})
        else:
            rows.append({"name": f"行业{i}", "change_pct": 5.0 - i * 0.1, "code": f"c{i}"})
    fake = {"top": list(rows), "bottom": list(reversed(rows)),
            "total": 496, "fetched": 496, "universe": 496, "source": "fake"}
    monkeypatch.setattr(run_afterhours.ds, "industry_comparison", lambda top_n=20: fake)

    got = run_afterhours.get_industry_ranking(10)
    assert len(got["top"]) == 10
    bases = [run_afterhours._industry_base_name(r["name"]) for r in got["top"]]
    assert len(bases) == len(set(bases)), bases
    assert "焦炭" in bases and "燃气" in bases
    assert len(got["bottom"]) == 10
    bbases = [run_afterhours._industry_base_name(r["name"]) for r in got["bottom"]]
    assert len(bbases) == len(set(bbases)), bbases


# ── 2026-11-10 v1.37 回归测试（概念级主线重合度）────────────────────────
#
# 生产 bug: 候选池偏差归因用 `in_hot_count == 0`（同花顺**涨停池**重合度）
# 推断"题材完全错配 —— 所选标的未参与当日主线"。涨停池只证明"今天涨停了"，
# 不证明"不属于某题材"。2026-11-10 实测: 候选池 8 只中 6 只持有当日 #1 题材
# （人形机器人）与 #3 题材（商业航天），涨停池重合度 0/8 → 战报输出**事实
# 错误**的归因，且与同屏的"策略有效（超额为正）+3.05pp"自相矛盾。


def test_pool_theme_overlap_counts_concept_level_hits(monkeypatch):
    """概念级主线重合度：按东财 F10 概念 ∩ 当日 Top 题材匹配。"""
    boards = {
        "601689": ["汽车零部件", "人形机器人", "机器人执行器"],
        "600118": ["航天装备Ⅱ", "商业航天"],
        "002351": ["消费电子", "AI应用"],
    }
    import data_sources
    monkeypatch.setattr(data_sources, "em_core_concepts", lambda c: boards.get(c, []))

    n, detail = run_afterhours.pool_theme_overlap(
        ["601689", "600118", "002351"], ["人形机器人", "商业航天", "AI眼镜"]
    )
    assert n == 2, detail
    by_code = {d["code"]: d["themes"] for d in detail}
    assert "人形机器人" in by_code["601689"]
    assert "商业航天" in by_code["600118"]
    # 002351 只有 AI应用，与三个主线题材都不重合
    assert "002351" not in by_code


def test_pool_theme_overlap_handles_empty_inputs(monkeypatch):
    """空输入 / 接口失败 → 返回 0，不抛异常。"""
    import data_sources
    monkeypatch.setattr(data_sources, "em_core_concepts", lambda c: [])
    assert run_afterhours.pool_theme_overlap([], ["机器人"]) == (0, [])
    assert run_afterhours.pool_theme_overlap(["601689"], []) == (0, [])
    n, detail = run_afterhours.pool_theme_overlap(["601689"], ["机器人"])
    assert (n, detail) == (0, [])


def test_attribution_does_not_claim_theme_mismatch_when_concepts_match():
    """概念级重合 > 0 时，禁止输出"题材完全错配"（生产 bug 的直接回归）。"""
    hit_rows = [("601689", "拓普集团", 4.45, 3.68, -0.77),
                ("600118", "中国卫星", 4.55, 4.64, 0.09),
                ("000700", "模塑科技", 3.89, 4.65, 0.76),
                ("002351", "漫步者", 1.99, 2.03, 0.04)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "601689", "themes": ["人形机器人"]},
              {"code": "600118", "themes": ["商业航天"]},
              {"code": "000700", "themes": ["人形机器人"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives) if negatives else 0,
        sh_pct=0.08, market_avg=0.76,
        tail_dive=False, in_hot_count=0, hot_count=93,
        theme_overlap_count=3, theme_overlap_detail=detail,
    )
    assert "题材完全错配" not in attr, attr
    assert "主线题材命中 3/4" in attr, attr
    assert "题材对但未涨停" in attr, attr
    assert "人形机器人" in attr and "商业航天" in attr, attr


def test_attribution_claims_theme_mismatch_only_when_no_concept_overlap():
    """概念级重合 = 0 且涨停池重合 = 0 → 才允许"题材完全错配"。"""
    hit_rows = [("603683", "海兴电力", 4.99, -6.20, -11.19),
                ("002242", "九阳股份", 4.62, -1.20, -5.82)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 0, -3.70,
        sh_pct=0.08, market_avg=0.76,
        tail_dive=False, in_hot_count=0, hot_count=93,
        theme_overlap_count=0, theme_overlap_detail=[],
    )
    assert "题材完全错配" in attr, attr


def test_feishu_renders_theme_overlap_detail():
    """战报必须打印"哪几只候选池持有当日主线题材"。"""
    hit_rows = [("601689", "拓普集团", 4.45, 3.68, -0.77),
                ("600118", "中国卫星", 4.55, 4.64, 0.09)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    md = run_afterhours.format_feishu(
        "2026-11-10", _minimal_indices(), ["人形机器人"], {"人形机器人": 15}, {},
        hit_rows, positives, negatives, 4.16, 4.16, 0,
        0.08, 1.46, 0.64, [], 93,
        pool_mode="④-a", pool_label="模式④-a 健康中等命中（跑赢大盘）",
        pool_attr="候选池 2/2 命中、整体均值 +4.16%",
        theme_overlap_detail=[{"code": "601689", "themes": ["人形机器人"]},
                              {"code": "600118", "themes": ["商业航天"]}],
    )
    assert "主线题材命中明细" in md, md
    assert "601689拓普集团" in md, md
    assert "人形机器人" in md, md


def test_market_feature_does_not_misattribute_basis_to_hot_count():
    """市场特征由指数+时点差判定，不得标注"根据 N 只强势股判断"。"""
    md = run_afterhours.format_feishu(
        "2026-11-10", _minimal_indices(), [], {}, {}, [], [], [],
        0, 0, 0, 0.33, 5.64, 4.09, [], 93,
    )
    assert "只强势股判断" not in md, md


# ══════════════════════════════════════════════════════════════════════
# v1.38 (2026-11-11) 回归测试 —— 三处"说错话但不报错"的展示层缺陷
# ══════════════════════════════════════════════════════════════════════


def test_bj_920_code_uses_bj_prefix_not_sh():
    """v1.38: 北交所 920xxx 段必须走 bj 前缀。

    旧逻辑 `startswith(("6","9")) → sh` 把 920157 拼成 `sh920157`，
    腾讯返回 `v_pv_none_match="1"`（无行情）→ 涨跌幅静默丢失 →
    该股在同花顺强势股池里被当成"非涨停"过滤掉。
    2026-11-11 实测: 920157 宇特光电当日 +29.99% 涨停，
    是当日涨幅第一的北交所标的，却因取不到价而从"新晋异动 Top5"消失。
    """
    import data_sources as ds

    assert ds.get_prefix("920157") == "bj"
    assert ds.get_prefix("430139") == "bj"
    assert ds.get_prefix("833171") == "bj"
    assert ds.get_prefix("871981") == "bj"
    # 上交所段不受影响
    assert ds.get_prefix("600519") == "sh"
    assert ds.get_prefix("688001") == "sh"
    assert ds.get_prefix("900901") == "sh"   # B股仍属上交所
    # 深市段不受影响
    assert ds.get_prefix("000001") == "sz"
    assert ds.get_prefix("300750") == "sz"


def test_run_afterhours_code_prefix_matches_data_sources():
    """v1.38: run_afterhours 的 _code_prefix 必须与 ds.get_prefix 同源。"""
    assert run_afterhours._code_prefix("920157") == "bj"
    assert run_afterhours._code_prefix("600519") == "sh"
    assert run_afterhours._code_prefix("000001") == "sz"


def test_enrich_with_quote_keeps_bj_stock_price():
    """v1.38: enrich_with_quote 必须能给北交所标的补上涨跌幅。"""
    hot = [{"code": "920157", "name": "宇特光电", "reason": "光连接+CPO"}]
    fake_quote = {"bj920157": {"price": 57.69, "last_close": 44.38, "change_pct": 29.99}}

    monkey = run_afterhours.tencent_quote
    run_afterhours.tencent_quote = lambda codes: fake_quote
    try:
        out = run_afterhours.enrich_with_quote(list(hot))
    finally:
        run_afterhours.tencent_quote = monkey

    assert out[0]["change_pct"] == 29.99, out


def test_attribution_does_not_claim_theme_mismatch_when_theme_selection_worked():
    """v1.38: 题材选择**有效**时不得断言"主因是题材错配"。

    2026-11-11 实战: 候选池 5/10 命中、Alpha -0.55pp，旧代码归因
    "模式① 风格切换（题材错配）"。但概念级拆分显示 ——
    命中当日主线题材的 6 只均值 +2.70%，未命中的 4 只均值 -4.28%
    （差 +6.97pp）→ **题材选择是有效的**，真正拖累是"昨日+4%追高"
    （baseline≥4.4% 组 -2.83% vs 低位组 +2.64%）。
    断言"题材错配"等于把有效的选股能力说成失效。
    """
    hit_rows = [
        ("002273", "水晶光电", 4.48, -1.54, -6.02),
        ("603667", "五洲新春", 4.58, -0.87, -5.45),
        ("002181", "粤 传 媒", 4.08, -2.00, -6.08),
        ("603683", "晶华新材", 4.25, 0.58, -3.67),
        ("605118", "力鼎光电", 4.15, 2.10, -2.05),
        ("000026", "飞亚达", 4.26, 10.02, 5.76),
        ("000700", "模塑科技", 4.65, 5.49, 0.84),
        ("002864", "盘龙药业", 4.96, -7.22, -12.18),
        ("002747", "埃斯顿", 3.91, 2.49, -1.42),
        ("001219", "青岛食品", 4.41, -9.99, -14.40),
    ]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "002273", "themes": ["人形机器人"]},
              {"code": "603667", "themes": ["人形机器人"]},
              {"code": "603683", "themes": ["机器人"]},
              {"code": "000026", "themes": ["商业航天"]},
              {"code": "000700", "themes": ["人形机器人"]},
              {"code": "002747", "themes": ["人形机器人"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=0.46, market_avg=1.92,
        tail_dive=False, in_hot_count=1, hot_count=85,
        theme_overlap_count=6, theme_overlap_detail=detail,
    )
    assert mode == "①*", (mode, label)
    # 标签不得断言"题材错配"（注意"非题材错配"含子串，故断言肯定式短语）
    assert "风格切换" not in label, label
    assert "主因是题材错配" not in label, label
    assert "题材选择有效" in label, label
    # 归因必须写明题材选择有效 + 追高是真正拖累
    assert "题材选择有效" in attr, attr
    assert "主因不是题材错配" in attr, attr
    assert "追高" in attr, attr
    assert "8/10 负延续" in attr, attr
    # 题材命中组/未命中组数据必须出现在归因里
    assert "+2.70%" in attr, attr
    assert "-4.28%" in attr, attr


def test_attribution_still_claims_theme_mismatch_when_theme_selection_failed():
    """v1.38: 题材命中组**跑输**未命中组时，"题材错配"归因照旧成立。"""
    hit_rows = [("601689", "拓普集团", 4.45, -3.68, -8.13),
                ("600118", "中国卫星", 4.55, -1.20, -5.75),
                ("000700", "模塑科技", 3.89, 2.03, -1.86),
                ("002351", "漫步者", 1.99, 4.65, 2.66)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "601689", "themes": ["人形机器人"]},
              {"code": "600118", "themes": ["商业航天"]},
              {"code": "000700", "themes": ["人形机器人"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=0.46, market_avg=1.92,
        tail_dive=False, in_hot_count=0, hot_count=85,
        theme_overlap_count=3, theme_overlap_detail=detail,
    )
    assert mode == "①", (mode, label)
    assert "题材错配" in label, label


def test_growth_lead_advice_does_not_hardcode_sector_names():
    """v1.38: 成长领涨日建议里的板块名必须来自当日涨幅榜，不得写死。

    旧代码写死"（半导体/设备/材料）"—— 那是 2026-10-28 当天的真实板块名。
    2026-11-11 实测当日涨幅榜前三是 其他数字媒体 +7.27% /
    通信网络设备及器件 +7.19% / 通信线缆及配套 +6.04%，与写死的名字无关。
    """
    industry = {
        "top": [{"name": "其他数字媒体", "change_pct": 7.27},
                {"name": "通信网络设备及器件", "change_pct": 7.19},
                {"name": "通信线缆及配套", "change_pct": 6.04}],
        "bottom": [{"name": "纺织鞋类制造", "change_pct": -8.40},
                   {"name": "涂料", "change_pct": -3.17},
                   {"name": "白酒Ⅱ", "change_pct": -2.97}],
    }
    md = run_afterhours.format_feishu(
        "2026-11-11", _minimal_indices(), ["三季报增长", "人形机器人", "CPO"],
        {"三季报增长": 13, "人形机器人": 10, "CPO": 5}, {},
        [], [], [], 0, 0, 0,
        0.46, 3.11, 2.80, [], 85,
        industry=industry,
    )
    assert "半导体/设备/材料" not in md, md
    assert "其他数字媒体" in md, md
    assert "通信网络设备及器件" in md, md


def test_industry_base_name_dedup_keeps_distinct_boards():
    """v1.38: 东财行业榜按申万层级重复（焦炭Ⅱ/焦炭Ⅲ 同分占 2 席）需去重。"""
    rows = [{"name": "焦炭Ⅱ", "change_pct": 5.39},
            {"name": "焦炭Ⅲ", "change_pct": 5.39},
            {"name": "其他数字媒体", "change_pct": 7.27},
            {"name": "通信网络设备及器件", "change_pct": 7.19}]
    out = run_afterhours.dedupe_industry_hierarchy(rows)
    names = [r["name"] for r in out]
    assert names.count("焦炭Ⅱ") == 1, names
    assert "焦炭Ⅲ" not in names, names
    assert "其他数字媒体" in names, names


def test_pseudo_theme_filtered_from_heat_topics():
    """v1.38: 同花顺"名称派生伪题材"（引号包裹）不得进题材榜。"""
    from collections import Counter
    c = Counter({"“东方系”": 3, "三季报增长": 13, "人形机器人": 10, "ST板块": 5})
    real = run_afterhours.filter_real_themes(c, top_n=10)
    assert "“东方系”" not in real, real
    assert "ST板块" not in real, real
    assert real[0] == "三季报增长", real


# ── 2026-11-13 v1.40 回归测试（三处"说错话但不报错"修复）──────────────

def test_t1_section_renders_deviation_attribution():
    """v1.40: T+1 闭环复核段必须给出偏差归因（skill 交付物 #2）。

    2026-11-13 实战：当日盘前池为空（冰点守卫短路）→ 战报退化到 T+1 段，
    该段此前**只有数字**（命中率/均值/超额），没有"为什么"。用户看不到
    "题材方向本身被集中抛售"这一关键结构，只能自己从表格里推。
    """
    t1 = {
        "rows": [("002979", "雷赛智能", 4.02, -1.52, -5.54),
                 ("603990", "麦迪科技", 4.24, -7.68, -11.92)],
        "hits": 0, "n": 2, "hit_rate": 0.0, "avg": -4.60, "alpha_sh": -4.01,
        "avg_baseline": 4.13, "neg_continuation": 2,
        "best": ("002979", "雷赛智能", 4.02, -1.52, -5.54),
        "worst": ("603990", "麦迪科技", 4.24, -7.68, -11.92),
        "prev_date": "2026-11-12",
    }
    md = run_afterhours.format_feishu(
        "2026-11-13", _minimal_indices(), ["人形机器人"], {"人形机器人": 2}, {},
        [], [], [], 0, 0, 0, -0.59, -3.32, -2.30, [], 38,
        t1=t1,
        t1_mode="⑩-j", t1_label="模式⑩-j 候选池局部崩盘（大盘未崩，题材方向被集中抛售）",
        t1_attr="候选池 0/2 命中、整体均值 -4.60%（破 -3%）",
        t1_theme_detail=[{"code": "002979", "themes": ["人形机器人"]}],
    )

    assert "🔍 **偏差归因（2026-11-12 盘前池 → 今日收盘）：模式⑩-j" in md, md
    # v1.60: 模式号不得印两遍（旧输出「⑩-j 模式⑩-j …」）
    assert "⑩-j 模式⑩-j" not in md, md
    assert "候选池 0/2 命中、整体均值 -4.60%" in md, md
    assert "主线题材命中明细（概念级）：002979雷赛智能·人形机器人" in md, md


def test_t1_attribution_uses_concept_level_overlap_not_limit_up_pool():
    """v1.40: T+1 归因的题材重合度必须走**概念级**口径（v1.37）。

    2026-11-13 实战：11-12 盘前池 6/10 持有当日主线题材（人形机器人），
    但 0/10 进入今日涨停池。若沿用 in_hot_count==0 断言"题材完全错配"
    就是**事实错误** —— 题材对但没涨停 ≠ 题材错配。
    """
    rows = [("002979", "雷赛智能", 4.02, -1.52, -5.54),
            ("603990", "麦迪科技", 4.24, -7.68, -11.92)]
    detail = [{"code": "002979", "themes": ["人形机器人"]},
              {"code": "603990", "themes": ["人形机器人"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        rows, -4.60, [], rows, 0, -4.60, -0.59, -2.065,
        in_hot_count=0, hot_count=38,
        theme_overlap_count=2, theme_overlap_detail=detail,
    )
    assert "主线题材命中 2/2" in attr, attr
    assert "题材完全错配" not in attr, attr
    assert "题材对但未涨停" in attr, attr


def test_phase12_says_no_sample_when_root_cause_has_zero_records():
    """v1.40: total_recs=0 时不得说"无显著根因"（无样本 ≠ 无问题）。

    2026-11-13 实战：daily_root_cause.json date=2026-11-12 / total_recs=0
    （该日尾盘冰点守卫 0 推荐，本就无推荐可复盘）。说"✅ 无显著根因"
    会被读成"分析过了、策略没问题"，与事实相反。
    """
    rc = {"date": "2026-11-12", "total_recs": 0, "hit_causes": [],
          "causes": {"A_板块错配": {"hit": False, "items": [],
                                    "summary": "无当日推荐"}}}
    nd = {"date_for": "2026-11-13", "score_threshold": 60,
          "position_final": 50, "weak_sectors": [], "cold_sectors": [],
          "tuning_log": []}
    md = run_afterhours.phase12_section("2026-11-13", rc, nd)

    assert "无样本" in md, md
    assert "2026-11-12 推荐记录 0 条" in md, md
    # "无显著根因" 只允许出现在解释性从句里，不得作为结论标签
    assert "**根因命中：** ✅ 无显著根因" not in md, md


def test_phase12_reports_no_root_cause_only_when_records_were_analyzed():
    """v1.40: 有样本且未命中根因时，仍可说"无显著根因"（但须标明样本量）。"""
    rc = {"date": "2026-11-11", "total_recs": 11, "hit_causes": [],
          "causes": {"A_板块错配": {"hit": False, "items": [], "summary": "无"}}}
    nd = {"date_for": "2026-11-12", "score_threshold": 63,
          "position_final": 45, "weak_sectors": [], "cold_sectors": [],
          "tuning_log": []}
    md = run_afterhours.phase12_section("2026-11-12", rc, nd)

    assert "✅ 无显著根因" in md, md
    assert "2026-11-11 已复盘 11 条推荐" in md, md
    assert "无样本" not in md, md


def test_phase12_labels_strategy_by_date_for_relative_to_report_date():
    """v1.40: 策略段标题必须按 date_for 与报告日的关系如实标注。

    战报 15:30 跑，而根因检测(16:05)+次日调参(16:10)在收盘后才跑 ——
    此刻盘上的 next_day_strategy.json 仍是**昨天**生成的、date_for=**今天**
    的那份（今日盘前已用过）。旧代码无条件写"次日策略"，把"今天已生效的
    参数"说成"明天的参数"。
    """
    nd = {"date_for": "2026-11-13", "score_threshold": 60,
          "position_final": 50, "weak_sectors": [], "cold_sectors": [],
          "tuning_log": []}
    rc = {"date": "2026-11-12", "total_recs": 0, "hit_causes": [], "causes": {}}

    same_day = run_afterhours.phase12_section("2026-11-13", rc, nd)
    assert "今日已生效策略" in same_day, same_day
    assert "date_for=2026-11-13" in same_day, same_day
    assert "次日策略:" not in same_day, same_day

    next_day = run_afterhours.phase12_section("2026-11-13", rc,
                                               {**nd, "date_for": "2026-11-14"})
    assert "次日策略" in next_day, next_day
    assert "今日已生效策略" not in next_day, next_day

    stale = run_afterhours.phase12_section("2026-11-13", rc,
                                           {**nd, "date_for": "2026-11-12"})
    assert "过期策略参数" in stale, stale

def test_gap_source_warning_names_actual_intraday_file_not_hardcoded(tmp_path):
    """v1.42: 时点差可信度提示必须**指名实际文件**，不得写死"（尾盘选股.md）"。

    2026-11-19 实战: 数据源是 `reports/2026-11-19/盘中/2026-11-19_1445_尾盘分析.md`
    （**首选源**），但旧代码的"无生成时间字段"分支写死了 "（尾盘选股.md）…历史已
    连续确认失真，优先级应低于盘中报告，此处为兜底" → 战报同一行里既说数据源是
    盘中报告，又说该源是"优先级应低于盘中报告的失真兜底"，**自相矛盾**。
    """
    intraday = tmp_path / "2026-11-19_1445_尾盘分析.md"
    intraday.write_text(
        "# A股尾盘推荐 — 2026-11-19 14:45\n\n"
        "> 📊 盘中子Agent | 生成时间: 14:45:01\n",
        encoding="utf-8",
    )
    warn = run_afterhours._gap_source_warning(str(intraday), "2026-11-19")
    # 盘中报告格式（只有时间、无日期）必须被识别为真实快照
    assert "真实盘中快照" in warn, warn
    assert "尾盘选股.md" not in warn, warn
    assert "失真" not in warn, warn


def test_gap_source_warning_detects_intraday_time_only_format(tmp_path):
    """v1.42: 盘中报告的"生成时间: HH:MM:SS"（无日期）格式必须被解析。"""
    intraday = tmp_path / "2026-11-19_1445_尾盘分析.md"
    intraday.write_text(
        "# A股尾盘推荐 — 2026-11-19 14:45\n\n"
        "> 📊 盘中子Agent | 生成时间: 14:45:01\n",
        encoding="utf-8",
    )
    warn = run_afterhours._gap_source_warning(str(intraday), "2026-11-19")
    assert "2026-11-19 14:45" in warn, warn
    assert "真实盘中快照" in warn, warn


def test_gap_source_warning_still_flags_real_stale_tail_file(tmp_path):
    """v1.42: 真正的陈旧兜底文件（无生成时间字段）仍须保留失真警示。"""
    tail = tmp_path / "2026-07-13-尾盘选股.md"
    tail.write_text("# A股尾盘选股建议 — 2026-07-13\n\n无生成时间字段\n",
                     encoding="utf-8")
    warn = run_afterhours._gap_source_warning(str(tail), "2026-07-13")
    assert "失真" in warn, warn
    assert "2026-07-13-尾盘选股.md" in warn, warn


def test_pool_mode6_label_follows_theme_evidence_not_hardcoded_mismatch():
    """v1.42: 模式⑥ 的"题材错配"字样必须**随证据走**，不得写死。

    2026-11-19 实战: 候选池 2/4 命中、均值 -1.77%、Alpha -1.49pp、正负差距
    8.16pp —— 旧代码无条件写"模式⑥ 高Beta个股分化 + 题材错配混合"，而同屏
    的尾部段落却按 _theme_group_split 追加"属题材对但未涨停，非题材错配"
    （命中组 +2.18% vs 未命中组 -3.09%，差 +5.27pp → 题材选择有效）。
    标签说错配、正文说非错配 = 同屏自相矛盾。
    """
    hit_rows = [
        ("600690", "海尔智家", 1.35, 2.43, 1.08),
        ("600483", "福能股份", 1.92, -1.72, -3.64),
        ("001379", "腾达科技", 1.76, -9.99, -11.75),
        ("002983", "芯瑞达", 1.71, 2.18, 0.47),
    ]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "002983", "themes": ["湿电子化学品"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=-0.28, market_avg=0.01,
        tail_dive=False, in_hot_count=0, hot_count=26,
        theme_overlap_count=1, theme_overlap_detail=detail,
    )
    assert mode == "⑥", (mode, label)
    # 题材选择有效 → 标签不得断言"题材错配"
    assert "题材错配" not in label.replace("非题材错配", ""), label
    assert "题材选择有效" in label, label
    assert "题材选择有效" in attr, attr
    assert "主因不是题材错配" in attr, attr
    # 组间收益差数字必须出现在归因里
    assert "+2.18%" in attr, attr
    assert "-3.09%" in attr, attr


def test_pool_mode6_keeps_mismatch_label_when_theme_selection_failed():
    """v1.42: 题材命中组**跑输**时，模式⑥ 仍应断言题材错配。"""
    hit_rows = [
        ("600690", "甲", 1.35, 2.43, 1.08),
        ("002983", "乙", 1.71, -9.99, -11.70),
    ]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "002983", "themes": ["存储芯片"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=-0.28, market_avg=0.01,
        tail_dive=False, in_hot_count=0, hot_count=26,
        theme_overlap_count=1, theme_overlap_detail=detail,
    )
    assert mode == "⑥", (mode, label)
    assert "题材错配" in label, label


def test_defensive_advice_does_not_call_falling_sectors_leading():
    """v1.42: "红利防御今日领涨"必须真的在涨。

    2026-11-19 实战: 涨幅榜前 5 全为负（机场航运 +0.72% 之外的证券 -0.05% /
    电子化学品 -0.06% / 银行 -0.62% / 保险 -0.74%），旧代码只按关键词命中
    涨幅榜、不看涨跌幅正负 → 输出"红利防御今日领涨（证券 -0.05% / 银行 -0.62%）"，
    把**下跌**的板块说成领涨，标签与自己打印的数字直接打架。
    """
    industry = {"top": [
        {"name": "机场航运", "change_pct": 0.72},
        {"name": "证券", "change_pct": -0.05},
        {"name": "电子化学品", "change_pct": -0.06},
        {"name": "银行", "change_pct": -0.62},
        {"name": "保险", "change_pct": -0.74},
    ]}
    out = run_afterhours._defensive_strong_industries(industry)
    # 下跌的防御板块不得出现在"领涨"名单里
    assert "证券" not in out, out
    assert "银行" not in out, out
    assert "保险" not in out, out
    # 唯一真正上涨的防御板块可以列
    assert "机场航运 +0.72%" in out, out


def test_defensive_advice_reports_leading_when_actually_positive():
    """v1.42: 防御板块真的上涨时，仍应正常输出"领涨"。"""
    industry = {"top": [
        {"name": "银行", "change_pct": 1.23},
        {"name": "保险", "change_pct": 0.94},
    ]}
    out = run_afterhours._defensive_strong_industries(industry)
    assert "领涨" in out, out
    assert "银行 +1.23%" in out, out


def test_market_feature_detects_kc50_single_point_surge():
    """v1.42: 科创50 单点独涨型（v1.24「科创50 单点跳水型」的镜像）需有检测层。

    2026-11-19 实战: 科创50 +1.83% / 创业板 -0.79% / 上证 -0.28% / 深证 -0.71%
    / 沪深300 +0.03% —— 四大核心均值仅 +0.01%，v1.14/v1.22/v1.24/v1.28/v1.34
    全部检测层落空 → 战报标"➡️ 震荡"，丢掉"科创/半导体链单点走强"这一结构。
    """
    feat = run_afterhours.classify_market_feature(
        0.01, -0.28, -0.79, 1.83, [],
        other_5_avg=(-0.28 + -0.71 + -0.79 + -0.15 + 0.03) / 5,
        other_idx_pcts=[-0.28, -0.71, -0.15, 0.03],
    )
    assert "科创50 单点独涨" in feat, feat
    assert "震荡" not in feat, feat


def test_market_feature_does_not_fire_kc50_surge_on_broad_rally():
    """v1.42: 普涨日（创业板同步上涨）不得被标成"科创50 单点独涨"。"""
    feat = run_afterhours.classify_market_feature(
        1.92, 0.46, 2.80, 3.10, [],
        other_5_avg=1.5,
        other_idx_pcts=[0.46, 1.9, 1.2, 1.8],
    )
    assert "科创50 单点独涨" not in feat, feat


def test_defensive_advice_says_not_leading_when_all_defensive_sectors_fall():
    """v1.42: 防御板块全线下跌时，必须如实说"未领涨"，不得凑一个领涨名单。"""
    industry = {"top": [
        {"name": "证券", "change_pct": -0.05},
        {"name": "电子化学品", "change_pct": -0.06},
        {"name": "银行", "change_pct": -0.62},
        {"name": "保险", "change_pct": -0.74},
    ]}
    out = run_afterhours._defensive_strong_industries(industry)
    assert "未领涨" in out, out
    assert "今日领涨" not in out, out


def test_growth_top_industries_excludes_falling_boards_from_leading():
    """v1.42: "领涨方向"不得包含下跌板块。

    2026-11-19 普跌日实测: 涨幅榜前 5 为 机场航运 +0.72% / 证券 -0.05% /
    电子化学品 -0.06% / 银行 -0.62% / 保险 -0.74%。
    """
    industry = {"top": [
        {"name": "机场航运", "change_pct": 0.72},
        {"name": "证券", "change_pct": -0.05},
        {"name": "电子化学品", "change_pct": -0.06},
        {"name": "银行", "change_pct": -0.62},
        {"name": "保险", "change_pct": -0.74},
    ]}
    out = run_afterhours._growth_top_industries(industry)
    assert "证券" not in out, out
    assert "银行" not in out, out
    assert "保险" not in out, out
    assert "机场航运 +0.72%" in out, out


def test_growth_top_industries_reports_no_leader_on_full_down_day():
    """v1.42: 全市场普跌（涨幅榜首位也为负）时如实说明，不得硬凑领涨方向。"""
    industry = {"top": [
        {"name": "证券", "change_pct": -0.05},
        {"name": "银行", "change_pct": -0.62},
    ]}
    out = run_afterhours._growth_top_industries(industry)
    assert "普跌" in out, out
    assert "领涨方向为" not in out, out


def test_growth_top_branch_names_excludes_falling_boards():
    """v1.42: "该跟哪条主线"只列上涨板块；普跌日如实说明无可跟分支。"""
    industry = {"top": [
        {"name": "证券", "change_pct": -0.05},
        {"name": "银行", "change_pct": -0.62},
    ]}
    out = run_afterhours._growth_top_branch_names(industry)
    assert "证券" not in out, out
    assert "普跌" in out, out

    up = {"top": [{"name": "半导体", "change_pct": 3.2},
                  {"name": "证券", "change_pct": -0.05}]}
    out2 = run_afterhours._growth_top_branch_names(up)
    assert "半导体" in out2, out2
    assert "证券" not in out2, out2


def test_kc50_lead_themes_picks_semiconductor_chain_from_theme_heat():
    """v1.42: 科创50 独涨日建议要点名**科创链题材**，不得指向无关板块。

    2026-11-19 实测: 涨幅榜唯一上涨板块是"机场航运"，若用它点名"该跟哪条
    科创主线"就自相矛盾。改为从题材热度榜筛科创/半导体链题材。
    """
    themes = ["预重整", "股份回购", "三季报增长", "湿电子化学品",
              "存储芯片", "上海国资", "算力", "先进封装", "光刻胶"]
    out = run_afterhours._kc50_lead_themes(themes)
    assert "存储芯片" in out, out
    assert "先进封装" in out, out
    assert "湿电子化学品" in out, out
    assert "机场航运" not in out, out
    assert "预重整" not in out, out
    # 默认只列 n=4 个（保持段落可读）
    assert len(out.split(" / ")) <= 4, out


def test_kc50_lead_themes_reports_honestly_when_no_kc50_theme():
    """v1.42: 筛不到科创链题材时如实说明，不硬凑。"""
    out = run_afterhours._kc50_lead_themes(["预重整", "股份回购"])
    assert "未识别到" in out, out


def test_pool_failure_mode_1_6_catchall_label_follows_evidence_2026_11_20():
    """2026-11-20 实战形态: 候选池 4/10 命中、整体均值 -0.79%、Alpha +0.44pp、
    正负差距 3.98pp（**低分化**）、baseline 均值 +0.89%（无追高）→ 落进
    `hit_rate <= 0.40` 的**兜底分支**。该分支此前无条件写死
    "模式①/⑥ 风格切换或高Beta+**题材错配**混合"，而尾部 in_hot 分支按
    _theme_group_split 追加"属题材对但未涨停，**非题材错配**"
    → **同屏自相矛盾**（标签说错配、正文说非错配）。

    概念级拆分实测: 命中当日主线题材(数据中心液冷)的 2 只均值 -0.68% vs
    未命中的 8 只均值 -0.82%（差 **+0.15pp** → 题材选择有效）。
    且真正的结构是**单只跌停股独力拖累**（张江高科 -10.01%，剔除后
    其余 9 只均值 +0.23%）。

    必须: 标签随证据走（不得断言"题材错配"）+ 披露单只拖累。"""
    hit_rows = [("603288", "海天味业", 1.25, -0.52, -1.77),
                ("600406", "国电南瑞", 0.98, 0.40, -0.58),
                ("600312", "平高电气", 0.81, -1.75, -2.56),
                ("601166", "兴业银行", 0.60, 1.05, 0.45),
                ("600066", "宇通客车", 0.51, 3.47, 2.96),
                ("601318", "中国平安", 0.48, 1.46, 0.98),
                ("002415", "海康威视", 1.19, -1.29, -2.48),
                ("000651", "格力电器", 0.56, -0.29, -0.85),
                ("002142", "宁波银行", 0.48, -0.45, -0.93),
                ("600895", "张江高科", 1.99, -10.01, -12.00)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "600406", "themes": ["数据中心液冷"]},
              {"code": "600312", "themes": ["数据中心液冷"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 1.59, -2.38,
        sh_pct=-1.23, market_avg=-2.75,
        tail_dive=True, in_hot_count=0, hot_count=30,
        theme_overlap_count=2, theme_overlap_detail=detail,
    )
    # 标签不得预判"题材错配"（概念级 spread>0 → 题材选择有效）
    assert "题材错配混合" not in label, label
    assert "非题材错配" in label, label
    assert "题材选择有效" in label, label
    # 必须披露单只跌停独力拖累
    assert "600895" in attr and "张江高科" in attr, attr
    assert "-10.01%" in attr, attr
    # 剔除后均值必须出现
    assert "+0.23%" in attr, attr
    # 组间收益差数字必须在归因里
    assert "-0.68%" in attr and "-0.82%" in attr, attr


def test_single_stock_drag_detects_limit_down_laggard():
    """v1.43: 单只跌停独力拖累的识别纯函数。"""
    rows = [("603288", "海天味业", 1.25, -0.52, -1.77),
            ("600406", "国电南瑞", 0.98, 0.40, -0.58),
            ("600312", "平高电气", 0.81, -1.75, -2.56),
            ("601166", "兴业银行", 0.60, 1.05, 0.45),
            ("600066", "宇通客车", 0.51, 3.47, 2.96),
            ("601318", "中国平安", 0.48, 1.46, 0.98),
            ("002415", "海康威视", 1.19, -1.29, -2.48),
            ("000651", "格力电器", 0.56, -0.29, -0.85),
            ("002142", "宁波银行", 0.48, -0.45, -0.93),
            ("600895", "张江高科", 1.99, -10.01, -12.00)]
    d = run_afterhours._single_stock_drag(rows)
    assert d is not None
    assert d[0] == "600895" and d[1] == "张江高科", d
    assert abs(d[2] - (-10.01)) < 1e-6, d
    assert abs(d[3] - 0.23) < 0.02, d     # 剔除后 9 只均值
    assert abs(d[4] - (-0.79)) < 0.02, d  # 原均值
    # 无极端跌停时不得误报
    assert run_afterhours._single_stock_drag(rows[:5]) is None
    # 小样本不得误报
    assert run_afterhours._single_stock_drag(rows[:4]) is None


def test_filter_tiny_industry_boards_drops_mini_pseudo_boards():
    """v1.43: 成分股 <3 的迷你板块不是"行业"，必须从涨跌榜剔除。

    2026-11-20 实战: 涨幅 #1「其他数字媒体 +15.00%」只有 2 只成分股
    (凡拓数创 +20% / 风语筑 +10%)，跌幅 #1「涂料 -8.84%」同样只有 2 只。
    不做过滤 → 战报把"两只票的算术平均"报成"今日最强/最弱行业"。"""
    rows = [
        {"name": "其他数字媒体", "change_pct": 15.0, "up_count": 2, "down_count": 0},
        {"name": "视频媒体", "change_pct": 3.19, "up_count": 1, "down_count": 0},
        {"name": "国有大型银行Ⅲ", "change_pct": 2.39, "up_count": 6, "down_count": 0},
        {"name": "涂料", "change_pct": -8.84, "up_count": 0, "down_count": 2},
        {"name": "银行", "change_pct": 0.22, "up_count": 42, "down_count": 0},
    ]
    kept, dropped = run_afterhours.filter_tiny_industry_boards(rows)
    kept_names = {r["name"] for r in kept}
    dropped_names = {r["name"] for r in dropped}
    assert "其他数字媒体" in dropped_names, kept_names
    assert "视频媒体" in dropped_names, kept_names
    assert "涂料" in dropped_names, kept_names
    assert "国有大型银行Ⅲ" in kept_names, kept_names
    assert "银行" in kept_names, kept_names
    assert len(dropped) == 3, dropped
    # 字段缺失（拿不到成分股数）→ 保守保留，不误杀
    kept2, dropped2 = run_afterhours.filter_tiny_industry_boards(
        [{"name": "未知板块", "change_pct": 1.0}])
    assert len(kept2) == 1 and not dropped2, (kept2, dropped2)


def test_defensive_strong_industries_requires_positive_change():
    """v1.42 已有纪律: "领涨"必须真的在涨。今日防御板块独涨,
    故必须报出真实领涨板块; 若命中的防御板块全为负, 不得说"领涨"。"""
    up = {"top": [{"name": "国有大型银行Ⅲ", "change_pct": 2.39},
                  {"name": "股份制银行Ⅲ", "change_pct": 1.05},
                  {"name": "保险Ⅲ", "change_pct": 0.39}]}
    out = run_afterhours._defensive_strong_industries(up)
    assert "领涨" in out, out
    assert "国有大型银行Ⅲ" in out, out
    assert "保险Ⅲ" in out, out
    # 全负 → 不得说领涨
    down = {"top": [{"name": "证券", "change_pct": -0.05},
                    {"name": "银行", "change_pct": -0.62}]}
    out2 = run_afterhours._defensive_strong_industries(down)
    assert "今日领涨（" not in out2, out2
    assert "未领涨" in out2, out2


def test_growth_bottom_industries_reports_real_bottom_names():
    """数据驱动: 跌幅榜板块名必须来自当日数据, 不得写死。"""
    ind = {"bottom": [{"name": "其他黑色家电", "change_pct": -8.31},
                      {"name": "集成电路封测", "change_pct": -7.96},
                      {"name": "光学元件", "change_pct": -7.60}]}
    out = run_afterhours._growth_bottom_industries(ind)
    assert "其他黑色家电" in out and "-8.31%" in out, out
    assert "集成电路封测" in out, out


# ══════════════════════════════════════════════════════════════════════
# v1.44 (2026-11-23 实战) — 三处"说错话但不报错"的展示层修复
# ══════════════════════════════════════════════════════════════════════

# 2026-11-23 实测收盘数据（已用独立腾讯行情接口逐项复核）
_20261123_GAP = [("上证指数", 0.16, 0.15, -0.01),
                 ("深证成指", 0.99, 1.93, 0.94),
                 ("创业板指", 0.76, 3.08, 2.32),
                 ("科创50", 0.30, -0.26, -0.56)]
_20261123_OTHER = [0.15, 1.93, 1.04, 0.09]   # 上证/深证/中小100/沪深300


def test_v_flip_requires_same_row_to_satisfy_both_conditions():
    """v1.44 纪律①: "单点V型反转"必须是**同一行**同时满足
    (跨越零点 + |Δ|>=2pp + 大盘整体为负)。

    2026-11-23 实测反例: 科创50 +0.30%→-0.26%（跨零点，Δ 仅 -0.56pp）
    + 创业板 +0.76%→+3.08%（Δ +2.32pp，但不跨零点）—— 两个条件**各自**
    都被满足，却**没有任何一行同时满足** → 旧代码走兜底元组打印
    「某指数 14:45 +0.00% → 收盘 +0.00%（Δ=+2.32pp）」的假数据。
    """
    market_avg = (0.15 + 1.93 + 3.08 - 0.26) / 4     # +1.23% → 大盘整体为正
    assert run_afterhours._find_v_flip(_20261123_GAP, market_avg) is None
    # 大盘整体为负 + 同一行同时满足 → 正常命中
    ok_gap = [("科创50", -0.30, 2.10, 2.40)]
    hit = run_afterhours._find_v_flip(ok_gap, -1.0)
    assert hit is not None and hit[0] == "科创50" and hit[3] == 2.40, hit
    # 大盘整体为负但无一行同时满足 → 仍不命中（跨零点但 Δ 不足）
    assert run_afterhours._find_v_flip(
        [("科创50", 0.30, -0.26, -0.56)], -1.0) is None


def test_market_feature_detects_cyb_single_point_surge():
    """v1.44 纪律②: v1.42 加了「科创50 单点独涨型」但**镜像场景**
    （创业板强、科创50 弱）没有检测层 → 2026-11-23 落空标"震荡"。
    创业板 +3.08% / 科创50 -0.26% / 上证 +0.15% 属"创业板单点独涨"。"""
    feature = run_afterhours.classify_market_feature(
        1.23, 0.15, 3.08, -0.26, _20261123_GAP, 1.258, _20261123_OTHER)
    assert "创业板" in feature and "独涨" in feature, feature
    assert "震荡" not in feature, feature
    # 镜像场景（科创50 强、创业板弱）不得误判为创业板独涨
    assert not run_afterhours._cyb_single_surge(
        1.83, -0.79, [0.0, -0.71, 0.0, 0.03])
    # 科创50 已同步上涨 → 不是"单点"
    assert not run_afterhours._cyb_single_surge(
        3.08, 2.10, _20261123_OTHER)
    # 创业板强度不足 → 不命中
    assert not run_afterhours._cyb_single_surge(
        1.50, -0.26, _20261123_OTHER)


def test_pool_advice_line_uses_t1_when_pool_empty():
    """v1.44 纪律③: 当日池为空（冰点守卫·设计行为）时，旧代码打印
    「整体均值 +0.00% vs 上证」—— 这是**空集的 0.0**，是编造的数字，
    且无视同屏已算出的 T+1 闭环复核。必须改用 T+1 数据。"""
    t1 = {"prev_date": "2026-11-20", "n": 10, "hits": 2, "hit_rate": 20.0,
          "avg": -0.87, "alpha_sh": -1.02, "neg_continuation": 10}
    out = run_afterhours._pool_advice_line([], [], 0.0, 0.15, t1)
    assert "20.0%" in out, out
    assert "-1.02pp" in out, out
    assert "上一交易日" in out and "不代表今日新推荐" in out, out
    assert "+0.00%" not in out, out
    # 无 T+1 → 如实说无可用样本, 绝不编造均值
    out2 = run_afterhours._pool_advice_line([], [], 0.0, 0.15, None)
    assert "无可用样本" in out2, out2
    assert "+0.00%" not in out2, out2
    # 有当日池 → 打印真实命中率/超额
    rows = [("600000", "浦发", 1.0, 2.0, 1.0), ("600001", "乙", 1.0, -1.0, -2.0)]
    out3 = run_afterhours._pool_advice_line(rows, [1], 0.5, 0.15, t1)
    assert "1/2" in out3 and "超额" in out3, out3


def test_cyb_lead_themes_picks_robot_chain_not_semiconductor():
    """v1.44: 创业板单点独涨日的主线筛法不能沿用科创链关键词
    （当日主线是人形机器人 39 次 / 41 只涨停，不是半导体链）。"""
    themes = ["人形机器人", "汽车零部件", "AI短剧", "商业航天", "机器人零部件"]
    out = run_afterhours._cyb_lead_themes(themes)
    assert "人形机器人" in out, out
    assert "需人工确认" not in out, out
    # 无匹配 → 如实说明, 不硬凑
    out2 = run_afterhours._cyb_lead_themes(["某冷门题材"])
    assert "需人工确认" in out2, out2


# ── v1.45（2026-11-25 实战）: 极端杀跌日的"防御方向"缺失 + 追高区间写死 ──

def test_crash_day_defensive_direction_lists_actually_rising_boards():
    """v1.45: 极端杀跌日必须给出**当日真正收涨**的板块。

    2026-11-25 实测: 全市场仅 4/90 板块收涨，且全是消费医药链
    （医药商业/旅游及酒店/中药/零售）—— **红利防御关键词一个都没命中**，
    红利 helper 会说"未见红利防御领涨"，把当日唯一逆势方向整段丢掉。
    """
    industry = {"top": [
        {"name": "医药商业", "change_pct": 0.87},
        {"name": "旅游及酒店", "change_pct": 0.58},
        {"name": "中药", "change_pct": 0.44},
        {"name": "零售", "change_pct": 0.32},
        {"name": "银行", "change_pct": -0.02},
    ], "total": 90}
    out = run_afterhours._defensive_direction_crash_day(industry)
    assert "4/90" in out, out
    assert "医药商业" in out and "零售" in out, out
    assert "不构成有效防御" in out, out
    # 全市场无板块收涨 → 如实说无抗跌方向, 不硬凑
    out2 = run_afterhours._defensive_direction_crash_day(
        {"top": [{"name": "半导体", "change_pct": -7.89}], "total": 90})
    assert "无板块收涨" in out2, out2


def test_crash_day_advice_has_defensive_bullet_not_hardcoded_chase_band():
    """v1.45: 模式⑤+尾盘跳水分支的第 3 条必须是**防御方向**（数据驱动），
    且"回避追高"的涨幅区间必须来自**当日候选池真实 baseline**，
    而不是写死的 "3%-5%"（当日池 baseline 实为 +1.94%/+3.82%）。"""
    indices = {
        "sh000001": {"current": 3476.47, "change_pct": -2.03},
        "sz399001": {"current": 10086.36, "change_pct": -3.24},
        "sz399006": {"current": 2183.58, "change_pct": -4.19},
        "sz399005": {"current": 6453.99, "change_pct": -3.44},
        "sz399300": {"current": 3898.24, "change_pct": -1.65},
        "sh000688": {"current": 1186.14, "change_pct": -5.12},
    }
    hit_rows = [
        ("000400", "许继电气", 1.94, -2.36, -4.30),
        ("000158", "常山北明", 3.82, -8.95, -12.77),
    ]
    industry = {"top": [
        {"name": "医药商业", "change_pct": 0.87},
        {"name": "旅游及酒店", "change_pct": 0.58},
        {"name": "中药", "change_pct": 0.44},
        {"name": "零售", "change_pct": 0.32},
    ], "bottom": [
        {"name": "电子化学品", "change_pct": -8.24},
        {"name": "半导体", "change_pct": -7.89},
    ], "total": 90}
    gap_rows = [("科创50", 2.00, -5.12, -7.12)]
    md = run_afterhours.format_feishu(
        "2026-11-25", indices, ["流感", "零售", "回购", "AI应用"],
        {"流感": 6, "零售": 4, "回购": 3, "AI应用": 3}, {},
        hit_rows, [], hit_rows, -5.65, 0.0, -5.65,
        -2.03, -4.19, -5.12, [], 57,
        gap_md="", gap_rows=gap_rows, industry=industry,
    )
    assert "3️⃣ **防御方向：**" in md, md
    assert "医药商业" in md, md
    # 追高区间必须是当日真实 baseline, 不是写死的 3%-5%
    assert "昨日涨幅 +1.94%~+3.82% 一线" in md, md
    assert "昨日涨幅3%-5%" not in md, md
    # 极端日主线必须标低置信度
    assert "主线（低置信度）" in md, md


def test_chase_band_hint_handles_empty_and_narrow_pool():
    """v1.45: 追高区间 helper 的边界 —— 空池如实说明, 窄区间不硬凑范围。"""
    out = run_afterhours._chase_band_hint([])
    assert "无具体区间可参照" in out, out
    narrow = run_afterhours._chase_band_hint(
        [("600001", "甲", 4.00, 1.0, -3.0), ("600002", "乙", 4.10, -1.0, -5.1)])
    assert "约 +4.10% 一线" in narrow, narrow


# ── v1.46（2026-11-30 实战）: 假平稳真急涨分支编造空池均值 + 同花顺行业截断 ──

def test_surge_branch_uses_t1_not_empty_pool_avg():
    """v1.46 纪律①: 「假平稳真急涨型」分支的第 3 条不得**自己拼**候选池文案。

    2026-11-30 实测（当日候选池为空·冰点守卫短路）:
      旧代码 → 「0/0命中但仅较上证 -1.89pp、较四大核心指数 -3.67pp」
      —— `avg` 是**空集的 0.0**，`-1.89pp / -3.67pp` 是拿 0.0 去减
      上证/四大均值算出来的**编造数字**，且无视同屏已算出的
      T+1 闭环复核（0/2 = 0.0% / 均值 -0.77% / 超额 -2.65pp）。

    这正是 v1.44 抽出 `_pool_advice_line()` 要根治的缺陷，但**该分支当时
    没被改到** —— v1.45 的教训:「修先验证据再断言必须遍历全部同族分支」。
    """
    indices = {
        "sh000001": {"current": 3674.49, "change_pct": 1.89},
        "sz399001": {"current": 11153.74, "change_pct": 3.14},
        "sz399006": {"current": 2542.18, "change_pct": 4.02},
        "sz399005": {"current": 7014.58, "change_pct": 3.36},
        "sz399300": {"current": 4114.32, "change_pct": 1.26},
        "sh000688": {"current": 1422.00, "change_pct": 5.63},
    }
    # 14:45 → 15:00 时点差: 科创50 -0.52% → +5.63%（Δ=+6.15pp）
    gap_rows = [
        ("上证指数", 0.49, 1.89, 1.40),
        ("深证成指", -0.36, 3.14, 3.50),
        ("创业板指", 0.06, 4.02, 3.96),
        ("科创50", -0.52, 5.63, 6.15),
    ]
    t1 = {"prev_date": "2026-11-27", "n": 2, "hits": 0, "hit_rate": 0.0,
          "avg": -0.77, "alpha_sh": -2.65, "neg_continuation": 2}
    md = run_afterhours.format_feishu(
        "2026-11-30", indices, ["人形机器人", "华为昇腾", "算力租赁"],
        {"人形机器人": 40, "华为昇腾": 17, "算力租赁": 14}, {},
        [], [], [], 0.0, 0.0, 0.0,          # hit_rows/positives/negatives/avg 全空
        1.89, 4.02, 5.63, [], 232,
        gap_md="", gap_rows=gap_rows, industry={}, t1=t1,
    )
    assert "3️⃣ **候选池修正：**" in md, md
    # 必须用 T+1 的真实数字
    assert "-2.65pp" in md, md
    assert "上一交易日" in md and "不代表今日新推荐" in md, md
    # 绝不能出现空集 0.0 算出来的编造超额
    assert "-1.89pp" not in md, md
    assert "-3.67pp" not in md, md
    assert "0/0命中" not in md, md
    # 追高区间也必须数据驱动（空池 → 如实说明无区间可参照）
    assert "无具体区间可参照" in md, md


def test_industry_incomplete_data_must_not_render_as_decline_board():
    """v1.46 纪律②: 同花顺行业**只取到部分页**时，不得把残缺数据渲染成"跌幅榜"。

    2026-11-30 实测: 同花顺行业页按涨跌幅**降序**排列，第 2 页被 WAF 拦截
    → 只拿到 50/90 → `bottom` 其实是"涨幅榜第 46~50 名"：
    医疗服务 +2.65% / 轨交设备 +2.67% / 医疗器械 +2.81% …—
    **全是上涨的板块被标成"跌幅 Bottom5"**，而真正的跌幅榜
    （公路铁路运输 -0.72% / 银行 -0.65%）在没抓到的第 2 页。
    与 v1.28（东财涨幅/跌幅榜标签与内容相反）同族。
    """
    indices = {
        "sh000001": {"current": 3674.49, "change_pct": 1.89},
        "sz399001": {"current": 11153.74, "change_pct": 3.14},
        "sz399006": {"current": 2542.18, "change_pct": 4.02},
        "sz399005": {"current": 7014.58, "change_pct": 3.36},
        "sz399300": {"current": 4114.32, "change_pct": 1.26},
        "sh000688": {"current": 1422.00, "change_pct": 5.63},
    }
    # 截断数据：只取到涨幅前 50，bottom 全是正数
    truncated = {
        "top": [{"name": "半导体", "change_pct": 7.56},
                {"name": "自动化设备", "change_pct": 7.40}],
        "bottom": [{"name": "医疗服务", "change_pct": 2.65},
                   {"name": "轨交设备", "change_pct": 2.67},
                   {"name": "医疗器械", "change_pct": 2.81}],
        "total": 50, "returned": 50, "universe": 90, "complete": False,
        "source": "ths", "error": "第 2 页抓取失败（WAF 挡板或超时）",
    }
    md = run_afterhours.format_feishu(
        "2026-11-30", indices, ["人形机器人"], {"人形机器人": 40}, {},
        [], [], [], 0.0, 0.0, 0.0,
        1.89, 4.02, 5.63, [], 232,
        gap_md="", gap_rows=[], industry=truncated,
    )
    # 不得出现"跌幅 Bottom5"标签
    assert "跌幅 Bottom5" not in md, md
    assert "跌幅榜暂缺" in md, md
    # 上涨板块不得被当作跌幅榜内容展示
    assert "医疗服务" not in md, md


def test_industry_complete_data_still_renders_decline_board():
    """v1.46 纪律② 的反向用例: 数据完整时跌幅榜必须正常渲染（别把功能改坏）。"""
    indices = {
        "sh000001": {"current": 3674.49, "change_pct": 1.89},
        "sz399001": {"current": 11153.74, "change_pct": 3.14},
        "sz399006": {"current": 2542.18, "change_pct": 4.02},
        "sz399005": {"current": 7014.58, "change_pct": 3.36},
        "sz399300": {"current": 4114.32, "change_pct": 1.26},
        "sh000688": {"current": 1422.00, "change_pct": 5.63},
    }
    complete = {
        "top": [{"name": "半导体", "change_pct": 7.56}],
        "bottom": [{"name": "公路铁路运输", "change_pct": -0.72},
                   {"name": "银行", "change_pct": -0.65}],
        "total": 90, "returned": 90, "universe": 90, "complete": True,
        "source": "ths", "error": "push2 断连",
    }
    md = run_afterhours.format_feishu(
        "2026-11-30", indices, ["人形机器人"], {"人形机器人": 40}, {},
        [], [], [], 0.0, 0.0, 0.0,
        1.89, 4.02, 5.63, [], 232,
        gap_md="", gap_rows=[], industry=complete,
    )
    assert "跌幅 Bottom5" in md, md
    assert "公路铁路运输" in md, md
    assert "跌幅榜暂缺" not in md, md


def test_tx_industry_fallback_uses_zdf_not_zd():
    """v1.46: 腾讯行业兜底必须用 `zdf`（涨跌幅%），不能用 `zd`。

    2026-11-30 实测: 腾讯行业条目里 `zd` 是成交额类量纲 —— 误用会拿到
    「电子 +427.81%」这种明显错误的数字；`zdf` 才是涨跌幅
    （电子 +6.66% / 银行 -1.25%）。
    """
    import json as _json

    class _Resp:
        encoding = "utf-8"
        status_code = 200

        def __init__(self, payload):
            self._payload = payload

        def json(self):
            return self._payload

    payload = {"code": 0, "msg": "ok", "data": {"total": 2, "offset": 0, "rank_list": [
        {"code": "pt01801080", "name": "电子", "zdf": "6.66", "zd": "427.81"},
        {"code": "pt01801780", "name": "银行", "zdf": "-1.25", "zd": "-56.22"},
    ]}}
    orig_get = run_afterhours.requests.get if hasattr(run_afterhours, "requests") else None

    import requests as _rq
    real_get = _rq.get
    _rq.get = lambda url, **kw: _Resp(payload)
    try:
        res = run_afterhours._industry_ranking_tx(top_n=5)
    finally:
        _rq.get = real_get

    assert res["source"] == "tx", res
    assert res["complete"] is True, res
    assert res["top"][0]["name"] == "电子", res
    assert res["top"][0]["change_pct"] == 6.66, res
    assert res["bottom"][0]["name"] == "银行", res
    assert res["bottom"][0]["change_pct"] == -1.25, res
    # 绝不能出现 zd 的量纲
    assert "427.81" not in _json.dumps(res, ensure_ascii=False)


def test_tx_industry_source_label_discloses_granularity():
    """v1.46: 腾讯是**申万一级**（31 个）口径，必须披露粒度差异，
    否则用户会拿申万一级的涨跌幅去和同花顺 90 / 东财 496 直接比大小。"""
    indices = {
        "sh000001": {"current": 3674.49, "change_pct": 1.89},
        "sz399001": {"current": 11153.74, "change_pct": 3.14},
        "sz399006": {"current": 2542.18, "change_pct": 4.02},
        "sz399005": {"current": 7014.58, "change_pct": 3.36},
        "sz399300": {"current": 4114.32, "change_pct": 1.26},
        "sh000688": {"current": 1422.00, "change_pct": 5.63},
    }
    tx = {
        "top": [{"name": "电子", "change_pct": 6.66}],
        "bottom": [{"name": "银行", "change_pct": -1.25}],
        "total": 31, "returned": 31, "universe": 31, "complete": True,
        "source": "tx", "error": "push2 断连 | 同花顺: 第 1 页抓取失败",
    }
    md = run_afterhours.format_feishu(
        "2026-11-30", indices, ["人形机器人"], {"人形机器人": 40}, {},
        [], [], [], 0.0, 0.0, 0.0,
        1.89, 4.02, 5.63, [], 232,
        gap_md="", gap_rows=[], industry=tx,
    )
    assert "腾讯行业（申万一级）" in md, md
    assert "不可与其它口径直接对比" in md, md
    assert "电子 +6.66%" in md, md
    assert "银行 -1.25%" in md, md
    # 跌幅榜正常渲染（腾讯数据完整）
    assert "跌幅 Bottom5" in md, md


# ============================================================
# v2026-12-02 (P0): 14:45 时点差模块加固
#   - 指数点位 sanity check（个股串入指数列 ⇒ 该行不得进 Δ 表）
#   - 独立权威源（新浪 1 分钟 K 线 14:45 快照）交叉校验 / 纠错
# ============================================================

def _gap_indices():
    return {
        "sh000001": {"change_pct": 0.40}, "sz399001": {"change_pct": 0.55},
        "sz399006": {"change_pct": 0.62}, "sz399005": {"change_pct": 0.30},
        "sz399300": {"change_pct": -0.15}, "sh000688": {"change_pct": 1.90},
    }


def _write_gap_md(tmp_path, body, name="2026-12-02_1445_尾盘分析.md"):
    p = tmp_path / name
    p.write_text(body, encoding="utf-8")
    return str(p)


def test_gap_alert_rejects_index_row_with_stock_price(tmp_path):
    """指数行的价位量级不像指数 ⇒ 该行是**个股**，绝不能进 Δ 表。

    2026-12-02 实战: 盘中报告写 "| 上证指数 | ¥12.16 |"（实为平安银行）、
    "| 科创50 | ¥17.88 |"（实为国城矿业）—— 上游把个股当指数输出。
    """
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥12.16 | 🔴 +0.41% |\n"
        "| 科创50 | ¥17.88 | 🟢 +0.00% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], verify_authoritative=False)

    names = [r[0] for r in rows]
    assert "上证指数" not in names, f"失真行（个股串入）进了 Δ 表: {names}"
    assert "科创50" not in names, f"失真行（个股串入）进了 Δ 表: {names}"
    assert "创业板指" in names, f"正常行被误杀: {names}"
    # 失真行必须被记录下来（供上层披露）
    bad = getattr(src, "bad_rows", [])
    assert [b[0] for b in bad] == ["上证指数", "科创50"], bad
    # 没有权威源可校验时必须 fail closed —— 不得输出自信的 Δ 结论
    disc = getattr(src, "disclosure", "") or ""
    assert "指数列" in disc and "不可信" in disc, disc


def test_gap_alert_row_without_price_column_still_parses(tmp_path):
    """没有价位列的行保持旧行为（不判废）—— 老报告格式仍要能解析。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | 🟢 +0.41% |\n"
        "| 创业板指 | 🔴 +0.62% |\n",
    )
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], verify_authoritative=False)

    names = [r[0] for r in rows]
    assert names == ["上证指数", "创业板指"], names
    assert getattr(src, "disclosure", "") == "", "无价位列不应产生告警披露"
    assert getattr(src, "bad_rows", []) == []


def test_gap_alert_plausible_price_row_still_parses(tmp_path):
    """价位量级合理的行正常解析（sanity check 不能误杀正常报告）。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], verify_authoritative=False)

    names = [r[0] for r in rows]
    assert names == ["上证指数", "创业板指"], names
    assert getattr(src, "bad_rows", []) == []
    sh = next(r for r in rows if r[0] == "上证指数")
    assert abs(sh[1] - 0.41) < 0.001, sh


def test_gap_alert_authoritative_snapshot_overrides_inconsistent_file(tmp_path):
    """权威分钟线快照与文件不一致（>1pp）⇒ 用权威值 + 明示文件指数列不可信。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🟢 -0.67% |\n",
    )
    auth = {"sh000001": 0.476, "sz399006": 0.585}
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], authoritative=auth)

    cyb = next(r for r in rows if r[0] == "创业板指")
    assert abs(cyb[1] - 0.585) < 0.001, f"未采用权威值: {cyb}"
    assert abs(cyb[3] - (0.62 - 0.585)) < 0.001, cyb
    # 数据源标签换成权威源
    assert getattr(src, "label", None) == "新浪分钟线 14:45 快照（独立校验）", src.label
    assert getattr(src, "authoritative", False) is True
    # 必须明示 md 文件的指数列失真/不一致
    disc = getattr(src, "disclosure", "") or ""
    assert "指数列" in disc, disc
    assert ("不一致" in disc) or ("失真" in disc), disc
    assert "不可信" in disc, disc


def test_gap_alert_discloses_corrupt_file_when_authoritative_replaces_it(tmp_path):
    """文件有失真行 + 权威源可用 ⇒ 权威值接管，并披露文件指数列不可信。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥12.16 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    auth = {"sh000001": 0.476, "sz399006": 0.585}
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], authoritative=auth)

    names = [r[0] for r in rows]
    assert "创业板指" in names, names
    sh = next((r for r in rows if r[0] == "上证指数"), None)
    if sh is not None:
        assert abs(sh[1] - 0.476) < 0.001, f"失真行未用权威值替换: {sh}"
    disc = getattr(src, "disclosure", "") or ""
    assert "不可信" in disc, disc
    assert "新浪分钟线 14:45 快照" in disc, disc


def test_gap_alert_survives_authoritative_fetch_failure(tmp_path, monkeypatch):
    """权威源不可用（抛异常 / 返回 None）⇒ 退回文件解析，且不抛异常。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )

    def _boom(*a, **kw):
        raise RuntimeError("network down")

    monkeypatch.setattr(run_afterhours, "_fetch_gap_authoritative_snapshot", _boom)
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], date_str="2026-12-02", verify_authoritative=True)

    names = [r[0] for r in rows]
    assert names == ["上证指数", "创业板指"], names
    sh = next(r for r in rows if r[0] == "上证指数")
    assert abs(sh[1] - 0.41) < 0.001, sh

    monkeypatch.setattr(run_afterhours, "_fetch_gap_authoritative_snapshot",
                        lambda *a, **kw: None)
    md2, has_alert2, rows2, src2 = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], date_str="2026-12-02", verify_authoritative=True)
    assert [r[0] for r in rows2] == ["上证指数", "创业板指"], rows2


def test_gap_alert_no_alert_branch_states_source_and_max_delta(tmp_path):
    """未触发阈值的分支仍要说清数据源 + 最大 |Δ|。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], verify_authoritative=False)
    assert has_alert is False
    out = run_afterhours.format_feishu(
        "2026-12-02", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50,
        gap_md=md, gap_rows=rows, gap_source=src,
    )
    assert "数据源" in out, out
    assert "最大 |Δ|" in out, out


def test_gap_alert_feishu_branch_uses_authoritative_label_and_disclosure(tmp_path):
    """战报"未触发阈值"分支也要用权威源标签 + 披露文本（不能仍写文件路径）。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🟢 -0.67% |\n",
    )
    auth = {"sh000001": 0.476, "sz399006": 0.585}
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], authoritative=auth)
    out = run_afterhours.format_feishu(
        "2026-12-02", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50,
        gap_md=md, gap_rows=rows, gap_source=src,
    )
    assert "新浪分钟线 14:45 快照（独立校验）" in out, out
    assert "不可信" in out, out
    # 不得再出现"真实盘中快照"这种对未核验文件的背书
    assert "真实盘中快照" not in out, out
    assert "最大 |Δ|" in out, out


def test_gap_source_warning_not_used_for_corrupt_file(tmp_path):
    """文件指数列失真时，战报不得再用 _gap_source_warning 的"真实盘中快照"背书。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥12.16 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n"
        "> 📊 盘中子Agent | 生成时间: 14:45:01\n",
    )
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [p], verify_authoritative=False)
    out = run_afterhours.format_feishu(
        "2026-12-02", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50,
        gap_md=md, gap_rows=rows, gap_source=src,
    )
    assert "真实盘中快照" not in out, out
    assert "不可信" in out, out


def test_gap_alert_fails_closed_without_authoritative_source(tmp_path):
    """无权威源时，即便某行 Δ 超过 2pp 阈值，也**不输出**自信的 Δ 表（fail closed）。"""
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥12.16 | 🔴 +0.41% |\n"     # 失真行（个股价位）
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    # 创业板 Δ = 5.00 - 0.62 = +4.38pp，远超阈值
    indices = _gap_indices()
    indices["sz399006"] = {"change_pct": 5.00}

    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        indices, [p], verify_authoritative=False)

    assert md == "", f"失真源的 Δ 表不得输出: {md!r}"
    assert has_alert is False, "失真源不应报告阈值告警"
    # 但失真行仍被记录下来，且非失真行仍返回（供上层判断尾盘跳水）
    assert [b[0] for b in getattr(src, "bad_rows", [])] == ["上证指数"]
    assert "创业板指" in [r[0] for r in rows]


def test_gap_alert_never_hits_network_for_synthetic_files(tmp_path, monkeypatch):
    """合成/临时文件的解析绝不能触发网络请求（既有单测全部依赖这一点）。"""
    called = []

    def _spy(*a, **kw):
        called.append(a)
        return None

    monkeypatch.setattr(run_afterhours, "_fetch_gap_authoritative_snapshot", _spy)

    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥3653.22 | 🔴 +0.41% |\n"
        "| 创业板指 | ¥2484.30 | 🔴 +0.62% |\n",
    )
    run_afterhours.realtime_gap_alert(_gap_indices(), [p])
    assert called == [], f"临时文件不应触发权威源请求: {called}"

    # 非同日（历史回放）也不应触发网络
    run_afterhours.realtime_gap_alert(_gap_indices(), [p], date_str="2026-11-19")
    assert called == [], f"非同日报告不应触发权威源请求: {called}"


def test_gap_should_verify_only_for_real_same_day_reports(tmp_path):
    """_gap_should_verify 的准入条件：同日 + 真实 REPORT_DIR 下的文件。"""
    from datetime import datetime as _dt
    today = _dt.now().strftime("%Y-%m-%d")
    fake = str(tmp_path / "2026-12-02_1445_尾盘分析.md")
    open(fake, "w", encoding="utf-8").write("x")

    # 非 REPORT_DIR 下的文件 → 不校验
    assert run_afterhours._gap_should_verify(today, fake) is False
    # 无日期 / 非同日 → 不校验
    assert run_afterhours._gap_should_verify(None, fake) is False
    assert run_afterhours._gap_should_verify("1999-01-01", fake) is False


def test_gap_alert_uses_live_2026_12_02_authoritative_values(tmp_path):
    """2026-12-02 实战回归：权威分钟线 14:45 值必须逐位对上真实快照。

    真值（新浪 1 分钟 K 线 14:45 收盘 / 昨收 - 1）:
      上证 +0.476% / 深证 +0.554% / 创业板 +0.585% / 科创50 +2.208%
    文件里那 4 行全是垃圾（上证 ¥12.16=平安银行、科创50 ¥17.88=国城矿业、
    深证/创业板 % 是开盘跳空取反）—— 必须被整体替换，且 max|Δ| ≈ 0.31pp。
    """
    p = _write_gap_md(
        tmp_path,
        "| 上证指数 | ¥12.16 | 🔴 +0.41% |\n"
        "| 深证成指 | ¥11001.46 | 🟢 -0.41% |\n"
        "| 创业板指 | ¥2469.09 | 🟢 -0.67% |\n"
        "| 科创50 | ¥17.88 | 🟢 +0.00% |\n",
    )
    indices = {
        "sh000001": {"change_pct": 0.40}, "sz399001": {"change_pct": 0.55},
        "sz399006": {"change_pct": 0.62}, "sh000688": {"change_pct": 1.90},
    }
    auth = {"sh000001": 0.475539, "sz399001": 0.553945,
            "sz399006": 0.585397, "sh000688": 2.208641}

    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        indices, [p], authoritative=auth)

    by_name = {r[0]: r for r in rows}
    assert abs(by_name["上证指数"][1] - 0.4755) < 0.001, by_name["上证指数"]
    assert abs(by_name["深证成指"][1] - 0.5539) < 0.001, by_name["深证成指"]
    assert abs(by_name["创业板指"][1] - 0.5854) < 0.001, by_name["创业板指"]
    assert abs(by_name["科创50"][1] - 2.2086) < 0.001, by_name["科创50"]
    max_abs = max(abs(r[3]) for r in rows)
    assert abs(max_abs - 0.3086) < 0.001, f"max|Δ| 应为 ~0.31pp: {max_abs}"
    assert has_alert is False
    assert getattr(src, "authoritative", False) is True
    assert "科创50 价位 ¥17.88" in (getattr(src, "disclosure", "") or "")


# ── v1.47（2026-12-03 实战）: ⑩-j 标签在**无组间证据**时预判"题材方向被集中抛售" ──

def test_pool_failure_mode_10j_label_no_unverified_theme_claim():
    """2026-12-03 实战形态: 候选池 3/3 概念级命中当日主线题材 → 未命中组为空
    → `_theme_group_split()` 返回 None（无法拆分）→ 旧代码在此分支**无条件**
    写死标签"题材方向被集中抛售"，而同屏正文打印的恰恰是"题材组拆分样本不足，
    无法定位拖累方向" + 尾部追加"属题材对但未涨停，非题材错配"
    → **标签与正文自相矛盾**（说错话但不报错家族，v1.38/v1.41 同一纪律）。

    修复：仅在有组间证据（_split 存在）时断言"题材方向被集中抛售"；
    无证据时如实说"拖累方向待定"。
    """
    # 当日真实收盘: 600520 -3.76 / 603360 -3.05 / 000026 -3.36
    hit_rows = [("600520", "三佳科技", 3.61, -3.76, -7.37),
                ("603360", "百傲化学", 3.59, -3.05, -6.64),
                ("000026", "飞亚达", 3.63, -3.36, -6.99)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    # 3/3 全部持有当日主线题材 → miss_group 为空 → split 返回 None
    detail = [{"code": "600520", "themes": ["国企改革", "机器人"]},
              {"code": "603360", "themes": ["化工"]},
              {"code": "000026", "themes": ["国企改革"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 0, -3.39,
        sh_pct=-0.10, market_avg=-0.55,          # 大盘未崩
        tail_dive=False, in_hot_count=0, hot_count=92,
        theme_overlap_count=3, theme_overlap_detail=detail,
    )
    assert mode == "⑩-j", (mode, label)
    # 无组间证据 → 不得断言"题材方向被集中抛售"
    assert "题材方向被集中抛售" not in label, label
    assert "拖累方向待定" in label, label
    # 正文必须如实说明无法定位
    assert "题材组拆分样本不足" in attr, attr
    # 不得预判"题材错配"
    assert "题材错配" not in label, label
    # 大盘未崩 + 样本不足降级标注必须在
    assert "非系统性崩盘" in attr, attr
    assert "置信度低" in attr, attr


def test_fallback_advice_branch_includes_pool_guidance():
    """v1.47: 兜底分支（震荡日）必须给出候选池指引。

    2026-12-03 实战: 兜底分支只输出"大盘/主线/防御方向"三条 —— 当日候选池
    0/3 命中、均值 -3.39%、3/3 负延续（Δ 均值 -7.00pp）时，"明日观察要点"
    **只字未提候选池**，用户看完不知道池子为何全灭、该回避哪类标的。
    """
    hit_rows = [("600520", "三佳科技", 3.61, -3.76, -7.37),
                ("603360", "百傲化学", 3.59, -3.05, -6.64),
                ("000026", "飞亚达", 3.63, -3.36, -6.99)]
    positives = [r for r in hit_rows if r[3] > 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    # 当日真实指数（四大核心均值 -0.55%，走兜底"震荡"分支）
    idx = {"sh000001": {"current": 3664.02, "change_pct": -0.10},
           "sz399001": {"current": 11035.20, "change_pct": -0.25},
           "sz399006": {"current": 2464.51, "change_pct": -0.80},
           "sz399005": {"current": 6987.12, "change_pct": -0.06},
           "sz399300": {"current": 4059.93, "change_pct": -0.40},
           "sh000688": {"current": 1383.20, "change_pct": -1.04}}
    md = run_afterhours.format_feishu(
        "2026-12-03", idx, ["网络安全"], {"网络安全": 8}, {},
        hit_rows, positives, [], avg, 0.0, avg,
        -0.10, -0.80, -1.04, [], 92,
    )
    assert "3️⃣ **防御方向：**" in md, md
    # 兜底分支必须带候选池失效证据
    assert "0/3 命中" in md, md
    assert "3/3 负延续" in md, md
    # 必须给回避区间（按当日真实 baseline，不写死）
    assert "回避 昨日涨幅" in md, md
    assert "+3.59%" in md and "+3.63%" in md, md


# ── v1.48（2026-12-04 实战）: 四处"说错话但不报错"的展示层修复 ──────────

# 2026-12-04 当日真实指数（腾讯 + 新浪双源交叉校验一致）
_20261204_IDX = {"sh000001": {"current": 3618.69, "change_pct": -1.24},
                 "sz399001": {"current": 10701.06, "change_pct": -3.03},
                 "sz399006": {"current": 2354.09, "change_pct": -4.48},
                 "sz399005": {"current": 6808.39, "change_pct": -2.56},
                 "sz399300": {"current": 4005.79, "change_pct": -1.33},
                 "sh000688": {"current": 1361.08, "change_pct": -1.60}}
_20261204_OTHER = [-1.24, -3.03, -2.56, -1.33]   # 上证/深证/中小100/沪深300


def test_market_feature_detects_cyb_single_point_dump():
    """v1.48 纪律①: 「创业板 单点独跌型」必须有检测层（v1.44 独涨层的镜像）。

    2026-12-04 实战: 创业板 **-4.48%** / 深证 -3.03% / 中小100 -2.56% /
    科创50 -1.60% / 沪深300 -1.33% / 上证 -1.24%；全市场 88/90 板块下跌。
    四大核心均值 -2.59%（距极端情绪阈值 -3.0% 差 0.41pp），v1.14/v1.22/
    v1.24/v1.27/v1.28/v1.34 全部落空 → 战报标「📉 震荡偏弱」，丢掉
    "创业板单点重挫 + 主板红利抗跌"这一当天最重要的结构。
    """
    feature = run_afterhours.classify_market_feature(
        -2.59, -1.24, -4.48, -1.60, [], -2.53, _20261204_OTHER)
    assert "创业板" in feature and "独跌" in feature, feature
    assert "震荡" not in feature, feature


def test_cyb_single_dump_does_not_fire_on_broad_crash():
    """v1.48 纪律②: 科创50 同步深跌 → 属"成长方向集体杀跌"，不得判"单点"。"""
    # 科创50 也破 -3.0% → 非单点
    assert not run_afterhours._cyb_single_dump(
        -4.48, -3.60, [-1.24, -3.03, -2.56, -1.33])
    # 创业板跌幅不足 -3.0% → 绝对阈值不满足
    assert not run_afterhours._cyb_single_dump(
        -2.90, -1.60, _20261204_OTHER)
    # 价差不足 1.5pp（全市场同步杀跌）→ 非单点
    assert not run_afterhours._cyb_single_dump(
        -3.20, -2.90, [-3.00, -3.10, -2.80, -3.00])


def test_cyb_single_dump_advice_branch_has_defensive_bullet():
    """v1.48 纪律③: 新增检测层必须有**对应建议分支**（否则两屏各说各话）。

    2026-12-04: 杀跌高度集中在创业板成长链（电子化学品 -7.52% / 元件 -6.48% /
    电池 -6.02% / 能源金属 -6.29%），主板与红利防御逆势抗跌。
    """
    industry = {"top": [{"name": "白酒", "change_pct": 2.23},
                         {"name": "银行", "change_pct": 0.40},
                         {"name": "机场航运", "change_pct": -0.26}],
                "bottom": [{"name": "电子化学品", "change_pct": -7.52},
                           {"name": "元件", "change_pct": -6.48},
                           {"name": "电池", "change_pct": -6.02},
                           {"name": "能源金属", "change_pct": -6.29}],
                "total": 90, "up_boards": 2, "down_boards": 88}
    hit_rows = [("603109", "神驰机电", 3.66, -8.29, -11.95),
                ("605378", "野马电池", 3.60, -5.28, -8.88),
                ("002414", "高德红外", 4.49, -4.03, -8.52),
                ("000409", "云鼎科技", 3.09, 4.80, 1.71),
                ("002026", "山东威达", 2.96, 9.99, 7.03)]
    positives = [r for r in hit_rows if r[3] > 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    md = run_afterhours.format_feishu(
        "2026-12-04", _20261204_IDX, ["量子科技", "华为概念"], {"量子科技": 6, "华为概念": 3}, {},
        hit_rows, positives, [], avg, 7.39, -5.87,
        -1.24, -4.48, -1.60, [], 39,
        industry=industry,
    )
    # 市场特征必须说"创业板独跌"，不得退回"震荡偏弱"
    assert "创业板" in md and "独跌" in md, md
    assert "震荡偏弱" not in md, md
    # 建议段必须有防御方向（skill 推送格式第 3 条）
    assert "3️⃣ **防御方向：**" in md, md
    # 必须如实披露抗跌方向极其稀薄（仅 2/90 收涨）
    assert "2/90" in md, md
    # 必须点名杀跌重灾区（数据驱动，不写死）
    assert "电子化学品" in md, md


def test_drag_label_does_not_call_non_limit_down_a_limit_down():
    """v1.48 纪律④: 归因标签的"跌停"必须**按板块限幅判定**，不能写死。

    2026-12-04 实战: 603109 神驰机电 **-8.29%**（主板跌停应为 -10.00%）
    被旧标签说成"跌停"（拖累阈值是 -7%）→ 事实性错误，且与同屏正文的
    "独力杀跌"打架（说错话但不报错家族）。
    """
    # 主板 -8.29% → 未封跌停 → 应说"重挫"
    assert run_afterhours._drag_label("603109", -8.29) == "重挫"
    # 主板 -10.01% → 真跌停
    assert run_afterhours._drag_label("600895", -10.01) == "跌停"
    # 创业板 -12% → 20cm 限幅，未封跌停
    assert run_afterhours._drag_label("300123", -12.0) == "重挫"
    # 创业板 -20.01% → 真跌停
    assert run_afterhours._drag_label("300123", -20.01) == "跌停"
    # 科创板 -19.9% → 真跌停
    assert run_afterhours._drag_label("688123", -19.9) == "跌停"


def test_pool_attribution_label_uses_data_driven_drag_wording():
    """v1.48 纪律④续: 归因**标签**必须与拖��标的实际跌幅一致。"""
    hit_rows = [("603109", "神驰机电", 3.66, -8.29, -11.95),
                ("605378", "野马电池", 3.60, -5.28, -8.88),
                ("002414", "高德红外", 4.49, -4.03, -8.52),
                ("000409", "云鼎科技", 3.09, 4.80, 1.71),
                ("002026", "山东威达", 2.96, 9.99, 7.03)]
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    detail = [{"code": "000409", "themes": ["量子科技"]},
              {"code": "002414", "themes": ["量子科技"]}]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, 7.39, -5.87,
        sh_pct=-1.24, market_avg=-2.59,
        tail_dive=False, in_hot_count=1, hot_count=39,
        theme_overlap_count=2, theme_overlap_detail=detail,
    )
    assert "重挫" in label, label
    assert "跌停" not in label, label


def test_main_line_note_is_single_source_for_theme_concentration():
    """v1.48 纪律⑤: v1.47 承诺的"单一真源"必须**真的被调用**（此前是死代码）。

    2026-12-04 实测: `_main_line_note()` / `_theme_concentration()` 定义了却
    **无任何调用点** —— 「明日观察要点」仍写死"无绝对主线"，与「行业今日全貌」
    段按 `max_cnt < 4` 的判定可能同屏打架（v1.47 的修复根本没生效）。
    """
    ct = {"量子科技": 6, "华为概念": 3, "算力租赁": 2}
    note = run_afterhours._main_line_note(["量子科技", "华为概念", "算力租赁"], ct, 39)
    # 频次 6 >= 4 → 有相对主线，**不得**说"无绝对主线"
    assert "无绝对主线" not in note, note
    assert "6 次" in note, note
    assert "39 只" in note, note
    # 频次 2 < 4 → 无绝对主线
    note2 = run_afterhours._main_line_note(["算力租赁"], {"算力租赁": 2}, 30)
    assert "无绝对主线" in note2, note2


# ── v1.49（2026-12-07 实战）: 上游 14:45 报告"存在但指数列为空"被误判为"无报告" ──

def test_gap_alert_falls_through_to_next_candidate_when_index_column_empty(tmp_path):
    """v1.49: 候选源**存在但指数列为空**时，必须继续尝试下一个候选源。

    2026-12-07 实战: 上游 14:45 报告（`reports/{date}/盘中/{date}_1445_尾盘分析.md`）
    里「指数表现」段只有一行表头（新浪取数瞬时失败 → index_data 为空 →
    渲染循环一次都没进）→ 该文件**存在但没有一行指数**。旧代码按
    "第一个**存在**的文件"就 break → parsed=[] → 战报打印
    "无 14:45 盘中报告且尾盘选股.md 不可用"，而实际上
    ① 14:45 报告确实存在（只是指数列为空）；
    ② `{date}-尾盘选股.md`（14:55 生成）**有 4 行可用指数**。
    """
    empty = _write_gap_md(
        tmp_path,
        "**指数表现：**\n\n\n\n**尾盘特征:** ➡️ 尾盘横盘整理\n",
        name="2026-12-07_1445_尾盘分析.md",
    )
    good = _write_gap_md(
        tmp_path,
        "| 上证指数 | 🟢 -0.68% | 下跌 |\n"
        "| 深证成指 | 🟢 -0.95% | 下跌 |\n"
        "| 创业板 | 🟢 -2.25% | 下跌 |\n"
        "| 科创50 | 🟢 -2.62% | 下跌 |\n",
        name="2026-12-07-尾盘选股.md",
    )
    indices = {
        "sh000001": {"change_pct": -0.50}, "sz399001": {"change_pct": -0.95},
        "sz399006": {"change_pct": -2.25}, "sh000688": {"change_pct": -2.40},
    }
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        indices, [empty, good], verify_authoritative=False)

    names = [r[0] for r in rows]
    assert names, "指数列为空的候选源被 break 掉，没有回落到下一个候选源"
    assert "上证指数" in names, names
    assert len(rows) == 4, names
    # 数据源应指向**真正**提供指数行的那份文件
    assert "尾盘选股" in str(src), str(src)


def test_gap_alert_uses_authoritative_snapshot_when_all_files_lack_index_rows(tmp_path):
    """v1.49: 所有候选源都没有指数行、但权威快照可用 → 用它单独成表。

    旧代码此时 table 为空 → 直接返回无行 → 只能用"无法对比"兜底；
    但新浪分钟线 14:45 快照本身就是完整的 14:45 基准，完全够用。
    """
    empty = _write_gap_md(tmp_path, "**指数表现：**\n\n**尾盘特征:** 横盘\n")
    indices = {"sh000001": {"change_pct": -0.50}, "sz399006": {"change_pct": -2.25},
               "sh000688": {"change_pct": -2.40}}
    auth = {"sh000001": -0.57, "sz399006": -1.62, "sh000688": -2.06}
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        indices, [empty], authoritative=auth)

    names = [r[0] for r in rows]
    assert "上证指数" in names, names
    sh = next(r for r in rows if r[0] == "上证指数")
    assert abs(sh[1] - (-0.57)) < 0.001, sh
    assert getattr(src, "authoritative", False) is True
    disc = getattr(src, "disclosure", "") or ""
    assert "指数列为空" in disc, disc


def test_gap_alert_discloses_empty_index_column_not_missing_report(tmp_path):
    """v1.49: 文件存在但指数列为空、且无权威源 → 不得说成"无盘中报告"。

    文案必须区分"报告没生成"与"报告生成了但指数列是空的"——
    后者会让用户以为数据丢了，实际是上游取数失败只写了个空表头。
    """
    empty = _write_gap_md(tmp_path, "**指数表现：**\n\n**尾盘特征:** 横盘\n")
    md, has_alert, rows, src = run_afterhours.realtime_gap_alert(
        _gap_indices(), [empty], verify_authoritative=False)
    assert rows == [], rows
    out = run_afterhours.format_feishu(
        "2026-12-07", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50,
        gap_md=md, gap_rows=rows, gap_source=src,
    )
    assert "无 14:45 盘中报告" not in out, out
    assert "指数列为空" in out, out

# ─────────────────────────────────────────────────────────────
# v1.49 (2026-12-08): 普涨日的"跌幅榜"/"防御走弱"标签与自身数字打架
# ─────────────────────────────────────────────────────────────

def test_defensive_weak_excludes_rising_boards_from_weak_list():
    """v1.49: 跌幅榜含红利关键词但**部分为正** → 上涨的不得出现在"走弱"名单里。

    2026-12-08 实战：90 板块 88 收涨，跌幅榜为 白酒 -0.67% / 银行 -0.25% /
    保险 +0.76% / 机场航运 +1.06%。旧代码把**上涨**的保险/机场航运一并
    说成"红利防御板块走弱" —— 标签与自己打印的数字直接打架。
    """
    ind = {
        "complete": True,
        "top": [{"name": "贵金属", "change_pct": 6.23}],
        "bottom": [
            {"name": "白酒", "change_pct": -0.67},
            {"name": "银行", "change_pct": -0.25},
            {"name": "保险", "change_pct": 0.76},
            {"name": "机场航运", "change_pct": 1.06},
        ],
        "up_boards": 88, "down_boards": 2, "total": 90, "universe": 90,
    }
    out = run_afterhours._defensive_weak_industries(ind)
    # 真正下跌的仍在"走弱"名单
    assert "走弱" in out, out
    assert "白酒" in out and "银行" in out, out
    # 上涨的**不得**被说成走弱
    assert "保险" not in out, out
    assert "机场航运" not in out, out


def test_defensive_weak_all_rising_says_still_rising_not_weak():
    """v1.49: 命中红利关键词但**全部为正** → 不得说"走弱"，如实说仍在上涨。"""
    ind = {
        "complete": True,
        "top": [{"name": "贵金属", "change_pct": 6.23}],
        "bottom": [
            {"name": "保险", "change_pct": 0.76},
            {"name": "机场航运", "change_pct": 1.06},
        ],
        "up_boards": 88, "down_boards": 2, "total": 90, "universe": 90,
    }
    out = run_afterhours._defensive_weak_industries(ind)
    assert "走弱" not in out, out
    assert "仍在上涨" in out, out
    assert "88/90" in out, out


def test_defensive_weak_still_says_weak_when_boards_actually_fall():
    """v1.49 反向守护：真正下跌的红利板块**仍须**说"走弱"（别把修复做过头）。"""
    ind = {
        "complete": True,
        "top": [{"name": "贵金属", "change_pct": 6.23}],
        "bottom": [
            {"name": "证券", "change_pct": -1.20},
            {"name": "银行", "change_pct": -0.62},
            {"name": "保险", "change_pct": -0.31},
        ],
        "up_boards": 4, "down_boards": 86, "total": 90, "universe": 90,
    }
    out = run_afterhours._defensive_weak_industries(ind)
    assert "走弱" in out, out
    assert "证券" in out and "银行" in out, out


def test_hedge_note_distinguishes_real_weakness_from_relative_lag():
    """v1.49: 「恰好买在弱势侧」只在红利**真的下跌**时才能说。"""
    lag_ind = {
        "complete": True,
        "bottom": [{"name": "保险", "change_pct": 0.76},
                   {"name": "机场航运", "change_pct": 1.06}],
        "up_boards": 88, "down_boards": 2, "total": 90,
    }
    note = run_afterhours._defensive_hedge_note(lag_ind)
    assert "弱势侧" not in note, note
    assert "并非买在杀跌侧" in note, note

    down_ind = {
        "complete": True,
        "bottom": [{"name": "银行", "change_pct": -0.62}],
        "up_boards": 4, "down_boards": 86, "total": 90,
    }
    note2 = run_afterhours._defensive_hedge_note(down_ind)
    assert "弱势侧" in note2, note2


def test_industry_decline_board_relabelled_when_mixed_with_rising():
    """v1.49: 跌幅榜混有上涨板块 → 不得挂在"跌幅 Bottom5"标题下。

    2026-12-08 实战：跌幅 Bottom5 = 白酒 -0.67% / 银行 -0.25% /
    **保险 +0.76%** / **机场航运 +1.06%** / **公路铁路运输 +1.47%**
    —— 后三个是**上涨**板块，挂在"跌幅"标题下与 v1.28 同族。
    """
    ind = {
        "source": "ths", "complete": True,
        "top": [{"name": "贵金属", "change_pct": 6.23},
                {"name": "金属新材料", "change_pct": 6.13}],
        "bottom": [{"name": "白酒", "change_pct": -0.67},
                   {"name": "银行", "change_pct": -0.25},
                   {"name": "保险", "change_pct": 0.76},
                   {"name": "机场航运", "change_pct": 1.06},
                   {"name": "公路铁路运输", "change_pct": 1.47}],
        "up_boards": 88, "down_boards": 2, "total": 90, "universe": 90,
        "returned": 90, "error": "push2 断连",
    }
    out = run_afterhours.format_feishu(
        "2026-12-08", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50, industry=ind,
    )
    assert "跌幅 Bottom5" not in out, out
    assert "涨幅榜末位" in out, out
    assert "88/90" in out, out


def test_industry_decline_board_kept_when_all_bottom_actually_fell():
    """v1.49 反向守护：真·跌幅榜（末位全为负）→ 仍叫"跌幅 Bottom5"。"""
    ind = {
        "source": "ths", "complete": True,
        "top": [{"name": "贵金属", "change_pct": 6.23},
                {"name": "金属新材料", "change_pct": 6.13}],
        "bottom": [{"name": "银行", "change_pct": -1.62},
                   {"name": "白酒", "change_pct": -1.20},
                   {"name": "保险", "change_pct": -0.95}],
        "up_boards": 4, "down_boards": 86, "total": 90, "universe": 90,
        "returned": 90, "error": "push2 断连",
    }
    out = run_afterhours.format_feishu(
        "2026-12-08", _gap_indices(), [], {}, {}, [], [], [], 0.0, 0.0, 0.0,
        0.40, 0.62, 1.90, [], 50, industry=ind,
    )
    assert "跌幅 Bottom5" in out, out
    assert "涨幅榜末位" not in out, out


def test_breadth_phrase_reports_broad_rise_instead_of_hardcoded_non_broad():
    """v1.49: 「非普涨」写死 → 板块面普涨日必须如实说普涨。

    2026-12-08 实战: 90 个行业板块 88 个收涨（仅白酒/银行收跌），
    旧文案写死"非普涨"，与同屏"88/90 板块收涨"直接打架。
    """
    ind = {"up_boards": 88, "down_boards": 2, "total": 90, "universe": 90}
    out = run_afterhours._breadth_phrase(ind)
    assert "非普涨" not in out, out
    assert "普涨" in out, out
    assert "88/90" in out, out


def test_breadth_phrase_says_breadth_not_real_when_mostly_down():
    """v1.49 反向守护: 普跌日仍须说"普涨格局不成立"。"""
    ind = {"up_boards": 4, "down_boards": 86, "total": 90, "universe": 90}
    out = run_afterhours._breadth_phrase(ind)
    assert "普涨格局不成立" in out, out
    assert "4/90" in out, out


def test_breadth_phrase_handles_missing_breadth_data():
    """v1.49: 宽度数据缺失 → 不得编造普涨/分化结论。"""
    out = run_afterhours._breadth_phrase({})
    assert "缺失" in out, out
    assert "非普涨" not in out, out


# ── v1.50（2026-12-09 实战）: 板块宽度塌陷层 —— 指数温和但宽度崩了 ──────────

# 2026-12-09 当日真实数据（腾讯行情 + 同花顺行业板块，双源核对）
_20261209_IDX = {"sh000001": {"current": 3635.07, "change_pct": -0.12},
                 "sz399001": {"current": 10667.45, "change_pct": -0.94},
                 "sz399006": {"current": 2304.29, "change_pct": -1.35},
                 "sz399005": {"current": 6801.01, "change_pct": -0.79},
                 "sz399300": {"current": 3995.85, "change_pct": -0.45},
                 "sh000688": {"current": 1381.00, "change_pct": 1.09}}
# 89 个行业板块：仅 5 个收涨、84 个收跌
_20261209_IND = {
    "source": "ths", "complete": True,
    "top": [{"name": "旅游及酒店", "change_pct": 1.72},
            {"name": "电机", "change_pct": 1.66},
            {"name": "油气开采及服务", "change_pct": 0.74},
            {"name": "计算机设备", "change_pct": 0.37},
            {"name": "多元金融", "change_pct": 0.08}],
    "bottom": [{"name": "零售", "change_pct": -3.19},
               {"name": "元件", "change_pct": -2.79},
               {"name": "农产品加工", "change_pct": -2.70},
               {"name": "厨卫电器", "change_pct": -2.57},
               {"name": "饮料制造", "change_pct": -2.48}],
    "up_boards": 5, "down_boards": 84, "total": 89, "universe": 90,
    "returned": 89, "error": "push2 断连",
}


def test_breadth_collapse_detected_on_narrow_breadth_day():
    """v1.50: 89 个板块仅 5 个收涨 → 必须识别为宽度塌陷。"""
    st = run_afterhours._breadth_collapse_state(_20261209_IND)
    assert st is not None, st
    assert st["up"] == 5 and st["down"] == 84, st
    assert st["total"] == 89, st


def test_breadth_collapse_not_triggered_on_broad_rise_day():
    """v1.50 反向守护: 普涨日（88/90 收涨）不得判宽度塌陷。"""
    ind = {"up_boards": 88, "down_boards": 2, "total": 90, "universe": 90}
    assert run_afterhours._breadth_collapse_state(ind) is None


def test_breadth_collapse_requires_sufficient_sample():
    """v1.50: 板块样本过少（残缺数据）不得判塌陷，避免小样本噪声。"""
    ind = {"up_boards": 1, "down_boards": 9, "total": 10, "universe": 90}
    assert run_afterhours._breadth_collapse_state(ind) is None


def test_breadth_collapse_handles_missing_data():
    """v1.50: 宽度数据缺失 → 返回 None，绝不编造。"""
    assert run_afterhours._breadth_collapse_state({}) is None


def test_market_feature_flags_breadth_collapse_instead_of_flat_shock():
    """v1.50 核心: 指数温和但 84/89 板块下跌 → 不得标"震荡"。

    2026-12-09 实战: 四大核心均值仅 -0.33%（上证 -0.12%），按指数看是
    "震荡"；但 89 个板块只有 5 个收涨。旧代码标"➡️ 震荡"，把"绝大多数
    板块在跌、仅被少数权重股托住指数"这一当天最重要的结构整段丢掉。
    """
    feat = run_afterhours.classify_market_feature(
        -0.33, -0.12, -1.35, 1.09, [],
        other_5_avg=(-0.12 + -0.94 + -0.79 + -0.45) / 4,
        other_idx_pcts=[-0.12, -0.94, -0.79, -0.45],
        industry=_20261209_IND,
    )
    assert "宽度塌陷" in feat, feat
    assert "震荡" not in feat, feat
    assert "5/89" in feat, feat


def test_market_feature_keeps_extreme_crash_label_over_breadth_collapse():
    """v1.50: 模式⑤（极端情绪日）优先于宽度塌陷层，不与之争标签。"""
    feat = run_afterhours.classify_market_feature(
        -3.65, -2.10, -4.50, -5.12, [],
        industry={"up_boards": 4, "down_boards": 86, "total": 90},
    )
    assert "极端情绪日" in feat, feat
    assert "宽度塌陷" not in feat, feat


def test_industry_section_always_discloses_breadth():
    """v1.50: 行业段必须披露板块宽度（涨幅 Top5 在窄宽度日=全部上涨板块）。"""
    md = run_afterhours.format_feishu(
        "2026-12-09", _20261209_IDX, ["人形机器人"], {"人形机器人": 8}, {},
        [], [], [], 0.0, 0.0, 0.0, -0.12, -1.35, 1.09, [], 55,
        industry=_20261209_IND,
    )
    assert "板块宽度" in md, md
    assert "5/89" in md, md
    assert "84 个收跌" in md, md
    # 窄宽度日必须提示"涨幅 Top5 实为全部收涨板块"
    assert "全部" in md and "收涨板块" in md, md


def test_advice_branch_discloses_breadth_collapse_on_flat_index_day():
    """v1.50: 兜底分支在宽度塌陷日必须说破"指数温和但板块普跌"。"""
    hit_rows = [("603608", "天创股份", 6.74, -0.57, -7.31),
                ("000975", "山金国际", 6.57, -0.58, -7.15)]
    positives = [r for r in hit_rows if r[3] > 0]
    avg = sum(r[3] for r in hit_rows) / len(hit_rows)
    md = run_afterhours.format_feishu(
        "2026-12-09", _20261209_IDX, ["人形机器人"], {"人形机器人": 8}, {},
        hit_rows, positives, [], avg, 0.0, avg, -0.12, -1.35, 1.09, [], 55,
        industry=_20261209_IND,
    )
    assert "1️⃣ **大盘：**" in md, md
    assert "宽度塌陷" in md, md
    assert "5/89" in md, md
    # 防御方向必须披露"仅 5 个板块收涨、不构成有效防御"
    assert "5/89" in md, md
    assert "防御方向" in md, md


def test_breadth_disclosure_reports_plain_numbers_for_normal_day():
    """v1.50 反向守护: 正常宽度日披露应为"涨跌分化"，不得乱贴"普跌"。"""
    txt, collapsed = run_afterhours._breadth_disclosure(
        {"up_boards": 45, "down_boards": 45, "total": 90, "universe": 90})
    assert collapsed is False, txt
    assert "45/90" in txt, txt
    assert "涨跌分化" in txt, txt


def test_breadth_disclosure_returns_none_when_missing():
    """v1.50: 宽度数据缺失 → 不编造披露文本。"""
    txt, collapsed = run_afterhours._breadth_disclosure({})
    assert txt is None and collapsed is False, (txt, collapsed)


# ── v1.51（2026-12-14 实战）: 板块宽度普涨层 —— 指数走平但板块在涨 ────────
# 2026-12-14 当日真实数据（腾讯 + 新浪双源核对；同花顺行业 89 个板块）
_20261214_IDX = {"sh000001": {"current": 3632.59, "change_pct": 0.10},
                 "sz399001": {"current": 10748.88, "change_pct": 0.60},
                 "sz399006": {"current": 2322.64, "change_pct": 0.25},
                 "sz399005": {"current": 6815.09, "change_pct": 0.68},
                 "sz399300": {"current": 3998.25, "change_pct": 0.21},
                 "sh000688": {"current": 1333.12, "change_pct": -1.10}}
# 89 个行业板块：77 个收涨、12 个收跌（86.5% 普涨）
_20261214_IND = {
    "source": "ths", "complete": True,
    "top": [{"name": "汽车整车", "change_pct": 2.95},
            {"name": "电网设备", "change_pct": 2.62},
            {"name": "电力", "change_pct": 2.50},
            {"name": "中药", "change_pct": 2.09},
            {"name": "机场航运", "change_pct": 1.95}],
    "bottom": [{"name": "半导体", "change_pct": -0.95},
               {"name": "旅游及酒店", "change_pct": -0.87},
               {"name": "软件开发", "change_pct": -0.77},
               {"name": "电子化学品", "change_pct": -0.65},
               {"name": "影视院线", "change_pct": -0.46}],
    "up_boards": 77, "down_boards": 12, "total": 89, "universe": 90,
    "returned": 89, "error": "push2 断连",
}


def test_breadth_broad_detected_on_broad_rise_day():
    """v1.51: 89 个板块 77 个收涨（86.5%）→ 必须识别为宽度普涨。"""
    st = run_afterhours._breadth_broad_state(_20261214_IND)
    assert st is not None, st
    assert st["up"] == 77 and st["down"] == 12, st
    assert st["total"] == 89, st


def test_breadth_broad_not_triggered_on_narrow_breadth_day():
    """v1.51 反向守护: 塌陷日（5/89 收涨）不得判宽度普涨。"""
    assert run_afterhours._breadth_broad_state(_20261209_IND) is None


def test_breadth_broad_requires_sufficient_sample():
    """v1.51: 板块样本过少（残缺数据）不得判普涨，避免小样本噪声。"""
    ind = {"up_boards": 9, "down_boards": 1, "total": 10, "universe": 90}
    assert run_afterhours._breadth_broad_state(ind) is None


def test_breadth_broad_handles_missing_data():
    """v1.51: 宽度数据缺失 → 返回 None，绝不编造。"""
    assert run_afterhours._breadth_broad_state({}) is None


def test_market_feature_flags_breadth_broad_instead_of_flat_shock():
    """v1.51 核心: 指数走平但 77/89 板块上涨 → 不得标"震荡"。

    2026-12-14 实战: 四大核心均值仅 -0.04%（上证 +0.10% / 深证 +0.60% /
    创业板 +0.25% / 科创50 -1.10%），按指数看是"震荡"；但 89 个板块
    **77 个收涨**（86.5%）、51 只强势股全部涨停。旧代码标"➡️ 震荡"，
    与同屏"板块面**普涨**"直接打架，丢掉"指数只是被半导体链拖住"这一
    当天最重要的结构 —— 与 v1.50 塌陷层是**方向相反的同族缺陷**。
    """
    feat = run_afterhours.classify_market_feature(
        -0.04, 0.10, 0.25, -1.10, [],
        other_5_avg=(0.10 + 0.60 + 0.25 + 0.68 + 0.21) / 5,
        other_idx_pcts=[0.10, 0.60, 0.68, 0.21],
        industry=_20261214_IND,
    )
    assert "板块面普涨" in feat, feat
    assert "震荡" not in feat, feat
    assert "77/89" in feat, feat


def test_market_feature_keeps_extreme_crash_label_over_breadth_broad():
    """v1.51: 模式⑤（极端情绪日）优先于宽度普涨层，不与之争标签。"""
    feat = run_afterhours.classify_market_feature(
        -3.65, -2.10, -4.50, -5.12, [],
        industry={"up_boards": 88, "down_boards": 2, "total": 90},
    )
    assert "极端情绪日" in feat, feat


def test_market_feature_does_not_add_breadth_broad_to_specific_label():
    """v1.51: 已有具体结构标签时，普涨层只作附加限定，不夺主标签。"""
    feat = run_afterhours.classify_market_feature(
        2.20, 0.91, 3.40, 2.45, [], other_5_avg=1.77,
        other_idx_pcts=[0.91, 1.60, 1.90, 2.40],
        industry=_20261214_IND,
    )
    assert "成长领涨" in feat, feat
    assert "板块面普涨" in feat, feat


def test_advice_branch_discloses_breadth_broad_on_flat_index_day():
    """v1.51: 兜底分支在宽度普涨日必须说破"指数走平但板块面普涨"。"""
    md = run_afterhours.format_feishu(
        "2026-12-14", _20261214_IDX, ["DeepSeek概念"], {"DeepSeek概念": 5}, {},
        [], [], [], 0.0, 0.0, 0.0, 0.10, 0.25, -1.10, [], 51,
        industry=_20261214_IND,
    )
    assert "1️⃣ **大盘：**" in md, md
    assert "板块面普涨" in md, md
    assert "77/89" in md, md
    # 不得说"震荡"（与同屏板块宽度披露打架）
    assert "上证 +0.10%，震荡" not in md, md


# ── v1.53（2026-12-16 实战）: 宽度塌陷层的相对口径 + 三处"说错话"修复 ─────
# 2026-12-16 当日真实数据（腾讯行情 + 同花顺行业双源核对）
# 四大核心均值 +0.36%（上证 -0.15% / 深证 +0.32% / 创业板 +1.29% / 科创50 -0.00%）
# 同花顺行业 90 个板块：仅 14 个收涨、76 个收跌（收涨占比 15.6%）
# 东财行业 495 个板块：仅 80 个收涨、415 个收跌（收涨占比 16.2%）
# 板块中位数 -0.83%、40 个跌超 1%、8 个跌超 2%
_20261216_IDX = {"sh000001": {"current": 3622.14, "change_pct": -0.15},
                 "sz399001": {"current": 10806.19, "change_pct": 0.32},
                 "sz399006": {"current": 2359.21, "change_pct": 1.29},
                 "sz399005": {"current": 6869.38, "change_pct": 0.34},
                 "sz399300": {"current": 3995.20, "change_pct": 0.10},
                 "sh000688": {"current": 1343.79, "change_pct": -0.00}}
# 同花顺 90 个行业板块：仅 14 个收涨、76 个收跌
_20261216_IND = {
    "source": "ths", "complete": True,
    "top": [{"name": "能源金属", "change_pct": 1.61},
            {"name": "自动化设备", "change_pct": 1.44},
            {"name": "元件", "change_pct": 1.23},
            {"name": "消费电子", "change_pct": 1.13},
            {"name": "通信设备", "change_pct": 1.09},
            {"name": "电机", "change_pct": 0.85},
            {"name": "其他电子", "change_pct": 0.66},
            {"name": "计算机设备", "change_pct": 0.66},
            {"name": "煤炭开采加工", "change_pct": 0.61},
            {"name": "电子化学品", "change_pct": 0.48}],
    "bottom": [{"name": "旅游及酒店", "change_pct": -4.29},
               {"name": "影视院线", "change_pct": -3.26},
               {"name": "零售", "change_pct": -3.07},
               {"name": "燃气", "change_pct": -2.60},
               {"name": "美容护理", "change_pct": -2.60},
               {"name": "养殖业", "change_pct": -2.30},
               {"name": "食品加工制造", "change_pct": -2.23},
               {"name": "饮料制造", "change_pct": -2.09},
               {"name": "黑色家电", "change_pct": -1.89},
               {"name": "机场航运", "change_pct": -1.87}],
    "up_boards": 14, "down_boards": 76, "total": 90, "universe": 90,
    "returned": 90, "error": "",
}


def test_breadth_moving_ratio_excludes_flat_boards():
    """v1.53: 相对口径剔除平盘板块 → 对板块总数/数据源免疫。"""
    # 14 涨 / 76 跌 / 0 平 → 14/90
    r = run_afterhours._breadth_moving_ratio(
        {"up_boards": 14, "down_boards": 76, "total": 90})
    assert r is not None
    assert abs(r[0] - 14 / 90) < 1e-9, r
    # 平盘板块不进入分母
    r2 = run_afterhours._breadth_moving_ratio(
        {"up_boards": 14, "down_boards": 76, "total": 200})
    assert abs(r2[0] - 14 / 90) < 1e-9, r2


def test_breadth_moving_ratio_returns_none_when_missing():
    """v1.53: 数据缺失/无涨跌板块 → 返回 None，绝不编造。"""
    assert run_afterhours._breadth_moving_ratio({}) is None
    assert run_afterhours._breadth_moving_ratio(
        {"up_boards": 0, "down_boards": 0, "total": 90}) is None


def test_breadth_collapse_detected_on_20261216_narrow_breadth_day():
    """v1.53 核心: 2026-12-16 实测 14/90 收涨（15.6%）→ 必须识别为宽度塌陷。

    旧 v1.50 阈值 ≤15%（占总板块数）差 0.6pp 落空 → 战报标"震荡"。
    """
    st = run_afterhours._breadth_collapse_state(_20261216_IND)
    assert st is not None, st
    assert st["up"] == 14 and st["down"] == 76, st
    assert st["total"] == 90, st


def test_breadth_collapse_uses_relative_criterion_across_data_sources():
    """v1.53: 同一天两个数据源（89/90 vs 495/496 粒度）都必须判塌陷。"""
    ths = run_afterhours._breadth_collapse_state(_20261216_IND)
    em = run_afterhours._breadth_collapse_state(
        {"up_boards": 80, "down_boards": 415, "total": 495})
    assert ths is not None and em is not None, (ths, em)


def test_breadth_collapse_relative_criterion_immune_to_board_universe():
    """v1.53: 收涨占比 25%/75%（=平盘板块撑起来的"看起来正常"）→ 仍判塌陷。

    2026-12-16 实测平盘板块会稀释"占总板块数"口径：16 涨 / 64 跌 / 120 平
    → 占总板块数 13.3%（绝对口径已触发），但若平盘更多（16/64/200 = 7.1%）
    绝对口径会**误判为正常**，相对口径（16/80 = 20%）仍正确。
    """
    st = run_afterhours._breadth_collapse_state(
        {"up_boards": 16, "down_boards": 64, "total": 280})
    assert st is not None, st
    assert abs(st["moving_ratio"] - 0.20) < 1e-9, st


def test_breadth_collapse_not_triggered_on_balanced_day():
    """v1.53 反向守护: 涨跌各半的正常日不得判塌陷。"""
    assert run_afterhours._breadth_collapse_state(
        {"up_boards": 45, "down_boards": 45, "total": 90}) is None


def test_breadth_collapse_not_triggered_on_20261214_broad_day():
    """v1.53 反向守护: 77/89 普涨日不得判塌陷（v1.50 已有守护，此处再确认）。"""
    assert run_afterhours._breadth_collapse_state(_20261214_IND) is None


def test_breadth_broad_relative_criterion_mirror_of_collapse():
    """v1.53: 普涨层与塌陷层**成对** —— 相对口径对称生效。

    v1.49/v1.50/v1.51 的通用教训: "凡涉及涨跌方向的 helper，成对出现时
    必须一起审"。塌陷层加了相对口径，普涨层必须对称加上。
    """
    # 16 涨 / 4 跌 / 200 平 → 占总板块数 9%（绝对口径不触发），
    # 但相对口径 16/20 = 80% → 判普涨
    st = run_afterhours._breadth_broad_state(
        {"up_boards": 16, "down_boards": 4, "total": 220})
    assert st is not None, st
    assert abs(st["moving_ratio"] - 0.80) < 1e-9, st


def test_breadth_broad_not_triggered_on_20261216_narrow_day():
    """v1.53 反向守护: 14/90 塌陷日不得判普涨。"""
    assert run_afterhours._breadth_broad_state(_20261216_IND) is None


def test_market_feature_flags_breadth_collapse_on_20261216():
    """v1.53 核心: 指数温和(+0.36%)但 76/90 板块下跌 → 不得标"震荡"。"""
    feat = run_afterhours.classify_market_feature(
        0.36, -0.15, 1.29, -0.00, [],
        other_5_avg=(-0.15 + 0.32 + 0.34 + 0.10) / 4,
        other_idx_pcts=[-0.15, 0.32, 0.34, 0.10],
        industry=_20261216_IND,
    )
    assert "宽度塌陷" in feat, feat
    assert "震荡" not in feat, feat
    assert "14/90" in feat, feat


def test_breadth_disclosure_says_panic_not_divergence_on_20261216():
    """v1.53: 14/90 收涨不得说"涨跌分化"（暗示势均力敌，实际 84% 在跌）。"""
    txt, collapsed = run_afterhours._breadth_disclosure(_20261216_IND)
    assert collapsed is True, txt
    assert "普跌" in txt, txt
    assert "涨跌分化" not in txt, txt
    assert "14/90" in txt, txt


def test_breadth_disclosure_reuses_state_functions_as_single_source():
    """v1.53: 披露层与定性层共用判定函数（单一真源）→ 结构上不可能打架。"""
    txt, collapsed = run_afterhours._breadth_disclosure(_20261216_IND)
    assert collapsed == (run_afterhours._breadth_collapse_state(_20261216_IND) is not None)
    assert ("普跌" in txt) == collapsed


def test_industry_section_top5_all_claim_only_when_up_count_le_5():
    """v1.53: "涨幅 Top5 实为**全部**收涨板块"只在收涨家数 ≤5 时成立。

    2026-12-16 实测 14 个板块收涨 → Top5 只是其中前 5 名，
    旧文案说"全部" → 标签与自身数字打架。
    """
    md = run_afterhours.format_feishu(
        "2026-12-16", _20261216_IDX, ["人形机器人"], {"人形机器人": 8}, {},
        [], [], [], 0.0, 0.0, 0.0, -0.15, 1.29, -0.00, [], 35,
        industry=_20261216_IND,
    )
    assert "板块宽度" in md, md
    assert "14/90" in md, md
    assert "涨幅 Top5 实为**全部**收涨板块" not in md, md
    # 但必须仍然提示"只有少数板块收涨"
    assert "仅少数板块收涨" in md, md


def test_advice_branch_collapse_wording_matches_index_direction():
    """v1.53: 指数**涨**的日子不得说"指数被少数权重股托住"（暗示指数不涨）。

    2026-12-16 实测四大核心均值 +0.36%（指数在涨），撑起指数的是成长主线。
    """
    md = run_afterhours.format_feishu(
        "2026-12-16", _20261216_IDX, ["人形机器人"], {"人形机器人": 8}, {},
        [], [], [], 0.0, 0.0, 0.0, -0.15, 1.29, -0.00, [], 35,
        industry=_20261216_IND,
    )
    assert "1️⃣ **大盘：**" in md, md
    assert "宽度塌陷" in md, md
    assert "14/90" in md, md
    assert "权重股托住" not in md, md
    assert "少数主线拉起" in md, md


def test_advice_branch_collapse_wording_down_index_keeps_hold_phrase():
    """v1.53 反向守护: 指数**跌**的塌陷日仍应说"被少数权重股托住"。"""
    ind = dict(_20261216_IND)
    md = run_afterhours.format_feishu(
        "2026-12-09", _20261209_IDX, ["人形机器人"], {"人形机器人": 8}, {},
        [], [], [], 0.0, 0.0, 0.0, -0.12, -1.35, 1.09, [], 55,
        industry=_20261209_IND,
    )
    assert "宽度塌陷" in md, md
    assert "权重股托住" in md, md
    assert "少数主线拉起" not in md, md


# ── v1.54（2026-12-17 实战）: 「追高」断言必须先验证据 + v1.52 单一真源落地 ──

# 2026-12-17 当日真实候选池（腾讯 + 新浪双源交叉校验一致）
_20261217_POOL = [
    ("603666", "亿嘉和", 1.82, -2.75, -4.57),
    ("600114", "东睦股份", 1.81, 5.25, 3.44),
    ("601898", "中煤能源", 1.66, 0.00, -1.66),
    ("603799", "华友钴业", 1.42, -0.15, -1.57),
    ("603360", "百傲化学", 1.39, -6.79, -8.18),
    ("603051", "鹿山新材", 1.31, 10.00, 8.69),
    ("601225", "陕西煤业", 1.15, 0.76, -0.39),
    ("603608", "天创股份", 1.03, 1.49, 0.46),
    ("603307", "扬州金泉", 1.97, -0.76, -2.73),
    ("002268", "电科网安", 1.50, 10.02, 8.52),
]


def _classify_20261217(rows=None, hit_codes=None, sh_pct=-0.17):
    """按 2026-12-17 真实数据跑一遍候选池归因。

    `hit_codes`: 概念级命中主线的代码集合（默认 = 2026-12-17 真实 7 只）。
    """
    rows = rows if rows is not None else _20261217_POOL
    if hit_codes is None:
        # 2026-12-17 真实概念级命中明细（命中 7 只: 603666/600114/603799/603360/
        # 603051/603608/002268；未命中 3 只: 601898/601225/603307）
        hit_codes = {"603666", "600114", "603799", "603360",
                     "603051", "603608", "002268"}
    positives = [r for r in rows if r[3] > 0]
    negatives = [r for r in rows if r[3] <= 0]
    avg = sum(r[3] for r in rows) / len(rows)
    detail = [{"code": r[0], "themes": ["人形机器人"]} for r in rows
              if r[0] in hit_codes]
    return run_afterhours.classify_pool_failure_mode(
        rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=sh_pct, market_avg=-0.02,
        tail_dive=False, in_hot_count=2, hot_count=49,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )


def test_pool_chase_evidence_false_when_no_baseline_reaches_threshold():
    """v1.54: 2026-12-17 候选池 baseline 仅 +1.03%~+1.97% → 无追高成分。

    旧代码在「题材选择有效」分支**无条件**写死「模式①* 追高延续性失败」，
    而当日池内**无一只**达到追高门槛（+3%/+4%）→ 标签与它自己打印的
    baseline/Δ 数字同屏打架。
    """
    ev = run_afterhours._pool_chase_evidence(_20261217_POOL)
    assert ev["chase"] is False, ev
    assert ev["max"] < 3.0, ev
    # 门槛以上才算追高
    assert run_afterhours._pool_chase_evidence(
        [("600001", "甲", 4.2, 1.0, -3.2)])["chase"] is True
    assert run_afterhours._pool_chase_evidence(
        [("600001", "甲", 2.0, 1.0, -1.0),
         ("600002", "乙", 3.4, 1.0, -2.4)])["chase"] is True


def test_pool_mode_1star_label_not_claim_chase_without_evidence():
    """v1.54: ①* 标签不得在「无追高成分」时说"追高延续性失败"。"""
    mode, label, attr = _classify_20261217()
    assert mode == "①*", (mode, label)
    assert "追高延续性失败" not in label, label
    assert "无追高成分" in label, label
    # 归因正文必须披露真实 baseline 区间 + Δ 符号
    assert "无追高成分" in attr, attr
    assert "不是追高延续性失败" in attr, attr
    # 题材选择有效的事实仍须保留
    assert "题材选择有效" in label, label
    assert "主因不是题材错配" in attr, attr


def test_pool_mode_1star_chase_word_only_when_delta_actually_negative():
    """v1.54: 有追高成分但 Δ 均值未转负 → 也不得说"追高延续性失败"。

    「追高延续性失败」= 追高 **且** 延续性转负；两个断言都必须有证据。
    """
    # 命中 5 只 +10%（均值 +5.00%），未命中 5 只 0.00% → baseline +4.5%
    # → 有追高成分，但 Δ 均值 = +0.50pp **未转负**
    rows = ([(f"60000{i}", f"甲{i}", 4.5, 10.0, 5.5) for i in range(1, 6)]
            + [(f"60001{i}", f"乙{i}", 4.5, 0.0, -4.5) for i in range(1, 6)])
    mode, label, attr = _classify_20261217(
        rows, hit_codes={f"60000{i}" for i in range(1, 6)}, sh_pct=4.0)
    assert "追高延续性失败" not in label, label
    assert "Δ 均值未转负" in label, label
    assert "不是追高延续性失败" in attr, attr


def test_pool_mode_1star_keeps_chase_failure_label_when_evidence_holds():
    """v1.54 反向守护: 追高 + Δ 转负（真追高延续性失败）→ 标签不变。

    v1.38 的既有语义不得被误伤。
    """
    # 命中 5 只 +3%（均值 -0.50%，Alpha -0.50pp 未破 -1.0），未命中 5 只 -4%
    # → 有追高成分且 Δ 均值 -5.00pp **转负** → 真追高延续性失败
    rows = ([(f"60000{i}", f"甲{i}", 4.5, 3.0, -1.5) for i in range(1, 6)]
            + [(f"60001{i}", f"乙{i}", 4.5, -4.0, -8.5) for i in range(1, 6)])
    mode, label, attr = _classify_20261217(
        rows, hit_codes={f"60000{i}" for i in range(1, 6)}, sh_pct=0.0)
    assert "追高延续性失败" in label, label
    assert "实际拖累是昨日强势股追高" in attr, attr


def test_chase_band_hint_names_actual_losers_when_no_chase_in_pool():
    """v1.54: 池内无追高成分时，"回避"不得给覆盖全池的涨幅区间。

    2026-12-17 旧文案「回避 昨日涨幅 +1.03%~+1.97% 一线的追高标的」覆盖了
    池内**全部**标的（含今日涨停的 603051 / 002268）→ 用户按此回避会把
    当日最强的两只一起回避掉。
    """
    out = run_afterhours._chase_band_hint(_20261217_POOL)
    assert "无追高成分" in out, out
    assert "昨日涨幅 +1.03%~+1.97% 一线的追高标的" not in out, out
    # 必须点名今日真正回吐最大的标的
    assert "603360" in out and "百傲化学" in out, out
    # 反向守护: 有追高成分时仍给区间
    out2 = run_afterhours._chase_band_hint(
        [("600001", "甲", 4.2, -1.0, -5.2), ("600002", "乙", 5.3, -2.0, -7.3)])
    assert "昨日涨幅 +4.20%~+5.30% 一线的追高标的" in out2, out2


def test_theme_split_verdict_actually_used_not_dead_code():
    """v1.54: v1.52 的 `_theme_split_verdict()` 不得再是死代码。

    旧代码算出 `_tv` 却从不使用 → 「组间收益差必须排除重挫股污染」根本没
    落地（v1.47「承诺的单一真源是死代码」同族缺陷）。
    """
    import inspect
    src = inspect.getsource(run_afterhours.classify_pool_failure_mode)
    assert "_tv[" in src, "v1.52 的 _tv 仍未被使用"
    assert "_split_src" in src, "结论口径未走 _tv"
    # 翻转场景: 未命中组含 2 只重挫股 → 剔除后差值方向相反
    rows = [("600001", "甲", 2.0, -0.5, -2.5),
            ("600002", "乙", 2.1, -0.3, -2.4),
            ("600003", "丙", 2.0, -9.98, -11.98),
            ("600004", "丁", 2.0, -9.44, -11.44),
            ("600005", "戊", 2.0, 1.0, -1.0),
            ("600006", "己", 2.0, 1.2, -0.8)]
    detail = [{"code": "600001", "themes": ["人形机器人"]},
              {"code": "600002", "themes": ["人形机器人"]},
              {"code": "600003", "themes": ["人形机器人"]},
              {"code": "600004", "themes": ["人形机器人"]},
              {"code": "600005", "themes": ["人形机器人"]},
              {"code": "600006", "themes": ["人形机器人"]}]
    tv = run_afterhours._theme_split_verdict(rows, detail)
    assert tv["mdrag"] is not None, tv
    # 重挫股必须被披露（v1.52 规则 2: 不能藏）
    positives = [r for r in rows if r[3] > 0]
    negatives = [r for r in rows if r[3] <= 0]
    avg = sum(r[3] for r in rows) / len(rows)
    _m, _l, attr = run_afterhours.classify_pool_failure_mode(
        rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=0.0, market_avg=0.0,
        tail_dive=False, in_hot_count=0, hot_count=40,
        theme_overlap_count=6, theme_overlap_detail=detail,
    )
    assert "重挫股集中拖累" in attr, attr


# ══════════════════════════════════════════════════════════════════
# v1.55 (2026-12-18): 「有追高成分」分支的回避区间不得覆盖池内当日赢家
# ══════════════════════════════════════════════════════════════════

_20261218_POOL = [
    ("601799", "星宇股份", 1.81, -2.18, -3.99),
    ("603602", "纵横通信", 1.74, -1.24, -2.98),
    ("603370", "华新精科", 4.83, -6.79, -11.62),
    ("002149", "西部材料", 1.94, 2.03, 0.09),
    ("002553", "南方精工", 1.95, -1.50, -3.45),
    ("001221", "悍高集团", 1.76, -2.15, -3.91),
    ("002780", "三夫户外", 1.97, -0.54, -2.51),
    ("000913", "钱江摩托", 1.94, -1.81, -3.75),
    ("000526", "学大教育", 1.79, -0.81, -2.60),
    ("002835", "同为股份", 1.78, 0.00, -1.78),
]


def test_chase_band_hint_excludes_pool_winners_when_band_covers_them():
    """v1.55: 2026-12-18 —— 回避区间不得把当日唯一赢家一起扫进去。

    旧实现（v1.54）在「**有**追高成分」分支直接给池内 baseline 全区间
    min~max：2026-12-18 实测区间 +1.74%~+4.83%（9/10 只在 +1.74~+1.97%，
    仅 603370 一只达 +4.83%），而当日**唯一上涨**的 002149 西部材料
    baseline +1.94% 恰落在区间内 → 用户按此"回避"会回避掉自己的赢家，
    与同屏表格自相矛盾（v1.54 禁止的"覆盖全池 = 劝用户避开赢家"同型缺陷，
    只是分支不同）。
    """
    out = run_afterhours._chase_band_hint(_20261218_POOL)
    # 区间仍按当日真实 baseline 给出（v1.45 纪律不变）
    assert "昨日涨幅 +1.74%~+4.83% 一线" in out, out
    # 但必须显式点名排除当日上涨的标的
    assert "002149" in out and "西部材料" in out, out
    assert "不在此列" in out, out


def test_chase_band_hint_keeps_plain_band_when_no_winner_inside():
    """v1.55 反向守护: 区间内无今日上涨标的 → 文案保持简洁（v1.45/v1.54 原样）。

    v1.45 夹具（两只都跌）与 v1.54 夹具（两只都跌）必须仍是纯区间文案。
    """
    v145 = run_afterhours._chase_band_hint(
        [("000400", "许继电气", 1.94, -2.36, -4.30),
         ("000158", "常山北明", 3.82, -8.95, -12.77)])
    assert "昨日涨幅 +1.94%~+3.82% 一线的追高标的" in v145, v145
    assert "不在此列" not in v145, v145

    v154 = run_afterhours._chase_band_hint(
        [("600001", "甲", 4.2, -1.0, -5.2), ("600002", "乙", 5.3, -2.0, -7.3)])
    assert "昨日涨幅 +4.20%~+5.30% 一线的追高标的" in v154, v154
    assert "不在此列" not in v154, v154


def test_chase_band_hint_names_every_pool_winner():
    """v1.55: 池内**全部**今日上涨的标的都要点名排除（区间按构造覆盖全池）。

    区间是池内 baseline 的 min~max → 必然覆盖池内每一只 → 因此池内所有
    今日上涨的标的都必须显式排除，不能只挑其中一只。
    """
    rows = [("600001", "甲", 4.20, -1.0, -5.2),
            ("600002", "乙", 5.30, -2.0, -7.3),
            ("600003", "丙", 1.00, 3.0, 2.0),
            ("600004", "丁", 2.00, 1.5, -0.5)]
    out = run_afterhours._chase_band_hint(rows)
    assert "昨日涨幅 +1.00%~+5.30% 一线的追高标的" in out, out
    assert "丙" in out and "丁" in out, out
    assert "不在此列" in out, out


# ══════════════════════════════════════════════════════════════════
# v1.56 (2026-12-22): 「主板稳态+成长方向集体杀跌型」分支的回避区间
#   不得写死 +4%（会劝用户避开池内当日最强的赢家）
# ══════════════════════════════════════════════════════════════════

# 2026-12-22 实测候选池（盘前版 9 只，baseline = 2026-12-21 收盘涨跌幅）
_20261222_POOL = [
    ("603025", "大豪科技", 4.58, -0.07, -4.65),
    ("603730", "岱美股份", 4.45, 0.58, -3.87),
    ("002747", "埃斯顿", 4.86, -0.28, -5.14),
    ("002992", "宝明科技", 4.89, 0.96, -3.93),
    ("000837", "秦川机床", 4.51, 6.16, 1.65),
    ("002182", "宝武镁业", 4.49, 0.09, -4.40),
    ("002465", "海格通信", 4.97, -2.63, -7.60),
    ("002346", "柘中股份", 4.96, -2.43, -7.39),
    ("002313", "日海智能", 4.97, -4.37, -9.34),
]


def _v156_growth_dump_md(hit_rows):
    """跑 format_feishu 的「主板稳态+成长方向集体杀跌型」分支。"""
    industry = {
        "top": [{"name": "白酒", "change_pct": 1.69},
                 {"name": "国有大型银行", "change_pct": 1.50},
                 {"name": "股份制银行", "change_pct": 1.45}],
        "bottom": [{"name": "通信线缆及配套", "change_pct": -6.20},
                   {"name": "通信网络设备及器件", "change_pct": -5.73},
                   {"name": "印制电路板", "change_pct": -5.73}],
    }
    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = (sum(r[3] for r in hit_rows) / len(hit_rows)) if hit_rows else 0.0
    return run_afterhours.format_feishu(
        "2026-12-22", _minimal_indices(), ["人形机器人"], {"人形机器人": 5}, {},
        hit_rows, positives, negatives, avg, 1.95, -1.96,
        -0.58, -3.40, -3.73, [], 36,
        industry=industry,
    )


def test_growth_dump_branch_avoid_band_uses_chase_band_hint_not_hardcoded_4pct():
    """v1.56: 2026-12-22 —— 「成长方向集体杀跌型」分支写死「不追昨日+4%强势股」。

    旧文案（写死 "+4%"）与同屏数据**直接矛盾**:
    - 当日候选池 **9/9 只** baseline 全在 **+4.45%~+4.97%**（无一例外落在
      「+4% 一线」）→ 「不追昨日+4%强势股」覆盖**整个候选池**；
    - 而当日**唯一上涨且大幅跑赢**的 000837 秦川机床 **+6.16%**
      （baseline +4.51%）**也落在该区间内** → 用户照此"回避"会把**自己当日
      最强的赢家**一起回避掉（v1.54 明令禁止的「覆盖全池 = 劝用户避开赢家」
      同型缺陷，只是分支不同）。

    修复: 本分支的回避区间统一走 `_chase_band_hint(hit_rows)` 单一真源
    （含「今日上涨的标的不在此列」点名），不再写死 +4%。
    """
    md = _v156_growth_dump_md(_20261222_POOL)
    # 写死的旧文案必须消失
    assert "不追昨日+4%强势股" not in md, md
    # 回避区间必须来自当日真实 baseline 区间（v1.45 纪律）
    assert "昨日涨幅 +4.45%~+4.97% 一线" in md, md
    # 当日赢家必须被显式排除出回避范围（v1.55 语义）
    assert "秦川机床" in md, md
    assert "不在此列" in md, md


def test_growth_dump_branch_avoid_band_survives_empty_pool():
    """v1.56 边界: 空候选池 → 不得编造区间/数字（v1.44 `_pool_advice_line` 纪律）。"""
    md = _v156_growth_dump_md([])
    assert "不追昨日+4%强势股" not in md, md
    # 空池 → `_chase_band_hint` 如实说明无具体区间
    assert "候选池为空" in md, md


# ============================================================
# v1.57（2026-12-28）: 「全池命中主线题材」→ 组间差不可拆 →
# 旧代码无条件写"主因偏题材错配"，与尾部 in_hot 分支追加的
# "非题材错配"**同屏自相矛盾**（说错话但不报错家族）。
# 真实数据（2026-12-28 T+1 池，2026-12-25 盘前池 → 今日收盘）:
#   10 只全部持有当日主线题材（概念级 10/10）、涨停池 0/10、
#   2/10 命中、均值 -1.86%、baseline 均值 +4.01%、10/10 负延续。
# ============================================================

_20261228_T1_POOL = [
    ("600699", "均胜电子", 4.91, -3.29, -8.20),
    ("600933", "爱柯迪", 4.76, -2.46, -7.22),
    ("603305", "旭升集团", 4.72, -4.50, -9.22),
    ("603809", "豪能股份", 4.69, -1.91, -6.60),
    ("603039", "泛微网络", 3.42, -4.02, -7.44),
    ("600366", "宁波韵升", 2.71, -0.85, -3.56),
    ("600776", "东方通信", 2.57, -1.94, -4.51),
    ("603051", "鹿山新材", 2.57, -3.16, -5.73),
    ("002439", "启明星辰", 4.97, 1.09, -3.88),
    ("003013", "地铁设计", 4.75, 2.44, -2.31),
]

_20261228_T1_THEMES = ["机器人", "国企改革", "华为昇腾", "网络安全", "量子科技"]


def _t1_full_theme_overlap(pool):
    """全池命中主线题材的 concept-level detail（每只都命中）。"""
    return [{"code": r[0], "name": r[1],
             "themes": [_20261228_T1_THEMES[i % len(_20261228_T1_THEMES)]]}
            for i, r in enumerate(pool)]


def test_v157_full_theme_hit_no_theme_mismatch_contradiction():
    """v1.57: 全池命中主线题材 → 不得断言"题材错配"（与尾部"非题材错配"同屏矛盾）。"""
    pool = _20261228_T1_POOL
    detail = _t1_full_theme_overlap(pool)
    positives = [r for r in pool if r[3] > 0]
    negatives = [r for r in pool if r[3] <= 0]
    avg = sum(r[3] for r in pool) / len(pool)
    avg_pos = sum(r[3] for r in positives) / len(positives)
    avg_neg = sum(r[3] for r in negatives) / len(negatives)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        pool, avg, positives, negatives, avg_pos, avg_neg,
        -0.11, -0.51,                       # sh_pct, market_avg（大盘未崩）
        tail_dive=False, in_hot_count=0, hot_count=53,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )
    # 标签绝不能断言"题材错配"（"非题材错配"是允许且期望的）
    assert "题材错配" not in label.replace("非题材错配", ""), label
    assert "非题材错配" in label, label
    # 正文必须点明"全池命中"+"主因不是题材错配"
    assert "全池" in attr, attr
    assert "主因不是题材错配" in attr, attr
    # 归因须落在"昨日强势股追高延续性失败"（baseline 均值 +4.01%、Δ 均值为负）
    assert "追高" in label, label
    assert "延续性失败" in label, label


def test_v157_full_theme_hit_verdict_never_contradicts_tail():
    """v1.57: 归因正文与尾部 in_hot 分支结论**不得互相打架**。"""
    pool = _20261228_T1_POOL
    detail = _t1_full_theme_overlap(pool)
    positives = [r for r in pool if r[3] > 0]
    negatives = [r for r in pool if r[3] <= 0]
    avg = sum(r[3] for r in pool) / len(pool)
    avg_pos = sum(r[3] for r in positives) / len(positives)
    avg_neg = sum(r[3] for r in negatives) / len(negatives)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        pool, avg, positives, negatives, avg_pos, avg_neg,
        -0.11, -0.51, tail_dive=False, in_hot_count=0, hot_count=53,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )
    # 尾部会追加"非题材错配"（题材对但未涨停）→ 正文不得同时说"题材错配"
    assert "主因偏题材错配" not in attr, attr
    assert "题材方向本身被抛售" not in attr, attr


def test_v157_full_theme_hit_not_applied_when_partial():
    """v1.57 边界: **部分**命中（未命中组非空）→ 组间差可拆 → 走原 spread 口径。"""
    pool = _20261228_T1_POOL
    detail = _t1_full_theme_overlap(pool)[:4]   # 只有 4/10 命中
    positives = [r for r in pool if r[3] > 0]
    negatives = [r for r in pool if r[3] <= 0]
    avg = sum(r[3] for r in pool) / len(pool)
    avg_pos = sum(r[3] for r in positives) / len(positives)
    avg_neg = sum(r[3] for r in negatives) / len(negatives)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        pool, avg, positives, negatives, avg_pos, avg_neg,
        -0.11, -0.51, tail_dive=False, in_hot_count=0, hot_count=53,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )
    assert "全池" not in attr, attr


def test_v157_full_theme_hit_chase_evidence_gate():
    """v1.57: 「追高」仍必须**先验证据**（无追高成分时不得断言追高失败）。"""
    pool = [("600699", "均胜电子", 1.20, -0.50, -1.70),
            ("600933", "爱柯迪", 1.50, -0.30, -1.80),
            ("603305", "旭升集团", 1.10, 0.20, -0.90),
            ("603809", "豪能股份", 1.30, -0.10, -1.40),
            ("603039", "泛微网络", 1.40, -0.20, -1.60)]
    detail = _t1_full_theme_overlap(pool)
    positives = [r for r in pool if r[3] > 0]
    negatives = [r for r in pool if r[3] <= 0]
    avg = sum(r[3] for r in pool) / len(pool)
    avg_pos = sum(r[3] for r in positives) / len(positives) if positives else 0.0
    avg_neg = sum(r[3] for r in negatives) / len(negatives)
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        pool, avg, positives, negatives, avg_pos, avg_neg,
        -0.11, -0.51, tail_dive=False, in_hot_count=0, hot_count=53,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )
    assert "无追高成分" in label or "无追高成分" in attr, (label, attr)
    assert "追高延续性失败" not in label, label


def test_v157_ths_reason_degraded_detection():
    """v1.57: 同花顺 getharden 降级响应（reason 全为「其他」）必须被识别。"""
    degraded = [{"reason": "其他"}, {"reason": "其他"}, {"reason": "其他"}]
    assert run_afterhours._ths_reason_is_degraded(degraded) is True
    # 真实题材 → 不判降级
    ok = [{"reason": "国企改革+机器人"}, {"reason": "股份回购"}]
    assert run_afterhours._ths_reason_is_degraded(ok) is False
    # 空行 → 不判降级（无数据不是降级）
    assert run_afterhours._ths_reason_is_degraded([]) is False
    # 单一但非泛化标签 → 不判降级
    assert run_afterhours._ths_reason_is_degraded([{"reason": "机器人"}]) is False


def test_v157_ths_hot_retries_on_degraded_and_fails_closed(monkeypatch):
    """v1.57: ths_hot 遇降级响应必须**重试**；全降级则**返回空**（宁缺勿假）。"""
    calls = {"n": 0}

    class _Resp:
        def __init__(self, rows):
            self._rows = rows

        def json(self):
            return {"data": self._rows}

    def _fake_get(url, headers=None, timeout=None):
        calls["n"] += 1
        if calls["n"] <= 3:
            return _Resp([{"code": "000001", "name": "x", "reason": "其他",
                           "date": "2026-12-28", "market": 33}] * 5)
        return _Resp([{"code": "600000", "name": "浦发银行", "reason": "银行+国企改革",
                       "date": "2026-12-28", "market": 17}])

    monkeypatch.setattr("requests.get", _fake_get)
    hot = run_afterhours.ths_hot("2026-12-28")
    assert calls["n"] == 4, calls
    assert len(hot) == 1 and hot[0]["reason"] == "银行+国企改革", hot

    # 全程降级 → fail-closed 返回空
    calls2 = {"n": 0}

    def _fake_get2(url, headers=None, timeout=None):
        calls2["n"] += 1
        return _Resp([{"code": "000001", "name": "x", "reason": "其他",
                       "date": "2026-12-28", "market": 33}] * 5)

    monkeypatch.setattr("requests.get", _fake_get2)
    # 备用源也不可用 → fail-closed 返回空
    monkeypatch.setattr(run_afterhours, "_ths_limitup_pool", lambda *a, **k: [])
    hot2 = run_afterhours.ths_hot("2026-12-28", max_attempts=3)
    assert calls2["n"] == 3, calls2
    assert hot2 == [], hot2


def test_v157_ths_hot_falls_back_to_limitup_pool(monkeypatch):
    """v1.57: getharden 全程降级 → 走**涨停池 dataapi 备用源**（不静默污染题材）。"""
    class _Resp:
        def __init__(self, rows):
            self._rows = rows

        def json(self):
            return {"data": self._rows}

    monkeypatch.setattr("requests.get", lambda *a, **k: _Resp(
        [{"code": "000001", "name": "x", "reason": "其他",
          "date": "2026-12-28", "market": 33}] * 5))
    called = {"n": 0}

    def _fake_pool(date_str, *a, **k):
        called["n"] += 1
        return [{"code": "301190", "name": "善水科技", "reason": "染料中间体",
                 "date": date_str, "market": 33, "change_pct": 19.98}]

    monkeypatch.setattr(run_afterhours, "_ths_limitup_pool", _fake_pool)
    hot = run_afterhours.ths_hot("2026-12-28", max_attempts=2)
    assert called["n"] == 1, called
    assert len(hot) == 1 and hot[0]["reason"] == "染料中间体", hot
    # 题材标签不得是泛化词
    assert run_afterhours._ths_reason_is_degraded(hot) is False


def test_v158_defensive_leading_requires_top3_rank_not_just_positive():
    """v1.58: 「领涨」必须真的**领**——名次 + 符号双条件。

    2026-12-29 实战: 申万一级 31 个板块，涨幅榜为
    计算机 +2.45% / 通信 +1.87% / 社会服务 +1.35% / 汽车 +1.17% /
    机械设备 +1.16% / **银行 +0.93%（仅第 6 位）**，同时 **煤炭 -1.00% /
    公用事业 -0.77%** 走弱。v1.42 只修了**符号**（>0），没修**名次** →
    输出「红利防御今日领涨（银行 +0.93%）」，把排第 6 的微涨板块说成领涨，
    与同屏涨幅 Top5（无红利板块）+ 跌幅 Bottom5（煤炭/公用事业）直接打架，
    且会把用户引向当日真正的非主线方向。
    """
    industry = {
        "top": [
            {"name": "计算机", "change_pct": 2.45},
            {"name": "通信", "change_pct": 1.87},
            {"name": "社会服务", "change_pct": 1.35},
            {"name": "汽车", "change_pct": 1.17},
            {"name": "机械设备", "change_pct": 1.16},
            {"name": "银行", "change_pct": 0.93},
        ],
        "bottom": [
            {"name": "煤炭", "change_pct": -1.00},
            {"name": "公用事业", "change_pct": -0.77},
        ],
    }
    out = run_afterhours._defensive_strong_industries(industry)
    assert "今日领涨（" not in out, out
    assert "未领涨" in out, out
    assert "银行 +0.93%" in out, out
    # 必须披露红利内部走弱方向（煤炭/公用事业）
    assert "煤炭" in out and "公用事业" in out, out
    # 必须报出"排第几"作为"未领涨"的证据
    assert "第 6 位" in out, out


def test_v158_defensive_still_says_leading_when_board_is_top3():
    """v1.58 回归守护: 防御板块真在涨幅榜前 3 且为正 → 仍应说「领涨」。"""
    industry = {
        "top": [
            {"name": "国有大型银行Ⅲ", "change_pct": 2.39},
            {"name": "通信", "change_pct": 1.20},
            {"name": "保险Ⅲ", "change_pct": 0.85},
        ],
        "bottom": [{"name": "煤炭", "change_pct": -1.10}],
    }
    out = run_afterhours._defensive_strong_industries(industry)
    assert "今日领涨（" in out, out
    assert "国有大型银行Ⅲ +2.39%" in out, out


def test_v158_defensive_leading_discloses_internal_divergence():
    """v1.58: 领涨时若红利内部有走弱方向，必须一并披露（不得藏）。"""
    industry = {
        "top": [
            {"name": "银行", "change_pct": 2.00},
            {"name": "通信", "change_pct": 1.50},
            {"name": "计算机", "change_pct": 1.20},
        ],
        "bottom": [{"name": "煤炭", "change_pct": -1.30}],
    }
    out = run_afterhours._defensive_strong_industries(industry)
    assert "今日领涨（" in out, out
    assert "煤炭 -1.30%" in out, out


def test_v158_near_limit_stock_not_called_not_limit_up():
    """v1.58: 接近涨停未封板的标的不得被说成「未涨停」。

    2026-12-29 实战: 603112 华翔股份收盘 +9.98%（涨停价 28.44，收盘 28.43），
    同屏表格印「✅ 强势延续 +9.98%」，归因段却写「题材对但未涨停」—— 用户
    当日最强的票被说成"没涨停"，与表格直接矛盾。修复后必须点名披露。
    """
    hit_rows = [
        ("603112", "华翔股份", 1.97, 9.98, 8.01),
        ("600259", "中稀有色", 1.97, 0.80, -1.17),
    ]
    mode, label, attr = run_afterhours.classify_pool_failure_mode(
        hit_rows, 5.39, [hit_rows[0], hit_rows[1]], [hit_rows[0]], 5.39, 0.0,
        0.25, 0.32,
        tail_dive=False, in_hot_count=0, hot_count=69,
        theme_overlap_count=1,
        theme_overlap_detail=[{"code": "603112", "themes": ["机器人"]}],
    )
    assert "未涨停" not in attr, attr
    assert "603112" in attr and "9.98%" in attr, attr
    assert "未封板" in attr, attr


def test_v158_defensive_excludes_power_equipment_board():
    """v1.58: 「电力」关键词不得把**电力设备**（成长制造）算进红利防御。

    2026-12-29 实测: 跌幅榜含 电力设备 -1.25%，旧代码因 "电力" 子串命中
    把它列为"红利内部走弱"，与"红利防御"标签自相矛盾。
    """
    industry = {
        "top": [{"name": "银行", "change_pct": 0.93}],
        "bottom": [
            {"name": "电力设备", "change_pct": -1.25},
            {"name": "煤炭", "change_pct": -1.00},
        ],
    }
    out = run_afterhours._defensive_strong_industries(industry)
    assert "电力设备" not in out, out
    assert "煤炭" in out, out


# ── v1.59 (2026-12-30) 归因「追高门槛」措辞必须走单一真源 ──────────────
_20261230_POOL = [
    ("603298", "杭叉集团", 4.18, -1.29, -5.47),
    ("603232", "格尔软件", 4.08, -3.47, -7.55),
    ("603122", "合富中国", 3.81, -9.97, -13.78),
    ("600536", "中国软件", 3.67, 0.88, -2.79),
    ("600776", "东方通信", 2.96, -0.88, -3.84),
    ("603997", "继峰股份", 4.61, -3.54, -8.15),
    ("603307", "扬州金泉", 4.06, -1.12, -5.18),
    ("000555", "神州信息", 4.24, -4.88, -9.12),
    ("002724", "海洋王", 3.75, -10.00, -13.75),
    ("002017", "东信和平", 3.72, -0.09, -3.81),
]


def _classify_20261230(rows=None):
    """按 2026-12-30 真实数据跑一遍候选池归因（⑩-j 局部崩盘）。"""
    rows = rows if rows is not None else _20261230_POOL
    positives = [r for r in rows if r[3] > 0]
    negatives = [r for r in rows if r[3] <= 0]
    avg = sum(r[3] for r in rows) / len(rows)
    # 概念级命中当日 Top 题材: 603232/600536/600776/002017（网络安全/中字头/国企改革）
    hit_codes = {"603232", "600536", "600776", "002017"}
    detail = [{"code": r[0], "themes": ["网络安全"]} for r in rows
              if r[0] in hit_codes]
    return run_afterhours.classify_pool_failure_mode(
        rows, avg, positives, negatives,
        sum(r[3] for r in positives) / len(positives),
        sum(r[3] for r in negatives) / len(negatives),
        sh_pct=0.59, market_avg=0.14,
        tail_dive=False, in_hot_count=0, hot_count=49,
        theme_overlap_count=len(detail), theme_overlap_detail=detail,
    )


def test_v159_attribution_chase_threshold_uses_single_source():
    """v1.59: 归因「达/未达追高门槛」不得写死，须走 `_pool_chase_evidence`。

    2026-12-30 实战: 候选池 baseline 均值 **+3.91%**（≥+3% → 追高**成立**），
    但旧代码在 ⑤ / ⑩-j 三个分支里**硬编码**「（未达追高门槛）」→ 与**同屏**
    「明日观察要点」里 `_chase_band_hint()` 输出的「回避…一线的**追高标的**」
    **直接打架**（说错话但不报错家族）。
    """
    ev = run_afterhours._pool_chase_evidence(_20261230_POOL)
    assert ev["chase"] is True, ev          # +3.91% ≥ +3% → 追高成立
    assert abs(ev["avg"] - 3.91) < 0.02, ev

    mode, label, attr = _classify_20261230()
    assert mode == "⑩-j", (mode, label)
    # 归因正文不得写"未达追高门槛"（与同屏"追高标的"打架）
    assert "未达追高门槛" not in attr, attr
    assert "已达追高门槛" in attr, attr
    # 且必须披露真实 baseline 均值，供读者核对
    assert "+3.91%" in attr, attr


def test_v159_no_chase_pool_still_says_below_threshold():
    """v1.59 反向守护: 确实无追高成分时，仍须如实说"未达追高门槛"。"""
    low = [(r[0], r[1], 1.20, r[3], r[4]) for r in _20261230_POOL]
    ev = runafterhours_chase = run_afterhours._pool_chase_evidence(low)
    assert ev["chase"] is False, ev
    mode, label, attr = _classify_20261230(rows=low)
    assert "未达追高门槛" in attr, attr
    assert "已达追高门槛" not in attr, attr


# ══════════════════════════════════════════════════════════════════════
# v1.60（2026-12-31 实战）— 普涨日「跌幅榜/指数走平」措辞与自身数字打架
# ══════════════════════════════════════════════════════════════════════
# 2026-12-31 实测（腾讯收盘行情 + 腾讯行业申万一级 31 个板块，双源核对）：
#   上证 +0.76% / 深证 +1.68% / 创业板 +1.45% / 科创50 +1.69%（四大核心均值 +1.40%）
#   31 个板块 **30 个收涨、仅 1 个收跌**（银行 -1.64%）
#   涨幅榜末位：家用电器 +0.08% / 食品饮料 +0.11% / 公用事业 +0.26%（**仍为正**）
_20261231_IND = {
    "source": "tx", "complete": True,
    "top": [{"name": "计算机", "change_pct": 6.16},
            {"name": "有色金属", "change_pct": 4.26},
            {"name": "汽车", "change_pct": 2.57},
            {"name": "传媒", "change_pct": 2.52},
            {"name": "国防军工", "change_pct": 2.41}],
    # 跌幅榜 = 相对排序；末位 4 条里只有 银行 真的下跌
    "bottom": [{"name": "银行", "change_pct": -1.64},
               {"name": "家用电器", "change_pct": 0.08},
               {"name": "食品饮料", "change_pct": 0.11},
               {"name": "公用事业", "change_pct": 0.26}],
    "up_boards": 30, "down_boards": 1, "total": 31, "universe": 31,
    "returned": 31,
}


def test_v160_growth_bottom_never_calls_rising_board_a_loser():
    """v1.60 核心: 普涨日跌幅榜末位仍为正 → 不得把**上涨**板块说成「跌幅榜」。

    2026-12-31 实战: 旧输出「今日跌幅榜集中在 银行 -1.64% / 家用电器 +0.08% /
    食品饮料 +0.11%」→ 与同屏「涨幅榜末位（相对排序，非跌幅榜）… 正数表示
    该板块仍在上涨」**直接打架**（v1.49 同族，当时只修了展示层与"走弱"侧）。
    """
    out = run_afterhours._growth_bottom_industries(_20261231_IND)
    assert "银行 -1.64%" in out, out
    # 上涨的板块不得被列进「跌幅榜」
    assert "+0.08%" not in out, out
    assert "+0.11%" not in out, out


def test_v160_growth_bottom_says_no_loser_when_none_fell():
    """v1.60 反向守护: 全部板块收涨时如实说「今日无板块收跌」。"""
    ind = {
        "top": [{"name": "计算机", "change_pct": 3.0}],
        "bottom": [{"name": "银行", "change_pct": 0.12},
                   {"name": "煤炭", "change_pct": 0.30}],
        "up_boards": 31, "down_boards": 0, "total": 31,
    }
    out = run_afterhours._growth_bottom_industries(ind)
    assert "无板块收跌" in out, out
    assert "跌幅榜集中在" not in out, out


def test_v160_growth_bottom_still_reports_losers_on_down_day():
    """v1.60 回归守护: 真有下跌板块时行为不变（不得因修复而丢失领跌榜）。"""
    ind = {"top": [{"name": "银行", "change_pct": 1.0}],
           "bottom": [{"name": "半导体", "change_pct": -5.09},
                      {"name": "元件", "change_pct": -5.13}],
           "up_boards": 5, "down_boards": 84, "total": 89}
    out = run_afterhours._growth_bottom_industries(ind)
    assert "跌幅榜集中在" in out, out
    assert "半导体 -5.09%" in out, out


def test_v160_kill_zone_note_empty_when_no_board_fell():
    """v1.60: 无板块收跌时不得说「属杀跌重灾区，勿抄底」（会劝人避开涨得最好的）。"""
    assert run_afterhours._kill_zone_note(
        {"bottom": [{"name": "银行", "change_pct": 0.12}],
         "up_boards": 31, "down_boards": 0, "total": 31}) == ""
    # 真有杀跌时照旧给出
    out = run_afterhours._kill_zone_note(
        {"bottom": [{"name": "半导体", "change_pct": -5.09}],
         "up_boards": 5, "down_boards": 84, "total": 89})
    assert "杀跌重灾区" in out and "半导体 -5.09%" in out, out


def test_v160_drag_direction_note_lists_only_real_losers():
    """v1.60: 「拖累方向」只能列真正收跌的板块（普涨日唯一拖累 银行 -1.64%）。"""
    out = run_afterhours._drag_direction_note(_20261231_IND)
    assert "银行 -1.64%" in out, out
    assert "+0.08%" not in out, out
    assert "+0.11%" not in out, out
    # 无板块收跌 → 如实说"无拖累方向"
    out2 = run_afterhours._drag_direction_note(
        {"bottom": [{"name": "银行", "change_pct": 0.12}],
         "up_boards": 31, "down_boards": 0, "total": 31})
    assert "无拖累方向" in out2, out2
    assert "+0.12%" in out2, out2


def test_v160_broad_breadth_label_not_flat_index_when_index_soared():
    """v1.60 核心: 指数同步走强日不得标「指数走平」（与同屏 +1.40% 打架）。

    2026-12-31 实测四大核心均值 **+1.40%**（上证 +0.76% / 深证 +1.68% /
    创业板 +1.45% / 科创50 +1.69%），30/31 板块收涨。v1.51 的宽度普涨层
    把「指数走平」写死 → 与同屏指数数字方向打架（v1.53 塌陷层已做过
    方向分流，普涨层漏了 = 镜像盲区）。
    """
    feat = run_afterhours.classify_market_feature(
        1.40, 0.76, 1.45, 1.69, [],
        other_5_avg=(0.76 + 1.68 + 1.93 + 0.89) / 4,
        other_idx_pcts=[0.76, 1.68, 1.93, 0.89],
        industry=_20261231_IND,
    )
    assert "走平" not in feat, feat
    assert "板块面普涨" in feat, feat
    assert "30/31" in feat, feat


def test_v160_broad_breadth_label_keeps_flat_when_index_really_flat():
    """v1.60 回归守护: 指数真走平（2026-12-14 avg -0.04%）仍用「指数走平」。"""
    feat = run_afterhours.classify_market_feature(
        -0.04, 0.10, 0.25, -1.10, [],
        other_5_avg=(0.10 + 0.60 + 0.25 + 0.68 + 0.21) / 5,
        other_idx_pcts=[0.10, 0.60, 0.68, 0.21],
        industry=_20261214_IND,
    )
    assert "指数走平" in feat, feat
    assert "板块面普涨" in feat, feat


def test_v160_attr_heading_does_not_repeat_mode_number():
    """v1.60: 归因标题不得印两遍模式号（旧输出「④-a 模式④-a 健康中等命中」）。"""
    h = run_afterhours._attr_heading("④-a", "模式④-a 健康中等命中（跑赢大盘）")
    assert h == "模式④-a 健康中等命中（跑赢大盘）", h
    assert h.count("④-a") == 1, h
    # label 不带"模式"前缀时仍须保留短码
    h2 = run_afterhours._attr_heading("⑨", "某自定义标签")
    assert h2.startswith("⑨"), h2
    assert run_afterhours._attr_heading("", "仅有标签") == "仅有标签"
    assert run_afterhours._attr_heading("⑨", "") == "⑨"


def test_v160_tx_fallback_discloses_real_reason_not_hardcoded_waf():
    """v1.60: 降级原因必须按**真实错误**说，不得写死「同花顺亦被 WAF 拦截」。

    2026-12-31 实战: 同花顺兜底真实失败原因是
    `No module named 'akshare.stock_feature'`（依赖缺失），战报却写
    「同花顺亦被 WAF 拦截」→ 让用户去排查 WAF/换 IP，而真正要做的是装依赖。
    """
    idx = {
        "sh000001": {"current": 3610.97, "change_pct": 0.76},
        "sz399001": {"current": 10497.77, "change_pct": 1.68},
        "sz399006": {"current": 2227.20, "change_pct": 1.45},
        "sz399005": {"current": 6712.54, "change_pct": 1.93},
        "sz399300": {"current": 3985.80, "change_pct": 0.89},
        "sh000688": {"current": 1238.45, "change_pct": 1.69},
    }
    ind = dict(_20261231_IND)
    ind["error"] = ("push2:ProxyError | 同花顺: ths 行业接口失败: "
                    "No module named 'akshare.stock_feature'")
    md = run_afterhours.format_feishu(
        "2026-12-31", idx, ["网络安全"], {"网络安全": 8}, {},
        [], [], [], 0.0, 0.0, 0.0, 0.76, 1.45, 1.69, [], 80,
        gap_md="", gap_rows=[], industry=ind,
    )
    assert "依赖缺失" in md, md
    assert "非 WAF" in md, md
    # 不得再断言被 WAF 拦截
    assert "同花顺亦被 WAF 拦截" not in md, md


def test_v161_holiday_run_short_circuits_without_writing_or_pushing(tmp_path, monkeypatch, capsys):
    """v1.61: 非交易日（法定节假日落在工作日）必须短路 — 不写文件、不推送。

    2027-01-01（元旦，周五）15:30 的 cron 照常触发，但腾讯行情时间戳仍是
    20261231、同花顺 getharden 返回上一交易日同一批 79 条记录，当日
    `选股报告.md` 也是同批陈旧数据重跑 → 「候选池命中率」与收盘价自指。
    """
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    called = {"n": 0}

    def _boom(_date):
        called["n"] += 1
        raise AssertionError("非交易日不得调用 generate_full_report")

    monkeypatch.setattr(run_afterhours, "generate_full_report", _boom)
    monkeypatch.setattr(run_afterhours.sys, "argv", ["run_afterhours.py", "2027-01-01"])

    run_afterhours.main()

    assert called["n"] == 0
    assert not list(tmp_path.iterdir())
    out = capsys.readouterr().out
    assert "非交易日" in out


def test_v161_weekend_also_short_circuits(tmp_path, monkeypatch):
    """周末同样短路（cron 若误配成每天跑，周六周日也不该出战报）。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(
        run_afterhours, "generate_full_report",
        lambda _d: (_ for _ in ()).throw(AssertionError("周末不得生成")),
    )
    monkeypatch.setattr(run_afterhours.sys, "argv", ["run_afterhours.py", "2027-01-02"])

    run_afterhours.main()

    assert not list(tmp_path.iterdir())


def test_v161_force_flag_bypasses_holiday_guard(tmp_path, monkeypatch):
    """--force（调试用）仍可强制生成，便于节假日排查脚本。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(run_afterhours, "generate_full_report",
                        lambda _d: ("feishu-preview", "full-body"))
    monkeypatch.setattr(
        run_afterhours.sys, "argv",
        ["run_afterhours.py", "2027-01-01", "--no-feishu", "--force"],
    )

    run_afterhours.main()

    assert (tmp_path / "2027-01-01-盘后战报.md").read_text(encoding="utf-8") == "full-body"


def test_v161_trading_day_not_short_circuited(tmp_path, monkeypatch):
    """交易日（2026-12-31）不能被守卫误杀。"""
    monkeypatch.setattr(run_afterhours, "REPORT_DIR", str(tmp_path))
    seen = {}

    def _gen(d):
        seen["date"] = d
        return ("f", "body")

    monkeypatch.setattr(run_afterhours, "generate_full_report", _gen)
    monkeypatch.setattr(
        run_afterhours.sys, "argv",
        ["run_afterhours.py", "2026-12-31", "--no-feishu"],
    )

    run_afterhours.main()

    assert seen["date"] == "2026-12-31"
    assert (tmp_path / "2026-12-31-盘后战报.md").exists()
