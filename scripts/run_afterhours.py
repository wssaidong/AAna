#!/usr/bin/env python3
"""
A股盘后战报 端到端生成脚本

用法:
    python3 scripts/run_afterhours.py                    # 跑今天 (cron 推荐)
    python3 scripts/run_afterhours.py 2026-06-08         # 跑指定日期
    python3 scripts/run_afterhours.py 2026-06-08 --dry   # 不推送飞书，只输出
"""
import argparse
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta

import requests

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
FEISHU_USER = "ou_5d0124d26ed21365f74764fcb9fa01b7"
REPORT_DIR = "/Users/cai/code/AAna/reports"

# v2026-08-23 Phase 3-2: log silenced() fallback
try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
    from _logger import silenced as _silenced
except Exception:
    def _silenced(label, exc):  # noqa: E731
        pass

# v2026-08-23 Phase 4A: 数据源 facade 接入 scripts.data_sources
#   之前 4 个函数 (tencent_quote/get_indices/ths_hot/get_industry_ranking)
#   在本文件重复实现，已删除，改用 scripts.data_sources 真权威版本。
#   scripts.data_sources.tencent_quote 与原版行为相同（用 get_prefix 判断前缀），
#   ths_hot_reason 返回 dict 而原 ths_hot 返回 list — 提供 wrapper 保持向下兼容。
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
try:
    from scripts import data_sources as ds
except Exception:
    # 兼容 analysis_tools.data_sources 旧路径 (Phase 4A shim)
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from analysis_tools import data_sources as ds  # noqa: F401


def tencent_quote(codes):
    """腾讯行情:从 scripts.data_sources facade 复刻 key 行为

    原返回 dict: {'sh000001': {name, code6, current, prev_close, change_pct}, ...}
    ds.tencent_quote 返回相同结构。
    """
    if isinstance(codes, str):
        codes = [c.strip() for c in codes.split(",")]
    return ds.tencent_quote(codes)


def _kline_daily_closes(symbol, count=8):
    """腾讯日K（qfq）→ [(date, close), ...]，按日期升序。

    端点矩阵: fqkline/qfq → WAF 501 时降级 kline/kline 非复权
    （与 scripts/deep_analysis_20261103.py 同款降级策略）。
    """
    for path, var in (("fqkline/get", "qfqday"), ("kline/kline", "day")):
        try:
            if path == "fqkline/get":
                url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
                param = f"{symbol},day,,,{count},qfq"
            else:
                url = "https://web.ifzq.gtimg.cn/appstock/app/kline/kline"
                param = f"{symbol},day,,,{count},"
            r = requests.get(url, params={"param": param},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            data = (r.json() or {}).get("data") or {}
            node = data.get(symbol) or {}
            rows = node.get(var) or node.get("day") or []
            if rows:
                return [(row[0], float(row[2])) for row in rows
                        if len(row) > 2 and row[2]]
        except Exception:
            continue
    return []


def rebuild_prev_close_baselines(codes, date_str):
    """用腾讯日K 重建候选池的**昨收口径** baseline（基准日收盘涨跌幅）。

    ⚠️ 2026-11-17 实战（v1.41）: 当上游只留下**开盘后重跑版**报告时，
    报告里的"涨跌幅"列是**当日盘中实时涨幅**，与当日收盘自指 —— 拿它当
    baseline 会算出"Δ = 当日收盘 − 当日盘中"的自指比较（v1.30 已警告过）。
    四源回捞全落空 → 兜底用 intraday 列 → 命中率/超额/延续性全部失真。

    本函数直接从日K 取**基准日（date_str 前一交易日）的收盘涨跌幅**：
      baseline = (基准日收盘 / 基准日前一交易日收盘 − 1) × 100
    这与 skill 定义的"昨收口径 baseline"（报告 08:03 生成时列里写的就是
    昨日收盘涨跌幅）**同源**，且逐股可独立核对。

    返回 {code: baseline_pct}；取不到的 code 不出现在 dict 中。
    """
    out = {}
    for code in codes:
        symbol = f"{_code_prefix(code)}{code}"
        closes = _kline_daily_closes(symbol)
        if len(closes) < 2:
            continue
        # 只用 date_str **之前**的交易日（排除当日），取最后两个收盘
        prior = [(d, c) for d, c in closes if d < date_str]
        if len(prior) < 2:
            continue
        base_day, base_close = prior[-1]
        _, prev_close = prior[-2]
        if not prev_close:
            continue
        out[code] = (base_close / prev_close - 1) * 100
    return out


def get_indices():
    """上证/深证/创业板/中小100/沪深300/科创50 — 用 ds.tencent_quote"""
    codes = ["sh000001", "sz399001", "sz399006", "sz399005", "sz399300", "sh000688"]
    q = tencent_quote(codes)
    # ⚠️ 2026-10-21 修复: ds.tencent_quote 同时返回裸 6 位 key 和带前缀 key
    # （2026-08-31 兼容性改造），6 个指数会变成 12 个条目。
    # 旧代码 `len(indices) != 6` 因此永远误报 "只拉到 12/6 个指数"。
    # 正确做法: 按实际需要的 6 个带前缀 key 判断覆盖率。
    missing = [c for c in codes if c not in q]
    if missing:
        print(f"⚠️  指数缺失: {missing}")
    return q


def _ths_reason_is_degraded(rows):
    """同花顺 getharden 的**降级响应**判定（v1.57 新增）。

    ⚠️ **2026-12-28 实战（v1.57）**: 该接口会**间歇性**返回降级数据 ——
    每一行的 `reason` 都是同一个泛化标签 **"其他"**（实测 6 次请求里 **5 次**
    返回 `其他`×53 行，只有 1 次返回真实题材标签 `国企改革`/`机器人`/…）。
    该降级**不报错、条数也正常（53 行）**，因此旧代码会**静默接受** →
    「今日最强题材」塌缩成「其他 53次」，主线题材塌成 `["其他"]`，
    新晋异动 Top5 的题材去重全部失效（只剩 1 只），概念级题材重合度
    退化成 1/10 → **整份战报的结构性信息被一个降级响应废掉**。

    判定: 所有行的 reason 都是同一个标签，且该标签是**泛化词**
    （"其他"/"其它"/"未知"）→ 判为降级。
    返回 True = 降级（不可用）。
    """
    if not rows:
        return False
    reasons = {str(r.get("reason") or "").strip() for r in rows}
    reasons.discard("")
    if len(reasons) != 1:
        return False
    only = next(iter(reasons))
    return only in ("其他", "其它", "未知", "其他板块")


def _ths_limitup_pool(date_str, max_pages=12, page_size=50):
    """同花顺 **涨停池 dataapi**（v1.57 新增，getharden 降级时的备用源）。

    ⚠️ **2026-12-28 实战（v1.57）**: `getharden` 接口会**间歇性**返回降级数据
    （所有行 `reason` 都是泛化标签"其他"，实测 30 次请求 **0 次**拿到真实标签，
    而 15:30 首次跑时**正常**）→ 题材热度塌成「其他 53次」、新晋异动 Top5
    只剩 1 只、概念级重合度退化成 1/10。**不报错、不缺行**，静默污染整份战报。

    备用源 `data.10jqka.com.cn/dataapi/limit_up/limit_up_pool` 实测
    **5/5 稳定**返回真实 `reason_type`（题材标签）+ `change_rate`（涨跌幅），
    且支持历史日期（用于题材环比）。

    ⚠️ 坑: `limit` 参数 **>50 会返回空**（实测 limit=200/300 → 0 行），
    必须 `limit=50` 逐页翻。`filter=HS,GEM2STAR` 已含北交所以外全市场；
    追加 `BJ` 反而返回空。

    返回 list（字段与 `ths_hot()` 对齐）:
      [{code, name, reason, date, market, change_pct}]
    """
    import requests as _rq
    try:
        ds = date_str.replace("-", "")
    except Exception:
        return []
    out = []
    for page in range(1, max_pages + 1):
        url = ("https://data.10jqka.com.cn/dataapi/limit_up/limit_up_pool"
               f"?page={page}&limit={page_size}"
               "&field=199112,10,9001,330329,330325,9002,330323,330324,"
               "1968584,3475914,9004"
               "&filter=HS,GEM2STAR&order_field=330324&order_type=0"
               f"&date={ds}")
        try:
            s = _rq.Session()
            s.trust_env = False   # ⚠️ 东财/同花顺直连，勿走系统代理
            r = s.get(url, headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/131.0.0.0 Safari/537.36",
                "Referer": "https://data.10jqka.com.cn/",
            }, timeout=15)
            j = r.json()
        except Exception:
            break
        info = ((j.get("data") or {}).get("info")) or []
        if not info:
            break
        for x in info:
            code = str(x.get("code") or "").zfill(6)
            if not code:
                continue
            out.append({
                "code": code,
                "name": x.get("name", ""),
                "reason": str(x.get("reason_type") or ""),
                "date": date_str,
                "market": x.get("market_id"),
                "change_pct": x.get("change_rate"),
            })
        if len(info) < page_size:
            break
    return out


def ths_hot(date_str, max_attempts=6):
    """同花顺强势股（直连接口，保留行级 date 字段用于非交易日过滤）

    ⚠️ 2026-10-26 修复（两层）:
    1. 同花顺 /date/{非交易日}/ 端点**不返回空**，而是回落到"最近一个有数据的
       交易日"（实测 2026-10-24/25 两个非交易日都返回了 2026-10-26 当天的记录）。
       旧代码直接取用 → 题材环比变成"今天 vs 今天"，所有 diff 恒为 0。
       修复: 按行内 `date` 字段过滤，只保留 date == 请求日期的记录。
    2. ds.ths_hot_reason() 的返回结构**丢弃了行级 date 字段**（只回顶层
       'date' 回显），导致按行过滤无从下手 → 本函数改为直连接口解析。
    请求日无数据时返回 [] → previous_nonempty_hot_day 会继续向前回溯。

    ⚠️ **2026-12-28 修复（v1.57）**: 该接口会**间歇性**返回降级数据 ——
    所有行的 `reason` 都是泛化标签 **"其他"**（实测 6 次请求 5 次降级）。
    降级**不报错、行数正常** → 旧代码静默接受 → 题材热度塌成「其他 53次」、
    新晋异动 Top5 只剩 1 只、概念级重合度退化成 1/10。
    修复: 检出降级 → **重试**（最多 max_attempts 次），仍降级则返回**空列表**
    （宁可缺数据，也不输出塌缩的假题材）。
    """
    import requests as _rq
    url = (f"http://zx.10jqka.com.cn/event/api/getharden/date/{date_str}"
           f"/orderby/date/orderway/desc/charset/GBK/")
    best = []
    for _attempt in range(max_attempts):
        try:
            r = _rq.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/117.0.0.0 Safari/537.36"}, timeout=10)
            data = r.json()
        except Exception:
            continue
        rows = data.get("data") or []
        if _ths_reason_is_degraded(rows):
            # ⚠️ 降级响应 → 重试（换一次请求可能拿到真实标签）
            continue
        out = []
        for row in rows:
            # 端点在无数据日会回落成"最近交易日"的数据 → 必须按行级 date 过滤
            row_date = str(row.get("date") or "")[:10]
            if row_date != date_str:
                continue
            out.append({
                "code": str(row.get("code", "")).zfill(6),
                "name": row.get("name", ""),
                "reason": row.get("reason", ""),
                "date": row_date,
                "market": row.get("market"),
            })
        return out
    # 全部尝试均降级 → 走**备用源**（涨停池 dataapi，实测稳定）
    pool = _ths_limitup_pool(date_str)
    if pool:
        print(f"      ⚠️ getharden 题材标签连续 {max_attempts} 次降级（reason 全为「其他」），"
              f"已改用同花顺涨停池 dataapi 备用源（{len(pool)} 只）")
        return pool
    # 备用源也不可用 → 返回空（fail-closed）
    print(f"      ⚠️ 同花顺强势股题材标签连续 {max_attempts} 次降级（reason 全为「其他」），"
          f"且涨停池 dataapi 备用源不可用 → 本次强势股/题材数据置空（宁缺勿假）")
    return best


def _code_prefix(code):
    """6位代码 → 腾讯市场前缀（北交所 920xxx 走 bj，勿按 "9 开头 → sh"）。

    ⚠️ 2026-11-11 修复（v1.38）: 本文件原有 3 处内联前缀逻辑
    `'sh' if c.startswith('6') else 'sz'`，把北交所 920xxx 拼成 `sh920xxx`
    → 腾讯返回无行情 → 涨跌幅静默为 0 → 该股在同花顺强势股池里被当成
    "非涨停"过滤掉（2026-11-11 实测：920157 宇特光电 +29.99% 涨停，
    当日北交所涨幅第一，却因取不到价而从"新晋异动 Top5"候选池消失）。

    统一走 ds.get_prefix()（已修 920/43/83/87/88 → bj），避免三处逻辑漂移。
    """
    try:
        return ds.get_prefix(str(code).strip())
    except Exception:
        return "sz"


def enrich_with_quote(hot_list):
    if not hot_list:
        return hot_list
    codes = []
    for h in hot_list:
        c = h.get("code", "")
        if not c:
            continue
        codes.append(f"{_code_prefix(c)}{c}")
    q = tencent_quote(codes)
    for h in hot_list:
        c = h.get("code", "")
        if not c:
            continue
        prefix = _code_prefix(c)
        # 2026-08-31 修复: ds.tencent_quote 用 price/last_close (而非 current/prev_close)
        # 同时兼容两种命名: 优先 ds 标准字段, fallback 到旧字段
        q_entry = q.get(f"{prefix}{c}") or q.get(c) or {}
        if q_entry:
            h["change_pct"] = q_entry.get("change_pct", 0)
            h["current"] = q_entry.get("price", q_entry.get("current"))
            h["prev_close"] = q_entry.get("last_close", q_entry.get("prev_close"))
    return hot_list


#: 同花顺「名称派生伪题材」标签 —— 这些不是板块主线，是按**股票名称**归的类目。
#: 2026-11-09 实战: "“东方”"(7 次) / "“羊”字辈"(4 次) 分列题材热度榜 #2/#4，
#: 把真实主线（商业航天/人形机器人）挤到后面，且 "“东方”" 会通过
#: dynamic_top → final_priority 泄漏进新晋异动标签与"明日观察要点"的主线句。
#: 识别特征: 标签被**中文双引号包裹**（同花顺只对名称派生类目加引号）。
#: 已逐日核验 2026-11-02/03/04/05/06/09 六天，引号标签**全部**是名称派生伪题材：
#:   "“东方”"    → 东方创业/东方环宇/东方通信/大东方/东方嘉盛/日出东方/东方新能（名称含"东方"）
#:   "“羊”字辈"  → 红太阳/东方海洋/阳光照明/大西洋/鲁阳节能/安阳钢铁/光洋股份/盛洋科技
#:                  （名称含"羊/洋/阳"）
PSEUDO_THEME_QUOTE = "“"


def is_pseudo_theme(tag):
    """判断一个同花顺题材标签是否为「名称派生伪题材」。

    ⚠️ 2026-11-09 新增（v1.36）: 伪题材会被当真实主线展示**并泄漏进建议**，
    必须与 "ST板块" 一样在**展示层**过滤（不改 ths_hot 源数据）。

    与 "ST板块" 的区别: ST板块 是**投机类目**（退市/摘帽/扭亏），
    伪题材是**名称派生类目**（按股票名里的字归类），两者都不是板块主线。
    """
    return str(tag or "").strip().startswith(PSEUDO_THEME_QUOTE)


def theme_counter(hot_list):
    c = Counter()
    for item in hot_list:
        for r in str(item.get("reason") or "").split("+"):
            if r.strip():
                c[r.strip()] += 1
    return c


def filter_real_themes(counter, top_n=10):
    """从题材计数中滤掉伪类目，返回真实主线题材列表。

    ⚠️ 2026-11-09 新增（v1.36）: 同时过滤 "ST板块"（投机类目）与
    引号包裹的**名称派生伪题材**。两类都不是板块主线。
    """
    return [t for t, _ in counter.most_common()
            if t != "ST板块" and not is_pseudo_theme(t)][:top_n]


def _ths_industry_page(session, page, url_tmpl, headers, retries=4,
                        headers_factory=None):
    """抓同花顺行业板块单页，带 WAF 重试。

    ⚠️ **2026-11-30 新增（v1.46）**: `headers_factory` —— **每次重试都换一份
    新的 v-cookie**。同花顺的 WAF 挡板是**按 cookie 判定**的：同一份 cookie
    被挡后，后续重试拿到的是**同一张挡板页**，重试 4 次全部失败。
    实测（2026-11-30）：固定 cookie 重试 → 6 次里 3 次整轮失败、
    2 次只拿到第 1 页（50/90）；**每次重试换新 cookie** → 6/6 稳定拿到 90/90。

    这个截断不是"少几个板块"的小事 —— 页面按涨跌幅**降序**排列，
    只拿到第 1 页（涨幅前 50）意味着**整个跌幅榜缺失**：
    2026-11-30 实测截断时"跌幅 Bottom5"显示为
    医疗服务 **+2.65%** / 轨交设备 +2.67% / 医疗器械 +2.81% …—
    **全是上涨的板块被标成"跌幅榜"**，而真正的跌幅榜
    （公路铁路运输 -0.72% / 银行 -0.65%）在没抓到的第 2 页。
    与 v1.28（东财涨幅/跌幅榜标签与内容相反）**同族**。

    ⚠️ 2026-11-04 实战: 同花顺对无 v-cookie 的请求会**间歇性**返回 WAF 挡板页
    (实测 http 无 cookie 只有 4/6 次成功)。挡板页仍含 `<tbody>` 与一行占位
    `['1', '', '0.00', ...]`，**长度仅 ~1.8KB**。

    ⚠️ 更危险的坑: akshare 的 `stock_board_industry_summary_ths()` 用
    `pd.read_html` 解析，挡板页会被解析成"1 行空板块"而不报错 → 若恰好第 1 页
    被挡、第 2 页成功，函数会**静默返回第 2 页的部分数据**（实测 41 行、
    序号从 51 开始），当天涨幅第一的板块（半导体 +10.55%）直接丢失，
    "行业今日全貌"和"明日观察要点"的板块名全部失真。

    对策（本函数）：
      1. 带 v-cookie 请求（实测 6/6 稳定，挡板率 0）
      2. 逐页重试，挡板页（无 page_info / 无有效板块名）视为失败重试
      3. 校验完整性：总行数与 page_info 声明的分页规模一致才返回
      4. ⚠️ 2026-11-30（v1.46）：重试时**换新 v-cookie**（headers_factory）——
         挡板按 cookie 判定，同一份 cookie 重试仍是同一张挡板页
    """
    import time

    for attempt in range(retries):
        try:
            # ⚠️ 2026-11-30（v1.46）: 每次重试换一份**新的** v-cookie。
            # 同花顺挡板按 cookie 判定 —— 同一份 cookie 被挡后，重试拿到的
            # 还是同一张挡板页，retries 次全废（实测固定 cookie 6 轮里
            # 3 轮整轮失败、2 轮只拿到第 1 页 50/90；换新 cookie 后 6/6 拿全）。
            _h = headers
            if headers_factory is not None:
                try:
                    _h = headers_factory()
                except Exception:
                    _h = headers
            r = session.get(url_tmpl.format(page=page), headers=_h, timeout=15)
            text = r.text
            # 挡板页判定：没有分页信息，或表格里没有真实板块名
            if 'class="page_info"' not in text:
                raise ValueError("WAF 挡板页（无 page_info）")
            if len(text) < 5000:
                raise ValueError(f"WAF 挡板页（内容过短 {len(text)}B）")
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(text, features="lxml")
            rows = []
            for tr in soup.select("table tbody tr"):
                tds = [td.get_text(strip=True) for td in tr.find_all("td")]
                if len(tds) < 3:
                    continue
                name = tds[1].strip()
                if not name:          # 占位行（挡板页特征）
                    continue
                try:
                    pct = float(tds[2])
                except (TypeError, ValueError):
                    continue
                rows.append({
                    "name": name,
                    "change_pct": pct,
                    "code": "",
                    "up_count": tds[6] if len(tds) > 6 else 0,
                    "down_count": tds[7] if len(tds) > 7 else 0,
                    "leader": tds[9] if len(tds) > 9 else "",
                    "leader_change": tds[11] if len(tds) > 11 else 0,
                })
            if not rows:
                raise ValueError("表格无有效板块行")
            import re as _re
            m = _re.search(r'class="page_info"[^>]*>\s*(\d+)\s*/\s*(\d+)', text)
            total_pages = int(m.group(2)) if m else page
            return rows, total_pages
        except Exception:
            if attempt < retries - 1:
                time.sleep(0.6 * (attempt + 1))
    return [], 0


def _industry_ranking_ths(top_n=10):
    """同花顺行业板块 fallback — 东财 push2 全断时使用。

    ⚠️ 2026-10-26 实战: 东财 push2 **主域 + push2delay 双双 RemoteDisconnected**
    (已连续多日不可用), 行业全貌整段降级为"无数据" → 战报丢失最重要的
    "行业今日全貌"章节。同花顺行业接口返回 90 个行业板块的涨跌幅/净流入/涨跌家数。

    ⚠️ 2026-11-04 实战: 不再用 akshare 的 `stock_board_industry_summary_ths()`。
    该函数有两个叠加缺陷：
      (a) 首次请求常撞同花顺 WAF 挡板页 → `soup.find('span.page_info')` 返回
          None → AttributeError，整个 fallback 抛异常（实测 6 次里 4 次失败）
      (b) 更糟：它用 `pd.read_html` 解析，挡板页会被解析成"1 行空板块"而**不报错**；
          若第 1 页被挡、第 2 页成功，就**静默返回第 2 页的部分数据**
          （实测 41 行、序号从 51 开始），当天涨幅第一的板块（半导体 +10.55%）
          直接丢失 → "行业今日全貌"与"明日观察要点"里的板块名全部失真，
          且失真方式很隐蔽（不报错、有数据、只是不完整）。
    改为自带 WAF 重试 + 完整性校验的直接抓取（见 _ths_industry_page）。

    ⚠️ **2026-11-30 新增（v1.46）**: 重试时**换新 v-cookie**（挡板按 cookie 判定，
    固定 cookie 重试 = 同一张挡板页重试）。实测当日固定 cookie 6 轮里
    **3 轮整轮失败、2 轮只拿到第 1 页（50/90）**；换新 cookie 后 **6/6 拿全 90/90**。

    ⚠️ **截断的危害（v1.46 记录）**: 页面按涨跌幅**降序**排列，只拿到第 1 页
    （涨幅前 50）意味着**整个跌幅榜缺失** —— 2026-11-30 实测截断时战报输出
    「跌幅 Bottom5：医疗服务 **+2.65%** / 轨交设备 +2.67% / …」，**全是上涨的
    板块被标成"跌幅榜"**，而真正的跌幅榜（公路铁路运输 -0.72% / 银行 -0.65%）
    在没抓到的第 2 页。与 v1.28（东财涨幅/跌幅榜标签与内容相反）**同族**。
    因此本函数在拿不满时**必须**如实披露，且**不得**用残缺数据渲染跌幅榜。

    返回契约与东财一致: {top, bottom, total, fetched, universe, source}
      - top:    涨幅榜（降序）
      - bottom: 跌幅榜（升序，最差在前）
    """
    rows, err = [], ""
    try:
        import requests as _rq
        from py_mini_racer import MiniRacer
        from akshare.stock_feature.stock_board_industry_ths import _get_file_content_ths

        # 同花顺需要 JS 生成的 v cookie，无 cookie 会间歇性撞 WAF
        _UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/89.0.4389.90 Safari/537.36")
        headers = {"User-Agent": _UA}

        def _mk_headers():
            """生成一份**带新 v-cookie** 的请求头（v1.46）。

            同花顺 WAF 按 cookie 判定：同一份 cookie 被挡后，后续请求拿到的
            还是同一张挡板页 —— 换新 cookie 才是真正有效的重试。
            """
            h = {"User-Agent": _UA}
            try:
                js = MiniRacer()
                js.eval(_get_file_content_ths("ths.js"))
                h["Cookie"] = f"v={js.call('v')}"
            except Exception:
                h.update(headers)
            return h

        try:
            _js = MiniRacer()
            _js.eval(_get_file_content_ths("ths.js"))
            headers["Cookie"] = f"v={_js.call('v')}"
        except Exception as e:
            err = f"(v-cookie 生成失败，退化为无 cookie 请求: {e})"

        url_tmpl = ("http://q.10jqka.com.cn/thshy/index/field/199112/order/desc/"
                    "page/{page}/ajax/1/")
        sess = _rq.Session()
        page, total_pages = 1, 0
        while page <= 10:
            page_rows, total_pages = _ths_industry_page(
                sess, page, url_tmpl, headers, headers_factory=_mk_headers)
            if not page_rows:
                err = (err + "; " if err else "") + f"第 {page} 页抓取失败（WAF 挡板或超时）"
                break
            rows.extend(page_rows)
            if total_pages and page >= total_pages:
                break
            page += 1
        # 完整性校验：THS 行业一览表共 90 个板块（2 页 50+40）
        if rows and len(rows) < 80:
            err = (err + "; " if err else "") + \
                f"数据不完整（仅 {len(rows)}/90 个板块，疑似部分页被 WAF 拦截）"
    except Exception as e:
        return {"top": [], "bottom": [], "total": 0, "fetched": 0,
                "universe": 0, "source": "ths", "error": f"ths 行业接口失败: {e}"}

    if not rows:
        return {"top": [], "bottom": [], "total": 0, "fetched": 0,
                "universe": 0, "source": "ths",
                "error": f"ths 行业接口未取到有效数据: {err or '未知原因'}"}

    # 去重（同页可能重复），保留最后一次出现的涨跌幅
    dedup = {r["name"]: r for r in rows}
    rows = list(dedup.values())
    rows.sort(key=lambda x: -x["change_pct"])
    # ⚠️ 2026-11-30（v1.46）: `complete` —— 数据是否覆盖全部 90 个板块。
    # **不完整时 `bottom` 不是真正的跌幅榜**（页面按涨幅降序，
    # 只拿到前 50 时 `bottom` 是"涨幅榜的第 46~50 名"，全是上涨板块）。
    # 展示层必须据此如实披露，不得把它标成"跌幅榜"。
    complete = len(rows) >= 80
    result = {
        "top": rows[:top_n],
        "bottom": list(reversed(rows[-top_n:])) if rows else [],
        "total": len(rows),
        "fetched": len(rows),
        "universe": 90,
        "complete": complete,
        # ⚠️ 2026-12-01 新增（v1.47）: 全量收涨/收跌板块数（同花顺全 90 个）。
        # 2026-12-01 实测: 真实 18/90 收涨，而 `top` 只是前 top_n 名切片，
        # 从切片反推会少报 → 战报写"收涨板块 10/90"（事实性错误）。
        "up_boards": sum(1 for r in rows if r["change_pct"] > 0),
        "down_boards": sum(1 for r in rows if r["change_pct"] < 0),
        "source": "ths",
    }
    if err:
        result["error"] = err
    return result


def _industry_base_name(name):
    """去掉东财行业名末尾的层级后缀（Ⅰ/Ⅱ/Ⅲ/Ⅳ），得到板块"基名"。

    ⚠️ 2026-11-09 新增（v1.36）: 东财 m:90+t:2 的 496 个行业板块里，
    **同一板块会按申万层级重复出现**（如 焦炭Ⅱ 与 焦炭Ⅲ 涨跌幅完全相同）。
    全量实测 456 个基名 / 496 条记录 → 39 个基名存在层级重复（38 个 ×2 + 1 个 ×3）。
    """
    return re.sub(r"[ⅠⅡⅢⅣIV]+$", "", str(name or "")).strip()


def dedupe_industry_hierarchy(rows):
    """按基名去重行业板块（保留首次出现的层级）。

    ⚠️ 2026-11-09 实战（v1.36）: 涨幅 Top10 里 **焦炭Ⅲ +5.39%** 和
    **焦炭Ⅱ +5.39%** 是同一板块的两个层级，占掉 2 个席位；燃气Ⅲ/燃气Ⅱ 同理。
    战报会让人误以为"有两个板块领涨"，实际只是同一个板块被计了两次。

    去重后 Top10 变成真正 10 个不同板块（焦炭/卫浴电器/汽车综合服务/煤炭/燃气/
    动力煤/印制电路板/煤炭开采/稀土/视频媒体），跌幅榜同理。
    """
    seen = set()
    out = []
    for r in rows:
        base = _industry_base_name(r.get("name"))
        if base in seen:
            continue
        seen.add(base)
        out.append(r)
    return out


def filter_tiny_industry_boards(rows, min_constituents=3):
    """剔除**成分股过少**的东财行业板块（伪"行业"）。

    ⚠️ 2026-11-20 新增（v1.43）: 东财 m:90+t:2 的 496 个板块里混着大量
    **只有 1~2 只成分股的迷你板块**，它们会挤占涨幅/跌幅榜前列，但**根本不构成
    一个行业**。2026-11-20 实测:
      - 涨幅 #1「其他数字媒体 +15.00%」→ 实际只有 **2 只**成分股
        （301313 凡拓数创 +20.00% / 603466 风语筑 +10.00%）—— 这是**两只票**
        的算术平均，不是行业涨幅；
      - 跌幅 #1「涂料 -8.84%」→ 同样只有 **2 只**成分股。
    全量 456 个基名里 **成分股 <3 的有 23 个、<5 的有 74 个** —— 不做过滤，
    战报会把"两只票的均值"报成"今日最强行业/最弱行业"。

    成分股数由东财 `f104`(上涨家数) + `f105`(下跌家数) 给出（已在
    data_sources.industry_comparison 的 rows 里），**无需额外请求**。

    注意: 只做**展示层**过滤，不改源数据（与 v1.14 ST板块 / v1.36 伪题材
    同族纪律）。被剔除的板块数通过返回值如实披露，不静默丢弃。
    """
    kept, dropped = [], []
    for r in rows or []:
        n = int(r.get("up_count") or 0) + int(r.get("down_count") or 0)
        # 拿不到成分股数（字段缺失）→ 保守保留，避免误杀真实板块
        if n >= min_constituents or n == 0:
            kept.append(r)
        else:
            dropped.append(r)
    return kept, dropped


def _industry_ranking_tx(top_n=10):
    """腾讯行业板块 fallback（**第三级**，v1.46 新增）。

    ⚠️ **2026-11-30 新增（v1.46）**: 东财 push2 全域断连 + 同花顺被 WAF
    按 IP 拦截时，"行业今日全貌"整段丢失。腾讯 `proxy.finance.qq.com`
    的行业排行接口在同花顺被封时仍可用，实测当日 31 个**申万一级**行业
    全部取到（电子 +6.66% / 机械设备 +6.21% / … / 银行 -1.25%），
    与同花顺 90 板块口径**方向一致**（电子链领涨、银行/煤炭垫底）。

    ⚠️ 口径差异必须披露: 腾讯是**申万一级（31 个）**，同花顺是**行业
    （90 个）**，东财是 **496 个（含申万多层级）** —— 三者板块粒度不同，
    榜单条目**不可直接横向对比**。故展示层标注"腾讯行业（申万一级）"。

    返回契约与东财/同花顺一致: {top, bottom, total, fetched, universe,
    complete, source, error}
      - top:    涨幅榜（降序）
      - bottom: 跌幅榜（升序，最差在前）
    """
    rows, err = [], ""
    try:
        import requests as _rq
        url = ("https://proxy.finance.qq.com/cgi/cgi-bin/rank/pt/getRank?"
               "board_type=hy&sort_type=price&direct=down&offset=0&count=100")
        r = _rq.get(url, headers={
            "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/120.0 Safari/537.36"),
            "Referer": "https://gu.qq.com/",
        }, timeout=15)
        r.encoding = "utf-8"
        d = r.json()
        if d.get("code") != 0:
            err = f"腾讯行业接口返回 code={d.get('code')} msg={d.get('msg')}"
        else:
            data = d.get("data") or {}
            universe = int(data.get("total") or 0)
            for x in data.get("rank_list") or []:
                # ⚠️ 字段辨析（2026-11-30 实测）: 腾讯行业条目里
                #   `zdf` = **涨跌幅%**（今日）; `zd` 是另一个量纲（成交额类），
                #   早期误用 `zd` 会拿到 +427.81 这种明显错误的数字。
                try:
                    pct = float(x.get("zdf"))
                except (TypeError, ValueError):
                    continue
                rows.append({"name": x.get("name", ""), "change_pct": pct,
                             "code": x.get("code", ""), "up_count": 0,
                             "down_count": 0})
            if not rows:
                err = "腾讯行业接口未取到有效板块行"
    except Exception as e:
        return {"top": [], "bottom": [], "total": 0, "fetched": 0,
                "universe": 0, "complete": False, "source": "tx",
                "error": f"腾讯行业接口失败: {e}"}

    if not rows:
        return {"top": [], "bottom": [], "total": 0, "fetched": 0,
                "universe": 0, "complete": False, "source": "tx",
                "error": f"腾讯行业接口未取到有效数据: {err or '未知原因'}"}

    rows.sort(key=lambda x: -x["change_pct"])
    universe = max(len(rows), 31)
    return {
        "top": rows[:top_n],
        "bottom": list(reversed(rows[-top_n:])),
        "total": len(rows),
        "fetched": len(rows),
        "universe": universe,
        # ⚠️ 2026-12-01 新增（v1.47）: 全量收涨/收跌板块数（腾讯全 31 个）。
        "up_boards": sum(1 for r in rows if r["change_pct"] > 0),
        "down_boards": sum(1 for r in rows if r["change_pct"] < 0),
        # 腾讯一次返回全部板块 → 天然完整（无分页截断问题）
        "complete": True,
        "source": "tx",
        "error": err,
    }


def get_industry_ranking(top_n=10):
    """东财行业涨跌 — 用 ds.industry_comparison（已内置 fid=f3 排序 + 全量分页）

    ds.industry_comparison 返回 dict: {top, bottom, total, fetched, source}
    契约（2026-10-21 修复后）:
      - top:    涨幅榜，按 change_pct 降序
      - bottom: 跌幅榜，按 change_pct 升序（**最差在前**）
    ⚠️ 旧代码用 `bottom[-top_n:]` 取跌幅榜，在 bottom 已按升序排列后会拿到
    "跌幅榜里最不差的那几条"，反而丢掉真正的跌幅榜 → 榜单标签与内容相反。

    ⚠️ 2026-10-26 新增: 东财 push2 双域断连时降级到同花顺行业板块
    (见 _industry_ranking_ths), 保住"行业今日全貌"章节。

    ⚠️ 2026-11-09 新增（v1.36）: **层级去重**。东财 496 个板块里同一板块按
    申万层级重复出现（焦炭Ⅱ/焦炭Ⅲ 涨跌幅完全相同），Top10 会被同一个板块
    占掉多个席位。这里**多取 6 倍**行再去重切片，保证去重后仍能填满 top_n 条
    （去重最多把 3 条压成 1 条，6 倍冗余足够）。
    """
    # ⚠️ 去重前多取冗余行，否则同一板块的层级重复会让榜单条目不足 top_n。
    fetch_n = max(top_n * 6, 60)
    raw = ds.industry_comparison(top_n=fetch_n)  # ds 已同时给出 top/bottom 各 top_n 条
    if not isinstance(raw, dict):
        raw = {"top": [], "bottom": [], "total": 0, "error": "ds 返回非 dict"}
    top = dedupe_industry_hierarchy(raw.get("top", []) or [])
    bottom = dedupe_industry_hierarchy(raw.get("bottom", []) or [])
    source = raw.get("source", "scripts.data_sources.industry_comparison")
    error = raw.get("error", "")
    # ⚠️ 2026-11-20 新增（v1.43）: 剔除成分股 <3 的迷你"伪行业"板块，
    # 避免把"两只票的算术平均"报成"今日最强/最弱行业"。剔除数如实披露。
    top, top_dropped = filter_tiny_industry_boards(top)
    bottom, bottom_dropped = filter_tiny_industry_boards(bottom)
    tiny_dropped = len(top_dropped) + len(bottom_dropped)

    if not top:
        # 东财不可用 → 同花顺行业板块兜底
        ths = _industry_ranking_ths(top_n)
        if ths.get("top"):
            ths["error"] = error  # 保留东财失败原因用于展示
            return {
                "top": dedupe_industry_hierarchy(ths["top"]),
                "bottom": dedupe_industry_hierarchy(ths["bottom"]),
                "total": ths["total"],
                "returned": ths["fetched"],
                "universe": ths["universe"],
                # ⚠️ 2026-11-30（v1.46）: 透传 `complete` —— 同花顺只取到
                # 部分页时 bottom 不是真跌幅榜，展示层必须如实披露。
                "complete": ths.get("complete", True),
                # ⚠️ 2026-12-01 新增（v1.47）: 全量收涨/收跌板块数透传。
                "up_boards": ths.get("up_boards"),
                "down_boards": ths.get("down_boards"),
                "source": "ths",
                "error": error,
            }
        # ⚠️ 2026-11-30（v1.46）: 同花顺也被 WAF 按 IP 拦截 → 腾讯兜底
        # （申万一级 31 个）。实测同日两源方向一致（电子链领涨、银行垫底）。
        tx = _industry_ranking_tx(top_n)
        if tx.get("top"):
            tx["error"] = (f"{error} | 同花顺: {ths.get('error', '无数据')}")
            return {
                "top": tx["top"],
                "bottom": tx["bottom"],
                "total": tx["total"],
                "returned": tx["fetched"],
                "universe": tx["universe"],
                "complete": True,
                "up_boards": tx.get("up_boards"),
                "down_boards": tx.get("down_boards"),
                "source": "tx",
                "error": tx["error"],
            }
        return {
            "top": [], "bottom": [], "total": 0, "returned": 0, "universe": 0,
            "source": "none",
            "error": (f"{error} | 同花顺行业兜底也失败: {ths.get('error', '无数据')}"
                      f" | 腾讯行业兜底也失败: {tx.get('error', '无数据')}"),
        }

    return {
        "top": top[:top_n],
        "bottom": bottom[:top_n],  # bottom 已是"最差在前"，直接取头部
        "total": raw.get("total", len(top) + len(bottom)),
        "returned": raw.get("fetched", len(top) + len(bottom)),
        "universe": raw.get("universe", raw.get("total", 0)),
        # ⚠️ 2026-12-03 新增（v1.47）: 东财路径也必须透传 `complete`。
        # v1.46 只给**同花顺 fallback** 加了完整性守卫（`complete = len(rows) >= 80`），
        # 东财路径**没有**这道守卫 —— 而东财 `industry_comparison()` 的分页是
        # `except: break`（单页失败即**静默截断**），实测 2026-12-03 只取到
        # **200/496** 个板块（500 个排名里的前 200 = 涨幅靠前的一段）→
        # `bottom` 其实是"**已取到的前 200 名里最差的几条**"，**全是上涨的**
        # （实测 +0.72%~+0.74%）→ 战报输出「跌幅 Bottom5：商用载货车 +0.72% /
        # 其他家居用品 +0.73% / …」，**把上涨板块标成跌幅榜** ——
        # 与 v1.28（东财涨跌榜标签与内容相反）、v1.46（同花顺截断）**同族**，
        # 且当时**只有 200 个板块**在涨幅前段，真正的领跌板块全在没取到的页里。
        # 修复：fetched < universe 时标记 complete=False → 展示层
        # （`_industry_bottom_rows()`）**不得**把它当跌幅榜渲染。
        "complete": (raw.get("fetched", 0) >= (raw.get("universe") or raw.get("total", 0))
                     if (raw.get("universe") or raw.get("total", 0)) else True),
        # ⚠️ 2026-12-01 新增（v1.47）: 全量收涨/收跌板块数透传（东财口径）。
        "up_boards": raw.get("up_boards"),
        "down_boards": raw.get("down_boards"),
        "source": source,
        "error": error,
        "tiny_dropped": tiny_dropped,
    }


def get_daily_dragon_tiger(date_str):
    """东财龙虎榜 — ds.daily_dragon_tiger(trade_date)

    ds.daily_dragon_tiger 返回 {date, total_records, stocks, [note]}
    本函数适配为 {rows, source} 接口约定,以便下游消费方拿到统一格式。

    ⚠️ 2026-11-02 实战（v1.33）: ds 层在拿不到数据时统一返回
    "无数据（非交易日或盘后未更新）" —— 但**今日是交易日**，真实原因是
    东财龙虎榜在**收盘后尚未发布**（通常盘后 17:00 前后才出当日榜）。
    战报若照抄这句话，用户会以为"今天不是交易日"，是**事实性错误**。
    故本层用同花顺强势股数据判定当日是否交易日，据实区分:
      - 非交易日 → "当日非交易日（无龙虎榜）"
      - 交易日但无榜 → "东财龙虎榜当日尚未发布（通常盘后 17:00 前后更新）"
    """
    raw = ds.daily_dragon_tiger(trade_date=date_str)
    if isinstance(raw, dict):
        # 2026-08-31 修复: ds 返回 key 是 "stocks", 转换为 "rows" 兼容下游
        if "rows" in raw:
            return raw
        if "stocks" in raw:
            stocks = raw.get("stocks", [])
            note = raw.get("note", "")
            if not stocks:
                note = _dragon_tiger_absence_note(date_str, note)
            return {
                "rows": stocks,
                "date": raw.get("date", date_str),
                "total_records": raw.get("total_records", 0),
                "source": "scripts.data_sources.daily_dragon_tiger",
                "note": note,
            }
    return {"rows": [], "note": "scripts.data_sources.daily_dragon_tiger 未返回 rows", "date": date_str}


def _dragon_tiger_absence_note(date_str, fallback_note=""):
    """龙虎榜缺失原因 —— 区分"非交易日"与"交易日但尚未发布"。"""
    try:
        is_trading = bool(ths_hot(date_str))
    except Exception:
        is_trading = None
    if is_trading is True:
        return "东财龙虎榜当日尚未发布（通常盘后 17:00 前后更新），已降级同花顺涨停股池"
    if is_trading is False:
        return "当日非交易日（无龙虎榜），已降级同花顺涨停股池"
    return fallback_note or "龙虎榜无数据，已降级同花顺涨停股池"


def _yesterday(date_str):
    return (datetime.strptime(date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")


def previous_nonempty_hot_day(date_str, max_lookback=10):
    """回溯最近一个同花顺有数据的日期，避免空自然日环比被放大。"""
    cursor = datetime.strptime(date_str, "%Y-%m-%d")
    for offset in range(1, max_lookback + 1):
        day = (cursor - timedelta(days=offset)).strftime("%Y-%m-%d")
        rows = ths_hot(day)
        if rows:
            return day, rows
    return None, []


def parse_top10_with_baseline(date_str):
    """向后兼容包装: 只返回 rows。候选池来源回捞逻辑见 resolve_candidate_pool()。"""
    rows, _, _, _ = resolve_candidate_pool(date_str)
    return rows


def parse_top10_content(content):
    """从选股报告正文解析 Top10 section → [(code, name, baseline_pct)]。

    纯函数（不含 IO），供 on-disk / git HEAD 两种来源复用。
    """
    rows = []
    in_section = False
    seen = set()
    for line in content.split("\n"):
        if "重点关注 Top 10" in line or "🏆 重点关注" in line:
            in_section = True
            continue
        # Top10 是 ### 小节；遇到下一个同级/更高级标题必须立即停止。
        if in_section and re.match(r"^#{1,3}\s+", line):
            break
        if in_section and line.startswith("|"):
            if "排名" in line or "代码" in line:
                continue
            parts = [p.strip() for p in line.split("|")]
            # 列顺序: ['', '排名', '股票', '代码', '价格', '涨跌幅', '技术分', '综合评分', '信号', '风险', '趋势', '']
            code, name, pct = None, None, None
            for i, p in enumerate(parts):
                if re.match(r"^\d{6}$", p):
                    code = p
                    if i > 0:
                        name = parts[i - 1].replace("📊", "").strip()
                if code and i > 0 and ("+" in p or "-" in p) and "%" in p:
                    m = re.search(r'([+-]?\d+\.\d+)%', p)
                    if m:
                        pct = float(m.group(1))
                        break
            if code and pct is not None and code not in seen:
                rows.append((code, name or code, pct))
                seen.add(code)
            if len(rows) >= 10:
                break
    return rows


# 深度分析报告里承载"候选池"的二级标题在不同日期叫法不同:
#   候选池 (10-27 / 10-30 / 11-01 / 11-02) | 深度排名 (10-29) | 逐股深度评分 (11-03)
# ⚠️ 2026-11-03 实战: 旧实现只认 "候选池" → 10-29 的"深度排名"、11-03 的
# "逐股深度评分" 整张池表被漏掉, 回捞恒为 0 行。
#   11-03 后果: 08:03 盘前版选股报告**从未被 git 提交**(深度分析 autopilot 的
#   commit 只带 深度分析.md/脚本/data, 不带当日选股报告), 而 09:37 开盘后
#   重跑又覆盖了工作区那份 → 盘前池四源(工作区/HEAD/git 历史/深度分析表)全落空,
#   盘后战报只能输出"三源均无候选池", 11-02 修的"虚假 100% 命中率"虽不复现,
#   但**真实 5 只盘前池被整个丢弃** → 盘后战报缺失盘前池评估。
#   修法: 标题关键词白名单 + 表头**结构语义**双重判定(见下)。
_POOL_SECTION_KEYWORDS = ("候选池", "深度排名", "逐股深度评分")


def _is_pool_table_header(cells):
    """池表表头判定: 必须同时含精确单元格"代码" + 基准日涨跌幅列。

    涨跌幅列以 "涨跌" 结尾 ("10-26 涨跌" / "11-02 涨跌"), 但**排除**
    "涨跌幅" / "实时涨跌%" —— 那是复核表/盘中表的列名, 不是基准日池表。
    """
    if "代码" not in cells:
        return False
    return any(c.endswith("涨跌") for c in cells)


def _parse_top10_from_deep_analysis(date_str):
    """从 {date}-深度分析.md 的候选池表格回捞候选池。

    ⚠️ 2026-10-26 实战: 选股报告的 Top10 section 会被**盘中重跑覆盖**成空
    (09:37 重跑用盘中实时情绪把"停止交易"状态写回同一个文件, 把 08:02 盘前
    版的 10 只候选池清空)。深度分析报告 08:34 生成时读的还是盘前版,
    其候选池表格保留了完整的 10 只 + 基准日涨跌幅 → 作为回捞来源。

    ⚠️ 2026-11-03 实战: 池表所在二级标题按日改名 (候选池/深度排名/逐股深度评分),
    旧实现只认"候选池" → 10-29 起漏解析。现改为:
      1) 二级标题命中 _POOL_SECTION_KEYWORDS 任一关键词;
      2) 本节内**按表头结构语义**定位池表 (精确列"代码" + 以"涨跌"结尾的
         基准日涨跌幅列) —— 不依赖固定表名, 也不误取"昨日复核"表的
         "10-29 收盘 / 实收" 列。
      3) 只解析该表的连续数据行 (表结束即停), 不跨表捞。

    表格形如:
      | 深度排名 | 股票 | 代码 | 10-23 涨跌 | ... |
      | 1 | 🥇**西麦食品** | **002956** | **+4.73%** | ... |
    """
    path = f"{REPORT_DIR}/{date_str}-深度分析.md"
    try:
        with open(path) as f:
            content = f.read()
    except (FileNotFoundError, OSError):
        return []
    lines = content.split("\n")
    start = None
    for i, line in enumerate(lines):
        if line.startswith("##") and any(k in line for k in _POOL_SECTION_KEYWORDS):
            start = i
            break
    if start is None:
        return []

    def _cells_of(line):
        return [c.strip().replace("**", "").replace("🥇", "").replace("🥈", "")
                .replace("🥉", "").replace("🆕", "") for c in line.split("|")]

    # 在本节内按结构语义定位池表表头
    header_idx = None
    for j in range(start + 1, len(lines)):
        line = lines[j]
        if re.match(r"^#{1,3}\s+", line):
            break
        if not line.startswith("|"):
            continue
        if _is_pool_table_header(_cells_of(line)):
            header_idx = j
            break
    if header_idx is None:
        return []

    rows = []
    seen = set()
    for line in lines[header_idx + 1:]:
        if re.match(r"^#{1,3}\s+", line):
            break
        if not line.startswith("|"):
            break  # 表结束
        if set(line.replace("|", "").replace(":", "").strip()) <= {"-"}:
            continue  # 分隔行
        cells = _cells_of(line)
        code = next((c for c in cells if re.match(r"^\d{6}$", c)), None)
        if not code or code in seen:
            continue
        ci = cells.index(code)
        name = cells[ci - 1] if ci > 0 else code
        pct = None
        for c in cells[ci + 1:]:
            m = re.search(r"([+-]?\d+\.\d+)%", c)
            if m:
                pct = float(m.group(1))
                break
        if pct is None:
            continue
        rows.append((code, name or code, pct))
        seen.add(code)
        if len(rows) >= 10:
            break
    return rows


def _git_head_top10(date_str):
    """从 git HEAD 读取 {date}-选股报告.md 并解析 Top10。

    选股报告每天都会被 autopilot 提交, 因此 HEAD 版本通常就是**盘前版**
    (08:02 生成的 Top10), 即使工作区文件已被盘中重跑覆盖。
    """
    import subprocess
    rel = f"reports/{date_str}-选股报告.md"
    repo = os.path.dirname(REPORT_DIR.rstrip("/"))
    try:
        out = subprocess.run(
            ["git", "-C", repo, "show", f"HEAD:{rel}"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return []
    if out.returncode != 0 or not out.stdout.strip():
        return []
    return parse_top10_content(out.stdout)


def detect_baseline_semantics(content, date_str=None):
    """判定选股报告 "涨跌幅" 列的口径。

    返回:
      "prev_close" — 昨收涨跌幅（盘前生成, 市场未开盘）→ **可作延续性 baseline**
      "intraday"   — 当日盘中/盘后实时涨跌幅 → 与当日收盘涨跌自指, **不可作 baseline**
      "unknown"    — 无生成时间且无盘前标记（保守按 prev_close 使用, 但需标注不确定）

    ⚠️ 2026-10-27 实战（v1.30）: 同一份 {date}-选股报告.md 可能存在**两个版本**——
    08:0x 盘前版（"涨跌幅"=昨收）与 09:3x 开盘后重跑版（"涨跌幅"=当日盘中实时）。
    后者若被当作 baseline, Δ 变成"当日盘中 vs 当日收盘"的自指比较,
    会得出完全虚假的命中率/超额结论（实战: 误用得 40% 命中 +1.98pp 超额,
    真实盘前池为 12.5% 命中 -0.74pp 超额）。
    """
    if not content:
        return "unknown"
    m = re.search(r"\*\*生成时间：\*\*\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})", content)
    if m:
        gen_date, hh, mm = m.group(1), int(m.group(2)), int(m.group(3))
        if date_str and gen_date != date_str:
            return "unknown"
        # 09:30 开盘后重跑版 → 当日盘中口径
        if (hh, mm) >= (9, 30):
            return "intraday"
        return "prev_close"
    # 无生成时间: 盘前版带 "涨跌幅"=**昨收涨跌幅** 副标题
    if "昨收涨跌幅" in content:
        return "prev_close"
    return "unknown"


def _git_head_content(date_str):
    """取 git HEAD 的 {date}-选股报告.md 原文（取不到返回 ""）。"""
    import subprocess
    rel = f"reports/{date_str}-选股报告.md"
    repo = os.path.dirname(REPORT_DIR.rstrip("/"))
    try:
        out = subprocess.run(
            ["git", "-C", repo, "show", f"HEAD:{rel}"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return ""
    if out.returncode != 0 or not out.stdout.strip():
        return ""
    return out.stdout


def _git_history_premarket_top10(date_str, max_commits=12):
    """从 git 历史回捞**盘前口径**版本的 Top10。

    返回 (rows, sha, found_prev_close):
      - rows: 解析出的候选池（可能为空 list）
      - sha: 命中的盘前口径版本 commit 短 hash（可能 None）
      - found_prev_close: 历史中**确实存在**盘前口径版本（哪怕其 Top10 表为空）

    ⚠️ 2026-10-27 实战（v1.30）: 工作区**和 git HEAD** 的 {date}-选股报告.md
    都可能已被开盘后重跑覆盖（09:38 开盘后版）, 盘前版只存在于 git 历史里。
    必须按提交顺序（新→旧）回捞第一个 prev_close 口径的版本。

    ⚠️ 2026-10-28 实战（v1.31）: 盘前口径版本**可能存在但 Top10 表为空** ——
    上游冰点守卫短路时**有意**输出 0 推荐（"情绪=冰点/仓位=10%/停止交易"）,
    属**设计行为**而非数据故障。旧实现把"空表"和"版本不存在"混为一谈
    (`if rows:` 才返回), 导致空池被静默跳过、最终回落到开盘后重跑版,
    战报给出虚假的"命中率 7/7 = 100%"。故新增 found_prev_close 标志。
    """
    import subprocess
    rel = f"reports/{date_str}-选股报告.md"
    repo = os.path.dirname(REPORT_DIR.rstrip("/"))
    try:
        out = subprocess.run(
            ["git", "-C", repo, "log", "--format=%H", "--", rel],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return [], None, False
    if out.returncode != 0 or not out.stdout.strip():
        return [], None, False
    found_sha = None
    for sha in out.stdout.split()[:max_commits]:
        try:
            show = subprocess.run(
                ["git", "-C", repo, "show", f"{sha}:{rel}"],
                capture_output=True, text=True, timeout=20,
            )
        except Exception:
            continue
        if show.returncode != 0 or not show.stdout.strip():
            continue
        content = show.stdout
        if detect_baseline_semantics(content, date_str) != "prev_close":
            continue
        if found_sha is None:
            found_sha = sha[:7]
        rows = parse_top10_content(content)
        if rows:
            return rows, sha[:7], True
    # 盘前口径版本存在但 Top10 为空 → found_prev_close=True, rows=[]
    return [], found_sha, found_sha is not None


def _git_head_top10_with_semantics(date_str):
    """git HEAD 版选股报告 Top10 + 口径判定。HEAD 缺失/解析空 → ([], "unknown")。"""
    import subprocess
    rel = f"reports/{date_str}-选股报告.md"
    repo = os.path.dirname(REPORT_DIR.rstrip("/"))
    try:
        out = subprocess.run(
            ["git", "-C", repo, "show", f"HEAD:{rel}"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return [], "unknown"
    if out.returncode != 0 or not out.stdout.strip():
        return [], "unknown"
    content = out.stdout
    sem = detect_baseline_semantics(content, date_str)
    return parse_top10_content(content), sem


def resolve_candidate_pool(date_str):
    """解析候选池, 返回 (rows, source_label, note, semantics)。

    来源优先级（全部要求 **昨收口径**, 否则 baseline 与当日收盘自指）:
      0. 工作区 {date}-选股报告-盘前版.md（**盘前版留档**, v1.41 新增）
      1. 工作区 {date}-选股报告.md（若为盘前口径）
      2. git HEAD 的同名文件（若为盘前口径）
      3. git 历史中最新的盘前口径版本（HEAD 已被开盘后重跑覆盖时）
      4. {date}-深度分析.md 的"二、候选池"表格（列名即基准日涨跌）
    兜底: 任意版本 + 明确的口径警示

    ⚠️ 2026-11-17 实战（v1.41）: 盘前版报告此前**从未留档**，被 09:37/09:48
    的开盘后重跑**原地覆盖**（同一文件名）→ 工作区与 git HEAD 都是开盘后
    重跑版 → 四源回捞全落空 → 只能回落到"口径未确认"兜底 → baseline 变成
    **当日盘中实时涨幅**（与当日收盘自指）→ 命中率/超额/延续性 Δ 全部失真
    （2026-11-17 实测兜底算出的命中率为 5/7=71.4%、超额 +2.71pp，
    而真实昨收口径下是 5/7=71.4%、baseline 均值 -0.35%，
    **命中集合完全不同** —— 002889 东方嘉盛昨收 -4.55%（当日 +9.98% 涨停）
    在真实口径下是"低吸反转"而非"延续"，归因结论也随之改变）。
    修复: 上游 generate_report.py 在覆盖前把盘前版另存为
    `{date}-选股报告-盘前版.md`，本函数把它作为**最高优先级**回捞源。

    ⚠️ 2026-10-26 实战: 工作区文件 09:39 被重跑覆盖成 Top10 空表
    (情绪 25 冰点/停止交易), 直接读会把**真实存在并已同步东财**的
    10 只候选池误判为"上游报告缺失"。三源回捞后命中率评估恢复正常。

    ⚠️ 2026-10-27 实战（v1.30）: 工作区被 09:38 **开盘后重跑**覆盖成
    另一只 5 只池, 且 "涨跌幅" 列已变成**当日盘中实时涨跌**。若直接当
    baseline 用, Δ = 当日收盘涨跌 − 当日 09:38 盘中涨跌 = 自指比较,
    会得出"40% 命中 / +1.98pp 超额"的虚假结论; 真实盘前池（8 只, 已同步
    东财 20261027ZZ）为 **12.5% 命中 / −0.74pp 超额**（vs 上证）。
    故新增 git 历史盘前版回捞 + 口径判定。

    ⚠️ 2026-10-28 实战（v1.31）: **盘前口径版本存在但 Top10 表为空** ——
    上游冰点守卫短路（情绪 20 冰点 / 仓位 10% / "停止交易"）时**有意**
    输出 0 推荐，属**设计行为**而非数据故障。
    旧实现（v1.30）把"盘前版空表"与"盘前版不存在"混为一谈:
      `rows, sha = _git_history_premarket_top10(...)` 只在 `if rows:` 时返回,
    空表版本被**静默跳过** → 继续回落到深度分析(空) → 最后落到工作区
    **开盘后重跑版**的 7 只池, 并标注成"盘前口径"。
    后果: 战报输出虚假的 **"命中率 7/7 = 100.0% / vs 上证超额 +4.29pp"**
    （实测该 7 只的实际命中率 5/7=71.4%, 且该池是开盘后选出来的,
    用盘中涨跌当 baseline 与收盘自指 → Δ 完全失效）。
    修复: 新增 found_prev_close 标志, 盘前版存在但空表时**明确返回空池**
    并标注"上游冰点守卫短路, 0 推荐属设计行为", 绝不回落到开盘后重跑版。
    """
    notes = []

    # 0) 盘前版留档（v1.41 新增，最高优先级）
    #    上游 generate_report.py 在被开盘后重跑覆盖前把盘前口径版本另存为
    #    `{date}-选股报告-盘前版.md` —— 该文件**永远**是昨收口径。
    try:
        with open(f"{REPORT_DIR}/{date_str}-选股报告-盘前版.md") as f:
            content = f.read()
        rows = parse_top10_content(content)
        sem = detect_baseline_semantics(content, date_str)
        if rows and sem == "prev_close":
            return rows, "选股报告(盘前版留档·昨收口径)", "", sem
    except FileNotFoundError:
        pass

    # 1) 工作区
    try:
        with open(f"{REPORT_DIR}/{date_str}-选股报告.md") as f:
            content = f.read()
        rows = parse_top10_content(content)
        sem = detect_baseline_semantics(content, date_str)
        if rows and sem == "prev_close":
            return rows, "选股报告(工作区·盘前口径)", "", sem
        if rows and sem == "intraday":
            notes.append(
                "⚠️ 工作区选股报告为**开盘后重跑版**（'涨跌幅'列为当日盘中实时口径，"
                "与当日收盘自指，不能作延续性 baseline），已回捞盘前口径候选池。"
            )
        elif rows and sem == "unknown":
            # ⚠️ v1.31: 口径未确认 ≠ 盘前口径。旧代码用 `sem != "intraday"` 判定，
            # 导致 unknown 口径（无生成时间、无盘前标记）被直接标注成"盘前口径"。
            # 未确认口径必须继续往下走，优先用 git HEAD/历史的**已确认**盘前版；
            # 只有全部源都不可用时才由末尾兜底返回，并标注"口径未确认"。
            notes.append(
                "⚠️ 工作区选股报告口径未确认（无生成时间/盘前标记），"
                "已继续回捞已确认的盘前口径版本。"
            )
    except FileNotFoundError:
        pass

    # 2) git HEAD（**必须是**盘前口径）
    #    ⚠️ v1.31: 旧代码只看 `if rows:` 就返回，但 HEAD 可能同样是开盘后重跑版
    #    （当日只提交过一次 intraday 版），返回后被标注成"git HEAD·盘前口径"
    #    而实际口径是 intraday —— 战报出现"来源=盘前口径，口径=intraday"的
    #    自相矛盾标注，且 baseline 与收盘自指。必须按口径过滤。
    rows, sem = _git_head_top10_with_semantics(date_str)
    if rows and sem == "prev_close":
        return rows, "选股报告(git HEAD·盘前口径)", "".join(notes), sem
    if rows and sem == "intraday":
        notes.append(
            "⚠️ git HEAD 版选股报告亦为**开盘后重跑版**（盘中实时口径），"
            "已继续回捞已确认的盘前口径版本。"
        )

    # 3) git 历史中最新盘前口径版本
    #    ⚠️ v1.31: rows 可能为空但 found_prev_close=True —— 盘前版**存在**，
    #    只是上游冰点守卫有意输出 0 推荐。此时**必须返回空池**，
    #    不得继续回落到开盘后重跑版（那会产出虚假命中率）。
    rows, sha, found_prev_close = _git_history_premarket_top10(date_str)
    if rows:
        notes.append(
            f"已回捞 git 历史盘前口径候选池（commit {sha}）"
        )
        return rows, f"选股报告(git 历史盘前版·{sha})", "".join(notes), "prev_close"
    if found_prev_close:
        notes.append(
            f"⚠️ 上游盘前版选股报告（git commit {sha}）**Top10 为空** —— "
            f"冰点守卫短路（情绪冰点/仓位 10%/停止交易）时**有意**输出 0 推荐，"
            f"属**设计行为**而非数据故障。今日盘前无候选池，"
            f"故**不做候选池命中率评估**（已跳过 09:37 开盘后重跑版，"
            f"其涨跌幅为盘中实时口径、与收盘自指，评估无效）"
        )
        return [], f"选股报告(git 历史盘前版·{sha}·Top10 空表)", "".join(notes), "prev_close"

    # 4) 深度分析报告候选池表（列名即基准日涨跌，天然昨收口径）
    rows = _parse_top10_from_deep_analysis(date_str)
    if rows:
        notes.append("已从深度分析报告的候选池表格回捞")
        return rows, "深度分析报告候选池表", "".join(notes), "prev_close"

    # 4.6) ⚠️ 2026-11-05 实战（v1.35 新增·第 5 真源）: 深度分析 JSON 机器快照
    #      （data/deep_analysis_YYYYMMDD.json, session=pre_market）。当日盘前版
    #      选股报告从未被 git 提交且工作区被 09:37 重跑覆盖、深度分析.md 的
    #      池表也被重跑清空/文件消失时，v1.31/v1.33 的四源全落空 → 兜底把
    #      重跑版当"盘前池"，输出虚假 100% 命中率（本会话实测 9/9=100%/
    #      +6.34pp，真实盘前池 9/10=90%/+1.21pp）。JSON 快照的 chg_pct 经
    #      腾讯 K 线逐股核对 == base_date 收盘涨跌幅（天然 prev_close 口径）。
    #      ⚠️ 顺序纪律: 排在 git 历史盘前版/深度分析.md 之后 —— 有文本报告
    #      优先用文本报告；JSON 是最后的"真值兜底"，仍优先于"口径未确认"的重跑版。
    try:
        json_rows, json_meta = _deep_analysis_json_top10(date_str)
    except Exception:
        json_rows, json_meta = [], None
    if json_rows and json_meta:
        notes.append(
            f"已从深度分析 JSON 快照回捞盘前候选池（session=pre_market, "
            f"base_date={json_meta['base_date']}，chg_pct=基准日收盘涨跌幅·昨收口径）"
        )
        return (json_rows, f"深度分析JSON快照盘前池(base {json_meta['base_date']})",
                "".join(notes), "prev_close")
    if json_meta and json_meta.get("empty"):
        notes.append(json_meta["evidence"])
        return [], f"深度分析JSON快照确认空池（{date_str}）", "".join(notes), "prev_close"

    # 4.5) ⚠️ 2026-11-02 实战（v1.33 新增）: 深度分析报告是**盘前候选池是否为空
    #      （冰点守卫·设计行为）**的单一真源。当日 08:03 盘前版选股报告**从未
    #      被 git 提交**（只有 09:38 开盘后重跑版入库），于是 v1.31 的三源回捞
    #      全部落空:
    #        1) 工作区 = 09:38 重跑版（intraday 口径）→ 口径不符，拒绝
    #        2) git HEAD = 同一份 09:38 重跑版（intraday 口径）→ 口径不符，拒绝
    #        3) git 历史 = 只有 intraday 那一次提交 → found_prev_close=False
    #        4) 深度分析候选池**表** = 空表（只有文字说明，无表格行）→ 解析 0 行
    #      结果回落到兜底分支，把 09:38 的 6 只当"盘前池"评估 → 战报输出
    #      **虚假的「命中率 6/6 = 100.0% / vs 上证超额 +4.08pp」**。
    #      而 08:34 提交的深度分析报告明确记载: 盘前 Top10 空表 + 冰点守卫短路，
    #      候选池 0 只（**设计行为，非故障**）。
    #      故新增第 4 个真源: 深度分析报告（盘前时段生成并入库）里的空池声明。
    #      ⚠️ 顺序纪律: 本检查**排在 git 历史盘前版(有行)之后** —— 真实
    #      prev_close 数据优先于空池声明，两者冲突时以有行的盘前版为准。
    empty_flag, empty_evidence = detect_empty_premarket_pool_from_deep_analysis(date_str)
    if empty_flag:
        notes.append(empty_evidence)
        return [], f"深度分析报告确认空池（{date_str}·冰点守卫）", "".join(notes), "prev_close"

    # 兜底: 工作区任意版本（口径异常时显式警示）
    # ⚠️ 2026-11-17 实战（v1.41）: 兜底拿到的若是**开盘后重跑版**，它的
    # "涨跌幅"列是当日盘中实时涨幅 → 与当日收盘自指。这里用**腾讯日K**
    # 逐股重建**昨收口径 baseline**（基准日收盘涨跌幅），让命中率/超额/
    # 延续性 Δ 恢复可比口径，而不是拿自指值糊弄过去。
    try:
        with open(f"{REPORT_DIR}/{date_str}-选股报告.md") as f:
            content = f.read()
        rows = parse_top10_content(content)
        if rows:
            sem_fallback = detect_baseline_semantics(content, date_str)
            rebuilt = {}
            if sem_fallback != "prev_close":
                rebuilt = rebuild_prev_close_baselines([c for c, _, _ in rows], date_str)
            if rebuilt and len(rebuilt) >= max(1, len(rows) // 2):
                rows = [(c, n, rebuilt.get(c, b)) for c, n, b in rows]
                notes.append(
                    f"⚠️ 未回捞到盘前口径版本（工作区为{'开盘后重跑版' if sem_fallback == 'intraday' else '口径未确认'}），"
                    f"已用**腾讯日K重建昨收口径 baseline**（{len(rebuilt)}/{len(rows)} 只，基准日=前一交易日收盘涨跌幅）"
                )
                return (rows, f"选股报告(工作区·日K重建昨收baseline)",
                        "".join(notes), "prev_close")
            notes.append("⚠️ 未能回捞到盘前口径版本，'涨跌幅'列口径未确认")
            return rows, "选股报告(工作区·口径未确认)", "".join(notes), "unknown"
    except FileNotFoundError:
        pass

    return [], "无", "⚠️ 三源均无候选池（选股报告/深度分析报告）", "unknown"


def _deep_analysis_json_top10(date_str):
    """从 data/deep_analysis_YYYYMMDD.json 机器快照回捞盘前候选池（第 5 真源）。

    ⚠️ 2026-11-05 实战（v1.35 新增）: 深度分析 autopilot 每天把盘前池快照写进
    data/deep_analysis_YYYYMMDD.json（session="pre_market"、base_date=前一交易日、
    results[].chg_pct=基准日涨跌、results[].price=基准日收盘价）。当日盘前版
    选股报告**从未被 git 提交**且工作区被 09:37 开盘后重跑覆盖时
    （v1.33 的"从未入库"变体），四源回捞全落空 → 兜底把盘中重跑版当
    "盘前池"评估，输出虚假命中率（本会话实测：9/9=100% / +6.34pp 超额，
    而真实盘前池 9/10=90% / +1.21pp）。

    快照语义（已用腾讯 K 线逐股核对）:
      chg_pct == base_date 当日收盘涨跌幅（昨收口径），price == base_date 收盘价
      → 天然 prev_close baseline，与选股报告的"涨跌幅"列同语义。

    返回 (rows, meta):
      rows: [(code6, name, baseline_pct)]（可空）
      meta: None = 快照不可用/非盘前快照（调用方继续走后续来源）;
            dict = 快照存在且为盘前快照（rows 空时 meta["empty"]/meta["evidence"]
            描述空池原因，供空池判定使用）。

    ⚠️ 防自指纪律:
      - 只认 session == "pre_market" 的快照（盘后/尾盘变体文件名 deep_analysis_pm_*
        没有 session/base_date 字段，天然被排除）;
      - 只认 base_date < date_str 的快照（base_date 即当日 → baseline 与收盘自指）;
      - 历史 JSON（2026-10 及更早）没有 session/base_date 字段 → 排除，行为不变。
    """
    import json as _json
    data_dir = os.path.join(os.path.dirname(REPORT_DIR.rstrip("/")), "data")
    path = os.path.join(data_dir, f"deep_analysis_{date_str.replace('-', '')}.json")
    if not os.path.exists(path):
        return [], None
    try:
        with open(path) as f:
            jd = _json.load(f)
    except (OSError, ValueError):
        return [], None
    if not isinstance(jd, dict):
        return [], None
    if jd.get("session") != "pre_market":
        return [], None
    base_date = jd.get("base_date")
    if not base_date or str(base_date) >= date_str:
        # base_date 缺失或 ≥ 当日 → 口径无法确认，宁可不用
        return [], None
    results = jd.get("results") or []
    rows, seen = [], set()
    for r in results:
        code = str((r or {}).get("code") or "")
        if not re.match(r"^\d{6}$", code) or code in seen:
            continue
        pct = (r or {}).get("chg_pct")
        if pct is None:
            continue
        rows.append((code, (r or {}).get("name") or code, float(pct)))
        seen.add(code)
        if len(rows) >= 10:
            break
    meta = {"session": "pre_market", "base_date": str(base_date),
            "guard_ice": bool(jd.get("guard_ice")), "pool_size": jd.get("pool_size")}
    if rows:
        return rows, meta
    # 盘前快照存在但 results 为空 → 结合 guard_ice 给出空池证据
    reason = "冰点守卫短路（设计行为）" if meta["guard_ice"] else "上游无推荐"
    meta["empty"] = True
    meta["evidence"] = (
        f"⚠️ 深度分析 JSON 快照（session=pre_market, base_date={base_date}）确认 "
        f"{date_str} 盘前候选池为空（{reason}）—— 机器快照是盘前池真值，"
        f"绝不回落到开盘后重跑版"
    )
    return [], meta


def detect_empty_premarket_pool_from_deep_analysis(date_str):
    """深度分析报告是**盘前候选池是否为空（冰点守卫·设计行为）**的单一真源。

    返回 (is_empty: bool, evidence: str)。

    ⚠️ 2026-11-02 实战（v1.33 新增）: 当日 08:03 盘前版选股报告**从未被 git
    提交** —— 只有 09:38 开盘后重跑版入库（git log 只有 1 条 commit）。于是
    v1.31 的三源回捞全部落空:
      1) 工作区 = 09:38 重跑版（'涨跌幅'为当日盘中实时口径）→ 口径不符，拒绝
      2) git HEAD = 同一份 09:38 重跑版（盘中口径）→ 口径不符，拒绝
      3) git 历史 = 只有 intraday 那一次提交 → found_prev_close=False
      4) 深度分析"候选池"**表格** = 空表（只有文字说明，无表格行）→ 解析 0 行
    结果回落到兜底分支，把 09:38 的 6 只当"盘前池"评估 → 战报输出**虚假的**
    「命中率 6/6 = 100.0% / vs 上证超额 +4.08pp」。而 08:34 提交的深度分析
    报告明确记载: 盘前 Top10 空表 + 冰点守卫短路，候选池 0 只（**设计行为，
    非故障**）—— 这才是当日盘前池的真值。

    深度分析报告（08:3x 生成、盘前时段入库）记录了三项可判定信号：
      - "候选池 | **空 (0 只)**"                → 池确实为空
      - "采用报告 Top10 表 | ⛔ **0 只 (空表)**" → 盘前报告 Top10 是空表
      - 标题 "## 二、候选池: 0 只"             → 池为空的独立声明
    任一命中即判定为空池。

    ⚠️ 必须与"有池"的日子区分: 10-29 深度分析写的是
    "| 候选池 | **4 只** — 晶华新材 603683 / ...", 标题为
    "## 二、市场环境与守卫"（无"候选池: 0 只"）→ 不应被判为空。
    """
    path = f"{REPORT_DIR}/{date_str}-深度分析.md"
    try:
        with open(path) as f:
            content = f.read()
    except (FileNotFoundError, OSError):
        return False, ""

    # 信号 1: 表格行 "| 候选池 | **空 (0 只)** ..."（要求出现"空"或"0 只"）
    m_pool = re.search(r"\|\s*候选池\s*\|([^\n]*)", content)
    if not m_pool:
        return False, ""
    pool_cell = m_pool.group(1)
    if not re.search(r"空\s*\(0\s*只\)|0\s*只", pool_cell):
        # 有池的日子（如 10-29 "| 候选池 | **4 只** — ..."）→ 不是空池
        return False, ""

    # 信号 2: "采用报告 Top10 表 | ⛔ **0 只 (空表)**"
    m_top10 = re.search(r"\|\s*采用报告\s*Top10\s*表\s*\|([^\n]*)", content)
    top10_cell = m_top10.group(1) if m_top10 else ""
    empty_top10 = bool(re.search(r"0\s*只\s*\(空表\)|空表", top10_cell))

    # 信号 3: 二级标题 "## 二、候选池: 0 只 ..."（独立声明）
    m_head = re.search(r"^##+\s*二、候选池[:：]\s*0\s*只", content, re.M)
    empty_heading = bool(m_head)

    if not (empty_top10 or empty_heading):
        return False, ""

    # 证据文本: 说明这是"冰点守卫·设计行为"而非数据故障
    ice = bool(re.search(r"冰点守卫|is_ice_point", content))
    reason = "冰点守卫短路" if ice else "上游无推荐"
    evidence = (
        f"⚠️ 深度分析报告（盘前时段生成）确认 {date_str} 盘前候选池为空"
        f"（{reason}，**设计行为而非数据故障**）—— "
        f"「采用报告 Top10 表 = 0 只(空表)」+「候选池 = 空 (0 只)」双重声明。"
        f"当日 08:03 盘前版选股报告**未入库 git**（只有 09:38 开盘后重跑版入库，"
        f"其'涨跌幅'为当日盘中实时口径、与当日收盘自指，不能作延续性 baseline），"
        f"故**不做候选池命中率评估**（已跳过开盘后重跑版，避免虚假命中率）"
    )
    return True, evidence


def _trading_days_between(start_date, end_date):
    """返回 (start_date, end_date] 之间的**交易日**数量（含 end，不含 start）。

    ⚠️ 2026-11-16 新增（v1.41）: 战报把 2026-11-12 的池子说成"**上一交易日**
    盘前池"，但 11-13 是交易日（只是当天盘前池因冰点守卫为空）——
    11-12 → 11-16 实际跨 **2** 个交易日，措辞把 T+2 说成 T+1，
    读者会误以为"昨天选的票今天表现如何"，实际是"上周五之前选的票，
    跨了两个交易日"。
    """
    try:
        from generate_report import is_trading_day as _itd
    except Exception:
        return None
    try:
        cur = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
    except Exception:
        return None
    n = 0
    while cur < end:
        cur += timedelta(days=1)
        ok, _ = _itd(cur.strftime("%Y-%m-%d"))
        if ok:
            n += 1
    return n


def resolve_previous_pool(date_str, max_lookback=6):
    """回捞**上一个有非空盘前池**的交易日（昨收口径），用于 T+1 闭环复核。

    ⚠️ 2026-10-28 新增（v1.31）: 当日盘前池为空（冰点守卫短路）时，
    "候选池命中率"整段退化成 N/A，战报就**失去了与盘前情报的闭环** ——
    而闭环正是本 skill 的核心目的（"与盘前情报联动形成闭环"）。
    此时唯一有意义的评估对象是**上一交易日的盘前池在今日收盘的表现**
    （T+1 真实收益），它直接回答"选股策略昨天选的东西今天表现如何"。

    ⚠️ 2026-11-16 修订（v1.41）: 返回值新增 `skipped`（被跳过的交易日及原因），
    因为"上一个有非空池的交易日"**不一定**是"上一交易日" —— 2026-11-13 是
    交易日但盘前池因冰点守卫为空，于是回捞到 11-12（跨 2 个交易日）。战报
    必须据实标注池子归属日与跨度，不能笼统写"上一交易日"。

    返回 (rows, prev_date, source_label, skipped)：
      - rows: [(code, name, baseline_pct)]，baseline = 该日报告里的昨收涨跌
      - prev_date: 该池的报告日期（找不到返回 None）
      - source_label: 来源说明
      - skipped: [(date, reason)]，被跳过但**是交易日**的日子（空池/口径不符）

    ⚠️ 口径纪律: 只接受**已确认的昨收口径**版本（prev_close），
    否则 baseline 与收盘自指，T+1 收益完全失真。
    """
    cursor = datetime.strptime(date_str, "%Y-%m-%d")
    skipped = []
    for offset in range(1, max_lookback + 1):
        day = (cursor - timedelta(days=offset)).strftime("%Y-%m-%d")
        # 先看该日是否真的是有行情的交易日（同花顺强势股非空）
        if not ths_hot(day):
            continue
        try:
            rows, source, _note, sem = resolve_candidate_pool(day)
        except Exception:
            continue
        if rows and sem == "prev_close":
            return rows, day, source, skipped
        # 是交易日但拿不到可用池 —— 记下原因，供战报据实标注
        if not rows:
            skipped.append((day, "盘前池为空（冰点守卫短路）"))
        else:
            skipped.append((day, f"口径未确认（{sem}）"))
    return [], None, "无", skipped


def evaluate_t1_pool(prev_rows, prev_date, indices, skipped=None, date_str=None):
    """用**今日收盘价**评估上一交易日盘前池的 T+1 表现。

    返回 dict: {rows, hits, n, avg, alpha_sh, avg_baseline, deltas, best, worst}
      - rows: [(code, name, baseline, today_pct, delta)]，delta = 今日涨跌 - baseline
      - alpha_sh: 池内均值 - 今日上证涨跌（真实超额，非自指）
      - gap_days: 池归属日 → 今日之间的**交易日**跨度（v1.41）
      - skipped: 期间被跳过的交易日（空池/口径不符，v1.41）
    """
    if not prev_rows:
        return {}
    codes = [c for c, _, _ in prev_rows]
    q = tencent_quote([f"{_code_prefix(c)}{c}" for c in codes])
    rows = []
    for code, name, baseline in prev_rows:
        key = f"{_code_prefix(code)}{code}"
        entry = q.get(key) or q.get(code) or {}
        pct = entry.get("change_pct")
        if pct is None:
            continue
        rows.append((code, name, baseline, pct, pct - baseline))
    if not rows:
        return {}
    hits = [r for r in rows if r[3] > 0]
    avg = sum(r[3] for r in rows) / len(rows)
    sh_pct = indices.get("sh000001", {}).get("change_pct", 0)
    sorted_rows = sorted(rows, key=lambda x: x[4], reverse=True)
    # ⚠️ 2026-11-16（v1.41）: 池归属日到今日的交易日跨度 —— 决定战报该写
    # "T+1" 还是 "T+N"，以及是否要说明"中间那个交易日盘前池为空"。
    _gap = None
    _today = date_str or datetime.now().strftime("%Y-%m-%d")
    if prev_date:
        _gap = _trading_days_between(prev_date, _today)
    return {
        "rows": rows,
        "hits": len(hits),
        "n": len(rows),
        "hit_rate": len(hits) / len(rows) * 100,
        "avg": avg,
        "alpha_sh": avg - sh_pct,
        "avg_baseline": sum(r[2] for r in rows) / len(rows),
        "neg_continuation": sum(1 for r in rows if r[4] < 0),
        "best": sorted_rows[0],
        "worst": sorted_rows[-1],
        "prev_date": prev_date,
        "gap_days": _gap,
        "skipped": list(skipped or []),
    }


def pool_theme_overlap(pool_codes, themes):
    """测算候选池与当日主线题材的**概念级重合度**。

    ⚠️ 2026-11-10 新增（v1.37）: **不能用"候选池有没有进入同花顺涨停池"
    来推断题材是否错配**。

    同花顺 `getharden` 是**涨停股池**（当日强势/涨停标的），它只能证明
    "这只票今天涨停了"，**不能证明"这只票不属于某个题材"**。二者在
    大盘股普涨日会系统性背离：题材对、但票没涨停 → 涨停池重合度 0，
    而真实题材重合度可能很高。

    2026-11-10 实战: 候选池 8 只中 **6 只持有当日 #1 题材（人形机器人）
    与 #3 题材（商业航天）**（拓普集团=机器人执行器 / 中国卫星=小卫星总装），
    涨停池重合度却是 0/8 → 旧口径输出**事实错误**的归因
    "题材完全错配 —— 所选标的未参与当日主线"，而实际候选池整体跑赢大盘
    +3.05pp、7/8 命中。

    本函数改用东财 F10 核心概念（`ds.em_core_concepts`）做**概念级**匹配：
    候选池个股的概念板块 ∩ 当日 Top 题材 → 真实主线重合度。

    返回 (overlap_count, detail)：
      overlap_count: 命中当日主线的候选池只数
      detail:        [{code, name, themes:[...]}, ...]
    """
    if not pool_codes or not themes:
        return 0, []
    try:
        from data_sources import em_core_concepts as _ecc
    except Exception:
        return 0, []
    theme_list = [t for t in themes if t]
    detail = []
    for code in pool_codes:
        try:
            boards = _ecc(code) or []
        except Exception:
            boards = []
        if not boards:
            continue
        hits = [t for t in theme_list
                if any(t in b or b in t for b in boards)]
        if hits:
            detail.append({"code": code, "themes": hits})
    return len(detail), detail


def resolve_theme_label(reason, final_priority):
    """从同花顺 reason 解析题材标签。

    规则:
      1. 命中 final_priority（当日热度 Top5 + 硬编码 20 项）→ 用该 priority 词；
         但若标的自身标签里有更具体的包含该词的标签，取**最长的那个**
         （reason="人形机器人" + priority 含"机器人" → 显示"人形机器人"，
          不显示"机器人"，避免丢掉"人形机器人当日 ↓5"这类信息）。
      2. 未命中 priority → 取 reason 首个非 ST 标签（保证新题材 20cm 涨停能入榜）。
      3. 无任何标签 → None（调用方跳过该股）。
    """
    tags = [t.strip() for t in str(reason or "").split("+")
            if t.strip() and t.strip() != "ST板块" and not is_pseudo_theme(t)]
    # ⚠️ 2026-11-09 修订（v1.36）: priority 列表本身也要过滤。
    # 旧实现用 `theme in str(reason)` 匹配**原始** reason 字符串，
    # 所以 priority 里若混进伪题材（dynamic_top 场景），仍会被选中。
    # 现在生产链路上 dynamic_top 已过滤，但让本函数**自洽**更安全。
    priority = [t for t in (final_priority or [])
                if t != "ST板块" and not is_pseudo_theme(t)]
    matched = next((theme for theme in priority if theme in str(reason or "")), None)
    if matched:
        cands = [t for t in tags if matched in t]
        if cands:
            return max(cands, key=len)
        return matched
    return tags[0] if tags else None


def _gap_source_warning(gap_source, date_str):
    """时点差数据源的可靠性提示 —— **按文件自身口径判定**，不按文件名一刀切。

    ⚠️ 2026-11-02 实战（v1.33 新增）: 旧代码只要数据源文件名是
    「尾盘选股.md」就无条件挂上"历史已连续确认失真"警示。但**失真不是文件名
    属性，而是文件内容属性**：
      - 失真案例（2026-06-16/23、07-02、07-13）: 该文件写的是**早盘/更早
        快照**的指数值（如 07-02 写上证 +1.18% 而 15:00 收盘实为 -2.03%），
        与目标交易日不匹配。
      - 2026-11-02: 该文件生成时间 14:46:55，指数值为 **14:46 真实盘中快照**
        （上证 +0.89% vs 收盘 +1.08%，Δ 仅 0.19pp），**完全可信**。
    继续无条件挂警示会**误伤可信数据源**，让用户对正确的时点差也产生怀疑。

    判定方法（读文件自身"生成时间"）:
      - 生成日期 == 目标交易日 且 生成时间在 14:00-15:00 之间 → 可信盘中快照，
        不加警示，只标注生成时刻。
      - 否则（生成日期不符 / 时间不在尾盘窗口 / 读不到生成时间）→ 保留原警示。
    """
    if not gap_source:
        return ""
    src_name = (gap_source or "").rsplit("/", 1)[-1]
    # ⚠️ 2026-11-19 实战（v1.42）: **可信度提示必须指名实际文件**，不能写死
    # "（尾盘选股.md）"。2026-11-19 实战: 实际数据源是
    # `reports/2026-11-19/盘中/2026-11-19_1445_尾盘分析.md`（**首选源**），
    # 但旧代码的"无生成时间字段"分支写死了 "（尾盘选股.md）…历史已连续确认失真，
    # 优先级应低于盘中报告，此处为兜底" → 战报同一行里既说数据源是盘中报告，
    # 又说该源是"优先级应低于盘中报告的失真兜底"，**自相矛盾**且完全说反了。
    is_intraday = ("/盘中/" in gap_source) or ("盘中" in src_name)
    try:
        with open(gap_source) as f:
            content = f.read()
    except (FileNotFoundError, OSError):
        return "⚠️ 该源生成时间不可读，可能为陈旧快照；"
    gen_date = hh = mm = None
    # 格式①（尾盘选股.md 等）: "> **生成时间：** 2026-11-19 14:45:39"
    m = re.search(r"\*\*生成时间：\*\*\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})", content)
    if m:
        gen_date, hh, mm = m.group(1), int(m.group(2)), int(m.group(3))
    else:
        # 格式②（盘中子Agent 报告）: "> 📊 盘中子Agent | 生成时间: 14:45:01"
        # ⚠️ 该格式**没有日期**，只有时间 —— 旧正则要求"日期+时间"，因此盘中报告
        # 永远匹配不上 → 被误判成"无生成时间字段"的失真文件。
        m2 = re.search(r"生成时间[:：]\s*(\d{1,2}):(\d{2})(?::\d{2})?", content)
        if m2:
            hh, mm = int(m2.group(1)), int(m2.group(2))
            md = (re.search(r"(\d{4}-\d{2}-\d{2})", content)
                  or re.search(r"(\d{4}-\d{2}-\d{2})", gap_source))
            gen_date = md.group(1) if md else date_str
    if gen_date is None:
        if is_intraday:
            return (f"⚠️ 该源（{src_name}）为盘中报告但未找到可解析的生成时间字段，"
                    "无法确认其快照时点，谨慎参考；")
        # 2026-06-16/23、07-02、07-13 这批失真文件**根本没有**生成时间字段
        return (f"⚠️ 该源（{src_name}）无生成时间字段，历史已连续确认失真，"
                "优先级应低于盘中报告，此处为兜底；")
    if gen_date == date_str and (14, 0) <= (hh, mm) <= (15, 5):
        return f"（{gen_date} {hh:02d}:{mm:02d} 真实盘中快照）"
    return (f"⚠️ 该源（{src_name}）生成时间为 {gen_date} {hh:02d}:{mm:02d}，"
            f"与目标交易日 {date_str} 的尾盘窗口不符，疑为陈旧快照；")


def _growth_top_industries(industry):
    """成长领涨日：涨幅榜前几名的真实行业名（数据驱动，不写死板块）。

    ⚠️ v1.31 旧代码在建议里写死"今日涨幅榜集中在半导体/自动化设备/电子化学品"
    —— 那是 2026-10-28 当天的真实板块名，写死在代码里会在别的日子**说错**。
    改为从当次 industry 数据里取涨幅榜前 3 名。

    ⚠️ 2026-11-19 修订（v1.42）: **"领涨方向"必须真的在涨**。普跌日（89/90
    板块下跌）时涨幅榜前几名本身可能是负数（2026-11-19 实测：证券 -0.05% /
    电子化学品 -0.06% / 银行 -0.62% / 保险 -0.74%），旧代码照抄成
    "今日涨幅榜领涨方向为 机场航运 +0.72% / 证券 -0.05% / 电子化学品 -0.06%"
    → 把**下跌**板块称作"领涨方向"，标签与数字打架。
    """
    ind = industry or {}
    top = ind.get("top") or []
    if not top:
        return "今日涨幅榜领涨方向未知"
    up = [r for r in top if float(r.get("change_pct", 0)) > 0]
    if not up:
        names = " / ".join(
            f"{r['name']} {r['change_pct']:+.2f}%" for r in top[:3])
        return (f"今日全市场普跌（涨幅榜首位亦仅 {top[0]['change_pct']:+.2f}%："
                f"{names}），无普涨领涨方向")
    names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in up[:3])
    return f"今日涨幅榜领涨方向为 {names}"


def _growth_dump_spread(cyb_pct, kc50_pct, sh_pct):
    """成长方向杀跌的**价差口径**判定（v1.34 新增，_growth_lead_spread 的镜像）。

    ⚠️ 2026-11-03 实战: v1.29 的"主板稳态 + 成长方向杀跌型"用**绝对阈值**
    `kc50<-2.0 and cyb<-1.5 and sh>-0.5` 判"主板稳态"。当日实测
    上证 **-0.82%** / 创业板 **-2.73%** / 科创50 **-3.81%**：
      - 上证 -0.82% 不 > -0.5% → 窄口径不命中
      - v1.27 第七层要求创业板也破 -3.0%（实测 -2.73%，差 0.27pp）→ 也不命中
    结果战报把一个"成长方向被单边绞杀"的日子标成"➡️ 震荡"，
    只字未提当日真正的结构（元件 -5.13% / 半导体 -5.09% / 电子化学品 -5.05%
    vs 保险 +2.67% / 机场航运 +2.01%）。

    价差口径（不看绝对值，看**相对强弱**）:
      1. 创业板与科创50 **同时**下跌（成长方向整体走弱）
      2. 科创50 相对上证 **落后** ≥ 1.5pp（主板明显抗跌 → 结构分化而非普跌）
      3. 上证 ≥ -1.5%（排除全市场杀跌 —— 那种情况交给模式⑤/模式⑦处理）

    与窄口径**取并集**：窄口径命中时仍按原逻辑走，两者合并覆盖面更大
    但不改变原有已验证场景的判定。
    """
    if cyb_pct >= 0 or kc50_pct >= 0:
        return False
    if sh_pct < -1.5:                      # 上证自身已重挫 → 全市场杀跌
        return False
    return (sh_pct - kc50_pct) >= 1.5     # 科创50 相对主板明显落后


def _defensive_strong_industries(industry):
    """红利防御板块今日**领涨**情况（数据驱动，不写死板块）。

    ⚠️ v1.33 已把"建议里写死的板块名"改成数据驱动（_growth_top_industries /
    _defensive_weak_industries）。但"成长方向杀跌日"的防御建议仍沿用
    v1.29 写死的"央企/红利股作为底仓对冲"，在红利防御**全线下跌**的日子
    会给出方向完全相反的建议（v1.31 已在领涨日踩过这个坑）。
    """
    ind = industry or {}
    top = ind.get("top") or []
    defense_kw = ("银行", "保险", "证券", "白酒", "贵金属", "煤炭", "石油", "石油开采",
                  "燃气", "电力", "公用事业", "高速公路", "机场", "航运", "港口",
                  # ⚠️ 2026-11-09 新增: 焦炭/动力煤 是煤炭的申万子板块，
                  # 同属资源+高股息防御资产。2026-11-09 焦炭Ⅲ +5.39% 是**全市场涨幅
                  # 第一**，若关键词漏掉它，防御建议会报"煤炭 +3.47%"而漏掉真正领涨的
                  # 焦炭板块（战报"行业全貌"里排 #1 的板块在建议里消失）。
                  "焦炭", "动力煤")
    # ⚠️ **2026-12-29 修订（v1.58）**: "电力"关键词会误命中 **电力设备**
    # （申万一级，新能源/风电/光伏设备制造）—— 那是**成长制造**板块，不是
    # 红利防御资产。2026-12-29 实测"红利内部明显分化"里出现
    # 「电力设备 -1.25%」，把一只成长股算进"红利分化"，与"红利防御"标签
    # 自相矛盾。修复: 显式排除"电力设备"（真红利电力板块叫"电力"/"公用事业"）。
    _defense_exclude = ("电力设备",)
    hits = [r for r in top if any(k in str(r.get("name", "")) for k in defense_kw)
            and not any(x in str(r.get("name", "")) for x in _defense_exclude)]
    bottom = ind.get("bottom") or []
    # ⚠️ 2026-11-19 修订（v1.42）: **"领涨"必须真的在涨**。
    # 旧代码只按关键词命中 `top` 榜，**不看涨跌幅正负** → 在普跌日（涨幅榜
    # 前几名本身都是负数）会输出「红利防御今日领涨（证券 -0.05% / 银行 -0.62%）」，
    # 把**下跌**的板块说成领涨 —— 与 v1.31/v1.33/v1.35 连续记录的"防御建议
    # 买在当日最弱板块"同族，且这次是**标签与它自己打印的数字直接打架**。
    # 修复: 只有 change_pct > 0 才算"领涨"；命中的防御板块全为负时如实说明。
    up_hits = [r for r in hits if float(r.get("change_pct", 0)) > 0]
    # ⚠️ **2026-12-29 修订（v1.58）**: v1.42 只修了**符号**，没修**名次** ——
    # 「在涨幅榜里出现且为正」≠「领涨」。2026-12-29 实战：申万一级 31 个板块，
    # 真实涨幅榜为 计算机 +2.45% / 通信 +1.87% / 社会服务 +1.35% / 汽车 +1.17% /
    # 机械设备 +1.16% / **银行 +0.93%（仅第 6 位）**，同时 **煤炭 -1.00% /
    # 公用事业 -0.77%** 同步走弱 → 旧代码输出「红利防御今日领涨（银行 +0.93%）」，
    # 把一个**排第 6 的微涨板块**说成领涨，且与**同屏**涨幅 Top5（无任何红利板块）
    # + 跌幅 Bottom5（煤炭/公用事业在列）**直接打架**；更糟的是建议段据此
    # 引导用户"关注红利防御"，而当日真正的主线是计算机/通信/网络安全。
    # 修复: **"领涨" = 该防御板块位于全市场涨幅榜前 3 名且为正**；仅在榜内
    # 但名次靠后 → 如实说"未领涨（列第 N 位）"，并披露红利内部走弱的方向。
    lead_hits = [r for i, r in enumerate(top)
                 if i < 3 and any(k in str(r.get("name", "")) for k in defense_kw)
                 and not any(x in str(r.get("name", "")) for x in _defense_exclude)
                 and float(r.get("change_pct", 0)) > 0]
    # 红利内部走弱的板块（只从**跌幅榜**取，避免把涨幅榜里的负值混进来）
    down_hits = [r for r in bottom
                 if any(k in str(r.get("name", "")) for k in defense_kw)
                 and not any(x in str(r.get("name", "")) for x in _defense_exclude)
                 and float(r.get("change_pct", 0)) < 0]
    down_txt = ""
    if down_hits:
        down_txt = ("；红利内部明显分化（"
                    + " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in down_hits[:3])
                    + " 同步走弱）")
    if lead_hits:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in lead_hits[:3])
        return f"红利防御今日领涨（{names}）{down_txt}"
    if up_hits:
        # 报出名次，让"未领涨"有据可查（不重复板块名与涨跌幅）
        pos_parts = []
        for r in up_hits[:3]:
            idx = next((i for i, x in enumerate(top)
                        if x.get("name") == r.get("name")), None)
            if idx is not None:
                pos_parts.append(f"第 {idx + 1} 位")
        return (f"红利防御今日未领涨（"
                + " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in up_hits[:3])
                + (f"，涨幅榜{'、'.join(pos_parts)}" if pos_parts else "")
                + f"）{down_txt} —— 防御方向无强势红利支撑，"
                "别把个别微涨红利股当对冲主线")
    if hits:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in hits[:3])
        return (f"红利防御板块今日未领涨（{names} 均为下跌）—— "
                "防御方向当日无强势红利支撑，别硬凑对冲盘")
    if top:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in top[:3])
        return f"涨幅榜以 {names} 为主，未见红利防御领涨"
    return "行业涨跌数据缺失，无法确认防御方向强弱"


def _true_bottom_rows(industry):
    """跌幅榜里**真正下跌**的板块行（change_pct < 0）。

    ⚠️ **2026-12-31 新增（v1.60）**: 跌幅榜是**相对排序**（涨得最少的排
    前面），普涨日里末位可能**全为正数** —— 所有"领跌/杀跌"类判断必须
    先过这道符号闸门。v1.49 已在**展示层**与 `_defensive_weak_industries()`
    修过同族问题，但本 helper（建议层的领跌方向）**从未修** → 半年后
    以同型缺陷暴露（见 `_growth_bottom_industries()`）。
    """
    rows = _industry_bottom_rows(industry or {})
    return [r for r in rows if float(r.get("change_pct", 0)) < 0]


def _growth_bottom_industries(industry):
    """今日**领跌**板块（数据驱动，不写死板块名）。

    v1.29 的建议写死"杀跌中的半导体/元件等成长板块"—— 那是 2026-10-26 当天的
    真实板块名，写死在代码里会在别的日子**说错**（2026-11-03 领跌的是
    元件/半导体/电子化学品/通信设备/自动化设备，恰好撞上，但不可依赖）。

    ⚠️ **2026-12-31 新增（v1.60）**: 旧实现**无条件**把 bottom 榜前 3 条
    称作「今日跌幅榜集中在 …」—— 跌幅榜是**相对排序**，普涨日里末位可能
    **全为正数**。2026-12-31 实测（腾讯申万一级 31 个板块，**30 涨 1 跌**）：
    旧输出「今日跌幅榜集中在 银行 -1.64% / 家用电器 **+0.08%** /
    食品饮料 **+0.11%**」→ 把**上涨**板块挂上「跌幅榜」标签，与**同屏**
    「涨幅榜末位（相对排序，非跌幅榜）… 正数表示该板块仍在上涨」
    **直接打架**（v1.49 同族：v1.49 修了展示层与"走弱"侧，却漏掉本 helper）。
    修复: 只把**真正下跌**（change_pct < 0）的板块称作跌幅榜；
    若末位全为正 → 如实说「今日无板块收跌」，绝不把上涨板块说成领跌。
    """
    ind = industry or {}
    bottom = _industry_bottom_rows(ind)
    down = [r for r in bottom if float(r.get("change_pct", 0)) < 0]
    if down:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in down[:3])
        return f"今日跌幅榜集中在 {names}"
    if bottom:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in bottom[:3])
        return f"今日无板块收跌（涨幅榜末位仍为正：{names}）"
    return "行业跌幅榜数据缺失，无法定位领跌方向"


def _kill_zone_note(industry):
    """「属杀跌重灾区，勿抄底」提示 —— **仅当确有板块收跌**时给出。

    ⚠️ **2026-12-31 新增（v1.60）**: 旧代码在杀跌类分支无条件追加
    「{跌幅榜} 属杀跌重灾区，勿抄底」—— 若跌幅榜末位其实**全为正数**
    （普涨日的相对排序），这句话会劝用户回避**当日涨得最好**的板块。
    修复: 无收跌板块时**不说**这句话（返回空串）。
    """
    if not _true_bottom_rows(industry):
        return ""
    return f"{_growth_bottom_industries(industry)} 属杀跌重灾区，勿抄底"


def _drag_direction_note(industry):
    """当日**真正收跌**的方向（普涨日专用：如实说唯一拖累 / 无拖累）。

    ⚠️ **2026-12-31 新增（v1.60）**: 普涨日的建议段需要点名当日拖累方向，
    但**不能**把相对排序末位的**上涨**板块说成拖累。
    """
    down = _true_bottom_rows(industry)
    if down:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in down[:3])
        return f"今日真正收跌方向：{names}"
    bottom = _industry_bottom_rows(industry or {})
    if bottom:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in bottom[:3])
        return f"今日无板块收跌（涨幅榜末位仍为正：{names}），无拖累方向"
    return "行业涨跌数据缺失，无法定位拖累方向"


def _growth_top_branch_names(industry, n=3):
    """成长领涨日：涨幅榜前列**真实板块名**（供"该跟哪条主线"给出可执行指引）。

    ⚠️ 2026-11-11 新增（v1.38）: 成长领涨分支的建议里写死了
    "（半导体/设备/材料）"—— 那是 2026-10-28 当天的真实板块名。写死即
    每日可能说错: 2026-11-11 实测当日涨幅榜前三是
    **其他数字媒体 +7.27% / 通信网络设备及器件 +7.19% / 通信线缆及配套 +6.04%**，
    与"半导体/设备/材料"毫无关系 —— 照抄会让用户去跟一条当日根本没涨的线。
    与 v1.33/v1.35/v1.36 记录的"写死板块名"同类，此处一并数据驱动。
    """
    ind = industry or {}
    top = ind.get("top") or []
    if not top:
        return "当日涨幅榜数据缺失，无法确认该跟哪条主线"
    # ⚠️ 2026-11-19 修订（v1.42）: 只列**真正上涨**的板块。普跌日涨幅榜前几名
    # 可能全是负数，把它们当作"该跟哪条主线"会指向下跌板块。
    up = [r for r in top if float(r.get("change_pct", 0)) > 0]
    if not up:
        return "当日普跌，无普涨分支可跟随（仅看科创/主线题材内部强势个股）"
    names = " / ".join(str(r.get("name", "")) for r in up[:n])
    return names


def _kc50_lead_themes(themes, n=4):
    """科创50 单点独涨日：当日**科创/半导体链**强势题材（数据驱动）。

    ⚠️ 2026-11-19 新增（v1.42）: "科创50 单点独涨型"分支的建议若用
    `_growth_top_branch_names()`（涨幅榜前列）来点名"该跟哪条线"，在
    普跌日会指向**与科创无关**的板块 —— 2026-11-19 实测涨幅榜唯一上涨的
    是"机场航运 +0.72%"，于是建议写成「仓位应集中在**跟随科创主线**的
    高景气分支（当日涨幅榜前列：机场航运）」→ **自相矛盾**（科创主线 ≠
    机场航运）。

    改为从当日题材热度榜里筛**科创/半导体链**相关题材（存储芯片/先进封装/
    光刻胶/半导体/芯片/电子化学品…），这才是与"科创50 独强"对应的主线；
    筛不到时如实说明，不硬凑板块名。
    """
    kw = ("半导体", "芯片", "存储", "光刻", "封装", "晶圆", "电子化学品",
          "算力", "液冷", "国产替代", "电子", "元件", "PCB", "封测")
    hits = [t for t in (themes or []) if any(k in str(t) for k in kw)]
    if hits:
        return " / ".join(hits[:n])
    return "（当日题材热度榜未识别到明确的科创链题材，需人工确认强势方向）"


def _industry_bottom_rows(industry):
    """行业**跌幅榜**行 —— 数据不完整时返回空列表（单一真源，v1.46 新增）。

    ⚠️ **2026-11-30 新增（v1.46）**: 同花顺行业页按涨跌幅**降序**排列，
    只抓到第 1 页（50/90）时，`bottom` 实际是"**涨幅榜第 46~50 名**"——
    全是**上涨**的板块。2026-11-30 实测截断时战报输出
    「跌幅 Bottom5：医疗服务 **+2.65%** / 轨交设备 +2.67% …」
    以及「红利防御板块走弱（医疗服务 +2.65%）」——
    **把上涨板块说成领跌**，而真正的跌幅榜（公路铁路运输 -0.72% /
    银行 -0.65%）在没抓到的第 2 页。与 v1.28（东财涨幅/跌幅榜标签与
    内容相反）**同族**。

    所有消费跌幅榜的 helper（`_defensive_weak_industries` /
    `_growth_bottom_industries` / 展示层）必须经由本函数取数，
    数据残缺时**一律当作无跌幅榜** → 各 helper 走"数据缺失"分支如实说明，
    **绝不**把上涨板块当作领跌方向输出。
    """
    ind = industry or {}
    if ind.get("complete") is False:
        return []
    return ind.get("bottom") or []


def _defensive_weak_industries(industry):
    """成长领涨日：真实走弱的防御/红利板块（数据驱动，不写死板块）。

    ⚠️ v1.31 旧代码写死"白酒/证券/银行/保险等红利防御板块全线下跌"，
    同样是 10-28 当天的快照。改为从跌幅榜里筛出红利/防御相关关键词，
    命中则列出真实板块名与涨跌幅；没命中则如实说明"跌幅榜未见红利防御居前"。

    ⚠️ **2026-12-08 新增（v1.49）**: 旧代码只要在跌幅榜里**命中关键词**就说
    "红利防御板块走弱"，**不看涨跌幅正负** → 2026-12-08 实战（88/90 板块收涨、
    仅白酒 -0.67% / 银行 -0.25% 收跌）输出「红利防御板块走弱（白酒 -0.67% /
    银行 -0.25% / **保险 +0.76%** / **机场航运 +1.06%**）」——把**上涨**的板块
    说成"走弱"，**标签与它自己打印的数字直接打架**（v1.42 在
    `_defensive_strong_industries()` 已修过"领涨"侧，此处是**镜像盲区**）。

    修复: 分流三种情形 ——
      ① 有**真正下跌**（change_pct < 0）的红利板块 → 才叫"走弱"，只列跌的；
      ② 红利板块全在跌幅榜但**仍为正** → 如实说"相对滞涨但仍收涨"，
         并披露全市场收涨/收跌板块数，说明这是**普涨日的相对落后**而非杀跌；
      ③ 完全没命中 → 原有兜底文案。
    """
    ind = industry or {}
    bottom = _industry_bottom_rows(ind)
    defense_kw = ("银行", "保险", "证券", "白酒", "贵金属", "煤炭", "石油", "石油开采",
                  "燃气", "电力", "公用事业", "高速公路", "机场", "航运", "港口",
                  # ⚠️ 2026-11-09 新增: 焦炭/动力煤 是煤炭的申万子板块，
                  # 同属资源+高股息防御资产。2026-11-09 焦炭Ⅲ +5.39% 是**全市场涨幅
                  # 第一**，若关键词漏掉它，防御建议会报"煤炭 +3.47%"而漏掉真正领涨的
                  # 焦炭板块（战报"行业全貌"里排 #1 的板块在建议里消失）。
                  "焦炭", "动力煤")
    hits = [r for r in bottom if any(k in str(r.get("name", "")) for k in defense_kw)]
    # ⚠️ v1.49: 只有**真的下跌**（负涨跌幅）才配叫"走弱"。
    down_hits = [r for r in hits if float(r.get("change_pct", 0)) < 0]
    if down_hits:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in down_hits[:4])
        return f"红利防御板块走弱（{names}）"
    if hits:
        # 命中但全为正 → 普涨日里的"相对滞涨"，**不得**说成走弱。
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in hits[:4])
        _up = ind.get("up_boards")
        _down = ind.get("down_boards")
        _total = ind.get("total") or ind.get("universe") or len(bottom)
        if _up is not None and _down is not None:
            _cnt = f"全市场 {_up}/{_total} 板块收涨、仅 {_down} 个收跌"
        else:
            _cnt = "全市场多数板块收涨"
        return (f"红利防御方向相对滞涨但**仍在上涨**（{names}；{_cnt}）—— "
                "这是普涨格局中的相对落后，**不是防御方向被砸盘**，"
                "对冲需求不强，别把它当避险主线")
    if bottom:
        names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in bottom[:3])
        return f"跌幅榜以 {names} 为主，红利防御未见系统性杀跌但同样缺乏资金关注"
    return "红利防御板块今日涨跌幅数据缺失，无法确认防御方向强弱"


def _defensive_hedge_note(industry):
    """红利对冲是否"买在弱势侧" —— 按当日**真实涨跌**生成，不写死。

    ⚠️ **2026-12-08 新增（v1.49）**: 成长领涨分支的建议里**写死**了
    「「央企/红利对冲」在成长领涨日**恰好买在弱势侧**」—— 这句话只在
    "红利防御真的下跌"时成立。2026-12-08 实战：90 个板块 **88 个收涨**，
    红利侧仅白酒 -0.67% / 银行 -0.25% 微跌，**保险 +0.76% / 机场航运 +1.06%
    都在涨** —— 战报却写"恰好买在弱势侧"，把一次**普涨日里的相对落后**
    说成"防御盘被砸"，与它自己打印的正涨跌幅直接打架。

    与 v1.34（"中性区间" vs 实测 Alpha 反向）、v1.42（"领涨"含负数）
    同族纪律：**建议里的每个判断都必须由当日数据反证或证实**。

    返回: 一句简短说明（红利是否真的下跌 / 只是相对滞涨）。
    """
    ind = industry or {}
    bottom = _industry_bottom_rows(ind)
    defense_kw = ("银行", "保险", "证券", "白酒", "贵金属", "煤炭", "石油", "石油开采",
                  "燃气", "电力", "公用事业", "高速公路", "机场", "航运", "港口",
                  "焦炭", "动力煤")
    hits = [r for r in bottom if any(k in str(r.get("name", "")) for k in defense_kw)]
    down = [r for r in hits if float(r.get("change_pct", 0)) < 0]
    if down:
        return "「央企/红利对冲」在成长领涨日恰好买在弱势侧"
    if hits:
        return ("「央企/红利对冲」今日**并非买在杀跌侧**（红利侧仅相对滞涨，"
                "仍为上涨），对冲价值有限，勿因「成长领涨」就机械切防御")
    return ("今日跌幅榜未见红利防御居前，「央企/红利对冲」缺少明确的对冲标的，"
            "防御方向按当日真实强弱选")


def _breadth_phrase(industry, lead="属成长主导的**结构性**上涨"):
    """市场宽度短语 —— 按当日**真实收涨/收跌板块数**生成，不写死"非普涨"。

    ⚠️ **2026-12-08 新增（v1.49）**: 成长领涨分支的建议里**写死**了
    「属成长主导的**结构性**上涨，**非普涨**」—— 2026-12-08 实战：
    90 个行业板块 **88 个收涨**（仅白酒 -0.67% / 银行 -0.25% 收跌），
    这是**普涨格局**（虽然成长强于主板），战报却写"非普涨"，
    与同屏"88/90 板块收涨"直接打架。

    与 v1.34/v1.42/v1.49 同族纪律：**建议里的每个判断都必须由当日数据反证**。
    这里描述的是**板块宽度**（多少板块在涨），与"指数间强弱分化"是两件事，
    两者要分开说。

    参数 lead: 该分支自己的主线描述（各分支措辞不同），宽度短语接在其后。
    """
    ind = industry or {}
    up = ind.get("up_boards")
    down = ind.get("down_boards")
    total = ind.get("total") or ind.get("universe")
    if up is None or down is None or not total:
        return f"{lead}（板块宽度数据缺失，未作普涨/分化判定）"
    if up / total >= 0.8:
        return (f"{lead}，但**板块面普涨**（{up}/{total} 个板块收涨，"
                f"仅 {down} 个收跌），强弱分化体现在指数之间而非板块之间")
    if up / total >= 0.5:
        return (f"{lead}（{up}/{total} 个板块收涨，{down} 个收跌），"
                f"涨势集中在成长方向")
    return (f"{lead}（仅 {up}/{total} 个板块收涨，{down} 个收跌），"
            f"普涨格局不成立")


def _breadth_moving_ratio(industry):
    """收涨板块占**有涨跌板块**的比例（剔除平盘板块）—— v1.53 新增。

    ⚠️ 2026-12-16 新增: v1.50/v1.51 的宽度阈值都绑在"收涨 / **总**板块数"
    上，而同花顺 89/90 与东财 495/496 是**两套粒度不同**的板块集合，且
    东财 push2 每日时断时续、**数据源逐日切换** → 同一个"占比"阈值在两个
    口径间**不可比**（2026-12-16 实测：同花顺 14/90 = 15.6%、东财
    80/495 = 16.2%）。

    本 helper 剔除平盘板块后再比：**对板块总数与数据源都免疫**，是跨口径
    可比的宽度量。

    返回 (up_ratio_moving, up, down) 或 None（数据不足时**不编造**）。
    """
    ind = industry or {}
    up = ind.get("up_boards")
    down = ind.get("down_boards")
    if up is None or down is None:
        return None
    moving = up + down
    if moving <= 0:
        return None
    return (up / moving, up, down)


def _breadth_collapse_state(industry, max_up_ratio=0.15,
                             max_moving_up_ratio=0.20):
    """板块**宽度塌陷**判定（v1.50 新增）—— 收涨板块占比极低。

    ⚠️ **2026-12-09 新增（v1.50）**: 此前所有市场定性检测层（v1.14/v1.22/
    v1.24/v1.27/v1.28/v1.31/v1.33/v1.34/v1.42/v1.44/v1.48）**只看指数**，
    从不看**板块宽度** → 指数层面温和的日子，宽度可以已经彻底塌掉。

    2026-12-09 实战: 四大核心均值仅 **-0.33%**（上证 -0.12% / 深证 -0.94% /
    创业板 -1.35% / 科创50 **+1.09%**），按指数看是"震荡"；但全市场 89 个
    行业板块**只有 5 个收涨、84 个收跌**（板块中位数 **-1.39%**、60 个跌超
    1%、14 个跌超 2%）—— 科创50 的 +1.09% 由海光信息 +5.72% / 寒武纪
    +3.03% 等**少数权重股**撑起，而**半导体板块本身是 -0.32%**。

    战报旧代码只输出「市场特征：➡️ 震荡」，**只字不提宽度** → 用户看到
    "震荡" + 涨幅 Top5（旅游及酒店 +1.72% 等 5 个板块），会以为是个温和的
    普涨日，完全看不见"绝大多数板块在跌、只是被权重股托住了指数"这一
    当天最重要的结构。

    与 v1.49（"普涨日写死非普涨"）**同族且方向相反**：v1.49 修的是
    "宽度好但措辞说差"，本层修的是"**宽度差但措辞说好**"。

    判定（**绝对口径 ∪ 相对口径**，遵 v1.34「价差口径 + 绝对阈值取并集」纪律）:
      1. 绝对口径: 收涨板块占比 ≤ 15%（v1.50 原口径，保留）
      2. 相对口径（v1.53 新增）: 收涨板块占**有涨跌板块**的比例 ≤ 20%
         —— 剔除平盘板块后再比，与板块总数口径解耦，**不随数据源/板块总数漂移**
    ⚠️ 模式⑤（极端情绪日，指数均值 < -3%）优先级更高 —— 那种日子
    "系统性崩盘"已比"宽度塌陷"更能定性，本层不与之争标签。

    ⚠️ **2026-12-16 修订（v1.53）**: v1.50 的 15% 阈值是**单点校准**的
    （只来自 2026-12-09 的 5/89 = 5.6%），且**口径绑死在"占总板块数"**上
    → 两个缺陷:
      (a) **阈值单点化**: 2026-12-16 实测四大核心均值 **+0.36%**（上证
          -0.15% / 深证 +0.32% / 创业板 +1.29% / 科创50 -0.00%），按指数看
          是"震荡"；但**两个独立数据源同口径实测**同花顺仅 **14/90**
          （15.6%）、东财仅 **80/495**（16.2%）个板块收涨 —— **84% 的板块
          在跌**、板块中位数 **-0.83%**、40 个板块跌超 1%、8 个跌超 2%。
          旧阈值 ≤15% 差 **0.6pp** 落空 → 战报标「➡️ 震荡」+「涨跌分化」，
          把当天最重要的结构（指数被少数主线撑住、绝大多数板块在跌）整段丢掉
          —— 与 v1.34 记录的"五层检测全部以 0.27~0.86pp 的差距落空"**同族**。
      (b) **口径绑死板块总数**: 同花顺 89/90 与东财 495/496 是**两套不同
          粒度**的板块集合，同一天算出的收涨占比天然不同（0.156 vs 0.162）；
          而东财 push2 每日时断时续、**数据源逐日切换**，单一"占总板块数"
          的绝对阈值在两个口径间不可比。
    修复: **新增相对口径**（收涨占"有涨跌板块"的比例），与绝对口径**取并集**
    —— 相对口径剔除平盘板块，**对板块总数与数据源都免疫**。本层与
    `_breadth_broad_state()`（v1.51 普涨层）**成对**：相对口径同样对称
    应用于普涨方向（收涨占比 ≥ 80%）。
    """
    ind = industry or {}
    up = ind.get("up_boards")
    down = ind.get("down_boards")
    total = ind.get("total") or ind.get("universe")
    if up is None or down is None or not total or total < 30:
        return None
    _st = {"up": up, "down": down, "total": total, "ratio": up / total}
    _mr = _breadth_moving_ratio(ind)
    if _mr is not None:
        _st["moving_ratio"] = _mr[0]
    if up / total <= max_up_ratio:
        return _st
    if _mr is not None and _mr[0] <= max_moving_up_ratio:
        return _st
    return None


def _breadth_broad_state(industry, min_up_ratio=0.8,
                          min_moving_up_ratio=0.8):
    """板块**宽度普涨**判定（v1.51 新增）—— 收涨板块占比极高。

    ⚠️ **2026-12-14 新增（v1.51）**: v1.50 只加了**塌陷方向**的宽度层
    （收涨占比 ≤ 15%），**普涨方向的镜像层**一直没有 → 2026-12-14 实战：
    四大核心均值仅 **-0.04%**（上证 +0.10% / 深证 +0.60% / 创业板 +0.25% /
    科创50 **-1.10%**），按指数看是"震荡"；但全市场 **77/89 个板块收涨**
    （**86.5%**）、仅 12 个收跌，51 只强势股**全部涨停**（无一只非涨停），
    涨幅榜前五 汽车整车 +2.95% / 电网设备 +2.62% / 电力 +2.50% /
    中药 +2.09% / 机场航运 +1.95% —— 指数之所以走平，是被
    **半导体 -0.95% / 软件开发 -0.77% / 电子化学品 -0.65%** 这条冷门链
    （对应科创50 -1.10%）拖住，**不是市场没涨**。

    战报旧代码输出「市场特征：➡️ 震荡」，与同屏「板块宽度：77/89 个板块
    收涨（12 个收跌）—— 板块面**普涨**」**自相矛盾** —— 与 v1.50
    「指数温和但宽度塌陷」是**方向相反的同族缺陷**。

    与 v1.50 **成对出现**：塌陷层管"宽度差但措辞说好"，本层管
    "**宽度好但措辞说平淡**"。v1.49/v1.50 的通用教训是
    **凡涉及涨跌方向的 helper，成对出现时必须一起审**。

    判定（**绝对口径 ∪ 相对口径**，与 v1.50 塌陷层**对称成对**，v1.53）:
      1. 绝对口径: 收涨板块占比 ≥ 80%（v1.51 原口径，保留）
      2. 相对口径（v1.53 新增）: 收涨板块占**有涨跌板块**的比例 ≥ 80%
         —— 剔除平盘板块后再比，**对板块总数与数据源都免疫**（同
         `_breadth_collapse_state()` 的相对口径严格对称）
    ⚠️ 模式⑤（极端情绪日，指数均值 < -3%）优先级更高 —— 那种日子
    "系统性崩盘"已比宽度更能定性，本层不与之争标签。
    """
    ind = industry or {}
    up = ind.get("up_boards")
    down = ind.get("down_boards")
    total = ind.get("total") or ind.get("universe")
    if up is None or down is None or not total or total < 30:
        return None
    _st = {"up": up, "down": down, "total": total, "ratio": up / total}
    _mr = _breadth_moving_ratio(ind)
    if _mr is not None:
        _st["moving_ratio"] = _mr[0]
    if up / total >= min_up_ratio:
        return _st
    if _mr is not None and _mr[0] >= min_moving_up_ratio:
        return _st
    return None


def _breadth_disclosure(industry):
    """板块宽度**事实披露**（v1.50 新增）—— 只报数字 + 状态词，不做定性。

    ⚠️ v1.49 只在"跌幅榜混有上涨板块"这一个分支里披露了收涨/收跌板块数，
    真实跌幅榜分支（末位全为负）**从未披露宽度** → 2026-12-09 实战里
    "涨幅 Top5：旅游及酒店 +1.72% / 电机 +1.66% / ..." 看上去像个正常的
    上涨榜，而实际上这**就是全部 5 个收涨的板块**（89 个里只有 5 个涨）。

    返回 (披露文本, 是否塌陷) 或 (None, False)（宽度数据缺失时**不编造**）。

    ⚠️ **2026-12-16 修订（v1.53）**: 旧实现自带一套**第三份**阈值
    （`ratio <= 0.15` / `ratio >= 0.8`），与 `_breadth_collapse_state()` /
    `_breadth_broad_state()` 各自独立 → 三处阈值可能漂移，且 12-16 实测
    旧披露把「14/90 收涨」说成**"涨跌分化"**（同屏"84 个收跌"），与事实
    打架（"分化"暗示涨跌势均力敌，实际是 84% 板块在跌）。
    修复: **直接复用** `_breadth_collapse_state()` / `_breadth_broad_state()`
    两个判定函数作为**单一真源**，披露与定性层结构上不可能再打架。
    """
    ind = industry or {}
    up = ind.get("up_boards")
    down = ind.get("down_boards")
    total = ind.get("total") or ind.get("universe")
    if up is None or down is None or not total or total < 30:
        return None, False
    if _breadth_collapse_state(ind):
        state = "板块面**普跌**（少数板块收涨）"
    elif _breadth_broad_state(ind):
        state = "板块面**普涨**"
    else:
        state = "涨跌分化"
    _collapsed = _breadth_collapse_state(ind) is not None
    return f"{up}/{total} 个板块收涨（{down} 个收跌）—— {state}", _collapsed


def _growth_lead_spread(cyb_pct, kc50_pct, sh_pct):
    """成长领涨的**价差口径**判定（v1.33 新增，v1.31 窄口径的补充）。

    ⚠️ 2026-11-02 实战: v1.31 的成长领涨检测用**绝对阈值**
    (`cyb>=2.0 and kc50>=1.5 and sh<1.0`)，当日实测
    上证 +1.08% / 创业板 +1.87% / 科创50 **+3.11%**：
      - 创业板 +1.87% < 2.0 → 窄口径不命中
      - 上证 +1.08% ≥ 1.0 → 窄口径不命中
    结果战报把一个"科创50 单点暴涨 3.11%、四大核心均值 +1.92%"的日子
    标成"➡️ 震荡"，并给出"央企/红利股作为底仓对冲"的建议 ——
    而当日贵金属 -1.45% / 银行 -0.83% / 煤炭 -0.35%，**红利防御全线下跌**，
    建议方向与当日实际资金流向完全相反（与 v1.31 记录的 10-28 同型失败）。

    价差口径（不看绝对值，看**相对强弱**）:
      1. 科创50 与创业板**同时**上涨（成长方向整体走强）
      2. 科创50 相对上证领先 ≥ 1.5pp（主板明显滞涨）
      3. 上证未单边下跌（上证 > 0%）—— 排除"全市场下跌中的相对抗跌"

    ⚠️ 2026-11-05 实战（v1.35 修订）: 防御条件 `sh_pct < 0.5` 是**错误的排除**——
    当日上证 **+0.10%**（平盘微红，绝非普跌）、创业板 +0.87%、科创50 +1.68%
    （领先 1.58pp ≥ 1.5pp），三大成长信号全部满足，仅因 0.10% < 0.5% 被
    误杀 → 战报再次标"震荡"并给"央企/红利对冲"建议；而当日行业榜
    **光伏辅材 +9.94% / 光伏加工设备 +9.58% / 视频媒体 +9.27% 领涨，
    动力煤 -2.20% / 煤炭开采 -1.97% / 油气开采 -1.92% / 电信运营商 -1.81%
    垫底**——红利防御全线垫底，"震荡→红利对冲"建议第三次买在当日最弱板块。
    "排除全市场下跌"的本意只需上证**未单边下跌**（> 0），不需要 ≥ +0.5%；
    上证 +0.1%~+0.5% 的"主板平盘滞涨"正是成长领涨型的典型形态。

    与窄口径并存：窄口径命中时（创业板 ≥2.0 且上证 <1.0）仍按原逻辑走，
    两者取或集，扩大召回但不改变原有已验证场景的判定。
    """
    if cyb_pct <= 0 or kc50_pct <= 0:
        return False
    if sh_pct <= 0:                       # 上证单边下跌 → 相对抗跌不叫"领涨"
        return False
    return (kc50_pct - sh_pct) >= 1.5     # 科创50 相对主板明显领先


def _find_v_flip(gap_rows, market_avg):
    """**单点V型反转**的唯一判定入口（v1.44 新增，单一真源）。

    ⚠️ 2026-11-23 实战（v1.44）: 旧代码在"明日观察要点"里用
    `any(该行跨零点) and max_delta >= 2.0` 判定"单点V型反转" ——
    **两个条件可以来自不同指数**：
      - 科创50 +0.30% → -0.26%（跨零点，但 Δ 仅 **-0.56pp**）
      - 创业板 +0.76% → +3.08%（Δ **+2.32pp**，但**不**跨零点）
    两个条件各自都被满足 → 判定为"V型反转"，却**没有任何一行同时满足**，
    于是走兜底元组 `("某指数", 0.0, 0.0, max_delta)` → 战报打印
    「某指数 14:45 **+0.00%** → 收盘 **+0.00%**（Δ=**+2.32pp**）」
    —— **自相矛盾的假数据**，且与同屏"市场特征：➡️ 震荡"直接打架
    （classify_market_feature 那边要求 `market_avg < 0`，当日 +1.23% 不满足，
      所以市场特征判"震荡"、建议段判"V型反转"，**同屏两套定性**）。

    修复: 必须是**同一行**同时满足（跨越零点 + |Δ| >= 2.0pp + 大盘整体为负），
    且**市场特征**与**建议段**共用本函数 → 同一真源，不可能再打架。

    返回 (name, v1445, v1500, delta) 或 None。
    """
    if market_avg >= 0:                  # 大盘整体为正 → 不是"V型反转"场景
        return None
    for name, v1445, v1500, delta in (gap_rows or []):
        if (v1445 < 0 < v1500) or (v1500 < 0 < v1445):
            if abs(delta) >= 2.0:
                return (name, v1445, v1500, delta)
    return None


def _cyb_single_surge(cyb_pct, kc50_pct, other_idx_pcts):
    """**创业板单点独涨型**判定（v1.44 新增）。

    ⚠️ 2026-11-23 实战: v1.42 只加了"**科创50** 单点独涨型"（科创50 强、创业板弱），
    但**镜像场景（创业板强、科创50 弱）没有对应检测层** → 当日落空：
      创业板 **+3.08%** / 深证 +1.93% / 中小100 +1.04% / 上证 **+0.15%** /
      沪深300 **+0.09%** / 科创50 **-0.26%**
    v1.31/v1.33/v1.35 的成长领涨检测（窄口径 + `_growth_lead_spread` 价差口径）
    **全部要求科创50 参与**（`kc50 >= 1.5` / `kc50_pct > 0`）→ 科创50 翻绿即落空
    → 战报标"➡️ 震荡"，丢掉"创业板主线单边走强、科创50/主板滞涨"这一当天
    最重要的结构（当日 151 只涨停、人形机器人 41 只、涨幅榜 影视院线 +7.41% /
    自动化设备 +6.65% / 电机 +6.22%）。

    判定（绝对强度 + 价差口径并用，遵 v1.34 纪律）:
      1. 创业板 ≥ +2.0%（绝对强度）
      2. 科创50 ≤ 0（**未同步** → 排除"成长整体走强"的普涨日）
      3. 创业板 相对**其余指数**（剔除创业板本身）均值领先 ≥ 1.5pp（价差口径）

    `other_idx_pcts`: 非创业板、非科创50 的指数涨跌幅（上证/深证/中小100/沪深300）。
    """
    if cyb_pct < 2.0:
        return False
    if kc50_pct > 0.0:                   # 科创50 已同步上涨 → 不是"单点"
        return False
    if not other_idx_pcts:
        return False
    other_ex_cyb_avg = (sum(other_idx_pcts) + kc50_pct) / (len(other_idx_pcts) + 1)
    return (cyb_pct - other_ex_cyb_avg) >= 1.5


def _cyb_single_dump(cyb_pct, kc50_pct, other_idx_pcts):
    """**创业板单点独跌型**判定（v1.48 新增，v1.44 独涨层的**镜像**）。

    ⚠️ 2026-12-04 实战: v1.42 加了「科创50 单点独涨型」、v1.44 加了
    「创业板 单点独涨型」，但**下跌方向的镜像**（创业板独跌、科创50 未同步）
    一直没有对应检测层。2026-12-04 实测:

      创业板 **-4.48%** / 深证 -3.03% / 中小100 -2.56% / 科创50 **-1.60%** /
      沪深300 -1.33% / 上证 -1.24%；全市场 **88/90 板块下跌**

    v1.14/v1.22/v1.24/v1.27/v1.28/v1.34 全部落空 → 战报标「📉 震荡偏弱」，
    把"**创业板单点重挫 + 主板/红利抗跌**"这一当天最重要的结构**整段丢掉**
    （四大核心均值 -2.59% 距极端情绪阈值 -3.0% 差 0.41pp，正是 v1.34 记录过的
    "五层检测全部以 0.27~0.86pp 的差距落空"同族缺陷）。

    判定（绝对阈值 + 价差口径并用，遵 v1.34 纪律）:
      1. 创业板 ≤ -3.0%（绝对杀跌强度）
      2. 科创50 > -3.0%（**未同步**深跌 → 排除"成长方向集体杀跌"）
      3. 创业板 相对**其余指数**（剔除创业板本身，含科创50）均值落后 ≥ 1.5pp
         （价差口径 —— 保证是"单点"而非全市场普跌）
    """
    if cyb_pct > -3.0:
        return False
    if kc50_pct <= -3.0:                   # 科创50 同步深跌 → 不是"单点"
        return False
    if not other_idx_pcts:
        return False
    other_ex_cyb_avg = (sum(other_idx_pcts) + kc50_pct) / (len(other_idx_pcts) + 1)
    return (other_ex_cyb_avg - cyb_pct) >= 1.5


def _pool_advice_line(hit_rows, positives, avg, sh_pct, t1=None):
    """明日观察要点第 3 条的"候选池修正"文案（数据驱动，v1.44 新增）。

    ⚠️ 2026-11-23 实战（v1.44）: 旧代码在"单点V型反转"分支里写死
    「上游仅 {len(hit_rows)} 只样本（⚠️ 完整度不足，命中率不可外推），
    整体均值 **{avg:+.2f}%** vs 上证 {sh_pct:+.2f}%」—— 当日候选池为**空**
    （冰点守卫短路·设计行为），`avg` 是**空集的 0.0** → 战报打印
    「整体均值 **+0.00%** vs 上证 +0.15%」—— **给用户一个不存在的平均值**，
    且完全无视同一屏已经算出的 **T+1 闭环复核**（2/10 = 20.0% / 均值 -0.87% /
    超额 -1.02pp）—— 这正是策略有效性最该出现的地方。

    修复:
      - 有当日池 → 打印真实命中率/均值/超额；
      - 当日池为空但有 T+1 闭环 → **改用 T+1 数据**（并在文案里注明它是
        「上一交易日盘前池」口径，不冒充当日推荐）；
      - 两者都无 → 如实说"无可用样本"，**绝不编造 0.00% 均值**。
    """
    if hit_rows:
        n = len(hit_rows)
        neg_cont = sum(1 for r in hit_rows if r[4] < 0)
        warn = "（⚠️ 完整度不足，命中率不可外推）" if n < 7 else ""
        return (f"候选池 {len(positives)}/{n} 命中{warn}，整体均值 {avg:+.2f}% vs 上证 "
                f"{sh_pct:+.2f}%（超额 {avg - sh_pct:+.2f}pp）、{neg_cont}/{n} 负延续")
    if t1 and t1.get("n"):
        return (f"今日盘前池为空（冰点守卫·设计行为）→ 以**上一交易日"
                f"（{t1.get('prev_date', '?')}）盘前池**复核：命中 {t1.get('hits', 0)}/"
                f"{t1.get('n', 0)} = {t1.get('hit_rate', 0):.1f}%，均值 {t1.get('avg', 0):+.2f}% vs "
                f"上证 {sh_pct:+.2f}%（超额 **{t1.get('alpha_sh', 0):+.2f}pp**）、"
                f"{t1.get('neg_continuation', 0)}/{t1.get('n', 0)} 负延续 —— "
                f"**该池为上一交易日口径，不代表今日新推荐**")
    return "今日盘前池与 T+1 闭环均无可用样本，不据此调仓"


def _cyb_lead_themes(themes, n=4):
    """创业板 单点独涨日：当日**创业板成长链**强势题材（数据驱动）。

    ⚠️ 2026-11-23 新增（v1.44）: "科创50 单点独涨型"用 `_kc50_lead_themes()`
    筛科创/半导体链题材（v1.42），但**创业板单点独涨的镜像场景**需要自己的
    筛法 —— 2026-11-23 实测当日主线是**人形机器人 39 次 / 41 只涨停**
    （机器人链属创业板/中小盘，不是半导体链），若沿用科创链关键词
    （半导体/芯片/光刻/封测…）会**筛不到任何题材** → 建议里出现
    "需人工确认强势方向"，等于把当天最明确的主线丢掉。

    改为筛**创业板成长链**关键词（机器人/智能/装备/材料/影视/短剧/传媒…），
    筛不到时如实说明，不硬凑。
    """
    kw = ("机器人", "智能", "装备", "材料", "影视", "短剧", "传媒", "元件",
          "汽车", "零部件", "减速器", "传感", "算力", "电子", "消费电子",
          "光伏", "储能", "锂电", "创新药", "医疗", "军工")
    hits = [t for t in (themes or []) if any(k in str(t) for k in kw)]
    if hits:
        return " / ".join(hits[:n])
    return "（当日题材热度榜未识别到明确的创业板成长链题材，需人工确认强势方向）"


def classify_market_feature(market_avg, sh_pct, cyb_pct, kc50_pct, gap_rows,
                            other_5_avg=None, other_idx_pcts=None,
                            industry=None):
    """按方向区分尾盘急涨/急跌，并覆盖极端情绪及科创单点分化。

    ⚠️ 2026-10-29 新增（v1.32）: **v1.27 第七层**「主板稳态 + 成长方向集体杀跌型」
    此前只在 changelog 里写了检测条件（`kc50_pct < -3.0 and cy_pct < -3.0`），
    **代码从未实现** —— 2026-10-29 实战（创业板 -4.45% / 科创50 -4.27% 双双破 -3%，
    其余 4 指数全部未破 -3%）正好落在这个盲区里，只被判成"极端情绪日（模式⑤）"，
    丢掉了"主板未破 -3%、杀跌集中在成长方向"这个结构性信息。
    按 v1.19「双重满足须双层嵌套」原则，与模式⑤ 同时命中时输出双层标签。

    `other_idx_pcts`: 非成长指数的涨跌幅列表（上证/深证/中小100/沪深300）。
    用于校验"主板稳态"语义 —— 只有其余指数都未破 -3% 才算主板稳态，
    否则是全市场普跌（此时不该叫"主板稳态"）。
    """
    deltas = [row[3] for row in gap_rows]
    max_delta = max(deltas, default=0.0)
    min_delta = min(deltas, default=0.0)
    # v1.27 第七层: 成长双指数集体破 -3%，而主板指数未破 -3%
    growth_collective_dump = (
        kc50_pct < -3.0 and cyb_pct < -3.0
        and (other_idx_pcts is None or all(p >= -3.0 for p in other_idx_pcts))
    )
    if market_avg < -3.0 and min_delta <= -3.5:
        base = "💥 极端情绪日（模式⑤）+ 假突破后尾盘跳水（v1.22第四层）"
    elif market_avg < -3.0:
        base = "💥 极端情绪日（模式⑤）"
    elif max_delta >= 3.5:
        base = "📈 假平稳真急涨型（v1.22第五层）"
    elif min_delta <= -3.5:
        base = "📉 假突破后尾盘跳水型（v1.22第四层）"
    elif growth_collective_dump:
        # v1.27 第七层放在急涨/急跌之后、V型之前：它描述的是**结构**（杀跌集中在
        # 成长方向），不是**时点**（尾盘反转），两者正交。
        base = "📊 主板稳态 + 成长方向集体杀跌型（v1.27第七层）"
    else:
        # ⚠️ 2026-10-21 新增（v1.28）: 单点 V 型反转层
        # 触发条件: 某个指数 14:45→15:00 **跨越零点**（正负号翻转）且 |Δ| >= 2pp，
        # 同时大盘整体为负（其余指数在跌）→ 该指数是当日唯一逆势方向。
        # 与 v1.24 第六层（科创50 单点跳水）是**镜像场景**: 那次是 kc50 独跌，
        # 这次是 kc50 独涨/翻红，v1.14/v1.22/v1.24 六层检测全部落空 →
        # 战报会写"震荡"，掩盖"盘中冰点读数被收盘推翻"的关键信息。
        v_flip = _find_v_flip(gap_rows, market_avg)
        if v_flip:
            direction = "翻红" if v_flip[2] > 0 else "翻绿"
            return (f"🔄 单点V型反转型（{v_flip[0]} 尾盘{direction} {v_flip[3]:+.2f}pp，"
                    f"其余指数普跌）")
        if sh_pct < -1.5 and kc50_pct < -5:
            base = "📉 平稳转急跌型（模式⑦）"
        elif ((kc50_pct < -2.0 and cyb_pct < -1.5 and sh_pct > -0.5)
              or _growth_dump_spread(cyb_pct, kc50_pct, sh_pct)):
            # ⚠️ 2026-11-03 新增（v1.34）: 价差口径并入窄口径（union）。
            # 窄口径用绝对阈值 sh>-0.5 判"主板稳态"，2026-11-03 实测上证 -0.82%
            # 差 0.32pp 落空 → 成长方向被单边绞杀的日子被标成"震荡"。
            # 价差口径看的是**相对强弱**（科创50 相对上证落后 ≥1.5pp），
            # 对"主板小跌 + 成长被杀"的真实结构性分化更稳健。
            base = "📊 主板稳态 + 成长方向杀跌型（结构性分化）"
        elif other_5_avg is not None and kc50_pct < -3.0 and abs(other_5_avg) < 0.5:
            base = "📊 主板稳态 + 科创50单点跳水型"
        elif (cyb_pct >= 2.0 and kc50_pct >= 1.5 and sh_pct < 1.0) or _growth_lead_spread(cyb_pct, kc50_pct, sh_pct):
            base = "📈 成长领涨型（主板滞涨，结构性走强）"
        elif (kc50_pct >= 1.5 and cyb_pct <= 0.0 and other_5_avg is not None
              and (kc50_pct - other_5_avg) >= 1.5):
            # ⚠️ 2026-11-19 新增（v1.42）: **科创50 单点独涨型** —— v1.24
            # 「科创50 单点跳水型」的**镜像场景**，此前**没有对应检测层**。
            # 2026-11-19 实战: 科创50 **+1.83%** / 深证 -0.71% / 创业板 **-0.79%**
            # / 上证 -0.28% / 沪深300 +0.03% —— 四大核心均值仅 +0.01%，
            # v1.14/v1.22/v1.24/v1.28/v1.34 全部检测层落空 → 战报标"➡️ 震荡"，
            # 且建议段写"红利防御领涨"（当日红利实际全线下跌）→ **双重说错话**。
            # 当日题材热度也印证：存储芯片/先进封装/光刻胶/湿电子化学品（半导体链）
            # 霸榜 → 真实结构是"**科创/半导体链单点走强、其余板块普跌**"。
            # 判定（绝对阈值 + 价差口径并用，遵 v1.34 纪律）:
            #   1. 科创50 ≥ +1.5%（绝对强度）
            #   2. 创业板 ≤ 0（未跟上 → 排除"成长整体走强"的普涨日）
            #   3. 科创50 相对其余 5 指数均值领先 ≥ 1.5pp（价差口径）
            base = "📈 科创50 单点独涨型（其余指数普跌，结构性分化）"
        elif _cyb_single_surge(cyb_pct, kc50_pct, other_idx_pcts):
            # ⚠️ 2026-11-23 新增（v1.44）: **创业板 单点独涨型** —— v1.42
            # 「科创50 单点独涨型」的**镜像场景**，此前没有对应检测层。
            # 2026-11-23 实战: 创业板 **+3.08%** / 深证 +1.93% / 中小100 +1.04%
            # / 上证 **+0.15%** / 沪深300 **+0.09%** / 科创50 **-0.26%**
            # —— 创业板单边走强、科创50 翻绿、主板滞涨，属**单一方向（创业板主线）
            # 资金抱团**；v1.31/v1.33/v1.35 的成长领涨检测**全部要求科创50 参与**
            # → 科创50 一翻绿即落空 → 战报标"➡️ 震荡"，丢掉当天最重要的结构。
            base = "📈 创业板 单点独涨型（科创50未同步，主板滞涨，结构性分化）"
        elif _cyb_single_dump(cyb_pct, kc50_pct, other_idx_pcts):
            # ⚠️ 2026-12-04 新增（v1.48）: **创业板 单点独跌型** —— v1.44
            # 「创业板 单点独涨型」的**镜像场景**（下跌方向），此前没有对应层。
            # 2026-12-04 实战: 创业板 **-4.48%** / 科创50 -1.60% / 上证 -1.24%
            # / 深证 -3.03% —— 创业板单点重挫而科创50与主板抗跌；全市场 88/90
            # 板块下跌。v1.14/v1.22/v1.24/v1.27/v1.28/v1.34 全部落空 → 标
            # "震荡偏弱"，丢掉"创业板独跌 + 红利抗跌"这一当天最重要的结构。
            base = "📉 创业板 单点独跌型（科创50未同步，主板抗跌，结构性分化）"
        elif sh_pct > 1.5:
            base = "📈 强势行情"
        elif sh_pct < -1.0:
            base = "📉 震荡偏弱"
        else:
            base = "➡️ 震荡"
    # ⚠️ **2026-12-09 新增（v1.50）**: **板块宽度塌陷层** —— 指数温和但宽度崩了。
    # 此前所有检测层都只看指数 → 2026-12-09 实战（四大均值 -0.33%，但
    # 89 个板块仅 5 个收涨、84 个收跌）被标成"➡️ 震荡"，把"绝大多数板块在跌、
    # 仅被少数权重股托住指数"这一当天最重要的结构整段丢掉。
    # 位置: **放在最外层之后、作为附加限定**，不与模式⑤/急涨急跌争主标签
    # （那些更极端的定性优先），但必须让"震荡"这种 bland 标签被修正。
    _bc = _breadth_collapse_state(industry)
    if _bc and market_avg > -3.0 and "极端情绪日" not in base:
        if base in ("➡️ 震荡", "📉 震荡偏弱"):
            # bland 标签直接替换 —— "震荡"与"84/89 板块下跌"自相矛盾
            base = (f"⚠️ 指数温和但板块宽度塌陷型（仅 {_bc['up']}/{_bc['total']} "
                    f"个板块收涨，{_bc['down']} 个收跌）")
        else:
            base += (f" + 板块宽度塌陷（仅 {_bc['up']}/{_bc['total']} 个板块收涨，"
                     f"{_bc['down']} 个收跌）")
    if growth_collective_dump and "成长方向集体杀跌" not in base:
        # 双层嵌套：模式⑤（外层大盘）+ 第七层（内层结构）
        base += " + 主板稳态·成长方向集体杀跌（v1.27第七层）"
    # ⚠️ **2026-12-14 新增（v1.51）**: **板块宽度普涨层** —— v1.50 塌陷层的
    # **镜像方向**。指数走平 ≠ 市场没涨：2026-12-14 实战四大核心均值仅
    # -0.04%（上证 +0.10% / 科创50 -1.10%），但 **77/89 板块收涨**（86.5%）、
    # 51 只强势股全部涨停 —— 指数只是被半导体链（科创50）拖住。
    # 旧代码输出「➡️ 震荡」，与同屏「板块面**普涨**」自相矛盾。
    # 位置: 与塌陷层对称，同样放在**最外层之后**、不与模式⑤/急涨急跌
    # 争主标签（那些更极端的定性优先）。
    _bd = _breadth_broad_state(industry)
    if _bd and market_avg > -3.0 and "极端情绪日" not in base:
        if base in ("➡️ 震荡", "📉 震荡偏弱"):
            # bland 标签直接替换 —— "震荡"与"77/89 板块普涨"自相矛盾
            # ⚠️ **2026-12-31 新增（v1.60）**: "指数走平"是**写死**的措辞 ——
            # 只在指数真的走平时成立。2026-12-31 实测四大核心均值 **+1.40%**
            # （上证 +0.76% / 深证 +1.68% / 创业板 +1.45% / 科创50 +1.69%），
            # 旧标签仍写「指数走平」→ 与**同屏**打印的指数数字**方向打架**。
            # 修复: 按 market_avg 方向分流（与 v1.53 塌陷层的方向分流对称）。
            if market_avg >= 0.5:
                base = (f"📈 板块面普涨 + 指数同步走强型（{_bd['up']}/{_bd['total']} "
                        f"个板块收涨，仅 {_bd['down']} 个收跌）")
            else:
                base = (f"📊 指数走平但板块面普涨型（{_bd['up']}/{_bd['total']} "
                        f"个板块收涨，仅 {_bd['down']} 个收跌）")
        else:
            base += (f" + 板块面普涨（{_bd['up']}/{_bd['total']} 个板块收涨）")
    return base


def _attr_heading(mode, label):
    """偏差归因标题 —— 避免"④-a 模式④-a …"这样把模式号印两遍。

    ⚠️ **2026-12-31 新增（v1.60）**: `classify_pool_failure_mode()` 返回的
    `mode` 是短码（"④-a"），`label` **自身已带「模式④-a …」前缀** →
    旧渲染 `f"{mode} {label}"` 在**每一份**战报里输出
    「偏差归因：④-a 模式④-a 健康中等命中（跑赢大盘）」，模式号重复。
    纯展示层缺陷（不影响任何判定），但每份战报都会印。
    """
    mode = (mode or "").strip()
    label = (label or "").strip()
    if not mode:
        return label
    if not label:
        return mode
    # label 已自带模式前缀（如"模式④-a …"）→ 不再重复短码
    if label.startswith("模式"):
        return label
    return f"{mode} {label}"


def _alpha_zone(alpha):
    """Alpha 区间描述（数据驱动，v1.34 新增）。

    ⚠️ 旧代码在"模式①"分支硬编码"（中性区间）"字样，与它自己打印的
    Alpha 数值可能自相矛盾 —— 2026-11-03 实测 Alpha **-1.73pp** 被标成
    "中性区间"。措辞必须由数值决定。
    """
    if alpha > 0.5:
        return "正 Alpha"
    if alpha >= 0.0:
        return "中性区间"
    if alpha >= -1.0:
        return "小幅负 Alpha"
    return "显著负 Alpha"


def _theme_group_split(hit_rows, theme_overlap_detail):
    """按"概念级是否持有当日主线题材"把候选池切成两组，返回两组的收益对比。

    ⚠️ 2026-11-11 新增（v1.38）: 判断"题材错配"是不是**主因**，不能只看
    命中只数（theme_overlap_count）—— 必须看**题材命中组 vs 未命中组的收益差**。
    2026-11-11 实战: 候选池 5/10 命中、Alpha -0.55pp，旧代码直接归因
    "模式① 风格切换（题材错配）"；但概念级拆分显示 —— 持有当日主线题材的
    6 只均值 **+2.70%**，未持有的 4 只均值 **-4.28%**（差 **+6.97pp**），
    **题材选择其实是有效的**；真正拖累来自"昨日 +4% 追高"的延续性失败
    （8/10 负延续、Δ 均值 -4.47pp）。照旧输出"题材错配"等于把**有效的**
    选股能力说成失效 —— 与 v1.35 ④-a 文案自相矛盾属同一类缺陷
    （"说错话但不报错"）。

    返回 dict 或 None（无法拆分时）:
      n_hit / avg_hit: 命中当日主线的只数 / 均值
      n_miss / avg_miss: 未命中的只数 / 均值
      spread: avg_hit - avg_miss（正 = 题材选择有效）
    """
    if not hit_rows or not theme_overlap_detail:
        return None
    codes = {d.get("code") for d in theme_overlap_detail if d.get("code")}
    if not codes:
        return None
    hit_group = [r for r in hit_rows if r[0] in codes]
    miss_group = [r for r in hit_rows if r[0] not in codes]
    if not hit_group or not miss_group:
        return None
    avg_hit = sum(r[3] for r in hit_group) / len(hit_group)
    avg_miss = sum(r[3] for r in miss_group) / len(miss_group)
    return {
        "n_hit": len(hit_group), "avg_hit": avg_hit,
        "n_miss": len(miss_group), "avg_miss": avg_miss,
        "spread": avg_hit - avg_miss,
    }


def _theme_concentration(themes, ct):
    """题材集中度（**单一真源**，v1.47 新增）。

    返回 (max_cnt, total_themes, top_theme)：
      - max_cnt:     当日题材最高频次（涨停股出现次数）
      - total_themes:题材总数（不同题材个数）
      - top_theme:   频次最高的题材名

    ⚠️ 2026-12-01 实战（v1.47）: 「行业今日全貌」段按 `max_cnt < 4`
    决定是否披露"今日无绝对主线"，而「明日观察要点」的三个分支却
    **无条件**写死"**无绝对主线**" / "涨停高度分散" —— 同屏自相矛盾。
    2026-12-01 实测: 题材最高频次 **8 次**（稀土永磁，环比 11-30 **↑8**，
    涨幅榜前二 金属新材料 +3.71% / 小金属 +2.79% 与之印证），全貌段
    按阈值**未**提示无主线，建议段却写"题材最高频次 8 次，**无绝对主线**"
    —— 同一屏既说有主线又说没有主线。

    修复: 判定阈值与措辞全部收敛到本函数，两处共用，结构上不可能再打架。
    """
    counts = {t: int(ct.get(t, 0)) for t in (themes or [])}
    if not counts:
        return 0, 0, None
    top_theme = max(counts, key=lambda k: counts[k])
    return counts[top_theme], len(counts), top_theme


def _main_line_note(themes, ct, hot_count):
    """主线集中度措辞（数据驱动，v1.47 新增）。

    按 v1.43 的既定阈值（最高频次 < 4 → 无绝对主线）生成，与
    「行业今日全貌」段的披露规则**共用同一判定**（`_theme_concentration`）。
    """
    max_cnt, total_themes, top_theme = _theme_concentration(themes, ct)
    if max_cnt <= 0:
        return "今日题材热度数据缺失，无法判断主线强度"
    if max_cnt < 4:
        return (f"全天涨停 {hot_count} 只，题材最高频次仅 **{max_cnt} 次**"
                f"（题材总数 {total_themes}）—— **无绝对主线**，不建议据此追高")
    return (f"全天涨停 {hot_count} 只，题材最高频次 **{max_cnt} 次**"
            f"（{top_theme}，题材总数 {total_themes}）—— "
            f"**有相对主线**（{top_theme}），集中度有限，不宜追高")


def _pool_chase_evidence(hit_rows):
    """候选池是否**确有追高成分**（v1.54 新增，单一真源）。

    ⚠️ 2026-12-17 实战（v1.54）: 「追高」是**归因结论**，必须**先验证据**
    再断言 —— 本模块其它分支统一把 baseline **≥ +4%** 当作追高门槛
    （② / ⑧ / ⑩-h / ⑩-i），而「模式①* 追高延续性失败」却**无条件**写死
    「追高」二字：2026-12-17 实测候选池 baseline 区间仅 **+1.03%~+1.97%**
    （均值 +1.51%，**没有任何一只**达到追高门槛）→ 标签与它自己打印的
    baseline/Δ 数字**同屏打架**（"说错话但不报错"家族）。

    判定: 池内存在**昨日涨幅 ≥ +3%** 的标的（均值达标或单只达标即可）
    —— +3% 是本模块追高相关分支的**下界**（+4%/+5% 均在此之上）。
    """
    if not hit_rows:
        return {"chase": False, "avg": 0.0, "max": 0.0, "min": 0.0, "n": 0}
    base = sorted(float(r[2]) for r in hit_rows)
    avg = sum(base) / len(base)
    return {"chase": bool(avg >= 3.0 or base[-1] >= 3.0),
            "avg": avg, "max": base[-1], "min": base[0], "n": len(base)}


def _chase_band_hint(hit_rows):
    """「回避」条里的**昨日涨幅区间**（数据驱动，v1.45 新增）。

    ⚠️ 2026-11-25 新增（v1.45）: 模式⑤ 分支写死「回避：昨日涨幅3%-5%的
    追高标的」—— 那是某个历史快照的区间，**与当日候选池无关**。
    2026-11-25 实测当日候选池 baseline 均值仅 **+2.88%**（+1.94% / +3.82%），
    与写死的 3%-5% 区间并不重合 → 用户按该区间回避，会漏掉池子里
    **+3.82% 的那一只**（当日 -8.95%，正是最该回避的）。

    改为按**当日候选池真实 baseline** 给出区间（无池时如实说明）。

    ⚠️ **2026-12-17 修订（v1.54）**: 旧实现**无条件**把 baseline 区间称作
    「**追高**标的」，并在池内**没有追高成分**时也照说 —— 2026-12-17 实测
    候选池 baseline 仅 **+1.03%~+1.97%**（**无一只**达到 +3% 门槛），旧文案
    输出「回避 昨日涨幅 +1.03%~+1.97% 一线的**追高标的**」—— 该区间**覆盖
    了池内全部标的**（含今日涨停的 603051 鹿山新材 baseline +1.31%、
    002268 电科网安 +1.50%），用户按此"回避"会把**当日最强的两只**一起
    回避掉，**建议与数据自相矛盾**。

    修复: 有追高成分 → 给"追高标的"区间；无追高成分 → 如实说明并改为点名
    **今日延续性最差**的标的（真正的回避对象）。

    ⚠️ **2026-12-18 修订（v1.55）**: v1.54 只修好了「**无**追高成分」那一支
    （池内无一只达 +3% 门槛 → 点名回吐最大的标的）。但「**有**追高成分」
    这一支仍然直接给出**池内 baseline 的全区间 min~max** —— 2026-12-18
    实测候选池 baseline 区间 **+1.74%~+4.83%**（**9/10 只**在 +1.74~+1.97%，
    仅 603370 华新精科一只达 +4.83%），而当日**唯一上涨**的 002149 西部材料
    baseline **+1.94%** 恰落在区间内 → 旧文案输出「回避 昨日涨幅
    **+1.74%~+4.83%** 一线的追高标的」→ 用户按此"回避"会把**当日唯一的赢家**
    一起回避掉 —— 与 v1.54 明令禁止的「回避区间若覆盖全池，等于劝用户避开
    自己的赢家」**完全同型**（只是分支不同）。

    修复: 区间仍按**当日真实 baseline** 给出（v1.45 纪律不变），但若该区间
    覆盖了池内**今日上涨**的标的，必须**显式把它们排除出回避范围**并点名，
    避免"建议与同屏数据自相矛盾"。
    """
    if not hit_rows:
        return "昨日涨幅居前的追高标的（当日候选池为空，无具体区间可参照）"
    ev = _pool_chase_evidence(hit_rows)
    if not ev["chase"]:
        # 池内无追高成分 → "回避昨日涨幅区间"会覆盖全池（含今日强势股），
        # 改为点名今日真正回吐最多的标的。
        worst = sorted(hit_rows, key=lambda r: r[4])[:2]
        names = "、".join(f"{r[0]} {r[1]}（Δ {r[4]:+.2f}pp）" for r in worst)
        return (f"今日回吐最大的标的：{names}"
                f"（池内昨日涨幅最高仅 {ev['max']:+.2f}%，**无追高成分**）")
    base = sorted(float(r[2]) for r in hit_rows)
    lo, hi = base[0], base[-1]
    band = (f"昨日涨幅约 {hi:+.2f}% 一线" if hi - lo < 0.5
            else f"昨日涨幅 {lo:+.2f}%~{hi:+.2f}% 一线")
    # ⚠️ v1.55: 该区间按构造**覆盖池内全部标的**（min~max），因此池内**今日
    # 上涨**的标的必然落在区间内 → 用户按此"回避"会把自己的赢家一起回避掉。
    # 必须显式点名排除，否则建议与同屏表格自相矛盾。
    winners = [r for r in hit_rows if float(r[3]) > 0]
    if winners:
        wnames = "、".join(f"{r[0]} {r[1]} {float(r[3]):+.2f}%" for r in winners)
        return f"{band}的追高标的（今日上涨的 {wnames} **不在此列**）"
    return f"{band}的追高标的"


def _defensive_direction_crash_day(industry):
    """极端杀跌日：**当日真正收涨**的板块（数据驱动）。

    ⚠️ 2026-11-25 新增（v1.45）: v1.43 给"假突破后尾盘跳水型"分支补了
    "防御方向"第 3 条（用 `_defensive_strong_industries()`），但**同族的
    "模式⑤ 极端情绪日 + 尾盘跳水"分支没有补** —— 而后者恰是杀跌最猛
    （四大核心均值 -3.65%、科创50 -5.12%）的日子，更需要防御方向。

    更根本的问题: `_defensive_strong_industries()` 只按**红利关键词**
    （银行/保险/证券/白酒/贵金属/煤炭/石油…）筛涨幅榜。2026-11-25 实测
    全市场仅 **4/90 板块收涨**，且是 **医药商业 +0.87% / 旅游及酒店
    +0.58% / 中药 +0.44% / 零售 +0.32%** —— 全是**消费医药链**，
    **一个红利关键词都没命中** → 红利防御 helper 会说"未见红利防御领涨"，
    而**当日真正逆势的方向（消费医药）被整段丢掉**。

    本 helper 直接取**涨幅榜里真正为正**的板块（涨幅榜按降序，
    截断只会切掉负数，故正数个数 = 全市场收涨板块数），并如实披露
    收涨板块的稀少程度（普跌日的"抗跌"往往微弱到不可依赖）。
    """
    ind = industry or {}
    top = ind.get("top") or []
    total = ind.get("total") or ind.get("universe") or len(top)
    up = [r for r in top if float(r.get("change_pct", 0)) > 0]
    # ⚠️ 2026-12-01 新增（v1.47）: 收涨板块数必须取**全量**统计。
    # 旧代码从 `top`（前 top_n 名切片）反推 → 当收涨板块数 > top_n 时
    # **少报**（2026-12-01 实测真实 18/90，切片只数到 10 → 战报写
    # "收涨板块 10/90"）。数据层已提供全量 up_boards，优先用它；
    # 数据层缺失时（旧契约/测试夹具）才回退到切片口径并如实标注。
    _up_total = ind.get("up_boards")
    _count_exact = _up_total is not None
    if not _count_exact:
        _up_total = len(up)
    if not up:
        return ("全市场无板块收涨（涨幅榜首位也为负）—— 今日**无抗跌方向**可言，"
                "以空仓/极低仓位应对，别硬凑防御盘")
    names = " / ".join(f"{r['name']} {r['change_pct']:+.2f}%" for r in up[:4])
    _cnt_txt = f"{_up_total}/{total}" if _count_exact else f"{_up_total}/{total}（按涨幅榜切片估算）"
    if _up_total <= 4:
        return (f"全市场仅 **{_cnt_txt}** 个板块收涨（{names}）—— "
                "抗跌方向仅此一线且涨幅微弱，**不构成有效防御**，勿把它当避险主线")
    return (f"收涨板块 {_cnt_txt} 个，抗跌方向：{names} —— "
            "仅作观察，不宜重仓")


def _single_stock_drag(hit_rows, threshold_pct=-7.0, min_pp=1.0):
    """找出"**单只标的独力拖累**"的证据（若有）。

    ⚠️ 2026-11-20 新增（v1.43）: 当日实战出现一种旧速查表覆盖不到的结构 ——
    候选池整体均值被**一只跌停股**单点拉低，把"池子整体抗跌"讲成了
    "高Beta分化 + 题材错配"。2026-11-20 实测: 10 只整体均值 -0.79%，
    但剔除张江高科（-10.01%）后其余 9 只均值 **+0.23%**（差 +1.02pp）
    → 真正的结构是"**单只跌停拖累**，其余标的相对抗跌"，不是题材错配。

    返回 (code, name, pct, avg_without, avg_with) 或 None:
      code/name/pct  —— 独力拖累的那只
      avg_without   —— 剔除它之后的池子均值
      avg_with      —— 原始池子均值
    """
    if not hit_rows or len(hit_rows) < 5:
        return None
    total = sum(r[3] for r in hit_rows)
    n = len(hit_rows)
    worst = min(hit_rows, key=lambda r: r[3])
    if float(worst[3]) > threshold_pct:
        return None
    avg_with = total / n
    avg_without = (total - worst[3]) / (n - 1)
    if (avg_without - avg_with) < min_pp:
        return None
    return (worst[0], worst[1], float(worst[3]), avg_without, avg_with)


def _multi_stock_drag(hit_rows, threshold_pct=-7.0, min_pp=1.0, max_draggers=2):
    """找出"**多只**标的集中独力拖累"的证据（若有）。

    ⚠️ **2026-12-15 新增（v1.52）**: `_single_stock_drag()` 只看**最差的一只**，
    且要求剔除它之后均值改善 ≥ 1.0pp —— 2026-12-15 实战：605577 龙版传媒
    **-9.98%**（主板封跌停）+ 002268 电科网安 **-9.44%**（重挫）**两只**同时
    拖累，剔除**单只**只改善 **0.94pp**（< 1.0pp 门槛 → 单只口径**漏报**），
    但剔除**两只**后其余 8 只均值 **+0.47%**（原 -1.57%，改善 **+2.04pp**）
    —— 即池子整体并不弱，**弱在那两只重挫股**。

    漏报后果不是"少说一句"，而是**归因结论说错**：旧代码落进兜底分支，
    把结构讲成"风格切换或低Beta分化"，并用**被拖累股污染过的**组间收益差
    断言"题材选择有效"（命中组 -0.78% vs 未命中组 -1.65%，差 +0.87pp）；
    而**剔除两只拖累股后**，命中组 -0.78% vs 未命中组 +0.65%（差 **-1.43pp**）
    —— **方向相反**，"题材选择有效"的结论其实是拖累股造成的假象。

    与 v1.43 `_single_stock_drag()` 的分工：**单只** vs **多只**（同一族，
    必须成对审 —— v1.49/v1.50/v1.51 教训）。本函数只在**确实存在 ≥2 只**
    重挫股时返回，且要求：
      1. 重挫股数量 ≤ `max_draggers`（默认 2）—— 3 只以上说明是**整体**弱势
         （系统性杀跌），不属于"个别标的独力拖累"，不归本函数；
      2. 剔除后池子均值改善 ≥ `min_pp`；
      3. 池子样本 ≥ 5 只（沿用 v1.43 门槛，避免小样本噪声）。

    返回 (draggers, avg_without, avg_with) 或 None：
      draggers:   [(code, name, pct), ...]（按跌幅从大到小）
      avg_without: 剔除全部拖累股后的池子均值
      avg_with:   原始池子均值
    """
    if not hit_rows or len(hit_rows) < 5:
        return None
    n = len(hit_rows)
    total = sum(r[3] for r in hit_rows)
    avg_with = total / n
    draggers = sorted([r for r in hit_rows if float(r[3]) <= threshold_pct],
                      key=lambda r: r[3])
    if len(draggers) < 2 or len(draggers) > max_draggers:
        return None
    rest = [r for r in hit_rows if r not in draggers]
    if not rest:
        return None
    avg_without = sum(r[3] for r in rest) / len(rest)
    if (avg_without - avg_with) < min_pp:
        return None
    return ([(r[0], r[1], float(r[3])) for r in draggers], avg_without, avg_with)


def _theme_split_verdict(hit_rows, theme_overlap_detail):
    """题材组间收益差的**结论口径**判定 —— 拖累股不得污染比较（v1.52 新增）。

    ⚠️ **2026-12-15 新增（v1.52）**: 组间差（命中主线题材组 vs 未命中组）是
    "题材选择是否有效"的**唯一证据**，但若比较的两组里混着把池子均值砸下去的
    **重挫股**，这个差值就由那几只重挫股决定，而不是由题材决定 ——
    2026-12-15 实测: 命中组 1 只 -0.78% vs 未命中 9 只 -1.65%（差 **+0.87pp**
    → 看起来"题材选择有效"），但未命中组里含 605577 **-9.98%**（主板封跌停）
    与 002268 **-9.44%**（重挫）**两只**；剔除这两只后未命中组 7 只均值
    **+0.65%** → 差值变成 **-1.43pp**，**方向相反** → "题材选择有效"是拖累股
    造成的假象（旧代码据此说错话：把"两只重挫股拖累"讲成"风格切换或低Beta分化"）。

    规则（与 `_multi_stock_drag()` 的门槛配套）:
      1. 拖累股存在且剔除后**结论方向被扭转** → 用**剔除口径**下结论，
         并披露"原始口径差值系拖累股造成、方向相反、不可作为结论依据"；
      2. 拖累股存在但结论方向不变 → 结论仍用**原始口径**（不扰动已验证口径），
         但**必须披露**拖累股（不能藏）；
      3. 无拖累股 → 原始口径（行为不变）。

    返回 dict:
      split:   用于**下结论**的组间差
      raw:     原始口径组间差（None = 无法拆分）
      clean:   剔除拖累股后的组间差（None = 剔除后无法拆分）
      mdrag:   `_multi_stock_drag()` 结果（None = 无拖累股）
      flipped: 剔除拖累股后**结论方向是否被扭转**
      note:    拖累股**披露文本**（必须进战报）
    """
    raw = _theme_group_split(hit_rows, theme_overlap_detail)
    mdrag = _multi_stock_drag(hit_rows)
    if not mdrag:
        return {"split": raw, "raw": raw, "clean": raw, "mdrag": None,
                "flipped": False, "note": ""}
    clean = _split_excluding_drag(hit_rows, theme_overlap_detail, mdrag[0])
    flipped = bool(raw and clean and (raw["spread"] > 0) != (clean["spread"] > 0))
    dl, avg_wo, avg_w = mdrag
    names = " / ".join(f"{c} {nm} {p:+.2f}%（{_drag_label(c, p)}）" for c, nm, p in dl)
    note = (f"**{len(dl)}只重挫股集中拖累**：{names}；剔除后其余 "
            f"{len(hit_rows) - len(dl)} 只均值 {avg_wo:+.2f}%（原 {avg_w:+.2f}%，"
            f"改善 {avg_wo - avg_w:+.2f}pp）")
    return {"split": clean if flipped else raw, "raw": raw, "clean": clean,
            "mdrag": mdrag, "flipped": flipped, "note": note}


def _split_excluding_drag(hit_rows, theme_overlap_detail, draggers):
    """**剔除拖累股后**重算题材组间收益差。

    ⚠️ 2026-12-15 新增（v1.52）: 题材组间差必须与它所解释的**同一个总体**
    口径一致 —— 若"题材选择有效"的比较里混着把池子均值砸下去的拖累股，
    则该结论是**拖累股造成的假象**（2026-12-15 实测方向相反，见
    `_multi_stock_drag()` 注释）。故拖累股存在时，组间差必须在**剔除后**重算。

    返回 `_theme_group_split()` 同结构或 None。
    """
    codes = {d[0] for d in (draggers or [])}
    if not codes:
        return _theme_group_split(hit_rows, theme_overlap_detail)
    rows = [r for r in hit_rows if r[0] not in codes]
    detail = [d for d in (theme_overlap_detail or []) if d.get("code") not in codes]
    return _theme_group_split(rows, detail)


def _limit_down_threshold(code):
    """该代码所属板块的**跌停幅度**（负数）。

    ⚠️ 2026-12-04 新增（v1.48）: 判定"是否真的跌停"必须按**板块涨跌幅限制**，
    不能一律用 -10%。主板 ±10% / 创业板·科创板 ±20% / 北交所 ±30%。
    """
    c = str(code or "")
    if c.startswith(("300", "301", "688", "689")):
        return -19.8      # 创业板 / 科创板 20cm
    if c.startswith(("4", "8", "920")):
        return -29.8      # 北交所 30cm
    return -9.8           # 主板 10cm


def _drag_label(code, pct):
    """独力拖累标的的**措辞**（数据驱动，v1.48 新增）。

    ⚠️ 2026-12-04 实战: 旧代码在归因标签里**写死"跌停"**，但
    `_single_stock_drag()` 的阈值是 **-7%** —— 于是 -8.29% 这类
    "深度杀跌但并未封跌停"的标的被说成"跌停"（2026-12-04 实测
    603109 神驰机电 **-8.29%**，主板跌停应为 -10.00%）→ **事实性错误**，
    且与同屏正文"单只标的独力杀跌"打架（说错话但不报错家族）。

    修复: 按**该股所属板块的跌停幅度**判定，未封跌停则如实说"重挫"。
    """
    return "跌停" if float(pct) <= _limit_down_threshold(code) else "重挫"


def _full_theme_hit_verdict(hit_rows, theme_overlap_detail, theme_overlap_count):
    """**全池命中主线题材**时的归因口径（v1.57 新增，单一真源）。

    ⚠️ **2026-12-28 实战（v1.57）**: `_theme_group_split()` 在
    「命中组有、未命中组为空」时返回 **None**（无法拆分）→ 旧代码落到
    `else` 兜底分支，**无条件**写"主因偏题材错配"；而尾部 in_hot 分支
    又按 `_split_tail is None` 追加"**非题材错配**" → **同一段归因同屏
    自相矛盾**（"说错话但不报错"家族，v1.41/v1.47/v1.54 同族）。

    2026-12-28 实测（T+1 池 2/10 命中、均值 -1.86%、baseline 均值 +4.01%、
    概念级主线命中 **10/10**、涨停池 0/10、10/10 负延续）: 旧输出
    「模式① 风格切换 / 边缘归因 —— 主因偏题材错配；… 属题材对但未涨停，
    **非题材错配**」—— 一句话里既说错配又说不错配。

    真相: **全部**池内标的都持有当日主线题材 → **题材错配根本无从谈起**
    （未命中组为空），真正拖累是**昨日强势股追高的延续性失败**
    （baseline 均值 +4.01%、10/10 负延续、Δ 均值 -5.87pp）。

    本函数只在「**全池命中**且**组间差不可拆**」时返回结论，
    否则返回 None（交回原有分支）。

    返回 dict 或 None:
      label: 归因标签
      attr:  归因正文
    """
    if not hit_rows or not theme_overlap_detail:
        return None
    n = len(hit_rows)
    if theme_overlap_count < n:
        return None
    codes = {d.get("code") for d in theme_overlap_detail if d.get("code")}
    if not codes:
        return None
    hit_group = [r for r in hit_rows if r[0] in codes]
    miss_group = [r for r in hit_rows if r[0] not in codes]
    if miss_group:
        # 组间差可拆 → 走原有的 spread 口径，不适用本分支
        return None
    if not hit_group:
        return None
    return {"n": n, "hit_group": hit_group,
            "avg_hit": sum(r[3] for r in hit_group) / len(hit_group)}


def _full_theme_hit_attr(hit_rows, positives, avg, alpha, baseline_avg, neg_cont,
                         full_info, alpha_zone_fn):
    """全池命中主线题材时的**标签 + 归因正文**（v1.57）。

    ⚠️ 与 v1.54 的 `_pool_chase_evidence()` 同纪律 —— 「追高」必须**先验证据**
    再断言；「非题材错配」在**全池命中**时是**结构性事实**（未命中组为空，
    题材错配无从谈起），不是需要组间差验证的结论。

    返回 (mode_key, label, attr_text)。
    """
    n = len(hit_rows)
    ev = _pool_chase_evidence(hit_rows)
    delta_avg = avg - baseline_avg
    if ev["chase"] and delta_avg < 0:
        mode, label = "①*", "模式①* 追高延续性失败（全池持有主线题材，非题材错配）"
        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                f"Alpha {alpha:+.2f}pp（{alpha_zone_fn(alpha)}）—— "
                f"**全池 {n}/{n} 持有当日主线题材**（未命中组为空，组间差不可拆）"
                f"→ **主因不是题材错配**；实际拖累是昨日强势股追高的延续性失败"
                f"（baseline 均值 {baseline_avg:+.2f}%，区间 {ev['min']:+.2f}%~"
                f"{ev['max']:+.2f}%，{neg_cont}/{n} 负延续、Δ 均值 {delta_avg:+.2f}pp）")
    elif ev["chase"]:
        mode, label = "①*", "模式①* 题材全覆盖（追高未兑现，Δ 均值未转负）"
        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                f"Alpha {alpha:+.2f}pp（{alpha_zone_fn(alpha)}）—— "
                f"**全池 {n}/{n} 持有当日主线题材**（未命中组为空）→ "
                f"**主因不是题材错配**；池内确有追高成分"
                f"（baseline 均值 {baseline_avg:+.2f}%），"
                f"但 **Δ 均值 {delta_avg:+.2f}pp 未转负** —— 不是追高延续性失败")
    else:
        mode, label = "①*", "模式①* 题材全覆盖（非题材错配，池内无追高成分）"
        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                f"Alpha {alpha:+.2f}pp（{alpha_zone_fn(alpha)}）—— "
                f"**全池 {n}/{n} 持有当日主线题材**（未命中组为空）→ "
                f"**主因不是题材错配**；池内 baseline 均值仅 {baseline_avg:+.2f}%"
                f"（区间 {ev['min']:+.2f}%~{ev['max']:+.2f}%，**无追高成分**）、"
                f"Δ 均值 {delta_avg:+.2f}pp、{neg_cont}/{n} 负延续 —— "
                f"**不是追高延续性失败**")
    return mode, label, attr


def classify_pool_failure_mode(hit_rows, avg, positives, negatives, avg_pos, avg_neg,
                               sh_pct, market_avg, market_feature="",
                               tail_dive=False, in_hot_count=0, hot_count=0,
                               theme_overlap_count=0, theme_overlap_detail=None):
    """候选池失败模式判定 —— 八态速查表 + ⑩ 系列（v1.32 新增）。

    返回 (mode_key, label, attribution_text) 或 (None, None, None)。

    ⚠️ 2026-11-10 新增参数（v1.37）:
      theme_overlap_count: 候选池中**概念级**持有当日 Top 题材的只数
        （东财 F10 概念 ∩ 当日主线题材）。⚠️ 这与 `in_hot_count`（进入同花顺
        **涨停池**的只数）是**两个不同口径** —— 旧代码用 in_hot_count==0 断言
        "题材完全错配"，在"题材对但票没涨停"的日子会输出**事实错误**的归因。
        详见函数体内 v1.37 注释。
      theme_overlap_detail: [{code, themes:[...]}, ...]，用于列出命中详情。

    判定依据（references/candidate-pool-failure-modes.md 八态速查表 +
    ⑩-a..⑩-g 子类）：

      命中率 ≤ 20%  → 均值 < -3% ? (baseline > +4% → ② 追高杀跌 / < +2% → ⑤ 系统性崩盘)
      命中率 20-40% → 均值 -2%~-3% + baseline +5~+7% → ⑦
                    → 均值 -1%~-2% + baseline +4~+5% + 正负差距 ≥10pp → ⑧
                    → 均值 < -3% + baseline > +4% → ⑩-h（v1.32 新增）
      命中率 40-60% → Alpha ≈ 0 → ①/⑥ ; Alpha 显著负 → ⑥
      命中率 ≥ 60%  → Alpha > 0.5pp → ④-a ; 0~0.5pp → ④-b

    ⚠️ 2026-10-29 实战新增 **模式 ⑩-h**：「极端情绪日 + 昨日+5%追高 +
    全天单边杀跌（无尾盘跳水）」。原八态速查表的 20-40% 命中率分支只覆盖
    均值 -2%~-3%（模式⑦）与 -1%~-2%（模式⑧），**没有覆盖均值破 -3% 的情形**；
    而 ⑩-f/⑩-g 两条新模式又都是 **0% 命中**，也覆盖不到 1/4 命中。
    2026-10-29 实战正好落在这个空档：命中率 25%（1/4）+ 均值 -4.03%（破 -3%）
    + baseline 全部 +4.62%~+4.99%（昨日+5% 追高）+ 大盘极端情绪日，
    且 **14:45→15:00 最大时点差仅 0.20pp**（杀跌全天发生、盘中已同步杀跌，
    与模式⑦/⑩-c/⑩-f 的"尾盘跳水"机制完全不同）。

    `in_hot_count`: 候选池中进入今日同花顺强势股/涨停池的只数（题材主线命中数）。
    `tail_dive`: 14:45→15:00 是否发生 ≥3.5pp 的尾盘跳水。
    """
    n = len(hit_rows)
    if not n:
        return None, None, None
    hit_rate = len(positives) / n
    alpha = avg - sh_pct
    baseline_avg = sum(r[2] for r in hit_rows) / n
    neg_cont = sum(1 for r in hit_rows if r[4] < 0)
    # ⚠️ **2026-12-30 新增（v1.59）**: 「是否达追高门槛」必须走**单一真源**
    # `_pool_chase_evidence()`（+3% 下界），**不得在归因文案里写死**。
    # 2026-12-30 实战: 候选池 baseline 均值 **+3.91%**（≥+3% → 追高成立），
    # 旧代码在 ⑤ / ⑩-j 三个分支里**硬编码**「（未达追高门槛）」→ 与**同屏**
    # 「明日观察要点」里 `_chase_band_hint()` 输出的「回避…一线的**追高标的**」
    # **直接打架**（说错话但不报错家族）。与 v1.54 同族纪律：归因结论必须有
    # 先验证据，且必须与同屏其它段落用**同一个**判定口径。
    _chase_ev = _pool_chase_evidence(hit_rows)
    _chase_ph = ("已达追高门槛（均值 ≥+3%）" if _chase_ev["chase"]
                 else "未达追高门槛（均值 <+3%）")
    gap = abs(avg_pos) + abs(avg_neg)          # 正负差距
    extreme = market_avg < -3.0                # 大盘极端情绪日（模式⑤）
    small_sample = n < 5                       # v1.19: N<5 置信度低，须降级措辞
    miss_rate = (n - in_hot_count) / n if n else 1.0
    # ⚠️ v1.52: 题材组间差必须排除"重挫股污染"（见 `_theme_split_verdict`）
    _tv = _theme_split_verdict(hit_rows, theme_overlap_detail)
    # ⚠️ **2026-12-17 修订（v1.54）**: `_tv`（v1.52 的 `_theme_split_verdict()`）
    # 此前**算出来却从未被使用** —— 即 v1.52 承诺的「组间收益差必须排除重挫股
    # 污染」**根本没有落地**（v1.47 「承诺的单一真源是死代码」同族缺陷）。
    # 修复: 结论口径统一走 `_tv["split"]`（翻转时用剔除口径，否则原始口径），
    # 且重挫股**必须披露**（不能藏）—— v1.52 规则 2。
    _split_src = _tv["split"]
    # ⚠️ **2026-12-28 新增（v1.57）**: 「全池命中主线题材」（未命中组为空 →
    # 组间差不可拆）的判定。`_split_src` 为 None 时旧代码无条件写"题材错配"，
    # 与尾部 in_hot 分支的"非题材错配"**同屏自相矛盾** → 必须先验证据。
    _full_hit = _full_theme_hit_verdict(hit_rows, theme_overlap_detail,
                                         theme_overlap_count)

    if hit_rate <= 0.20:
        if avg < -3.0:
            if baseline_avg > 4.0:
                mode, label = "②", "模式② 追高杀跌（系统性追高风险）"
                attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%（破 -3%），"
                        f"baseline 均值 {baseline_avg:+.2f}%（昨日强势股追高）—— "
                        f"在大盘杀跌中被系统性绞杀")
            elif extreme:
                # ⚠️ 2026-11-12 修订（v1.39）: 只有**大盘真·极端情绪日**（四大核心
                # 均值 < -3%）才配叫"系统性崩盘"；且 v1.37 之后"题材错配"必须
                # 由证据决定（见下方 theme_overlap 分支），不得写死在标签里。
                mode, label = "⑤", "模式⑤ 系统性崩盘（大盘系统性风险）"
                # ⚠️ 2026-12-30（v1.59）: 「非追高」也是**归因结论**，必须与
                # `_chase_ph` 同一口径 —— baseline 均值 3.0~4.0 时追高**成立**
                # （`_pool_chase_evidence` 阈值 +3%），旧代码仍写死"非追高"
                # → 与同屏「达追高门槛」/「追高标的」打架。
                _not_chase = ("，非追高" if not _chase_ev["chase"]
                              else "，但池内昨日涨幅已过 +3% 追高门槛（追高与系统性风险叠加）")
                attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%，"
                        f"baseline 均值 {baseline_avg:+.2f}%（{_chase_ph}）—— "
                        f"主因是大盘系统性风险（四大核心均值 {market_avg:+.2f}%）{_not_chase}")
            else:
                # ★ v1.39 新模式 ⑩-j —— "⑤" 的**非极端情绪日**变体（2026-11-12 实战:
                # 候选池 2/10 命中、均值 -4.44%、Alpha -3.77pp，但四大核心均值仅
                # -1.01%、科创50 还 +0.73% —— 旧代码落进 ⑤ 分支，标签写死
                # "系统性崩盘（大盘系统性风险 + 题材错配）"，与它自己打印的
                # "主因是大盘系统性风险" + "主线题材命中 8/10…非题材错配" 三处
                # 自相矛盾。大盘没崩 → 池子自己崩 → 主因必须按
                # _theme_group_split 的组间收益差数据分流，不得预判。
                _split = _split_src
                if _split and _split["spread"] > 0:
                    mode, label = "⑩-j", "模式⑩-j 候选池局部崩盘（大盘未崩，题材选择有效、非题材标的拖累）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%（破 -3%）、"
                            f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）；大盘**未崩**"
                            f"（四大核心均值 {market_avg:+.2f}%，未达极端情绪阈值 -3%）—— "
                            f"**非系统性崩盘**；持有当日主线题材的 {_split['n_hit']} 只均值 "
                            f"{_split['avg_hit']:+.2f}%，未命中的 {_split['n_miss']} 只均值 "
                            f"{_split['avg_miss']:+.2f}%（差 {_split['spread']:+.2f}pp）—— "
                            f"题材选择有效，拖累来自**未持有主线**的标的；"
                            f"baseline 均值 {baseline_avg:+.2f}%（{_chase_ph}）、{neg_cont}/{n} 负延续")
                else:
                    _s = (f"持有主线题材的 {_split['n_hit']} 只均值 {_split['avg_hit']:+.2f}%，"
                          f"未命中的 {_split['n_miss']} 只均值 {_split['avg_miss']:+.2f}%"
                          f"（差 {_split['spread']:+.2f}pp）—— 拖累集中在**题材方向本身**"
                          if _split else "题材组拆分样本不足，无法定位拖累方向")
                    # ⚠️ 2026-12-03 修订（v1.47）: 与 v1.38/v1.39/v1.41/v1.42 **同一纪律**
                    # —— "题材方向被集中抛售"是**结论**，必须由组间收益差证据支撑。
                    # 旧代码在此分支**无条件**写死该结论，但当 `_split is None`
                    # （命中组/未命中组有一侧为空 —— 例如候选池全部持有主线题材，
                    # 2026-12-03 实战：3/3 概念级命中、miss_group 为空 → 返回 None）
                    # 时正文恰恰打印的是"题材组拆分样本不足，无法定位拖累方向"，
                    # 而尾部 in_hot 分支还会追加"属题材对但未涨停，非题材错配"
                    # → **标签与正文同屏自相矛盾**（说错话但不报错家族）。
                    # 修复：仅在有证据（_split 存在且 spread<=0）时断言"题材方向被
                    # 集中抛售"；无证据时如实说"拖累方向待定"。
                    if _split:
                        mode, label = "⑩-j", "模式⑩-j 候选池局部崩盘（大盘未崩，题材方向被集中抛售）"
                    else:
                        mode, label = "⑩-j", "模式⑩-j 候选池局部崩盘（大盘未崩，拖累方向待定）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%（破 -3%）、"
                            f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）；大盘**未崩**"
                            f"（四大核心均值 {market_avg:+.2f}%，未达极端情绪阈值 -3%）—— "
                            f"**非系统性崩盘**，是候选池自身被抛售；{_s}；"
                            f"baseline 均值 {baseline_avg:+.2f}%（{_chase_ph}）、{neg_cont}/{n} 负延续")
        else:
            # ⚠️ 2026-11-03 修订（v1.34）: 旧代码硬编码"（中性区间）"字样，
            # 与它自己打印的 Alpha 数值可能自相矛盾（2026-11-03 实测
            # Alpha -1.73pp 却被标成"中性区间"）。改为**数据驱动**。
            if baseline_avg >= 5.0 and avg <= -1.5 and not tail_dive:
                # ★ v1.34 新模式 ⑩-i —— ⑩-h 的"非极端情绪日"变体
                mode, label = "⑩-i", "模式⑩-i 昨日+6%追高 + 成长方向全天单边杀跌（均值未破 -3%）"
                attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%（未破 -3%），"
                        f"baseline 全部为昨日 +5% 以上强势股（均值 {baseline_avg:+.2f}%），"
                        f"{neg_cont}/{n} 负延续、Δ 均值 {avg - baseline_avg:+.2f}pp；"
                        f"杀跌全天发生、盘中已同步（14:45→15:00 无 ≥3.5pp 尾盘跳水）—— "
                        f"主因是**昨日强势股追高**在成长方向单边杀跌中被反向兑现")
            else:
                # ⚠️ 2026-11-16 修订（v1.41）: 与 v1.38 同一纪律 —— **"题材错配"
                # 必须先验证据再断言**。旧代码在此分支无条件写"主因偏题材错配"，
                # 而尾部 in_hot 分支紧接着会追加"属**题材对但未涨停**，非题材错配"
                # → 同一段归因**同屏自相矛盾**（说错话但不报错家族）。
                # 2026-11-16 实战（T+1 池 1/10 命中、均值 -2.65%、baseline 均值
                # +3.73% 全部为昨日 +3.2~+4.7% 强势股、10/10 负延续）：概念级拆分
                # 显示命中主线 4 只均值 -0.77% vs 未命中 6 只 -3.91%（差 +3.14pp）
                # → **题材选择是有效的**，真正拖累是昨日强势股追高的延续性失败。
                _split = _split_src
                if _split and _split["spread"] > 0:
                    # ⚠️ **2026-12-17 修订（v1.54）**: 与上方 40-60% 分支
                    # **同族**的证据门控 —— 「追高」必须**先验证据**再断言
                    # （本模块统一门槛: baseline ≥ +3%/+4%）。
                    _ev = _pool_chase_evidence(hit_rows)
                    _delta_avg = avg - baseline_avg
                    if not _ev["chase"]:
                        mode, label = "①*", "模式①* 题材选择有效（非题材错配，池内无追高成分）"
                        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                                f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）—— "
                                f"**题材选择有效**：命中当日主线题材的 {_split['n_hit']} 只均值 "
                                f"{_split['avg_hit']:+.2f}%，未命中的 {_split['n_miss']} 只均值 "
                                f"{_split['avg_miss']:+.2f}%（差 {_split['spread']:+.2f}pp），"
                                f"**主因不是题材错配**；池内 baseline 均值仅 {baseline_avg:+.2f}%"
                                f"（区间 {_ev['min']:+.2f}%~{_ev['max']:+.2f}%，**无追高成分**）、"
                                f"Δ 均值 {_delta_avg:+.2f}pp、{neg_cont}/{n} 负延续 —— "
                                f"**不是追高延续性失败**")
                    elif _delta_avg >= 0:
                        mode, label = "①*", "模式①* 题材选择有效（追高未兑现，Δ 均值未转负）"
                        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                                f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）—— "
                                f"**题材选择有效**：命中当日主线题材的 {_split['n_hit']} 只均值 "
                                f"{_split['avg_hit']:+.2f}%，未命中的 {_split['n_miss']} 只均值 "
                                f"{_split['avg_miss']:+.2f}%（差 {_split['spread']:+.2f}pp），"
                                f"**主因不是题材错配**；池内确有追高成分"
                                f"（baseline 均值 {baseline_avg:+.2f}%），"
                                f"但 **Δ 均值 {_delta_avg:+.2f}pp 未转负** —— "
                                f"**不是追高延续性失败**（追高部分已兑现）")
                    else:
                        mode, label = "①*", "模式①* 追高延续性失败（题材选择有效，非题材错配）"
                        attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                                f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）—— "
                                f"**题材选择有效**：命中当日主线题材的 {_split['n_hit']} 只均值 "
                                f"{_split['avg_hit']:+.2f}%，未命中的 {_split['n_miss']} 只均值 "
                                f"{_split['avg_miss']:+.2f}%（差 {_split['spread']:+.2f}pp），"
                                f"**主因不是题材错配**；实际拖累是昨日强势股追高的延续性失败"
                                f"（baseline 均值 {baseline_avg:+.2f}%，{neg_cont}/{n} 负延续、"
                                f"Δ 均值 {_delta_avg:+.2f}pp）")
                elif _split:
                    # 题材命中组跑输 → 拖累**在题材方向本身**，而非"选错了别的题材"。
                    mode, label = "①", "模式① 风格切换 / 边缘归因"
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                            f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）—— "
                            f"主线题材命中组 {_split['avg_hit']:+.2f}% 跑输未命中组 "
                            f"{_split['avg_miss']:+.2f}%（差 {_split['spread']:+.2f}pp），"
                            f"主因是**题材方向本身被抛售**"
                            f"（baseline 均值 {baseline_avg:+.2f}%，{neg_cont}/{n} 负延续）")
                elif _full_hit:
                    # ⚠️ **2026-12-28 修订（v1.57）**: `_split` 为 None **且**
                    # **全池命中主线题材**（未命中组为空 → 组间差不可拆）时，
                    # 旧代码无条件写"主因偏题材错配" → 与尾部 in_hot 分支追加的
                    # "**非题材错配**" **同屏自相矛盾**（v1.41/v1.47/v1.54 同族）。
                    # 真相: 全池命中 → **题材错配无从谈起**，真实拖累要看追高证据。
                    mode, label, attr = _full_theme_hit_attr(
                        hit_rows, positives, avg, alpha, baseline_avg, neg_cont,
                        _full_hit, _alpha_zone)
                else:
                    mode, label = "①", "模式① 风格切换 / 边缘归因"
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                            f"Alpha {alpha:+.2f}pp（{_alpha_zone(alpha)}）—— 主因偏题材错配")
    elif hit_rate <= 0.40:
        if avg < -3.0 and baseline_avg > 4.0:
            # ★ v1.32 新模式 ⑩-h
            mode, label = "⑩-h", "模式⑩-h 极端情绪日 + 昨日+5%追高 + 全天单边杀跌"
            mech = ("杀跌全天发生、盘中已同步（14:45→15:00 无 ≥3.5pp 尾盘跳水）"
                    if not tail_dive else "尾盘再度跳水")
            attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%（破 -3%），"
                    f"baseline 全部为昨日 +4% 以上强势股（均值 {baseline_avg:+.2f}%），"
                    f"{neg_cont}/{n} 负延续、Δ 均值 {avg - baseline_avg:+.2f}pp；"
                    f"{mech} —— 主因是**昨日强势股追高**在大盘极端情绪日被反向兑现")
        elif -3.0 < avg <= -2.0 and baseline_avg >= 5.0:
            mode, label = "⑦", "模式⑦ 昨日+6%追高 + 大盘平稳转急跌"
            attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%，"
                    f"baseline 均值 {baseline_avg:+.2f}%（昨日+5~+7% 强势股）—— "
                    f"追高 + 大盘急跌双层绞杀")
        elif -2.0 <= avg <= -1.0 and baseline_avg >= 4.0 and gap >= 10.0:
            mode, label = "⑧", "模式⑧ 昨日+5%追高 + 高Beta个股分化 + 题材错配"
            attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                    f"正负差距 {gap:.2f}pp（高Beta分化）、baseline 均值 {baseline_avg:+.2f}%"
                    f"（昨日+5% 强势股）—— 内部分化 + 追高延续性失败")
        else:
            # ⚠️ 2026-11-20 修订（v1.43）: 本兜底分支此前**无条件写死**
            # "题材错配混合"，而尾部 in_hot 分支会按 _theme_group_split 的
            # 组间收益差追加"属题材对但未涨停，非题材错配" → **同屏自相矛盾**
            # （标签说错配、正文说非错配）。这与 v1.38（模式①）/ v1.42（模式⑥）
            # 已修的分支是**同一个纪律**，只是本分支被漏掉了。
            # 2026-11-20 实战: 4/10 命中、均值 -0.79%、Alpha +0.44pp、
            # 正负差距 3.98pp（低分化）、baseline 均值 +0.89%（无追高），
            # 概念级拆分显示命中主线题材的 2 只均值 -0.68% vs 未命中 8 只
            # -0.82%（差 **+0.15pp** → 题材选择有效）→ **不是题材错配**；
            # 真正结构是**单只跌停股独力拖累**（张江高科 -10.01%，剔除后
            # 其余 9 只均值 +0.23%）。
            _split_c = _split_src
            _drag = _single_stock_drag(hit_rows)
            if _split_c and _split_c["spread"] > 0:
                # 题材命中组跑赢 → 题材选择有效，不得断言"题材错配"。
                if _drag:
                    # ⚠️ 2026-12-04 修订（v1.48）: "跌停"改为**数据驱动**
                    # （`_drag_label()` 按该股所属板块的跌停幅度判定）。
                    # 旧标签**写死"跌停"**，但拖累阈值是 -7% —— 2026-12-04
                    # 实测 603109 神驰机电 **-8.29%**（主板跌停应为 -10.00%）
                    # 被说成"跌停"，与同屏正文的"独力杀跌"打架。
                    mode, label = "①/⑥*", (
                        f"模式①/⑥* 防御属性抗跌 + 单只{_drag_label(_drag[0], _drag[2])}"
                        "独力拖累（题材选择有效，非题材错配）")
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                            f"Alpha {alpha:+.2f}pp、正负差距 {gap:.2f}pp（低分化）、"
                            f"baseline 均值 {baseline_avg:+.2f}%（无追高）—— "
                            f"**题材选择有效**：命中当日主线题材的 {_split_c['n_hit']} 只均值 "
                            f"{_split_c['avg_hit']:+.2f}%，未命中的 {_split_c['n_miss']} 只均值 "
                            f"{_split_c['avg_miss']:+.2f}%（差 {_split_c['spread']:+.2f}pp），"
                            f"**主因不是题材错配**；真正拖累是**单只标的独力杀跌** —— "
                            f"{_drag[0]} {_drag[1]} {_drag[2]:+.2f}%，"
                            f"剔除后其余 {n - 1} 只均值 {_drag[3]:+.2f}%"
                            f"（原 {_drag[4]:+.2f}%，差 {_drag[3] - _drag[4]:+.2f}pp）")
                else:
                    mode, label = "①/⑥*", ("模式①/⑥* 风格切换或低Beta分化"
                                           "（题材选择有效，非题材错配）")
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                            f"Alpha {alpha:+.2f}pp、正负差距 {gap:.2f}pp —— "
                            f"**题材选择有效**：命中当日主线题材的 {_split_c['n_hit']} 只均值 "
                            f"{_split_c['avg_hit']:+.2f}%，未命中的 {_split_c['n_miss']} 只均值 "
                            f"{_split_c['avg_miss']:+.2f}%（差 {_split_c['spread']:+.2f}pp），"
                            f"**主因不是题材错配**")
            else:
                if _full_hit:
                    # ⚠️ v1.57: 全池命中 → 组间差不可拆 → 不得断言"题材错配混合"
                    mode, label, attr = _full_theme_hit_attr(
                        hit_rows, positives, avg, alpha, baseline_avg, neg_cont,
                        _full_hit, _alpha_zone)
                else:
                    mode, label = "①/⑥", "模式①/⑥ 风格切换或高Beta+题材错配混合"
                    attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                            f"Alpha {alpha:+.2f}pp、正负差距 {gap:.2f}pp")
                if _drag and not _full_hit:
                    attr += (f"；同时存在**单只标的独力拖累**（{_drag[0]} {_drag[1]} "
                             f"{_drag[2]:+.2f}%，剔除后其余 {n - 1} 只均值 "
                             f"{_drag[3]:+.2f}%）")
    elif hit_rate <= 0.60:
        if alpha <= -1.0:
            # ⚠️ 2026-11-19 修订（v1.42）: 与 v1.38/v1.39/v1.41 **同一纪律** ——
            # "题材错配"必须**先验证据再断言**。旧代码在此分支无条件写死
            # "模式⑥ 高Beta个股分化 + 题材错配混合"，而尾部的 in_hot 分支会按
            # _theme_group_split 的组间收益差追加"属题材对但未涨停，非题材错配"
            # → 同一段归因**同屏自相矛盾**（标签说错配、正文说非错配）。
            # 2026-11-19 实战: 2/4 命中、均值 -1.77%、Alpha -1.49pp、正负差距
            # 8.16pp（典型高Beta分化），但概念级拆分显示命中当日主线题材的
            # 002983 均值 +2.18% vs 未命中 3 只均值 -3.09%（差 **+5.27pp**）
            # → **题材选择有效**，真正拖累是高Beta个股分化 + 昨日强势股延续性
            # 失败，**不是题材错配**。标签必须随证据走。
            _split6 = _split_src
            if _full_hit:
                # ⚠️ v1.57: 全池命中主线题材 → 组间差不可拆 → **不得断言题材错配**
                mode, label, attr = _full_theme_hit_attr(
                    hit_rows, positives, avg, alpha, baseline_avg, neg_cont,
                    _full_hit, _alpha_zone)
            elif _split6 and _split6["spread"] > 0:
                mode, label = "⑥", "模式⑥ 高Beta个股分化（题材选择有效，非题材错配）"
                attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                        f"Alpha {alpha:+.2f}pp（显著负）、正负差距 {gap:.2f}pp —— "
                        f"**题材选择有效**：命中当日主线题材的 {_split6['n_hit']} 只均值 "
                        f"{_split6['avg_hit']:+.2f}%，未命中的 {_split6['n_miss']} 只均值 "
                        f"{_split6['avg_miss']:+.2f}%（差 {_split6['spread']:+.2f}pp），"
                        f"**主因不是题材错配**；实际拖累是高Beta个股分化"
                        f"（正负差距 {gap:.2f}pp）")
            else:
                mode, label = "⑥", "模式⑥ 高Beta个股分化 + 题材错配混合"
                attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                        f"Alpha {alpha:+.2f}pp（显著负）、正负差距 {gap:.2f}pp —— "
                        f"高Beta分化 + 题材错配双层")
        else:
            # ⚠️ 2026-11-11 修订（v1.38）: "题材错配"必须**先验证据**再断言。
            # 旧代码在 40-60% 命中率 + 中性 Alpha 时无条件写"模式① 风格切换
            # （题材错配）"，与它自己打印的"主线题材命中 6/10"同屏打架。
            # 2026-11-11 实战: 概念级拆分显示题材命中组 +2.70% vs 未命中组
            # -4.28%（差 +6.97pp）→ **题材选择是有效的**，真正的拖累是
            # "昨日+4%追高"（baseline≥4.4% 组 -2.83% vs 低位组 +2.64%）。
            # 断言"题材错配"会把**有效的**选股能力说成失效 → 必须按数据分流。
            _split = _split_src
            _theme_effective = bool(_split and _split["spread"] > 0)
            if _split and _split["spread"] > 0:
                # 题材命中组跑赢未命中组 → 题材选择有效，不是错配主因。
                # ⚠️ **2026-12-17 修订（v1.54）**: 旧代码在此**无条件**写死
                # 「模式①* **追高延续性失败**」—— 「追高」是**归因结论**，必须
                # **先验证据**再断言（本模块其它分支统一用 baseline ≥ +4%）。
                # 2026-12-17 实测: 候选池 baseline 区间仅 **+1.03%~+1.97%**
                # （均值 +1.51%，**无一只**达到追高门槛）、Δ 均值 **+0.20pp**
                # （**为正** → 延续性并未失败）→ 标签与它自己打印的 baseline/Δ
                # 数字**同屏打架**，且把一个「跑赢 +1.88pp」的好结果说成"失败"。
                # 修复: 按**真实 baseline** 与 **Δ 符号**分流措辞。
                _ev = _pool_chase_evidence(hit_rows)
                _delta_avg = avg - baseline_avg
                if not _ev["chase"]:
                    mode, label = "①*", "模式①* 题材选择有效（非题材错配，池内无追高成分）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp"
                            f"（{_alpha_zone(alpha)}）—— **题材选择有效**：命中当日主线题材的 "
                            f"{_split['n_hit']} 只均值 {_split['avg_hit']:+.2f}%，"
                            f"未命中的 {_split['n_miss']} 只均值 {_split['avg_miss']:+.2f}%"
                            f"（差 {_split['spread']:+.2f}pp），**主因不是题材错配**；"
                            f"池内 baseline 均值仅 {baseline_avg:+.2f}%"
                            f"（区间 {_ev['min']:+.2f}%~{_ev['max']:+.2f}%，**无追高成分**）、"
                            f"Δ 均值 {_delta_avg:+.2f}pp、{neg_cont}/{n} 负延续 —— "
                            f"**不是追高延续性失败**，池子整体"
                            f"{'跑赢' if alpha > 0 else '跑输'}大盘 {alpha:+.2f}pp")
                elif _delta_avg >= 0:
                    mode, label = "①*", "模式①* 题材选择有效（追高未兑现，Δ 均值未转负）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp"
                            f"（{_alpha_zone(alpha)}）—— **题材选择有效**：命中当日主线题材的 "
                            f"{_split['n_hit']} 只均值 {_split['avg_hit']:+.2f}%，"
                            f"未命中的 {_split['n_miss']} 只均值 {_split['avg_miss']:+.2f}%"
                            f"（差 {_split['spread']:+.2f}pp），**主因不是题材错配**；"
                            f"池内确有追高成分（baseline 均值 {baseline_avg:+.2f}%），"
                            f"但 **Δ 均值 {_delta_avg:+.2f}pp 未转负** —— "
                            f"**不是追高延续性失败**（追高部分已兑现）")
                else:
                    mode, label = "①*", "模式①* 追高延续性失败（题材选择有效，非题材错配）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp"
                            f"（{_alpha_zone(alpha)}）—— **题材选择有效**：命中当日主线题材的 "
                            f"{_split['n_hit']} 只均值 {_split['avg_hit']:+.2f}%，"
                            f"未命中的 {_split['n_miss']} 只均值 {_split['avg_miss']:+.2f}%"
                            f"（差 {_split['spread']:+.2f}pp），**主因不是题材错配**；"
                            f"实际拖累是昨日强势股追高（baseline 均值 {baseline_avg:+.2f}%，"
                            f"{neg_cont}/{n} 负延续、Δ 均值 {_delta_avg:+.2f}pp）")
            else:
                if _full_hit:
                    # ⚠️ v1.57: 全池命中 → 组间差不可拆 → 不得断言"题材错配"
                    mode, label, attr = _full_theme_hit_attr(
                        hit_rows, positives, avg, alpha, baseline_avg, neg_cont,
                        _full_hit, _alpha_zone)
                else:
                    mode, label = "①", "模式① 风格切换（题材错配）"
                    attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp"
                            f"（{_alpha_zone(alpha)}）—— 主因是题材错配")
    else:
        if alpha > 0.5:
            mode, label = "④-a", "模式④-a 健康中等命中（跑赢大盘）"
            # ⚠️ 2026-11-05 修订（v1.35）: 旧文案写死"个别标的题材错配"，
            # 与末尾 in_hot_count==0 时追加的"**题材完全错配**"自相矛盾
            # （当日实战 9/10 命中 +1.21pp 却 0/10 进强势股池，两句话同屏打架）。
            # 题材错配度由下方 in_hot 分支按数据生成，此处不再预判。
            attr = (f"候选池 {len(positives)}/{n} 命中、整体均值 {avg:+.2f}%、"
                    f"Alpha {alpha:+.2f}pp —— 策略有效（超额为正）")
        elif alpha >= 0.0:
            mode, label = "④-b", "模式④-b 边缘中等命中（大盘托底但延续性差）"
            attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp（边缘），"
                    f"{neg_cont}/{n} 负延续 —— 表面命中实为大盘托底")
        else:
            mode, label = "③", "模式③ 高Beta个股分化（个股选择问题）"
            attr = (f"候选池 {len(positives)}/{n} 命中、Alpha {alpha:+.2f}pp、"
                    f"正负差距 {gap:.2f}pp —— 主因是个股选择而非系统性")

    # 题材错配度 —— ⚠️ 2026-11-10 修订（v1.37）
    # 旧口径: `in_hot_count == 0` → 直接断言"题材完全错配 —— 所选标的未参与
    # 当日主线"。**这是事实错误**: 同花顺 getharden 是**涨停股池**，
    # in_hot_count == 0 只说明"候选池今天没涨停"，**不能**说明"候选池不属于
    # 当日主线题材"。2026-11-10 实测: 候选池 8 只中 6 只持有当日 #1 题材
    # （人形机器人）与 #3 题材（商业航天），涨停池重合度却是 0/8 ——
    # 旧口径把"题材对但没涨停"误报成"题材完全错配"，且同日战报同时打印
    # "策略有效（超额为正）+3.05pp"，两句自相矛盾。
    # 新口径: 以**概念级主线重合度**（东财 F10 概念 ∩ 当日 Top 题材）为准，
    # 涨停池重合度只作为"当日涨停参与度"的补充口径单独陈述。
    if n:
        theme_overlap_detail = theme_overlap_detail or []
        _hit_themes = sorted({t for d in theme_overlap_detail for t in d.get("themes", [])})
        if theme_overlap_count > 0:
            attr += (f"；**主线题材命中 {theme_overlap_count}/{n}**"
                     f"（概念级口径：{'/'.join(_hit_themes)}）")
            if in_hot_count == 0:
                # ⚠️ 2026-11-16 修订（v1.41）: "非题材错配"是**结论**，不是
                # "题材对但未涨停"的事实延伸 —— 必须先看组间收益差。
                # 若题材命中组反而跑输（spread<=0），说明拖累在题材方向本身，
                # 此时再写"非题材错配"会与本段前面的归因自相矛盾。
                _split_tail = _split_src
                _verdict = ""
                if _split_tail is None or _split_tail["spread"] > 0:
                    _verdict = "，非题材错配"
                else:
                    _verdict = (f"，但题材命中组跑输未命中组 "
                                f"（{_split_tail['avg_hit']:+.2f}% vs "
                                f"{_split_tail['avg_miss']:+.2f}%）")
                _near = [(r[0], r[1], r[3]) for r in hit_rows
                         if float(r[3]) >= 9.5]
                _claim = "题材对但未涨停"
                if _near:
                    _claim = "题材对但未封板"
                attr += (f"；但候选池 {in_hot_count}/{n} 进入今日涨停池"
                         f"（{hot_count} 只涨停）—— 属**{_claim}**{_verdict}")
                # ⚠️ **2026-12-29 修订（v1.58）**: 「未涨停」与同屏表格**打架**。
                # 2026-12-29 实战: 候选池 603112 华翔股份收盘 **+9.98%**
                # （收盘 28.43，涨停价 28.44 —— **差 1 分未封板**），同屏表格
                # 打印「✅ 强势延续 +9.98%」，归因段却写「题材对但**未涨停**」→
                # 用户看到自己当日最强的票被说成"没涨停"，与表格**直接矛盾**
                # （v1.54 刚修完的"建议回避当日最强标的"同族：措辞必须能被
                # 同屏数字反证）。
                # 修复: 逐股核对"涨幅 ≥ 涨停门槛但不在涨停池"的标的 → 改用
                # **「未封板」** 这一准确措辞并**点名**（否则用户无法定位）。
                if _near:
                    _near_txt = " / ".join(
                        f"{c} {nm} {pc:+.2f}%（涨幅达涨停区间但收盘未封板）"
                        for c, nm, pc in _near[:3])
                    attr += (f"；**{len(_near)} 只接近涨停未封板**：{_near_txt}"
                             f" —— 属**题材对但未封板**，不是没涨停")
            else:
                attr += (f"；候选池 {in_hot_count}/{n} 同时进入今日涨停池"
                         f"（{hot_count} 只）")
        elif in_hot_count == 0:
            attr += ("；**题材完全错配** —— 候选池无一只持有当日 Top 题材，"
                     f"且无一进入今日涨停池（{hot_count} 只）")
        else:
            attr += (f"；候选池 {in_hot_count}/{n} 只进入今日强势股/涨停池"
                     f"（主线命中率 {in_hot_count / n * 100:.0f}%，概念级题材未命中）")

    # ⚠️ **2026-12-17 修订（v1.54）**: v1.52 规则 2 —— 拖累股存在但结论方向
    # 未翻转时，结论仍用原始口径，**但拖累股必须披露**（不能藏）。
    # 旧代码 `_tv` 算完就丢 → 重挫股既不参与结论口径、也不被披露，等于
    # 「重挫股对归因完全不可见」—— 与 v1.52 的设计意图相反。
    if _tv.get("mdrag"):
        attr += f"；{_tv['note']}"

    if extreme:
        attr += f"。**大盘层**：模式⑤ 极端情绪日（四大核心均值 {market_avg:+.2f}%）"
    if small_sample:
        attr += (f"。⚠️ **样本仅 {n} 只（<5），本次命中率评估置信度低，"
                 f"结论按近似模式处理**")
    return mode, label, attr


def eval_index(pct):
    if pct > 3: return "🔥 强势"
    elif pct > 1: return "📈 偏强"
    elif pct > -1: return "➡️ 平稳"
    elif pct > -3: return "📉 偏弱"
    else: return "❄️ 弱势"


def generate_full_report(date_str):
    print(f"[1/5] 拉大盘指数…")
    indices = get_indices()
    # ⚠️ 2026-10-21 修复: ds.tencent_quote 同时返回裸 key + 带前缀 key，
    # len(indices) 恒为 12（6 指数 × 2），旧的 `!= 6` 判据永远误报。
    # 改为按实际需要的 6 个带前缀 key 统计覆盖率。
    _expect = ["sh000001", "sz399001", "sz399006", "sz399005", "sz399300", "sh000688"]
    _got = sum(1 for k in _expect if k in indices)
    if _got != len(_expect):
        print(f"⚠️  只拉到 {_got}/{len(_expect)} 个指数")

    print(f"[2/5] 拉强势股…")
    hot = ths_hot(date_str)
    print(f"      强势股 {len(hot)} 只")
    hot = enrich_with_quote(hot)

    print(f"[3/5] 拉候选池…")
    top10, pool_source, pool_note, pool_semantics = resolve_candidate_pool(date_str)
    print(f"      Top10 {len(top10)} 只（来源: {pool_source}；口径: {pool_semantics}）")
    if pool_note:
        print(f"      {pool_note}")
    if pool_semantics != "prev_close" and top10:
        pool_note = (pool_note + " " if pool_note else "") + (
            "⚠️ 候选池 '涨跌幅' 列口径未确认为昨收口径，"
            "延续性 Δ 仅供参考"
        )

    print(f"[4/5] 计算题材热度对比…")
    comparison_date, hot_yest = previous_nonempty_hot_day(date_str)
    if comparison_date:
        print(f"      环比基准: {comparison_date}（最近非空日期；不宣称交易日）")
    else:
        print("      ⚠️ 最近10日无非空题材数据，环比按0处理")
    ct = theme_counter(hot)
    cy = theme_counter(hot_yest)
    themes = filter_real_themes(ct, 10)

    print("      拉东财行业板块涨跌…")
    industry = get_industry_ranking(10)
    if industry.get("total"):
        # ⚠️ 2026-11-30（v1.46）: 按**真实来源**打标签 —— 旧代码非 push2 一律
        # 打成"东财行业"，同花顺/腾讯降级时日志与实际数据源不符。
        _src = industry.get("source", "")
        if _src == "ths":
            source_label = "同花顺 fallback"
        elif _src == "tx":
            source_label = "腾讯 fallback（申万一级）"
        elif "push2delay" in _src:
            source_label = "push2delay fallback"
        else:
            source_label = "push2"
        print(f"      行业 {industry.get('returned', 0)}/{industry['total']} 个（{source_label}）")
    else:
        print(f"      ⚠️ 行业降级失败: {industry.get('error', '无数据')}")

    print("      拉今日龙虎榜…")
    dragon = get_daily_dragon_tiger(date_str)
    if dragon.get("rows"):
        print(f"      龙虎榜 {len(dragon['rows'])} 条")
    else:
        print(f"      ⚠️ 龙虎榜降级: {dragon.get('note', '无数据')}")

    print(f"[5/5] 计算候选池命中率…")
    top10_codes = [c for c, _, _ in top10]
    qq = tencent_quote([f"{_code_prefix(c)}{c}" for c in top10_codes])
    hit_rows = []
    for code, name, baseline in top10:
        key = f"{_code_prefix(code)}{code}"
        actual = qq.get(key, {}).get("change_pct", 0)
        delta = actual - baseline
        hit_rows.append((code, name, baseline, actual, delta))

    # ⚠️ v1.31: 当日盘前池为空（冰点守卫短路）时，退化为 T+1 闭环复核 ——
    # 用**上一交易日**的盘前池在**今日收盘**的真实表现评估策略有效性。
    # 否则"候选池命中率"整段 N/A，战报失去与盘前情报的闭环。
    t1 = {}
    t1_mode = t1_label = t1_attr = None
    t1_theme_detail = []
    if not hit_rows:
        prev_rows, prev_date, prev_source, prev_skipped = resolve_previous_pool(date_str)
        if prev_rows:
            t1 = evaluate_t1_pool(prev_rows, prev_date, indices,
                                  skipped=prev_skipped, date_str=date_str)
            print(f"      T+1 闭环: {prev_date} 盘前池 {len(prev_rows)} 只 → 今日收盘 "
                  f"命中 {t1.get('hits', 0)}/{t1.get('n', 0)}，"
                  f"均值 {t1.get('avg', 0):+.2f}% vs 上证超额 {t1.get('alpha_sh', 0):+.2f}pp"
                  f"（跨度 {t1.get('gap_days')} 个交易日）")
        else:
            print("      ⚠️ 无上一交易日盘前池，T+1 闭环复核不可用")

    positives = [r for r in hit_rows if r[3] > 0]
    negatives = [r for r in hit_rows if r[3] <= 0]
    avg = sum(r[3] for r in hit_rows) / max(len(hit_rows), 1)
    avg_pos = sum(r[3] for r in positives) / max(len(positives), 1) if positives else 0
    avg_neg = sum(r[3] for r in negatives) / max(len(negatives), 1) if negatives else 0

    # ⚠️ 2026-10-29（v1.32）候选池**偏差归因**输入: 候选池与今日主线（同花顺
    # 强势股/涨停池）的重合度。此前战报只有数字（命中率/均值/超额），没有
    # "为什么"——skill 交付物 #2 明确要求"命中率 vs 预期 + **偏差归因**"。
    hot_code_set = {h.get("code", "") for h in hot}
    in_hot_count = sum(1 for c in top10_codes if c in hot_code_set)
    # ⚠️ v1.37（2026-11-10）: **概念级主线重合度**。
    # in_hot_count（同花顺涨停池重合度）**不能**替代它 —— 涨停池只证明
    # "今天涨停了"，不证明"不属于某题材"。见 pool_theme_overlap() 文档。
    theme_overlap_count, theme_overlap_detail = pool_theme_overlap(top10_codes, themes)
    # 候选池行业暴露（偏差归因用，东财 f127；失败时静默降级为空 dict）
    pool_industries = {}
    try:
        from data_sources import industry_for_codes as _ifc
        pool_industries = _ifc(top10_codes) or {}
    except Exception:
        pool_industries = {}

    sh_pct = indices.get("sh000001", {}).get("change_pct", 0)
    cyb_pct = indices.get("sz399006", {}).get("change_pct", 0)
    kc50_pct = indices.get("sh000688", {}).get("change_pct", 0)

    print(f"      选新晋异动 Top5…")
    top10_set = set(top10_codes)
    # ⚠️ v1.5/v1.12 pitfall: 过滤 *ST/ST 投机标的
    outside = [h for h in hot
               if h["code"] not in top10_set
               and "*ST" not in h.get("name", "")
               and "ST" not in h.get("name", "")
               and h.get("change_pct", 0) >= 9.5]  # 至少涨停
    # 20cm 识别必须看代码段/实际涨幅，不能用同花顺 market 字段：
    # 实测 market=33 同时覆盖深市主板与创业板，按 market 会把所有深市 10cm 误判为 20cm。
    def _is_20cm_stock(h):
        code = str(h.get("code", ""))
        return code.startswith(("300", "301", "688", "689")) or h.get("change_pct", 0) >= 19.5

    # 先按 20cm 优先 + 涨幅降序预排序，再按题材去重。
    outside.sort(key=lambda h: (-int(_is_20cm_stock(h)), -h.get("change_pct", 0)))
    # ⚠️ v1.5 pitfall: priority 拓宽至 20 项 + 动态按当日热度调整
    priority = ["AI智算", "算力", "半导体设备", "固态电池", "稀土永磁", "低空经济",
                "液冷服务器", "PCB概念", "先进封装", "MLCC", "存储芯片", "机器人",
                "商业航天", "数字科技", "央企", "一季报增长", "创新药", "可控核聚变",
                "分红", "黄金"]
    # 用 themes[:5] (当日热度前5) 替换硬编码前5个,实现动态 priority
    dynamic_top = themes[:5] if themes else []
    final_priority = list(dict.fromkeys(dynamic_top + priority))  # 去重保序
    selected = []
    used_theme = set()
    for h in outside:
        if len(selected) >= 5:
            break
        reason = h.get("reason", "")
        # ⚠️ 2026-10-21: 标签解析统一走 resolve_theme_label（子串命中时回退到
        # 标的自身的更具体标签，如"人形机器人"而非"机器人"）
        matched = resolve_theme_label(reason, final_priority)
        if not matched:
            continue
        # 先按 20cm 优先排序后的股票流逐个选；同一题材只取一只，保证题材多样性。
        if matched in used_theme:
            continue
        h["_is_20cm"] = _is_20cm_stock(h)
        selected.append((matched, h))
        used_theme.add(matched)
    selected = selected[:5]

    # 14:45 vs 15:00 时点差警示（v1.3 必跑 + v1.6/v1.13 路径修复）
    # 候选路径顺序（v1.6 + v1.13 持续生效）:
    #   1. /Users/cai/code/AAna/reports/{date}/盘中/{date}_1445_尾盘分析.md  ← 首选
    #   2. /Users/cai/code/AAna/reports/{date}-尾盘选股.md                ← 已确认失真
    candidate_paths = [
        f"{REPORT_DIR}/{date_str}/盘中/{date_str}_1445_尾盘分析.md",
        f"{REPORT_DIR}/{date_str}-尾盘选股.md",
    ]
    gap_md, has_gap, gap_rows, gap_source = realtime_gap_alert(
        indices, candidate_paths, date_str=date_str)

    # ⚠️ v1.32 候选池偏差归因（需 gap_rows 判断是否有尾盘跳水）
    tail_dive = bool(gap_rows) and min(r[3] for r in gap_rows) <= -3.5
    core_pcts = [indices.get(k, {}).get("change_pct", 0)
                 for k in ("sh000001", "sz399001", "sz399006", "sh000688")]
    market_avg = sum(core_pcts) / len(core_pcts)
    pool_mode, pool_label, pool_attr = classify_pool_failure_mode(
        hit_rows, avg, positives, negatives, avg_pos, avg_neg,
        sh_pct, market_avg,
        tail_dive=tail_dive, in_hot_count=in_hot_count, hot_count=len(hot),
        theme_overlap_count=theme_overlap_count,
        theme_overlap_detail=theme_overlap_detail,
    )
    if pool_mode:
        print(f"      候选池归因: {pool_mode} {pool_label}")
        print(f"      涨停池重合: {in_hot_count}/{len(hit_rows)} 进入今日强势股池")
        print(f"      概念级题材重合: {theme_overlap_count}/{len(hit_rows)} 持有当日 Top 题材")

    # ⚠️ 2026-11-13 新增（v1.40）: T+1 池也要跑**偏差归因**。
    # skill 交付物 #2 是"命中率 vs 预期 + 偏差归因"；此前 T+1 段只给数字
    # （命中率/均值/超额），不给"为什么" —— 2026-11-13 实战正是纯数字段：
    # 1/10 命中、均值 -3.13%、10/10 负延续，用户看不到"题材方向本身被集中
    # 抛售"（命中主线组 -4.14% vs 未命中组 -1.61%）这一关键结构。
    # 归因输入与当日池同构：baseline=昨收涨跌、actual=今日收盘涨跌、Δ=延续性。
    # 题材重合度用**今日** Top 题材做概念级匹配（与当日池同一口径，v1.37），
    # 涨停池重合用今日强势股池。放在此处是因为需要 gap_rows（尾盘跳水判定）
    # 与 hot_code_set，两者都在上面才算出来。
    if t1.get("rows"):
        try:
            _t1_codes = [r[0] for r in t1["rows"]]
            _t1_ov_n, _t1_ov_detail = pool_theme_overlap(_t1_codes, themes)
            _t1_in_hot = sum(1 for c in _t1_codes if c in hot_code_set)
            _t1_rows = t1["rows"]
            _t1_pos = [r for r in _t1_rows if r[3] > 0]
            _t1_neg = [r for r in _t1_rows if r[3] <= 0]
            _t1_avg_pos = (sum(r[3] for r in _t1_pos) / len(_t1_pos)) if _t1_pos else 0
            _t1_avg_neg = (sum(r[3] for r in _t1_neg) / len(_t1_neg)) if _t1_neg else 0
            _t1_tail_dive = bool(gap_rows) and min(r[3] for r in gap_rows) <= -3.5
            t1_mode, t1_label, t1_attr = classify_pool_failure_mode(
                _t1_rows, t1.get("avg", 0), _t1_pos, _t1_neg,
                _t1_avg_pos, _t1_avg_neg, sh_pct, market_avg,
                tail_dive=_t1_tail_dive, in_hot_count=_t1_in_hot,
                hot_count=len(hot),
                theme_overlap_count=_t1_ov_n, theme_overlap_detail=_t1_ov_detail,
            )
            t1_theme_detail = _t1_ov_detail
            if t1_mode:
                print(f"      T+1 归因: {t1_mode} {t1_label}")
        except Exception as _t1_attr_err:
            print(f"      ⚠️ T+1 归因失败（不影响主流程）: {_t1_attr_err}")

    # 飞书版（短）
    feishu_md = format_feishu(date_str, indices, themes, ct, cy, hit_rows,
                              positives, negatives, avg, avg_pos, avg_neg,
                              sh_pct, cyb_pct, kc50_pct, selected, len(hot),
                              gap_md, gap_rows, comparison_date, industry, dragon,
                              pool_note=pool_note, gap_source=gap_source, t1=t1,
                              pool_mode=pool_mode, pool_label=pool_label,
                              pool_attr=pool_attr, pool_industries=pool_industries,
                              theme_overlap_detail=theme_overlap_detail,
                              t1_mode=t1_mode, t1_label=t1_label, t1_attr=t1_attr,
                              t1_theme_detail=t1_theme_detail)

    # 完整报告
    full_md = format_full_report(date_str, indices, themes, ct, cy, hit_rows,
                                 positives, negatives, avg, avg_pos, avg_neg,
                                 sh_pct, cyb_pct, kc50_pct, selected, len(hot),
                                 feishu_md=feishu_md)
    return feishu_md, full_md


# ============================================================
# v2026-12-02 (P0): 14:45 时点差模块加固
#   ① 指数点位 sanity check —— 沿用 scripts/generate_report.py 的 _BAD_INDEX 思路
#      （指数点位量级异常 ⇒ 该行其实是**个股**，必须丢弃，不能拿它算 Δ）
#   ② 独立权威源 —— 新浪 1 分钟 K 线 14:45 快照 + hq.sinajs.cn 昨收，
#      用来交叉校验 md 文件的 14:45 指数列（文件优先，分钟线兜底 + 纠错）
# ============================================================

# 指数 → 新浪 symbol（沪深300 用 sh000300；仓库内部 key 沿用 sz399300）
GAP_SINA_SYMBOLS = {
    "sh000001": "sh000001",   # 上证指数
    "sz399001": "sz399001",   # 深证成指
    "sz399006": "sz399006",   # 创业板指
    "sz399005": "sz399005",   # 中小100
    "sz399300": "sh000300",   # 沪深300
    "sh000688": "sh000688",   # 科创50
}

# 指数点位合理下限（个股价位通常 <100，指数在千位以上；科创50 点位更低）
GAP_INDEX_PRICE_MIN = {
    "sh000001": 1000.0, "sz399001": 1000.0, "sz399006": 1000.0,
    "sz399005": 1000.0, "sz399300": 1000.0, "sh000688": 500.0,
}
GAP_INDEX_PRICE_MAX = 100000.0

# 文件 14:45 值 vs 权威分钟线快照的允许偏差（超过即判定文件指数列不可信）
GAP_AUTH_MISMATCH_PP = 1.0
GAP_AUTH_LABEL = "新浪分钟线 14:45 快照（独立校验）"


class _GapSource(str):
    """gap_source：仍是路径字符串（兼容既有调用），附带可信度标签/披露文本。

    - label:      对外展示的数据源名（如"新浪分钟线 14:45 快照（独立校验）"）
    - disclosure: 需向用户明示的说明（文件指数列失真/与权威值不一致等）
    - authoritative: 14:45 数值是否来自权威分钟线快照
    - bad_rows:   被判定为失真的指数行 [(名称, 价格), ...]
    """

    label: str
    disclosure: str
    authoritative: bool
    bad_rows: list

    def __new__(cls, path, label=None, disclosure=None,
                authoritative=False, bad_rows=None):
        obj = super().__new__(cls, path or "")
        obj.label = label
        obj.disclosure = disclosure
        obj.authoritative = authoritative
        obj.bad_rows = list(bad_rows or [])
        return obj


def _gap_price_plausible(index_key, price):
    """指数点位合理性检查（fail-closed）。

    个股价位通常 <100，指数在千位以上（科创50 也在 500 以上）。
    与 scripts/generate_report.py 的 _BAD_INDEX 守卫同源思路。
    """
    lo = GAP_INDEX_PRICE_MIN.get(index_key, 1000.0)
    return lo <= price <= GAP_INDEX_PRICE_MAX


def _gap_row_price(row_text):
    """从指数行里提取价位（¥12.16 / 3653.22）。返回 float 或 None。

    只在两种情形采信价位，避免把成交额/日期等数字误当点位：
      ① 带 ¥/￥ 的单元格（报告里的标准写法）；
      ② 紧跟指数名的第一列（纯数字，可带"点"后缀）。
    其它位置/形态的数字一律视为"无价位列" → 保持旧行为（不判废）。
    """
    cells = [c.strip() for c in row_text.split("|")]
    for i, c in enumerate(cells):
        if not c or "%" in c:
            continue
        if c[0] in "¥￥":
            m = re.fullmatch(r"[¥￥]\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*点?位?", c)
        elif i == 0:
            m = re.fullmatch(r"([0-9][0-9,]*(?:\.[0-9]+)?)\s*点?位?", c)
        else:
            m = None
        if m:
            try:
                return float(m.group(1).replace(",", ""))
            except ValueError:
                return None
    return None


def _gap_find_index_row(content, aliases):
    """在 md 内容里找某个指数的行 → (涨跌幅%, 价位或 None)；找不到返回 None。

    ⚠️ v1.5 修复: regex 必须跨管道 .*?（不是 [^|]*?）—— 涨跌幅与指数名之间
    隔着"¥价位"列，regex 必须能跨过中间的管道。
    ⚠️ v2026-12-02: 一并抽出该行的价位列，供点位 sanity check 使用。
    """
    for alias in aliases:
        for m in re.finditer(rf"\|\s*{re.escape(alias)}\s*\|([^\n]*)", content):
            rest = m.group(1)
            pm = re.search(r"([+-]?\d+\.\d+)\s*%", rest)
            if not pm:
                continue
            return float(pm.group(1)), _gap_row_price(rest)
    return None


def _gap_should_verify(date_str, used_path):
    """是否允许发起权威源网络校验。

    ⚠️ 只对**真实同日报告**开启（REPORT_DIR 下、日期=今天）：
      - 权威分钟线接口只服务最近交易日，非同日数据不可用；
      - 合成/临时文件（单测用）绝不能触发网络请求。
    显式传 verify_authoritative=True / authoritative={...} 可绕过此判断。
    """
    if not date_str or not used_path:
        return False
    try:
        if date_str != datetime.now().strftime("%Y-%m-%d"):
            return False
        import os as _os2
        return _os2.path.abspath(used_path).startswith(
            _os2.path.abspath(REPORT_DIR) + _os2.sep)
    except Exception:
        return False


def _sina_gap_prev_closes(symbols, timeout=8):
    """新浪实时快照取昨收（hq.sinajs.cn 字段 [2]=昨收，[3]=当前价）。"""
    url = "https://hq.sinajs.cn/list=" + ",".join(symbols)
    resp = requests.get(url, timeout=timeout,
                        headers={"User-Agent": UA,
                                 "Referer": "https://finance.sina.com.cn"})
    resp.encoding = "gbk"
    out = {}
    for line in (resp.text or "").strip().split("\n"):
        if "=" not in line:
            continue
        sym = line.split("=")[0].split("_")[-1].strip()
        parts = line.split("=")[1].strip('";\n ').split(",")
        if len(parts) < 3:
            continue
        try:
            out[sym] = float(parts[2])
        except (TypeError, ValueError):
            continue
    return out


def _sina_gap_minute_bars(symbol, timeout=8):
    """新浪 1 分钟 K 线（bar 时间戳为该分钟结束时刻）。"""
    url = ("https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_{sym}/"
           "CN_MarketDataService.getKLineData"
           "?symbol={sym}&scale=1&ma=no&datalen=1023").format(sym=symbol)
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": UA})
    text = resp.text or ""
    i, j = text.find("["), text.rfind("]")
    if i < 0 or j <= i:
        return []
    try:
        import json as _json
        return _json.loads(text[i:j + 1]) or []
    except Exception:
        return []


def _fetch_gap_authoritative_snapshot(date_str, timeout=8):
    """独立权威 14:45 快照：{指数key: 当日 14:45 涨跌幅(%)}；不可用返回 None。

    ⚠️ 该接口只覆盖**最近几个交易日**，且 hq.sinajs.cn 的昨收只对**当前交易日**
    有意义 —— 因此只允许当日同日使用（其它日期一律返回 None，退回文件解析）。
    任何异常都静默降级为 None，绝不让网络故障打断战报生成。
    """
    try:
        if not date_str:
            return None
        if date_str != datetime.now().strftime("%Y-%m-%d"):
            return None
        prev = _sina_gap_prev_closes(sorted(set(GAP_SINA_SYMBOLS.values())),
                                     timeout=timeout)
        if not prev:
            return None
        out = {}
        for key, sym in GAP_SINA_SYMBOLS.items():
            base = prev.get(sym)
            if not base:
                continue
            bar = None
            for b in _sina_gap_minute_bars(sym, timeout=timeout):
                if str(b.get("day", "")).startswith(f"{date_str} 14:45"):
                    bar = b
                    break
            if not bar:
                continue
            try:
                close = float(bar["close"])
            except (TypeError, ValueError, KeyError):
                continue
            out[key] = (close - base) / base * 100
        return out or None
    except Exception as exc:
        print(f"[AAna] ⚠️ 权威 14:45 快照获取失败（降级为文件解析）: {exc}")
        return None


def _safe_fetch_authoritative(date_str, timeout=8):
    """权威快照获取的**绝对安全**包装：任何异常都降级为 None，绝不打断战报。"""
    try:
        return _fetch_gap_authoritative_snapshot(date_str, timeout=timeout)
    except Exception as exc:
        print(f"[AAna] ⚠️ 权威 14:45 快照获取异常（降级为文件解析）: {exc}")
        return None


def realtime_gap_alert(indices, tail_paths, threshold_pct=2.0,
                       date_str=None, authoritative=None,
                       verify_authoritative=None):
    """对比 14:45 尾盘报告 vs 15:00 收盘数据。
    Returns (md, has_alert, rows, gap_source) — 差距 >= 2pp 时返回警示md。
    2026-06-11 实测科创50 14:45 +9.71% → 15:00 +0.62% 差 -9.09pp（巨幅反转！必须警示）。

    ⚠️ v1.13 关键修复:
    - tail_paths 改为路径列表（盘中优先 + 尾盘选股 fallback）
    - 只列已抓取到的指数（盘中报告指数列不固定）
    - regex 必须跨管道 .*?（v1.5 修复）

    ⚠️ v2026-12-02 (P0) 加固:
    - **指数点位 sanity check**：md 行里带价位时，价位量级不像指数（<1000，
      科创50 <500）⇒ 该行其实是**个股**（上游把 000001→平安银行、
      000688→国城矿业 写进了指数列）⇒ 丢弃该行，且**整列**视为不可信。
    - **独立权威源交叉校验**：新浪 1 分钟 K 线 14:45 快照（+ hq 昨收）作为
      第二数据源；与文件值偏差 >1pp 或文件存在失真行时，改用权威值并**明示**
      文件指数列不可信；文件可信且一致时行为与旧版完全一致。
    - 拿不到权威源时**fail closed**：文件指数列有失真行就不输出 Δ 结论。
    """
    import os as _os
    if isinstance(tail_paths, str):
        tail_paths = [tail_paths]
    name_map = {"sh000001": "上证指数", "sz399001": "深证成指",
                "sz399006": "创业板指", "sz399005": "中小100",
                "sz399300": "沪深300", "sh000688": "科创50"}
    # ⚠️ 2026-10-21 修复: 盘中/尾盘报告的指数行标签并不统一 ——
    # 实测 `2026-10-21-尾盘选股.md` 写的是 "| 创业板 |" 而非 "| 创业板指 |"，
    # 旧 name_map 只匹配全称 → 创业板被静默跳过，警示表只剩 3/6 指数。
    # 这里为每个指数配置别名，任一别名命中即算抓到。
    name_aliases = {
        "sh000001": ["上证指数", "上证"],
        "sz399001": ["深证成指", "深证"],
        "sz399006": ["创业板指", "创业板"],
        "sz399005": ["中小100", "中小板100"],
        "sz399300": ["沪深300", "沪深 300"],
        "sh000688": ["科创50", "科创 50"],
    }
    # ⚠️ 2026-12-07 修复（v1.49）: 候选路径必须**按"能否解析出指数行"筛选**，
    # 不是按"文件是否存在"。上游 14:45 报告常年存在，但取数失败时
    # `afternoon_analysis()` 只写了个空表头（"| 指数 | 涨跌 |" 之后无数据行），
    # 旧代码在**第一个存在的文件**就 break → parsed=[] → 直接无行返回 →
    # 战报打印"无 14:45 盘中报告且尾盘选股.md 不可用"——**两句话都是假的**：
    # 14:45 报告确实存在，`尾盘选股.md` 也确实有 4 行可用指数（14:55 快照）。
    # 修复: 逐个候选尝试，取**第一个真能解析出指数行**的文件；存在但无指数行
    # 的源记入 `empty_sources`，供上层如实披露（"存在但指数列为空"）。
    parsed = []          # [{key,name,v1445,price}] —— 文件解析结果（含价位）
    used_path = None
    tail_content = None
    empty_sources = []   # 存在但解析不出任何指数行的候选源
    for p in tail_paths:
        if not p or not _os.path.exists(p):
            continue
        try:
            with open(p) as f:
                content = f.read()
        except Exception:
            continue
        rows_here = []
        for k, name in name_map.items():
            found = _gap_find_index_row(content, name_aliases.get(k, [name]))
            if not found:
                # ⚠️ v1.13 修复: 跳过缺失指数（如盘中报告无沪深300/中小100）
                continue
            rows_here.append({"key": k, "name": name,
                              "v1445": found[0], "price": found[1]})
        if rows_here:
            parsed = rows_here
            used_path = p
            tail_content = content
            break
        empty_sources.append(p)
    if not parsed and not empty_sources:
        return "", False, [], None

    # ---- ① 指数点位 sanity check（fail-closed）----
    # 上游曾把**个股**写进指数列（000001→平安银行 ¥12.16 / 000688→国城矿业
    # ¥17.88）。这类行的点位量级根本不是指数 ⇒ 该行数值不可信，不得进 Δ 表。
    corrupt = []
    for p in parsed:
        if p["price"] is None:
            continue          # 无价位列 → 保持旧行为（不判废）
        if not _gap_price_plausible(p["key"], p["price"]):
            corrupt.append(p)
    corrupt_keys = {p["key"] for p in corrupt}
    good_rows = [p for p in parsed if p["key"] not in corrupt_keys]

    # ---- ② 独立权威源（新浪 1 分钟 K 线 14:45 快照）交叉校验 ----
    # 只有真实同日报告才发起网络请求（单测用的合成文件绝不触网）。
    # ⚠️ v1.49: `used_path` 为 None（所有候选都没有指数行）时，仍允许用
    # 第一个**存在**的候选源做准入判断 —— 否则"报告存在但指数列为空"的
    # 场景下永远不会尝试权威快照，而它恰恰是唯一可用的 14:45 基准。
    auth = None
    _verify_path = used_path or (empty_sources[0] if empty_sources else None)
    if authoritative is not None:
        auth = authoritative or None          # 显式注入（测试/调用方指定）
    elif verify_authoritative is True:
        auth = _safe_fetch_authoritative(date_str)
    elif verify_authoritative is not False and _gap_should_verify(date_str, _verify_path):
        auth = _safe_fetch_authoritative(date_str)

    # 文件值 vs 权威值：记录全部偏差（披露用），>1pp 判定为"实质性不一致"
    diffs = []
    if auth:
        for p in good_rows:
            a = auth.get(p["key"])
            if a is None:
                continue
            diffs.append((p, a, abs(a - p["v1445"])))
    material = [d for d in diffs if d[2] > GAP_AUTH_MISMATCH_PP]

    base = _os.path.basename(used_path) if used_path else "14:45 盘中报告"
    detail = []
    if corrupt:
        detail.append("指数列存在失真行（" + "；".join(
            f"{p['name']} 价位 ¥{p['price']:.2f} 疑似个股串入（非指数点位）"
            for p in corrupt) + "）")
    if material:
        detail.append(f"指数列与新浪分钟线 14:45 快照不一致（偏差 >{GAP_AUTH_MISMATCH_PP:.0f}pp：" + "；".join(
            f"{p['name']} 文件 {p['v1445']:+.2f}% vs 权威 {a:+.2f}%（差 {d:.2f}pp）"
            for p, a, d in material) + "）")

    # ---- ③ 决定 Δ 表用哪份数据 ----
    # 权威源与文件不一致（或文件本身有失真行）⇒ 以权威值为准，并明示文件不可信。
    use_auth = bool(auth) and (bool(corrupt) or bool(material))
    # ⚠️ 2026-12-07 新增（v1.49）: **文件一个指数行都没有**（上游 14:45 报告
    # 指数列为空）但权威快照可用的场景 —— 旧代码此时 `parsed`/`good_rows` 均为空，
    # table 为空 → 直接返回无行 → 战报只能打印"无法对比"。但权威快照本身
    # 就是完整的 14:45 基准，完全够用 → 直接用权威源单独成表。
    auth_only = (not parsed) and bool(auth)
    if auth_only:
        _auth_map = auth or {}
        table = [(k, name_map[k], v) for k, v in _auth_map.items() if k in name_map]
        src_label = GAP_AUTH_LABEL
        disclosure = ("⚠️ 上游报告**存在但指数列为空**（取数失败时只写了一行表头），"
                      "已改用新浪分钟线 14:45 快照（独立校验）作为 14:45 基准值；")
    elif use_auth:
        # 权威值逐指数取代文件值；权威源未覆盖且文件行本身可信的，保留文件值。
        table = []
        for p in parsed:
            a = auth.get(p["key"])
            if a is not None:
                table.append((p["key"], p["name"], a))
            elif p["key"] not in corrupt_keys:
                table.append((p["key"], p["name"], p["v1445"]))
            # 失真行且权威源未覆盖 ⇒ 丢弃该行（fail closed）
        src_label = GAP_AUTH_LABEL
        disclosure = (f"⚠️ {base} 的" + "、".join(detail) +
                      "，该文件指数列不可信；已改用新浪分钟线 14:45 快照（独立校验）"
                      "作为 14:45 基准值；")
    else:
        table = [(p["key"], p["name"], p["v1445"]) for p in good_rows]
        src_label = None
        if corrupt:
            # 无权威源可校验 ⇒ fail closed：失真行不进 Δ 表，并明示该源不可信。
            disclosure = (f"⚠️ {base} 的" + "；".join(detail) +
                          "，该源 14:45 指数列不可信（无独立快照可交叉校验，"
                          "以下数值未经独立验证）；以下 Δ 表仅含未被判定失真的"
                          "指数，结论仅供参考；")
        else:
            disclosure = ""

    rows, has_alert = [], False
    for k, name, v1445 in table:
        v1500 = indices.get(k, {}).get("change_pct", 0)
        delta = v1500 - v1445
        if abs(delta) >= threshold_pct:
            has_alert = True
        rows.append((name, v1445, v1500, delta))
    gap_source = _GapSource(used_path or (empty_sources[0] if empty_sources else None),
                             label=src_label, disclosure=disclosure,
                             authoritative=bool(use_auth or auth_only),
                             bad_rows=[(p["name"], p["price"]) for p in corrupt])
    if not rows:
        # ⚠️ v1.49: 报告存在但指数列为空、且权威源也取不到 —— 必须如实说清
        # "文件存在但无指数行"，不能笼统归为"无 14:45 盘中报告"（那会让人
        # 以为报告没生成，实际是上游取数失败导致指数表为空）。
        if empty_sources:
            gap_source.disclosure = (
                f"⚠️ {_os.path.basename(empty_sources[0])} **存在但指数列为空**"
                "（上游取数失败时只写入表头），且新浪分钟线快照不可用 —— "
                "无法计算 14:45→15:00 时点差；")
        return "", False, [], gap_source
    # ⚠️ fail closed: 文件指数列已判定失真、又没有权威源可替换时，**不输出**
    # 自信的 Δ 结论（哪怕某行 Δ 超阈值）—— 上层只会看到披露文本。
    if corrupt and not use_auth:
        return "", False, rows, gap_source
    if not has_alert:
        return "", False, rows, gap_source
    md = "\n⚠️ **数据口径警示**（14:45 尾盘 vs 15:00 收盘 时点差）\n\n"
    md += "| 指数 | 14:45 尾盘 | 15:00 收盘 | 时点差 | 方向 |\n"
    md += "|:----:|:---------:|:---------:|:------:|:----:|\n"
    for name, v1445, v1500, delta in rows:
        if (v1445 > 0) != (v1500 > 0) and abs(delta) >= 2:
            arrow = "🔄 反转"
        elif delta > 0:
            arrow = "📈 修正"
        else:
            arrow = "📉 修正"
        md += f"| {name} | {v1445:+.2f}% | {v1500:+.2f}% | {delta:+.2f} pp | {arrow} |\n"
    md += f"\n> 14:45 盘中建议与收盘差异 > {threshold_pct}pp，请以本盘后战报为准。\n"
    if use_auth:
        md += f"> 数据源：{GAP_AUTH_LABEL}（共 {len(rows)}/6 指数）\n"
    else:
        md += f"> 数据源：{used_path}（共 {len(rows)}/6 指数）\n"
    if disclosure:
        md += f"> {disclosure}\n"
    return md, True, rows, gap_source


def phase12_section(date_str, rc, nd):
    """Phase 12 段：昨日根因分析 + 策略参数摘要（独立成函数便于单测）。

    ⚠️ 2026-11-13 新增（v1.40）: 三处"说错话但不报错"的修复都落在这里 ——
    ① **无样本 ≠ 无根因**: `total_recs == 0` 说明当日**没有推荐记录可供分析**
       （冰点守卫短路日常见），旧代码写"✅ 无显著根因"会被读成"分析过了、
       策略没问题"，与事实相反。2026-11-13 实战: 根因文件 date=2026-11-12 /
       total_recs=0 / hit_causes=[]，该日尾盘冰点守卫 0 推荐，本就无推荐可复盘。
    ② **策略段标题必须按 `date_for` 分流**: 战报 15:30 跑，而根因检测(16:05)
       + 次日调参(16:10) 在**收盘后**才跑 —— 此刻盘上的 next_day_strategy.json
       仍是**昨天**生成的、date_for=**今天**的那份（今日 08:03 盘前已用过它）。
       旧代码无条件写"次日策略"，把"今天已生效的参数"说成"明天的参数"。
    ③ 策略段额外标注 `date_for`，让读者能自己核对参数管哪一天。
    """
    md = "\n\n━━━ **🔬 昨日根因分析 → 次日调参** ━━━\n\n"

    # 命中根因
    hit = rc.get("hit_causes", [])
    _rc_n = rc.get("total_recs", 0)
    _rc_date = rc.get("date", "")
    if hit:
        md += f"📊 **根因命中：** {' / '.join(hit)}\n"
        for ck, cv in rc.get("causes", {}).items():
            if cv.get("hit"):
                md += f"- **{ck}**：{cv.get('summary', '')}\n"
                for it in cv.get("items", [])[:3]:
                    cn = it.get("sector_cn") or it.get("sector_enum") or "?"
                    ret = it.get("ret_1d")
                    md += (f"  · `{it.get('code', '')} {it.get('name', '')}` ({cn}) "
                           f"1D={ret:+.2f}%\n") if ret is not None else ""
    elif _rc_n == 0:
        md += (f"📊 **根因命中：** ⚠️ **无样本**（{_rc_date} 推荐记录 "
               f"{_rc_n} 条 —— 当日无推荐可复盘，非「分析后无显著根因」）\n")
    else:
        md += (f"📊 **根因命中：** ✅ 无显著根因"
               f"（{_rc_date} 已复盘 {_rc_n} 条推荐）\n")

    # 策略参数
    _nd_for = nd.get("date_for") or ""
    _today = None
    _nd_dt = None
    try:
        _today = datetime.strptime(date_str, "%Y-%m-%d")
        _nd_dt = datetime.strptime(_nd_for, "%Y-%m-%d") if _nd_for else None
    except Exception:
        _today = None
        _nd_dt = None
    if _nd_dt is None or _today is None:
        _scope_label = "策略参数"
        _scope_note = ""
    elif _nd_dt == _today:
        _scope_label = "今日已生效策略"
        _scope_note = (f"（date_for={_nd_for} = **今日**，今日盘前已按此参数执行；"
                       f"明日的参数将在今日 16:05 根因检测 + 16:10 自动调参后重算）")
    elif _nd_dt > _today:
        _scope_label = "次日策略"
        _scope_note = f"（date_for={_nd_for}）"
    else:
        _scope_label = "过期策略参数"
        _scope_note = (f"（date_for={_nd_for} < 报告日 {date_str}，"
                       f"已不是当前生效参数，请以最新 next_day_strategy.json 为准）")
    md += f"\n🎯 **{_scope_label}:**{_scope_note}\n"
    md += f"- 推荐阈值: **{nd.get('score_threshold', '—')}** (基准 70)\n"
    md += f"- 建议仓位: **{nd.get('position_final', '—')}%** (基准 50%)\n"
    if nd.get("weak_sectors"):
        md += f"- 板块黑名单: {', '.join(nd['weak_sectors'])}\n"
    if nd.get("cold_sectors"):
        md += (f"- ⚠️ 冷启动盲区: {', '.join(nd['cold_sectors'][:5])} "
               f"(新板块样本<3, 一票否决)\n")
    # 决策依据
    for entry in nd.get("tuning_log", []):
        if entry.get("source") == "daily_root_cause":
            for r in entry.get("reasons", []):
                md += f"- 依据: {r}\n"
    md += ("\n📁 **明日开机动作:** 推荐前 16:05 跑 "
           "`python3 scripts/daily_root_cause.py` + `auto_tune_next_day.py` "
           "→ 自动覆盖 `data/next_day_strategy.json`\n")
    return md


def format_feishu(date_str, indices, themes, ct, cy, hit_rows,
                   positives, negatives, avg, avg_pos, avg_neg,
                   sh_pct, cyb_pct, kc50_pct, selected, hot_count,
                   gap_md="", gap_rows=None, comparison_date=None,
                   industry=None, dragon=None, pool_note="",
                   gap_source=None, t1=None, pool_mode=None, pool_label=None,
                   pool_attr=None, pool_industries=None,
                   theme_overlap_detail=None,
                   t1_mode=None, t1_label=None, t1_attr=None,
                   t1_theme_detail=None):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    md = (f"📊 **盘后战报｜生成时间 {now} CST｜"
          f"目标交易日 {date_str} 15:00 收盘**\n\n")

    md += "━━━ **行业今日全貌** ━━━\n\n"
    industry = industry or {}
    if industry.get("top"):
        top_text = " / ".join(
            f"{row['name']} {row['change_pct']:+.2f}%" for row in industry["top"][:5]
        )
        # ⚠️ 2026-10-21 修复: bottom 现在是"最差在前"（ds 端已排好），
        # 旧代码用 [-5:] 会取到跌幅榜里最不差的几条 → 跌幅榜标签与内容相反。
        # ⚠️ 2026-11-30（v1.46）: 经 `_industry_bottom_rows()` 取数 ——
        # 数据残缺（complete=False）时返回空，**不把上涨板块当跌幅榜渲染**。
        bottom_text = " / ".join(
            f"{row['name']} {row['change_pct']:+.2f}%"
            for row in _industry_bottom_rows(industry)[:5]
        )
        # ⚠️ 2026-10-27 修复（来源标注缺陷）: 东财双域断连时降级到同花顺行业板块，
        # 旧代码硬编码"东财行业"标签 → 数据来自 THS 却标"东财"，来源标注失实。
        ind_source = industry.get("source", "")
        if ind_source == "ths":
            ind_label = "同花顺行业"
        elif ind_source == "tx":
            # ⚠️ 2026-11-30（v1.46）: 腾讯是**申万一级**（31 个），
            # 与同花顺 90 / 东财 496 粒度不同 → 标注口径，避免横向误比。
            ind_label = "腾讯行业（申万一级）"
        elif "push2" in ind_source:
            ind_label = "东财行业"
        else:
            ind_label = "行业"
        md += f"📈 **{ind_label}涨幅 Top5：** {top_text}\n"
        # ⚠️ **2026-12-09 新增（v1.50）**: 板块宽度**事实披露** —— 涨幅 Top5
        # 在"只有 5 个板块收涨"的日子里**就是全部上涨板块**，看上去像个正常
        # 上涨榜。v1.49 只在"跌幅榜混有上涨板块"分支披露了宽度，真实跌幅榜
        # 分支从未披露 → 用户看不见"84/89 板块在跌"。此处对**所有**分支统一
        # 披露（数据缺失时不编造）。
        _bw_txt, _bw_collapsed = _breadth_disclosure(industry)
        _bw_up = industry.get("up_boards") or 0
        if _bw_txt:
            md += (f"> 📊 **板块宽度：** {_bw_txt}"
                   # ⚠️ **2026-12-16 修订（v1.53）**: "涨幅 Top5 实为**全部**收涨
                   # 板块"只在**收涨板块数 ≤ Top5 条数**时才为真 —— 2026-12-16
                   # 实测 14/90 收涨（Top5 只覆盖其中 5 个），旧文案却写"全部"
                   # → **标签与自身数字打架**（v1.49/v1.50 同族）。改为按
                   # 实际收涨家数分流。
                   + ("　⚠️ 涨幅 Top5 实为**全部**收涨板块，指数被少数主线撑起"
                      if _bw_collapsed and _bw_up <= 5 else
                      ("　⚠️ 全市场仅少数板块收涨，涨幅 Top5 即这些板块的前 5 名"
                       if _bw_collapsed else ""))
                   + "\n")
        # ⚠️ 2026-11-30（v1.46）: **残缺数据不得渲染成"跌幅榜"**。
        # 同花顺行业页按涨跌幅**降序**排列，只拿到第 1 页（50/90）时，
        # `bottom` 实际是"涨幅榜第 46~50 名"—— 全是上涨的板块。
        # 2026-11-30 实测截断时战报输出「跌幅 Bottom5：医疗服务 **+2.65%** /
        # 轨交设备 +2.67% / …」，**把上涨板块标成跌幅榜**，
        # 而真正的跌幅榜（公路铁路运输 -0.72% / 银行 -0.65%）在未抓到的第 2 页。
        # 与 v1.28（东财涨幅/跌幅榜标签与内容相反）同族。
        _ind_complete = industry.get("complete")
        if _ind_complete is False:
            md += (f"⚠️ **{ind_label}跌幅榜暂缺**（仅取到 "
                   f"{industry.get('returned', 0)}/{industry.get('universe', 0)} 个板块，"
                   "第 2 页被 WAF 拦截 —— 取到的都是**涨幅榜前段**，"
                   "**不可当作跌幅榜**，真正的领跌板块未取到）\n")
        else:
            # ⚠️ **2026-12-08 新增（v1.49）**: 普涨日里"跌幅榜"可能**全是正数**
            # —— 跌幅榜是**相对排序**（涨得最少的排前面），不是"下跌的板块"。
            # 2026-12-08 实战：90 个板块 **88 个收涨**，仅白酒 -0.67% /
            # 银行 -0.25% 收跌，但战报照常打印「📉 跌幅 Bottom5：白酒 -0.67% /
            # 银行 -0.25% / **保险 +0.76%** / **机场航运 +1.06%** /
            # **公路铁路运输 +1.47%**」—— 把**上涨**板块挂在"跌幅"标题下，
            # 与 v1.28（东财标签与内容相反）/ v1.46（残缺数据当跌幅榜）同族。
            # 修复: 当**末位仍为正**时改用中性标题"涨幅榜末位（今日普涨）"
            # 并披露收涨/收跌板块数；只有真正含负数时才叫"跌幅 Bottom5"。
            _b_rows = _industry_bottom_rows(industry)
            _b_max = max((float(r.get("change_pct", 0)) for r in _b_rows), default=0.0)
            _b_min = min((float(r.get("change_pct", 0)) for r in _b_rows), default=0.0)
            _up_b = industry.get("up_boards")
            _down_b = industry.get("down_boards")
            _tot_b = industry.get("total") or industry.get("universe") or len(_b_rows)
            _b_neg_n = sum(1 for r in _b_rows if float(r.get("change_pct", 0)) < 0)
            if _b_rows and _b_max > 0:
                # 榜单里**混有上涨板块** → "跌幅 Bottom5"这个标题不成立
                # （2026-12-08: 白酒 -0.67% / 银行 -0.25% 之后紧跟
                #  保险 +0.76% / 机场航运 +1.06% / 公路铁路运输 +1.47%）。
                _cnt_b = (f"{_up_b}/{_tot_b} 板块收涨" if _up_b is not None
                          else "全市场多数板块收涨")
                _mixed = (f"其中仅 {_b_neg_n} 个实际下跌" if _b_neg_n else "无一下跌")
                md += (f"📉 **{ind_label}涨幅榜末位（相对排序，非跌幅榜）：** "
                       f"{bottom_text}\n> 口径：{_cnt_b}；末位{_mixed} —— "
                       f"跌幅榜为**相对排序**（涨得最少者居前），"
                       f"正数表示该板块**仍在上涨**。\n")
            else:
                md += f"📉 **{ind_label}跌幅 Bottom5：** {bottom_text}\n"
        if ind_source == "ths":
            md += (f"> 口径：东财行业板块不可用（{industry.get('error', '原因未知')}），"
                   f"已降级同花顺行业板块（{industry.get('returned', 0)}/"
                   f"{industry.get('universe', 0)} 个）。\n")
        elif ind_source == "tx":
            # ⚠️ 2026-11-30（v1.46）: 腾讯是**申万一级**（31 个），
            # 与同花顺 90 / 东财 496 粒度不同 → 必须披露口径，
            # 否则用户会拿申万一级的"电子 +6.66%"去和同花顺的
            # "半导体 +7.56%"直接比大小（不同口径，不可比）。
            # ⚠️ **2026-12-31 新增（v1.60）**: 旧文案**写死**「同花顺亦被 WAF
            # 拦截」—— 但当日真实原因是 `No module named 'akshare.stock_feature'`
            # （依赖缺失），跟 WAF 无关。把**原因说错**会让用户去排查 WAF/换 IP，
            # 而真正要做的是装依赖。修复: 按真实错误分流措辞。
            _ths_err = industry.get("error", "") or ""
            # ⚠️ 2026-12-31 新增（v1.60）: 错误串里含完整 URL + 查询参数（实测
            # 单行 ~1KB），直接塞进飞书消息会把「行业今日全貌」整段撑爆 → 只
            # 保留**结论部分**（去掉长 URL/查询串），细节留在 stdout 日志里。
            _err_short = re.sub(r"https?://\S+", "<url>", _ths_err)
            _err_short = re.sub(r"\s+", " ", _err_short).strip()
            if len(_err_short) > 140:
                _err_short = _err_short[:137] + "…"
            if "No module named" in _ths_err or "ModuleNotFound" in _ths_err:
                _ths_why = f"同花顺兜底不可用（**依赖缺失**，非 WAF）"
            elif "WAF" in _ths_err:
                _ths_why = f"同花顺亦被 WAF 拦截"
            else:
                _ths_why = f"同花顺兜底亦失败"
            _ths_why += f": {_err_short or '原因未知'}"
            md += (f"> 口径：东财行业板块不可用，已降级**腾讯行业（申万一级，"
                   f"{industry.get('returned', 0)}/{industry.get('universe', 0)} 个）**。"
                   f"⚠️ 申万一级只有 31 个板块，**粒度比同花顺 90 / 东财 496 粗**，"
                   f"板块名与涨跌幅**不可与其它口径直接对比**"
                   f"（{_ths_why}）。\n")
        else:
            md += (f"> 口径：已分页拉取 {industry.get('returned', 0)}/{industry.get('universe', 0)} "
                   f"个行业板块（m:90+t:2 全量）。")
            # ⚠️ 2026-12-03 新增（v1.47）: **分页被截断**时不得宣称"已分页拉取全量"。
            # 东财 `industry_comparison()` 的分页是 `except: break`（单页失败即静默
            # 截断），实测 2026-12-03 只取到 200/496 —— 旧文案仍写"已分页拉取
            # 200/496 个行业板块（m:90+t:2 全量）"，**读起来像拉全了**，
            # 而实际上只覆盖了涨幅靠前的 200 个（真正的领跌板块全在未取到的页）。
            if industry.get("complete") is False:
                md += (f"⚠️ **分页中途失败，实际只取到 "
                       f"{industry.get('returned', 0)}/{industry.get('universe', 0)} "
                       "个板块**（东财分页遇错即截断）—— 覆盖的是**涨幅前段**，"
                       "**领跌板块未取到**，故上方不列跌幅榜。")
            # ⚠️ 2026-11-20 新增（v1.43）: 剔除迷你"伪行业"板块的数目须**如实披露**，
            # 否则用户无法判断榜单是否被 1~2 只成分股的板块占位。
            _tiny = int(industry.get("tiny_dropped") or 0)
            if _tiny:
                md += (f" 已剔除 **{_tiny}** 个成分股 <3 的迷你板块"
                       f"（避免把\"两只票的均值\"当作行业涨幅/跌幅）。")
            md += "\n"
        if "push2delay" in ind_source:
            md += "> 数据源降级：东财 push2 主域断连，已切换官方 push2delay 域。\n\n"
        else:
            md += "\n"
    else:
        md += f"> ⚠️ 东财行业板块不可用：{industry.get('error', '无数据')}；以下用同花顺强势股题材聚合作为 fallback。\n\n"
    md += "🔥 **今日最强题材（热度排行 Top10）：**\n"
    comparison_label = comparison_date or "最近非空日"
    for i, theme in enumerate(themes, 1):
        cnt = ct.get(theme, 0)
        yest = cy.get(theme, 0)
        diff = cnt - yest
        arrow = "↑" if diff > 0 else ("↓" if diff < 0 else "→")
        md += f"{i}️⃣ {theme} — {cnt}次（较{comparison_label} {arrow}{abs(diff)}）\n"
    # ⚠️ 2026-11-20 新增（v1.43）: **题材热度是"涨停股题材出现次数"的频次**，
    # 涨停家数少的冰点日会产出**频次极低但排位靠前**的伪主线。
    # 2026-11-20 实测: 全天仅 30 只涨停（正常 60~150），题材最高频次仅 **2 次**
    # （AI漫剧/光刻胶/电子化学品 各 2 次，其余 7 个题材各 1 次，题材总数 88）
    # → 把"AI漫剧 2次"写成"今日最强题材"会**严重高估**主线强度，
    # 且"明日观察要点"会据此建议"关注 AI漫剧/光刻胶 龙头"（等于建议用户
    # 去追一个当日只有 2 只涨停票支撑的伪主线）。
    # 披露规则: 最高频次 < 4 → 如实说明"无绝对主线"，不把低频次当主线推。
    # ⚠️ 2026-12-04 修订（v1.48）: 阈值与频次改由 `_theme_concentration()`
    # **单一真源**提供 —— 旧代码在此处**另算一遍** `max(ct.get(t) for t in themes)`，
    # 与「明日观察要点」段（v1.47 已改为复用 `_main_line_note()`）口径可能漂移。
    _max_theme_cnt, _total_themes, _top_theme = _theme_concentration(themes, ct)
    if _max_theme_cnt and _max_theme_cnt < 4:
        md += (f"> ⚠️ **今日无绝对主线**：全天涨停仅 {hot_count} 只，题材最高频次仅 "
               f"**{_max_theme_cnt} 次**（题材总数 {_total_themes}）—— 涨停高度分散，"
               f"上述题材**不构成可跟随的主线**，追高胜率低；"
               f"「明日观察要点」中的主线建议请按**低置信度**对待。\n")

    core_pcts = [indices.get(k, {}).get("change_pct", 0)
                 for k in ("sh000001", "sz399001", "sz399006", "sh000688")]
    market_avg = sum(core_pcts) / len(core_pcts)
    other_5 = [indices.get(k, {}).get("change_pct", 0)
               for k in ("sh000001", "sz399001", "sz399006", "sz399005", "sz399300")]
    other_5_avg = sum(other_5) / len(other_5)
    # ⚠️ 2026-11-23 新增（v1.44）: 抽出**排除创业板与科创50**的其余指数，
    # 供 `_cyb_single_surge()` 的价差口径与建议文案共用 —— 避免同一组
    # 数字在"市场特征"与"明日观察要点"两处各算一遍而漂移。
    other_idx_pcts = [indices.get(k, {}).get("change_pct", 0)
                      for k in ("sh000001", "sz399001", "sz399005", "sz399300")]
    sz_pct = indices.get("sz399001", {}).get("change_pct", 0)
    hs300_pct = indices.get("sz399300", {}).get("change_pct", 0)
    market_feature = classify_market_feature(
        market_avg, sh_pct, cyb_pct, kc50_pct, gap_rows or [], other_5_avg,
        other_idx_pcts=other_idx_pcts,
        # ⚠️ v1.50: 传入 industry —— 板块宽度塌陷层需要 up/down_boards
        industry=industry,
    )
    md += f"\n⚠️ **市场特征：** {market_feature}\n"
    md += f"- 四大核心指数平均 {market_avg:+.2f}%｜上证 {sh_pct:+.2f}% / 创业板 {cyb_pct:+.2f}% / 科创50 {kc50_pct:+.2f}%\n\n"

    md += "📈 **大盘收盘表现：**\n"
    name_map = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指",
                "sz399005": "中小100", "sz399300": "沪深300", "sh000688": "科创50"}
    for k in ["sh000001", "sz399001", "sz399006", "sz399005", "sz399300", "sh000688"]:
        v = indices.get(k, {})
        # 2026-08-31 修复: ds.tencent_quote 用 price/last_close 而非 current/prev_close
        cur = v.get("price", v.get("current", 0)) or 0
        md += f"- {name_map[k]} {cur:.2f} ({v.get('change_pct', 0):+.2f}%)\n"

    md += "\n━━━ **候选池命中率** ━━━\n\n"
    if hit_rows:
        md += "> 注：报告 08:03 生成，'baseline' 实为昨日(昨-1)收盘涨跌幅\n\n"
    if pool_note:
        md += f"> {pool_note}\n\n"
    md += "| 代码 | 名称 | baseline | 今日实际 | Δ | 评估 |\n"
    md += "|:----:|:----:|:------:|:------:|:----:|:----:|\n"
    if not hit_rows:
        # ⚠️ v1.31: 区分「上游冰点守卫主动 0 推荐（设计行为）」与「上游报告缺失（故障）」。
        # 两者对用户的含义完全不同：前者是策略主动空仓（不是系统坏了），
        # 后者才是链路故障。旧代码一律写"上游报告缺失"，会把"策略正确地空仓"
        # 误报成"数据丢了"，误导用户排查。
        if pool_note and any(k in pool_note for k in ("Top10 为空", "空表", "候选池为空", "空池")):
            md += "| ⚠️ | 上游冰点守卫短路（0 推荐·设计行为） | N/A | N/A | N/A | 无候选池评估 |\n"
        else:
            md += "| ⚠️ | 上游报告缺失 | N/A | N/A | N/A | 无候选池评估 |\n"
    for code, name, baseline, actual, delta in hit_rows:
        if delta >= 3:
            ev = "✅ 强势延续"
        elif delta >= 0:
            ev = "✅ 延续"
        elif delta >= -3:
            ev = "⚠️ 高位震荡"
        else:
            ev = "❌ 高位回吐"
        md += f"| {code} | {name} | {baseline:+.2f}% | {actual:+.2f}% | {delta:+.2f}% | {ev} |\n"

    if 0 < len(hit_rows) < 7:
        md += f"\n⚠️ **上游 Top10 严重不完整：仅 {len(hit_rows)}/10（完整度 {len(hit_rows)*10}%），样本量不足。**\n"
    elif 7 <= len(hit_rows) < 10:
        md += f"\n⚠️ **上游 Top10 不完整：仅 {len(hit_rows)}/10（完整度 {len(hit_rows)*10}%），统计置信度打折。**\n"
    if hit_rows:
        baseline_avg = sum(r[2] for r in hit_rows) / len(hit_rows)
        continuation_negative = sum(1 for r in hit_rows if r[4] < 0)
        # ⚠️ v1.19/v1.24: 样本量不足时命中率必须带 ⚠️ 前缀，不得以正常数字呈现
        hit_prefix = "⚠️ " if len(hit_rows) < 7 else ""
        md += f"\n{hit_prefix}📊 **命中率：** {len(positives)}/{len(hit_rows)} = {len(positives)/len(hit_rows)*100:.1f}%\n"
        md += f"- 整体均值：{avg:+.2f}% | 正：{avg_pos:+.2f}% | 负：{avg_neg:+.2f}%\n"
        md += f"- baseline均值：{baseline_avg:+.2f}% | {continuation_negative}/{len(hit_rows)} 负延续 | Δ均值：{avg - baseline_avg:+.2f}pp\n"
        md += f"- vs 上证 {sh_pct:+.2f}% 超额：**{avg - sh_pct:+.2f}pp**\n"
        md += f"- vs 四大核心指数均值 {market_avg:+.2f}% 超额：**{avg - market_avg:+.2f}pp**\n"
        # ⚠️ v1.32 候选池偏差归因（skill 交付物 #2: 命中率 vs 预期 + 偏差归因）
        if pool_mode:
            md += f"\n🔍 **偏差归因：{_attr_heading(pool_mode, pool_label)}**\n"
            if pool_attr:
                md += f"- {pool_attr}\n"
            # ⚠️ v1.37（2026-11-10）: 概念级主线命中明细 —— 让用户看到
            # "哪几只候选池持有当日主线题材"，而不是只看到一个合计数字。
            if theme_overlap_detail:
                _name_by_code = {r[0]: r[1] for r in hit_rows}
                ov_parts = " / ".join(
                    f"{d['code']}{_name_by_code.get(d['code'], '')}·{'+'.join(d['themes'])}"
                    for d in theme_overlap_detail[:8]
                )
                md += f"- 主线题材命中明细（概念级）：{ov_parts}\n"
            if pool_industries:
                # ⚠️ v1.37: 旧代码 `[:6]` 静默截断 —— 2026-11-10 实测 8 只候选池
                # 只显示 6 个（603131/600118 被丢），渲染层谎报行业暴露范围。
                # 数据层 8/8 全量可得 → 展示全量，不做静默截断。
                ind_summary = " / ".join(
                    f"{code}·{pool_industries[code]}" for code in
                    [r[0] for r in hit_rows if r[0] in pool_industries]
                )
                if ind_summary:
                    md += f"- 行业暴露：{ind_summary}\n"
    else:
        md += "\n⚠️ **候选池评估：** 上游选股报告 Top10 为空，本次无候选池命中率评估\n"
        md += f"- 大盘参考：上证 {sh_pct:+.2f}%；候选池超额：**N/A**\n"
        # ⚠️ v1.31: 当日池为空时用 T+1 闭环补上"策略到底行不行"的答案。
        # 没有这一段，战报只剩"没数据"，用户拿不到任何策略有效性信息。
        if t1 and t1.get("rows"):
            prev_date = t1.get("prev_date")
            md += (f"\n📈 **T+1 闭环复核（{prev_date} 盘前池 → {date_str} 收盘）：**\n\n")
            md += "> 口径：上一交易日盘前候选池（昨收口径 baseline）在**今日收盘**的真实表现，\n"
            md += f"> 非当日自指比较；今日上证 {sh_pct:+.2f}%\n\n"
            md += "| 代码 | 名称 | baseline(昨收) | 今日实际 | Δ | 评估 |\n"
            md += "|:----:|:----:|:------:|:------:|:----:|:----:|\n"
            for code, name, baseline, actual, delta in t1["rows"]:
                if delta >= 3:
                    ev = "✅ 强势延续"
                elif delta >= 0:
                    ev = "✅ 延续"
                elif delta >= -3:
                    ev = "⚠️ 高位震荡"
                else:
                    ev = "❌ 高位回吐"
                md += f"| {code} | {name} | {baseline:+.2f}% | {actual:+.2f}% | {delta:+.2f}% | {ev} |\n"
            hit_prefix = "⚠️ " if t1["n"] < 7 else ""
            md += (f"\n{hit_prefix}📊 **T+1 命中率：** {t1['hits']}/{t1['n']} = "
                   f"{t1['hit_rate']:.1f}%\n")
            md += (f"- 今日实际均值：{t1['avg']:+.2f}% | "
                   f"baseline均值：{t1['avg_baseline']:+.2f}% | "
                   f"{t1['neg_continuation']}/{t1['n']} 负延续\n")
            md += f"- vs 上证 {sh_pct:+.2f}% 超额：**{t1['alpha_sh']:+.2f}pp**\n"
            best, worst = t1.get("best"), t1.get("worst")
            if best and worst:
                # ⚠️ best/worst 按 **Δ**（延续性）排序，不是按绝对涨跌。
                # 旧写法只打印今日涨跌幅，会出现"最大回吐：+0.45%"这种自相矛盾
                # 的标签（实际是最差 Δ 但当日仍上涨）。两个数都要给。
                md += (f"- 最强延续：{best[1]}({best[0]}) 今日 {best[3]:+.2f}%"
                       f"（Δ {best[4]:+.2f}pp）；"
                       f"最弱延续：{worst[1]}({worst[0]}) 今日 {worst[3]:+.2f}%"
                       f"（Δ {worst[4]:+.2f}pp）\n")
            md += (f"> ⚠️ 样本为**上一交易日**盘前池（{prev_date}），"
                   f"用于回答「策略选股 T+1 是否有效」，**不代表今日新推荐**。\n")
            # ⚠️ 2026-11-13 新增（v1.40）: T+1 闭环复核段也要有**偏差归因**。
            # skill 交付物 #2 是"命中率 vs 预期 + 偏差归因"；此前 T+1 段只给
            # 数字（命中率/均值/超额），不给"为什么"—— 2026-11-13 实战正是
            # 纯数字段：1/10 命中、均值 -3.13%、10/10 负延续，用户看不到
            # "题材方向本身被集中抛售"（命中组 -4.14% vs 未命中组 -1.61%）
            # 这一关键结构，只能自己从表格里推。
            if t1_mode:
                md += (f"\n🔍 **偏差归因（{prev_date} 盘前池 → 今日收盘）："
                       f"{_attr_heading(t1_mode, t1_label)}**\n")
                if t1_attr:
                    md += f"- {t1_attr}\n"
                if t1_theme_detail:
                    _t1_name_by_code = {r[0]: r[1] for r in t1["rows"]}
                    _t1_ov = " / ".join(
                        f"{d['code']}{_t1_name_by_code.get(d['code'], '')}·{'+'.join(d['themes'])}"
                        for d in t1_theme_detail[:8]
                    )
                    md += f"- 主线题材命中明细（概念级）：{_t1_ov}\n"

    md += "\n━━━ **新晋异动 Top5** ━━━\n\n"
    dragon = dragon or {}
    if not dragon.get("rows"):
        md += f"> ⚠️ {dragon.get('note', '龙虎榜无数据')}。以下为候选池外涨停异动代表（20cm优先、题材去重）。\n\n"
    for i, (theme, h) in enumerate(selected, 1):
        pct = h.get("change_pct", 0)
        md += f"{i}️⃣ {h['code']} {h['name']} — {theme} **{pct:+.2f}%**\n"

    md += "\n━━━ **明日观察要点** ━━━\n"
    deltas = [row[3] for row in (gap_rows or [])]
    max_delta = max(deltas, default=0.0)
    min_delta = min(deltas, default=0.0)

    if market_avg < -3.0 and min_delta <= -3.5:
        md += f"1️⃣ **大盘性质：** ⚠️ 极端情绪日（模式⑤）+ 假突破后尾盘跳水；四大指数平均 {market_avg:+.2f}%，最深时点差 {min_delta:+.2f}pp，先观察止跌而非抢反弹\n"
        md += f"2️⃣ **回避：** {_chase_band_hint(hit_rows)}；所谓防御股也须等待量价企稳\n"
        # ⚠️ 2026-11-25 新增（v1.45）: 本分支原先第 3 条是"主线"，**缺"防御方向"**。
        # v1.43 已给同族的"假突破后尾盘跳水型"分支补上防御方向（第 3 条），
        # 但本分支（模式⑤ + 尾盘跳水，杀跌更猛）**漏了** → 违反 skill
        # 推送格式"第 3 条是防御方向"。
        # 2026-11-25 实测: 全市场仅 4/90 板块收涨（医药商业/旅游及酒店/中药/零售，
        # 全是消费医药链），当日真正逆势的方向**必须**给出。
        _kz = _kill_zone_note(industry)
        md += (f"3️⃣ **防御方向：** {_defensive_direction_crash_day(industry)}"
               + (f"；同时 {_kz}\n" if _kz else "\n"))
        md += (f"　　**主线（低置信度）：** 观察{', '.join(themes[:4])}龙头次日溢价 —— "
               f"{_main_line_note(themes, ct, hot_count)}\n")
    elif market_avg < -3.0:
        md += f"1️⃣ **大盘性质：** ⚠️ 极端情绪日！四大指数平均 {market_avg:+.2f}%，关注明日缩量止跌信号\n"
        md += f"2️⃣ **回避：** {_chase_band_hint(hit_rows)}（系统性杀跌时回吐最明显）\n"
        # ⚠️ 2026-11-25 新增（v1.45）: 补防御方向（数据驱动），同 v1.45 修复。
        _kz = _kill_zone_note(industry)
        md += (f"3️⃣ **防御方向：** {_defensive_direction_crash_day(industry)}"
               + (f"；{_kz}\n" if _kz else "\n"))
    elif max_delta >= 3.5:
        md += f"1️⃣ **大盘性质：** 📈 假平稳真急涨型！最大正时点差 {max_delta:+.2f}pp，14:45 谨慎判断被收盘强势推翻；明日先验量能，避免高潮追涨\n"
        md += f"2️⃣ **主线持续性：** {', '.join(themes[:3])}龙头若高开不回落且成交不萎缩50%，反弹结构延续；集体低开则防一日游\n"
        # ⚠️ 2026-11-30 新增（v1.46）: 本分支原先**自己拼**候选池文案:
        #   f"{len(positives)}/{len(hit_rows)}命中但仅较上证 {avg - sh_pct:+.2f}pp…"
        # 当日候选池为空（冰点守卫短路）时 `avg` 是**空集的 0.0** → 战报输出
        # 「0/0命中但仅较上证 -1.89pp、较四大核心指数 -3.67pp」——
        # **给用户一个不存在的平均值**，且无视同屏已算出的 T+1 闭环复核
        # （2026-11-30 实测 0/2 = 0.0% / 均值 -0.77% / 超额 -2.65pp）。
        # 这正是 v1.44 抽出 `_pool_advice_line()` 要根治的缺陷，但**该分支
        # 当时没被改到**（v1.45 的教训：修「先验证据再断言」必须遍历全部
        # 同族分支）。此处改为复用 `_pool_advice_line()` 单一真源。
        md += (f"3️⃣ **候选池修正：** {_pool_advice_line(hit_rows, positives, avg, sh_pct, t1)}；"
               f"回避 {_chase_band_hint(hit_rows)}，优先今日新主线回踩确认标的\n")
    elif min_delta <= -3.5:
        md += f"1️⃣ **大盘性质：** ⚠️ 假突破后尾盘跳水型！最深时点差 {min_delta:+.2f}pp，盘中建议已被收盘推翻\n"
        md += "2️⃣ **回避：** 追高强势股与高Beta小盘股，先看次日开盘量能\n"
        # ⚠️ 2026-11-20 新增（v1.43）: 本分支原先只给"回避 + 主线"两点，
        # **缺"防御方向"** —— 而 skill 的推送格式明确要求第 3 条是防御方向
        # （弱势市场下的抗跌板块）。今天恰是防御板块独涨的一天
        # （国有大型银行Ⅲ +2.39% / 股份制银行Ⅲ +1.05% / 电信运营商 +1.46%，
        # 而全市场 89/90 板块下跌），不给防御方向等于把当日唯一有效的
        # 结构信息丢掉。且必须**数据驱动**（v1.31/v1.33/v1.35 三次踩坑纪律）。
        _kz = _kill_zone_note(industry)
        md += (f"3️⃣ **防御方向：** {_defensive_strong_industries(industry)} —— "
               "今日是**跌多涨少**的结构，防御板块相对抗跌即为当日有效方向"
               + (f"；同时 {_kz}\n" if _kz else "\n"))
        md += (f"　　**主线（低置信度）：** 关注{', '.join(themes[:3])}能否扛住杀跌 —— "
               f"{_main_line_note(themes, ct, hot_count)}\n")
    elif (flip := _find_v_flip(gap_rows, market_avg)) is not None:
        # ⚠️ 2026-10-21 新增（v1.28）: 单点 V 型反转 → 盘中读数被收盘推翻
        # ⚠️ 2026-11-23 修订（v1.44）: 改用 `_find_v_flip()` **单一真源**。
        # 旧代码在这里用 `any(跨零点) and max_delta >= 2.0` 判定 —— 两个条件
        # **可以来自不同指数**：2026-11-23 实测 科创50 +0.30%→-0.26%（跨零点，
        # Δ 仅 -0.56pp）+ 创业板 +0.76%→+3.08%（Δ +2.32pp，不跨零点）→ 两个条件
        # 各自满足却**没有任何一行同时满足** → 走兜底元组打印
        # 「某指数 14:45 **+0.00%** → 收盘 **+0.00%**（Δ=**+2.32pp**）」
        # —— **自相矛盾的假数据**，且与同屏"市场特征：➡️ 震荡"直接打架
        # （市场特征那边要求大盘整体为负，当日 +1.23% 不满足 → 判"震荡"）。
        # 现在两处共用 `_find_v_flip()` → 同一真源，不可能再打架。
        flip_name, flip_v1445, flip_v1500, flip_delta = flip
        md += (f"1️⃣ **大盘性质：** 🔄 单点V型反转！{flip_name} 14:45 {flip_v1445:+.2f}% → 收盘 {flip_v1500:+.2f}%"
               f"（Δ={flip_delta:+.2f}pp），四大核心指数均值 {market_avg:+.2f}% —— 盘中\"冰点\"读数已被收盘推翻，"
               f"明日{flip_name}能否延续是首要验证点\n")
        md += (f"2️⃣ **主线持续性：** {', '.join(themes[:3])} 龙头若高开不回落且成交不萎缩50%则结构延续；"
               f"若{flip_name}再度翻绿则今日翻红属尾盘脉冲而非趋势反转\n")
        md += f"3️⃣ **候选池修正：** {_pool_advice_line(hit_rows, positives, avg, sh_pct, t1)}\n"
    elif sh_pct < -1.5 and kc50_pct < -5:
        md += f"1️⃣ **大盘性质：** ⚠️ 平稳转急跌型！创业板/科创50收盘 {cyb_pct:+.2f}%/{kc50_pct:+.2f}%\n"
        md += "2️⃣ **回避：** 追高强势股 + 小盘题材投机\n"
        md += f"3️⃣ **主线：** 关注{', '.join(themes[:3])}龙头股是否扛住杀跌\n"
    elif ((other_5_avg is not None and kc50_pct < -2.0 and cyb_pct < -1.5 and sh_pct > -0.5)
              or _growth_dump_spread(cyb_pct, kc50_pct, sh_pct)):
        # ⚠️ 2026-10-26 新增（v1.29）: 主板稳态 + 成长方向杀跌（结构性分化）
        # 明日观察要点要指出"成长杀跌但候选池跑赢"的仓位含义：结构市不追成长回撤。
        # ⚠️ 2026-11-03 修订（v1.34）: ① 触发条件并入价差口径（见 _growth_dump_spread）；
        # ② 删除 v1.29 写死的"+1.01pp 超额 / 9/10 负延续"（2026-10-26 当天的快照），
        #    改为按**当日实测**候选池数据生成；③ 删除写死的"半导体/元件"板块名，
        #    改为数据驱动的跌幅榜；④ 防御建议按当日红利防御真实涨跌给出。
        pool_neg_cont = sum(1 for r in hit_rows if r[4] < 0) if hit_rows else 0
        if hit_rows:
            pool_line = (f"候选池 {len(positives)}/{len(hit_rows)} 命中、较上证 "
                         f"{avg - sh_pct:+.2f}pp、{pool_neg_cont}/{len(hit_rows)} 负延续")
        else:
            pool_line = "候选池无有效样本，不据此调仓"
        md += (f"1️⃣ **大盘性质：** 📊 主板稳态（上证 {sh_pct:+.2f}%）+ 成长方向杀跌"
               f"（创业板 {cyb_pct:+.2f}% / 科创50 {kc50_pct:+.2f}%），结构性分化——"
               f"明日看点是成长杀跌是否向主板扩散（上证跌破 -1.5% 即确认）\n")
        # ⚠️ 2026-11-03 修订（v1.34）: "今日热度回落"是**写死**的措辞，
        # 但当日 Top3 题材里 羊字辈 ↑2 / 固态电池 ↑2 / 三季报增长 ↓16 ——
        # 混合方向，说"回落"与数据不符。改为按当日**实际**环比方向描述。
        _top3 = themes[:3]
        _diffs = [(t, ct.get(t, 0) - cy.get(t, 0)) for t in _top3]
        _up = sum(1 for _, d in _diffs if d > 0)
        _down = sum(1 for _, d in _diffs if d < 0)
        if _up > _down:
            _heat_dir = "热度整体回升"
        elif _down > _up:
            _heat_dir = "热度整体回落"
        else:
            _heat_dir = "热度方向分化"
        md += (f"2️⃣ **主线持续性：** {', '.join(_top3)} {_heat_dir}"
               f"（对比 {comparison_date or '上期'}），"
               f"延续条件：龙头不跌停、成交不萎缩50%；"
               f"{_drag_direction_note(industry)}，"
               f"先看企稳再接\n")
        # ⚠️ **2026-12-22 修订（v1.56）**: 旧文案写死「不追昨日+4%强势股」——
        # ① **写死**的阈值与当日候选池真实 baseline 无关（v1.45 同型缺陷）；
        # ② 更严重: 2026-12-22 实测候选池 **9/9 只** baseline 全在
        # **+4.45%~+4.97%**（无一例外都在「+4% 一线」），而当日**唯一上涨**
        # 的 000837 秦川机床 **+6.16%**（baseline +4.51%）**也落在该区间内**
        # → 「不追昨日+4%强势股」会劝用户**避开自己当日最强的赢家**，
        # 与同屏表格（✅ 延续 +6.16%）**直接矛盾** —— 这正是 v1.54/v1.55
        # 在 `_chase_band_hint()` 里修掉的同类缺陷，但**本分支从未接入**
        # 该单一真源（只在模式⑤/⑦ 等分支用）。
        # 修复: 本分支的回避区间统一走 `_chase_band_hint(hit_rows)`（含
        # 「今日上涨的标的不在此列」点名），**不再写死 +4%**。
        md += (f"3️⃣ **防御/仓位：** {pool_line}；追高资金退潮期优先低位补涨方向，"
               f"回避 {_chase_band_hint(hit_rows)}。{_defensive_strong_industries(industry)} —— "
               f"防御方向按当日真实涨跌选，不要凭固定印象买红利\n")
    elif (cyb_pct >= 2.0 and kc50_pct >= 1.5 and sh_pct < 1.0) or _growth_lead_spread(cyb_pct, kc50_pct, sh_pct):
        # ⚠️ 2026-10-28 新增（v1.31）: 成长领涨型（主板滞涨 + 成长集体走强）
        # 建议方向必须与"成长强、主板弱"的资金流向一致 —— 旧的"央企/红利对冲"
        # 在这种日子里恰好买在今日最弱的板块（当日白酒/证券/银行/保险全跌）。
        md += (f"1️⃣ **大盘性质：** 📈 成长领涨型（结构性走强）—— 创业板 {cyb_pct:+.2f}% / "
               f"科创50 {kc50_pct:+.2f}% 明显强于上证 {sh_pct:+.2f}%，"
               f"四大核心指数均值 {market_avg:+.2f}%；{_breadth_phrase(industry)}，"
               f"明日看点是成长能否延续、主板能否补涨\n")
        md += (f"2️⃣ **主线持续性：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、"
               f"成交不萎缩50%；{_growth_top_industries(industry)}，"
               f"明日若成长高开回落而主板补涨，说明是单日资金切换而非趋势\n")
        md += (f"3️⃣ **防御方向：** ⚠️ 今日{_defensive_weak_industries(industry)}，"
               f"{_defensive_hedge_note(industry)} —— 明日防御应转向"
               f"**跟随主线的高景气分支**（当日涨幅榜前列："
               f"{_growth_top_branch_names(industry)}），红利仅作低位观察而非对冲盘\n")
    elif (kc50_pct >= 1.5 and cyb_pct <= 0.0 and other_5_avg is not None
          and (kc50_pct - other_5_avg) >= 1.5):
        # ⚠️ 2026-11-19 新增（v1.42）: 科创50 单点独涨型 —— 建议必须指向
        # "**科创/半导体链单点走强、其余板块普跌**"这一真实结构，**不能**给
        # "红利防御对冲"（当日红利实际全线下跌，见 _defensive_strong_industries）。
        md += (f"1️⃣ **大盘性质：** 📈 科创50 单点独涨型（结构性分化）—— 科创50 "
               f"{kc50_pct:+.2f}% 独强，而创业板 {cyb_pct:+.2f}% / 上证 {sh_pct:+.2f}% "
               f"普跌（其余 5 指数均值 {other_5_avg:+.2f}%），四大核心均值仅 "
               f"{market_avg:+.2f}%；{_breadth_phrase(industry, '属**单一方向（科创/半导体链）资金抱团**')}，"
               f"明日看点是科创50 能否延续、其余板块能否止跌\n")
        md += (f"2️⃣ **主线持续性：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、"
               f"成交不萎缩50%；当日强势方向为 {_kc50_lead_themes(themes)}，"
               f"明日若科创50 高开回落而主板补涨，说明是单日资金切换而非趋势\n")
        md += (f"3️⃣ **防御方向：** ⚠️ 今日{_defensive_weak_industries(industry)} —— "
               "红利/防御在普跌日**没有对冲价值**，勿作底仓；仓位应集中在"
               f"**跟随科创主线的高景气分支**（当日科创链强势题材："
               f"{_kc50_lead_themes(themes)}），其余板块观望\n")
    elif _cyb_single_surge(cyb_pct, kc50_pct, other_idx_pcts):
        # ⚠️ 2026-11-23 新增（v1.44）: **创业板 单点独涨型** —— 与上面
        # "科创50 单点独涨型"是**镜像场景**，此前没有对应建议分支。
        # 2026-11-23 实战: 创业板 **+3.08%** / 深证 +1.93% / 中小100 +1.04%
        # / 上证 **+0.15%** / 沪深300 **+0.09%** / 科创50 **-0.26%**
        # —— 成长单边走强、科创50 翻绿、主板权重滞涨；151 只涨停、人形机器人
        # 41 只涨停、题材最高频次 39 次 → **有绝对主线**，属结构性行情。
        # 建议必须指向"跟随创业板成长主线"，**不能**给"红利防御对冲"
        # （当日保险 -1.72% / 银行 -0.21% / 煤炭 -0.13% 全部走弱）。
        md += (f"1️⃣ **大盘性质：** 📈 创业板 单点独涨型（结构性分化）—— 创业板 "
               f"{cyb_pct:+.2f}% 独强（深证 {sz_pct:+.2f}% 跟上），而科创50 "
               f"{kc50_pct:+.2f}% 翻绿、上证 {sh_pct:+.2f}% / 沪深300 {hs300_pct:+.2f}% "
               f"滞涨，四大核心均值 {market_avg:+.2f}%；{_breadth_phrase(industry, '属**单一方向（创业板成长主线）资金抱团**')}，"
               f"明日看点是创业板能否延续、科创50/主板能否跟上\n")
        md += (f"2️⃣ **主线持续性：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、"
               f"成交不萎缩50%；当日强势方向为 {_cyb_lead_themes(themes)}，"
               f"明日若创业板高开回落而主板补涨，说明是单日资金切换而非趋势\n")
        md += (f"3️⃣ **防御方向：** ⚠️ 今日{_defensive_weak_industries(industry)} —— "
               "红利/防御在成长单边走强日**没有对冲价值**，勿作底仓；仓位应集中在"
               f"**跟随创业板主线的成长分支**（当日涨幅榜前列："
               f"{_growth_top_branch_names(industry)}）；{_pool_advice_line(hit_rows, positives, avg, sh_pct, t1)}\n")
    elif _cyb_single_dump(cyb_pct, kc50_pct, other_idx_pcts):
        # ⚠️ 2026-12-04 新增（v1.48）: **创业板 单点独跌型** 建议分支 —— 与
        # 上面「创业板 单点独涨型」是**镜像场景**（下跌方向），此前没有对应
        # 建议分支 → 战报「市场特征」与「明日观察要点」两屏各说各话。
        # 2026-12-04 实战: 创业板 **-4.48%** / 深证 -3.03% / 中小100 -2.56%
        # / 科创50 -1.60% / 沪深300 -1.33% / 上证 -1.24%；全市场 **88/90
        # 板块下跌**，仅白酒 +2.23% / 银行 +0.40% 收涨 → 杀跌高度集中在
        # **创业板成长链**（电子化学品 -7.52% / 元件 -6.48% / 电池 -6.02% /
        # 能源金属 -6.29%），主板与红利防御逆势抗跌。
        # 建议必须指向"**回避创业板成长链 + 跟随当日真正抗跌方向**"，
        # **不能**套用"红利防御对冲"（当日红利确实抗跌，但抗跌家数仅 2/90，
        # 且涨幅微弱 → 必须如实披露其"不构成有效防御"，见 _defensive_direction_crash_day）。
        md += (f"1️⃣ **大盘性质：** 📉 创业板 单点独跌型（结构性分化）—— 创业板 "
               f"{cyb_pct:+.2f}% 单点重挫，而科创50 {kc50_pct:+.2f}% / 上证 "
               f"{sh_pct:+.2f}% / 沪深300 {hs300_pct:+.2f}% 相对抗跌，四大核心均值 "
               f"{market_avg:+.2f}%；杀跌**高度集中在创业板成长链**而非全市场普跌，"
               f"明日看点是创业板链能否止跌、主板红利抗跌能否延续\n")
        md += (f"2️⃣ **主线持续性：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、"
               f"成交不萎缩50%；{_drag_direction_note(industry)}，"
               f"先看企稳再接\n")
        md += (f"3️⃣ **防御方向：** {_defensive_direction_crash_day(industry)}；"
               f"回避创业板成长链的追跌反弹，{_pool_advice_line(hit_rows, positives, avg, sh_pct, t1)}，"
               f"回避 {_chase_band_hint(hit_rows)}\n")
    else:
        # ⚠️ **2026-12-09 新增（v1.50）**: 兜底分支的"防御方向"必须在
        # **宽度塌陷日**用 `_defensive_direction_crash_day()`（披露"仅 N/89
        # 个板块收涨、不构成有效防御"），而不是 `_defensive_strong_industries()`
        # （只按红利关键词说"未领涨"）—— 2026-12-09 实战: 89 个板块仅 5 个
        # 收涨，旧文案输出「红利防御板块今日未领涨（银行 -0.01% 均为下跌）」
        # 仿佛只是红利没领涨，**完全看不见当日 84/89 板块在跌**。
        _bc_fb = _breadth_collapse_state(industry)
        _bd_fb = _breadth_broad_state(industry)
        if _bc_fb:
            # ⚠️ **2026-12-16 修订（v1.53）**: "指数被少数权重股托住"是**写死**
            # 的方向性措辞 —— 2026-12-16 实测四大核心均值 **+0.36%**（指数是
            # **涨**的），旧文案却说"被…托住"（暗示指数被托着不跌），与同屏
            # 打印的指数数字**方向打架**；且当日撑起指数的是**成长主线**
            # （自动化设备 +1.44% / 元件 +1.23% / 消费电子 +1.13%），说成
            # "权重股"又是**板块名写死**（v1.38 同族缺陷）。
            # 修复: 按 market_avg 方向分流 + 板块名数据驱动。
            _hold = ("指数被少数主线拉起、绝大多数板块在跌"
                     if market_avg > 0 else
                     "指数被少数权重股托住、绝大多数板块在跌")
            md += (f"1️⃣ **大盘：** ⚠️ 指数温和但板块宽度塌陷 —— 上证 {sh_pct:+.2f}%，"
                   f"四大核心均值 {market_avg:+.2f}%，但全市场仅 {_bc_fb['up']}/"
                   f"{_bc_fb['total']} 个板块收涨（{_bc_fb['down']} 个收跌）："
                   f"**{_hold}**"
                   f"（今日逆势方向：{_growth_top_industries(industry)}）；"
                   f"关注明日开盘30分钟量能与板块宽度能否修复\n")
        elif _bd_fb:
            # ⚠️ **2026-12-14 新增（v1.51）**: 宽度**普涨**日的兜底分支不得说
            # "震荡" —— 2026-12-14 实战: 上证 +0.10%（四大核心均值 -0.04%），
            # 但 77/89 板块收涨（86.5%），指数只是被半导体链（科创50 -1.10%）
            # 拖住。旧文案「上证 +0.10%，震荡」与同屏「板块面普涨」打架，
            # 会让用户误以为今天是个没方向的日子而错过主线。
            # ⚠️ **2026-12-31 新增（v1.60）**: "拖累方向"必须指**真正收跌**的
            # 板块。2026-12-31 实测（31 个板块 30 涨 1 跌，末位 家用电器
            # +0.08% / 食品饮料 +0.11% 仍在**上涨**）：旧文案把相对排序末位
            # 直接当"拖累方向"点名，与**同屏**「涨幅榜末位（相对排序，
            # 非跌幅榜）… 正数表示该板块仍在上涨」**直接打架**。
            # 修复: 走 `_drag_direction_note()`（只列 change_pct < 0 的板块）。
            # ⚠️ **2026-12-31 新增（v1.60）**: "指数走平"是**写死**的措辞 ——
            # 只在指数真的走平时成立。2026-12-31 实测四大核心均值 **+1.40%**
            # （上证 +0.76% / 深证 +1.68% / 创业板 +1.45% / 科创50 +1.69%），
            # 旧文案仍写「指数走平是被少数冷门链拖累」→ 与**同屏**打印的
            # 指数数字**方向打架**（把一个普涨日说成"指数被拖累"）。
            # 修复: 按 market_avg 方向分流（与上方定性层对称）。
            if market_avg >= 0.5:
                md += (f"1️⃣ **大盘：** 📈 板块面普涨 + 指数同步走强 —— 上证 "
                       f"{sh_pct:+.2f}%，四大核心均值 {market_avg:+.2f}%，全市场 "
                       f"{_bd_fb['up']}/{_bd_fb['total']} 个板块收涨"
                       f"（仅 {_bd_fb['down']} 个收跌）：**指数与板块同步走强，"
                       f"赚钱效应扩散**"
                       f"（{_drag_direction_note(industry)}）；"
                       f"关注明日主线能否延续与量能能否跟上\n")
            else:
                md += (f"1️⃣ **大盘：** 📊 指数走平但板块面普涨 —— 上证 {sh_pct:+.2f}%，"
                       f"四大核心均值 {market_avg:+.2f}%，但全市场 {_bd_fb['up']}/"
                       f"{_bd_fb['total']} 个板块收涨（仅 {_bd_fb['down']} 个收跌）："
                       f"**多数板块在涨，指数走平是被少数冷门链拖累**"
                       f"（{_drag_direction_note(industry)}）；"
                       f"关注明日主线能否延续与拖累链是否止跌\n")
        else:
            md += f"1️⃣ **大盘：** 上证 {sh_pct:+.2f}%，{'强势' if sh_pct > 1.5 else ('震荡偏弱' if sh_pct < -1 else '震荡')}；关注明日开盘30分钟量能\n"
        md += f"2️⃣ **主线：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、成交不萎缩50%\n"
        # ⚠️ 2026-12-03 新增（v1.47）: 兜底分支**必须**给出候选池指引。
        # 旧代码兜底分支只有"大盘/主线/防御方向"三条 —— 当日候选池**全军覆没**
        # （2026-12-03 实战: 0/3 命中、均值 -3.39%、**3/3 负延续**、Δ均值
        # -7.00pp、baseline 均值 +3.61%）时，"明日观察要点"整段**只字未提**
        # 候选池 → 用户看完战报不知道池子为何全灭、该回避哪一类标的。
        # 与 v1.44 `_pool_advice_line()` 同一纪律：**有数据就说数据**，
        # 池子失效时必须显式给出失效证据 + 回避区间（`_chase_band_hint()`
        # 按当日**真实 baseline** 给区间，不写死）。
        _fb_def = (_defensive_direction_crash_day(industry) if _bc_fb
                   else _defensive_strong_industries(industry))
        md += (f"3️⃣ **防御方向：** {_fb_def} —— "
               "防御方向按当日真实涨跌选，不要凭固定印象买红利；"
               f"{_pool_advice_line(hit_rows, positives, avg, sh_pct, t1)}，"
               f"回避 {_chase_band_hint(hit_rows)}\n")
    if gap_md:
        # 外发正文只保留数据源文件名，不泄露本机绝对路径。
        gap_md = re.sub(r"(?<=数据源：)(?:/[^\s（]+/)+", "", gap_md)
        md += gap_md
    elif gap_rows:
        # ⚠️ 2026-10-27 修复（时点差静默缺失缺陷）: 未触发也必须显式披露
        # （skill v1.13/v1.19 规范），否则"盘中报告缺失的静默降级"与
        # "稳态日"在战报里不可区分。
        # ⚠️ v2026-12-02: 权威源接管 / 文件指数列失真时，**不得**再打印
        # _gap_source_warning() 的"真实盘中快照"背书 —— 那是对未核验源的信任断言。
        src_name = (gap_source or "").rsplit("/", 1)[-1]
        max_abs = max((abs(r[3]) for r in gap_rows), default=0.0)
        _gs_label = getattr(gap_source, "label", None)
        _gs_disc = getattr(gap_source, "disclosure", None)
        if _gs_label:
            # 14:45 数值来自权威分钟线快照 —— 数据源标签换成权威源，并披露文件问题
            src_name = _gs_label
            src_warn = (_gs_disc or "").rstrip("；") + "；"
            tail = "最大 |Δ| {x:.2f}pp < 2.0pp 阈值未触发，盘中信号与收盘方向一致。"
        elif _gs_disc:
            # 文件指数列失真且无权威源可校验 —— 只披露，不背书
            src_warn = _gs_disc
            tail = ("最大 |Δ| {x:.2f}pp —— ⚠️ 该源指数列存在失真行，"
                    "Δ 数值不可信，不作为时点差结论。")
        else:
            src_warn = _gap_source_warning(gap_source, date_str)
            tail = "最大 |Δ| {x:.2f}pp < 2.0pp 阈值未触发，盘中信号与收盘方向一致。"
        md += (f"\n> 时点差：数据源 {src_name}（{len(gap_rows)}/6 指数）{src_warn}"
               + tail.format(x=max_abs) + "\n")
    else:
        # ⚠️ 2026-12-07 修复（v1.49）: 旧文案写死"无 14:45 盘中报告且尾盘选股.md
        # 不可用"—— 2026-12-07 实战里**两句话都是假的**：14:45 报告确实存在
        # （只是指数列为空），尾盘选股.md 也确实存在（14:55，有 4 行指数）。
        # 现在按 gap_source.disclosure 如实区分三种情形：文件不存在 /
        # 文件存在但指数列为空 / 权威源也取不到。
        _disc_else = getattr(gap_source, "disclosure", None) if gap_source else None
        if _disc_else:
            md += (f"\n> 时点差：{_disc_else.rstrip('；')}；"
                   "以下全部按 15:00 收盘数据复盘。\n")
        else:
            md += ("\n> 时点差：⚠️ 无 14:45 盘中报告且尾盘选股.md 不可用，"
                   "无法对比盘中→收盘；以下全部按 15:00 收盘数据复盘。\n")

    # v2026-09-09 (Phase 12): 根因分析 + 次日调参摘要
    # 读 data/daily_root_cause.json + data/next_day_strategy.json, 拼成飞书卡片
    try:
        from pathlib import Path as _P
        import json as _json
        _nd = None
        _rc = None
        _DATA = _P(__file__).parent.parent / "data"
        _rc_path = _DATA / "daily_root_cause.json"
        _nd_path = _DATA / "next_day_strategy.json"
        if _rc_path.exists():
            _rc = _json.loads(_rc_path.read_text(encoding="utf-8"))
        if _nd_path.exists():
            _nd = _json.loads(_nd_path.read_text(encoding="utf-8"))

        if _rc and _nd:
            md += phase12_section(date_str, _rc, _nd)
    except Exception as _phase12_err:
        md += f"\n⚠️ Phase 12 根因 section 加载失败: {_phase12_err}\n"

    md += "\n⚠️ **仅供参考，不构成投资建议**\n"
    return md


def format_full_report(date_str, indices, themes, ct, cy, hit_rows,
                       positives, negatives, avg, avg_pos, avg_neg,
                       sh_pct, cyb_pct, kc50_pct, selected, hot_count,
                       feishu_md=None):
    """完整落盘报告；复用已验证的飞书正文，避免两套市场定性漂移。"""
    if feishu_md is not None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return (f"# AAna 盘后战报 — {date_str}\n\n"
                f"> **生成时间：** {now}\n"
                f"> **目标交易日：** {date_str} 15:00 收盘\n"
                f"> **数据源：** 腾讯收盘行情 + 东财行业板块 + 同花顺强势股；龙虎榜不可用时明确降级\n\n"
                f"{feishu_md}\n")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    name_map = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指",
                "sz399005": "中小100", "sz399300": "沪深300", "sh000688": "科创50"}

    md = f"""# AAna 盘后战报 — {date_str}

> **生成时间：** {now}
> **数据源：** 腾讯 qt.gtimg.cn（收盘价）+ 同花顺 zx.10jqka.com.cn（题材归因）
> **样本量：** {hot_count} 只强势股 + {len(hit_rows)} 只候选池
> **触发方式：** AAna 复盘报告 autopilot (cron 17:00)

---

## 一、大盘收盘表现

| 指数 | 收盘价 | 涨跌幅 | 评价 |
|:----:|:------:|:------:|:----:|
"""
    for k in ["sh000001", "sz399001", "sz399006", "sz399005", "sz399300", "sh000688"]:
        v = indices.get(k, {})
        # 2026-08-31 修复: ds.tencent_quote 用 price/last_close 而非 current/prev_close
        cur = v.get("price", v.get("current", 0)) or 0
        pct = v.get("change_pct", 0)
        md += f"| {name_map[k]} | {cur:.2f} | {pct:+.2f}% | {eval_index(pct)} |\n"

    md += f"""
---

## 二、今日最强题材（热度排行 Top10）

| 排名 | 题材 | 出现次数 | 较昨日 |
|:----:|:----:|:--------:|:------:|
"""
    for i, theme in enumerate(themes, 1):
        cnt = ct.get(theme, 0)
        yest = cy.get(theme, 0)
        diff = cnt - yest
        arrow = "↑" if diff > 0 else ("↓" if diff < 0 else "→")
        md += f"| {i} | {theme} | {cnt} | {arrow}{abs(diff)} |\n"

    md += f"""
---

## 三、候选池命中率（v2.5 选股报告 Top10）

> **数据口径警示**：报告生成于开盘前 08:03，"baseline" 列实为**昨日收盘涨跌幅**，非当日预期。
> 正确评估：Δ = 当日实际涨跌幅 − baseline（衡量"延续性"）

| 排名 | 代码 | 名称 | baseline (昨收) | 今日实际 | Δ | 评估 |
|:----:|:----:|:----:|:------:|:------:|:----:|:----:|
"""
    if not hit_rows:
        md += "| ⚠️ | N/A | 上游报告缺失 | N/A | N/A | N/A | 无候选池评估 |\n"
    for i, (code, name, baseline, actual, delta) in enumerate(hit_rows, 1):
        if delta >= 3:
            ev = "✅ 强势延续"
        elif delta >= 0:
            ev = "✅ 延续"
        elif delta >= -3:
            ev = "⚠️ 高位震荡"
        else:
            ev = "❌ 高位回吐"
        md += f"| {i} | {code} | {name} | {baseline:+.2f}% | {actual:+.2f}% | {delta:+.2f}% | {ev} |\n"

    if hit_rows:
        md += f"""
**统计：**
- 命中率：{len(positives)}/{len(hit_rows)} = {len(positives)/len(hit_rows)*100:.1f}%
- 整体均值：{avg:+.2f}%
- 正收益均值：{avg_pos:+.2f}%（{len(positives)} 只）
- 负收益均值：{avg_neg:+.2f}%（{len(negatives)} 只）
- **vs 上证 {sh_pct:+.2f}% 超额：{avg - sh_pct:+.2f}%**
- vs 创业板 {cyb_pct:+.2f}% 超额：{avg - cyb_pct:+.2f}%
"""
    else:
        md += f"""
**统计：**
- ⚠️ 上游选股报告 Top10 为空，本次无候选池命中率评估
- 大盘参考：上证 {sh_pct:+.2f}% / 创业板 {cyb_pct:+.2f}%
- 候选池超额：**N/A**
"""

    md += f"""
---

## 四、归因分析

"""
    if hit_rows:
        sorted_hits = sorted(hit_rows, key=lambda x: x[4], reverse=True)
        best = sorted_hits[0]
        worst = sorted_hits[-1]
        md += f"**最强延续：** {best[1]}({best[0]}) Δ={best[4]:+.2f}%\n\n"
        md += f"**最大回吐：** {worst[1]}({worst[0]}) Δ={worst[4]:+.2f}%\n\n"
        if avg > sh_pct + 1:
            md += f"✅ 候选池整体跑赢大盘 {avg - sh_pct:+.2f}%，策略有效\n"
        elif avg < sh_pct - 1:
            md += f"⚠️ 候选池跑输大盘 {abs(avg - sh_pct):.2f}%，需审视板块分布\n"
        else:
            md += f"➡️ 候选池与大盘持平（差额 {avg - sh_pct:+.2f}%），中性表现\n"

    md += f"""
---

## 五、新晋异动 Top5（候选池外）

| # | 代码 | 名称 | 题材标签 | 今日涨幅 |
|:-:|:----:|:----:|:--------|:------:|
"""
    for i, (theme, h) in enumerate(selected, 1):
        pct = h.get("change_pct", 0)
        md += f"| {i} | {h['code']} | {h['name']} | {theme}+... | **{pct:+.2f}%** |\n"

    md += f"""
---

## 六、明日观察要点

1. **大盘性质：** 上证 {sh_pct:+.2f}%，{'强势行情' if sh_pct > 1.5 else ('震荡偏强' if sh_pct > 0 else '震荡偏弱')}；关注明日开盘30分钟量能
2. **主线持续性：** {', '.join(themes[:3])} — 延续条件：龙头不跌停、成交额不萎缩50%
3. **防御方向：** 央企/红利股作为底仓对冲

---

## 七、关键提示

- ⚠️ 本报告基于 17:00 收盘数据生成（数据源：腾讯 + 同花顺）
- 候选池"baseline"实为昨日涨跌幅，Δ 衡量延续性
- 飞书推送 bot: `cli_a934f5a889619bd6` → user `ou_5d0124d26ed21365f74764fcb9fa01b7`
- 关联脚本：`scripts/run_afterhours.py`

---

*📊 AAna 盘后战报 v1.2 | {now}*
"""
    return md


def send_feishu(md, dry=False):
    """推送飞书。

    ⚠️ 2026-10-28 新增（v1.31）: **cron 自动投递场景下默认跳过手动推送**。
    本 cron 的最终回复会由 Hermes 自动投递到 origin chat
    (oc_936c9bc353220399455da6c1a919eb62) —— 再手动 lark-cli 推一遍会造成
    **重复消息**（2026-10-26 实际发生：手动 om_x100b62dbe4b... + cron
    om_x100b62dbe20... 两条内容相同的战报）。

    跳过条件（任一命中即跳过，不推送）：
      - 环境变量 HERMES_CRON_AUTO_DELIVERY=1（cron 环境由 Hermes 注入时推荐设置）
      - 环境变量 AANA_SKIP_FEISHU=1
    手动/交互场景（直接跑脚本、不在 cron 里）仍会正常推送。
    用 --force-feishu 可强制推送（即使在自动投递环境）。
    """
    if dry:
        print("=== DRY RUN: 飞书Markdown ===")
        print(md)
        return
    if os.environ.get("AANA_FORCE_FEISHU") == "1":
        pass
    elif (os.environ.get("HERMES_CRON_AUTO_DELIVERY") == "1"
          or os.environ.get("AANA_SKIP_FEISHU") == "1"):
        print("ℹ️ 跳过飞书手动推送（cron 自动投递环境，避免重复消息）")
        return
    try:
        from lark_push import push_markdown
        ok, detail = push_markdown(md, user_id=FEISHU_USER)
        if ok:
            print(f"✅ 飞书推送成功")
            print(detail[:200])
        else:
            print(f"❌ 飞书推送失败: {detail}")
    except Exception as e:
        print(f"❌ 飞书推送失败: {type(e).__name__}: {e}")


def _trading_day_status(date_str):
    """(is_trading, reason) — 非交易日守卫。

    ⚠️ 2027-01-01 新增（v1.61）: 15:30 的 cron 按工作日调度，**固定日期节假日
    落在周一~周五时会照常触发**（2027-01-01 元旦 = 周五）。此时数据源会静默
    回落到**上一交易日**（腾讯行情时间戳仍是 20261231、同花顺 getharden 对
    非交易日返回上一交易日的 79 条记录），而当日 `选股报告.md` 也是同批陈旧
    数据的重跑 → "候选池命中率" 与收盘价**自指**，产出看似合理实则虚假的数字。
    因此非交易日直接短路，不写文件、不推送。

    导入/解析失败一律 fail-open（返回 True），避免误杀交易日。
    """
    try:
        from generate_report import is_trading_day as _itd
    except Exception:
        return True, ""
    try:
        ok, reason = _itd(date_str)
        return bool(ok), (reason or "")
    except Exception:
        return True, ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("date", nargs="?", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--dry", action="store_true", help="只输出不推送")
    parser.add_argument("--no-feishu", action="store_true", help="不推送飞书")
    parser.add_argument("--force-feishu", action="store_true",
                        help="强制推送飞书（即使在 cron 自动投递环境）")
    parser.add_argument("--force", action="store_true",
                        help="非交易日也强制生成（仅调试用）")
    args = parser.parse_args()

    if not args.force:
        _ok, _reason = _trading_day_status(args.date)
        if not _ok:
            print(f"⏸️ 非交易日（{_reason or '休市'}）— {args.date} "
                  f"不生成盘后战报（未写文件、未推送）")
            return

    print(f"=== A股盘后战报 {args.date} ===")
    feishu_md, full_md = generate_full_report(args.date)

    if args.dry:
        print("\n=== 飞书 Markdown (DRY) ===")
        print(feishu_md)
        return

    report_path = f"{REPORT_DIR}/{args.date}-盘后战报.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(full_md)
    print(f"✅ 报告已保存: {report_path}")

    if args.force_feishu:
        os.environ["AANA_FORCE_FEISHU"] = "1"
    if not args.no_feishu:
        send_feishu(feishu_md, dry=False)


if __name__ == "__main__":
    main()
