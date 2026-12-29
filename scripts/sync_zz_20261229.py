#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步 12/29 深度分析推荐股 → 东方财富组合 20261229ZZ (周二·交易日盘前链路)
先例: 12-18/12-21 早盘 ZZ 组 交易日建组先例; 组合名 YYYYMMDD+ZZ 纯数字字母
- Top 1: 603730 岱美股份 (深度评分 79.6 买入, 12-21 +4.45% 全胜出腿: 四均 +0.315/上证 +0.12/大盘均
  +0.55 + 正盈利; 技术面 48/55 均线多头 + 基本 20/30 归母 +39.55% + 估值 12/15, 汽车零部件板块
  75.0% (42/56) 全库样本最厚强正) — ⚠️ 归母/扣非背离 gap +56.30pp 定性层已明示 (扣非 -16.76%
  主业收缩, 非经常损益驱动归母高增; 引擎 OCF 缺失未自动触发, 规则一致)
- 本日 = 12-21 收盘新池首评 (周二盘前, 周一普涨日, 池 9 只全部红盘 +4.45%~+4.97%)
- T+0 验证窗 = 今日 12-22 实盘 (09:30 开盘后以实时价验证「12-21 已胜出者今日继续胜出+正盈利」)
- 守卫: 12-21 收盘 情绪 68 回暖 (快照口径 = live 口径一致, is_ice_point=False) → 放行
- 防御: 服务端预扫当日占用 gid / 裸日期组 20261229 (今晨主链建, 缓存 gid=2531, 服务端
  08:03 SOP-B 已回写 7 只) 与 20261228PP (gid=2521) + 20261228 (gid=2526) 严禁触碰 /
  groups.json 只新增 ZZ key / 交易日建组先例: 12-18/12-21/12-22 早盘 ZZ 组
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = '20261229ZZ'
DATE8 = '20261229'
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261229.json")

with open(OUT_JSON) as f:
    out = json.load(f)
rec = out.get("recommend")
if not rec:
    raise SystemExit("deep_analysis_20261229.json 无 recommend (0 推荐) → 不建组, 中止")
TOP1 = rec["code"]
print(f"Top1 (from deep_analysis_20261229.json): {TOP1} {rec['name']} 深度 {rec['total']} {rec['rating']}")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        pass
    center = max(gids) if gids else 2476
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

    # 6. 更新 groups.json (只新增 ZZ key, 碰都不碰裸日期 key 与前日组)
    prev_zz = {'20261228PP': history.get('20261228PP'), '20261228': history.get('20261228')}
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2026-12-29 周二盘前深度分析 Top1 中稀有色600259 (深度评分80.9买入, 12-28收盘新池"
                 f"首评, 12-28 +1.97% 全胜出腿: 四均-0.5125%/上证-0.11%/大盘均-0.07% + 正盈利; "
                 f"技术45/55 RSI56健康 + 基本24/30 归母+489.24% 扣非+360.06% ROE17.4% 优秀 + "
                 f"估值12/15 PE25.27/PB4.39, 稀土板块 100.0% (3/3) 全库强正; 池7只铁律合格5只: "
                 f"振江80.2买入(估值15/15满分 营收+53.7% 高杠杆72.9%)/中海油服74.6增持(估值满分 "
                 f"蓝筹平稳)/中航高科74.0增持(Q3单季转正 技术满分)/丰元70.5增持(PE71+负债76.2%), "
                 f"未达标2只: 华翔55.7(RSI79超买+归母-17.6%)/长江材料51.8(归母-34.35%), "
                 f"守卫放行 情绪40分歧 仓位20%; "
                 f"⚠️营收-20.5%+Q3单季营收-39.7% 量减价升, 归母+489%系低基数爆发, gap+129.2pp, "
                 f"目标60.97 软止损54.77; "
                 f"裸日期组20261229(gid=2531 今晨主链)与20261228PP(2521)/20261228(2526)未受影响; "
                 f"T+0验证窗=今日12-29实盘(09:30开盘后实时价判决); "
                 f"autopilot ca411dd3 run {out.get('run_id')}"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    assert (recheck.get(DATE8) or {}).get("gid") == morning_gid, "裸日期 key 被改动!"
    assert (recheck.get('20261228PP') or {}).get("gid") == prev_zz['20261228PP'].get("gid") and \
        (recheck.get('20261228') or {}).get("gid") == prev_zz['20261228'].get("gid"), "昨日组被改动!"
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"裸日期 key 未动 (gid={(recheck.get(DATE8) or {}).get('gid')}); "
          f"20261228PP/20261228 未动")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
