#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-04 早盘: 建组 20261204ZZ 只含深度 Top1 (002414 高德红外, 80.2 买入)。

铁律裁定 (deep_analysis_20261204): 基准 12-03 收盘 高德红外 +4.49% 胜四均 -0.547%/上证 -0.10%/
大盘均 -0.39% + 正盈利 + 深度 80.2 买入 (技术42/55 + 基本面30/30 满分 营收+91.5% 归母+217% ROE21.8%
+ 估值9/15 PE24.5合理) + 未破止损 10.84 + 守卫放行 (快照+live 双口径 情绪 60 回暖 仓位 70%) →
全池 Top1; 山东威达 75.4 买入 / 神驰机电 67.2 增持 同样达标但分数次之。

背景地雷 (10-28 撞名教训 + 先例):
  1. 今日裸日期组 20261204 (gid=2201, 今晨 08:03 建的空占位组) 严禁触碰
  2. 昨日组 20261203ZZ (gid=2181) / 20261203 (gid=2196) / 20261203PP (gid=2191) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261204ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261203 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261204) 所有存活 gid, 记下占用集合
  2. create_group("20261204ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 002414)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261204ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261204ZZ"
DATE8 = "20261204"
TOP1 = "002414"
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
    center = max(gids) if gids else 2201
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
    print(f"groups.json 裸日期 key {DATE8} -> gid={morning_gid} (今晨空占位组, 必须不动)")

    # 1. 服务端预扫当日存活组 (识别已存在的非 ZZ 组, 防撞名)
    found, rng = scan_today_groups()
    print(f"服务端当日 (updatetime[:8]=={DATE8}) 存活组: {len(found)} 个, 扫描区间 {rng}")
    for g, (ut, codes) in sorted(found.items()):
        tag = "⚠️裸日期占位组" if str(g) == str(morning_gid) else "其他组"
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

    # 3. 防御: 新建 gid 不得等于任何已存在的当日组 (裸日期占位组等)
    if gid in occupied_gids and not located_existing:
        raise SystemExit(f"gid={gid} 与服务端已存在的当日组冲突, 中止不写缓存")
    if morning_gid and str(gid) == str(morning_gid):
        raise SystemExit(f"gid={gid} 是裸日期占位组, 中止不写缓存")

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
        "note": (f"2026-12-04 早盘深度分析 Top1 高德红外002414 (深度评分80.2买入, 技术42/55 RSI68偏热"
                 f"20日93%突破区+基本面30/30满分 营收+91.5%/归母+217.1%/扣非+235.7%/ROE21.8%"
                 f"军贸军品订单放量+估值9/15 PE24.5合理PB5.64偏高, 池5只铁律合格3只居首: "
                 f"山东威达75.4买入(归母扣非大劈叉61pp非经常项推高+RSI78超买)/神驰机电67.2增持"
                 f"(归母-50.5%扣非-54.4%盈利双降), 野马电池51.7中性(累计亏损硬约束)/云鼎科技44.4减持"
                 f"(三线负增长)不过线; 12-03基准+4.49%全池最强 下跌日(四均-0.547%)逆市收红胜出, "
                 f"守卫放行情绪60回暖仓位70%; 板块其他电子80%(4/5), 邻近半导体100%(1/1); "
                 f"裸日期组20261204(gid={morning_gid})未受影响; 目标11.74(20日高) 软止损10.84; "
                 f"autopilot ca411dd3 run 01a23e75"),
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
