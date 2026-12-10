#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-10 早盘: 建组 20261210ZZ 只含深度 Top1 (601225 陕西煤业, 97.0 买入)。

铁律裁定 (deep_analysis_20261210): 基准 12-09 收盘 陕西煤业 +1.68% 胜四均 -0.33%/上证 -0.12%/
大盘均 -0.72% + 正盈利 + 深度 97.0 买入 (技术 55/55 满分 均线多头 RSI62 pos20 92% 突破区 量比
1.38 温和放量 + 基本面 27/30 ROE 15.9% 优秀 归母+34.2%/扣非+35.0% + 估值 15/15 满分 PE 13.31·
PB 2.63 全池唯一双低) + 未破止损 28.13 + 守卫放行 (情绪 45 分歧 仓位 50%) → 全池 Top1;
五洲新春 86.4 / 北方稀土 81.1 同样达标但分数次之 (603667 归母+898% vs 扣非-22.9% 增长质量
背离引擎未触发 OCF 缺失, 定性标出); 其余 4 只评级不过线 (002439 56.0 负基数 artifact/
603220 53.9/600536 49.5/000158 33.4)。

背景地雷 (10-28 撞名教训 + 先例):
  1. 今晨裸日期组 20261210 (gid=2266, 今晨主链建的空组) 严禁触碰
  2. 昨日组 20261209ZZ (gid=2251) / 裸日期 20261209 (gid=2261) / 20261209PP (gid=2256) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261210ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261209 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261210) 所有存活 gid, 记下占用集合
  2. create_group("20261210ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 601225)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261210ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261210ZZ"
DATE8 = "20261210"
TOP1 = "601225"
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
    center = max(gids) if gids else 2266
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
    print(f"groups.json 裸日期 key {DATE8} -> gid={morning_gid} (今晨主链空组, 必须不动)")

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
        "note": (f"2026-12-10 早盘深度分析 Top1 陕西煤业601225 (深度评分97.0买入, 技术55/55满分 "
                 f"均线多头RSI62健康pos20 92%突破区量比1.38温和放量+基本面27/30 ROE15.9%优秀 "
                 f"归母+34.2%/扣非+35.0%营收+4.0%+估值15/15满分 PE13.31/PB2.63全池唯一双低, "
                 f"动力煤龙头高分红类债, 池10只铁律合格6只居首: 五洲新春86.4买入(归母+898%vs扣非-22.9%"
                 f"增长质量背离引擎未触发OCF缺失定性标出)/北方稀土81.1买入/百润股份71.4增持RSI77超买/"
                 f"恒生电子67.6增持/海立股份67.0增持, 其余4只不过线002439 56.0负基数artifact/"
                 f"603220 53.9/600536 49.5累计亏损/000158 33.4累计亏损换手19.3%爆量, "
                 f"12-09回调日+1.68%全胜出腿(四均-0.33%/上证-0.12%/大盘均-0.72%宽度塌陷日5/89), "
                 f"守卫放行情绪45分歧仓位50%; 板块煤炭开采42.9%(3/7)薄负不构成硬约束沿基本面压倒先例, "
                 f"目标30.45 软止损28.13; 裸日期组20261210(gid={morning_gid})未受影响; "
                 f"autopilot ca411dd3 run 01a25d5b"),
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
