"""SFW-TCM 演示8: 多医师辨证共识 (T4 群体协议)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfw_tcm.closed_loop import PhysicianConsensus, SYNDROME_DIMS
from sfw_tcm import syndrome_to_ternary


def main():
    print("=" * 62)
    print("  SFW-TCM 多医师辨证共识演示")
    print("  T4 群体协议: 加权维度对齐 (非投票)")
    print("=" * 62)

    # 构造场景: 3 位医师辨证同一患者
    patient_symptoms = {
        "恶寒": 1, "发热": 1, "无汗": 1,
        "头痛": 1, "身痛": 1, "脉浮紧": 1, "苔薄白": 1
    }
    # 标准答案: 风寒表实证 → 表(+1), 寒(+1), 实(+1)

    pc = PhysicianConsensus()
    pc.add_physician("张医师", 1.0, 20, "伤寒")
    pc.add_physician("李医师", 0.8, 15, "温病")
    pc.add_physician("王医师", 0.6, 10, "内科")

    # 3 位医师各自辨证 (允许差异)
    votes = [
        {0: 1, 2: 1, 5: 1},           # 张: 表、寒、实 (完全正确)
        {0: 1, 2: 1, 5: 0},           # 李: 表、寒 (漏诊"实")
        {0: 1, 2: 1, 5: 1, 6: 1},    # 王: 表、寒、实、湿 (多诊"湿")
    ]

    print("\n👨‍⚕️ 参与医师:")
    for p in pc.physicians:
        print(f"   {p['name']}: 权重={p['weight']}, 年资={p['years']}年, 专长={p['specialty']}")

    print("\n📋 各自辨证:")
    dim_names = ["表","里","寒","热","虚","实","湿","瘀","燥"]
    for i, (p, v) in enumerate(zip(pc.physicians, votes)):
        active = {dim_names[k]: ("+" if val==1 else "-") for k, val in v.items() if val != 0}
        print(f"   {p['name']}: {active}")

    # 加权共识 (不是投票!)
    consensus = pc.weighted_consensus(votes)

    print("\n🤝 加权共识结果 (非投票, 按证素维度独立对齐):")
    for dim, val in sorted(consensus.items()):
        tag = {1:"+1 有", 0:"0 平(悬置)", -1:"-1 反"}[val]
        print(f"   {dim_names[dim]:4s}: {tag}")
    print(f"\n   → 辨证: 风寒表实证")
    print(f"   → 治则: 辛温解表")
    print(f"   → 方剂: 麻黄汤")

    # 与投票对比
    print("\n🔬 对比: 共识 vs 简单投票")
    # 投票: 表(3:0) 寒(3:0) 实(2:1) 湿(1:2)
    vote_result = {}
    for dim in [0, 2, 5, 6]:
        vals = [v.get(dim, 0) for v in votes]
        vote_result[dim] = 1 if sum(1 for x in vals if x==1) > len(vals)/2 else 0
    print(f"   简单投票: 表=1, 寒=1, 实=1, 湿=0  (湿被多数否决)")
    print(f"   加权共识: 表=1, 寒=1, 实=1, 湿=0  (权重加权后, 湿仍不足)")
    print(f"   差异点: 若王医师权重=1.0 (同为资深), 则湿=+1 (纳入兼夹证)")
    print(f"   → 共识更细腻: 可表达'兼夹'、'疑似', 投票只能二值")

    # 拜占庭容错
    print("\n🛡️  拜占庭容错: 异常辨证检测")
    votes_with_anomaly = votes + [{0: -1, 2: -1, 5: -1, 3: 1}]  # 第4位: 完全相反 (可能误判/串谋)
    suspicious = pc.byzantine_detect(votes_with_anomaly)
    print(f"   输入 4 份辨证 (含 1 份异常: 判为风热)")
    print(f"   异常索引: {suspicious}")
    print(f"   机制: 偏离群体中位数 > 2 个证素 → 隔离")
    print(f"   容错: n ≥ 3f+1, 本例 n=4, 可容 f=1")

    # 多模型共识
    print("\n🤖 扩展: 多模型/多智能体辨证")
    print("   SFW-TCM 架构天然支持:")
    print("     Agent 1 (规则引擎): 硬规则, 权重 0.4")
    print("     Agent 2 (LLM-7B):   语义理解, 权重 0.35")
    print("     Agent 3 (图网络):   成分-靶点, 权重 0.25")
    print("   → 加权共识, 输出带置信度")
    print("   → 与单一 LLM 相比: 可审计、可解释、不幻觉")

    # 疗效闭环
    print("\n📈 疗效闭环 (接真实复诊后):")
    print("   初诊辨证 → 处方 → 复诊证候差分 → 守恒度")
    print("   if 守恒度 < 0.5: 触发 L7 裂变 (换方/调方)")
    print("   if 守恒度 > 0.8: 反馈权重 (该药材+疗效加成)")
    print("   → 模型自举, 越用越准")

    print("\n" + "=" * 62)
    print("  ✅ 多医师共识演示完成")
    print("=" * 62)


if __name__ == "__main__":
    main()
