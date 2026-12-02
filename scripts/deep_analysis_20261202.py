#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-02 (周三交易日盘前 08:4x) — 报告 Top10 共 5 只 (防御逆势票)
当日报告 = reports/2026-12-02-选股报告.md (2026-12-02 08:02:09 盘前版, 涨跌幅=昨收=12-01 周二收盘口径)
候选池 = 5 只:
  600919 江苏银行 (Top10#1+强势榜, 报告综合 65, 技术分 78, +1.55%, 软止损 13.35, MA多头MACD金叉)
  603926 铁流股份 (Top10#2+潜力榜, 报告综合 65, 技术分 78, +2.00%, 软止损 19.31, MA多头MACD金叉)
  003013 地铁设计 (Top10#3+潜力榜, 报告综合 64, 技术分 78, +1.83%, 软止损 17.85, MA多头MACD金叉)
  600887 伊利股份 (Top10#4+活跃榜, 报告综合 60, 技术分 68, +1.26%, 软止损 31.86, MA多头)
  600025 华能水电 (Top10#5+潜力榜, 报告综合 60, 技术分 68, +1.76%, 软止损 11.21, MA多头)
基准 = 12-01 周二收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612011614xx 口径):
      上证 3653.22 -0.58% · 深成 11001.46 -1.37% · 创业板 2469.09 -2.88% · 科创50 1371.68 -3.54%
      → 四均 -2.093% · 大盘平均 -1.40% (报告口径) · 涨停 71/跌停 7 · 大跌日防御股逆势收红
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 今日快照+live 双口径 情绪 35 冰点 (仓位 20%) → 守卫不放行 → 预期 0 推荐
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25)
板块: 600919 sina[银行] 80% (4/5) · 603926 sina[汽车零部件] 76.9% (30/39, 邻近 轮胎 100% 1/1) ·
      003013 sina[城轨建设] 冷启动 (邻近 园林工程 100% 2/2 / 装修装饰 33.3% 1/3 / 建筑装饰 0% 0/1) ·
      600887 sina[乳品] 66.7% (2/3, 邻近 食品综合 66.7% 4/6) · 600025 sina[水电] 100% (1/1, 薄样本)
早盘简报 (08:30) 价格列代码碰撞复现: 上证 ¥12.22 +0.49% (=000001.SZ 平安银行昨收口径, 真值
      3653.22 -0.58%) → 不采信, 候选池只认主链报告 Top10 表
东财: 守卫冰点 → 0 推荐日不同步, 不创建 20261202ZZ (先例: 11-13/11-14/11-15/11-19/11-21/11-22/
      11-23/11-26/11-28/11-29 0 推荐日均不建组); 裸日期空占位组 20261202 (gid=2156, 今晨 08:03 由
      get_or_create_group 建的「股票待写入」空组) / 20261201 (gid=2151, 昨晨 Top5 同步组) /
      20261130PP (gid=2136) 严禁触碰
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

TODAY = "2026-12-02"
BASE_DATE = "2026-12-01"   # K 线末日 / 收盘基准 (12-01 周二, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261202.json")
RUN_ID = "01a23429-162d-72de-b686-535fdea406b9"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-01 收盘基准 (腾讯快照 202612011614xx 冻结口径, 与报告头部互证: 上证 3653.22 -0.58% ✓)
IDX_CLOSE = {"sh000001": -0.58, "sz399001": -1.37, "sz399006": -2.88, "sh000688": -3.54}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -2.093
SH_CLOSE = -0.58        # 上证 收 3653.22
MK_AVG_ALL = -1.40      # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 35, "label": "冰点", "position": 0.20, "zt_count": 71, "dt_count": 7}

NAMES = {"600919": "江苏银行", "603926": "铁流股份", "003013": "地铁设计",
         "600887": "伊利股份", "600025": "华能水电"}
# 巨潮行业副源 (profile 口径; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "600919": "货币金融服务 (城商行)",
    "603926": "汽车制造业 (汽车零部件/离合器)",
    "003013": "专业技术服务业 (工程咨询服务/城轨设计)",
    "600887": "食品制造业 (饮料乳品)",
    "600025": "电力、热力生产和供应业 (水电)",
}

BUSINESS = {
    "600919": ("江苏银行 —— 江苏省最大城商行 (2007 年由无锡/苏州/南通等 10 家城商行合并设立, "
               "2016 年上交所 IPO), 主营公司和个人金融、支付结算、资金、投资银行、融资租赁等。"
               "2026 前三季营收 760.8 亿 (+13.2%), 归母 330.95 亿 (+8.2%), 扣非 +8.0% — 营收双位数"
               "增长领先上市银行平均, ROE 11.75%, 不良率长期 1% 以下量级。PE_TTM 6.82 / PB 0.90 "
               "(破净), 市值 2525 亿 — 典型低估值高股息防御品种"),
    "603926": ("铁流股份 —— 汽车离合器总成龙头, 四大板块: 汽车传动系统 (离合器)、机器人核心零部件 "
               "(谐波减速器/关节模组方向)、高精密零部件、商用车智慧服务。2026 前三季营收 17.1 亿 "
               "(-3.3%) 负增长, 归母 0.93 亿 (+22.4%) 靠利润率改善 (毛利率修复+费用管控) 而非收入扩张, "
               "ROE 仅 5.23%。PE_TTM 49.05 偏高 / PB 2.60, 市值 46 亿小盘 — 机器人题材 (热点主线第 2 位) "
               "估值溢价明显, 基本面体量与估值不匹配"),
    "003013": ("地铁设计 —— 广州地铁集团控股的轨道交通勘察设计院 (城轨设计龙头, A 股稀缺标的), "
               "主营轨交/市政/建筑勘察设计、规划咨询、工程总承包及数智化/低碳技术服务。2026 前三季 "
               "营收 19.1 亿 (-15.3%), 归母 1.90 亿 (-49.7%), 扣非 -44.7% — 基建投资放缓 + 设计订单"
               "结算周期拉长, 盈利腰斩, ROE 5.61%。PE_TTM 30.35 / PB 2.50, 市值 76 亿 — 基本面显著"
               "恶化, 股价逆势靠'城轨+低空(数智化)'题材支撑"),
    "600887": ("伊利股份 —— 亚洲乳业龙头 (液态奶/奶粉/冷饮全品类, 金典/安慕希/优酸乳等), 2026 前三季 "
               "营收 938.1 亿 (+3.6%), 归母 88.04 亿 (-15.6%) — 原奶周期供需再平衡 + 终端需求疲弱 + "
               "费用投放挤压利润, ROE 15.49% 仍属优秀。PE_TTM 20.9 合理 / PB 3.66, 市值 2068 亿 — "
               "防御性消费白马, 估值合理但盈利下行期"),
    "600025": ("华能水电 —— 华能集团旗下澜沧江流域水电开发运营主体 (小湾/糯扎渡等大型水电站群, "
               "'西电东送'主力, 水风光一体化), 2026 前三季营收 211.1 亿 (+2.3%), 归母 75.54 亿 "
               "(+0.2%) 基本持平 — 来水偏枯年发电量承压, 电价稳定。ROE 10.34%, PE_TTM 25.28 / "
               "PB 2.95, 市值 2154 亿 — 类债防御性公用事业, 股息型资金避风港"),
}

# 邻近板块键 (胜率库语义邻近)
NEIGHBORS = {
    "600919": [],
    "603926": ["轮胎", "汽车"],
    "003013": ["园林工程", "工程机械", "装修装饰", "建筑装饰"],
    "600887": ["食品综合", "软饮料"],
    "600025": ["新能源发电"],
}

RISKS = {
    "600919": [
        "🟡 **银行股慢变量**: 营收 +13.2% 高增部分受债券投资收益/规模扩张驱动, 净息差收窄趋势未变, 利润增速 (+8.2%) 低于营收增速",
        "🟡 **RSI 偏热 + 突破区**: 20 日区间位置 97%, RSI 75 偏热 — 盘前现价 13.76 已近 20 日高 13.80, 追高盈亏比一般",
        "🟢 缓释项: PB 0.90 破净 + PE 6.8 双低估值垫 / 板块 银行 80% (4/5) 胜率样本为 5 只中最佳 / 大跌日逆势收红的防御属性正切合冰点市",
    ],
    "603926": [
        "🔴 **增收不增利的反面: 增利不增收**: 营收 -3.3% 负增长, 利润 +22.4% 全靠利润率改善 — 收入端未见扩张, 持续性存疑",
        "🔴 **估值透支题材**: PE_TTM 49 偏高 + ROE 仅 5.23% — 机器人题材 (热点主线第 2) 给了小盘股高溢价, 题材退潮回撤风险大",
        "🟡 **RSI 62 健康 but 突破区**: 20 日区间位置 93%, 价 19.91 距 20 日高 20.40 仅 -2.4%",
        "🟢 缓释项: 板块 汽车零部件 76.9% (30/39) 为胜率库最厚样本之一 / 负债率 38.6% 低杠杆 / 技术面 55/55 满分",
    ],
    "003013": [
        "🔴 **盈利腰斩**: 前三季归母 -49.7% / 扣非 -44.7% / 营收 -15.3% 三线齐跌 — 基建放缓周期里设计院订单与结算双承压",
        "🔴 **深度评级必不达标**: 预计综合分 55-60 中性区间, 铁律 ≥增持 65 无法通过",
        "🟡 **板块冷启动**: 城轨建设无胜率记录, 邻近 建筑装饰 0% (0/1) / 其他专业工程 0% (0/1) 方向偏负, 园林工程 100% (2/2) 样本太薄",
        "🟢 缓释项: 城轨设计 A 股稀缺标的 + 数智化/低空题材催化仍在 + 技术面均线多头",
    ],
    "600887": [
        "🟡 **盈利下行期**: 前三季归母 -15.6% — 原奶周期与需求疲弱双重挤压, 拐点未现",
        "🟡 **深度评分贴线**: ROE 15.5% 优秀但净利负增长记 0 分, 预计 64-66 贴增持线 — 铁律裁定存在不确定性",
        "🟡 **PB 3.66 偏高**: 消费白马估值中枢上移, 安全边际一般",
        "🟢 缓释项: 乳品板块 66.7% (2/3) + 食品综合 66.7% (4/6) 邻近印证 / 大盘防御属性 (大跌日逆势收红) / 60 日 +24% 趋势健康",
    ],
    "600025": [
        "🟡 **盈利零增长**: 前三季归母 +0.2% / 扣非 -0.3% — 来水偏枯年发电量承压, 增长引擎暂熄",
        "🟡 **板块样本极薄**: 水电 100% 仅 1/1 笔, 新能源发电 100% 1/1 — 无统计约束力, 冷启动级",
        "🟡 **RSI 77 超买**: 20 日区间位置 86%, 短线超买回踩风险",
        "🟢 缓释项: PE 25/PB 2.95 估值面 15/15 满分 / 类债股息属性正切合冰点市防御需求 / 均线多头趋势完好",
    ],
}

SECTOR_VERDICT = {
    "600919": ("本键 银行 80% (4/5) 为 5 只候选中最佳板块胜率, 样本 5 笔虽薄但方向明确; "
               "胜率库整体 50.7% (542 笔) 下 银行显著跑赢 — 关联板块胜率正向支撑"),
    "603926": ("本键 汽车零部件 76.9% (30/39) 为胜率库最厚强样本之一 (30 胜), 邻近 轮胎 100% (1/1); "
               "板块胜率统计意义强, 正向支撑; 需区分: 高胜率来自板块整体动量, 不担保题材高估值个股"),
    "003013": ("本键 城轨建设冷启动无记录; 邻近 园林工程 100% (2/2) / 工程机械 100% (1/1) 偏正但合计 "
               "3 笔太薄, 建筑装饰 0% (0/1) / 装修装饰 33.3% (1/3) 偏负 — 邻近键相互矛盾, 无统计约束力"),
    "600887": ("本键 乳品 66.7% (2/3) + 邻近 食品综合 66.7% (4/6) 方向中性偏正, 合计 9 笔样本中等; "
               "软饮料 50% (1/2) 中性 — 板块胜率温和正向, 不构成排除项"),
    "600025": ("本键 水电 100% (1/1) + 邻近 新能源发电 100% (1/1) — 单笔样本无统计意义, 冷启动级; "
               "公用事业防御属性与冰点市契合属逻辑支撑而非统计支撑"),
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
    """腾讯快照: 盘前=12-01 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周三: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 2)
    legs = {"weekday": "周三" if d.weekday() == 2 else f"非周三?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-02 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-01 收盘口径。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
    except Exception as e:
        print(f"  live 情绪源异常(盘前): {e}")
    snap = check_ice_point_guard(sent={"score": SNAP["score"], "label": SNAP["label"],
                                       "zt_count": SNAP["zt_count"], "dt_count": SNAP["dt_count"]})
    return live, snap


def briefing_anomaly():
    """早盘简报异常取证: 价格列代码碰撞复现 (上证列=000001.SZ 平安银行昨收口径)。"""
    brief = os.path.join(REPORT_DIR, TODAY, "盘前", f"{TODAY}_0830_早盘简报.md")
    ev = {"brief": brief, "exists": os.path.isfile(brief),
          "sh_price_claimed": None, "sh_change_claimed": None,
          "sentiment_claimed": None, "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(3)
    m3 = re.search(r'市场情绪[:：]\*?\*?\s*(\S+)', txt)
    if m3:
        ev["sentiment_claimed"] = m3.group(1)
    ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                     f" (真值 3653.22 -0.58% 12-01 周二收盘, 价格列代码碰撞复现 —"
                     f" ¥12.22 为 000001.SZ 平安银行昨收口径)"
                     f" + 简报情绪「{ev['sentiment_claimed']}」非结构化文本"
                     " → 不采信, 候选池只认主链报告 Top10 表")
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
    """单股深度分析 md (结构同 2026-11-25-深度分析-000400.md)。"""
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

> 生成时间: {TODAY} 08:4x | 数据基准: **{BASE_DATE} 周二收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:09 盘前版, Top10 共 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
    print(f"AAna 深度分析 — {TODAY} (周三交易日盘前, 数据基准 {BASE_DATE} 周二收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:09 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 🛑冰点停止交易 | 大盘平均 {MK_AVG_ALL}% "
          f"上证 {SH_CLOSE}% 收 3653.22")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周三" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3653.22 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3653.22 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.58/深成-1.37/创业板-2.88/科创50-3.54) | 大盘均 {MK_AVG_ALL}%")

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
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行 (情绪 35 冰点, 建议仓位 20% 空仓观望, 报告交易建议=停止交易)'}")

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
                 if qm["ocf_cum"] is not None else "OCF 缺失 (银行/摘要表口径, 修正链不触发)")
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
            f"{'✅' if guard_pass else '❌'} 守卫放行 (情绪 {SNAP['score']} {SNAP['label']}, "
            f"{'快照+live 双口径一致冰点' if not guard_pass else ''})",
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
        print(f"\n🏁 0 推荐 (铁律无候选达标 — 守卫冰点否决)")
        if deep_top:
            print(f"   深度排名 Top1 (仅排名, 非推荐): {deep_top['code']} {deep_top['name']} "
                  f"深度 {deep_top['total']} {deep_top['rating']} | 板块"
                  f"[{deep_top['sector_stat_key'] or '冷启动'}] {deep_top['sector_win_rate']}")

    # ---- 早盘简报异常披露 ----
    ev = briefing_anomaly()
    print(f"\n⚠️ 早盘简报异常披露 (不采信): {ev['exists']}")
    if ev["exists"]:
        print(f"   {ev['verdict']}")

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items() if k.startswith("20261202")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    FORBIDDEN_GID = occ.get("20261202")   # 裸日期空占位组 (get_or_create_group 今晨建, 股票待写入)
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261202* 占用: {occ} "
          f"(裸日期空占位组 gid={FORBIDDEN_GID} 严禁触碰)")
    if recommend:
        raise SystemExit("未实现路径: 守卫放行日才走建组分支 (今日冰点 0 推荐, 见先例清单)")
    else:
        sync_action, sync_result = "skip", "guard_ice_point_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 20261202ZZ) ===")
        print(f"    归因: 快照+live 双口径 情绪 35 冰点 → P0 守卫不放行; 报告自身交易建议=⚠️停止交易、"
              f"建议仓位 20% 空仓观望")
        print(f"    先例: 11-13/11-14/11-15/11-19/11-21/11-22/11-23/11-26/11-28/11-29 0 推荐日均不建组")
        print(f"    深度排名仅作观察记录, 不构成实盘/纸面建仓指令")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:09 盘前版, Top10 表 5 只, 涨跌幅=昨收(12-01)口径",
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
           "briefing_anomaly": ev,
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
                              "groups_20261202_occupied": occ,
                              "forbidden_bare_gid": FORBIDDEN_GID}}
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
