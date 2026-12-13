"""SFW-TCM CLI 入口"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json as _json
from sfw_tcm import diagnose, SYNDROME_DIMS
from sfw_tcm.engine import HERBS, FORMULAS, CONTRA_INCOMPAT

HELP = """
SFW-TCM 中医认知引擎 v1.0.0

用法:
  python -m sfw_tcm diagnose <症状词,逗号分隔>   辨证
  python -m sfw_tcm herbs                         列出药材
  python -m sfw_tcm formulas                      列出方剂
  python -m sfw_tcm verify                        真实验证
  python -m sfw_tcm demo                          演示

示例:
  python -m sfw_tcm diagnose 恶寒,发热,无汗,脉浮紧
  python -m sfw_tcm diagnose 口渴,面红,舌红,脉数
  python -m sfw_tcm diagnose 乏力,自汗,气短,脉细

⚠️ 辨证辅助决策支持, 不替代执业医师
"""

def cmd_diagnose(symptoms_str: str):
    symptoms = {s.strip(): 1 for s in symptoms_str.split(",") if s.strip()}
    patient = {"symptoms": symptoms, "age": 40, "gender": "男",
               "pregnancy": False, "western_drugs": []}
    r = diagnose(patient)

    print("\n🏥 辨证辅助报告")
    print("=" * 56)
    print(f"输入症状: {', '.join(symptoms.keys())}")

    print("\n【证候】")
    for dim, val in r["syndrome_vector"].items():
        if val != 0:
            print(f"  {dim}: {'+' if val>0 else ''}{val}")

    print("\n【推荐方剂】")
    for f in r["formula"][:3]:
        print(f"  {f['name']} ({f['source']})")
        print(f"    证: {f['syndrome']}")
        print(f"    方: {f['composition']}")
        print(f"    义: {f['actions']}")

    print("\n【候选药】")
    for h in r["candidate_herbs"][:6]:
        print(f"  {h['name']:6s} {h['class']}/{h['nature']}  建议 {h['dose']}")
        print(f"           {','.join(h['actions'])}")

    print("\n【君臣佐使】")
    for role, hs in r["roles"].items():
        if hs: print(f"  {role}: {', '.join(hs)}")

    if r["incompatibility"]:
        print("\n🚫 【配伍禁忌】")
        for v in r["incompatibility"]:
            print(f"  {v}")

    if r["herb_drug_interaction"]:
        print("\n⚡ 【中西药相互作用】")
        for w in r["herb_drug_interaction"]:
            print(f"  {w}")

    if r["safety_warnings"]:
        print("\n⚠️  【安全警告】")
        for w in r["safety_warnings"][:5]:
            print(f"  {w}")

    print(f"\n🔒 {r['disclaimer']}")
    print("=" * 56)


def cmd_herbs():
    from collections import Counter
    cls = Counter(h["class"] for h in HERBS)
    print(f"\n中药库: {len(HERBS)} 味\n")
    for c, n in cls.most_common():
        print(f"  {c:8s} {n:3d} 味")
    print("\n有毒:", ", ".join(h["name"] for h in HERBS if h["toxic"]))
    print("孕妇忌:", ", ".join(h["name"] for h in HERBS if h["pregnancy"]=="忌"))


def cmd_formulas():
    print(f"\n经典方剂: {len(FORMULAS)} 首\n")
    for f in FORMULAS:
        print(f"  {f['name']:10s} {f['syndrome']}")
        print(f"    {f['composition']}")
        print(f"    {f['actions']}  — {f['source']}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(HELP)
        return

    cmd = sys.argv[1]
    if cmd == "diagnose":
        if len(sys.argv) < 3:
            print("用法: python -m sfw_tcm diagnose 恶寒,发热,无汗")
            return
        cmd_diagnose(sys.argv[2])
    elif cmd == "herbs":
        cmd_herbs()
    elif cmd == "formulas":
        cmd_formulas()
    elif cmd == "verify":
        import subprocess
        subprocess.run([sys.executable, "verify_sfw_tcm.py"])
    elif cmd == "demo":
        import subprocess
        subprocess.run([sys.executable, "examples/tcm_demo.py"])
    else:
        print(f"未知命令: {cmd}\n{HELP}")


if __name__ == "__main__":
    main()
