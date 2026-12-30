#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步 12/30 深度分析推荐股 → 东方财富组合 20261230ZZ (周三·交易日盘前链路)
先例: 12-18/12-21/12-22/12-29 早盘 ZZ 组 交易日建组先例; 组合名 YYYYMMDD+ZZ 纯数字字母
- Top 1: 603997 继峰股份 (深度评分 78.7 买入, 12-29 收盘全池复评: +4.61% 全胜出腿:
  四均 +0.32/上证 +0.25/大盘均 +0.30 + 正盈利; 基本面 26/30 (营收+20.51% 归母+97.76% 扣非+66.37%
  Q3单季+35.27%) + 估值 15/15 全池满分 PE21.08/PB2.63, 汽车零部件板块 71.7% (43/60) 全库样本最厚强正)
  — ⚠️ 负债率 76.77% 全池最高 (Grammer 并表) + gap +31.4pp 归母/扣非背离 (OCF 缺失未自动触发,
  定性层已明示, 规则一致)
- 本日 = 12-29 收盘全池复评 (周三盘前, 池 10 只全部 +2.96%~+4.61% 红盘)
- T+0 验证窗 = 今日 12-30 实盘 (09:30 开盘后以实时价验证「12-29 已胜出者今日继续胜出+正盈利」)
- 守卫: 12-29 收盘 情绪 63 回暖 (快照口径 = live 口径一致, is_ice_point=False) → 放行
- 防御: 服务端预扫当日占用 gid / 裸日期组 20261230 (今晨主链建, 缓存 gid=2556) 与
  20261229ZZ (gid=2536) + 20261229PP (2546) + 20261229 (2551) 严禁触碰 /
  groups.json 只新增 ZZ key / 交易日建组先例: 12-18/12-21/12-22/12-29 早盘 ZZ 组
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = '20261230ZZ'
DATE8 = '20261230'
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261230.json")

with open(OUT_JSON) as f:
    out = json.load(f)
rec = out.get("recommend")
if not rec:
    raise SystemExit("deep_analysis_20261230.json 无 recommend (0 推荐) → 不建组, 中止")
TOP1 = rec["code"]
print(f"Top1 (from deep_analysis_20261230.json): {TOP1} {rec['name']} 深度 {rec['total']} {rec['rating']}")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        pass
    center = max(gids) if gids else 2556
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
    prev_zz = {'20261229ZZ': history.get('20261229ZZ'), '20261230': history.get('20261230')}
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2026-12-30 周三盘前深度分析 Top1 继峰股份603997 (深度评分78.7买入, 12-29收盘"
                 f"全池复评, 12-29 +4.61% 全胜出腿: 四均+0.32%/上证+0.25%/大盘均+0.30% + 正盈利; "
                 f"技术36/55 RSI69偏热量比0.57 + 基本26/30 营收+20.51% 归母+97.76% 扣非+66.37% "
                 f"Q3单季+35.27% + 估值15/15全池满分 PE21.08/PB2.63, 汽车零部件板块 71.7% (43/60) "
                 f"全库样本最厚强正; 池10只铁律合格2只: 东方通信68.0增持(技术55/55全池唯一满分 但"
                 f"归母-28.13%扣非-48.29%Q3转亏)/杭叉63.7(RSI85全池最超买), 其余8只≤55未达标; "
                 f"守卫放行 情绪63回暖 仓位70%; "
                 f"⚠️负债率76.77%全池最高(Grammer并表), gap+31.4pp归母/扣非背离, 目标12.42 "
                 f"软止损11.23; "
                 f"裸日期组20261230(gid=2556 今晨主链)与20261229ZZ(2536)/20261229PP(2546)/"
                 f"20261229(2551)未受影响; "
                 f"T+0验证窗=今日12-30实盘(09:30开盘后实时价判决); "
                 f"autopilot ca411dd3 run {out.get('run_id')}"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    assert (recheck.get(DATE8) or {}).get("gid") == morning_gid, "裸日期 key 被改动!"
    assert (recheck.get('20261229ZZ') or {}).get("gid") == prev_zz['20261229ZZ'].get("gid") and \
        (recheck.get('20261229PP') or {}).get("gid") == (history.get('20261229PP') or {}).get("gid"), \
        "昨日组被改动!"
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"裸日期 key 未动 (gid={(recheck.get(DATE8) or {}).get('gid')}); "
          f"20261229ZZ/20261229PP 未动")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
