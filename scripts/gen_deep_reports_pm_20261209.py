#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 2026-12-09 尾盘深度分析报告 (Top5)"""
import json, os, sys

sys.path.insert(0, os.path.expanduser("~/code/AAna/scripts"))
from deep_pm_official_20261209 import OFFICIAL

TODAY = "2026-12-09"
BASE = os.path.expanduser("~/code/AAna")
JSON_PATH = f"{BASE}/data/deep_analysis_pm_20261209.json"
REPORTS = f"{BASE}/reports"

REPORT_TARGET = {"000975": 28.18, "603663": 33.09, "603608": 21.15, "603306": 48.59, "002625": 19.06}

d = json.load(open(JSON_PATH))
by_code = {r["code"]: r for r in d["results"]}

TEMPLATE = """# {today} 尾盘深度分析 — {code} {name}

> 生成时间: 2026-12-09 15:0x | 目标事件: **2026-12-09 尾盘决策 (14:48 尾盘选股) → 2026-12-10 开盘执行 (T+1)**
> 行业: {ind} | v2.5 尾盘原始筛选分: {v24} | 引擎: 技术面50% + 基本面30% + 估值面20%

## 一、投资评级与关键位

| 项目 | 值 |
|---|---|
| 投资评级 | **{rating}** |
| 综合评分 | **{total}** (0-100, 修正前 {total_raw}) |
| 分项 | 技术 {tech}/55 · 基本面 {fund}/30 · 估值 {val}/15 |
| 现价 | ¥{price} (今日 {chg}) |
| 目标价 | ¥{target} (尾盘报告目标 {tgt_rep}) |
| 止损价 | ¥{stop} |
| 现价买入 R:R | {rr_up} / {rr_dn} = **{rr}** |
{marks}

## 二、核心逻辑 (主营业务)

{biz}

{logic}

## 三、基本面快照 (2026 三季报累计 · 官方公告核验)

| 指标 | 值 | 同比/变动 |
|---|---|---|
{fin_rows}

**2026 Q3 单季:**

| 指标 | 值 | 同比/变动 |
|---|---|---|
{q3_rows}

**2025 全年:**

| 指标 | 值 | 同比/变动 |
|---|---|---|
{y_rows}

**增长质量详析:**

{gq}

## 四、估值

PE_TTM {pe} / PB {pb} / 总市值 {mcap} 亿

**{kfpe_line}**

{peg_line}

## 五、技术面 (120 日 · 末日 {last_date})

{tech_rows}

- 均线多头硬筛: {ma_note}
- 尾盘策略契合: {strat_line}

## 六、板块胜率 (策略回测样本)

- 本板块键: **{sector_key}** 胜率 {sector_wr}
- 邻近板块: {sector_near}
- 整体胜率库: {n_keys} 键 / 整体胜率 {overall}%

## 七、治理与风险核查 (官方公告逐项)

{gov}

## 八、缓释与亮点

{extra}

## 九、执行建议

{exec_txt}

---
*本报告基于公开信息与官方公告核验, 仅供研究参考, 不构成投资建议。数据口径: 2026 三季报 (未经审计) + 2026-12-09 盘中快照。*
"""


def build(code):
    r = by_code[code]
    o = OFFICIAL[code]
    q = r["quality"]
    ts = r["tech_stat"]
    price, target, stop = r["price"], r["target"], r["stop"]
    up = (target / price - 1) * 100
    dn = (stop / price - 1) * 100
    rr = abs(up / dn) if dn else 0

    marks = []
    if q.get("applied"):
        marks.append(f"- ⚠️ **增长质量修正已触发**: 归母 {q['gm_yoy']:+.1f}% → 扣非 {q['kf_yoy']:+.1f}% 重算")
    if r.get("distorted"):
        marks.append("- ⚠️ **估值面失真修正已触发** (10-28 规则)")
    if r.get("pe_low_trap"):
        marks.append("- ⚠️ **PE 过低陷阱已触发** (11-17 规则)")
    if not marks:
        marks.append("- 增长质量 / 估值失真 / PE 过低陷阱 **三项修正规则均未触发** (分数未改写)")
    marks.append(f"- 策略契合度: {'✅ 符合买入条件 #2 (当日 -3%~0%)' if r['strat_fit'] else '❌ 不符合买入条件 #2 (红涨/非回调档, 属追高档)'}")
    if code == "603608":
        marks.append("- 🚨 **引擎读数符号错误 (本次官方核验抓到)**: akshare 报「归母 -410.3% / 扣非 -225.3%」, 官方三季报实为 **归母 1,621.73 万 (+410.33% 扭亏) / 扣非 1,374.66 万 (+225.27% 扭亏)** —— 负基数下扭亏被误读为大幅下滑, **41.5 分「减持」建立在错误输入上, 结论不可直接采信** (但修正后仍不建议买入, 理由见第八节)")

    fin_rows = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in o["fin"])
    q3_rows = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in o["q3"])
    y_rows = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in o["y2025"])

    gap = q["gap_pp"]
    if gap is None:
        gq = "- 增速差数据缺失"
    elif gap >= 15:
        gq = f"- 归母 {q['gm_yoy']:+.1f}% / 扣非 {q['kf_yoy']:+.1f}% (增速差 **{gap:+.2f}pp** → 归母被非经常性灌水)"
    elif gap <= -15:
        gq = f"- 归母 {q['gm_yoy']:+.1f}% / 扣非 {q['kf_yoy']:+.1f}% (增速差 **{gap:+.2f}pp → 非经常性为负, 扣非口径比归母更干净**) (11-27 负 gap 变体)"
    else:
        gq = f"- 归母 {q['gm_yoy']:+.1f}% / 扣非 {q['kf_yoy']:+.1f}% (增速差 {gap:+.2f}pp → 未达 15pp 阈值, 不触发修正)"
    gq += (f"\n- 经营现金流 {q['ocf_cum_yi']} 亿 (归母 {q['gm_cum_yi']} 亿, |OCF|/归母 {q['ocf_ratio']*100:.0f}%)"
           f"\n- 归母TTM / 营收TTM = {q['gm_rev_ratio']} (>3 才是 PE 过低陷阱, 本股{'命中' if r.get('pe_low_trap') else '未命中'})"
           f"\n- 资产负债率 {round(r.get('debt_ratio'),2)}%")
    if q.get("q_gm_yoy") is not None:
        gq += f"\n- **Q3 单季**: 归母 {q['q_gm_yoy']:+.2f}% / 扣非 {q.get('q_kf_yoy') if q.get('q_kf_yoy') is None else format(q['q_kf_yoy'], '+.2f')}% → {'单季已失速, 必须看扣非口径' if (q['q_gm_yoy'] < 0 or (q.get('q_kf_yoy') or 0) < 10) else '单季仍在加速'}"

    kf_pe = r.get("kf_pe")
    kfpe_line = (f"扣非 TTM {q['kf_ttm_yi']} 亿 → 真实扣非 PE **{kf_pe}x**" if kf_pe else "扣非 TTM 数据缺失")
    if q.get("q_kf_yi"):
        rr_pe = round(r.get("mcap_total_yi", 0) / (q["q_kf_yi"] * 4), 2) if q["q_kf_yi"] else None
        if rr_pe:
            kfpe_line += f"; **Q3 单季扣非年化 {q['q_kf_yi']*4:.2f} 亿 → run-rate PE ~{rr_pe}x**"
    peg = r.get("peg")
    peg_line = (f"**PEG = 扣非PE / 扣非增速 = {kf_pe} / {q['kf_yoy']:.1f} = {peg}**" if (kf_pe and peg) else "**PEG 不可用 (扣非增速为负)**")

    tech_rows = "\n".join(f"- {x}" for x in r["tech_notes"])
    strat_line = (f"今日涨跌 {r['chg_report']:+.2f}% (买入条件 #2 要求 -3%~0% → **契合**) + {'价格在 MA5 上方 ✓' if price > (ts.get('ma5') or 0) else '价格低于 MA5 ✗'}"
                  if r["strat_fit"] else
                  f"今日涨跌 {r['chg_report']:+.2f}% (买入条件 #2 要求 -3%~0% → **不契合, 追高档**)")

    gov = "\n".join(f"**{a}** — {b}\n" for a, b in o["gov"])
    gov += f"\n**官方来源**: {o['src']}"

    ma5, ma20, ma60 = ts.get("ma5"), ts.get("ma20"), ts.get("ma60")
    low = min(ma5, ma20)
    if code == "000975":
        exec_txt = f"""- **执行姿态**: **今日 -0.78% 属回调档 (符合策略买入条件 #2), 但位置偏高 —— 20 日区间位置 92% (突破区顶部) + RSI 74.9 偏热 + 现价 R:R = {rr:.2f} < 1 → 现价不追, 等回踩**
- **建议买入区间**: **¥24.40 - ¥24.90** (MA5 24.42 / MA10 附近), 分 2 批 (先 1/2, 跌到 MA20 22.63 附近再补 1/2)
- **止损**: ¥{stop} (-6.8%, 对应 12-02 规则「跌破止损价次日开盘清仓」)
- **目标**: ¥{target} (技术口径 20 日高点 26.10 上沿) / 尾盘报告目标 ¥28.18 (+10%)
- **仓位**: 建议总仓位 50% 中的 1/2 (即 25%) —— 黄金股属商品 beta, 不重仓
- **R:R 提示**: 现价买入 {rr:.2f} ({up:+.1f}% / {dn:.1f}%), **< 1 不划算**; 若回踩至 24.60 买入, R:R = {(target/24.60-1)*100:.1f}% / {(stop/24.60-1)*100:.1f}% = {abs((target/24.60-1)/(stop/24.60-1)):.2f} ✓
- **⚠️ 监控线 1 (量端)**: 前三季矿产金产量 4.82 吨 (-13.8%) —— 若 Q4 产量继续同比下滑 >10%, 则「利润全靠金价」的脆弱性暴露, 减仓
- **⚠️ 监控线 2 (补税)**: Q4 仍有约 1.74 亿补税待确认, 单季归母可能再次转负 → 财报日不要看归母单季, 看扣非
- **⚠️ 监控线 3 (治理)**: 独董占比已低于 1/3 且换届前不增补, 若出现独董异议/审计意见变化/董事会换届伴随高管批量离职 → 清仓"""
    elif code == "603663":
        exec_txt = f"""- **执行姿态**: ❌ 今日 +1.66% 红涨 (不符合买入条件 #2), 且 Q3 单季营收 -18.65%/归母 -12.32% 已失速, **不建仓**
- **观察区间** (仅作跟踪, 非建议买入): 若回落至 ¥26.00-27.00 (MA20 附近) 且 Q4 营收转为正增长, 可小仓试错
- **止损参考**: ¥{stop} (-7%)
- **目标参考**: ¥{target} (+{(target/price-1)*100:.1f}%)
- **仓位**: 0 (中性评级 58.2, 不满足「买入」门槛 65)
- **PEG 视角**: 扣非 PE {kf_pe}x ÷ 扣非增速 {q['kf_yoy']:.1f}% = PEG {peg} → **>3, 估值透支远期预期**
- **⚠️ 监控线**: 2 万吨锆铪项目 2026-12-31 能否按期投产 (已延期一次); 股东户数 3 季度 +125% 的散户化是否继续恶化"""
    elif code == "603608":
        exec_txt = f"""- **执行姿态**: **不推荐 (治理硬否决 + 基本面不合格), 引擎 41.5 分虽因符号错误失真, 但修正后仍不买入**
- **修正后的真实画像**: 前三季归母仅 1,622 万 (净利率 2.2%), 对应市值 81.69 亿 = PE 数百倍; **Q3 单季仍亏 1,176 万**, 扭亏只在上半年完成
- **不买入的三条硬理由**: ① 虚假陈述索赔 **股民一审已胜诉** (11-23 规则 = 硬否决项), 且时效仅剩约 6 个月; ② 2023 年报曾被普华永道「无法表示意见」并 *ST, 2024 年两次责令改正 + 上交所监管警示; ③ 当前股价由「人形机器人」概念推动 (6 天 4 板), **公司已公告辟谣**
- **若已持仓**: 反弹即减, 不参与概念接力
- **止损/目标**: 不做交易建议 (评级不可采信, 以不参与为准)"""
    elif code == "603306":
        exec_txt = f"""- **执行姿态**: **不推荐 (评分 39.9 减持)**; 今日 -0.43% 虽符合回调档, 但基本面与估值双重不合格
- **不买入理由**: ① 扣非仅 1,853 万 (-88.08%), 剔除 2.08 亿股份支付后也仅 -0.41% 基本持平, **无增长**; ② PE_TTM 172.8x / 扣非 PE 884x, 估值与「扣非接近零」严重脱节; ③ 控股股东质押占其持股 36.66% 且 11-24 刚补充质押 (股价触及线); ④ 15.04 亿跨界收购半导体 (富创优越) 尚未并表验证
- **跟踪点** (不作买入): 若富创优越 2026 年承诺净利 2.5 亿如期并表, 则估值可被显著摊薄 → 届时重估
- **止损/目标**: ¥{stop} / ¥{target} (仅作技术参考)"""
    else:
        exec_txt = f"""- **执行姿态**: **不推荐 (评分 28.1, Top5 最低)**
- **不买入理由**: ① Q3 单季扣非 **-821.93 万转亏**, 营收 -72.86%, 交付端断崖; ② 信用减值 -1.757 亿 (同比 +2.61 倍) 属经常性损失, 将持续侵蚀利润; ③ PE_TTM 93.14x 对应急剧恶化的扣非; ④ 技术面 25/55 (均线空头), 股东户数持续分散 (15.08 万户) → 上方套牢盘累积
- **唯一可跟踪的正面项**: 在手订单近 18 亿新签、排产至 2028 年 → 若 Q4 交付恢复、营收环比大幅回升, 可重新评估
- **止损/目标**: ¥{stop} / ¥{target} (仅作技术参考)"""

    txt = TEMPLATE.format(
        today=TODAY, code=code, name=r["name"], ind=o["ind_sin"], v24=r["v24_score"],
        rating=r["rating"], total=r["total"], total_raw=r["total_raw"],
        tech=r["tech_score"], fund=r["fund_score"], val=r["val_score"],
        price=price, chg=f"{r['chg_report']:+.2f}%", target=target, stop=stop,
        tgt_rep=f"¥{REPORT_TARGET[code]}",
        rr_up=f"{up:+.1f}%", rr_dn=f"{dn:.1f}%", rr=f"{rr:.2f}",
        marks="\n".join(marks), biz=o["biz"], logic=o["logic"],
        fin_rows=fin_rows, q3_rows=q3_rows, y_rows=y_rows,
        gq=gq, pe=r["pe_ttm"], pb=r["pb"], mcap=r.get("mcap_total_yi"),
        kfpe_line=kfpe_line, peg_line=peg_line,
        tech_rows=tech_rows, last_date=ts.get("last_date"),
        ma_note=r["ma_note"], strat_line=strat_line,
        sector_key=r.get("sector_stat_key") or "(无匹配键, 冷启动)",
        sector_wr=r.get("sector_win_rate"), sector_near=r.get("sector_near") or "无",
        n_keys=d["sector_stats_n"], overall=f"{d['overall_win_rate']:.2f}",
        gov=gov, extra=o["extra"], exec_txt=exec_txt)
    path = f"{REPORTS}/{TODAY}-深度分析-{code}.md"
    with open(path, "w") as f:
        f.write(txt)
    return path


if __name__ == "__main__":
    for code in ["000975", "603663", "603608", "603306", "002625"]:
        try:
            print("OK", build(code))
        except Exception as e:
            import traceback
            print("FAIL", code, e)
            traceback.print_exc()
