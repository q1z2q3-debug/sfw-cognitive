"""SFW-TCM 演示2: 方剂库遍历 + 证型全覆盖"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfw_tcm import FORMULAS, SYNDROME_DIMS
from sfw_tcm.engine import HERBS
from collections import Counter


def main():
    print("=" * 62)
    print("  SFW-TCM 方剂库遍历演示")
    print("=" * 62)

    print(f"\n📚 经典方剂: {len(FORMULAS)} 首")
    print(f"📚 中药材:   {len(HERBS)} 味")
    print(f"📐 证候维度: {len(SYNDROME_DIMS)} 维 = {3**len(SYNDROME_DIMS):,} 种辨证状态")
    print(f"📐 状态空间: 3^{len(SYNDROME_DIMS)} = {3**len(SYNDROME_DIMS):,}")

    print("\n" + "-" * 62)
    print("一、按治法分类")
    print("-" * 62)
    by_class = {}
    for f in FORMULAS:
        by_class.setdefault(f["class"], []).append(f)
    for cls, fs in by_class.items():
        print(f"\n  【{cls}】({len(fs)} 首)")
        for f in fs:
            print(f"    {f['name']:10s} — {f['syndrome']}")
            print(f"      君{','.join(f['jun'])} | 臣{','.join(f['chen'])} | 佐{','.join(f['zuo'])} | 使{','.join(f['shi'])}")

    print("\n" + "-" * 62)
    print("二、证型覆盖矩阵 (方剂 × 证素)")
    print("-" * 62)
    print(f"  {'方剂':<12s}", end="")
    for d in SYNDROME_DIMS:
        print(f" {d:>3s}", end="")
    print("  出处")
    for f in FORMULAS:
        print(f"  {f['name']:<12s}", end="")
        # 从方义推断证素
        text = f"{f['syndrome']} {f['actions']}"
        for i, dim in enumerate(SYNDROME_DIMS):
            hit = "  ✓" if any(k in text for k in _dim_keywords(dim)) else "  -"
            print(hit, end="")
        print(f"  {f['source'][:12]}")

    print("\n" + "-" * 62)
    print("三、药材使用频次 (君臣佐使)")
    print("-" * 62)
    role_count = Counter()
    for f in FORMULAS:
        for h in f["jun"]: role_count[h] += 4    # 君权重最高
        for h in f["chen"]: role_count[h] += 3
        for h in f["zuo"]: role_count[h] += 2
        for h in f["shi"]: role_count[h] += 1    # 使 (甘草=调和)
    print("\n  君药候选 (频次最高):")
    for h, c in role_count.most_common(8):
        bar = "█" * (c // 2)
        print(f"    {h:<8s} {c:3d} {bar}")
    print(f"\n  💡 甘草出现 {role_count['甘草']} 次 — '国老'调和诸药, 使药首选")

    print("\n" + "-" * 62)
    print("四、君臣佐使角色统计")
    print("-" * 62)
    role_stat = {"君":0,"臣":0,"佐":0,"使":0}
    for f in FORMULAS:
        role_stat["君"] += len(f["jun"])
        role_stat["臣"] += len(f["chen"])
        role_stat["佐"] += len(f["zuo"])
        role_stat["使"] += len(f["shi"])
    total = sum(role_stat.values())
    for role, n in role_stat.items():
        print(f"  {role}: {n} 味 ({n/total*100:.0f}%)")
    print(f"  君臣佐使比 ≈ 1 : {role_stat['臣']/max(role_stat['君'],1):.1f} : {role_stat['佐']/max(role_stat['君'],1):.1f} : {role_stat['使']/max(role_stat['君'],1):.1f}")
    print(f"  (古法: 君一臣二佐三使五, 或 君一臣三佐九使三)")

    print("\n" + "-" * 62)
    print("五、配伍禁忌覆盖")
    print("-" * 62)
    from sfw_tcm.engine import CONTRA_INCOMPAT, check_incompatibility
    print(f"  十八反: {len(CONTRA_INCOMPAT['十八反'])} 组")
    print(f"  十九畏: {len(CONTRA_INCOMPAT['十九畏'])} 组")
    # 验证所有方剂合规
    violations = 0
    for f in FORMULAS:
        all_herbs = f["jun"] + f["chen"] + f["zuo"] + f["shi"]
        v = check_incompatibility(all_herbs)
        if v:
            violations += 1
            print(f"  ⚠️  {f['name']}: {v}")
    print(f"\n  ✅ {len(FORMULAS)} 首经典方, 配伍违规: {violations} 首")

    print("\n" + "=" * 62)
    print("  ✅ 方剂库遍历完成")
    print("=" * 62)


def _dim_keywords(dim):
    kw = {
        "表": ["表","外","透","解肌","发汗","疏散"],
        "里": ["里","内","攻","泻","通","下"],
        "寒": ["寒","温","热","回阳","温中","助阳"],
        "热": ["热","清","凉","泻火","解毒","清热"],
        "虚": ["虚","补","益","养","气","血","阴","阳"],
        "实": ["实","积","瘀","痰","湿","滞","满"],
        "湿": ["湿","痰","水","渗","利","燥","重"],
        "瘀": ["瘀","血","瘀","痛","经","络","通"],
        "燥": ["燥","津","润","干","咳","燥","阴"],
    }
    return kw.get(dim, [])


if __name__ == "__main__":
    main()
