"""
AAna 数据源 Provider 契约层 — 开源库适配器（AKShare / ADATA / efinance / Ashare / easyquotation）

版本: v2.0 (2026-12-22)

为什么加这一族（2026-12-22 实测依据）
--------------------------------------------------------------------------------
AAna 原有三源（腾讯 / 新浪 / 东财）**全靠手写 HTTP**，没有交叉校验：
  · 上游改版 → 该源静默返回错值 → 回测/推荐全错且无告警
  · 三源同时挂 → 全链路断（实测 2026-12-22 东财 push2 限流时，
    akshare 抛 Push2RateLimitError，AAna 自研东财直连同一时刻一起挂）
  · 三个源里腾讯/新浪/东财各写一遍解析，改一个字段要改三处

开源库这一族补的是**「广度 + 冗余」**：
  · AKShare  23.8k 星 / 312 个版本 / **2026-12-21 仍在发版**（上游改版后当天有人修）
  · ADATA    5.5k 星 / 多源融合 + 动态代理（自愈能力）
  · efinance 4.2k 星 / 走东财（**与自研东财直连同源** —— 换它不等于换风险源）
  · Ashare   4.0k 星 / 单文件，腾讯+新浪双内核自动热备
  · easyquotation 5.5k 星 / 200ms 全市场实时快照（盘中补数据用）

契约遵循（与 providers/base.py 完全一致）
--------------------------------------------------------------------------------
  · 只返回 list[dict]（纯 Python），**不把 pandas 对象泄给调用方**
  · 任何"请求失败/返回空"都必须 raise ProviderRequestError，
    绝不允许把失败伪装成"成功的空数据"（这是本层最重要的语义）
  · **额外带一个 adjust 字段**（qfq/hfq/raw）标注该行的真实复权口径 ——
    这是跨源比对的前提：qfq 与 raw 混比必然出假差异（quotes.py 里记录过
    002178 除权日 3.73% 假跌幅的实测案例）

每个适配器都必须满足的能力位声明（按各自真实支持情况，不多报）：
  akshare      daily ✅ instruments ✅ financial ✅
  adata        daily ✅ instruments ✅
  efinance     daily ✅
  ashare       daily ✅ minute ✅
  easyquotation realtime ✅
"""

from __future__ import annotations

import os
import sys
import time
from typing import Any, Optional

from .base import AssetType, ProviderCapabilities, ProviderRequestError

__all__ = [
    "AkshareProvider",
    "AdataProvider",
    "EfinanceProvider",
    "AshareProvider",
    "EasyquotationProvider",
]

DEFAULT_BARS = 120


# ======================================================================
# 公共工具
# ======================================================================


def _import_lib(lib: str):
    """导入第三方库；缺失时抛 ProviderRequestError（而不是静默返回空）"""
    try:
        return __import__(lib)
    except Exception as e:
        raise ProviderRequestError(f"未安装 {lib}: {e}") from e


def _rows_to_bars(rows: list[dict], code: str, adjust: str) -> list[dict]:
    """第三方库的原始行 → AAna 统一 bar shape（附 adjust 口径标注）"""
    out: list[dict] = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        # ⚠️ 日期字段可能是 None/nan（Ashare 的 reset_index() 列名是 date 不是 index）
        raw_date = r.get("date") or r.get("index") or r.get("日期") or ""
        d = str(raw_date)[:10]
        if not d or d.lower() in ("none", "nan", "nat"):
            continue
        close = r.get("close")
        if close is None:
            continue
        try:
            close = float(close)
        except (TypeError, ValueError):
            continue
        def _f(v):
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                return None
        out.append({
            "code": code, "date": d,
            "open": _f(r.get("open")), "high": _f(r.get("high")),
            "low": _f(r.get("low")), "close": close,
            "volume": _f(r.get("volume")),
            "adjust": adjust,          # ← 口径标注：跨源比对靠它分组
            "source": "",
        })
    out.sort(key=lambda x: x["date"])
    return out


def _df_to_rows(df: Any) -> list[dict]:
    """pandas DataFrame → list[dict]（空/None 一律视为失败，由调用方抛错）"""
    if df is None:
        return []
    if isinstance(df, dict):          # 多标的时是 {code: DataFrame}
        df = next(iter(df.values()), None)
    if df is None or len(df) == 0:
        return []
    try:
        return df.to_dict("records")
    except Exception as e:
        raise ProviderRequestError(f"DataFrame 转换失败: {e}") from e


def _window(start_time: str, end_time: str, bars: int = DEFAULT_BARS) -> tuple[str, str]:
    """把契约的 (start_time, end_time) 换算成第三方库要的日期区间。

    契约里传空串表示"取最近 N 根"（探测函数就是这么调的）。
    """
    from datetime import datetime, timedelta
    end = end_time or datetime.now().strftime("%Y%m%d")
    if not start_time:
        start = (datetime.now() - timedelta(days=max(30, int(bars * 2.2)))).strftime("%Y%m%d")
    else:
        start = start_time.replace("-", "")
    return start, end


class _OpenSourceProvider:
    """开源库适配器公共骨架"""

    name = "opensource"
    capabilities = ProviderCapabilities(daily=True)
    source_name = ""

    # ── 子类实现 ──
    def _fetch_daily(self, code: str, start: str, end: str) -> tuple[list[dict], str]:
        raise NotImplementedError

    def _fetch_instruments(self) -> list[dict]:
        raise ProviderRequestError(f"{self.name} 不提供标的清单")

    # ── 契约实现 ──
    def get_daily(
        self,
        symbols: list[str],
        start_time: str,
        end_time: str,
        asset_type: AssetType = "stock",
    ) -> list[dict]:
        if not symbols:
            raise ProviderRequestError(f"{self.name}: 未提供任何标的代码")
        if asset_type != "stock":
            raise ProviderRequestError(f"{self.name}: 只支持 asset_type='stock'")
        start, end = _window(start_time, end_time)
        rows: list[dict] = []
        for code in symbols:
            code = str(code).strip()[:6]
            try:
                raw, adjust = self._fetch_daily(code, start, end)
            except ProviderRequestError:
                raise
            except Exception as e:
                raise ProviderRequestError(
                    f"{self.name} 行情请求失败({code}): {e.__class__.__name__}: {e}"
                ) from e
            if not raw:
                raise ProviderRequestError(
                    f"{self.name} 行情返回空结果({code}), 判定为接口异常而非无数据"
                )
            for r in raw:
                r["source"] = self.source_name
            rows.extend(raw)
        return rows

    def get_instruments(self, asset_type: AssetType = "stock") -> list[dict]:
        return self._fetch_instruments()

    def get_realtime(self, universes=None, symbols=None) -> list[dict]:
        raise ProviderRequestError(f"{self.name} 不提供实时快照")


# ======================================================================
# 各开源库适配器
# ======================================================================


class AkshareProvider(_OpenSourceProvider):
    """AKShare 适配器 —— 覆盖最广、上游改版后修复最快（312 版 / 昨日仍在发版）"""

    name = "akshare"
    source_name = "akshare"
    capabilities = ProviderCapabilities(daily=True, instruments=True, financial=True)

    def _fetch_daily(self, code: str, start: str, end: str) -> tuple[list[dict], str]:
        ak = _import_lib("akshare")
        # 1.20.46 起 stock_zh_a_hist 更名为 stock_zh_a_hist_em（兼容层也会兜底）
        fn = getattr(ak, "stock_zh_a_hist_em", None) or getattr(ak, "stock_zh_a_hist")
        if fn is None:
            raise ProviderRequestError("akshare 缺少 stock_zh_a_hist_em")
        df = fn(symbol=code, period="daily", start_date=start, end_date=end, adjust="qfq")
        rows = df.to_dict("records") if df is not None and len(df) else []
        bars = _rows_to_bars(
            [{"date": r.get("日期"), "open": r.get("开盘"), "high": r.get("最高"),
              "low": r.get("最低"), "close": r.get("收盘"), "volume": r.get("成交量")}
             for r in rows], code, "qfq")
        return bars, "qfq"

    def _fetch_instruments(self) -> list[dict]:
        ak = _import_lib("akshare")
        df = ak.stock_info_a_code_name()
        if df is None or len(df) == 0:
            raise ProviderRequestError("akshare 标的清单返回空")
        out = []
        for r in df.to_dict("records"):
            out.append({"code": str(r.get("code", ""))[:6], "name": r.get("name", ""),
                        "market": "SH" if str(r.get("code", "")).startswith(("6", "9")) else "SZ",
                        "source": self.source_name})
        return out

    def get_financial(self, code: str) -> list[dict]:
        """财务摘要（既有 deep_analysis 脚本已在用同一接口，这里纳入契约层）"""
        ak = _import_lib("akshare")
        df = ak.stock_financial_abstract(symbol=str(code)[:6])
        if df is None or len(df) == 0:
            raise ProviderRequestError(f"akshare 财务摘要返回空({code})")
        rows = df.to_dict("records")
        return [{"code": str(code)[:6], "report_date": str(r.get("报告日期", ""))[:10],
                 **{k: v for k, v in r.items() if k != "报告日期"},
                 "source": self.source_name} for r in rows]


class AdataProvider(_OpenSourceProvider):
    """ADATA 适配器 —— 多数据源融合 + 动态代理，自愈能力最好"""

    name = "adata"
    source_name = "adata"
    capabilities = ProviderCapabilities(daily=True, instruments=True)

    def _fetch_daily(self, code: str, start: str, end: str) -> tuple[list[dict], str]:
        adata = _import_lib("adata")
        # 实测签名: get_market(stock_code, start_date, end_date, k_type=1, adjust_type: int)
        #   adjust_type: 0不复权 1前复权 2后复权
        df = adata.stock.market.get_market(
            stock_code=code,
            start_date=f"{start[:4]}-{start[4:6]}-{start[6:8]}",
            end_date=f"{end[:4]}-{end[4:6]}-{end[6:8]}",
            k_type=1, adjust_type=1,
        )
        rows = _df_to_rows(df)
        bars = _rows_to_bars(
            [{"date": r.get("日期"), "open": r.get("开盘"), "high": r.get("最高"),
              "low": r.get("最低"), "close": r.get("收盘"), "volume": r.get("成交量")}
             for r in rows], code, "qfq")
        return bars, "qfq"

    def _fetch_instruments(self) -> list[dict]:
        adata = _import_lib("adata")
        df = adata.stock.info.all_code()
        rows = _df_to_rows(df)
        out = []
        for r in rows:
            c = str(r.get("stock_code", ""))[:6]
            if not c:
                continue
            out.append({"code": c, "name": r.get("short_name", ""),
                        "market": r.get("exchange", ""), "source": self.source_name})
        return out


class EfinanceProvider(_OpenSourceProvider):
    """efinance 适配器 —— 走东财（⚠️ 与 AAna 自研东财直连同源，换它不等于换风险源）"""

    name = "efinance"
    source_name = "efinance"
    capabilities = ProviderCapabilities(daily=True)

    def _fetch_daily(self, code: str, start: str, end: str) -> tuple[list[dict], str]:
        ef = _import_lib("efinance")
        # 实测签名: get_quote_history(stock_codes, beg='19000101', end='20500101', klt=101, fqt=1)
        df = ef.stock.get_quote_history(stock_codes=code, beg=start, end=end,
                                         klt=101, fqt=1)
        rows = _df_to_rows(df)
        bars = _rows_to_bars(
            [{"date": r.get("日期"), "open": r.get("开盘"), "high": r.get("最高"),
              "low": r.get("最低"), "close": r.get("收盘"), "volume": r.get("成交量")}
             for r in rows], code, "qfq")
        return bars, "qfq"


class AshareProvider(_OpenSourceProvider):
    """Ashare 适配器 —— 单文件、腾讯+新浪双内核自动热备；日线为不复权

    ⚠️ Ashare 不在 PyPI（只有一个 Ashare.py），首次使用时自动拉到 ~/.aana/vendor/，
       不污染项目目录（遵守 AAna 的项目边界铁律）。
    """

    name = "ashare"
    source_name = "ashare"
    capabilities = ProviderCapabilities(daily=True, minute=True)

    VENDOR_DIR = os.path.expanduser("~/.aana/vendor")
    VENDOR_URL = "https://raw.githubusercontent.com/mpquant/Ashare/main/Ashare.py"

    @classmethod
    def _ensure_module(cls):
        if "Ashare" in sys.modules:
            return sys.modules["Ashare"]
        os.makedirs(cls.VENDOR_DIR, exist_ok=True)
        local = os.path.join(cls.VENDOR_DIR, "Ashare.py")
        if not os.path.exists(local):
            import urllib.request
            req = urllib.request.Request(cls.VENDOR_URL,
                                         headers={"User-Agent": "Mozilla/5.0"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    content = r.read()
            except Exception as e:
                raise ProviderRequestError(f"Ashare.py 下载失败: {e}") from e
            if b"def get_price" not in content:      # 防止抓到 HTML 错误页
                raise ProviderRequestError("Ashare.py 内容异常（未找到 get_price）")
            with open(local, "wb") as f:
                f.write(content)
        import importlib.util
        spec = importlib.util.spec_from_file_location("Ashare", local)
        if spec is None or spec.loader is None:
            raise ProviderRequestError("Ashare.py 加载失败")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules["Ashare"] = mod
        return mod

    @staticmethod
    def _to_records(df) -> list[dict]:
        """Ashare 的 df index 名是空串（不是 'index'）→ 显式把第一列改名为 date"""
        r = df.reset_index()
        if len(r.columns) and r.columns[0] not in ("date", "日期"):
            r = r.rename(columns={r.columns[0]: "date"})
        return r.to_dict("records")

    def _fetch_daily(self, code: str, start: str, end: str) -> tuple[list[dict], str]:
        Ashare = self._ensure_module()
        prefix = "sh" if code.startswith(("60", "68", "90", "5")) else "sz"
        df = Ashare.get_price(f"{prefix}{code}", frequency="1d", count=DEFAULT_BARS)
        if df is None or len(df) == 0:
            return [], "raw"
        bars = _rows_to_bars(self._to_records(df), code, "raw")
        return bars, "raw"

    def get_minute(self, code, frequency: str = "5m", count: int = 120) -> list[dict]:
        """分钟线（Ashare 的强项：新浪/腾讯双内核自动切换）

        ⚠️ capabilities.probe_minute 是以 `get_minute([PROBE_SYMBOL], count=5)` 的形式
        调用的（传列表），所以这里必须同时接受 str 和 list。
        """
        if isinstance(code, (list, tuple)):
            code = code[0] if code else ""
        code = str(code)[:6]
        Ashare = self._ensure_module()
        prefix = "sh" if code.startswith(("60", "68", "90", "5")) else "sz"
        df = Ashare.get_price(f"{prefix}{code}", frequency=frequency, count=count)
        if df is None or len(df) == 0:
            raise ProviderRequestError(f"Ashare 分钟线返回空({code}, {frequency})")
        return _rows_to_bars(self._to_records(df), code, "raw")


class EasyquotationProvider:
    """easyquotation 适配器 —— 200ms 全市场实时快照（盘中补数据用）

    注意: 本适配器 **不提供日线**（easyquotation 只有快照），故 daily=False。
    """

    name = "easyquotation"
    source_name = "easyquotation"
    capabilities = ProviderCapabilities(realtime=True)

    def get_realtime(self, universes=None, symbols=None) -> list[dict]:
        eq = _import_lib("easyquotation")
        codes = list(symbols or [])
        if not codes:
            raise ProviderRequestError("easyquotation: 未提供任何标的代码")
        try:
            q = eq.use("sina")
            raw = q.market_snapshot(prefix=True) or {}
        except Exception as e:
            raise ProviderRequestError(f"easyquotation 快照请求失败: {e}") from e
        if not raw:
            raise ProviderRequestError("easyquotation 返回空快照, 判定为接口异常")

        out = []
        for code in codes:
            c = str(code).strip()[:6]
            key = ("sh" if c.startswith(("60", "68", "90", "5")) else
                   ("bj" if c.startswith(("43", "83", "87", "88", "92")) else "sz")) + c
            item = raw.get(key)
            if not item:
                continue
            try:
                price = float(item.get("now"))
            except (TypeError, ValueError):
                continue
            if price <= 0:
                continue
            out.append({
                "code": c, "name": item.get("name", ""), "price": price,
                "open": item.get("open"), "high": item.get("high"), "low": item.get("low"),
                "close": item.get("close"), "volume": item.get("volume"),
                "amount": item.get("turnover"),
                "date": item.get("date", ""), "time": item.get("time", ""),
                "source": self.source_name,
            })
        if not out:
            raise ProviderRequestError("easyquotation: 请求的标的均无有效快照")
        return out

    def get_daily(self, symbols, start_time, end_time, asset_type="stock"):
        raise ProviderRequestError("easyquotation 不提供日线（只有实时快照）")

    def get_instruments(self, asset_type="stock"):
        raise ProviderRequestError("easyquotation 不提供标的清单")
