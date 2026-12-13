"""SFW-TCM 中医认知引擎演示"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfw_tcm import (
    SYNDROME_DIMS, HERBS, FORMULAS,
    syndrome_to_ternary, match_herbs, check_incompatibility,
    match_formula, assign_roles, check_dosage, diagnose, CaseStore,
)
from sfw_tcm.engine import HERBS as _HERBS_LIST, CONTRA_INCOMPAT

def print_banner(title):
    print("\n" + "=" * 62)
    print(f"  {title}")
    print("=" * 62)

def demo_feng_han_biao_shi():
    """案例1: 风寒表实证"""
    print_banner("案例 1: 风寒表实证")

    patient = {
        "symptoms": {"恶寒":1,"发热":1,"无汗":1,"头痛":1,"身痛":1,
                     "脉浮紧":1,"苔薄白":1,"鼻塞":1,"流清涕":1},
        "age": 35, "gender": "男", "pregnancy": False, "western_drugs": []
    }

    r = diagnose(patient)

    print("\n① 四诊输入:")
    print(f"   {list(patient['symptoms'].keys())}")

    print("\n② 证候三值化 (九维证素):")
    for dim, val in r["syndrome_vector"].items():
        tag = "+1 有" if val == 1 else "-1 反" if val == -1 else " 0 平"
        print(f"   {dim}: {tag}")

    print("\n③ 候选药检索 (证→功效加权):")
    for h in r["candidate_herbs"][:6]:
        print(f"   {h['name']:6s} [{h['class']}/{h['nature']}{h['flavor']}] 得分:{h['score']} 建议:{h['dose']}")
        print(f"            功效: {','.join(h['actions'])}")

    print("\n④ 配伍禁忌检测 (十八反/十九畏):")
    if r["incompatibility"]:
        for v in r["incompatibility"]:
            print(f"   🚫 {v}")
    else:
        print("   ✅ 无禁忌")

    print("\n⑤ 经典方匹配:")
    for f in r["formula"]:
        print(f"   {f['name']} ({f['source']}) — {f['syndrome']}")
        print(f"     组方: {f['composition']}")
        print(f"     方义: {f['actions']}")

    print("\n⑥ 君臣佐使自动分配:")
    for role, herbs_list in r["roles"].items():
        if herbs_list:
            print(f"   {role}: {', '.join(herbs_list)}")

    print("\n⑦ 剂量建议:")
    for h in r["candidate_herbs"][:4]:
        ok, msg = check_dosage(h["name"], float(h["dose"].split("–")[0]), HERBS)
        print(f"   {h['name']}: {h['dose']}  → {msg}")

    print("\n⑧ 安全警告:")
    if r["safety_warnings"]:
        for w in r["safety_warnings"][:5]:
            print(f"   ⚠️  {w}")
    else:
        print("   ✅ 无特殊警告")

    print(f"\n⑨ 病案存储:")
    store = CaseStore(":memory:")
    cid = store.save(patient, r)
    print(f"   case_id = {cid} (SQLite WAL + 事件溯源)")


def demo_pi_wei_xu_han():
    """案例2: 脾胃虚寒证 (含妊娠过滤)"""
    print_banner("案例 2: 脾胃虚寒证 (妊娠患者)")

    patient = {
        "symptoms": {"畏寒":1,"肢冷":1,"腹痛":1,"腹泻":1,"乏力":1,
                     "气短":1,"纳差":1,"喜暖":1,"大便溏":1,"脉细":1},
        "age": 28, "gender": "女", "pregnancy": True, "western_drugs": []
    }

    r = diagnose(patient)

    print("\n① 证候:")
    for dim, val in r["syndrome_vector"].items():
        if val != 0:
            print(f"   {dim}: {'+' if val>0 else ''}{val}")

    print("\n② 推荐方剂:")
    for f in r["formula"]:
        print(f"   {f['name']} — {f['syndrome']}: {f['composition']}")

    print("\n③ 妊娠过滤 (孕妇忌用 → 自动剔除):")
    for h in r["candidate_herbs"][:6]:
        flag = {"可":"✅","慎":"⚠️ 慎用","忌":"🚫 剔除"}[HERBS_dict().get(h["name"],{}).get("pregnancy","可")]
        print(f"   {flag} {h['name']} (妊娠: {_preg_status(h['name'])})")


def _preg_status(name):
    for h in _HERBS_LIST:
        if h["name"] == name:
            return {"可":"可用","慎":"慎用","忌":"忌用"}[h["pregnancy"]]
    return "未知"

def HERBS_dict():
    return {h["name"]: h for h in _HERBS_LIST}


def demo_herb_drug_interaction():
    """案例3: 中西药相互作用"""
    print_banner("案例 3: 中西药相互作用检测")

    patient = {
        "symptoms": {"乏力":1,"自汗":1,"易感冒":1,"气短":1},
        "age": 62, "gender": "男", "pregnancy": False,
        "western_drugs": ["地高辛","降压药","华法林"]
    }

    r = diagnose(patient)
    print("\n① 正在服用的西药:", patient["western_drugs"])
    print("\n② 检测到相互作用:")
    if r["herb_drug_interaction"]:
        for w in r["herb_drug_interaction"]:
            print(f"   ⚡ {w}")
    else:
        print("   ✅ 无已知相互作用")


def demo_full_traversal():
    """案例4: 遍历种子库按功效分类统计"""
    print_banner("案例 4: 种子库遍历统计")

    from collections import Counter
    cls_cnt = Counter(h["class"] for h in HERBS)
    nature_cnt = Counter(h["nature"] for h in HERBS)
    toxic = [h["name"] for h in HERBS if h["toxic"]]
    preg_ji = [h["name"] for h in HERBS if h["pregnancy"] == "忌"]

    print(f"\n① 中药总数: {len(HERBS)} 味")
    print(f"② 功效分类:")
    for cls, n in cls_cnt.most_common():
        print(f"   {cls}: {n} 味")
    print(f"\n③ 四气分布:")
    for nat, n in nature_cnt.most_common():
        print(f"   {nat}: {n} 味")
    print(f"\n④ 有毒药材 ({len(toxic)}): {', '.join(toxic)}")
    print(f"⑤ 孕妇忌用 ({len(preg_ji)}): {', '.join(preg_ji)}")
    print(f"\n⑥ 经典方剂: {len(FORMULAS)} 首 (含君臣佐使标注)")
    print(f"⑦ 配伍禁忌: 十八反 {len(CONTRA_INCOMPAT['十八反'])} 组, 十九畏 {len(CONTRA_INCOMPAT['十九畏'])} 组")
    print(f"⑧ 中西药相互作用规则: {len(HERB_DRUG_INTERACT)} 条")


def demo_sfw_mapping():
    """案例5: SFW 架构映射中医"""
    print_banner("SFW-20 → 中医领域映射")
    mapping = [
        ("T1 稀疏状态",    "证候九维三值向量 {-1,0,1}, 只存非零证素"),
        ("T2 L2 内化",     "症状词→证素向量 (待接 BERT/LLM embedding)"),
        ("T3 守恒监测",    "配伍禁忌检测: 反药=守恒破缺→L7 安全响应"),
        ("T4 群体协议",    "多证素加权共识: 非投票, 按证素权重对齐"),
        ("T5 服务化",      "FastAPI /cognitive/diagnose (待部署)"),
        ("T6 持久化",      "SQLite WAL + 事件溯源 + 病案回放"),
        ("T7 可观测",      "守恒度=配伍合法率, 健康度=禁忌命中率"),
        ("E8 认知基准",    "辨证准确率 / 配伍合规率 / 方证匹配度"),
        ("E9 对比实验",    "SFW-TCM vs 规则引擎 vs LLM vs 医师"),
        ("T10 三值完备",   "寒/热/平 三态为辨证最小完备基底"),
        ("T11 守恒形式化", "十八反十九畏 = 配伍对称性群的非法表示"),
    ]
    for sfw, tcm in mapping:
        print(f"   {sfw:18s} → {tcm}")


if __name__ == "__main__":
    print("🏥 SFW-TCM 中医认知引擎 v1.0")
    print("⚠️  辨证辅助决策支持, 不替代执业医师")
    print()

    demo_feng_han_biao_shi()
    demo_pi_wei_xu_han()
    demo_herb_drug_interaction()
    demo_full_traversal()
    demo_sfw_mapping()

    print("\n" + "=" * 62)
    print("  ✅ SFW-TCM v1.0 演示完成")
    print("=" * 62)
    print("""
下一步:
  1. 接入本草典 herbs.json (365味) 扩种子库
  2. 接入 HERB 2.0 / TCMSP / ETCM 结构化数据 → 8980级
  3. 接 LLM embedding 做症状→证素软映射 (T2 内化)
  4. 疗效闭环: 复诊证候差分 → 守恒度 → 反哺排序
  5. 合规: 输出必带"需执业中医师复核"水印
""")
