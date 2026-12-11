#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-11 早盘: 建组 20261211ZZ 只含深度 Top1 (002517 恺英网络, 84.5 买入)。

铁律裁定 (deep_analysis_20261211): 基准 12-10 收盘 恺英网络 +3.29% 胜四均 +0.912%/上证 +0.49%/
大盘均 +0.94% + 正盈利 + 深度 84.5 买入 (技术 38/55 均线多头 RSI71 pos20 66% 中上不追高 60日
-11% 弱势低位 + 基本面 30/30 满分 ROE 18.6% 优秀 归母+30.7%/营收+78.1% 全池最高增速 + 估值
15/15 满分 PE 13.49 全池最低) + 未破止损 14.64 + 守卫放行 (情绪 68 回暖 仓位 70%) → 全池 Top1;
大豪科技 79.8 / 科沃斯 73.6 / 百润股份 71.4 / 北京人力 65.2 同样达标但分数次之; 其余 5 只评级
不过线 (600559 63.6 中性 / 603589 56.0 / 603477 49.0 累计亏损 / 002304 43.9 Q3单季转亏 /
002268 34.4 累计亏损+换手 20.9% 爆量)。

背景地雷 (10-28 撞名教训 + 先例):
  1. 今晨裸日期组 20261211 (gid=2291, 今晨主链建的空组) 严禁触碰
  2. 昨日组 20261210ZZ (gid=2271) / 裸日期 20261210 (gid=2286) / 20261210PP (gid=2281) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261211ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261210 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261211) 所有存活 gid, 记下占用集合
  2. create_group("20261211ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 002517)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261211ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261211ZZ"
DATE8 = "20261211"
TOP1 = "002517"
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
    center = max(gids) if gids else 2291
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
        "note": (f"2026-12-11 早盘深度分析 Top1 恺英网络002517 (深度评分84.5买入, 技术38/55 "
                 f"均线多头RSI71 pos20 66%中上不追高 60日-11%弱势低位启动 + 基本面30/30满分 "
                 f"ROE18.6%优秀 归母+30.7%营收+78.1%全池最高增速 扣非+17.8% + 估值15/15满分 "
                 f"PE13.49全池最低, PE13.49/PB2.96, 传奇IP+小游戏研运一体, 池10只铁律合格5只居首: "
                 f"大豪科技79.8买入(三驾马车干净ROE25.7%全池最高但RSI74偏热)/科沃斯73.6增持"
                 f"(归母-3.5%vs扣非-19.7%背离16.2pp增收不增利OCF缺失修正未触发定性标出)/"
                 f"百润股份71.4增持RSI90超买/北京人力65.2增持归母-48.9%薄利, 其余5只不过线 "
                 f"600559 63.6中性/603589 56.0利润腰斩/603477 49.0累计亏损-11.5亿猪周期/"
                 f"002304 43.9 Q3单季转亏-7.71亿估值失真修正触发/002268 34.4累计亏损+换手20.88%"
                 f"全池最高爆量, 12-10回暖日+3.29%全胜出腿(四均+0.912%/上证+0.49%/大盘均+0.94%), "
                 f"守卫放行情绪68回暖仓位70%; 板块移动互联网服务55.6%(5/9)中性偏正, "
                 f"目标16.28 软止损14.64; 裸日期组20261211(gid={morning_gid})未受影响; "
                 f"autopilot ca411dd3 run 01a26282"),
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
