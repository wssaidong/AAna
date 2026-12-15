#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-15 早盘: 建组 20261215ZZ 只含深度 Top1 (600150 中国船舶, 94.2 买入)。

铁律裁定 (deep_analysis_20261215): 基准 12-14 收盘 中国船舶 +3.10% 胜四均 -0.038%/上证 +0.10%/
大盘均 +0.29% + 正盈利 + 深度 94.2 买入 (技术 53/55 均线多头 RSI62 健康 pos20 94% 突破区 + 基本面
26/30 三驾马车 营收+22.1%/归母+129.7%/扣非+209% 全池最强 + 估值 15/15 PE 17.97 PB 1.80 双合理)
+ 未破止损 35.76 + 守卫放行 (情绪 63 回暖 仓位 70%) → 全池 Top1;
电投能源 90.5 / 以岭药业 76.8 / 旭升集团 73.0 / 云天化 69.8 / 龙版传媒 69.4 达标但分数次之;
同仁堂 63.6 中性 / 通威股份 51.2 (累计亏损 -67.59亿 硬约束) / 峨眉山Ａ 48.2 (换手 31.88% 爆量
炒作) / 电科网安 34.4 (累计亏损 -2.13亿 硬约束 + PE 373) 评级不过线。

背景地雷 (10-28 撞名教训 + 先例):
  1. 今晨裸日期组 20261215 (gid=2341, 今晨主链建, 暂空) 严禁触碰
  2. 昨日组 20261214 (gid=2336, 今晨主链建含 12-15 全池 10 只) / 20261214ZZ (gid=2316 大豪科技)
     / 20261214PP (gid=2331 双环传动) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261215ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261214 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261215) 所有存活 gid, 记下占用集合
  2. create_group("20261215ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 600150)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261215ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261215ZZ"
DATE8 = "20261215"
TOP1 = "600150"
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
    center = max(gids) if gids else 2341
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
        "note": (f"2026-12-15 早盘深度分析 Top1 中国船舶600150 (深度评分94.2买入, 技术53/55 "
                 f"均线多头RSI62健康 pos20 94%突破区 + 基本面26/30 三驾马车全池最强 "
                 f"营收+22.1%/归母+129.7%/扣非+209% Q3单季+68.1% + 估值15/15 PE17.97 PB1.80 "
                 f"双合理, 全球造船龙头 新造船周期量价齐升 高端船型订单排至2028+, 池10只铁律合格"
                 f"6只居首: 电投能源90.5买入(煤电铝一体 PE10.84全池最低 扣非+59.2% 但煤炭板块"
                 f"42.9%偏负)/以岭药业76.8买入(干净+9.5%稳健)/旭升集团73.0(汽车零部件76% 38/50 "
                 f"但Q3单季-22.5%)/云天化69.8(PE12低但Q3-62.2%恶化)/龙版传媒69.4(归母-9.8%增长靠"
                 f"非经常损益), 未达标4只 同仁堂63.6中性(双降-26.5% Q3-39.9%)/通威股份51.2(累计"
                 f"亏损-67.59亿硬约束 ROE-22%)/峨眉山Ａ48.2(换手31.88%爆量炒作 双降)/电科网安"
                 f"34.4减持(累计亏损-2.13亿硬约束 PE373失真 换手16.66%), 12-14回暖分化日+3.10%"
                 f"全胜出腿(四均-0.038%/上证+0.10%/大盘均+0.29%), 守卫放行情绪63回暖仓位70%; "
                 f"板块船舶制造100%(3/3)强正, 目标38.71 软止损35.76; "
                 f"裸日期组20261215(gid={morning_gid}, 暂空)与20261214组(gid=2336, 含全池10只)"
                 f"未受影响; "
                 f"autopilot ca411dd3 run 01a2771b"),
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