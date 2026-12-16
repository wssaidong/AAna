#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-16 早盘: 建组 20261216ZZ 只含深度 Top1 (600428 中远海特, 89.6 买入)。

铁律裁定 (deep_analysis_20261216): 基准 12-15 收盘 中远海特 +1.68% 胜四均 +0.287%/上证 -0.14%/
大盘均 +0.04% + 正盈利 + 深度 89.6 买入 (技术 48/55 均线多头 RSI73 pos20 90% 60日+7%健康 +
基本面 26/30 三驾马车全池最强 营收+36.3%/归母+96.9%/扣非+91.4% Q3单季+147.1%加速 + 估值 15/15
PE 10.86 全池最低 PB 1.84 双合理) + 未破止损 11.78 + 守卫放行 (情绪 48 分歧 仓位 50%) → 全池 Top1;
以岭药业 76.8 / 苏美达 74.4 / 杭叉集团 69.5 / 生物股份 67.7 达标但分数次之;
华翔股份 59.7 (RSI 92 全池最高超买 + 双降 Q3单季-36.9%) / 金辰股份 56.5 (扣非 -42.7% 背离
Q3单季 -66.4%) / 拓邦股份 56.0 (归母 -52.9% 利润腰斩 PE 88) / 明新旭腾 49.3 (累计亏损硬约束
ROE -3.8%) / 科森科技 49.3 (扣非累计 -2.58亿硬约束 + 估值失真 PB 8.26) 评级不过线。

背景地雷 (12-15 先例 + 今晨现状):
  1. 今晨裸日期组 20261216 (gid=2366, 今晨主链建, 暂空) 严禁触碰
  2. 昨日组 20261215 (gid=2361, 主链建含 12-16 全池 10 只) / 20261215ZZ (gid=2346 中国船舶)
     / 20261215PP (gid=2356) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261216ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261215 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261216) 所有存活 gid, 记下占用集合
  2. create_group("20261216ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [TOP1])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 600428)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261216ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261216ZZ"
DATE8 = "20261216"
TOP1 = "600428"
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
    center = max(gids) if gids else 2366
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
        "note": (f"2026-12-16 早盘深度分析 Top1 中远海特600428 (深度评分89.6买入, 技术48/55 "
                 f"均线多头RSI73 pos20 90% 60日+7%健康 + 基本面26/30 三驾马车全池最强 "
                 f"营收+36.3%/归母+96.9%/扣非+91.4% Q3单季+147.1%加速 + 估值15/15 PE10.86"
                 f"全池最低 PB1.84 双合理, 特种船运输龙头 纸浆船/汽车船/风电运输高景气, 池10只"
                 f"铁律合格5只居首: 以岭药业76.8买入(干净+9.5%防守型)/苏美达74.4增持(央企供应链 "
                 f"PE11.48 营收+17.3%)/杭叉集团69.5增持(PE14.21 ROE14.1% 但Q3单季-9.8%)/"
                 f"生物股份67.7增持(扣非+83.8%高增 但PE87.7 ROE4.3%), 未达标5只 华翔股份59.7"
                 f"中性(RSI92全池最高超买+换手8.31%+双降Q3-36.9%)/金辰股份56.5中性(扣非-42.7%"
                 f"背离 Q3单季-66.4%)/拓邦股份56.0中性(归母-52.9%利润腰斩 PE88)/明新旭腾49.3"
                 f"减持(累计亏损硬约束 归母-0.57亿 ROE-3.8%)/科森科技49.3减持(扣非累计-2.58亿"
                 f"硬约束+估值失真修正 PB8.26), 12-15分歧日+1.68%全胜出腿(四均+0.287%/上证-0.14%/"
                 f"大盘均+0.04%)+正盈利, 守卫放行情绪48分歧仓位50%; "
                 f"板块航运50%(1/2)中性薄样本, 邻近船舶制造100%(3/3)造船周期同源共振+物流62.5%(5/8), "
                 f"目标12.75 软止损11.78; "
                 f"裸日期组20261216(gid={morning_gid}, 暂空)与20261215组(gid=2361, 含全池10只)"
                 f"未受影响; "
                 f"autopilot ca411dd3 run 01a27c42"),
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
