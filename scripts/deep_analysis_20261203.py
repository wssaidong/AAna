#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-03 (周四交易日盘前 08:4x) — 报告 Top10 共 3 只
当日报告 = reports/2026-12-03-选股报告.md (2026-12-03 08:02:13 盘前版, 涨跌幅=昨收=12-02 周三收盘口径)
候选池 = 3 只:
  600520 三佳科技 (Top10#1+潜力榜, 报告综合 65, 技术分 78, +3.61%, 软止损 24.5, MA多头MACD金叉)
  603360 百傲化学 (Top10#2+潜力榜, 报告综合 65, 技术分 78, +3.59%, 软止损 11.47, MA多头MACD金叉)
  000026 飞亚达   (Top10#3+潜力榜, 报告综合 64, 技术分 78, +3.63%, 软止损 26.6, MA多头MACD金叉)
基准 = 12-02 周三收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612021614xx 口径):
      上证 3667.76 +0.40% · 深成 11062.43 +0.55% · 创业板 2484.30 +0.62% · 科创50 1397.74 +1.90%
      → 四均 +0.868% · 大盘平均 +0.36% (报告口径) · 涨停 87/跌停 9 · 三大指数齐涨日温和放量
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 今日快照 情绪 73 回暖 (仓位 70%) → 守卫预期放行
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25)
板块: 600520 sina[机械设备] 冷启动 (邻近 机械基础件 85.7% 6/7 / 其它专用机械 50% 1/2 / 半导体 100% 1/1 /
      专用设备 0% 0/1) · 603360 sina[农药] 0% (0/1) (邻近 其他化学原料 100% 1/1 / 其他化学制品 33.3% 1/3 /
      化工 0% 0/2 / 复合肥 50% 2/4) · 000026 sina[珠宝首饰] 100% (1/1) (邻近 仪器仪表 100% 6/6 /
      百货 100% 3/3 / 专业连锁 0% 0/1)
早盘简报 (08:30) 核验: 上证 3667.76 +0.40% = 腾讯收盘快照真值, 无代码碰撞异常 (对比 12-02 ¥12.22 事故)
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests
import akshare as ak
import data_sources as ds
from deep_analysis_20261022 import kline, tech_score, val_score, rating_of

TODAY = "2026-12-03"
BASE_DATE = "2026-12-02"   # K 线末日 / 收盘基准 (12-02 周三, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261203.json")
RUN_ID = "01a2394f-4a37-7b47-8c3d-bfdbbfd397f9"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-02 收盘基准 (腾讯快照 202612021614xx 冻结口径, 与报告头部互证: 上证 3667.76 +0.40% ✓)
IDX_CLOSE = {"sh000001": 0.40, "sz399001": 0.55, "sz399006": 0.62, "sh000688": 1.90}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # +0.868
SH_CLOSE = 0.40          # 上证 收 3667.76
MK_AVG_ALL = 0.36        # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 73, "label": "回暖", "position": 0.70, "zt_count": 87, "dt_count": 9}

NAMES = {"600520": "三佳科技", "603360": "百傲化学", "000026": "飞亚达"}
# 巨潮行业副源 (profile 口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "600520": "专用设备制造业 (半导体塑料封装模具/装备)",
    "603360": "化学原料和化学制品制造业 (工业杀菌剂/精细化工)",
    "000026": "仪器仪表制造业 (钟表与精密科技/名表零售)",
}

BUSINESS = {
    "600520": ("三佳科技 —— 小市值 (40 亿) 半导体塑料封装模具/装备方向标的 (铜陵, 1997 年上市), "
               "主营封装模具、配套设备与精密零部件, 处封装材料/设备国产化链条上游。2026 前三季营收 "
               "3.72 亿 (+56.4%), 归母 0.22 亿 (+333.7%), 扣非 0.20 亿 (+512.0%) — 低基数上的高增 "
               "(去年同期归母仅 0.05 亿), 利润体量仍小。ROE 5.29%, 负债率 52.6%。PE_TTM 164.5 / "
               "PB 9.33 双高估值, 市值 40 亿 — 典型题材/资金驱动小盘股, 12-02 换手 27.78% 爆量"),
    "603360": ("百傲化学 —— 大连百傲, 工业杀菌剂/防腐剂 (异噻唑啉酮系列) 细分龙头, 应用于工业水处理、"
               "日化、涂料等领域, 曾布局半导体产业链外延。2026 前三季营收 8.10 亿 (-26.1%), 归母 0.61 亿 "
               "(-53.6%), 扣非 0.59 亿 (-49.1%) — 三线大降, 主业景气下行 + 需求走弱, ROE 4.39% 弱。"
               "PE_TTM 60.0 / PB 5.98, 市值 83 亿 — 业绩下行期估值被动抬升, 基本面与估值背离"),
    "000026": ("飞亚达 —— 中航工业旗下 (航空工业集团/中航国际控股) 稀缺手表全链条标的, 三大业务: 自有品牌"
               "手表 (飞亚达 FIYTA)、精密科技 (手表精密制造与国际品牌代工)、名表商业零售 (亨吉利世界名表"
               "中心)。2026 前三季营收 30.15 亿 (+0.5%) 持平, 归母 1.50 亿 (-0.97%), 扣非 1.44 亿 "
               "(+20.5%) — 归母被去年同期非经常项压低, 扣非口径真实经营改善。ROE 4.37%, 负债率 16.6% "
               "低杠杆, BPS 8.43。PE_TTM 129.6 (周期利润低点放大) / PB 3.25, 市值 100 亿 — 消费+军工"
               "央企背景, 盈利处周期底部"),
}

# 邻近板块键 (胜率库语义邻近)
NEIGHBORS = {
    "600520": ["机械基础件", "其它专用机械", "半导体", "专用设备"],
    "603360": ["其他化学原料", "其他化学制品", "化工", "复合肥"],
    "000026": ["仪器仪表", "百货", "专业连锁", "其他家用轻工"],
}

RISKS = {
    "600520": [
        "🔴 **估值双高**: PE_TTM 164.5 / PB 9.33 远超合理区 — 利润体量小 (前三季归母 0.22 亿) 支撑不了 40 亿市值, 全靠题材与资金驱动",
        "🟡 **低基数高增**: 归母 +333.7% 系去年同期仅 0.05 亿的低基数效应, 绝对利润小, 增速不可线性外推",
        "🔴 **爆量+冲高回落**: 12-02 换手 27.78% 爆量, 日内高 26.77 → 收 25.26 留长上影 (-5.6% 回吐), 短线筹码松动风险",
        "🟡 **RSI 64 贴偏热线**: 20 日区间位置 84% 突破区, 追高盈亏比一般",
        "🟢 缓释项: 板块邻近 机械基础件 85.7% (6/7) 方向强 / 技术面 51/55 (均线多头+RSI健康) / 60 日 -2.7% 未透支, 本轮启动位置不算高",
    ],
    "603360": [
        "🔴 **基本面三线大降**: 营收 -26.1% / 归母 -53.6% / 扣非 -49.1% — 主业景气下行期, 且无修正规则可救 (归母扣非同降)",
        "🔴 **深度评级必不达标**: 预计综合分 ~52 中性区间, 铁律 ≥增持 65 无法通过",
        "🟡 **板块败绩记录**: 农药 0% (0/1) — 1 笔无统计力但方向负",
        "🟡 **估值被动抬升**: PE 60 / PB 6 系盈利下滑推高, 非成长溢价",
        "🟢 缓释项: 技术面 49/55 均线多头 + RSI 62 健康 / 邻近 其他化学原料 100% (1/1) 但样本极薄",
    ],
    "000026": [
        "🔴 **PE_TTM 129.6**: 腾讯口径周期利润低点放大, 估值面记 0 — 即便扣非 +20.5% 真实改善, 65 增持线大概率差口气",
        "🟡 **归母口径被压**: 归母 -0.97% vs 扣非 +20.5% — 去年同期非经常项抬高基数, 评分规则按归母口径记 0 分 (11-09 低基数修正不覆盖此形态)",
        "🟡 **60 日 +36% 偏热 + 量比 3.05 爆量**: 短线涨幅过快, 12-02 日内高 29.11 → 收 27.42 (回吐 5.4%), 追高风险",
        "🟢 缓释项: 负债率 16.6% 低杠杆 / 珠宝首饰 100% (1/1) + 邻近 仪器仪表 100% (6/6)·百货 100% (3/3) 板块胜率全正 / 央企背景消费标的防御性",
    ],
}

SECTOR_VERDICT = {
    "600520": ("本键 机械设备冷启动无记录; 邻近 机械基础件 85.7% (6/7) 为胜率库方向最强邻近键 (模具属"
               "机械基础件), 半导体 100% (1/1) 样本太薄, 其它专用机械 50% (1/2) 中性, 专用设备 0% (0/1) "
               "偏负 — 综合方向中性偏正但样本合计仅 10 笔, 统计约束力有限"),
    "603360": ("本键 农药 0% (0/1) 为 3 只候选中唯一败绩板块键; 邻近 其他化学原料 100% (1/1) / 复合肥 "
               "50% (2/4) / 其他化学制品 33.3% (1/3) / 化工 0% (0/2) 相互矛盾 — 无统计约束力, 板块胜率"
               "不构成支撑"),
    "000026": ("本键 珠宝首饰 100% (1/1) 方向正但单笔无统计意义; 邻近 仪器仪表 100% (6/6) 为胜率库"
               "最厚强样本之一 (精密制造语义邻), 百货 100% (3/3) 印证零售链, 专业连锁 0% (0/1) 偏负 — "
               "综合方向正向, 板块胜率温和支撑"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261121..25)。"""
    m = re.search(r'重点关注 Top 10(.*?)(?=\n###|\Z)', text, re.S)
    rows = []
    for line in (m.group(1) if m else text).split("\n"):
        ls = line.strip()
        if not ls.startswith("|") or ls.startswith("|:"):
            continue
        cells = [c.strip() for c in ls.strip("|").split("|")]
        if len(cells) >= 8 and re.fullmatch(r"\d{6}", cells[2]):
            try:
                rank = int(cells[0])
            except ValueError:
                continue
            rows.append({"rank": rank, "code": cells[2], "name_raw": cells[1],
                         "v24_total": cells[7] if len(cells) > 7 else None,
                         "stop_raw": cells[10] if len(cells) > 10 else None})
    return rows


def tencent_quotes(codes):
    """腾讯快照: 盘前=12-02 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
    syms = ",".join(("sh" if c.startswith(("6", "9")) else "sz") + c for c in codes)
    r = requests.get(f"https://qt.gtimg.cn/q={syms}", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    out = {}
    for m in re.finditer(r'v_(?:sh|sz)(\d{6})="([^"]+)"', r.text):
        p = m.group(2).split("~")
        try:
            out[m.group(1)] = (float(p[3]), float(p[32]), p[30], float(p[4]))
        except (ValueError, IndexError):
            continue
    return out


def fin_extract(code):
    """akshare 财务摘要多期提取 → FIN dict (最新累计期 + 去年同期 + 半年报两期 + FY)。"""
    df = ak.stock_financial_abstract(symbol=code)
    cols = [c for c in df.columns if re.fullmatch(r"\d{8}", str(c))]
    C = cols[0]
    y, m = str(C)[:4], str(C)[4:]
    PC = next((c for c in cols if str(c)[:4] == str(int(y) - 1) and str(c)[4:] == m), None)
    H1 = next((c for c in cols if str(c).endswith("0630") and str(c)[:4] == y), None)
    PH1 = next((c for c in cols if str(c).endswith("0630") and str(c)[:4] == str(int(y) - 1)), None)
    FY = next((c for c in cols if str(c).endswith("1231")), None)

    def val(ind_names, col):
        if col is None:
            return None
        for n in ind_names:
            rows = df[df["指标"] == n]
            if rows.empty:
                rows = df[df["指标"].astype(str).str.contains(re.escape(n), na=False)]
            if not rows.empty:
                try:
                    return float(rows.iloc[0][col])
                except (TypeError, ValueError):
                    continue
        return None

    f = {"period": str(C)}
    for key, inds, col in [
        ("gm_cum", ["归母净利润"], C), ("gm_prior_cum", ["归母净利润"], PC),
        ("gm_h1", ["归母净利润"], H1), ("gm_prior_h1", ["归母净利润"], PH1),
        ("kf_cum", ["扣非净利润", "扣除非经常性损益后的净利润"], C),
        ("kf_prior_cum", ["扣非净利润", "扣除非经常性损益后的净利润"], PC),
        ("kf_h1", ["扣非净利润", "扣除非经常性损益后的净利润"], H1),
        ("kf_prior_h1", ["扣非净利润", "扣除非经常性损益后的净利润"], PH1),
        ("rev_cum", ["营业总收入", "营业收入"], C), ("rev_prior_cum", ["营业总收入", "营业收入"], PC),
        ("rev_h1", ["营业总收入", "营业收入"], H1), ("rev_prior_h1", ["营业总收入", "营业收入"], PH1),
        ("gm_fy", ["归母净利润"], FY), ("rev_fy", ["营业总收入", "营业收入"], FY),
        ("ocf_cum", ["经营活动产生的现金流量净额", "经营活动现金流量净额"], C),
        ("roe", ["摊薄净资产收益率", "净资产收益率(ROE)", "净资产收益率"], C),
        ("bps", ["每股净资产"], C), ("debt_ratio", ["资产负债率"], C),
    ]:
        f[key] = val(inds, col)
    f["gm_yoy"] = (f["gm_cum"] / f["gm_prior_cum"] - 1) * 100 if \
        f["gm_cum"] is not None and f["gm_prior_cum"] else None
    f["kf_yoy"] = (f["kf_cum"] / f["kf_prior_cum"] - 1) * 100 if \
        f["kf_cum"] is not None and f["kf_prior_cum"] else None
    f["rev_yoy"] = (f["rev_cum"] / f["rev_prior_cum"] - 1) * 100 if \
        f["rev_cum"] is not None and f["rev_prior_cum"] else None
    return f


def fund_score_with(ni_growth, roe, rev_growth, loss_note=None):
    """基本面打分 (同 deep_analysis_20261125) + 累计亏损硬约束 v1: loss_note 非空时净利分支记 0。"""
    s, notes = 0, []
    if roe is not None:
        if roe >= 15: s += 12; notes.append(f"ROE {roe:.1f}% 优秀")
        elif roe >= 8: s += 8; notes.append(f"ROE {roe:.1f}% 良好")
        elif roe >= 4: s += 4; notes.append(f"ROE {roe:.1f}% 一般")
        else: s += 0; notes.append(f"ROE {roe:.1f}% 弱")
    else:
        s += 4; notes.append("ROE 缺失")
    if loss_note:
        s += 0; notes.append(loss_note)
    elif ni_growth is not None:
        if ni_growth >= 30: s += 12; notes.append(f"净利增速 +{ni_growth:.0f}%")
        elif ni_growth >= 10: s += 8; notes.append(f"净利增速 +{ni_growth:.0f}%")
        elif ni_growth >= 0: s += 4; notes.append(f"净利增速 +{ni_growth:.0f}%")
        else: s += 0; notes.append(f"净利增速 {ni_growth:.0f}% 负增长")
    else:
        s += 4; notes.append("净利增速缺失")
    if rev_growth is not None:
        if rev_growth >= 15: s += 6; notes.append(f"营收增速 +{rev_growth:.0f}%")
        elif rev_growth >= 0: s += 3; notes.append(f"营收增速 +{rev_growth:.0f}%")
        else: s += 0; notes.append(f"营收增速 {rev_growth:.0f}% 负增长")
    else:
        s += 2; notes.append("营收增速缺失")
    return s, notes


def quality_metrics(f):
    """多期财务指标 → 累计/单季/TTM 增速 + 修正触发判定 (口径同 deep_analysis_20261125)。"""
    q_gm = (f["gm_cum"] - f["gm_h1"]) if (f["gm_cum"] is not None and f["gm_h1"] is not None) else None
    q_kf = (f["kf_cum"] - f["kf_h1"]) if (f["kf_cum"] is not None and f["kf_h1"] is not None) else None
    q_rev = (f["rev_cum"] - f["rev_h1"]) if (f["rev_cum"] is not None and f["rev_h1"] is not None) else None
    q_gm_prior = (f["gm_prior_cum"] - f["gm_prior_h1"]) if \
        (f["gm_prior_cum"] is not None and f["gm_prior_h1"] is not None) else None
    q_kf_prior = (f["kf_prior_cum"] - f["kf_prior_h1"]) if \
        (f["kf_prior_cum"] is not None and f["kf_prior_h1"] is not None) else None
    q_rev_prior = (f["rev_prior_cum"] - f["rev_prior_h1"]) if \
        (f["rev_prior_cum"] is not None and f["rev_prior_h1"] is not None) else None
    gm_ttm = (f["gm_fy"] + f["gm_cum"] - f["gm_prior_cum"]) if \
        (f["gm_fy"] is not None and f["gm_cum"] is not None and f["gm_prior_cum"] is not None) else None
    rev_ttm = (f["rev_fy"] + f["rev_cum"] - f["rev_prior_cum"]) if \
        (f["rev_fy"] is not None and f["rev_cum"] is not None and f["rev_prior_cum"] is not None) else None
    gap = (f["gm_yoy"] - f["kf_yoy"]) if (f["gm_yoy"] is not None and f["kf_yoy"] is not None) else None
    ratio = (abs(f["ocf_cum"]) / abs(f["gm_cum"])) if \
        (f["ocf_cum"] is not None and f["gm_cum"] not in (None, 0)) else None
    # 增长质量修正 v1 (11-10)
    q_triggered = bool(gap is not None and gap >= 15 and (f.get("ocf_cum") or 0) < 0
                       and ratio is not None and ratio >= 0.5)
    # 低基数/负基数修正 v2 (11-09)
    base_depressed = bool(f["gm_prior_cum"] and f["kf_prior_cum"]
                          and f["gm_prior_cum"] > 0 and f["kf_prior_cum"] > 0
                          and f["gm_prior_cum"] < 0.5 * f["kf_prior_cum"])
    lb_triggered = bool(gap is not None and gap >= 15 and base_depressed and (f["kf_yoy"] or 0) < 0)
    # 估值失真修正 v1 (10-28)
    distorted = bool(q_gm is not None and q_gm < 0 and f["gm_yoy"] is not None and f["gm_yoy"] < -50)
    # PE 过低陷阱 v1 (11-17)
    pe_trap = bool(gm_ttm and rev_ttm and gm_ttm > 0 and rev_ttm > 0 and gm_ttm / rev_ttm > 3)
    # 累计亏损硬约束 v1 (11-25)
    loss_cum = bool((f["gm_cum"] or 0) < 0 or (f["kf_cum"] or 0) < 0)
    return {"q_gm": q_gm, "q_kf": q_kf, "q_rev": q_rev,
            "q_gm_prior": q_gm_prior, "q_kf_prior": q_kf_prior, "q_rev_prior": q_rev_prior,
            "q_gm_yoy": ((q_gm / q_gm_prior - 1) * 100 if q_gm is not None and q_gm_prior else None),
            "q_kf_yoy": ((q_kf / q_kf_prior - 1) * 100 if q_kf is not None and q_kf_prior else None),
            "q_rev_yoy": ((q_rev / q_rev_prior - 1) * 100 if q_rev is not None and q_rev_prior else None),
            "gm_ttm": gm_ttm, "rev_ttm": rev_ttm,
            "ttm_ratio": (gm_ttm / rev_ttm if gm_ttm and rev_ttm else None),
            "gap": gap, "ocf_ratio": ratio, "ocf_cum": f["ocf_cum"],
            "loss_cum": loss_cum,
            "q_triggered": q_triggered, "lb_triggered": lb_triggered, "distorted": distorted,
            "pe_trap": pe_trap,
            "triggered": q_triggered or lb_triggered,
            "trigger_reason": ("增长质量修正: 归母-扣非增速差 ≥15pp + OCF<0 + |OCF|/归母 ≥50%" if q_triggered
                               else ("低基数(负基数)修正: 归母增速系基数年非经常项压低所致, 按扣非增速重算" if lb_triggered
                                     else None))}


def sh_index_quote():
    """上证指数 sh000001 (指数必须显式 sh 前缀, 否则 sz000001=平安银行)。"""
    r = requests.get("https://qt.gtimg.cn/q=sh000001", timeout=10,
                     headers={"User-Agent": "Mozilla/5.0"})
    r.encoding = "gbk"
    m = re.search(r'v_sh000001="([^"]+)"', r.text)
    if not m:
        return None
    p = m.group(1).split("~")
    return float(p[3]), float(p[32]), p[30]


def trading_day_verify():
    """交易日三副腿核验 (周四: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 3)
    legs = {"weekday": "周四" if d.weekday() == 3 else f"非周四?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-03 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-02 收盘口径。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(盘前): {e}")
    snap = check_ice_point_guard(sent={"score": SNAP["score"], "label": SNAP["label"],
                                       "zt_count": SNAP["zt_count"], "dt_count": SNAP["dt_count"]})
    return live, snap


def briefing_check():
    """早盘简报核验 (12-02 曾发生价格列代码碰撞事故, 今日必须复核)。"""
    brief = os.path.join(REPORT_DIR, TODAY, "盘前", f"{TODAY}_0830_早盘简报.md")
    ev = {"brief": brief, "exists": os.path.isfile(brief),
          "sh_price_claimed": None, "sh_change_claimed": None,
          "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在 (今日无早盘简报)"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(3)
    if ev["sh_price_claimed"] == 3667.76 and ev["sh_change_claimed"] == "+0.40%":
        ev["verdict"] = "简报上证 3667.76 +0.40% = 腾讯收盘快照真值, 无代码碰撞异常 (对比 12-02 ¥12.22 事故)"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3667.76 +0.40% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def yoy_disp(cur, prior):
    """负基数-safe 增速展示。"""
    if cur is None or not prior:
        return "n/a"
    pct = (cur / prior - 1) * 100
    if prior < 0 and cur < 0:
        p = abs(pct)
        return f"亏损收窄 {p:.1f}%" if cur > prior else f"亏损扩大 {p:.1f}%"
    if prior < 0:
        return f"扭亏 (去年同期 {prior/1e8:.2f} 亿)"
    return f"{pct:+.2f}%"


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-02-深度分析-*.md)。"""
    code = rec["code"]
    t = rec["tech_stat"]; q = rec["quality"]; f = rec["fin"]
    sec_wr = rec["sector_win_rate"]
    nb = rec["neighbor_sectors"]
    nb_str = " · ".join(f"{k} {v}" for k, v in nb.items()) or "无邻近键"
    ocf_line = (f"{q['ocf_cum']/1e8:+.2f} 亿 (OCF/归母 {q['ocf_ratio']:.2f})"
                if q["ocf_cum"] is not None else "缺失 (摘要表无该行, 修正链不因此触发)")
    law = out["law_detail"][code]
    chg = rec["chg_pct"] or 0
    ttm_s = f"{q['ttm_ratio']:.3f}" if q["ttm_ratio"] is not None else "n/a"
    q_rev_s = f"{q['q_rev']/1e8:.1f}" if q["q_rev"] is not None else "n/a"
    q_gm_s = f"{q['q_gm']/1e8:.2f}" if q["q_gm"] is not None else "n/a"
    q_kf_s = f"{q['q_kf']/1e8:.2f}" if q["q_kf"] is not None else "n/a"
    q_rev_yoy_s = f"{q['q_rev_yoy']:+.1f}" if q["q_rev_yoy"] is not None else "n/a"
    loss_note = ("⚠️ **累计亏损**: 前三季归母/扣非双负, 净利分支记 0"
                 if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周三收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:13 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

## 一、投资评级与关键位

| 项目 | 值 |
|---|---|
| 投资评级 | **{rec['rating']}** |
| 综合评分 | **{rec['total']}** (0-100) |
| 分项 | 技术 {rec['tech_score']}/55 · 基本面 {rec['fund_score']}/30 · 估值 {rec['val_score']}/15 |
| 现价 | ¥{rec['price']} ({BASE_DATE} 收盘, 当日 {chg:+.2f}%) |
| 目标价 | ¥{rec['target']} (20日高 {t.get('hi20')} / +5%) |
| 止损价 | ¥{rec['report_stop']} (报告软止损, 距现价 {(rec['price']/rec['report_stop']-1)*100:+.1f}%) |
| 市值 | {rec['mcap_yi']} 亿 (流通 {rec['float_mcap_yi']} 亿) · PE_TTM {rec['pe_ttm']} · PB {rec['pb']} |

## 二、核心逻辑 (主营业务)

{BUSINESS[code]}

## 三、基本面快照 (2026 三季报, akshare 财务摘要, 官方口径)

| 指标 | 值 |
|---|---|
| 营业收入 | {f['rev_cum']/1e8:.2f} 亿 ({f['rev_yoy']:+.2f}%) |
| 归母净利 | {f['gm_cum']/1e8:.2f} 亿 ({yoy_disp(f['gm_cum'], f['gm_prior_cum'])}) |
| 扣非净利 | {f['kf_cum']/1e8:.2f} 亿 ({yoy_disp(f['kf_cum'], f['kf_prior_cum'])}) |
| Q3 单季 营收 | {q_rev_s} 亿 ({q_rev_yoy_s}%) |
| Q3 单季 归母 | {q_gm_s} 亿 ({yoy_disp(q['q_gm'], q['q_gm_prior'])}) |
| Q3 单季 扣非 | {q_kf_s} 亿 ({yoy_disp(q['q_kf'], q['q_kf_prior'])}) |
| 经营现金流 | {ocf_line} |
| ROE (摊薄) | {f['roe']:.2f}% |
| 资产负债率 | {f['debt_ratio']:.2f}% |
| 每股净资产 | ¥{f['bps']:.2f} |
| 增长质量 | {rec['quality_verdict']} |

{loss_note}

## 四、估值

PE_TTM {rec['pe_ttm']} / PB {rec['pb']} / 总市值 {rec['mcap_yi']} 亿

估值面 **{rec['val_score']}/15**: {'; '.join(rec['val_notes'])}。修正规则核验: 估值失真修正{'触发' if q['distorted'] else '未触发'} / PE 过低陷阱{'触发' if q['pe_trap'] else '未触发'} (TTM 归母/营收 = {ttm_s})。

## 五、技术面 (120 日)

{chr(10).join('- ' + n for n in rec['tech_notes'])}
- {BASE_DATE} {chg:+.2f}% (K线末日 {t.get('last_date')}, K线 {t.get('kline_len')} 根) | 换手 {rec['turnover_pct']}% 量比 {rec['vol_ratio']}

## 六、板块胜率 (策略回测样本)

- **本板块键: {rec['industry_sina']}** —— {sec_wr}
- 邻近: {nb_str}
- 结论: {rec['sector_verdict']}

## 七、风险提示

{chr(10).join('- ' + l for l in rec['risk_lines'])}

## 八、结论

**铁律核验 (基准 {BASE_DATE}: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}**

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周四交易日盘前, 数据基准 {BASE_DATE} 周三收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:13 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} ✅正常交易 | 大盘平均 {MK_AVG_ALL}% "
          f"上证 {SH_CLOSE}% 收 3667.76")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周四" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3667.76 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3667.76 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.40/深成+0.55/创业板+0.62/科创50+1.90) | 大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 ----
    with open(os.path.expanduser("~/code/AAna/data/rec_tuning.json")) as f:
        rt = json.load(f)
    sector_stats = rt.get("sector_stats", {})
    rt_meta = {"generated": rt.get("generated_at", "")[:10], "sectors": len(sector_stats),
               "records": rt.get("total_records"),
               "overall": rt.get("overall_win_rate")}
    print(f"📊 板块胜率库 ({rt_meta['generated']}): {rt_meta['sectors']} 板块 | "
          f"整体胜率 {rt_meta['overall']:.1f}% ({rt_meta['records']} 笔)")

    # ---- 冰点守卫 ----
    live, snap = guard_check()
    print(f"\n🛡 P0 冰点守卫: 快照口径 情绪{snap['sentiment_score']}({snap['sentiment_label']}) "
          f"仓位{snap.get('position_ratio', SNAP['position'])*100:.0f}% is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 情绪{live['sentiment_score']}({live['sentiment_label']}) is_ice_point="
              f"{live['is_ice_point']} fallback={live['data_source_fallback']}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (技术50%+基本面30%+估值20%, 引擎 deep_analysis_20261022 + 全部修正规则) ===")
    for p in pool:
        code = p["code"]
        stop = float(p["stop_raw"]) if p.get("stop_raw") else None
        try:
            q = ds.tencent_quote([code]).get(code, {})
        except Exception as e:
            q = {}; print(f"  quote fail: {e}")
        price, pe, pb = q.get("price"), q.get("pe_ttm"), q.get("pb")
        try:
            kl = kline(code)
            ts_, tnotes, tstat = tech_score(kl, price)
        except Exception as e:
            ts_, tnotes, tstat = 25, [f"K线失败: {e}"], {}
        try:
            fin = fin_extract(code)
        except Exception as e:
            fin = {"period": None, "gm_cum": None, "gm_prior_cum": None, "gm_h1": None,
                   "gm_prior_h1": None, "kf_cum": None, "kf_prior_cum": None, "kf_h1": None,
                   "kf_prior_h1": None, "rev_cum": None, "rev_prior_cum": None, "rev_h1": None,
                   "rev_prior_h1": None, "gm_fy": None, "rev_fy": None, "ocf_cum": None,
                   "roe": None, "bps": None, "debt_ratio": None,
                   "gm_yoy": None, "kf_yoy": None, "rev_yoy": None, "error": str(e)[:80]}
        qm = quality_metrics(fin)
        # 累计亏损硬约束 v1: 双负 → 净利分支 0
        if qm["loss_cum"]:
            loss_note = (f"累计亏损: 归母 {fin['gm_cum']/1e8:.2f} 亿 / 扣非 {fin['kf_cum']/1e8:.2f} 亿 双负 "
                         f"(增速% 失真, 记 0)")
            fs_, fnotes = fund_score_with(qm["kf_yoy"], fin["roe"], fin["rev_yoy"], loss_note=loss_note)
        elif qm["triggered"]:
            fs_, fnotes = fund_score_with(qm["kf_yoy"], fin["roe"], fin["rev_yoy"])
            fnotes = fnotes + [f"[{qm['trigger_reason']}] 归母 {fin['gm_yoy']:+.1f}% → 扣非 {qm['kf_yoy']:+.1f}%"]
        else:
            fs_, fnotes = fund_score_with(fin["gm_yoy"], fin["roe"], fin["rev_yoy"])
            fnotes = fnotes + ["无修正触发 (gap<15pp 或 OCF非负/缺失, 归母口径有效)"]
        vs_, vnotes = val_score(pe, pb)
        vs_adj = vs_
        if qm["distorted"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append("估值面失真修正: 单季归母转亏 → PE 记 0 只留 PB")
        if qm["pe_trap"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append(f"PE过低陷阱: 归母TTM/营收TTM = {qm['ttm_ratio']:.2f}x (>3) → PE 记 0 只留 PB")
        total = round(ts_ / 55 * 50 + fs_ / 30 * 30 + vs_adj / 15 * 20, 1)
        rating = rating_of(total)
        try:
            hi20 = tstat.get("hi20") or price * 1.05
            target = round(max(hi20, price * 1.05), 2)
        except Exception:
            target = round(price * 1.05, 2)
        # 板块: sina 主键 + 邻近键
        try:
            ind_sina = ds.industry_for_code(code)
        except Exception:
            ind_sina = None
        stat_key = ind_sina if ind_sina in sector_stats else None
        sec = sector_stats.get(stat_key, {}) if stat_key else {}
        sec_wr = (f"{sec.get('win_rate'):.1f}% ({sec.get('win_count')}/{sec.get('count')})"
                  if sec else "无记录(冷启动)")
        neighbors = {k: (f"{sector_stats[k]['win_rate']:.1f}% "
                         f"({sector_stats[k]['win_count']}/{sector_stats[k]['count']})")
                     for k in NEIGHBORS.get(code, []) if k in sector_stats}
        # 增长质量定性
        if qm["loss_cum"]:
            quality_verdict = (f"🔴 **累计亏损** (归母/扣非双负): 修正规则形式上未触发但亏损事实已由"
                               f" 累计亏损硬约束 v1 处理")
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp <15pp, 归母口径有效); "
                               f"⚠️ Q3 单季归母 {qm['q_gm_yoy']:+.1f}% 增速需跟踪"
                               if qm["gap"] is not None and qm["q_gm_yoy"] is not None
                               else "🟢 无修正触发, 归母口径有效")
        results.append({
            "code": code, "name": NAMES[code], "rank": p["rank"], "price": price,
            "pe_ttm": pe, "pb": pb, "mcap_yi": q.get("mcap_yi"),
            "float_mcap_yi": q.get("float_mcap_yi"), "turnover_pct": q.get("turnover_pct"),
            "vol_ratio": q.get("vol_ratio"), "v24_score": p.get("v24_total"),
            "report_stop": stop,
            "tech_score": ts_, "fund_score": fs_, "val_score_raw": vs_, "val_score": vs_adj,
            "total": total, "rating": rating, "target": target,
            "tech_notes": tnotes, "fund_notes": fnotes, "val_notes": vnotes,
            "tech_stat": tstat, "fin": fin, "quality": qm,
            "quality_verdict": quality_verdict,
            "risk_lines": RISKS.get(code, []),
            "sector_verdict": SECTOR_VERDICT.get(code, "邻近键样本极薄, 中性参考"),
            "chg_pct": tstat.get("chg_1d", (q.get("change_pct"))), "chg_date": tstat.get("last_date"),
            "industry_sina": ind_sina, "sector_stat_key": stat_key, "sector_win_rate": sec_wr,
            "neighbor_sectors": neighbors})
        print(f"\n--- {code} {NAMES[code]} (Top10#{p['rank']}, 报告综合 {p.get('v24_total')}, 软止损 {stop}) ---")
        print(f"  {BASE_DATE} 收盘 {price} {(tstat.get('chg_1d') or 0):+.2f}% (K线末日 {tstat.get('last_date')}, "
              f"K线 {tstat.get('kline_len')} 根) | PE {pe} PB {pb} 市值 {q.get('mcap_yi')}亿 "
              f"换手 {q.get('turnover_pct')}% 量比 {q.get('vol_ratio')}")
        print(f"  技术面 {ts_}/55: {'; '.join(tnotes)}")
        print(f"  基本面 {fs_}/30: {'; '.join(fnotes)}")
        ocf_s = (f"OCF {qm['ocf_cum']/1e8:.2f}亿 (OCF/归母 {qm['ocf_ratio']:.2f})"
                 if qm["ocf_cum"] is not None else "OCF 缺失 (摘要表无该行, 修正链不触发)")
        gm_disp = yoy_disp(fin["gm_cum"], fin["gm_prior_cum"])
        kf_disp = yoy_disp(fin["kf_cum"], fin["kf_prior_cum"])
        qgm_disp = yoy_disp(qm["q_gm"], qm["q_gm_prior"])
        qkf_disp = yoy_disp(qm["q_kf"], qm["q_kf_prior"])
        print(f"  财务质量: 累计归母 {fin['gm_cum']/1e8:.2f}亿 ({gm_disp}) / 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf_disp}) / "
              f"营收 {fin['rev_yoy']:+.2f}% | Q3单季 归母 {(qm['q_gm'] or 0)/1e8:.2f}亿 ({qgm_disp}) "
              f"扣非 {(qm['q_kf'] or 0)/1e8:.2f}亿 ({qkf_disp}) | {ocf_s} | "
              f"TTM 归母/营收 {(qm['ttm_ratio'] or 0):.3f} (陷阱阈值 3)")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop} "
              f"(距止损 {(price/stop-1)*100:+.1f}%)")
        print(f"  板块: sina[{ind_sina}] → 库键[{stat_key or '冷启动'}] {sec_wr} | "
              f"邻近: " + " · ".join(f"{k} {v}" for k, v in neighbors.items()))

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 ----
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE}: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%+大盘均{MK_AVG_ALL}% "
          f"+ 正盈利 + 评级≥增持65 + 未破止损 + 守卫放行) ===")
    law_detail, eligible = {}, []
    for r in results:
        chg = r["chg_pct"] or 0
        r["beat_four"] = chg > MK_FOUR_AVG
        r["beat_sh"] = chg > SH_CLOSE
        r["beat_mkt_avg"] = chg > MK_AVG_ALL
        r["pos"] = chg > 0
        r["stop_broken"] = r["price"] < (r["report_stop"] or 0)
        r["rating_ok"] = r["total"] >= 65
        ok = all([r["pos"], r["beat_four"], r["beat_sh"], r["beat_mkt_avg"],
                  r["rating_ok"], not r["stop_broken"], guard_pass])
        r["law_pass"] = ok
        law_detail[r["code"]] = [
            f"{'✅' if r['beat_four'] else '❌'} 胜四均: {chg:+.2f}% vs {MK_FOUR_AVG:+.3f}%",
            f"{'✅' if r['beat_sh'] else '❌'} 胜上证: vs {SH_CLOSE}%",
            f"{'✅' if r['beat_mkt_avg'] else '❌'} 胜大盘均: vs {MK_AVG_ALL}%",
            f"{'✅' if r['pos'] else '❌'} 正盈利",
            f"{'✅' if r['rating_ok'] else '❌'} 深度评级 ≥增持: {r['total']} {r['rating']}",
            f"{'✅' if not r['stop_broken'] else '❌'} 未破止损 {r['report_stop']}",
            f"{'✅' if guard_pass else '❌'} 守卫放行 (情绪 {SNAP['score']} {SNAP['label']})",
        ]
        if ok:
            eligible.append(r)
        print(f"  {r['code']} {r['name']}: {chg:+.2f}% → "
              f"{'✅' if r['beat_four'] else '❌'}四均 {'✅' if r['beat_sh'] else '❌'}上证 "
              f"{'✅' if r['beat_mkt_avg'] else '❌'}大盘均 {'✅' if r['pos'] else '❌'}正盈利 "
              f"深度{r['total']} {'✅' if r['rating_ok'] else '❌'}≥增持 "
              f"{'✅' if not r['stop_broken'] else '❌'}未破止损 {'✅' if guard_pass else '❌'}守卫 "
              f"→ {'✅达标' if ok else '❌未达标'}")
    recommend = eligible[0] if eligible else None
    if recommend:
        print(f"\n🏆 Top1 推荐: {recommend['code']} {recommend['name']} 深度 {recommend['total']} "
              f"{recommend['rating']} | 板块[{recommend['sector_stat_key'] or '冷启动'}] "
              f"{recommend['sector_win_rate']}")
    else:
        deep_top = results[0] if results else None
        print(f"\n🏁 0 推荐 (铁律无候选达标)")
        if deep_top:
            print(f"   深度排名 Top1 (仅排名, 非推荐): {deep_top['code']} {deep_top['name']} "
                  f"深度 {deep_top['total']} {deep_top['rating']} | 板块"
                  f"[{deep_top['sector_stat_key'] or '冷启动'}] {deep_top['sector_win_rate']}")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261203") or k.startswith("20261202")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261202*/20261203* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261203.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261203.py (sync_zz_20261118 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期空占位组严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/11-14/11-15/11-19/11-21/11-22/11-23/11-26/11-28/11-29/12-02 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:13 盘前版, Top10 表 3 只, 涨跌幅=昨收(12-02)口径",
           "report_size": sz, "report_mtime": mt,
           "trading_day": True, "session": "trading_day_premarket",
           "generated": time.strftime("%H:%M:%S"), "run_id": RUN_ID,
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live["sentiment_score"], "label": live["sentiment_label"],
                           "is_ice_point": live["is_ice_point"],
                           "data_source_fallback": live["data_source_fallback"]} if live else None),
           "briefing_check": ev,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "results": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                        if k not in ("fin", "quality")} for r in results],
           "eligible_pool": [r["code"] for r in eligible],
           "law_detail": law_detail,
           "recommend": ({"code": recommend["code"], "name": recommend["name"],
                          "total": recommend["total"], "rating": recommend["rating"],
                          "price": recommend["price"], "chg_pct": recommend["chg_pct"],
                          "target": recommend["target"], "stop": recommend["report_stop"],
                          "sector_stat_key": recommend["sector_stat_key"],
                          "sector_win_rate": recommend["sector_win_rate"],
                          "neighbor_sectors": recommend["neighbor_sectors"]} if recommend else None),
           "eastmoney_sync": {"action": sync_action, "result": sync_result,
                              "groups_20261202_20261203_occupied": occ}}
    # law_detail 补进 results 视图
    for r in out["results"]:
        r["law_detail"] = law_detail[r["code"]]
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\nJSON: {OUT_JSON}")

    # ---- 生成单股深度分析 md ----
    for r in results:
        out_md = os.path.join(REPORT_DIR, f"{TODAY}-深度分析-{r['code']}.md")
        try:
            with open(out_md, "w") as f:
                f.write(md_report(r, rt_meta, out))
            print(f"MD: {out_md}")
        except Exception as e:
            print(f"MD FAIL {out_md}: {str(e)[:120]}")

    return out, recommend, ev


if __name__ == "__main__":
    main()
