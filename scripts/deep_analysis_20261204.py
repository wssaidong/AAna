#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-04 (周五交易日盘前 08:3x) — 报告 Top10 表共 5 只
当日报告 = reports/2026-12-04-选股报告.md (2026-12-04 08:02:17 盘前版, 涨跌幅=昨收=12-03 周四收盘口径)
候选池 = 5 只 (与 12-03 周四报告池完全同池滚动):
  603109 神驰机电 (Top10#1+潜力榜, 报告综合 65, 技术分 78, +3.66%, 软止损 16.74, MA多头MACD金叉)
  605378 野马电池 (Top10#2+潜力榜, 报告综合 65, 技术分 78, +3.60%, 软止损 16.18, MA多头MACD金叉)
  002414 高德红外 (Top10#3+强势榜, 报告综合 64, 技术分 78, +4.49%, 软止损 10.84, MA多头MACD金叉)
  000409 云鼎科技 (Top10#4+活跃榜, 报告综合 64, 技术分 78, +3.09%, 软止损 9.7,  MA多头MACD金叉)
  002026 山东威达 (Top10#5+活跃榜, 报告综合 64, 技术分 78, +2.96%, 软止损 14.18, MA多头MACD金叉)
基准 = 12-03 周四收盘 (信息冻结点, 今日 09:30 开盘前无新行情; 腾讯快照 202612031614xx 口径):
      上证 3664.02 -0.10% · 深成 11035.20 -0.25% · 创业板 2464.51 -0.80% · 科创50 1383.20 -1.04%
      → 四均 -0.548% · 大盘平均 -0.39% (报告口径) · 涨停 91/跌停 9 · 缩量分化下跌日
铁律: 最值得购买者需基准交易日当日胜出 (强于四均+上证+大盘均) + 正盈利 + 深度评级 ≥增持(65) +
      未破止损 + 守卫放行; 今日快照 情绪 60 回暖 (仓位 70%) → 守卫预期放行; 下跌日要求正盈利 →
      候选须逆市收红, 5 只全部 +2.96%~+4.49% 形式上过胜出腿, 实际定夺看深度评级
评分: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 引擎) + 全部修正规则:
      估值失真 v1 (10-28) / 增长质量 v1 (11-10) / 低基数·负基数 v2 (11-09) / PE过低陷阱 v1 (11-17) /
      累计亏损硬约束 v1 (11-25)
板块: 603109 sina[汽车零部件] 73.2% (30/41) 全池最厚强样本 · 605378 sina[储能设备] 50% (1/2) ·
      002414 sina[其他电子] 80.0% (4/5) · 000409 sina[综合] 100% (2/2) (邻近 软件开发 75% 3/4) ·
      002026 sina[机械基础件] 85.7% (6/7)
早盘简报 (08:30) 核验: 上证 3664.02 -0.10% = 腾讯收盘快照真值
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
from deep_analysis_20261203 import fin_extract, quality_metrics, fund_score_with, yoy_disp

TODAY = "2026-12-04"
BASE_DATE = "2026-12-03"   # K 线末日 / 收盘基准 (12-03 周四, 开盘前信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
TODAY_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261204.json")
RUN_ID = "01a23e75-c4df-70f9-a6fa-03dd966b4ad3"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-03 收盘基准 (腾讯快照 202612031614xx 冻结口径, 与报告头部互证: 上证 3664.02 -0.10% ✓)
IDX_CLOSE = {"sh000001": -0.10, "sz399001": -0.25, "sz399006": -0.80, "sh000688": -1.04}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 3)   # -0.548
SH_CLOSE = -0.10         # 上证 收 3664.02
MK_AVG_ALL = -0.39       # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 60, "label": "回暖", "position": 0.70, "zt_count": 91, "dt_count": 9}

NAMES = {"603109": "神驰机电", "605378": "野马电池", "002414": "高德红外",
         "000409": "云鼎科技", "002026": "山东威达"}
# 巨潮行业副源 (profile 口径, 2026-12-04 实拉; sina 主键 industry_for_code 运行时拉取)
CNINFO_IND = {
    "603109": "电气机械和器材制造业 (小型发电机/通用汽油机及终端产品)",
    "605378": "电气机械和器材制造业 (高性能环保锌锰电池)",
    "002414": "计算机、通信和其他电子设备制造业 (红外焦平面探测器芯片/热像整机/综合光电系统/新型武器系统)",
    "000409": "软件和信息技术服务业 (信息化技术服务/煤气化专业技术服务)",
    "002026": "电气机械和器材制造业 (钻夹头/电动工具开关/锂电池包/智能制造系统)",
}

BUSINESS = {
    "603109": ("神驰机电 —— 重庆小型发电机/通用汽油机及其终端产品 (发电机组、发电电焊机组等) 制造商, "
               "覆盖'发动机-电机-整机'全链条, 出口为主 (欧美市场)。2026 前三季营收 25.10 亿 (+9.7%) "
               "温和增长, 但归母 0.83 亿 (-50.5%) / 扣非 0.71 亿 (-54.4%) 双降 — 盈利承压, Q3 单季"
               "扣非仅 0.05 亿 (-86.8%) 加速恶化。ROE 4.24%, 负债率 50.3%。PE_TTM 74.1 / PB 1.85, "
               "市值 36 亿 — 盈利下行期估值被动抬升, 股价强 (20日区间 94% 突破区) 主要靠板块情绪与"
               "资金, 基本面支撑薄"),
    "605378": ("野马电池 —— 高性能环保锌锰电池 (碱性/碳性) 制造商, 出口+内销, 应用于家电/遥控器/"
               "玩具等场景, 属传统一次电池制造 (非锂电/储能主线)。2026 前三季营收 8.91 亿 (-13.3%), "
               "归母 -0.10 亿 (同比转亏, -118.5%), 扣非 -0.14 亿 (-129.6%) — 三线齐降转亏。"
               "ROE -0.84%, 负债率 24.0% 低杠杆。PE_TTM -666 (亏损无意义) / PB 3.62, 市值 43.6 亿 "
               "— 累计亏损硬约束 v1 触发, 基本面 0/30"),
    "002414": ("高德红外 —— 湖北武汉红外热成像完整产业链龙头 (国内唯一民营), 覆盖红外焦平面探测器芯片 "
               "(自研, 碲镉汞/II类超晶格) → 热像整机 → 综合光电系统 → 新型武器装备全链条, 军品 + 民用 "
               "(户外消费/工业测温/安防) 双轮。2026 前三季营收 58.76 亿 (+91.5%), 归母 18.45 亿 "
               "(+217.1%), 扣非 17.98 亿 (+235.7%) — 三线爆发, 军贸/军品订单放量兑现。ROE 21.8% 优秀, "
               "负债率 29.1%。PE_TTM 24.5 (业绩爆发后估值反而不贵) / PB 5.64, 市值 380 亿 — 池内唯一"
               "'大体量+真增长+估值合理'三重共振标的"),
    "000409": ("云鼎科技 —— 山东能源集团旗下 ICT 服务商, 主营矿山智能化/信息化技术服务与煤气化专业"
               "技术服务 (能源行业数字化转型), 承接集团内智慧矿山、工业互联网项目。2026 前三季营收 "
               "7.99 亿 (-7.4%), 归母 0.43 亿 (-15.4%), 扣非 0.37 亿 (-22.9%) — 三线负增长。"
               "ROE 2.57% 弱, 负债率 33.9%。PE_TTM 90.8 / PB 4.06, 市值 59 亿 — 基本面 0/30, 股价强"
               "全靠资金/题材 (换手 12.85% + 量比 3.45 爆量, 短线情绪股特征)"),
    "002026": ("山东威达 —— 钻夹头全球龙头 (机床附件), 产品矩阵覆盖电动工具开关、锂电池包、粉末冶金件、"
               "精密铸造制品、锯片、机床及附件、智能制造系统集成及智能装备。2026 前三季营收 15.98 亿 "
               "(+11.0%), 归母 3.17 亿 (+38.1%) vs 扣非 1.51 亿 (-23.1%) — 归母/扣非大劈叉 (非经常项"
               "贡献约 1.66 亿; Q3 单季归母 1.98 亿 +174.9% vs 扣非 0.51 亿 -11.6%, 主业单季实为下滑)。"
               "ROE 7.94%, 负债率 27.0% 低。PE_TTM 19.0 / PB 1.61, 市值 64.4 亿 — 估值满分但盈利质量"
               "需打折"),
}

# 邻近板块键 (胜率库语义邻近)
NEIGHBORS = {
    "603109": ["其它通用机械", "工程机械", "汽车", "通用机械"],
    "605378": ["电子零部件制造", "电气设备"],
    "002414": ["电子零部件制造", "电子系统组装", "半导体"],
    "000409": ["软件开发", "互联网信息服务", "计算机应用"],
    "002026": ["其它通用机械", "工程机械", "其它专用机械", "机械设备"],
}

RISKS = {
    "603109": [
        "🔴 **盈利双降**: 归母 -50.5% / 扣非 -54.4%, Q3 单季扣非仅 0.05 亿 (-86.8%) 加速恶化 — 深度评级 64.5 中性, 不过增持线",
        "🟡 **估值被动抬升**: PE 74.1 系盈利腰斩推高, 非成长溢价; PB 1.85 尚合理",
        "🟡 **突破区追高**: 20日区间位置 94%, 12-03 高 17.55 收 17.26 留上影, 追高盈亏比一般",
        "🟢 缓释项: 板块 汽车零部件 73.2% (30/41) 全池最厚强样本 / 技术 53/55 全池最高 (均线多头+RSI 61 健康+60日 -1% 无透支)",
    ],
    "605378": [
        "🔴 **累计亏损**: 前三季归母 -0.10 亿 / 扣非 -0.14 亿 双负 — 累计亏损硬约束 v1 触发, 净利分支记 0, 基本面 0/30",
        "🔴 **PE 负值无意义**: PE_TTM -666 (亏损), PB 3.62 对亏损标的偏贵 — 评级 51.7 中性, 不过增持线",
        "🟡 **板块样本薄**: 储能设备 50% (1/2), 邻近 电气设备 0% (0/1) — 无统计约束力",
        "🟢 缓释项: 技术 51/55 (均线多头 + 60日 +14% 健康) / 负债率 24% 低杠杆",
    ],
    "002414": [
        "🟡 **PB 5.64 偏高**: 军工/芯片自研溢价, 估值面被 PB 拖累 (9/15)",
        "🟡 **增速降档**: Q3 单季归母 +23.2% / 扣非 +26.0%, 较 H1 爆发增速明显回落 — 需确认订单持续性",
        "🟡 **RSI 68 偏热 + 前高压力**: 20日高 11.32 就在头顶, 12-03 冲 11.32 收 11.18, 突破需放量确认 (当日量 99.8 万手已近倍增)",
        "🟢 缓释项: 三线爆发 营收+91.5%/归母+217.1%/扣非+235.7%, ROE 21.8%, PE 24.5 合理 — 池内唯一真增长标的 / 板块 其他电子 80.0% (4/5)",
    ],
    "000409": [
        "🔴 **三线负增长**: 营收 -7.4% / 归母 -15.4% / 扣非 -22.9%, ROE 2.57% — 基本面 0/30, 评级 44.4 减持",
        "🔴 **估值双高**: PE 90.8 / PB 4.06 系盈利下滑+题材推高",
        "🟡 **爆量情绪股**: 换手 12.85% + 量比 3.45 + RSI 70 偏热 — 12-03 日内高 10.62 回收 10.00 (回吐 5.8%), 筹码博弈激烈",
        "🟢 缓释项: 综合 100% (2/2) / 邻近 软件开发 75% (3/4) 方向正, 但样本合计仅 8 笔",
    ],
    "002026": [
        "🔴 **归母/扣非大劈叉** (增速差 61pp): Q3 单季归母 +174.9% 系非经常项 (~1.66 亿) 推高, 主业单季扣非 -11.6% — 增长质量修正链因 OCF 缺失未形式触发, 归母口径形式有效但定性层按盈利质量打折",
        "🔴 **全池超买最重**: RSI 78.4 超买 + 换手 16.74% + 20日区间 93% — 短线追高回撤风险最大",
        "🟡 **60日 +22.3%**: 已有一段涨幅, 本轮启动位置不算低",
        "🟢 缓释项: PE 19.0 / PB 1.61 估值 15/15 满分 / 板块 机械基础件 85.7% (6/7) + 邻近 其它通用机械 100% (2/2)、工程机械 100% (1/1) 全正",
    ],
}

SECTOR_VERDICT = {
    "603109": ("本键 汽车零部件 73.2% (30/41) 为全池最厚最强板块样本 (胜率库整体 50.2% 显著上方); "
               "邻近 其它通用机械 100% (2/2) / 工程机械 100% (1/1) 方向正, 汽车 0% (0/1) / 通用机械 "
               "0% (0/2) 样本薄 — 综合方向明确正向, 板块胜率强支撑 (但个股基本面不配合)"),
    "605378": ("本键 储能设备 50% (1/2) 无统计力; 邻近 电子零部件制造 50% (3/6) 中性 / 电气设备 "
               "0% (0/1) 薄负 — 板块胜率不构成方向约束"),
    "002414": ("本键 其他电子 80.0% (4/5) 方向正且样本较厚; 邻近 电子零部件制造 50% (3/6) 中性 / "
               "电子系统组装 33.3% (1/3) 偏负 / 半导体 100% (1/1) 薄正 — 综合方向中性偏正, 板块胜率"
               "温和支撑"),
    "000409": ("本键 综合 100% (2/2) 方向正但样本薄; 邻近 软件开发 75% (3/4) 方向正 (巨潮行业=软件"
               "和信息技术服务业语义邻) / 互联网信息服务 100% (1/1) / 计算机应用 0% (0/1) — 综合方向"
               "中性偏正, 样本合计 8 笔约束力有限"),
    "002026": ("本键 机械基础件 85.7% (6/7) 强样本 (11-17 曾作邻近键支撑方向); 邻近 其它通用机械 "
               "100% (2/2) / 工程机械 100% (1/1) 全正, 其它专用机械 50% (1/2) / 机械设备 50% (1/2) "
               "中性 — 综合方向明确正向, 板块胜率强支撑"),
}


def parse_top10_full(text):
    """解析 '🏆 重点关注 Top 10' 表格 (口径同 deep_analysis_20261203)。"""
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
                         "v24_total": re.sub(r"\*", "", cells[7]) if len(cells) > 7 else None,
                         "stop_raw": cells[10] if len(cells) > 10 else None})
    return rows


def tencent_quotes(codes):
    """腾讯快照: 盘前=12-03 收盘冻结口径。返回 {code: (现价, 涨跌幅%, 时间戳, 昨收)}"""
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
    """交易日三副腿核验 (周五: 今日报告存在 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 4)
    legs = {"weekday": "周五" if d.weekday() == 4 else f"非周五?!({d.weekday()})",
            "report_today": os.path.isfile(TODAY_REPORT),
            "cron_generated": None, "cron_pool_line": None}
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            for line in f:
                if "生成 2026-12-04 动态选股报告" in line:
                    legs["cron_generated"] = True
                if "动态股票池" in line:
                    legs["cron_pool_line"] = line.strip()[:120]
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源 (ths) = 12-03 收盘口径。"""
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
    """早盘简报核验 (12-02 曾发生价格列代码碰撞事故, 必须复核)。"""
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
    if ev["sh_price_claimed"] == 3664.02 and ev["sh_change_claimed"] == "-0.10%":
        ev["verdict"] = "简报上证 3664.02 -0.10% = 腾讯收盘快照真值, 无代码碰撞异常"
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 3664.02 -0.10% → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-03-深度分析-*.md)。"""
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

> 生成时间: {TODAY} 08:3x | 数据基准: **{BASE_DATE} 周四收盘** (信息冻结点, 今日 09:30 开盘前无新行情) | 目标事件: **T+0 今日盘中决策**
> 报告: reports/{TODAY}-选股报告.md (08:02:17 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code]} (巨潮) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮 profile + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周五交易日盘前, 数据基准 {BASE_DATE} 周四收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(TODAY_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(TODAY_REPORT)))
    print(f"📄 当日报告: {TODAY_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:02:17 盘前版, 主链 cron 生成)")
    text = open(TODAY_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} ✅正常交易 | 大盘平均 {MK_AVG_ALL}% "
          f"上证 {SH_CLOSE}% 收 3664.02")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周五" and legs["report_today"] and legs["cron_generated"]
    print(f"\n📅 交易日三副腿核验: weekday={legs['weekday']} | 今日报告存在={legs['report_today']} "
          f"| cron生成记录={'✅' if legs['cron_generated'] else '❌未见'} | 池行: {legs['cron_pool_line']} "
          f"→ {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == 3664.02 and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 3664.02 {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证-0.10/深成-0.25/创业板-0.80/科创50-1.04) | 大盘均 {MK_AVG_ALL}%")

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
            # 修复 12-03 模板潜藏 bug: qm 无 "kf_yoy" 键 (12-03 未触发 loss/triggered 分支故未暴露)
            fs_, fnotes = fund_score_with(fin["kf_yoy"], fin["roe"], fin["rev_yoy"], loss_note=loss_note)
        elif qm["triggered"]:
            fs_, fnotes = fund_score_with(fin["kf_yoy"], fin["roe"], fin["rev_yoy"])
            fnotes = fnotes + [f"[{qm['trigger_reason']}] 归母 {fin['gm_yoy']:+.1f}% → 扣非 {fin['kf_yoy']:+.1f}%"]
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
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261203") or k.startswith("20261204")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261203*/20261204* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = f"待 sync_zz_20261204.py 建组 {TODAY.replace('-', '')}ZZ 只含 {recommend['code']}"
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 {recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261204.py (sync_zz_20261203 防御口径: 服务端预扫当日占用 gid / "
              f"裸日期空占位组 20261204 gid={occ.get('20261204')} 严禁触碰 / groups.json 只新增 ZZ key)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")
        print(f"    先例: 11-13/11-14/11-15/11-19/11-21/11-22/11-23/11-26/11-28/11-29/12-02 0 推荐日均不建组")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": TODAY_REPORT,
           "report_note": "08:02:17 盘前版, Top10 表 5 只, 涨跌幅=昨收(12-03)口径, 与 12-03 池同池滚动",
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
                              "groups_20261203_20261204_occupied": occ}}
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
