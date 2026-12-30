#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-30 (周三·交易日·盘前) — 当日报告 Top10 表 10 只 · 全部 +2.96%~+4.61% 红盘
当日报告 = reports/2026-12-30-选股报告.md (2026-12-30 08:01:53 盘前版, 主链 cron 生成)
基准 = 12-29 周二收盘 (信息冻结点; 报告涨跌幅=昨收=12-29 口径):
      上证 3562.50 +0.25% · 深成 +0.42% · 创业板 +0.23% · 科创50 +0.38% → 四均 +0.32%
      · 大盘平均 +0.30% · 涨停 60/跌停 15 · 情绪 63 回暖/仓位 70% (12-29 晚调参: 阈值 63/仓位 45%)
候选池 = Top10 表 10 只: 603298 杭叉(#1, 止损28.52) / 603232 格尔(#2, 25.74) / 603122 合富(#3, 11.38)
      / 600536 中国软件(#4, 29.87) / 600776 东方通信(#5, 12.13) / 603997 继峰(#6, 11.23)
      / 603307 扬州金泉(#7, 31.29) / 000555 神州信息(#8, 14.30) / 002724 海洋王(#9, 11.54)
      / 002017 东信和平(#10, 20.53); 潜力股 section 另有 002248 华东数控 / 001332 锡装股份
      (仅 section 推荐, 口径同 12-29 先例不入主池, 预取核验: 002248 归母-30.75% PE123 PB26.47,
      001332 归母-53.97% Q3单季转亏 → 均不过铁律, 排除合理)
深度排名: 603997 78.7买入 > 600776 68.0增持 > 603298 63.7观察 > 002017 55.0观察 > 603232 54.7观察
      > 000555 52.0观察 > 603307 49.4观察 > 603122 46.2观察 > 600536 45.9观察 > 002724 40.7观察
      铁律合格 2 只 (评级≥增持: 603997/600776), Top1 = 603997 继峰股份 (前三季营收 +20.51% 归母
      +97.76% 扣非 +66.37% 三线高增 + Q3 单季归母 +35.3% 延续 + 估值 15/15 全池满分 PE21.08/PB2.63
      + 汽车零部件板块 71.7% (43/60) 全库样本最厚强正; 风险: 负债 76.77% 全池最高, gap +31.4pp,
      RSI 69 偏热 + 量比 0.57 缩量)
昨日 Top1 600259 中稀有色 (12-29 晨链 80.9 买入, 20261229ZZ gid=2536) → T+0 验证窗 = 12-29 实盘,
      今日晨链以 12-29 收盘判决
在途敞口 ZZ 腿 10+1: 600150/603025/002517/601225/000657(破位多日)/600428(止盈断层)/002414(破位多日)
      /000526/600352三组 + 603730 岱美二次破位
Kimi: 本机无 kimi CLI / moonshot key — 由 AAna 引擎 + LLM 定性层执行 (口径延续)
"""
import sys, os, json, re, time
import datetime
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import requests
import data_sources as ds
from deep_analysis_20261022 import kline, tech_score, val_score, rating_of
from deep_analysis_20261203 import fin_extract, quality_metrics, fund_score_with, yoy_disp
from deep_analysis_20261221 import parse_top10_full, tencent_quotes, sh_index_quote

TODAY = "2026-12-30"
BASE_DATE = "2026-12-29"   # K 线末日 / 收盘基准 (周二, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
BASE_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 今日 08:01:53 盘前版
TODAY_REPORT = BASE_REPORT   # autopilot 口径: 打印防错
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261230.json")
RUN_ID = "01a2c45b-5d5d-73ff-a4a4-cef6debff4e3"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-29 收盘基准 (腾讯冻结快照 ts 20261229161xxx + 12-30 报告头部互证一致:
# 上证 3562.50 +0.25% ✓ 深成 10317.81 +0.42% ✓ 创业板 2199.48 +0.23% ✓ 科创50 1216.62 +0.38% ✓)
IDX_CLOSE = {"sh000001": 0.25, "sz399001": 0.42, "sz399006": 0.23, "sh000688": 0.38}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # +0.32
SH_CLOSE = 0.25            # 上证 收 3562.50
MK_AVG_ALL = 0.30          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 63, "label": "回暖", "position": 0.70, "zt_count": 60, "dt_count": 15,
        "trade_advice": "正常交易"}
SH_CLAIM = 3562.50
SH_CLAIM_PCT = "+0.25%"

NAMES = {"603298": "杭叉集团", "603232": "格尔软件", "603122": "合富中国", "600536": "中国软件",
         "600776": "东方通信", "603997": "继峰股份", "603307": "扬州金泉", "000555": "神州信息",
         "002724": "海洋王", "002017": "东信和平", "002248": "华东数控", "001332": "锡装股份",
         "600259": "中稀有色", "000969": "安泰科技"}
NAMES.update({"600150": "中国船舶", "603025": "大豪科技", "002517": "恺英网络", "601225": "陕西煤业",
              "000657": "中钨高新", "600428": "中远海特", "002414": "高德红外", "000526": "学大教育",
              "600352": "浙江龙盛", "603730": "岱美股份", "603112": "华翔股份", "603507": "振江股份",
              "601808": "中海油服", "600862": "中航高科", "001296": "长江材料", "002805": "丰元股份"})

CNINFO_IND = {
    "603298": "工程机械/叉车 (浙江杭州: 亚洲第一叉车制造商, 锂电叉车+智能物流系统集成)",
    "603232": "软件开发/信息安全-商用密码 (上海: PKI/密钥管理/身份认证基础设施, 信创+抗量子密码)",
    "603122": "医药商业/IVD 集约化流通 (台资背景: 体外诊断试剂耗材集约化供应/代理罗氏等)",
    "600536": "IT服务/基础软件-操作系统 (中国电子 CEC 旗下: 银河麒麟 OS 国家队, 信创核心)",
    "600776": "通信传输设备/专网通信 (普天系: TETRA 数字集群+金融自助设备, 公安/政务专网)",
    "603997": "汽车零部件/座椅头枕扶手 (浙江宁波: 头枕/扶手国内龙头, 并购德国 Grammer 乘用车座椅)",
    "603307": "户外用品 OEM/纺织服装 (江苏扬州: 帐篷/睡袋/冲锋衣代工, 客户海外户外品牌; sina 误标旅游综合)",
    "000555": "IT服务/金融科技 (神州控股系: 银行核心系统 Sm@rtCore + 农业信息化, 金融信创)",
    "002724": "其他电子/专业照明设备 (广东深圳: 工业专业照明 (电力/冶金/铁路/军警) 龙头)",
    "002017": "通信传输设备/智能卡与物联网 (普天系: SIM/eSIM 卡+RFID+车联网, 运营商集采)",
}

BUSINESS = {
    "603298": ("杭叉集团 —— 叉车龙头 (浙江杭州): 亚洲第一叉车制造商, 内燃/电动叉车 + 锂电化 + "
               "智能物流集成。2026 前三季营收 151.24 亿 (**+8.25%**), 归母 17.90 亿 (**+2.11%**), "
               "扣非 17.80 亿 (**+3.81%**) — gap -1.7pp 干净 (扣非快于归母, 无非经常依赖)。"
               "ROE **14.06% 良好**, 负债率 38.56% 稳健 — PE 17.28 / PB 3.09。Q3 单季营收 +7.45% / "
               "归母 -9.76% 单季降速。RSI **85 全池最超买** + pos20 95% 突破区 + 60日 +35% 偏热 — "
               "技术三重过热, 换手 1.89% 量比 1.50, 技术面 36/55 (超买+突破区+偏热三重扣分)"),
    "603232": ("格尔软件 —— 商用密码/PKI 领军 (上海): 商用密码技术基础设施 (PKI/密钥管理/身份"
               "认证), 信创+抗量子密码布局。2026 前三季营收 2.37 亿 (+0.64%), 归母 **-0.81亿 亏损"
               "扩大 (-23.2%)**, 扣非 -0.98亿 (扩大 29.6%) — **累计亏损硬约束触发**。ROE -6.45% 负, "
               "负债率 18.89% 低 — PE -62 失真 / PB 4.94, Q3 单季营收 -8.5% + 归母 -0.19亿 亏损"
               "扩大。RSI 59 健康 + pos20 91% 突破区 + 60日 +59% 偏热, 换手 **32.21% 全池最高投机盘**, "
               "技术面 51/55"),
    "603122": ("合富中国 —— IVD 集约化流通 (台资背景): 体外诊断试剂耗材集约化供应/代理 (罗氏/"
               "希森美康等), 医疗流通服务商。2026 前三季营收 5.11 亿 (**-6.88%**), 归母 -0.06亿"
               " (亏损收窄 54.5%), 扣非 -0.06亿 (收窄 52.4%) — **累计亏损硬约束触发**。ROE -0.54%, "
               "负债率 27.61% — PE -174 失真 / PB 4.49, Q3 单季营收 -4.9% 但 **单季扭亏 (+0.02亿)**"
               "边际改善。RSI 60 健康 + pos20 63% 中上 + 60日 -16% 弱势, 换手 15.9% 高投机盘, "
               "技术面 45/55"),
    "600536": ("中国软件 —— OS 国家队 (中国电子 CEC 旗下): 银河麒麟操作系统 + 信息化集成, 信创"
               "核心标的。2026 前三季营收 26.86 亿 (**-16.01%**), 归母 -0.34亿 (亏损收窄 67.5%), "
               "扣非 -0.48亿 (收窄 54.4%) — **累计亏损硬约束触发**。ROE -0.95%, 负债率 41.42% — "
               "PE 997 失真 / PB 8.06 偏高 (**估值 1/15 全池最低**), Q3 单季营收 -6.5% + 归母 "
               "-0.21亿 仍亏。RSI 50 健康 + pos20 57% 中上 + 60日 -1%, 换手 3.07%, 技术面 49/55"),
    "600776": ("东方通信 —— 专网通信 (普天系): TETRA 数字集群/专网通信设备 + 金融自助设备, 公安/"
               "政务专网。2026 前三季营收 18.84 亿 (**+15.80%**), 归母 2.62 亿 (**-28.13%**), "
               "扣非 0.20 亿 (**-48.29%**) — 归母/扣非背离 gap +20.2pp (OCF 缺失未自动触发, 定性层"
               "标出)。Q3 单季营收 +16.3% 但 **归母 -0.59亿 转亏**。ROE 6.59% 一般, 负债率 18.09%"
               " 全池最低之一 — PE 61.48 高 / PB 3.96。RSI 58 健康 + pos20 85% 突破区 + 60日 +1% "
               "健康, **技术面 55/55 全池唯一满分**"),
    "603997": ("继峰股份 —— 汽车内饰龙头 (浙江宁波): 头枕/座椅扶手国内龙头, 并购德国 Grammer "
               "切入乘用车座椅总成, 新业务放量。2026 前三季营收 194.40 亿 (**+20.51%**), 归母 "
               "4.97 亿 (**+97.76%**), 扣非 4.50 亿 (**+66.37%**) — 三线高增, gap +31.4pp (归母"
               "快于扣非, OCF 缺失未自动触发修正, 定性层标出)。Q3 单季营收 +13.45% / 归母 "
               "**+35.27% 延续高增**。ROE 8.86%, 负债率 **76.77% 全池最高** (Grammer 并表高杠杆) "
               "— **估值 15/15 全池满分** (PE 21.08 / PB 2.63)。RSI 69 偏热 + pos20 75% 中上 + "
               "60日 -15% 弱势反弹初期, 量比 0.57 缩量, 技术面 36/55"),
    "603307": ("扬州金泉 —— 户外用品 OEM (江苏扬州): 帐篷/睡袋/冲锋衣代工, 客户海外户外品牌, "
               "户外景气周期。2026 前三季营收 7.35 亿 (+9.15%), 归母 0.79 亿 (**-8.15%**), 扣非 "
               "0.72 亿 (-2.09%) — 利润负增长。ROE 5.71% 一般, 负债率 18.15% 低 — PE 30.96 偏高 / "
               "PB 2.29 合理, Q3 单季营收 +12.2% / 归母 -19.1%。RSI **76 超买** + pos20 73% 中上, "
               "**均线非多头排列 (仅价>MA20)** → 技术面 29/55 全池最低; sina 行业误标「旅游综合」"
               " (实为户外纺织 OEM)"),
    "000555": ("神州信息 —— 金融科技 (神州控股系): 银行核心系统 Sm@rtCore + 农业信息化, 金融"
               "信创。2026 前三季营收 65.79 亿 (**-24.15% 全池最弱**), 归母 **-2.98亿 亏损扩大 "
               "(-179.3%)**, 扣非 -0.73亿 (收窄 42.8%) — **累计亏损硬约束触发** + gap +222pp 巨大"
               "背离 (归母亏得更多, 非经常项负贡献)。Q3 单季营收 **-42.3% 加速收缩**。ROE -5.47%, "
               "负债率 57.36% — PE -107 失真 / PB 2.64。RSI 50 健康 + 60日 +47% 偏热, 换手 22.8% "
               "高投机盘, 技术面 47/55"),
    "002724": ("海洋王 —— 专业照明设备 (广东深圳): 工业专业照明龙头 (电力/冶金/铁路/军警市占率"
               "第一梯队)。2026 前三季营收 10.77 亿 (-3.93%), 归母 0.63 亿 (+14.32%) 但 **扣非 "
               "-0.16亿 (-189.97% 转负)** — **累计亏损硬约束触发** (扣非累计为负), gap +204.3pp "
               "巨大背离 (利润全靠非经常项, 主业亏损)。Q3 单季扣非 -0.23亿 仍亏。ROE 2.28% 弱, "
               "负债率 17.71% 全池最低 — PE 77.86 高 / PB 3.34。RSI 57 健康 + 60日 **+66% 严重"
               "透支**, 换手 21.2%, 技术面 36/55 (非多头排列)"),
    "002017": ("东信和平 —— 智能卡/物联网 (普天系): SIM/eSIM 卡 + RFID + 车联网/物联网方案, "
               "电信运营商集采。2026 前三季营收 9.77 亿 (+1.73%), 归母 1.21 亿 (**+7.96%**), "
               "扣非 1.11 亿 (**+5.52%**) — gap +2.4pp 干净。Q3 单季营收 +2.06% / 归母 +10.47%。"
               "ROE 6.54% 一般, 负债率 38.38% 稳健 — PE 71.4 高 / PB 6.62 偏高 (**估值 3/15 全池"
               "次低**)。RSI 72 偏热 + pos20 84% 突破区 + 60日 +53% 偏热, 换手 21.7% 高投机盘, "
               "技术面 44/55"),
}

RISKS = {
    "603298": [
        "🔴 **RSI 85 全池最超买 + pos20 95% 突破区 + 60日 +35% 偏热**: 三重过热, 追高深回调风险全池最大",
        "🟡 **归母 +2.11% 增速平平** (营收 +8.25%): 利润增速未跟上收入, Q3 单季归母 -9.76% 降速",
        "🟡 **工程机械板块 50.0% (1/2) 中性薄样本**: 板块维度无强支撑",
        "🟢 缓释项: gap -1.7pp 干净 + ROE 14.06% 良好 + **估值 12/15** (PE 17.28 合理/PB 3.09) + Q3 单季营收 +7.5%",
    ],
    "603232": [
        "🔴 **累计亏损硬约束**: 归母 -0.81亿 亏损扩大 (-23.2%), 扣非 -0.98亿 (扩大 29.6%)",
        "🔴 **PE -62 失真 + PB 4.94**: 估值分仅 4/15",
        "🟡 **换手 32.21% 全池最高投机盘 + 60日 +59% 偏热 + pos20 91% 突破区**: 波动放大, 追高回调风险",
        "🟢 缓释项: 技术面 51/55 强 (RSI 59 健康) / 软件开发板块 **75.0% (9/12) 强正** / 负债 18.89% 低 / 信创+抗量子题材",
    ],
    "603122": [
        "🔴 **累计亏损硬约束**: 归母 -0.06亿 / 扣非 -0.06亿 (收窄但仍亏), 净利分支记 0",
        "🟡 **营收 -6.88% 负增长 + Q3 单季营收 -4.9%**: 收入端未反转",
        "🟡 **60日 -16% 弱势 + PE -174 失真 / PB 4.49**: 估值分 4/15",
        "🟢 缓释项: **Q3 单季扭亏 (+0.02亿)** 边际改善 / 医药商业板块 **80.0% (4/5) 强正** / 负债 27.61% 稳健",
    ],
    "600536": [
        "🔴 **累计亏损硬约束**: 归母 -0.34亿 / 扣非 -0.48亿, 净利分支记 0",
        "🔴 **营收 -16.01% 收缩 + Q3 单季营收 -6.5%** + PE 997 失真 / PB 8.06 偏高 → **估值 1/15 全池最低** + 估值失真修正触发",
        "🟡 **Q3 单季归母 -0.21亿 仍亏**: 季度盈利未反转",
        "🟢 缓释项: 技术面 49/55 (RSI 50 健康) / 银河麒麟 OS 国家队信创地位 / 邻近 软件开发 75.0% (9/12) 强正",
    ],
    "600776": [
        "🔴 **归母 -28.13% / 扣非 -48.29% 双降 + Q3 单季归母 -0.59亿 转亏**: 盈利端恶化",
        "🟡 **gap +20.2pp 背离** (累计归母正系非经常项驱动; OCF 缺失未自动触发, 定性层标出)",
        "🟡 **PE 61.48 高 + PB 3.96**: 估值分 6/15",
        "🟢 缓释项: **技术面 55/55 全池唯一满分** + 营收 +15.80% 增长 + 通信传输设备板块 **71.4% (5/7) 强正** + 负债 18.09% 全池最低之一",
    ],
    "603997": [
        "🔴 **负债率 76.77% 全池最高** (Grammer 并表高杠杆): 利息负担+财务脆弱性",
        "🟡 **gap +31.4pp 归母/扣非增速背离** (归母 +97.8% vs 扣非 +66.4%; OCF 缺失未自动触发修正, 定性层标出)",
        "🟡 **RSI 69 偏热 + 量比 0.57 缩量上涨**: 量能配合不足, 追高回调风险; 60日 -15% 弱势反弹初期",
        "🟢 缓释项: 营收 +20.51% / 归母 +97.76% / 扣非 +66.37% 三线高增 + **Q3 单季归母 +35.27% 延续** + **估值 15/15 全池满分** + 汽车零部件板块 **71.7% (43/60) 全库样本最厚强正**",
    ],
    "603307": [
        "🔴 **均线非多头排列 (仅价>MA20)**: 技术面 29/55 全池最低",
        "🟡 **RSI 76 超买 + PE 30.96 偏高**: 追高回调风险",
        "🟡 **归母 -8.15% / 扣非 -2.09% 负增长 + Q3 单季归母 -19.1%**: 盈利下滑",
        "🟡 **sina 行业误标「旅游综合」→ 板块胜率冷启动无样本**: 板块维度无数据支撑",
        "🟢 缓释项: 营收 +9.15% 正增长 + 60日 +28% 健康 + 负债 18.15% 低 + 邻近 服装家纺 100.0% (1/1)",
    ],
    "000555": [
        "🔴 **累计亏损硬约束**: 归母 -2.98亿 亏损扩大 (-179.3%), 扣非 -0.73亿",
        "🔴 **营收 -24.15% 全池最弱 + Q3 单季营收 -42.3% 加速收缩 + gap +222pp 巨大背离**: 基本面全池最弱",
        "🟡 **换手 22.8% 高投机盘 + 60日 +47% 偏热 + PE -107 失真**: 估值分 7/15",
        "🟢 缓释项: 技术面 47/55 (RSI 50 健康) / IT服务本键 50.0% (3/6) 中性 + 邻近 软件开发 75.0% (9/12) 强正",
    ],
    "002724": [
        "🔴 **扣非累计 -0.16亿 (-189.97% 转负) → 累计亏损硬约束触发**: 归母正但主业亏",
        "🔴 **gap +204.3pp 巨大背离**: 利润全靠非经常项, 主业亏损 (Q3 单季扣非 -0.23亿)",
        "🟡 **60日 +66% 严重透支 + PE 77.86 高 (估值 6/15) + 换手 21.2%**: 高位高风险",
        "🟢 缓释项: 其他电子板块 57.1% (4/7) 微正 / 归母 +14.32% 表观正增 / 负债 17.71% 全池最低",
    ],
    "002017": [
        "🔴 **PE 71.4 高 + PB 6.62 偏高**: 估值分 3/15 全池次低",
        "🟡 **RSI 72 偏热 + pos20 84% 突破区 + 60日 +53% 偏热 + 换手 21.7% 投机盘**: 追高回调风险",
        "🟢 缓释项: gap +2.4pp 干净 + 归母 +7.96% / 扣非 +5.52% 双正增 + 技术面 44/55 + 邻近 通信传输设备 71.4% (5/7) 强正 + Q3 单季归母 +10.47%",
    ],
}

SECTOR_VERDICT = {
    "603298": ("本键 工程机械 50.0% (1/2) 中性薄样本; 邻近 仪器仪表 75.0% (6/8) / 机械基础件 66.7% "
               "(8/12) 强正 — 板块维度中性偏正; 个股技术三重过热主导风险"),
    "603232": ("本键 软件开发 75.0% (9/12) 强正 (样本 12 笔较厚); 邻近 IT服务 50.0% (3/6) 中性 / "
               "计算机设备 33.3% (2/6) 偏负 — 板块维度偏正; 但个股累计亏损扩大主导"),
    "603122": ("本键 医药商业 80.0% (4/5) 强正; 邻近 化学制药 100.0% (2/2) / 医疗器械 33.3% (1/3) "
               "偏负 — 板块维度强正; 但个股累计亏损+营收负增长主导"),
    "600536": ("本键 IT服务 50.0% (3/6) 中性; 邻近 软件开发 75.0% (9/12) 强正 / 计算机设备 33.3% "
               "(2/6) 偏负 — 板块维度中性偏正; 个股累计亏损+营收收缩+估值全池最低主导"),
    "600776": ("本键 通信传输设备 71.4% (5/7) 强正; 邻近 通信配套服务 33.3% (2/6) 偏负 — 板块维度"
               "偏正; 但个股双降+Q3 单季转亏主导, 技术满分被基本面恶化对冲"),
    "603997": ("本键 汽车零部件 71.7% (43/60) 强正 — **全库样本最厚**; 邻近 仪器仪表 75.0% (6/8) / "
               "机械基础件 66.7% (8/12) 强正 — 板块维度强正, 与个股三线高增+估值满分同向共振; "
               "推荐板块关联度最高一档"),
    "603307": ("本键 旅游综合 (sina 误标, 实为户外纺织 OEM) 冷启动无样本; 邻近 服装家纺 100.0% (1/1) "
               "薄正 / 纺织服装 0.0% (0/2) — 板块维度薄样本中性; 个股技术面全池最低+利润负增长主导"),
    "000555": ("本键 IT服务 50.0% (3/6) 中性; 邻近 软件开发 75.0% (9/12) 强正 / 计算机设备 33.3% "
               "(2/6) 偏负 — 板块维度中性偏正; 个股基本面全池最弱主导"),
    "002724": ("本键 其他电子 57.1% (4/7) 微正; 邻近 电子零部件制造 37.5% (3/8) 偏负 / 元件 100.0% "
               "(1/1) 薄正 — 板块维度中性; 个股扣非转负+60日透支主导"),
    "002017": ("本键 终端设备 0.0% (0/2) 薄负 (运行时 sina 归类终端设备, 非通信传输设备); 邻近 "
               "通信传输设备 71.4% (5/7) 强正 / 通信配套服务 33.3% (2/6) 偏负 — 板块维度薄负偏中性; "
               "个股高估值+偏热主导风险, 基本面双正增+邻近通信强正对冲"),
}

SECTOR_CANDIDATES = {
    "603298": ["工程机械", "专用设备", "通用机械"],
    "603232": ["软件开发", "IT服务", "互联网服务"],
    "603122": ["医药商业", "化学制药", "医疗器械"],
    "600536": ["IT服务", "软件开发"],
    "600776": ["通信传输设备", "通信配套服务"],
    "603997": ["汽车零部件", "汽车配件", "其他交运设备"],
    "603307": ["旅游综合", "服装家纺", "纺织服装"],
    "000555": ["IT服务", "软件开发"],
    "002724": ["其他电子", "照明设备", "电子零部件制造"],
    "002017": ["终端设备", "通信传输设备", "通信配套服务"],
}

NEIGHBORS = {
    "603298": ["仪器仪表", "机械基础件", "其它专用机械", "专用设备"],
    "603232": ["IT服务", "计算机设备", "通信传输设备"],
    "603122": ["化学制药", "医疗器械"],
    "600536": ["软件开发", "计算机设备", "通信传输设备"],
    "600776": ["通信配套服务", "计算机设备", "软件开发"],
    "603997": ["仪器仪表", "机械基础件", "工程机械", "其它专用机械"],
    "603307": ["服装家纺", "纺织服装", "其它专用机械"],
    "000555": ["软件开发", "计算机设备", "通信配套服务"],
    "002724": ["电子零部件制造", "元件", "光学元件"],
    "002017": ["通信配套服务", "电子零部件制造", "IT服务"],
}


def trading_day_verify():
    """交易日副腿核验 (周三: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 30)
    legs = {"weekday": "周三" if d.weekday() == 2 else f"非周三?!({d.weekday()})",
            "report_today": os.path.isfile(os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")),
            "premarket_exit": None, "base_report_exists": os.path.isfile(BASE_REPORT),
            "cron_generated": None}
    try:
        with open(os.path.join(REPORT_DIR, TODAY, "盘前", "premarket.log")) as f:
            lines = f.readlines()
        legs["premarket_exit"] = sum(1 for l in lines if "今日非交易日" in l)
        legs["exit_lines"] = [l.strip()[:60] for l in lines if "今日非交易日" in l]
    except Exception:
        pass
    try:
        with open(os.path.expanduser("~/code/AAna/scripts/cron.log")) as f:
            legs["cron_generated"] = any("生成 2026-12-30 动态选股报告" in l for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源读 12-29 收盘冻结数据。"""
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
          "sh_price_claimed": None, "sh_change_claimed": None, "verdict": None}
    if not ev["exists"]:
        ev["verdict"] = "简报不存在 (今日无早盘简报)"
        return ev
    txt = open(brief).read()
    m = re.search(r'上证指数\s*\|\s*¥?([\d.]+)\s*\|\s*(🔴|🟢)\s*([+-][\d.]+%)', txt)
    if m:
        ev["sh_price_claimed"] = float(m.group(1))
        ev["sh_change_claimed"] = m.group(3)
    if ev["sh_price_claimed"] == SH_CLAIM and ev["sh_change_claimed"] == SH_CLAIM_PCT:
        ev["verdict"] = (f"简报上证 {SH_CLAIM} {SH_CLAIM_PCT} = 腾讯冻结快照(12-29)真值, "
                         "无代码碰撞异常")
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 {SH_CLAIM} {SH_CLAIM_PCT} → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-21-深度分析-*.md)。"""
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
    loss_note = ("⚠️ **累计亏损**: 前三季扣非仍负, 净利分支记 0" if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x (周三盘前) | 数据基准: **{BASE_DATE} 周二收盘** (信息冻结点, 09:30 开盘前无新行情) | 目标事件: **T+0 今日实盘验证窗 (09:30 开盘后以实时价判决当日胜出+正盈利)**
> 报告: reports/{TODAY}-选股报告.md (08:01:53 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code][:24]}… (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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

## 四·补、技术面 (120 日)

{chr(10).join('- ' + n for n in rec['tech_notes'])}
- {BASE_DATE} {chg:+.2f}% (K线末日 {t.get('last_date')}, K线 {t.get('kline_len')} 根) | 换手 {rec['turnover_pct']}% 量比 {rec['vol_ratio']}

## 六、板块胜率 (策略回测样本)

- **本板块键: {rec['industry_sina']}** —— {sec_wr}
- 邻近: {nb_str}
- 结论: {rec['sector_verdict']}

## 七、风险提示

{chr(10).join('- ' + l for l in rec['risk_lines'])}

## 八、结论

**铁律核验 (基准 {BASE_DATE} 周二收盘: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (周三盘前全池复评, T+0 今日实盘验证窗)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周三交易日盘前, 数据基准 {BASE_DATE} 周二收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(BASE_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 当日报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:01:53 盘前版, 主链 cron 生成)")
    text = open(BASE_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   潜力股 section-only 2 只 (002248 华东数控 / 001332 锡装股份) 不入主池 (口径同 12-29 先例; "
          f"预取核验: 002248 归母-30.75% PE123/PB26.47, 001332 归母-53.97% Q3单季转亏 → 均不过铁律)")
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 {SH_CLAIM} | 全指数红盘 (深成 +0.42/创业板 +0.23/科创50 +0.38)")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周三" and legs["report_today"] and \
        legs["premarket_exit"] == 0 and legs["base_report_exists"] and legs["cron_generated"]
    print(f"\n📅 交易日副腿核验: weekday={legs['weekday']} | 当日报告存在={legs['report_today']} "
          f"| premarket 非交易日退出={legs['premarket_exit']} 次 (预期 0) | "
          f"cron 生成记录={'✅' if legs['cron_generated'] else '❌未见'} | "
          f"基准报告存在={legs['base_report_exists']} → {'PASS' if legs_ok else 'FAIL'}")

    # ---- 基准指数核验 (腾讯收盘快照 vs 报告头部) ----
    sh_live = sh_index_quote() or (None, None, None)
    sh_ok = sh_live[0] == SH_CLAIM and abs(sh_live[1] - SH_CLOSE) < 0.01
    print(f"\n📊 基准核验: 上证收盘快照 {sh_live[0]} {sh_live[1]:+.2f}% (ts {sh_live[2]}) "
          f"vs 报告 {SH_CLAIM} {SH_CLOSE}% → {'✅一致' if sh_ok else '🔴漂移'} | "
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.25/深成+0.42/创业板+0.23/科创50+0.38) | 大盘均 {MK_AVG_ALL}%")

    # ---- 胜率库 (盘前只读核验) ----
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
          f"is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 (盘前读 12-29 冻结数据, 非实时): 情绪{live['sentiment_score']}"
              f"({live['sentiment_label']}) is_ice_point={live['is_ice_point']} "
              f"fallback={live['data_source_fallback']}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 09:30 前非实时建仓)")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (周三盘前全池复评: 技术50%+基本面30%+估值20%, 引擎 deep_analysis_20261022 + 全部修正规则) ===")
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
        except Exception as t_e:
            ts_, tnotes, tstat = 25, [f"K线失败: {t_e}"], {}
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
        if qm["loss_cum"]:
            loss_note = (f"累计亏损: 归母 {fin['gm_cum']/1e8:.2f} 亿 / 扣非 {fin['kf_cum']/1e8:.2f} 亿 "
                         f"(增速% 失真, 记 0)")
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
            quality_verdict = (f"🔴 **累计亏损** (扣非前三季仍负): 增速% 失真, 修正规则由 "
                               f"累计亏损硬约束 v1 处理")
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
            if qm["gap"] < 0:
                quality_verdict = (f"🟢 归母/扣非增速差 {qm['gap']:+.1f}pp 系**有利方向** (扣非增速快于"
                               f"归母, 非经常损益为负拖累表观, 主业更硬), 增长质量修正不适用; "
                               f"⚠️ Q3 单季归母已列基本面快照")
            else:
                quality_verdict = (f"🟡 归母/扣非增速背离 {qm['gap']:+.1f}pp (增收不增利/质量背离), 修正因 "
                               f"OCF 行缺失未自动触发 — 定性层标出; ⚠️ Q3 单季归母需跟踪")
        elif qm["triggered"]:
            quality_verdict = f"🟡 {qm['trigger_reason']}; 归母 {fin['gm_yoy']:+.2f}% → 扣非 {qm['kf_yoy']:+.2f}% 重算"
        else:
            quality_verdict = (f"🟢 无修正触发 (归母-扣非增速差 {qm['gap']:+.1f}pp, 归母口径有效); "
                               f"Q3 单季增速已列基本面快照")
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
        print(f"  财务质量: 累计归母 {fin['gm_cum']/1e8:.2f}亿 ({gm_disp}) / 扣非 {fin['kf_cum']/1e8:.2f}亿 ({kf_disp}) / "
              f"营收 {fin['rev_yoy']:+.2f}% | Q3单季 归母 {(qm['q_gm'] or 0)/1e8:.2f}亿 / "
              f"扣非 {(qm['q_kf'] or 0)/1e8:.2f}亿 | {ocf_s}")
        print(f"  估值 {vs_adj}/15: {'; '.join(vnotes)}")
        print(f"  ⇒ 深度评分 {total} {rating} | 目标 {target} 止损 {stop} "
              f"(距止损 {(price/stop-1)*100:+.1f}%)")
        print(f"  板块: sina[{ind_sina}] → 库键[{stat_key or '冷启动'}] {sec_wr} | "
              f"邻近: " + " · ".join(f"{k} {v}" for k, v in neighbors.items()))

    results.sort(key=lambda x: (-x["total"], -(x["chg_pct"] or 0)))

    # ---- 铁律裁定 ----
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE} 周二收盘: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%"
          f"+大盘均{MK_AVG_ALL}% + 正盈利 + 评级≥增持65 + 未破止损 + 守卫放行) ===")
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

    # ---- 昨日 Top1 T+0 验证窗: 12-29 晨链 Top1 600259 中稀有色 → 12-29 收盘判决 ----
    t1 = {"prev_top1": None, "prev_name": None, "verify_date": "2026-12-29", "win": None,
          "detail": None, "note": None}
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261229.json")) as f:
            prev = json.load(f)
        prev_rec = prev.get("recommend")
        if prev_rec:
            t1.update({"prev_top1": prev_rec["code"], "prev_name": prev_rec["name"],
                       "prev_total": prev_rec["total"], "prev_rating": prev_rec["rating"],
                       "prev_base_price": prev_rec["price"],   # 12-28 收盘基准
                       "prev_stop": prev_rec.get("stop")})
            qy = tencent_quotes([prev_rec["code"]]).get(prev_rec["code"])
            if qy:
                px, chg = qy[0], qy[1]
                base = prev_rec["price"]
                win = (chg or 0) > MK_AVG_ALL and (chg or 0) > 0
                beat4 = (chg or 0) > MK_FOUR_AVG
                t1["win"] = bool(win)
                t1["detail"] = (f"600259 中稀有色 12-29 晨链 80.9 买入 (20261229ZZ gid=2536), "
                                f"12-28 收盘基准 {base}, 12-29 收 {px} {chg:+.2f}% "
                                f"(浮盈 {(px/base-1)*100:+.1f}%, 未破软止损 54.77: {'✅' if px >= 54.77 else '❌'}) → "
                                f"T+0 判决: {'✅胜出+正盈利' if win else '❌未胜出'} "
                                f"({'✅' if beat4 else '❌'}四均)")
        else:
            t1["note"] = "12-29 JSON 无 recommend"
    except Exception as e:
        t1["note"] = f"12-29 JSON 读取失败: {str(e)[:60]}"
    print(f"\n🔁 昨日 Top1 T+0 验证窗判决: {t1.get('prev_top1')} {t1.get('prev_name')} → {t1.get('detail') or t1.get('note')}")

    # ---- 在途敞口跟踪 (ZZ 腿 10+1 条) ----
    held_quotes = tencent_quotes(["600150", "603025", "002517", "601225", "000657", "600428",
                                  "002414", "000526", "600352", "603730"])
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 10+1 条, 「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"今日 12-30 开盘后以实时价执行):")
    legs_out = {}
    for c, base, stop, note in [("600150", None, 35.76, "20261215ZZ (12-25 贴线后回离)"),
                                 ("603025", 14.45, 14.02, "20261214ZZ"),
                                 ("002517", 15.09, 14.64, "20261211ZZ"),
                                 ("601225", 29.20, 28.13, "20261210ZZ+20261217ZZ 双份敞口"),
                                 ("000657", None, 36.30, "20261209ZZ (破位第 12 天, 口径=晨链+1)"),
                                 ("600428", 11.97, 11.78, "20261216ZZ (止盈断层第 7 天, 距目标 12.75)"),
                                 ("002414", None, 10.84, "20261204ZZ (破位第 17 天, 口径=晨链+1)"),
                                 ("000526", 34.61, 33.57, "20261218ZZ"),
                                 ("600352", 11.64, 11.29, "20261219ZZ+20261220ZZ+20261221ZZ 三组"),
                                 ("603730", 10.32, 10.01, "20261222ZZ 站岗 Top1 (二次破位加深)")]:
        qq = held_quotes.get(c)
        if not qq:
            continue
        px, chg = qq[0], qq[1]
        brk = px < stop
        pnl = f", 浮盈 {(px/base-1)*100:+.1f}%" if base else ""
        extra = ""
        if c == "600428":
            extra = f" | 距目标 12.75 {(px/12.75-1)*100:+.1f}%"
        if c == "603730":
            extra = f" | 12-29 {chg:+.2f}%"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(c, c)} {c} ({note}): 12-29 收 {px} {chg:+.2f}% | "
                f"软止损 {stop} {'已破' if brk else '未破'}{(px/stop-1)*100:+.1f}%{pnl}{extra}")
        legs_out[c] = {"close": px, "chg": chg, "stop": stop, "broken": brk, "note": note}
        print(line)

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261229") or k.startswith("20261230")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261229*/20261230* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20261230.py 建组 {TODAY.replace('-', '')}ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 {TODAY.replace('-', '')}ZZ (只含深度 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261230.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261230 (今晨主链建, 缓存 gid={occ.get('20261230')}) 与 "
              f"20261229ZZ (gid=2536)/20261229 (gid=2531) 严禁触碰 / groups.json 只新增 ZZ key / "
              f"交易日建组先例: 12-18/12-21/12-22/12-29 早盘 ZZ 组)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 {TODAY.replace('-', '')}ZZ) ===")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
           "report_note": ("08:01:53 盘前版 (2026-12-30), Top10 表 10 只, 涨跌幅=昨收(12-29)口径; "
                           "周三盘前全池复评; 昨日 Top1 600259 中稀有色 T+0 判决=12-29 收盘"),
           "trading_day": True, "session": "trading_day_premarket_full_pool",
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live["sentiment_score"], "label": live["sentiment_label"],
                           "is_ice_point": live["is_ice_point"],
                           "data_source_fallback": live["data_source_fallback"]} if live else None),
           "briefing_check": ev,
           "prev_top1_t0_verify": t1,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "engine_caveats": [
               "周三盘前全池复评 (池=12-29 收盘冻结, K线窗已滚动至 12-29); 池 10 只全部 +2.96%~+4.61% 红盘 → 胜出腿+正盈利腿全过, 胜负手在深度评级",
               "潜力股 section-only 2 只 (002248/001332) 不入主池 (12-29 先例); 预取核验均过不了铁律评级腿",
               "OCF 摘要行全池缺失 → 增长质量修正无法自动触发, 背离仅定性层标出 (603997 gap+31.4pp / 600776 gap+20.2pp / 000555 gap+222pp / 002724 gap+204.3pp)",
               "累计亏损硬约束触发 5 只: 603232 (归母-0.81亿 亏损扩大) / 603122 (-0.06亿) / 600536 (-0.34亿) / 000555 (-2.98亿 亏损扩大) / 002724 (归母正但扣非-0.16亿转负)",
               "603997 负债 76.77% 全池最高 (Grammer 并表); 603307 sina 行业误标旅游综合 → 板块胜率冷启动",
               "603298 RSI 85 全池最超买 + 60日 +35%; 002724 60日 +66% 严重透支; 002017/000555 换手 21~23% 投机盘",
               "600776 技术面 55/55 全池唯一满分但基本面双降+Q3转亏; 603997 基本面+估值双满分但技术面 36/55 偏热",
               "胜率库 12-29 20:00 正常刷新, 176 板块 / 756 笔 / 整体 49.3%"],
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
                              "groups_20261229_20261230_occupied": occ,
                              "next_actions": ("今日盘中: ① 09:30 开盘后以实时价判决 Top1 603997 T+0 验证窗 (当日胜出+正盈利) ② 卖出腿 daily_v24_sell 执行 603730 二次破位 + 000657/002414 破位腿 + 600428 止盈腿; 明日 12-31: ③ 12-31 建仓=首次跨年持仓 (01-01~01-03 休市, is_trading_day 守卫 0 处复核) ④ 12-30 复盘链 12-28 零快照异常复验")}}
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
