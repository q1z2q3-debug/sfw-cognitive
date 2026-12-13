"""SFW-TCM 演示3: 快速辨证 CLI (真实可用)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfw_tcm import diagnose, SYNDROME_DIMS
import json as _json


# 内置医案 (教材级)
CASES = {
    "风寒感冒": {"恶寒":1,"发热":1,"无汗":1,"头痛":1,"身痛":1,"脉浮紧":1,"苔薄白":1},
    "风热感冒": {"发热":1,"口渴":1,"咽喉红肿":1,"脉数":1,"咳嗽":1,"舌红":1,"微恶风":1},
    "脾胃虚寒": {"畏寒":1,"肢冷":1,"腹痛":1,"腹泻":1,"乏力":1,"纳差":1,"大便溏":1,"脉细":1},
    "气虚乏力": {"乏力":1,"气短":1,"自汗":1,"懒言":1,"面色萎黄":1,"食少":1,"脉细":1},
    "血虚":     {"面色无华":1,"头晕":1,"心悸":1,"唇甲色淡":1,"月经量少":1,"脉细":1,"健忘":1},
    "阴虚":     {"腰膝酸软":1,"盗汗":1,"口干":1,"五心烦热":1,"舌红少苔":1,"脉细数":1},
    "湿困":     {"苔腻":1,"身重":1,"头重如裹":1,"胸闷":1,"纳呆":1,"便溏":1,"脉濡":1},
    "血瘀":     {"刺痛":1,"痛有定处":1,"舌紫暗":1,"脉涩":1,"经血有块":1,"皮下瘀斑":1},
    "食积":     {"腹胀":1,"嗳腐吞酸":1,"不思饮食":1,"大便酸臭":1,"苔厚腻":1,"脉滑":1},
    "痰热":     {"咳嗽":1,"痰黄稠":1,"胸闷":1,"发热":1,"口渴":1,"舌红":1,"苔黄腻":1,"脉滑数":1},
}


def pretty_print(result, case_name=""):
    print("\n" + "═" * 60)
    if case_name:
        print(f"  🏥 辨证案例: {case_name}")
    print("═" * 60)

    print("\n【一、四诊摘要】")
    for s in result.get("_symptoms", []):
        print(f"   • {s}")

    print("\n【二、辨证结论】")
    for dim, val in result["syndrome_vector"].items():
        if val != 0:
            tag = "▲ 有" if val == 1 else "▼ 反"
            print(f"   {dim:4s} : {tag}")

    print("\n【三、推荐方剂】")
    for f in result["formula"][:3]:
        print(f"   📖 {f['name']} ({f['source']})")
        print(f"      适用: {f['syndrome']}")
        print(f"      方义: {f['actions']}")
        print(f"      组成: {f['composition']}")

    print("\n【四、候选中药】")
    for h in result["candidate_herbs"][:6]:
        print(f"   {h['name']:6s} [{h['class']}/{h['nature']}{h['flavor']}]")
        print(f"            功效: {','.join(h['actions'])}")
        print(f"            建议: {h['dose']}")

    print("\n【五、君臣佐使】")
    roles_cn = {"君":"君药(主)","臣":"臣药(辅)","佐":"佐药(制/兼治)","使":"使药(调和)"}
    for role, herbs in result["roles"].items():
        if herbs:
            print(f"   {roles_cn[role]:14s}: {', '.join(herbs)}")

    if result["incompatibility"]:
        print("\n🚫 【配伍禁忌 — 已拦截】")
        for v in result["incompatibility"]:
            print(f"   {v}")

    if result["herb_drug_interaction"]:
        print("\n⚡ 【中西药相互作用 — 告警】")
        for w in result["herb_drug_interaction"]:
            print(f"   {w}")

    if result["safety_warnings"]:
        print("\n⚠️  【安全提示】")
        for w in result["safety_warnings"][:5]:
            print(f"   • {w}")

    print(f"\n🔒 {result['disclaimer']}")
    print("═" * 60)


def main():
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd in CASES:
            patient = {"symptoms": CASES[cmd], "age":40,"gender":"男",
                       "pregnancy":False,"western_drugs":[]}
            r = diagnose(patient)
            r["_symptoms"] = list(CASES[cmd].keys())
            pretty_print(r, cmd)
            return
        elif cmd == "list":
            print("内置医案:")
            for name, symptoms in CASES.items():
                print(f"  • {name} ({len(symptoms)} 症)")
            print("\n用法: python tcm_quick_diagnose.py <医案名>")
            return

    print("SFW-TCM 快速辨证")
    print("用法:")
    print("  python tcm_quick_diagnose.py list           # 列出医案")
    print("  python tcm_quick_diagnose.py 风寒感冒        # 辨证")
    print("  python tcm_quick_diagnose.py 脾胃虚寒")
    print("\n内置医案: " + ", ".join(CASES.keys()))
    print("\n⚠️  辨证辅助, 须执业中医师复核")


if __name__ == "__main__":
    main()
