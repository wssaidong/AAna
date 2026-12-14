#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-14 早盘: 建组 20261214ZZ 只含深度 Top1 (603025 大豪科技, 81.6 买入)。

铁律裁定 (deep_analysis_20261214): 基准 12-11 收盘 大豪科技 +3.07% 胜四均 -1.365%/上证 -0.65%/
大盘均 -0.83% + 正盈利 + 深度 81.6 买入 (技术 48/55 均线多头 RSI75 pos20 98% 突破区 + 基本面
26/30 ROE 25.7% 全池最高 三驾马车干净 +28.49%/+25.68%/+22.40% + 估值 9/15 PE 18.31 合理 PB
5.37 偏高) + 未破止损 14.02 + 守卫放行 (情绪 45 分歧 仓位 50%) → 全池 Top1;
三美股份 77.1 / 国茂股份 74.6 / 家家悦 74.4 / 科沃斯 73.6 / 大商股份 68.8 / 香飘飘 66.6 达标
但分数次之; 新坐标 62.6 / 张江高科 61.0 / 西昌电力 51.2 评级不过线。

背景地雷 (10-28 撞名教训 + 先例):
  1. 今晨裸日期组 20261214 (gid=2311, 今晨主链建的组) 严禁触碰
  2. 上周组 20261211ZZ (gid=2296 恺英网络) / 20261211PP (gid=2301) / 裸日期 20261211 (gid=2306)
     — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261214ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261211 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261214) 所有存活 gid, 记下占用集合
  2. create_group("20261214ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 603025)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261214ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261214ZZ"
DATE8 = "20261214"
TOP1 = "603025"
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        pass
    center = max(gids) if gids else 2311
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
    print(f"groups.json 裸日期 key {DATE8} -> gid={morning_gid} (今晨主链组, 必须不动)")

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

    # 6. 更新 groups.json (只新增 ZZ key, 碰都不碰裸日期 key)
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2026-12-14 早盘深度分析 Top1 大豪科技603025 (深度评分81.6买入, 技术48/55 "
                 f"均线多头RSI75 pos20 98%突破区 + 基本面26/30 ROE25.7%全池最高 三驾马车干净 "
                 f"归母+28.49%/扣非+25.68%/营收+22.40% Q3单季+18.7% + 估值9/15 PE18.31合理 "
                 f"PB5.37偏高, 刺绣机电控+红星白酒双主业, 池10只铁律合格7只居首: 三美股份77.1"
                 f"买入(制冷剂配额ROE18.7% PE13.76量比2.94但60日-16%弱势板块冷启动)/国茂股份"
                 f"74.6(干净增长机械基础件85.7% 6/7)/家家悦74.4(Q3单季+40.35%改善)/科沃斯73.6"
                 f"(归母-3.5%vs扣非-19.7%背离16.2pp Q3单季-72.4%)/大商股份68.8(PB0.65破净"
                 f"Q3-66.4%恶化)/香飘飘66.6(扣非-0.04亿累计亏损硬约束), 未达标3只 新坐标62.6/"
                 f"张江高科61.0/西昌电力51.2(PE320+换手12.12%爆量), 12-11分歧下跌日+3.07%全胜出腿"
                 f"(四均-1.365%/上证-0.65%/大盘均-0.83%), 守卫放行情绪45分歧仓位50%; "
                 f"板块工控自动化100%(6/6)+邻近白酒100%(5/5)强正双击, 目标15.17 软止损14.02; "
                 f"裸日期组20261214(gid={morning_gid})未受影响; "
                 f"autopilot ca411dd3 run 01a271f5"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    assert (recheck.get(DATE8) or {}).get("gid") == morning_gid, "裸日期 key 被改动!"
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"裸日期 key 未动 (gid={recheck[DATE8]['gid']})")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
