#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步 12/21 深度分析推荐股 → 东方财富组合 20261221ZZ (周一·交易日盘前链路)
先例: 12-18 早盘 ZZ 组 (gid=2426 学大教育) 交易日建组先例; 组合名 YYYYMMDD+ZZ 纯数字字母
- Top 1: 600352 浙江龙盛 (深度评分 88.0 买入, 12-18 +1.57% 全胜出腿: 四均 -0.412/上证 +0.10/大盘均
  -0.49 + 正盈利; 三驾马车同向高增 营收+15.1%/归母+18.1%/扣非+39.8% gap -21.7pp 有利方向,
  Q3 单季扣非 +60.8% 加速, PE 18.19/PB 1.16 全池最低级, 技术 55/55)
- 本日 = 12-18 池第三次独立复验 (周一交易日, 12-19 全池重评分 + 12-20 逐股一致): 重跑引擎
  全池评分+Top1 与周末复验逐股一致, 判决冻结维持; 达标池 6 只 (只同步 Top1, 口径同前)
- T+1 验证窗 = 今日 12-21 实盘 (09:30 开盘后以实时价验证「12-18 已胜出者是否今日继续胜出+正盈利」)
- 守卫: 12-18 收盘 情绪 50 分歧 (快照口径为准, live 盘前读空数据判冰点为盘前伪冰点, 声明基准) → 放行
- 防御: 服务端预扫当日占用 gid / 裸日期组 20261221 (今晨主链建, gid=2451) 严禁触碰 / groups.json
  只新增 ZZ key / 不动周末双组 20261219ZZ (gid=2441) + 20261220ZZ (gid=2446)
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = '20261221ZZ'
DATE8 = '20261221'
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261221.json")

with open(OUT_JSON) as f:
    out = json.load(f)
rec = out.get("recommend")
if not rec:
    raise SystemExit("deep_analysis_20261221.json 无 recommend (0 推荐) → 不建组, 中止")
TOP1 = rec["code"]
print(f"Top1 (from deep_analysis_20261221.json): {TOP1} {rec['name']} 深度 {rec['total']} {rec['rating']}")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        pass
    center = max(gids) if gids else 2446
    lo, hi = max(136, center - 60), center + 60

    def probe(g):
        try:
            r, _ = ep.api_call(ep.mkurl('gstkinfos', g=g), max_retries=0)
            if r.get('state') != 0:
                return None
            stks = r.get('data', {}).get('stkinfolist', [])
            if not stks:
                return None
            ut = str(stks[0].get('updatetime', ''))
            if len(ut) >= 8 and ut[:8] == DATE8:
                codes = [s.get('security', '').split('$')[1] for s in stks]
                return (g, ut, codes)
        except Exception:
            return None
        return None

    found = {}
    with ThreadPoolExecutor(max_workers=20) as ex:
        for res in ex.map(probe, range(lo, hi)):
            if res:
                found[res[0]] = (res[1], res[2])
    return found, (lo, hi)


def main():
    ok = ep.load_cookie()
    print("cookie ok:", bool(ok))

    with open(GROUPS_FILE) as f:
        history = json.load(f)
    morning_entry = history.get(DATE8)
    morning_gid = morning_entry.get('gid') if isinstance(morning_entry, dict) else None
    print(f"groups.json 裸日期 key {DATE8} -> gid={morning_gid} (今晨主链建组, 必须不动)")

    # 1. 服务端预扫当日存活组 (识别已存在的非 ZZ 组, 防撞名)
    found, rng = scan_today_groups()
    print(f"服务端当日 (updatetime[:8]=={DATE8}) 存活组: {len(found)} 个, 扫描区间 {rng}")
    for g, (ut, codes) in sorted(found.items()):
        tag = "⚠️裸日期组" if str(g) == str(morning_gid) else "其他组"
        print(f"  gid={g} {tag} updatetime={ut} 含 {len(codes)} 只 {codes}")
    occupied_gids = set(found.keys())

    # 2. 创建 ZZ 组 (幂等: 缓存已有 gid 时先服务端验证复用, 避免重复建组)
    cached = history.get(GROUP_NAME)
    gid = None
    located_existing = False
    if isinstance(cached, dict) and cached.get('gid'):
        cgid = int(cached['gid'])
        cr, _ = ep.api_call(ep.mkurl('gstkinfos', g=cgid), max_retries=1)
        if cr.get('state') == 0:
            gid = cgid
            located_existing = True
            print(f"复用缓存 ZZ 组 gid={gid} (服务端验证存活)")
        else:
            print(f"缓存 gid={cgid} 服务端已失效 (state={cr.get('state')}), 走创建路径")
    if gid is None:
        gid = ep.create_group(GROUP_NAME)
        if not gid:
            # -131: 组名已存在 → 按内容定位: 非裸日期 gid 且内容恰好 == [TOP1]
            cands = [g for g, (ut, cs) in found.items()
                     if str(g) != str(morning_gid) and cs == [TOP1]]
            print(f"create_group 返回空 (组名已存在), 按内容定位候选: {cands}")
            if len(cands) == 1:
                gid = cands[0]
                located_existing = True
                print(f"命中唯一候选 gid={gid} (服务端内容 == [{TOP1}])")
            else:
                raise SystemExit(f"create_group 失败且无法唯一定位 ZZ 组 (候选={cands}), 中止不写缓存")
        else:
            print(f"create_group({GROUP_NAME}) -> gid={gid}")

    # 3. 防御: 新建 gid 不得等于任何已存在的当日组 (裸日期组等)
    if gid in occupied_gids and not located_existing:
        raise SystemExit(f"gid={gid} 与服务端已存在的当日组冲突, 中止不写缓存")
    if morning_gid and str(gid) == str(morning_gid):
        raise SystemExit(f"gid={gid} 是裸日期组, 中止不写缓存")

    # 4. 加唯一 1 只
    n = ep.add_stocks(gid, [TOP1])
    print("add_stocks:", n)

    # 5. 服务端验证: 恰好 1 只且代码 == TOP1
    r, _ = ep.api_call(ep.mkurl('gstkinfos', g=gid), max_retries=2)
    stks = r.get('data', {}).get('stkinfolist', [])
    codes = [s.get('security', '').split('$')[1] for s in stks]
    print(f"gstkinfos gid={gid}: {len(stks)} 只 {codes} "
          f"updatetime={stks[0].get('updatetime') if stks else '-'}")
    assert len(stks) == 1 and codes == [TOP1], f"验证失败: {codes}"

    # 6. 更新 groups.json (只新增 ZZ key, 碰都不碰裸日期 key 与昨日组)
    prev_zz = history.get('20261220ZZ')
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2026-12-21 周一盘中盘前深度分析 Top1 浙江龙盛600352 (深度评分88.0买入, 12-18池第三次独立"
                 f"复验 12-19重评分+12-20逐股一致: 重跑引擎全池评分+Top1与周末复验逐股一致, 技术55/55满分 RSI63健康 + "
                 f"基本面18/30 三驾马车同向高增 营收+15.11%/归母+18.09%/扣非+39.76% gap-21.7pp有利方向 "
                 f"Q3单季扣非+60.8%加速 + 估值15/15 PE18.19/PB1.16全池最低级, 染料全球龙头 中间体自供"
                 f"一体化+减水剂+地产, 当日报告=2026-12-21-选股报告.md 08:01:58盘前版 池10只铁律合格"
                 f"6只居首: 安泰科技86.2买入(三驾马车高增 营收+40.4% Q3营收+42.3%加速)/福耀玻璃77.4"
                 f"买入(ROE16.03%优秀但归母-15%双降 汽车零部件板块75%全库最强)/青岛港74.6增持(PE13.39"
                 f"低估值但增收平利)/中国中免72.0增持(减收增利 归母+20.3%)/宁波精达66.4增持(Q3营收"
                 f"+70.7%加速但RSI80超买), 未达标4只 深圳新星63.5(Q3单季仍亏 TTM微亏 PE-390失真)/"
                 f"中恒电气53.5(PE116.77 60日-21%弱势 换手18.27%全池最高)/麦迪科技51.3(Q3营收-35.5%"
                 f"单季转亏 PE586失真)/锋龙股份41.6(扣非转亏 累计亏损硬约束 gap+113.6pp PB10.98全池"
                 f"最高), 12-18 +1.57%全胜出腿(四均-0.412%/上证+0.10%/大盘均-0.49%)+正盈利, 守卫放行"
                 f"情绪50分歧(快照口径为准 live盘前读空数据伪冰点已声明); 板块纺织化学用品冷启动无记录, 邻近化学制品100%(1/1)/其他化学"
                 f"原料50%(1/2), 目标12.22 软止损11.29; "
                 f"⚠️pos20 97%突破区宜分批不追高 ROE5.04%染料周期底部回升初期; "
                 f"交易日建组先例12-18早盘ZZ组, 周末双组20261219ZZ(gid=2441)+20261220ZZ(gid=2446)同标的, "
                 f"本组为第3组(第3份敞口已明示), T+1验证窗=今日12-21实盘(09:30开盘后实时价判决); "
                 f"裸日期组20261221(gid={morning_gid} 今晨主链)与20261218ZZ(gid=2426 学大教育)/20261217ZZ"
                 f"(gid=2401 陕西煤业)未受影响; "
                 f"autopilot ca411dd3 run {out.get('run_id')}"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    assert (recheck.get(DATE8) or {}).get("gid") == morning_gid, "裸日期 key 被改动!"
    assert (recheck.get('20261220ZZ') or {}).get("gid") == (prev_zz or {}).get("gid"), "20261220ZZ 被改动!"
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"裸日期 key 未动 (gid={(recheck.get(DATE8) or {}).get('gid')}); "
          f"20261219ZZ 未动 (gid={(recheck.get('20261219ZZ') or {}).get('gid')})")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
