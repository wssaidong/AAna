#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-17 早盘: 建组 20261217ZZ 只含深度 Top1 (601225 陕西煤业, 87.0 买入)。

铁律裁定 (deep_analysis_20261217): 基准 12-16 收盘 陕西煤业 +1.15% 胜四均 +0.365%/上证 -0.15%/
大盘均 +0.39% + 正盈利 + 深度 87.0 买入 (技术 44/55 + 基本面 27/30 三驾马车 +4.0%/+34.2%/+35.0%
同向干净 Q3单季扣非+35.2%加速 ROE 15.9% 全池唯一优秀 + 估值 15/15 PE 13.31/PB 2.63 双合理)
+ 未破止损 28.11 + 守卫放行 (情绪 53 分歧 仓位 50%) → 全池 Top1;
华友钴业 79.8 (Q3单季归母 -46.6% 恶化) / 中煤能源 74.6 (Q3单季利润微降) / 鹿山新材 68.0
(归母+430%低基数失真 TTM仍亏PE负) 达标但分数次之;
扬州金泉 63.4 / 亿嘉和 55.3 (累计亏损硬约束 归母-2.17亿 营收-62.9%) / 东睦股份 49.9 (双降
Q3单季-49.4% RSI83超买) / 百傲化学 43.5 (Q3转亏 估值失真 PB5.89) / 天创股份 37.7 (Q3仍亏
PB7.88全池最高) / 电科网安 28.1 (累计亏损硬约束 归母-2.13亿 60日+63%透支) 评级不过线。

⚠️ 重复敞口明示: Top1 陕西煤业已在途 (20261210ZZ gid=2271, 12-10 买入基准 29.20, 12-16 收
28.98 浮亏 -0.75%, 未破止损 28.13) — 今日建 20261217ZZ 形成双份敞口, 引擎排名如实执行, 风险
已在飞书/报告中大字标注。

背景地雷 (12-16 先例 + 今晨现状):
  1. 今晨裸日期组 20261217 (今晨主链建, 暂空) 严禁触碰
  2. 昨日组 20261216 (gid=2366) / 20261216ZZ (gid=2371 中远海特) — 不动
  3. find_group_gid() 只比日期前缀, 对 `20261217ZZ` 会误命中裸日期组 → 不可作为唯一依据

防御 (沿用 sync_zz_20261216 口径):
  1. 服务端并发预扫当日 (updatetime[:8]==20261217) 所有存活 gid, 记下占用集合
  2. create_group("20261217ZZ") 拿干净 gid; 若返回空 (-131 组名已存在) → 按内容定位 (恰 == [601225])
  3. 新建 gid 落在占用集或 == 裸日期 gid → 中止
  4. add_stocks 只加唯一 1 只 (深度 Top1 = 601225)
  5. gstkinfos 服务端验证: 恰好 1 只且代码 == TOP1
  6. groups.json 只新增 `20261217ZZ` key; 备份 + 写后校验 + 裸日期 key 不动断言
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261217ZZ"
DATE8 = "20261217"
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
    center = max(gids) if gids else 2371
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
        "note": (f"2026-12-17 早盘深度分析 Top1 陕西煤业601225 (深度评分87.0买入, 技术44/55 "
                 f"+ 基本面27/30 三驾马车+4.0%/+34.2%/+35.0%同向干净 Q3单季扣非+35.2%加速 "
                 f"ROE15.9%全池唯一优秀 + 估值15/15 PE13.31/PB2.63双合理, 动力煤龙头 陕北优质"
                 f"低硫煤+智能化开采+高分红, 池10只铁律合格4只居首: 华友钴业79.8买入(营收+37.0%"
                 f"但Q3单季-46.6%恶化)/中煤能源74.6增持(PE10.30全池最低 Q3单季利润微降)/"
                 f"鹿山新材68.0增持(归母+430%低基数失真 TTM仍亏PE负), 未达标6只 扬州金泉63.4/"
                 f"亿嘉和55.3(累计亏损硬约束 归母-2.17亿 营收-62.9%)/东睦股份49.9(双降Q3单季"
                 f"-49.4%)/百傲化学43.5(Q3转亏估值失真)/天创股份37.7(Q3仍亏PB7.88全池最高)/"
                 f"电科网安28.1(累计亏损硬约束 归母-2.13亿 60日+63%透支), 12-16分歧日+1.15%"
                 f"全胜出腿(四均+0.365%/上证-0.15%/大盘均+0.39%)+正盈利, 守卫放行情绪53分歧"
                 f"仓位50%; 板块煤炭开采50%(4/8)中性, 目标30.43 软止损28.11; "
                 f"⚠️与在途20261210ZZ(gid=2271)重复敞口 12-16收28.98浮亏-0.75%未破止损28.13, "
                 f"风险已明示; "
                 f"裸日期组20261217(暂空)与20261216组(gid=2366)/20261216ZZ(gid=2371中远海特)"
                 f"未受影响; "
                 f"autopilot ca411dd3 run 01a28168"),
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
