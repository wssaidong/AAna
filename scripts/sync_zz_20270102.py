#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步 01/02 周六复验推荐股 → 东方财富组合 20270102ZZ (周六·非交易日·周末第 1 日复验)
先例: 12-19/12-20 周末复验维持结论建当日 ZZ 组 (表达「已胜出者持有至下一交易日」意图);
      组合名 YYYYMMDD+ZZ 纯数字字母
- Top 1: 600483 福能股份 (深度评分 77.0 买入, 12-31 收盘冻结池第二次独立复验: 复验漂移全 0.0,
  与 01-01 晨链逐股一致; 技术 55/55 满分 + 估值 15/15 全池唯一满分 PE 12.47/PB 1.19 全池最低
  + 前三季营收 102.25亿 +1.89% 归母 16.91亿 池内唯一大额正盈利 gap -0.68pp 干净 + ROE 6.04%
  + 火电板块 66.7% (2/3) 中正; ⚠️ 归母 -14.99% 利润双降 + 火电键样本薄 + pos20 84% 突破区)
- 本日 = 12-31 收盘冻结池第二次独立复验 (周六无新行情, 无当日报告; 铁律合格 2 只同 01-01)
- T+0 验证窗 = 下一交易日 2027-01-04 (周一) 实盘 — 元旦休市 01-01~01-03
  (20270101ZZ gid=2616 与 20270102ZZ 同窗同标的, 双腿同判)
- 守卫: 12-31 收盘 情绪 70 回暖 (快照口径 = live 源读 12-31 冻结数据互证一致, is_ice_point=False) → 放行
- 防御: 服务端预扫当日占用 gid (updatetime[:8]==20270102, 周六预期 0 组) /
  裸日期组 20270102 不存在 / 20270101ZZ (2616) + 20270101 (2611) + 20270101PP (2621)
  + 20261231ZZ (2586) + 20261231PP (2601) + 20261231 (2606) 严禁触碰 /
  groups.json 只新增 ZZ key
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = '20270102ZZ'
DATE8 = '20270102'
GROUPS_FILE = os.path.expanduser(
    "~/.hermes/skills/a-stock/eastmoney-portfolio-api/groups.json")
OUT_JSON = os.path.expanduser("~/code/AAna/data/deep_analysis_20270102.json")

with open(OUT_JSON) as f:
    _d = json.load(f)
top1 = _d.get("recommend")
consistent = _d.get("reverify", {}).get("consistent")
RUN_ID_NOTE = _d.get("run_id", "")
if not top1:
    raise SystemExit("deep_analysis_20270102.json 无 recommend (0 推荐) → 不建组, 中止")
if not consistent:
    raise SystemExit("复验一致性 inconsistent → 不建组, 中止 (先人工核查漂移)")
TOP1 = top1["code"]
print(f"Top1: {TOP1} {top1['name']} 深度 {top1['total']} {top1['rating']} (复验维持, 漂移全 ≤2.0)")


def scan_today_groups():
    """并发扫 gid 区间, 找出 updatetime 前 8 位 == DATE8 的所有存活组。"""
    gids = []
    try:
        with open(GROUPS_FILE) as f:
            hist = json.load(f)
        gids = [int(v['gid']) for v in hist.values() if v.get('gid')]
    except Exception:
        gids = []
    center = max(gids) if gids else 2616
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
    bare = history.get(DATE8)
    assert not bare, f"裸日期组 {DATE8} 已存在于缓存?! 中止"
    print(f"groups.json 裸日期 key {DATE8}: 不存在 (周六无主链建组, 预期) ✓")

    # 1. 服务端预扫当日存活组 (周六预期 0 组; 若有则防撞名)
    found, rng = scan_today_groups()
    print(f"服务端当日 (updatetime[:8]=={DATE8}) 存活组: {len(found)} 个, 扫描区间 {rng}")
    for g, (ut, codes) in sorted(found.items()):
        print(f"  gid={g} updatetime={ut} 含 {len(codes)} 只 {codes}")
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
            # -131: 组名已存在 → 按内容定位: 内容恰好 == [TOP1]
            cands = [g for g, (ut, cs) in found.items() if cs == [TOP1]]
            print(f"create_group 返回空 (组名已存在), 按内容定位候选: {cands}")
            if len(cands) == 1:
                gid = cands[0]
                located_existing = True
                print(f"命中唯一候选 gid={gid} (服务端内容 == [{TOP1}])")
            else:
                raise SystemExit(f"create_group 失败且无法唯一定位 ZZ 组 (候选={cands}), 中止不写缓存")
        else:
            print(f"create_group({GROUP_NAME}) -> gid={gid}")

    # 3. 防御: 新建 gid 不得等于任何已存在的当日组
    if gid in occupied_gids and not located_existing:
        raise SystemExit(f"gid={gid} 与服务端已存在的当日组冲突, 中止不写缓存")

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

    # 6. 更新 groups.json (只新增 ZZ key, 前日组与裸日期 key 碰都不碰)
    protect = ['20270101ZZ', '20270101PP', '20270101', '20261231ZZ', '20261231PP',
               '20261231', '20261230ZZ']
    prev = {k: history.get(k) for k in protect}
    shutil.copy2(GROUPS_FILE, GROUPS_FILE + '.bak')
    history[GROUP_NAME] = {
        "gid": gid,
        "date": DATE8,
        "stocks": codes,
        "type": "morning_deep_analysis_top1",
        "note": (f"2027-01-02 周六盘前深度分析 Top1 福能股份600483 (深度评分77.0买入, "
                 f"12-31收盘冻结池第二次独立复验先例12-19/12-20, 复验漂移全0.0与01-01晨链逐股一致, "
                 f"12-31 +4.10% 全胜出腿: 四均+1.395%/上证+0.76%/大盘均+1.19% + 正盈利; "
                 f"技术55/55满分 + 估值15/15全池唯一满分 PE12.47/PB1.19全池最低 + 前三季营收"
                 f"102.25亿+1.89% 归母16.91亿池内唯一大额正盈利 gap-0.68pp干净 + ROE6.04% + "
                 f"火电板块66.7%(2/3)中正; 铁律合格2只: 福能77.0买入/东方通信68.0增持"
                 f"(通信传输设备71.4% 5/7最强板块腿 但gap+20.15pp背离+PE63.4); 其余7只未达标 "
                 f"(5/9累计亏损硬约束); 守卫放行 情绪70回暖 仓位70%; "
                 f"⚠️归母-14.99%利润双降+火电键样本薄+pos20 84%突破区, "
                 f"目标12.53 软止损11.57; "
                 f"裸日期组20270102不存在(周六无主链); 20270101ZZ(2616)/20270101(2611)/"
                 f"20270101PP(2621)/20261231ZZ(2586)/20261231PP(2601)/20261231(2606)未受影响; "
                 f"元旦休市01-01~01-03, T+0验证窗=下一交易日2027-01-04(周一)实盘"
                 f"(09:30后实时价判决, 与20270101ZZ同窗同标的); "
                 f"autopilot ca411dd3 run {RUN_ID_NOTE}"),
    }
    with open(GROUPS_FILE, 'w') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(GROUPS_FILE) as f:
        recheck = json.load(f)
    assert recheck[GROUP_NAME]["gid"] == gid
    assert recheck[GROUP_NAME]["stocks"] == codes
    for k in protect:
        assert (recheck.get(k) or {}).get("gid") == (prev.get(k) or {}).get("gid"), \
            f"{k} 被改动!"
    assert DATE8 not in recheck, "裸日期 key 被创建!"
    print(f"groups.json: {GROUP_NAME} -> gid={gid} 写入+校验 OK; "
          f"前日组 {', '.join(protect)} 未动; 裸日期 key {DATE8} 未创建")
    print(f"DONE: {GROUP_NAME} gid={gid} 含 {codes}")


if __name__ == "__main__":
    main()
