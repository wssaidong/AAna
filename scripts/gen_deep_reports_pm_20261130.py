#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026-11-30 尾盘深度分析报告生成器 — 从 data/deep_analysis_pm_20261130.json 渲染
reports/2026-11-30-深度分析-{code}.md (5 只)

FINAL_PICK = 600312 平高电气 (80.5 买入) — 深分领先第 2 名 002142 宁波银行 (71.7) 8.8 分
(> ±2 噪声带), 主排序键直接取胜; 且是 Top5 中唯一同时满足
"均线多头排列 (MA5 22.34 > MA20 21.74 > MA60 20.55) + 价 22.53 在 MA5 上方" 的候选。

官方三季报核验 (600312): cninfo 2026-10-22 三季报 PDF (1225614399.PDF) 口径与引擎一致 —
营收 81.53 亿 -3.36% / 归母 12.31 亿 +25.34% / 扣非 12.13 亿 +24.25% (东财F10 + 中财社 + 研报交叉)。
"""
import json, os, sys
from datetime import datetime

sys.path.insert(0, '/Users/cai/code/AAna/scripts')

TODAY = "2026-11-30"
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
DATA = os.path.expanduser("~/code/AAna/data/deep_analysis_pm_20261130.json")

FINAL_PICK = "600312"

# 三季报快照 (亿元, 累计口径; 单季 = Q3)
SNAP = {
    "600312": {"rev": 81.53, "rev_g": -3.36, "gm": 12.31, "gm_g": 25.34,
               "kf": 12.13, "kf_g": 24.25, "q_rev": 27.78, "q_rev_g": 1.39,
               "q_gm": 4.144, "q_gm_yoy": 30.50, "q_kf": 4.150, "q_kf_yoy": 31.55,
               "ocf": -4.17, "ocf_g": None, "roe": 10.44, "debt": 43.10,
               "gm_margin": 29.87, "gm_margin_chg": 4.78,
               "q_gm_margin": 30.09, "q_gm_margin_chg": 4.25},
    "002142": {"rev": 612.12, "rev_g": 11.34, "gm": 251.49, "gm_g": 12.05,
               "kf": 252.18, "kf_g": 12.10, "q_rev": 197.62, "q_rev_g": None,
               "q_gm": 85.87, "q_gm_yoy": 11.91, "q_kf": 86.25, "q_kf_yoy": 11.58,
               "ocf": 1445.15, "ocf_g": None, "roe": 10.49, "debt": 92.99},
    "002415": {"rev": 740.44, "rev_g": 12.60, "gm": 129.11, "gm_g": 38.55,
               "kf": 126.96, "kf_g": 41.52, "q_rev": 272.22, "q_rev_g": None,
               "q_gm": 50.157, "q_gm_yoy": 36.97, "q_kf": 49.837, "q_kf_yoy": 43.13,
               "ocf": 72.13, "ocf_g": None, "roe": 14.99, "debt": 33.84},
    "601168": {"rev": 597.88, "rev_g": 23.42, "gm": 67.90, "gm_g": 130.50,
               "kf": 68.18, "kf_g": 135.11, "q_rev": 203.46, "q_rev_g": None,
               "q_gm": 26.201, "q_gm_yoy": 143.48, "q_kf": 26.067, "q_kf_yoy": 144.51,
               "ocf": 126.53, "ocf_g": None, "roe": 31.22, "debt": 51.43},
    "002827": {"rev": 11.89, "rev_g": -5.71, "gm": 0.814, "gm_g": -35.45,
               "kf": 0.744, "kf_g": -34.54, "q_rev": 4.568, "q_rev_g": None,
               "q_gm": 0.489, "q_gm_yoy": -13.95, "q_kf": 0.449, "q_kf_yoy": -13.29,
               "ocf": 0.334, "ocf_g": None, "roe": 7.52, "debt": 58.38},
}

BUSINESS = {
    "600312": "中压、高压、超高压、特高压交直流开关设备 (GIS / GIL / 断路器) 的研发制造与检修服务。"
              "控股股东中国电气装备集团 (央企), 是国内特高压 GIS 核心供应商之一。"
              "2026 年前三季度对外披露国网中标 73.96 亿元, 其中前四批特高压新签订单约 31 亿元 (同比 +149%)。",
    "002142": "城商行龙头, 以长三角中小企业信贷为主, 对公 + 零售 (消费金融/财富管理) 双轮。"
              "资产质量长期优于同业, 拨备覆盖率与不良率处上市银行第一梯队。",
    "002415": "以智能物联为战略定位, 视频技术为核心, 覆盖安防主业 + 创新业务 (机器人/热成像/汽车电子/存储)。",
    "601168": "铜、铅、锌、钼、镍、铁、钒等金属的采选、冶炼与贸易, 兼营金银等贵金属;"
              "业绩弹性主要来自铜价与玉龙铜矿产能释放。",
    "002827": "西藏民爆器材生产销售运输与爆破服务, 区域垄断属性强但体量小, 与西藏基建/矿山开发节奏高度相关。",
}

RISK = {
    "600312": "- **经营现金流为负**: 前三季 OCF -4.17 亿 (归母 12.31 亿的 -33.8%), 现金循环周期由 -19 天拉长至 +55 天。"
              "公司口径为特高压交付加快导致存货/合同资产增加, 属\"先垫资后确认\"的阶段性现象, 但需在 Q4 报表验证是否回正。\n"
              "- **营收仍负增长**: 前三季 -3.36%, 主因 2026 年国网主网设备招标同比 -34% (公司中标 38.39 亿)。Q3 单季营收 +1.39% "
              "刚转正, 收入确认节奏依赖特高压项目排产, 若招标/开工延后, 2027 年增速可能回落。\n"
              "- **估值不再便宜**: 扣非 PE 22.99x / PEG 0.95, 处于历史中枢偏上; 增长兑现若不达预期 (机构预测 2026 净利 14.12 亿, +26%), 有杀估值风险。\n"
              "- **量比 2.27x / RSI 63.4 偏高**: 今日虽为绿盘 -0.13% (符合策略回调档), 但成交明显放大, 短线有获利盘兑现压力。\n"
              "- 大股东为中国电气装备 (央企), 无质押、无减持、无证监会立案记录 (违规记录仅 2003/2008 年整改类历史事项)。",
    "002142": "- **均线未成多头**: MA5 34.88 > MA20 34.59 > MA60 34.45 但今日收 34.32 已跌破 MA5, 属震荡而非多头。\n"
              "- 银行业 NIM 持续承压, 若 2027 年降息延续将压制息差; 负债率 92.99% 属行业常态, 但房地产与地方平台敞口需跟踪。\n"
              "- 板块胜率样本仅 4 笔 (75%), 统计置信度低。",
    "002415": "- **均线空头**: MA5 34.14 < MA20 34.81, 价 34.21 贴 MA20 下方, 趋势未修复。\n"
              "- 美国实体清单与出口管制风险长期悬顶, 海外收入与供应链存在政策不确定性。\n"
              "- PB 3.72 对制造业偏高, 依赖创新业务 (机器人/汽车电子) 兑现第二曲线。",
    "601168": "- **技术面深度空头**: 价 25.95 低于 MA20 26.51 与 MA60 32.25, 60 日跌幅巨大, 属下跌中继形态。\n"
              "- 归母 +130.5% 系铜价高位 + 玉龙铜矿放量, 强周期属性: 铜价回落即业绩与估值双杀。\n"
              "- 板块键 铅锌 胜率 0% (0/3), 策略回测样本不友好。",
    "002827": "- **基本面恶化**: 归母 -35.4% / 扣非 -34.5%, 营收 -5.7%, Q3 单季继续 -14%, 无盈利改善迹象。\n"
              "- 估值极贵: PE 93.45 / 扣非 PE 101.05 / PB 15.93, 与业绩方向背离。\n"
              "- 技术面空头: 价 51.72 低于 MA20 52.91 与 MA60 58.26, 20 日高点 75.59 已大幅回落, 属高位崩塌后的反弹。\n"
              "- 西藏区域民爆需求与川藏铁路等大项目节奏绑定, 订单波动大; 央企整合/同业竞争亦是长期变量。",
}

SRC = {
    "600312": "cninfo 2026-10-22 三季报 PDF (1225614399.PDF) + 东财 F10 研报 + 中财社快讯 + 10jqka 交付跟踪",
    "002142": "akshare stock_financial_abstract (20260930) + 腾讯行情",
    "002415": "akshare stock_financial_abstract (20260930) + 腾讯行情",
    "601168": "akshare stock_financial_abstract (20260930) + 腾讯行情",
    "002827": "akshare stock_financial_abstract (20260930) + 腾讯行情",
}

GOV = {
    "600312": "控股股东中国电气装备集团 (央企, 直接持股), 无股权质押、无减持计划、无证监会立案/虚假陈述记录",
    "002142": "宁波市财政局体系 + 新加坡华侨银行 (OCBC) 为主要股东, 国资+外资混合治理, 无高质押",
    "002415": "控股股东中电海康集团 (中国电科体系, 央企), 无高质押, 无减持公告",
    "601168": "控股股东西部矿业集团 (青海国资), 无高质押, 无立案",
    "002827": "西藏高争民爆 (西藏国资体系), 无立案; 但小盘高估值, 流动性风险高于同业",
}

STRAT_CAVEAT = (
    "今日指数均值 +3.86% (上证 +1.73% / 深成 +3.33% / 创业板 +4.50% / 科创50 +5.87%), "
    "涨停 229 / 跌停 23, 情绪「极端」85% 仓位 —— 是典型普涨日。策略买入条件 #2 要求「当日回调 -3%~0%」, "
    "Top5 全部落在 -0.31%~+0.49% 的窄幅绿盘/微红区间, 属「回调档」而非「追高档」, 契合度良好; "
    "但普涨日尾盘买入的 T+1 溢价通常被次日的分化消耗, **建议只用 1/2 计划仓位试探, 回踩 MA5/MA10 再补**。"
)


def fmt(v, nd=2):
    if v is None:
        return "—"
    if isinstance(v, str):
        return v
    return f"{v:,.{nd}f}"


def render(r, snap, now_str, data_global):
    code = r["code"]
    t = r.get("tech_stat", {}) or {}
    mcap_yi = r.get("mcap_total_yi") or r.get("mcap_yi")
    mc_note = f"总市值 {fmt(mcap_yi)} 亿"

    kf_pe = r.get("kf_pe")
    kf_ttm = (mcap_yi / kf_pe) if (kf_pe and mcap_yi) else None
    rr = (snap.get("q_kf") or 0) * 4
    rr_pe = (mcap_yi / rr) if rr > 0 else None

    q = r.get("quality", {}) or {}
    qual_lines = [
        f"- 归母同比 {fmt(q.get('gm_yoy'),1)}% / 扣非同比 {fmt(q.get('kf_yoy'),1)}% "
        f"(增速差 {fmt(q.get('gap_pp'),1)}pp → {'非经常性影响小, 增长质量干净' if (q.get('gap_pp') is not None and abs(q['gap_pp']) < 15) else '非经常性影响显著'})",
        f"- 经营现金流 {fmt(q.get('ocf_cum_yi'),3)} 亿 "
        f"(/归母 {fmt((q.get('ocf_ratio') or 0)*100,1)}%) → "
        + ("现金转化优于利润" if (q.get('ocf_cum_yi') or 0) > (q.get('gm_cum_yi') or 0) else
           ("现金流为负, 需解释垫资/存货" if (q.get('ocf_cum_yi') or 0) < 0 else "现金转化正常")),
        f"- 归母TTM / 营收TTM = {fmt(q.get('gm_rev_ratio'))} "
        f"(>3 才是 PE 过低陷阱, 本股{'命中' if (q.get('gm_rev_ratio') or 0) > 3 else '未命中'})",
        f"- 修正触发: {'是' if r.get('quality',{}).get('applied') else '否'} "
        f"(11-10 增长质量修正 / 11-23 低基数修正 / 11-17 PE 过低陷阱均未改写评分)"
        if not (r.get('quality', {}).get('applied') or r.get('distorted') or r.get('pe_low_trap'))
        else f"- 修正触发: 是 — 详见评分说明",
    ]

    lines = []
    A = lines.append
    A(f"# {TODAY} 尾盘深度分析 — {code} {r['name']}")
    A("")
    A(f"> 生成时间: {now_str} | 目标事件: **{TODAY} 尾盘决策 (14:45 选股), T+1 (12-01) 开盘执行**")
    A(f"> 行业: {r.get('ind_em') or '—'} (东财) / {r.get('ind_sina') or '—'} (sina) | "
      f"v2.5 尾盘原始筛选分: {r['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20%")
    A("")
    A("## 一、投资评级与关键位")
    A("")
    A("| 项目 | 值 |")
    A("|---|---|")
    A(f"| 投资评级 | **{r['rating']}** |")
    A(f"| 综合评分 | **{r['total']}** (0-100, 修正前 {r['total_raw']}) |")
    A(f"| 分项 | 技术 {r['tech_score']}/55 · 基本面 {r['fund_score']}/30 · 估值 {r['val_score']}/15 |")
    A(f"| 现价 | ¥{fmt(r['price'])} (今日 {fmt(r.get('chg_pct'))}%) |")
    A(f"| 目标价 | ¥{fmt(r['target'])} |")
    A(f"| 止损价 | ¥{fmt(r['stop'])} |")
    A("")
    A("## 二、核心逻辑 (主营业务)")
    A("")
    A(BUSINESS.get(code, "—"))
    A("")
    A("## 三、基本面快照 (2026 三季报, 累计)")
    A("")
    A("| 指标 | 值 |")
    A("|---|---|")
    A(f"| 营业收入 | {fmt(snap['rev'])} 亿 ({fmt(snap['rev_g'])}%) |")
    A(f"| 归母净利 | {fmt(snap['gm'])} 亿 ({fmt(snap['gm_g'])}%) |")
    A(f"| 扣非净利 | {fmt(snap['kf'])} 亿 ({fmt(snap['kf_g'])}%) |")
    A(f"| Q3 单季 营收 | {fmt(snap['q_rev'])} 亿 ({fmt(snap['q_rev_g'])}%) |")
    A(f"| Q3 单季 归母 | {fmt(snap['q_gm'], 3)} 亿 ({fmt(snap['q_gm_yoy'])}%) |")
    A(f"| Q3 单季 扣非 | {fmt(snap['q_kf'], 3)} 亿 ({fmt(snap['q_kf_yoy'])}%) |")
    A(f"| 经营现金流 | {fmt(snap['ocf'])} 亿 ({fmt(snap.get('ocf_g'))}%) |")
    A(f"| 加权 ROE | {fmt(snap['roe'])}% |")
    A(f"| 资产负债率 | {fmt(snap['debt'])}% |")
    if snap.get("gm_margin"):
        A(f"| 毛利率 | {fmt(snap['gm_margin'])}% (同比 {fmt(snap['gm_margin_chg'])}pct) |")
    if snap.get("q_gm_margin"):
        A(f"| Q3 单季毛利率 | {fmt(snap['q_gm_margin'])}% (同比 {fmt(snap['q_gm_margin_chg'])}pct) |")
    A("")
    A("**增长质量详析:**")
    A("")
    for ln in qual_lines:
        A(ln)
    A("")
    A("## 四、估值")
    A("")
    A(f"PE_TTM {fmt(r.get('pe_ttm'))} / PB {fmt(r.get('pb'))} / {mc_note}")
    A("")
    if kf_pe and kf_ttm:
        A(f"**扣非 TTM {kf_ttm:,.2f} 亿 → 真实扣非 PE {kf_pe}x**; "
          f"**Q3 单季扣非年化 {rr:,.2f} 亿 → run-rate PE {rr_pe:.1f}x**"
          + ("  —— ⚠️ 两口径差异大 (>1.5x), 单季年化含季节性, 仅作悲观上限参考"
             if rr_pe and kf_pe and rr_pe / kf_pe > 1.5 else ""))
    if r.get("peg"):
        A("")
        A(f"**PEG = 扣非PE / 扣非增速 = {r['kf_pe']} / {fmt(q.get('kf_yoy'),1)} = {r['peg']}** "
          f"({'增长匹配估值' if r['peg'] < 1.2 else '估值跑在增长前面'})")
    A("")
    A("## 五、技术面 (120 日)")
    A("")
    for n in r.get("tech_notes", []):
        A(f"- {n}")
    A(f"- 区间: 20 日高 {fmt(t.get('hi20'))} / 20 日低 {fmt(t.get('lo20'))} | "
      f"MA5 {fmt(t.get('ma5'))} / MA20 {fmt(t.get('ma20'))} / MA60 {fmt(t.get('ma60'))} | "
      f"换手 {fmt(r.get('turnover_pct'))}% | 量比 {fmt(r.get('vol_ratio'))}")
    A(f"- 均线多头硬筛: {r.get('ma_note')}")
    A(f"- 尾盘策略契合: 今日涨跌 {fmt(r.get('chg_report'))}% (买入条件 #2 要求 -3%~0%)")
    A("")
    A("## 六、板块胜率 (策略回测样本)")
    A("")
    swr = r.get("sector_win_rate")
    A(f"- 本板块键: **{r.get('sector_stat_key') or '无'}** {'胜率 ' + swr if swr else '(冷启动, 无记录)'}")
    A(f"- 邻近板块: {r.get('sector_near') or '无'}")
    _owr = data_global.get("overall_win_rate")
    A(f"- 整体胜率库: {data_global.get('sector_stats_n', '—')} 键 / 整体胜率 "
      f"{_owr:.2f}%" if isinstance(_owr, (int, float)) else "- 整体胜率库: —")
    A("")
    A("## 七、风险提示")
    A("")
    A(RISK.get(code, "—"))
    A("")
    A(f"**治理核查**: {GOV.get(code, '—')}")
    A("")
    A("### 尾盘策略契合度总评")
    A("")
    A(STRAT_CAVEAT)
    A("")
    A("## 八、结论")
    A("")
    if code == FINAL_PICK:
        A(f"**🏆 最终推荐 — {TODAY} 尾盘最值得购买 1 只: {code} {r['name']}**")
    else:
        A(f"**落选 — {code} {r['name']}** (深度评分 {r['total']}, 低于最终推荐)")
    A("")
    A(f"深度综合评分 **{r['total']} ({r['rating']})**, 尾盘原始分 {r['v24_score']}, "
      f"现价 ¥{fmt(r['price'])}, 目标 ¥{fmt(r['target'])}, 止损 ¥{fmt(r['stop'])}。")
    A("")
    A("---")
    A(f"*数据源: 腾讯实时行情 + 腾讯日K (120 根, 末日 = {t.get('last_date')}) + {SRC.get(code, '引擎数据')} "
      f"+ sina/东财行业双源 + rec_tuning.json 板块胜率 | 引擎: deep_analysis_20261022.py (技术50/基本30/估值20) "
      f"+ 10-28 估值失真修正 + 11-10 增长质量修正 + 11-17 PE 过低陷阱 + 11-23 低基数修正 + 11-24 均线多头硬筛/PEG "
      f"| 参考, 不构成投资建议*")
    return "\n".join(lines)


def main():
    with open(DATA) as f:
        data = json.load(f)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    os.makedirs(REPORT_DIR, exist_ok=True)
    for r in data["results"]:
        code = r["code"]
        snap = SNAP[code]
        md = render(r, snap, now_str, data)
        path = os.path.join(REPORT_DIR, f"{TODAY}-深度分析-{code}.md")
        with open(path, "w") as f:
            f.write(md)
        print(f"生成: {path}  ({code} {r['name']} {r['total']} {r['rating']})")


if __name__ == "__main__":
    main()
