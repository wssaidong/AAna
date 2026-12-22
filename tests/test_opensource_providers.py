"""
tests/test_opensource_providers.py — 开源库族适配器 + 跨源交叉校验 单测

版本: v1.0 (2026-12-22)

覆盖:
  ① 开源库族注册进既有 registry（不破坏原三源的能力矩阵）
  ② 各适配器把第三方库的原始返回归一成契约 shape（list[dict] + adjust 口径标注）
  ③ **失败必须抛 ProviderRequestError**（绝不允许把失败伪装成空数据）
  ④ 复权口径如实标注（qfq / raw）—— 跨源比对的前提
  ⑤ crosscheck: 一致 / 静默错误 / 口径分组 / 源数不足
  ⑥ akshare 版本兼容层（旧接口名回填）

⚠️ 硬约束: 本文件 **禁止访问外网** —— autouse fixture 封死 socket.connect，
   第三方库全部用内存桩顶替。
"""

import os
import socket
import sys
import types

import pytest

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(PROJECT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from providers import registry as preg  # noqa: E402
from providers.base import (  # noqa: E402
    ProviderCapabilities,
    ProviderRequestError,
)
from providers.crosscheck import audit_codes, cross_check_daily  # noqa: E402
from providers.opensource import (  # noqa: E402
    AdataProvider,
    AkshareProvider,
    AshareProvider,
    EasyquotationProvider,
    EfinanceProvider,
)


@pytest.fixture(autouse=True)
def _block_network(monkeypatch):
    """封死所有 socket 连接 —— 任何真实网络访问都会让测试直接失败。"""
    def _blocked(*args, **kwargs):
        raise AssertionError("测试禁止访问外网: 检测到真实 socket 连接")

    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)
    yield


@pytest.fixture
def clean_registry():
    saved = dict(preg._REGISTRY)
    saved_errors = dict(preg._PROBE_ERRORS)
    preg.clear_registry()
    try:
        yield preg
    finally:
        preg.clear_registry()
        preg._REGISTRY.update(saved)
        preg._PROBE_ERRORS.update(saved_errors)


class FakeFrame:
    """极简 DataFrame 替身（只提供 len / to_dict）"""

    def __init__(self, rows):
        self._rows = rows

    def __len__(self):
        return len(self._rows)

    def to_dict(self, orient="records"):
        assert orient == "records"
        return list(self._rows)


# ======================================================================
# ① 注册
# ======================================================================

def test_opensource_family_registered():
    names = preg.list_providers()
    for expected in ("akshare", "adata", "efinance", "ashare", "easyquotation"):
        assert expected in names, f"{expected} 应已注册"


def test_registration_does_not_break_primary_source():
    """新增源不能抢走既有主源（能力矩阵首位仍是 tencent）"""
    matrix = preg.build_capability_matrix()
    assert matrix["daily"]["provider"] == "tencent"
    assert matrix["realtime"]["provider"] == "tencent"


def test_opensource_adapters_satisfy_contract():
    for cls in (AkshareProvider, AdataProvider, EfinanceProvider, AshareProvider,
                EasyquotationProvider):
        inst = cls()
        assert isinstance(inst.name, str) and inst.name
        assert isinstance(inst.capabilities, ProviderCapabilities)
        for method in ("get_daily", "get_realtime", "get_instruments"):
            assert callable(getattr(inst, method))


# ======================================================================
# ② 归一化 + 口径标注
# ======================================================================

def test_akshare_daily_normalizes_and_marks_caliber(monkeypatch):
    fake = types.ModuleType("akshare")
    captured = {}

    def _hist(**kw):
        captured.update(kw)
        return FakeFrame([
            {"日期": "2026-12-17", "开盘": 10.0, "收盘": 10.5, "最高": 10.8,
             "最低": 9.9, "成交量": 123456},
            {"日期": "2026-12-18", "开盘": 10.6, "收盘": 11.0, "最高": 11.2,
             "最低": 10.4, "成交量": 234567},
        ])

    fake.stock_zh_a_hist_em = _hist
    monkeypatch.setitem(sys.modules, "akshare", fake)

    rows = AkshareProvider().get_daily(["000001"], "", "", "stock")
    assert len(rows) == 2
    assert rows[0]["code"] == "000001"
    assert rows[1]["date"] == "2026-12-18"
    assert rows[1]["close"] == 11.0
    assert rows[1]["adjust"] == "qfq", "必须标注真实复权口径"
    assert rows[1]["source"] == "akshare"
    assert captured["symbol"] == "000001"


def test_adata_uses_int_adjust_type(monkeypatch):
    """adata 的 adjust_type 是 int 枚举（0/1/2），传字符串会炸 —— 必须转 int"""
    fake = types.ModuleType("adata")
    captured = {}

    class _M:
        @staticmethod
        def get_market(**kw):
            captured.update(kw)
            return FakeFrame([
                {"日期": "2026-12-18", "开盘": 10.0, "收盘": 10.2, "最高": 10.3,
                 "最低": 9.9, "成交量": 100},
            ])

    fake.stock = types.SimpleNamespace(market=_M())
    monkeypatch.setitem(sys.modules, "adata", fake)

    rows = AdataProvider().get_daily(["000001"], "", "", "stock")
    assert captured["adjust_type"] == 1
    assert isinstance(captured["adjust_type"], int)
    assert rows[0]["adjust"] == "qfq"


def test_efinance_uses_stock_codes_param(monkeypatch):
    """efinance 的参数名是 stock_codes（不是 code）—— 实测签名"""
    fake = types.ModuleType("efinance")
    captured = {}

    def _hist(**kw):
        captured.update(kw)
        return FakeFrame([
            {"日期": "2026-12-18", "开盘": 1.0, "收盘": 1.1, "最高": 1.2,
             "最低": 0.9, "成交量": 10},
        ])

    fake.stock = types.SimpleNamespace(get_quote_history=_hist)
    monkeypatch.setitem(sys.modules, "efinance", fake)

    rows = EfinanceProvider().get_daily(["000001"], "", "", "stock")
    assert "stock_codes" in captured
    assert captured["stock_codes"] == "000001"
    assert captured["fqt"] == 1
    assert rows[0]["adjust"] == "qfq"


def test_easyquotation_realtime_normalizes(monkeypatch):
    fake = types.ModuleType("easyquotation")
    raw = {"sz000001": {"name": "平安银行", "now": 12.34, "close": 12.0,
                        "open": 12.1, "high": 12.5, "low": 11.9,
                        "volume": 1000, "turnover": 2000,
                        "date": "2026-12-18", "time": "15:00:00"}}

    class _Q:
        @staticmethod
        def market_snapshot(prefix=False):
            return raw

    fake.use = staticmethod(lambda source: _Q())
    monkeypatch.setitem(sys.modules, "easyquotation", fake)

    rows = EasyquotationProvider().get_realtime(symbols=["000001"])
    assert len(rows) == 1
    assert rows[0]["code"] == "000001"
    assert rows[0]["price"] == 12.34
    assert rows[0]["name"] == "平安银行"
    assert rows[0]["source"] == "easyquotation"


def test_easyquotation_has_no_daily():
    with pytest.raises(ProviderRequestError):
        EasyquotationProvider().get_daily(["000001"], "", "", "stock")


def test_ashare_vendored_outside_project_dir():
    """Ashare.py 只能落在 ~/.aana/vendor —— 不得污染项目目录"""
    assert AshareProvider.VENDOR_DIR.startswith(os.path.expanduser("~"))
    assert PROJECT not in AshareProvider.VENDOR_DIR


# ======================================================================
# ③ 失败必须抛错（不许伪装成空数据）
# ======================================================================

def test_akshare_failure_raises_not_empty(monkeypatch):
    fake = types.ModuleType("akshare")

    def _boom(**kw):
        raise RuntimeError("上游改版了")

    fake.stock_zh_a_hist_em = _boom
    monkeypatch.setitem(sys.modules, "akshare", fake)

    with pytest.raises(ProviderRequestError) as ei:
        AkshareProvider().get_daily(["000001"], "", "", "stock")
    assert "上游改版了" in str(ei.value)


def test_akshare_empty_result_raises(monkeypatch):
    """空结果 = 接口异常（不是"今天没数据"）→ 同样必须抛错"""
    fake = types.ModuleType("akshare")
    fake.stock_zh_a_hist_em = lambda **kw: FakeFrame([])
    monkeypatch.setitem(sys.modules, "akshare", fake)

    with pytest.raises(ProviderRequestError) as ei:
        AkshareProvider().get_daily(["000001"], "", "", "stock")
    assert "空结果" in str(ei.value)


def test_missing_library_raises_provider_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "adata", None)   # import 失败
    with pytest.raises(ProviderRequestError):
        AdataProvider().get_daily(["000001"], "", "", "stock")


# ======================================================================
# ④⑤ 跨源交叉校验
# ======================================================================

class _StubProvider:
    """按标的-日期返回指定收盘价的假 provider（走 registry 接口）"""

    def __init__(self, name, close, adjust="qfq", error=None):
        self.name = name
        self.capabilities = ProviderCapabilities(daily=True)
        self._close = close
        self._adjust = adjust
        self._error = error

    def get_daily(self, symbols, start_time, end_time, asset_type="stock"):
        if self._error:
            raise ProviderRequestError(self._error)
        return [{"code": symbols[0], "date": "2026-12-18", "open": 10.0,
                 "high": 10.5, "low": 9.5, "close": self._close,
                 "volume": 100, "adjust": self._adjust, "source": self.name}]

    def get_realtime(self, universes=None, symbols=None):
        return []

    def get_instruments(self, asset_type="stock"):
        return []


def test_crosscheck_consistent_sources_pass(clean_registry):
    clean_registry.register_provider(_StubProvider("a", 10.0))
    clean_registry.register_provider(_StubProvider("b", 10.0))
    r = cross_check_daily("000001", "2026-12-18")
    assert r["ok"] is True
    assert r["n_ok"] == 2
    assert r["max_diff_pct"] == 0.0


def test_crosscheck_detects_silent_error(clean_registry):
    """核心用例：两个源都"成功"但价格不同 → 必须判为不一致（静默错误检测）"""
    clean_registry.register_provider(_StubProvider("a", 10.0))
    clean_registry.register_provider(_StubProvider("b", 11.0))
    r = cross_check_daily("000001", "2026-12-18")
    assert r["ok"] is False
    assert r["max_diff_pct"] > 9.0
    assert "口径不一致" in r["verdict"]


def test_crosscheck_does_not_mix_calibers(clean_registry):
    """qfq 与 raw 混比会出假差异 → 必须分组，不计入 max_diff"""
    clean_registry.register_provider(_StubProvider("a", 10.0, adjust="qfq"))
    clean_registry.register_provider(_StubProvider("b", 30.0, adjust="raw"))
    r = cross_check_daily("000001", "2026-12-18")
    assert r["max_diff_pct"] == 0.0
    assert set(r["groups"]) == {"qfq", "raw"}


def test_crosscheck_insufficient_sources(clean_registry):
    clean_registry.register_provider(_StubProvider("a", 10.0))
    r = cross_check_daily("000001", "2026-12-18", min_sources=2)
    assert r["ok"] is False
    assert r["verdict"] == "源数不足"


def test_crosscheck_records_provider_error(clean_registry):
    clean_registry.register_provider(_StubProvider("a", 10.0))
    clean_registry.register_provider(_StubProvider("b", None, error="限流了"))
    r = cross_check_daily("000001", "2026-12-18")
    assert r["sources"]["b"]["close"] is None
    assert "限流了" in r["sources"]["b"]["error"]
    assert r["n_ok"] == 1


def test_crosscheck_missing_date_is_reported(clean_registry):
    class _NoDate(_StubProvider):
        def get_daily(self, symbols, start_time, end_time, asset_type="stock"):
            return [{"code": symbols[0], "date": "2026-12-17", "close": 10.0,
                     "adjust": "qfq"}]

    clean_registry.register_provider(_NoDate("a", 10.0))
    r = cross_check_daily("000001", "2026-12-18")
    assert r["sources"]["a"]["close"] is None
    assert "无 2026-12-18" in r["sources"]["a"]["error"]


def test_audit_codes_summary(clean_registry):
    clean_registry.register_provider(_StubProvider("a", 10.0))
    clean_registry.register_provider(_StubProvider("b", 10.0))
    report = audit_codes(["000001", "600519"], "2026-12-18")
    assert report["n_codes"] == 2
    assert report["n_ok"] == 2
    assert report["n_mismatched"] == 0


# ======================================================================
# ⑥ akshare 版本兼容层
# ======================================================================

def test_ak_compat_restores_removed_names():
    import akshare as ak
    from data import ak_compat  # noqa: F401  (import 即打补丁)

    assert hasattr(ak, "stock_zh_a_hist"), "旧接口名必须被别名回填"
    assert hasattr(ak, "stock_zh_index_daily"), "旧指数接口必须被适配器回填"
    assert hasattr(ak, "stock_financial_abstract"), "既有 52 处调用不能受影响"
    assert hasattr(ak, "stock_zyjs_ths")


def test_ak_compat_index_symbol_mapping():
    from data.ak_compat import _em_symbol
    assert _em_symbol("000300") == "sh000300"
    assert _em_symbol("sh000300") == "sh000300"
