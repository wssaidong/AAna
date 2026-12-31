#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步 12/31 深度分析推荐股 → 东方财富组合 20261231ZZ (周四·交易日盘前链路)
先例: 12-18/12-21/12-22/12-29/12-30 早盘 ZZ 组 交易日建组先例; 组合名 YYYYMMDD+ZZ 纯数字字母
- Top 1: 601857 中国石油 (深度评分 82.6 买入, 12-30 收盘全池复评: +1.72% 全胜出腿:
  四均 +0.1425/上证 +0.59/大盘均 +0.36 + 正盈利; 三线高增 营收+7.01% 归母+21.87% 扣非+25.24%
  gap -3.37pp 有利方向 + Q3 单季+21.55% + 估值 15/15 全池满分 PE12.86/PB1.46 + ROE 9.54% 良好;
  ⚠️ 石油开采板块胜率库冷启动无样本 + RSI 69 偏热 + pos20 97% 突破区)
- 本日 = 12-30 收盘全池复评 (周四盘前, 池 9 只全部 +1.19%~+1.76% 红盘)
- T+0 验证窗 = 今日 12-31 实盘 (09:30 开盘后以实时价验证「12-30 已胜出者今日继续胜出+正盈利」)
- 守卫: 12-30 收盘 情绪 53 分歧 (快照口径 = live 源读 12-30 冻结数据互证一致, is_ice_point=False) → 放行
- 防御: 服务端预扫当日占用 gid / 裸日期组 20261231 (今晨主链建, 缓存 gid=2581) 与
  20261230ZZ (2561) + 20261230PP (2571) + 20261230 (2576) 严禁触碰 /
  groups.json 只新增 ZZ key / 交易日建组先例: 12-18/12-21/12-22/12-29/12-30 早盘 ZZ 组
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = '20261231ZZ'
DATE8 = '20261231'
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20261231.json")

with open(OUT_JSON) as f:
    _d = json.load(f)
top1 = _d.get("recommend")
RUN_ID_NOTE = _d.get("run_id", "")
if not top1:
    raise SystemExit("deep_analysis_20261231.json 无 recommend (0 推荐) → 不建组, 中止")
TOP1 = top1["code"]
print(f"Top1: {TOP1} {top1['name']} 深度 {top1['total']} {top1['rating']}")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        gids = []
    center = max(gids) if gids else 2581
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
    prev = {k: history.get(k) for k in ('20261230ZZ', '20261230PP', '20261230', DATE8)}
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2026-12-31 周四盘前深度分析 Top1 中国石油601857 (深度评分82.6买入, 12-30收盘"
                 f"全池复评, 12-30 +1.72% 全胜出腿: 四均+0.1425%/上证+0.59%/大盘均+0.36% + 正盈利; "
                 f"技术48/55 RSI69偏热pos20 97% + 基本19/30 营收+7.01% 归母+21.87% 扣非+25.24% "
                 f"gap-3.37pp有利方向 Q3单季+21.55% + 估值15/15全池满分 PE12.86/PB1.46 ROE9.54%; "
                 f"池9只铁律合格6只: 中国海油80.8买入(化工键0%(0/2)薄负sina误标)/顺丰74.6增持"
                 f"(gap-11.9pp有利方向)/招行71.4增持(RSI78超买)/爱柯迪70.0(营收+28.38%但利润双降)/"
                 f"长电67.6(三线负增长); 其余3只未达标: 海量数据54.3(累计亏损-1.07亿扩大41.6% "
                 f"技术满分对冲)/华翔48.1(RSI83全池最超买+60日+76%透支+利润双降)/天融信37.5"
                 f"(累计亏损-4.85亿扩大106%+营收-29%最弱+爆量投机); 守卫放行 情绪53分歧 仓位50%; "
                 f"⚠️石油开采板块胜率库冷启动无样本(邻近煤炭36.4%薄负/化工0%薄负), RSI69偏热+pos20 97%突破区, "
                 f"目标13.67 软止损12.63; "
                 f"裸日期组20261231(gid=2581 今晨主链)与20261230ZZ(2561)/20261230PP(2571)/20261230(2576)"
                 f"未受影响; "
                 f"T+0验证窗=今日12-31实盘(09:30开盘后实时价判决); "
                 f"autopilot ca411dd3 run {RUN_ID_NOTE}"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    assert (recheck.get(DATE8) or {}).get("gid") == morning_gid, "裸日期 key 被改动!"
    assert (recheck.get('20261230ZZ') or {}).get("gid") == prev['20261230ZZ'].get("gid"), \
        "昨日 ZZ 组被改动!"
    assert (recheck.get('20261230PP') or {}).get("gid") == prev['20261230PP'].get("gid")
    assert (recheck.get('20261230') or {}).get("gid") == prev['20261230'].get("gid")
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"裸日期 key 未动 (gid={(recheck.get(DATE8) or {}).get('gid')}); "
          f"20261230ZZ/20261230PP/20261230 未动")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
