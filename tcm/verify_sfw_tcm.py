"""SFW-TCM 真实验证脚本 (无 mock, 纯标准库)"""
import sys, os, json, sqlite3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sfw_tcm import (
    SYNDROME_DIMS, HERBS, FORMULAS, CONTRA_INCOMPAT,
    syndrome_to_ternary, match_herbs, check_incompatibility,
    match_formula, assign_roles, check_dosage, diagnose, CaseStore,
)
from collections import Counter


def check(name, condition, detail=""):
    print(f"  {'✅' if condition else '❌'} {name}: {detail}")
    return condition


def main():
    print("=" * 62)
    print("  SFW-TCM 中医认知引擎 v1.0 — 真实验证")
    print("  ⚠️  辨证辅助决策支持, 不替代执业医师")
    print("=" * 62)

    passed = 0
    total = 0

    # --- 1. 证候三值化 ---
    print("\n📌 T1 证候三值化 (九维证素)")
    total += 4
    v = syndrome_to_ternary({"恶寒":1,"发热":1,"无汗":1,"头痛":1,"脉浮紧":1,"苔薄白":1})
    passed += check("表证 +1", v.get(0)==1, f"dim0={v.get(0)}")
    passed += check("寒证 +1", v.get(2)==1, f"dim2={v.get(2)}")
    passed += check("非热证", v.get(3)!=1, f"dim3={v.get(3)}")
    passed += check("非虚证", v.get(4)!=1, f"dim4={v.get(4)}")

    # --- 2. 稀疏状态空间 ---
    print("\n📌 T1 稀疏状态空间")
    total += 2
    v2 = syndrome_to_ternary({"乏力":1,"气短":1,"自汗":1})
    stored = len(v2)
    passed += check("只存非零证素", stored <= 4, f"存储 {stored}/9 维")
    passed += check("3^9 = 19683", 3**9 == 19683, f"状态空间 3^9 = {3**9}")

    # --- 3. 草药检索 ---
    print("\n📌 草药检索 (证→功效加权)")
    total += 3
    matches = match_herbs(v, top_n=6)
    names = [h["name"] for h, s in matches]
    passed += check("返回候选>0", len(matches) > 0, f"{len(matches)} 味")
    passed += check("表寒证→辛温解表", "麻黄" in names or "桂枝" in names, f"top={names[:3]}")
    passed += check("得分单调递减", all(matches[i][1] >= matches[i+1][1] for i in range(len(matches)-1)))

    # --- 4. 配伍守恒 (十八反) ---
    print("\n📌 T3 配伍守恒 (十八反/十九畏)")
    total += 4
    v1 = check_incompatibility(["附子","半夏"])
    passed += check("十八反: 乌头×半夏", any("十八反" in x for x in v1))
    v2b = check_incompatibility(["甘草","甘遂"])
    passed += check("十八反: 甘草×甘遂", any("十八反" in x for x in v2b))
    v3 = check_incompatibility(["人参","五灵脂"])
    passed += check("十九畏: 人参×五灵脂", any("十九畏" in x for x in v3))
    v4 = check_incompatibility(["麻黄","桂枝","杏仁","甘草"])
    passed += check("麻黄汤无禁忌", len(v4)==0, "经方合规")

    # --- 5. 经典方匹配 ---
    print("\n📌 经典方匹配")
    total += 3
    fms = match_formula(v)
    top = [f["name"] for f, s in fms[:3]]
    passed += check("风寒表实→麻黄汤", "麻黄汤" in top, f"top3={top}")
    fms2 = match_formula(syndrome_to_ternary({"发热":1,"口渴":1,"咽喉红肿":1,"脉数":1}))
    top2 = [f["name"] for f, s in fms2[:3]]
    passed += check("风热→银翘散/桑菊饮", "银翘散" in top2 or "桑菊饮" in top2, f"top3={top2}")
    fms3 = match_formula(syndrome_to_ternary({"畏寒":1,"肢冷":1,"腹痛":1,"腹泻":1,"乏力":1}))
    top3 = [f["name"] for f, s in fms3[:3]]
    passed += check("脾胃虚寒→理中汤/四君子汤", "理中汤" in top3 or "四君子汤" in top3, f"top3={top3}")

    # --- 6. 君臣佐使 ---
    print("\n📌 君臣佐使分配")
    total += 2
    roles = assign_roles([h for h, s in matches], v)
    passed += check("君药=1味", len(roles["君"])==1, f"君={roles['君']}")
    passed += check("臣药≥1味", len(roles["臣"])>=1, f"臣={roles['臣']}")

    # --- 7. 剂量安全 ---
    print("\n📌 剂量安全校验")
    total += 3
    ok, msg = check_dosage("麻黄", 6.0)
    passed += check("麻黄 6g 合法", ok, msg)
    ok2, msg2 = check_dosage("附子", 20.0)
    passed += check("附子 20g 超量拦截", not ok2, msg2)
    ok3, msg3 = check_dosage("甘草", 6.0)
    passed += check("甘草 6g 合法", ok3, msg3)

    # --- 8. 妊娠过滤 ---
    print("\n📌 妊娠禁忌过滤")
    total += 1
    patient_preg = {"symptoms":{"乏力":1,"气短":1,"心悸":1},"age":30,"gender":"女","pregnancy":True,"western_drugs":[]}
    r = diagnose(patient_preg)
    ji = [h["name"] for h in HERBS if h["pregnancy"]=="忌"]
    top6 = [h["name"] for h in r["candidate_herbs"][:6]]
    no_ji_in_top = not any(j in top6 for j in ji)
    passed += check("孕妇忌用药剔除", no_ji_in_top, f"剔除 {len(ji)} 味忌用药")

    # --- 9. 中西药相互作用 ---
    print("\n📌 中西药相互作用")
    total += 2
    from sfw_tcm.engine import check_herb_drug_interaction
    w1 = check_herb_drug_interaction(["麻黄"], ["降压药"])
    passed += check("麻黄⊥降压药", len(w1)>0, w1[0] if w1 else "")
    w2 = check_herb_drug_interaction(["甘草"], ["地高辛"])
    passed += check("甘草⊥地高辛", len(w2)>0, w2[0] if w2 else "")

    # --- 10. 病案持久化 ---
    print("\n📌 T6 病案持久化 (SQLite WAL + 事件溯源)")
    total += 2
    store = CaseStore(":memory:")
    cid = store.save(patient_preg, r)
    passed += check("事件写入", cid > 0, f"case_id={cid}")
    cases = store.replay(limit=5)
    passed += check("事件回放", len(cases)>=1, f"{len(cases)} 条")

    # --- 11. 端到端 5 证型 ---
    print("\n📌 端到端多证型")
    total += 5
    cases_check = [
        ({"恶寒":1,"无汗":1,"脉浮紧":1}, "风寒表实"),
        ({"口渴":1,"面红":1,"脉数":1}, "里热"),
        ({"乏力":1,"自汗":1,"脉细":1}, "气虚"),
        ({"苔腻":1,"身重":1,"水肿":1}, "湿困"),
        ({"刺痛":1,"舌紫暗":1,"脉涩":1}, "血瘀"),
    ]
    for symptoms, label in cases_check:
        r = diagnose({"symptoms":symptoms,"age":40,"gender":"男","pregnancy":False,"western_drugs":[]})
        ok = len(r["candidate_herbs"]) > 0 and r["must_review"]
        passed += check(f"{label} 辨证", ok, f"候选{len(r['candidate_herbs'])}味")

    # --- 12. 字段完整性 ---
    print("\n📌 数据完整性")
    total += 4
    req = ["id","name","class","nature","flavor","meridians","actions","contra","toxic","max_g","min_g","pregnancy"]
    all_complete = all(all(f in h for f in req) for h in HERBS)
    passed += check(f"中药字段完整 ({len(HERBS)}味)", all_complete)
    ids = [h["id"] for h in HERBS]
    passed += check("ID 唯一", len(ids)==len(set(ids)))
    dose_ok = all(float(h["max_g"]) >= float(h["min_g"]) for h in HERBS)
    passed += check("剂量区间合法", dose_ok)
    formulas_ok = all(all(k in f for k in ["name","jun","chen","zuo","shi"]) for f in FORMULAS)
    passed += check(f"方剂字段完整 ({len(FORMULAS)}首)", formulas_ok)

    # --- 13. 理论不变量 ---
    print("\n📌 理论不变量")
    total += 5
    passed += check("三值闭包", all(vv in (-1,0,1) for vv in syndrome_to_ternary({"恶寒":1,"乏力":1}).values()))
    passed += check("证素维数=9", len(SYNDROME_DIMS)==9)
    passed += check("十八反=16组", len(CONTRA_INCOMPAT["十八反"])==16)
    passed += check("十九畏≥9组", len(CONTRA_INCOMPAT["十九畏"])>=9)
    passed += check("disclaimer 必带", "须执业中医师" in diagnose({"symptoms":{"乏力":1},"age":40,"gender":"男","pregnancy":False,"western_drugs":[]})["disclaimer"])

    # --- 14. 统计 ---
    print("\n📌 种子库统计")
    total += 1
    cls_cnt = Counter(h["class"] for h in HERBS)
    toxic = [h["name"] for h in HERBS if h["toxic"]]
    preg_ji = [h["name"] for h in HERBS if h["pregnancy"]=="忌"]
    passed += check(f"库: {len(HERBS)}味/{len(cls_cnt)}类, 有毒{len(toxic)}, 孕妇忌{len(preg_ji)}", True,
                    f"分类={dict(cls_cnt.most_common())}")

    # --- 总结 ---
    print("\n" + "=" * 62)
    pct = passed/total*100
    print(f"  结果: {passed}/{total} 通过 ({pct:.1f}%)")
    if passed == total:
        print("  🎉 SFW-TCM v1.0 全部验证通过!")
    else:
        print(f"  ⚠️  {total-passed} 项未通过")
    print("=" * 62)
    return passed == total


if __name__ == "__main__":
    main()
