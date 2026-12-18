#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东财同步 2026-12-18 早盘: 建组 20261218ZZ 只含深度 Top1 (000526 学大教育, 75.7 买入)。

铁律裁定 (deep_analysis_20261218): 基准 12-17 收盘 学大教育 +1.79% 胜四均 -0.015%/上证 -0.17%/
大盘均 +0.03% + 正盈利 + 深度 75.7 买入 (技术 36/55 + 基本面 27/30 ROE 26.64% 全池最高 归母
+38.7% 扣非 +53.0% 三驾马车同向干净 gap -14.3pp 有利方向 + 估值 12/15 PE 14.79 合理)
+ 未破止损 33.57 + 守卫放行 (情绪 58 回暖 仓位 50%) → 全池 Top1;
三夫户外 73.8 / 同为股份 73.6 / 星宇股份 69.8 / 悍高集团 67.4 / 钱江摩托 66.4 达标但分数次之;
南方精工 56.5 (累计亏损硬约束+估值失真双触发) / 西部材料 53.9 (PE 171 全池最高 ROE 1.08% 全池
最低) / 纵横通信 53.9 (TTM 亏损 Q3 营收 -39.0% 崩塌) / 华新精科 44.7 (换手 27.16% 全池最高 +
RSI 82 超买 + pos20 95% + 60日 +33% 四重过热) 评级不过线。
"""
import sys, os, json, shutil
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/Users/cai/code/AAna/scripts')
import eastmoney_portfolio as ep

GROUP_NAME = "20261218ZZ"
DATE8 = "20261218"
TOP1 = "000526"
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
        "note": (f"2026-12-18 早盘深度分析 Top1 学大教育000526 (深度评分75.7买入, 技术36/55 RSI79超买"
                 f"pos20 94% + 基本面27/30 ROE26.64%全池最高 归母+38.7% 扣非+53.0% 三驾马车同向"
                 f"干净gap-14.3pp有利方向 + 估值12/15 PE14.79合理, 个性化教育龙头 高中一对一/全日制"
                 f"+艺考+职教并购+AI教育概念, 池10只铁律合格6只居首: 三夫户外73.8增持(三驾马车"
                 f"+31.4%/+176.4%/+156.1%高增但技术面35全池最低)/同为股份73.6增持(营收+23.3% "
                 f"Q3单季+36.5%加速改善)/星宇股份69.8增持(PE13.43低估值但双降Q3归母-39.6%)/"
                 f"悍高集团67.4增持(ROE15.85%优秀 家具板块83.3%强正 但RSI93全池最高超买)/"
                 f"钱江摩托66.4增持(PE7.2/PB1.11全池双最低 但前三季归母-53.7%腰斩), 未达标4只 "
                 f"南方精工56.5(累计亏损硬约束 归母-0.35亿转亏 Q3-0.95亿)/西部材料53.9(PE171全池"
                 f"最高 ROE1.08%全池最低)/纵横通信53.9(TTM亏损 Q3营收-39.0%崩塌)/华新精科44.7"
                 f"(换手27.16%全池最高 RSI82超买 60日+33%四重过热), 12-17沪弱深强分化日+1.79%"
                 f"全胜出腿(四均-0.015%/上证-0.17%/大盘均+0.03%)+正盈利, 守卫放行情绪58回暖"
                 f"仓位50%; 板块移动互联网服务55.6%(5/9)中性偏正, 邻近互联网信息服务100%(1/1)/"
                 f"传媒100%(2/2), 目标36.34 软止损33.57; "
                 f"⚠️Q3单季归母+1297%系低基数失真(0.01→0.20亿) 负债率73.12%系教育预收款模式 "
                 f"量比0.55全池最缩量RSI79超买 宜低吸勿追高; "
                 f"裸日期组20261218(gid=2421 缓存暂空)与20261217ZZ(gid=2401 陕西煤业)/20261216ZZ"
                 f"(gid=2371 中远海特)未受影响; "
                 f"autopilot ca411dd3 run 01a2868e"),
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
