"""SFW-TCM 疗效闭环 (T4 群体共识 + 自举)

待接真实复诊数据。当前为骨架 + 模拟。
"""
import json
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from sfw_tcm.engine import SYNDROME_DIMS, HERBS, syndrome_to_ternary, match_herbs, check_dosage


@dataclass
class FollowUp:
    """复诊记录"""
    case_id: int
    visit_num: int
    symptoms_before: Dict[str, int]
    symptoms_after: Dict[str, int]
    herbs_used: List[str]
    dosage: Dict[str, float]
    outcome: str  # "显效" / "有效" / "无效" / "加重"
    timestamp: float = field(default_factory=time.time)


@dataclass
class SyndromeDelta:
    """证候差分: 复诊 - 初诊"""
    delta: Dict[int, int]  # {证素维度: 变化量}
    direction: str  # "改善" / "持平" / "恶化"

    def is_improved(self) -> bool:
        """证候向"平"收敛 = 改善"""
        # 负证素(热/实/瘀)减少, 正证素(虚)恢复
        return sum(1 for v in self.delta.values() if v < 0) > sum(1 for v in self.delta.values() if v > 0)


class OutcomeTracker:
    """
    疗效闭环: 复诊证候差分 → 守恒度 → 反哺排序模型
    
    SFW 映射:
      T4 群体共识 → 多复诊加权
      T3 守恒监测 → 守恒度 = 1 - |证候残留|/9
      T7 可观测   → 疗效指标
    """

    def __init__(self):
        self.records: List[FollowUp] = []
        self.herb_efficacy: Dict[str, float] = defaultdict(float)
        self.herb_trial_count: Dict[str, int] = defaultdict(int)

    def add_followup(self, fu: FollowUp):
        self.records.append(fu)
        # 更新药材疗效统计
        score = {"显效": 1.0, "有效": 0.5, "无效": 0.0, "加重": -0.5}[fu.outcome]
        for h in fu.herbs_used:
            self.herb_efficacy[h] += score
            self.herb_trial_count[h] += 1

    def conservation_after_treatment(self, before: Dict[str, int], after: Dict[str, int]) -> float:
        """
        守恒度 = 治疗后证候向"平"收敛的程度
        
        理想: 所有证素 → 0 (平人)
        守恒度 = 1 - (残留证素数 / 9)
        """
        vec_before = syndrome_to_ternary(before)
        vec_after = syndrome_to_ternary(after)
        active_before = sum(1 for v in vec_before.values() if v != 0)
        active_after = sum(1 for v in vec_after.values() if v != 0)

        if active_before == 0:
            return 1.0

        # 改善率
        improvement = (active_before - active_after) / active_before
        return max(0.0, min(1.0, improvement))

    def syndrome_delta(self, before: Dict[str, int], after: Dict[str, int]) -> SyndromeDelta:
        """证候差分"""
        vb = syndrome_to_ternary(before)
        va = syndrome_to_ternary(after)
        all_dims = set(vb.keys()) | set(va.keys())
        delta = {d: va.get(d, 0) - vb.get(d, 0) for d in all_dims if va.get(d, 0) != vb.get(d, 0)}
        if not delta:
            direction = "持平"
        elif sum(1 for v in delta.values() if v < 0) > sum(1 for v in delta.values() if v > 0):
            direction = "改善"
        else:
            direction = "恶化"
        return SyndromeDelta(delta=delta, direction=direction)

    def herb_efficacy_score(self, herb_name: str) -> float:
        """药材疗效分 (贝叶斯平滑)"""
        if self.herb_trial_count[herb_name] == 0:
            return 0.0
        raw = self.herb_efficacy[herb_name] / self.herb_trial_count[herb_name]
        # 拉普拉斯平滑, 先验 0.3
        return (self.herb_efficacy[herb_name] + 0.3 * 10) / (self.herb_trial_count[herb_name] + 10)

    def rerank_herbs(self, syndrome_vec: Dict[int, int], top_n: int = 10) -> List[Tuple[Dict, float]]:
        """
        反哺排序: 原始证→功效得分 + 疗效加成
        
        score' = score * (1 + 0.2 * efficacy)
        """
        matches = match_herbs(syndrome_vec, top_n=top_n * 2)
        reranked = []
        for h, base_score in matches:
            eff = self.herb_efficacy_score(h["name"])
            new_score = base_score * (1 + 0.2 * max(0, eff))
            reranked.append((h, round(new_score, 3)))
        reranked.sort(key=lambda x: x[1], reverse=True)
        return reranked[:top_n]

    def health_score(self) -> float:
        """疗效健康度"""
        if not self.records:
            return 0.5
        outcomes = [r.outcome for r in self.records]
        weights = {"显效": 1.0, "有效": 0.6, "无效": 0.2, "加重": 0.0}
        avg = sum(weights[o] for o in outcomes) / len(outcomes)
        return avg


class PhysicianConsensus:
    """
    多医师辨证加权共识
    
    不是投票! 是按证素权重对齐 (T4 群体协议)
    """

    def __init__(self):
        self.physicians: List[Dict] = []

    def add_physician(self, name: str, weight: float, years: int, specialty: str):
        self.physicians.append({
            "name": name,
            "weight": weight,          # 主观权重 (年资/职称)
            "years": years,
            "specialty": specialty
        })

    def weighted_consensus(self, votes: List[Dict[int, int]]) -> Dict[int, int]:
        """
        加权维度对齐:
        consensus[dim] = argmax_v Σ_i w_i * I(vote_i[dim] = v)
        
        与投票的区别:
        - 投票: 少数服从多数 (权重相等)
        - 共识: 资深医师权重高, 但不可独裁 (需 n≥3)
        """
        if not votes:
            return {}

        all_dims = set()
        for v in votes:
            all_dims.update(v.keys())

        result = {}
        for dim in all_dims:
            weighted: Dict[int, float] = { -1: 0.0, 0: 0.0, 1: 0.0 }
            for vote, phys in zip(votes, self.physicians):
                val = vote.get(dim, 0)
                weighted[val] += phys["weight"]
            # 平局 → 0 (悬置)
            max_val = max(weighted, key=weighted.get)
            if weighted[max_val] == max(weighted.values()) and list(weighted.values()).count(weighted[max_val]) > 1:
                result[dim] = 0
            else:
                result[dim] = max_val

        return result

    def byzantine_detect(self, votes: List[Dict[int, int]]) -> List[int]:
        """
        拜占庭容错: 检测偏离群体中位数的异常辨证
        
        需 n ≥ 3f + 1 个医师
        """
        if len(votes) < 4:
            return []  # 不足以检测

        # 计算每维中位数
        all_dims = set()
        for v in votes:
            all_dims.update(v.keys())

        median_vote = {}
        for dim in all_dims:
            vals = sorted([v.get(dim, 0) for v in votes])
            median_vote[dim] = vals[len(vals) // 2]

        # 偏离 > 2 个证素 → 可疑
        suspicious = []
        for i, vote in enumerate(votes):
            dist = sum(1 for dim in all_dims if vote.get(dim, 0) != median_vote.get(dim, 0))
            if dist > 2:
                suspicious.append(i)

        return suspicious


# ============================================================
# 模拟疗效闭环 (无真实数据时)
# ============================================================
def simulate_closed_loop():
    """模拟 10 个病案的疗效闭环"""
    tracker = OutcomeTracker()

    # 模拟: 风寒表实证 → 麻黄汤 → 显效
    for i in range(5):
        fu = FollowUp(
            case_id=i,
            visit_num=2,
            symptoms_before={"恶寒":1,"发热":1,"无汗":1,"脉浮紧":1},
            symptoms_after={"恶寒":0,"发热":0,"微汗":1,"脉缓":1},
            herbs_used=["麻黄","桂枝","杏仁","甘草"],
            dosage={"麻黄":6.0,"桂枝":9.0,"杏仁":9.0,"甘草":3.0},
            outcome="显效"
        )
        tracker.add_followup(fu)

    # 模拟: 脾胃虚寒 → 理中汤 → 有效
    for i in range(5, 10):
        fu = FollowUp(
            case_id=i,
            visit_num=2,
            symptoms_before={"畏寒":1,"肢冷":1,"腹痛":1,"腹泻":1,"乏力":1},
            symptoms_after={"畏寒":0,"腹痛":0,"腹泻":0,"乏力":1},
            herbs_used=["人参","白术","干姜","甘草"],
            dosage={"人参":6.0,"白术":9.0,"干姜":6.0,"甘草":3.0},
            outcome="有效"
        )
        tracker.add_followup(fu)

    # 验证守恒度
    cons = tracker.conservation_after_treatment(
        {"恶寒":1,"发热":1,"无汗":1,"脉浮紧":1},
        {"微汗":1,"脉缓":1}
    )
    assert cons > 0.5, "疗效应改善"

    # 验证重排序
    vec = syndrome_to_ternary({"恶寒":1,"无汗":1,"脉浮":1})
    reranked = tracker.rerank_herbs(vec, top_n=5)

    # 验证医师共识
    pc = PhysicianConsensus()
    pc.add_physician("张医师", 1.0, 20, "伤寒")
    pc.add_physician("李医师", 0.8, 15, "温病")
    pc.add_physician("王医师", 0.6, 10, "内科")
    votes = [
        {0: 1, 2: 1, 5: 1},  # 表、寒、实
        {0: 1, 2: 1, 5: 0},
        {0: 1, 2: 1, 5: 1},
    ]
    consensus = pc.weighted_consensus(votes)
    assert consensus.get(0) == 1  # 表证一致
    assert consensus.get(2) == 1  # 寒证一致

    # 异常辨证检测
    votes_with_anomaly = votes + [{0: -1, 2: -1, 5: -1}]  # 完全相反
    suspicious = pc.byzantine_detect(votes_with_anomaly)
    assert 3 in suspicious, "异常辨证应被检出"

    return tracker, reranked, consensus


if __name__ == "__main__":
    print("=" * 62)
    print("  SFW-TCM 疗效闭环 + 医师共识 验证")
    print("=" * 62)

    tracker, reranked, consensus = simulate_closed_loop()

    print(f"\n① 病案数: {len(tracker.records)}")
    print(f"② 疗效健康度: {tracker.health_score():.2f}")
    print(f"③ 守恒度 (证候向'平'收敛):")
    c = tracker.conservation_after_treatment(
        {"恶寒":1,"发热":1,"无汗":1,"脉浮紧":1},
        {"微汗":1,"脉缓":1}
    )
    print(f"   {c:.2f} (1.0=完全平复)")

    print(f"\n④ 疗效反哺后的药材排序 (top5):")
    for h, s in reranked:
        eff = tracker.herb_efficacy_score(h["name"])
        print(f"   {h['name']:6s} 得分:{s:.3f} 疗效:{eff:.2f}")

    print(f"\n⑤ 多医师辨证共识:")
    for dim, val in consensus.items():
        tag = {1:"+1", 0:"0", -1:"-1"}[val]
        print(f"   {SYNDROME_DIMS[dim]}: {tag}")

    print(f"\n⑥ 拜占庭容错: 异常辨证已隔离 ✅")

    print("\n" + "=" * 62)
    print("  ✅ 疗效闭环 + 医师共识 验证通过")
    print("=" * 62)
    print("""
下一步 (需真实数据):
  1. 接 HIS/电子病历 复诊证候
  2. 守恒度 → 自动调权重
  3. 医师共识 → 辨证质控
  4. 疗效反哺 → 候选药重排序
""")
