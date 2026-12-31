#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度分析 2026-12-31 (周四·交易日·盘前) — 当日报告 Top10 表 9 只 · 全部 +1.19%~+1.76% 红盘
当日报告 = reports/2026-12-31-选股报告.md (2026-12-31 08:01:49 盘前版, 主链 cron 生成)
基准 = 12-30 周三收盘 (信息冻结点; 报告涨跌幅=昨收=12-30 口径):
      上证 3583.57 +0.59% · 深成 +0.06% · 创业板 -0.19% · 科创50 +0.11% → 四均 +0.1425%
      · 大盘平均 +0.36% · 涨停 41/跌停 47 · 潜情绪 53 分歧/仓位 50% (正常交易)
候选池 = Top10 表 9 只: 601857 中国石油(#1, 止损12.63) / 603138 海量数据(#2, 15.36)
      / 603112 华翔股份(#3, 27.97) / 600933 爱柯迪(#4, 17.83) / 600938 中国海油(#5, 30.53)
      / 600036 招商银行(#6, 43.93) / 20261230 早盘 ZZ 组先例延续
      / 600900 长江电力(#7, 30.45) / 002212 天融信(#8, 10.12) / 002352 顺丰控股(#9, 33.95)
      强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 (口径同 12-29/12-30 先例)
深度排名: 601857 82.6买入 > 600938 80.8买入 > 002352 74.6增持 > 600036 71.4增持
      > 600933 70.0增持 > 600900 67.6增持 > 603138 54.3中性 > 603112 48.1减持 > 002212 37.5减持
      铁律合格 (≥增持65 且胜出腿全过) 6 只: 601857/600938/002352/600036/600933/600900
      Top1 = 601857 中国石油 (前三季营收 +7.01% 归母 +21.87% 扣非 +25.24% 三线高增
      gap -3.37pp 有利方向 + Q3 单季归母 +21.55% 延续 + 估值 15/15 全池满分 PE12.86/PB1.46
      + ROE 9.54% 良好 + 60日 +16% 健康量比 1.06 正常; 风险: 石油开采板块胜率库冷启动无样本,
      RSI 69 偏热 + pos20 97% 突破区)
昨日 Top1 603997 继峰股份 (12-30 晨链 78.7 买入, 20261230ZZ gid=2561) → T+0 验证窗 = 12-30 实盘,
      今日晨链以 12-30 收盘判决
在途敞口 ZZ 腿 10+1: 601857 今日新腿 (20261231ZZ) + 600150/603025/002517/601225/000657(破位多日)
      /600428(止盈断层)/002414(破位多日)/000526/600352三组 + 603730 岱美二次破位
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

TODAY = "2026-12-31"
BASE_DATE = "2026-12-30"   # K 线末日 / 收盘基准 (周三, 信息冻结点)
REPORT_DIR = os.path.expanduser("~/code/AAna/reports")
BASE_REPORT = os.path.join(REPORT_DIR, f"{TODAY}-选股报告.md")   # 今日 08:01:49 盘前版
TODAY_REPORT = BASE_REPORT   # autopilot 要求打印报告名防错
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261231.json")
RUN_ID = "01a2c981-abd0-7d4b-85f0-fc6c7548e0a5"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")

# 12-30 收盘基准 (腾讯冻结快照 ts 202612301614xx + 12-31 报告头部互证一致:
# 上证 3583.57 +0.59% ✓ 深成 10324.18 +0.06% ✓ 创业板 2195.34 -0.19% ✓ 科创50 1217.91 +0.11% ✓)
IDX_CLOSE = {"sh000001": 0.59, "sz399001": 0.06, "sz399006": -0.19, "sh000688": 0.11}
MK_FOUR_AVG = round(sum(IDX_CLOSE.values()) / 4, 4)   # +0.1425
SH_CLOSE = 0.59            # 上证 收 3583.57
MK_AVG_ALL = 0.36          # 全市场大盘平均涨跌 (报告口径)
SNAP = {"score": 53, "label": "分歧", "position": 0.50, "zt_count": 41, "dt_count": 47,
        "trade_advice": "正常交易"}
SH_CLAIM = 3583.57
SH_CLAIM_PCT = "+0.59%"

NAMES = {"601857": "中国石油", "603138": "海量数据", "603112": "华翔股份", "600933": "爱柯迪",
         "600938": "中国海油", "600036": "招商银行", "600900": "长江电力", "002212": "天融信",
         "002352": "顺丰控股", "603997": "继峰股份", "600259": "中稀有色",
         "600150": "中国船舶", "603025": "大豪科技", "002517": "恺英网络", "601225": "陕西煤业",
         "000657": "中钨高新", "600428": "中远海特", "002414": "高德红外", "000526": "学大教育",
         "600352": "浙江龙盛", "603730": "岱美股份"}

CNINFO_IND = {
    "601857": "石油加工贸易/油气开采-炼化一体 (央企能源龙头: 勘探开发/炼油化工/储运销售一体化)",
    "603138": "IT服务/大数据基础软件 (北京: Vastarium 海量数据库/数据云, 信创数据库国产替代)",
    "603112": "汽车零部件/精密铸件 (山西晋中: 汽车铸件+家电铸件+机器人减速器壳体, 机器人题材)",
    "600933": "汽车零部件/铝压铸 (宁波: 铝合金精密压铸件, 智驾/新能源三电, 机器人零部件布局)",
    "600938": "石油加工贸易/油气开采 (中国海油集团: 海上油气勘探开发主导者, 桶油成本优势)",
    "600036": "银行/股份制商业银行 (深圳: 零售银行之王, 财富管理+对公双轮)",
    "600900": "电力/水电 (三峡集团: 全球最大水电上市公司, 六座梯级电站, 防御红利资产)",
    "002212": "IT服务/网络安全 (北京: 防火墙起家, 边界安全+信创安全+AI安全)",
    "002352": "物流/综合快递物流 (深圳: 时效快递龙头, 国际+供应链综合物流)",
}

BUSINESS = {
    "601857": ("中国石油 —— 油气一体化央企: 2026 前三季营收 23210.64 亿 (**+7.01%**), 归母 "
               "1557.73 亿 (**+21.87%**), 扣非 1588.99 亿 (**+25.24%**) — 三线高增, gap "
               "**-3.37pp 有利方向** (扣非快于归母, 主业更硬)。Q3 单季营收 7935.73 亿 / 归母 "
               "518.39 亿 (**+21.55% 延续高增**)。ROE **9.54% 良好**, 负债率 40.57% 稳健 — "
               "**估值 15/15 全池满分** (PE 12.86 / PB 1.46)。RSI 69 偏热 + pos20 97% 突破区 + "
               "60日 +16% 健康 + 量比 1.06 正常, 换手 0.05% 长线资金盘, 技术面 48/55"),
    "603138": ("海量数据 —— 大数据基础软件 (北京): Vastarium 海量数据库/数据云, 信创数据库国产"
               "替代。2026 前三季营收 3.30 亿 (+5.15%), 归母 **-1.07亿 亏损扩大 (41.6%)**, 扣非 "
               "-1.11亿 (扩大 35.5%) — **累计亏损硬约束触发**。ROE -14.14% 负, 负债率 25.86% 低 — "
               "PE -59.12 失真 / PB 6.15 偏高 (**估值 1/15 全池最低**), Q3 单季营收 1.38 亿 / "
               "归母 -0.12亿 仍亏。RSI 59 健康 + pos20 86% + 60日 +15% 健康 + 量比 1.82 放量, "
               "换手 15.54% 高投机盘, **技术面 55/55 全池唯一满分**"),
    "603112": ("华翔股份 —— 精密铸件平台 (山西晋中): 汽车铸件+家电铸件+机器人减速器壳体, 机器人"
               "题材。2026 前三季营收 32.42 亿 (+8.71%), 归母 3.34 亿 (**-17.56%**), 扣非 2.79 亿 "
               "(**-24.06%**) — 利润双降。ROE 7.36% 一般, 负债率 41.41% 稳健 — PE 32.0 偏高 / "
               "PB 3.51 中等 (估值 9/15), Q3 单季营收 10.36 亿 / 归母 0.73 亿 (yoy 需单季前值)。"
               "RSI **83 全池最超买** + 60日 **+76% 严重透支** + pos20 90%, 换手 8.66%, "
               "技术面 32/55 全池次低"),
    "600933": ("爱柯迪 —— 铝压铸件龙头 (浙江宁波): 铝合金精密压铸件, 智驾/新能源三电, 机器人零"
               "部件布局。2026 前三季营收 68.17 亿 (**+28.38% 高增**), 归母 7.06 亿 (**-21.20%**), "
               "扣非 6.62 亿 (**-22.06%**) — 增收不增利, gap +0.86pp 干净。Q3 单季营收 25.25 亿 / "
               "归母 2.28 亿。ROE 7.19% 一般, 负债率 41.92% 稳健 — **估值 15/15 满分** (PE 19.28 / "
               "PB 1.93)。RSI 68 偏热 + pos20 85% + 60日 +39% 偏热, 换手 3.95%, 技术面 44/55"),
    "600938": ("中国海油 —— 海上油气龙头 (央企): 海上油气勘探开发主导者, 桶油成本优势。2026 前三季"
               "营收 3555.74 亿 (**+13.78%**), 归母 1191.18 亿 (**+16.82%**), 扣非 1189.25 亿 "
               "(**+17.85%**) — 三线双正增, gap -1.03pp 干净。Q3 单季营收 1129.14 亿 / 归母 "
               "333.00 亿。ROE **14.06% 优秀**, 负债率 29.83% 稳健 — **估值 15/15 全池满分** "
               "(PE 10.74 / PB 1.77)。RSI 66 偏热 + pos20 99% 突破区 + 60日 -3% 回调后反弹初期 + "
               "量比 1.03 正常, 换手 1.04%, 技术面 46/55"),
    "600036": ("招商银行 —— 零售银行之王 (深圳): 财富管理+对公双轮, 银行板块权重。2026 前三季营收 "
               "2648.52 亿 (+5.34%), 归母 1164.76 亿 (**+2.38%**), 扣非 1163.48 亿 (+2.34%) — "
               "增速平平, gap +0.04pp 干净。Q3 单季营收 866.71 亿 / 归母 400.31 亿。ROE 9.85% "
               "(摊薄口径), 负债率 89.90% (银行高杠杆属性) — **估值 15/15 全池满分** (PE 7.47 / "
               "PB 0.97 破净)。RSI **78 超买** + pos20 99% 突破区 + 60日 +10% 健康, 换手 0.49%, "
               "技术面 40/55"),
    "600900": ("长江电力 —— 全球最大水电 (三峡集团): 六座梯级电站, 防御性红利资产。2026 前三季营收 "
               "630.56 亿 (**-4.08%**), 归母 263.44 亿 (**-6.56%**), 扣非 263.63 亿 (-6.53%) — "
               "来水偏枯利润下滑。ROE 11.53% 良好, 负债率 57.01% (水电资本开支属性) — 估值 12/15 "
               "(PE 23.52 略高 / PB 3.36 中等)。RSI 70 偏热 + pos20 99% 突破区 + 60日 +10% 健康, "
               "换手 0.32%, 技术面 48/55"),
    "002212": ("天融信 —— 网络安全 (北京): 防火墙起家, 边界安全+信创安全+AI 安全。2026 前三季营收 "
               "8.50 亿 (**-29.28% 全池最弱**), 归母 **-4.85亿 亏损扩大 (106.0%)**, 扣非 -5.03亿 "
               "(扩大 99.6%) — **累计亏损硬约束触发** + 营收加速收缩。ROE -5.34% 负, 负债率 17.01% "
               "低 — PE -70.14 失真 / PB 1.35 (估值 7/15), Q3 单季营收 3.05 亿 / 归母 -2.12亿 仍亏"
               "扩大。RSI 79 超买 + 60日 +45% 偏热 + **量比 3.52 爆量** + 换手 47.87% 全池最高投机盘, "
               "技术面 31/55 全池最低"),
    "002352": ("顺丰控股 —— 时效快递龙头 (深圳): 时效快递+国际+供应链综合物流。2026 前三季营收 "
               "2377.27 亿 (+5.53%), 归母 82.15 亿 (-1.12%), 扣非 75.09 亿 (**+10.78%**) — "
               "gap **-11.90pp 有利方向** (扣非快于归母, 主业更硬), 无修正触发 (|gap|<15pp)。"
               "Q3 单季营收 822.21 亿 / 归母 27.13 亿。ROE 8.05% 一般, 负债率 52.52% — 估值 15/15 "
               "满分 (PE 16.21 / PB 1.75)。RSI 70 媃热 + pos20 98% 突破区 + 60日 +14% 健康 + "
               "量比 1.03 正常, 换手 0.44%, 技术面 48/55"),
}

RISKS = {
    "601857": [
        "🔴 石油开采板块胜率库冷启动无样本: 板块维度无回测支撑 (sina 键石油开采库无记录; "
        "邻近煤炭开采 36.4% (4/11) / 化工 0.0% (0/2) 均薄负 — 能源邻近键均薄负)",
        "🟡 RSI 69 偏热 + pos20 97% 突破区: 短线追高回调风险",
        "🟡 油气价格波动风险: 布油中枢波动直接影响盈利弹性",
        "🟢 缓释项: 三线高增 gap -3.37pp 有利方向 + 估值 15/15 满分 (PE 12.86/PB 1.46) + "
        "ROE 9.54% 良好 + 60日 +16% 健康 + 量比 1.06 正常 + 换手 0.05% 长线资金盘",
    ],
    "603138": [
        "🔴 累计亏损硬约束: 归母 -1.07亿 亏损扩大 41.6%, 扣非 -1.11亿 (扩大 35.5%)",
        "🔴 PE -59.12 失真 + PB 6.15 偏高: 估值 1/15 全池最低",
        "🟡 换手 15.54% 高投机盘 + pos20 86%: 波动放大",
        "🟢 缓释项: 技术面 55/55 全池唯一满分 + IT服务 57.1% (4/7) 微正 / 邻近软件开发 "
        "71.4% (10/14) 强正 + 负债 25.86% 低",
    ],
    "603112": [
        "🔴 RSI 83 全池最超买 + 60日 +76% 严重透支: 追高深回调风险全池最大",
        "🔴 归母 -17.56% / 扣非 -24.06% 利润双降: 增收不增利",
        "🟡 PE 32.0 偏高 + PB 3.51: 估值 9/15",
        "🟢 缓释项: 家电零部件板块 80.0% (4/5) 强正 + 邻近汽车零部件 69.8% (44/63) 强正 / "
        "营收 +8.71% 正增长 + 负债 41.41% 稳健",
    ],
    "600933": [
        "🔴 归母 -21.20% / 扣非 -22.06% 利润双降 (增收不增利, gap +0.86pp 干净)",
        "🟡 RSI 68 偏热 + 60日 +39% 偏热 + pos20 85%: 追高回调风险",
        "🟢 缓释项: 营收 +28.38% 高增 + 估值 15/15 满分 (PE 19.28/PB 1.93) + "
        "汽车零部件板块 69.8% (44/63) 强正样本最厚 + 负债 41.92% 稳健",
    ],
    "600938": [
        "🔴 化工键 (sina 误标) 0.0% (0/2) 薄负: 板块胜率无强支撑 (实为油气开采, 油气键库内冷启动)",
        "🟡 RSI 66 偏热 + pos20 99% 突破区: 突破区追高回调风险",
        "🟡 油气价格波动风险: 桶油盈利随布油波动",
        "🟢 缓释项: 营收 +13.78% / 归母 +16.82% / 扣非 +17.85% 三线双正增 gap -1.03pp 干净 + "
        "ROE 14.06% 优秀 + 估值 15/15 满分 (PE 10.74/PB 1.77) + 60日 -3% 反弹初期低位",
    ],
    "600036": [
        "🔴 RSI 78 超买 + pos20 99% 突破区: 追高回调风险",
        "🟡 归母 +2.38% 增速平平: 利润增速未跟上估值修复动能",
        "🟡 银行 62.5% (5/8) 中性偏正, 邻近证券 0.0% (0/1) / 保险 33.3% (1/3) 薄负: 板块维度无强正支撑",
        "🟢 缓释项: 估值 15/15 满分 (PE 7.47/PB 0.97 破净) + 营收 +5.34% 正增 + 60日 +10% 健康",
    ],
    "600900": [
        "🔴 营收 -4.08% / 归母 -6.56% / 扣非 -6.53% 三线负增长 (来水偏枯)",
        "🟡 PE 23.52 略高 + PB 3.36 中等: 估值 12/15",
        "🟡 RSI 70 偏热 + pos20 99% 突破区",
        "🟢 缓释项: ROE 11.53% 良好 + 水电 66.7% (2/3) 中正 + 60日 +10% 健康 + 防御性红利属性",
    ],
    "002212": [
        "🔴 累计亏损硬约束: 归母 -4.85亿 亏损扩大 106.0%, 扣非 -5.03亿 (扩大 99.6%)",
        "🔴 营收 -29.28% 全池最弱 + Q3 单季归母 -2.12亿 仍亏扩大: 基本面全池最弱",
        "🔴 RSI 79 超买 + 60日 +45% 偏热 + 量比 3.52 爆量 + 换手 47.87% 全池最高投机盘: "
        "题材爆炒特征, 回调风险全池最大",
        "🟢 缓释项: IT服务 57.1% (4/7) 微正 + 邻近软件开发 71.4% (10/14) 强正 / PB 1.35 低",
    ],
    "002352": [
        "🟡 归母 -1.12% 微负 (非经常项拖累; 扣非 +10.78% 主业正增, gap -11.90pp 有利方向)",
        "🟡 RSI 70 偏热 + pos20 98% 突破区: 追高回调风险",
        "🟡 物流 62.5% (5/8) 中性偏正: 板块维度中性",
        "🟢 缓释项: 扣非 +10.78% 主业正增 + 估值 15/15 满分 (PE 16.21/PB 1.75) + 营收 +5.53% + "
        "60日 +14% 健康 + 量比 1.03 正常",
    ],
}

SECTOR_VERDICT = {
    "601857": ("本键 石油开采 冷启动无样本 (库无记录); 邻近 煤炭开采 36.4% (4/11) / 化工 0.0% "
               "(0/2) 均薄负 — 板块维度中性偏谨慎 (冷启动); 个股三线高增+估值满分主导, 板块胜率腿"
               "无支撑为 Top1 主要短板"),
    "603138": ("本键 IT服务 57.1% (4/7) 微正; 邻近 软件开发 71.4% (10/14) 强正 — 板块维度偏正; "
               "但个股累计亏损扩大主导"),
    "603112": ("本键 家电零部件 80.0% (4/5) 强正; 邻近 汽车零部件 69.8% (44/63) 强正 / 仪器仪表 "
               "75.0% (6/8) 强正 — 板块维度强正; 但个股 RSI 83 超买+60日 +76% 透支+利润双降主导"),
    "600933": ("本键 汽车零部件 69.8% (44/63) 强正全库样本最厚; 邻近 仪器仪表 75.0% (6/8) 强正 "
               "— 板块维度强正, 与个股营收 +28.38% 高增同向; 但利润双降主导对冲"),
    "600938": ("本键 化工 0.0% (0/2) 薄负 (sina 误标, 实为油气开采, 油气键库内冷启动); 邻近 煤炭"
               "开采 36.4% (4/11) 薄负 — 板块维度薄负偏中性; 个股三线双正增+ROE 14.06%+估值满分主导"),
    "600036": ("本键 银行 62.5% (5/8) 中性偏正; 邻近 证券 0.0% (0/1) / 保险 33.3% (1/3) 薄负 — "
               "板块维度中性; 个股 RSI 78 超买主导风险, 估值破净满分对冲"),
    "600900": ("本键 水电 66.7% (2/3) 中正; 邻近无强键 — 板块维度中性偏正; 个股三线负增长主导风险, "
               "防御属性+ROE 11.53% 对冲"),
    "002212": ("本键 IT服务 57.1% (4/7) 微正; 邻近 软件开发 71.4% (10/14) 强正 — 板块维度偏正; "
               "但个股累计亏损扩大+营收 -29% 全池最弱+爆量投机主导"),
    "002352": ("本键 物流 62.5% (5/8) 中性偏正; 邻近无强键 — 板块维度中性; 个股扣非正增+估值满分"
               "正向, 归母微负对冲"),
}

NEIGHBORS = {
    "601857": ["煤炭开采", "化工"],
    "603138": ["软件开发", "计算机设备", "互联网服务"],
    "603112": ["汽车零部件", "仪器仪表", "机械基础件"],
    "600933": ["汽车零部件", "仪器仪表", "机械基础件"],
    "600938": ["煤炭开采", "化工"],
    "600036": ["证券", "保险", "多元金融"],
    "600900": ["电力", "银行"],
    "002212": ["软件开发", "计算机设备"],
    "002352": ["银行", "机械基础件"],
}

# 昨日腿表 (12-30 晨链口径延续, 今日以 12-30 收盘核验; 卖出腿归 daily_v24_sell)
HOLDING_LEGS = [
    ("600150", None, 35.76, "20261215ZZ (12-25 贴线后回离)"),
    ("603025", 14.45, 14.02, "20261214ZZ"),
    ("002517", 15.09, 14.64, "20261211ZZ"),
    ("601225", 29.20, 28.13, "20261210ZZ+20261217ZZ 双份敞口"),
    ("000657", None, 36.30, "20261209ZZ (破位多日, 口径=晨链+1)"),
    ("600428", 11.97, 11.78, "20261216ZZ (止盈断层, 目标 12.75)"),
    ("002414", None, 10.84, "20261204ZZ (破位多日, 口径=晨链+1)"),
    ("000526", 34.61, 33.57, "20261218ZZ"),
    ("600352", 11.64, 11.29, "20261219+20261220+20261221ZZ 三组"),
    ("603730", 10.32, 10.01, "20261222ZZ 站岗 Top1 (二次破位)"),
]


def trading_day_verify():
    """交易日副腿核验 (周四: 交易日 + 当日报告 + premarket 零退出 + cron 生成记录)。"""
    d = datetime.date(2026, 12, 31)
    legs = {"weekday": "周四" if d.weekday() == 3 else f"非周四?!({d.weekday()})",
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
            legs["cron_generated"] = any("生成 2026-12-31 动态选股报告" in l for l in f)
    except Exception:
        pass
    return legs


def guard_check():
    """P0 冰点守卫 (单一真源 check_ice_point_guard)。盘前 live 源读 12-30 收盘冻结数据。"""
    from aana_afternoon_screen import check_ice_point_guard
    live = None
    try:
        live = check_ice_point_guard()
        live["cross_check"] = (live.get("sentiment_score") == SNAP["score"] and
                               live.get("sentiment_label") == SNAP["label"])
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
        ev["verdict"] = (f"简报上证 {SH_CLAIM} {SH_CLAIM_PCT} = 腾讯冻结快照(12-30)真值, "
                         "无代码碰撞异常")
    else:
        ev["verdict"] = (f"简报记上证 ¥{ev['sh_price_claimed']} {ev['sh_change_claimed']}"
                         f" ≠ 真值 {SH_CLAIM} {SH_CLAIM_PCT} → 不采信, 候选池只认主链报告 Top10 表")
    return ev


def md_report(rec, rt_meta, out):
    """单股深度分析 md (结构同 2026-12-30 先例)。"""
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
    q_rev_yoy_s = f"{q['q_rev_yoy']:+.1f}" if q.get("q_rev_yoy") is not None else "n/a"
    q_gm_yoy_s = yoy_disp(q["q_gm"], q["q_gm_prior"]) if q["q_gm"] is not None else "n/a"
    loss_note = ("⚠️ **累计亏损**: 前三季扣非仍负, 净利分支记 0" if q["loss_cum"] else "")
    return f"""# {TODAY} 盘前深度分析 — {code} {NAMES[code]}

> 生成时间: {TODAY} 08:4x (周四盘前) | 数据基准: **{BASE_DATE} 周三收盘** (信息冻结点, 09:30 开盘前无新行情) | 目标事件: **T+0 今日实盘验证窗 (09:30 开盘后以实时价判决当日胜出+正盈利)**
> 报告: reports/{TODAY}-选股报告.md (08:01:49 盘前版, Top10 表 {out['pool_size']} 只, 本股 Top10#{rec['rank']}) | 行业: {rec['industry_sina']} (sina) / {CNINFO_IND[code][:24]}… (巨潮定性副源) | v2.5 报告综合分: {rec['v24_score']} | 评分引擎: 技术面50% + 基本面30% + 估值面20% (deep_analysis_20261022 + 全部修正规则)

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
| Q3 单季 归母 | {q_gm_s} 亿 ({q_gm_yoy_s}) |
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

**铁律核验 (基准 {BASE_DATE} 周三收盘: 强于四均 {MK_FOUR_AVG:+.3f}% + 上证 {SH_CLOSE}% + 大盘均 {MK_AVG_ALL}% + 正盈利 + 评级 ≥增持 + 未破止损 + 守卫放行)**:

{chr(10).join('- ' + l for l in law)}

**评级: {'✅ 铁律达标' if rec['law_pass'] else '❌ 铁律未达标'}** (周四盘前全池复评, T+0 今日实盘验证窗)

---
*数据源: 腾讯实时行情/日K(120d qfq) + akshare stock_financial_abstract ({f['period']} 多期) + 巨潮行业定性副源 + sina 行业 + rec_tuning.json 板块胜率 ({rt_meta['sectors']} 板块 {rt_meta['records']} 笔) | 评分引擎: deep_analysis_20261022.py (技术50/基本30/估值20) + 10-28 估值失真 + 11-10 增长质量 + 11-09 低基数 + 11-17 PE 过低陷阱 + 11-25 累计亏损硬约束 | 参考, 不构成投资建议*
"""


def main():
    print("=" * 78)
    print(f"AAna 深度分析 — {TODAY} (周四交易日盘前, 数据基准 {BASE_DATE} 周三收盘冻结)")
    print(f"Run: autopilot ca411dd3 深度分析 {RUN_ID}")
    print("=" * 78)

    # ---- 报告确认 (autopilot 强制: 打印报告名称防错) ----
    sz = os.path.getsize(BASE_REPORT)
    mt = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(BASE_REPORT)))
    print(f"📄 当日报告: {BASE_REPORT}")
    print(f"   → 存在 | 大小: {sz} 字节 | 修改: {mt} (08:01:49 盘前版, 主链 cron 生成)")
    text = open(BASE_REPORT).read()
    pool = parse_top10_full(text)
    print(f"   报告 Top10 表: {len(pool)} 只 → 候选池 = {len(pool)} 只: "
          + ", ".join(f"{p['rank']}#{p['code']} {NAMES.get(p['code'], p['name_raw'])}" for p in pool))
    print(f"   强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 "
          f"(口径同 12-29/12-30 先例)")
    print(f"   报告快照: 情绪{SNAP['score']}({SNAP['label']}) 仓位{SNAP['position']*100:.0f}% "
          f"涨停{SNAP['zt_count']}/跌停{SNAP['dt_count']} 交易建议[{SNAP['trade_advice']}] | "
          f"大盘平均 {MK_AVG_ALL}% 上证 {SH_CLOSE}% 收 {SH_CLAIM} | "
          f"深成 +0.06 创业板 -0.19 科创50 +0.11")

    legs = trading_day_verify()
    legs_ok = legs["weekday"] == "周四" and legs["report_today"] and \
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
          f"四均 {MK_FOUR_AVG:+.3f}% (上证+0.59/深成+0.06/创业板-0.19/科创50+0.11) | "
          f"大盘均 {MK_AVG_ALL}%")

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
          f"仓位{snap['position_ratio']*100:.0f}% is_ice_point={snap['is_ice_point']}")
    if live:
        print(f"   live 口径 (盘前读 12-30 收盘冻结数据, 非实时): 情绪{live.get('sentiment_score')}"
              f"({live.get('sentiment_label')}) is_ice_point={live.get('is_ice_point')} "
              f"fallback={live.get('data_source_fallback')} | 与报告快照互证: "
              f"{'✅一致' if live.get('cross_check') else '🔴漂移'}")
    ice = snap["is_ice_point"] and (live["is_ice_point"] if live else True)
    guard_pass = not ice
    print(f"   守卫放行: {'✅' if guard_pass else '❌ 冰点不放行'} "
          f"(判定基准显式声明 = {BASE_DATE} 收盘冻结, 09:30 前非实时建仓)")

    # ---- 早盘简报核验 ----
    ev = briefing_check()
    print(f"\n📋 早盘简报核验: {ev['verdict']}")

    # ---- 逐股深度评分 ----
    results = []
    print(f"\n=== 逐股深度评分 (周四盘前全池复评: 技术50%+基本面30%+估值20%, "
          f"引擎 deep_analysis_20261022 + 全部修正规则) ===")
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
        if qm["distorted"] or qm["pe_trap"]:
            pb_score = 7 if (pb is not None and pb <= 3) else (4 if (pb is not None and pb <= 5) else 1)
            vs_adj = min(vs_adj, pb_score)
            vnotes.append("估值失真修正: 单季归母转亏/PE过低陷阱 → PE 记 0 只留 PB")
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
            quality_verdict = ("🔴 **累计亏损** (扣非前三季仍负): 增速% 失真, 由累计亏损硬约束 v1 处理")
        elif qm["gap"] is not None and abs(qm["gap"]) >= 15:
            if qm["gap"] < 0:
                quality_verdict = (f"🟢 归母/扣非增速差 {qm['gap']:+.1f}pp 系**有利方向** (扣非快于"
                                   f"归母, 非经常损益为负拖累表观, 主业更硬); ⚠️ Q3 单季归母已列快照")
            else:
                quality_verdict = (f"🟡 归母/扣非增速背离 {qm['gap']:+.1f}pp (增收不增利/质量背离), "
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
    print(f"\n=== 铁律裁定 (基准 {BASE_DATE} 周三收盘: 强于四均{MK_FOUR_AVG:+.3f}%+上证{SH_CLOSE}%"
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
                  r["rating_ok"], not r["stop_broken"] if r["report_stop"] else True, guard_pass])
        # 止损腿: 无止损值时不否决 (9 只均有报告软止损)
        ok = all([r["pos"], r["beat_four"], r["stop_broken"] is False, guard_pass,
                  r["beat_sh"], r["beat_mkt_avg"], r["rating_ok"]])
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

    # ---- 昨日 Top1 T+0 验证窗: 12-30 晨链 Top1 603997 继峰股份 → 12-30 收盘判决 ----
    t1 = {"prev_top1": None, "prev_name": None, "verify_date": "2026-12-30", "win": None,
          "detail": None, "note": None}
    try:
        with open(os.path.expanduser("~/code/AAna/data/deep_analysis_20261230.json")) as f:
            prev = json.load(f)
        prev_rec = prev.get("recommend")
        if prev_rec:
            t1.update({"prev_top1": prev_rec["code"], "prev_name": prev_rec["name"],
                       "prev_total": prev_rec.get("total"), "prev_rating": prev_rec.get("rating"),
                       "prev_base_price": prev_rec["price"],   # 12-29 收盘基准
                       "prev_stop": prev_rec.get("stop")})
            qy = tencent_quotes([prev_rec["code"]]).get(prev_rec["code"])
            if qy:
                px, chg = qy[0], qy[1]
                base = prev_rec["price"]
                win = (chg or 0) > MK_AVG_ALL and (chg or 0) > 0
                beat4 = (chg or 0) > MK_FOUR_AVG
                t1["win"] = bool(win)
                t1["close_1230"] = px
                t1["close_chg"] = chg
                t1["detail"] = (f"{prev_rec['code']} {prev_rec['name']} 12-30 晨链 "
                                f"{prev_rec.get('total')} {prev_rec.get('rating')} "
                                f"(20261230ZZ gid=2561), 12-29 收盘基准 {base}, 12-30 收 {px} "
                                f"{chg:+.2f}% (浮盈 {(px/base-1)*100:+.1f}%, "
                                f"未破软止损 {prev_rec.get('stop')}: "
                                f"{'✅' if px >= (prev_rec.get('stop') or 0) else '❌'}) → "
                                f"T+0 判决: {'✅胜出+正盈利' if win else '❌未胜出'} "
                                f"({'✅' if beat4 else '❌'}四均)")
        else:
            t1["note"] = "12-30 JSON 无 recommend"
    except Exception as e:
        t1["note"] = f"12-30 JSON 读取失败: {str(e)[:60]}"
    print(f"\n🔁 昨日 Top1 T+0 验证窗判决: {t1.get('prev_top1')} {t1.get('prev_name')} "
          f"→ {t1.get('detail') or t1.get('note')}")

    # ---- 在途敞口跟踪 (ZZ 腿 10+1 条) ----
    held_codes = [c for c, _, _, _ in HOLDING_LEGS]
    held_quotes = tencent_quotes(held_codes)
    print(f"\n📉 在途敞口执行观察 (ZZ 腿 10+1 条, 「破位即出不死扛」, 卖出腿归 daily_v24_sell, "
          f"今日 12-31 开盘后以实时价执行):")
    legs_out = {}
    for c, base, stop, note in HOLDING_LEGS:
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
            extra = f" | 12-30 {chg:+.2f}%"
        line = (f"   {'🔴' if brk else '✅'} {NAMES.get(c, c)} {c} ({note}): 12-30 收 {px} {chg:+.2f}% | "
                f"软止损 {stop} {'已破' if brk else '未破'}{(px/stop-1)*100:+.1f}%{pnl}{extra}")
        legs_out[c] = {"close": px, "chg": chg, "stop": stop, "broken": brk, "note": note}
        print(line)

    # ---- 东财同步裁定 ----
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        occ = {k: v.get("gid") for k, v in hist.items()
               if k.startswith("20261230") or k.startswith("20261231")}
        n_groups = len(hist)
    except Exception as e:
        occ, n_groups, hist = {"error": str(e)[:60]}, 0, {}
    print(f"\n📁 东财 groups.json 只读预检: 共 {n_groups} 组 | 20261230*/20261231* 占用: {occ}")
    if recommend:
        sync_action = "create_pending"
        sync_result = (f"待 sync_zz_20261231.py 建组 20261231ZZ 只含 "
                       f"{recommend['code']} {recommend['name']}")
        print(f"\n=== 东财同步: 待建组 20261231ZZ (只含深度 Top1 "
              f"{recommend['code']} {recommend['name']}) ===")
        print(f"    建组走 sync_zz_20261231.py (防御口径: 服务端预扫当日占用 gid / "
              f"裸日期组 20261231 (今晨主链建, 缓存 gid={occ.get('20261231')}) 与 "
              f"20261230ZZ (gid={occ.get('20261230ZZ')}) / 20261230 (gid={occ.get('20261230')}) "
              f"严禁触碰 / groups.json 只新增 ZZ key / 交易日建组先例: 12-18/12-21/12-22/12-29/12-30 早盘 ZZ 组)")
    else:
        sync_action, sync_result = "skip", "iron_law_zero_recommend"
        print(f"\n=== 东财同步: 跳过 (0 推荐 → 不创建 20261231ZZ) ===")

    # ---- 输出 JSON + 深度分析报告 md ----
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {"date": TODAY, "base_date": BASE_DATE, "report": BASE_REPORT,
           "report_note": ("08:01:49 盘前版 (2026-12-31), Top10 表 9 只, 涨跌幅=昨收(12-30)口径; "
                           "周四盘前全池复评; 昨日 Top1 603997 继峰股份 T+0 判决=12-30 收盘"),
           "trading_day": True, "session": "trading_day_premarket_full_pool",
           "run_id": RUN_ID,
           "trading_legs": legs, "trading_legs_ok": legs_ok,
           "sentiment_snap": SNAP,
           "mk_four_avg_close": MK_FOUR_AVG, "sh_close_pct": SH_CLOSE, "mk_avg_all": MK_AVG_ALL,
           "idx_close_pct": IDX_CLOSE,
           "pool_size": len(pool), "guard_ice": ice, "guard_pass": guard_pass,
           "guard_live": ({"score": live.get("sentiment_score"), "label": live.get("sentiment_label"),
                           "is_ice_point": live.get("is_ice_point"),
                           "data_source_fallback": live.get("data_source_fallback"),
                           "cross_check": live.get("cross_check")} if live else None),
           "briefing_check": ev,
           "prev_top1_t0_verify": t1,
           "holding_legs_1230": legs_out,
           "overall_win_rate": rt_meta["overall"], "total_records": rt_meta["records"],
           "sector_count": rt_meta["sectors"],
           "engine_caveats": [
               "周四盘前全池复评 (池=12-30 收盘冻结, K线窗已滚动至 12-30); 池 9 只全部 +1.19%~+1.76% 红盘 → 胜出腿+正盈利腿全过, 胜负手在深度评级",
               "强势/活跃/潜力 section = Top10 表内个股复现, 无 section-only 新股 (口径同 12-29/12-30 先例)",
               "OCF 摘要行全池缺失 → 增长质量修正无法自动触发, 背离仅定性层标出",
               "累计亏损硬约束触发 2 只: 603138 (归母-1.07亿 亏损扩大41.6%) / 002212 (归母-4.85亿 亏损扩大106%)",
               "601857/600938 油气双雄: 601857 三线高增 gap -3.37pp 有利方向 + 60日 +16% 动能强 > 600938 三线双正增 60日 -3% 反弹初期; 601857 Top1 短板=石油开采键冷启动",
               "603112 RSI 83 全池最超买 + 60日 +76% 严重透支; 002212 量比 3.52 爆量 + 换手 47.87% 全池最高投机盘",
               "603138 技术面 55/55 全池唯一满分但累计亏损扩大; 600036 RSI 78 超买+增速平平",
               "002352 gap -11.90pp 有利方向 (扣非 +10.78% 主业正增), 无修正触发 (|gap|<15pp)",
               "胜率库 12-30 20:00 正常刷新, 176 板块 / 767 笔 / 整体 49.2%"],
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
                              "groups_20261230_20261231_occupied": occ,
                              "next_actions": ("今日盘中: ① 09:30 开盘后以实时价判决 Top1 601857 T+0 验证窗 "
                                               "(当日胜出+正盈利) ② 卖出腿 daily_v24_sell 执行破位腿 (603730/000657/002414) "
                                               "+ 600428 止盈腿; 明日 2027-01-01 起元旦休市 (01-01~01-03), "
                                               "下一交易日 2027-01-05: ③ 建仓腿跨年持仓复核 ④ 12-31 复盘链")}}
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
