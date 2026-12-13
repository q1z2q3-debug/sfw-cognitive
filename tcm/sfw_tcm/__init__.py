"""SFW-TCM 中医认知引擎 v1.0

SFW-20 认知固件在中医领域的落地:
  T1 稀疏状态  → 证候九维三值向量 {-1,0,1}
  T3 守恒监测  → 配伍禁忌检测 (反药 = 守恒破缺)
  T4 群体协议  → 多证素加权共识 (非投票)
  T6 持久化    → 病案 SQLite 存储
  T7 可观测    → 疗效闭环 (待接真实数据)

⚠️ 本引擎为辨证辅助决策支持系统, 不替代执业医师面诊与处方。
   输出须标注"需中医师复核"。
"""

from .engine import (
    SYNDROME_DIMS,
    HERBS,
    FORMULAS,
    CONTRA_INCOMPAT,
    syndrome_to_ternary,
    match_herbs,
    check_incompatibility,
    check_herb_drug_interaction,
    match_formula,
    assign_roles,
    check_dosage,
    diagnose,
    CaseStore,
)

__version__ = "1.0.0"
__all__ = [
    "SYNDROME_DIMS", "HERBS", "FORMULAS", "CONTRA_INCOMPAT",
    "syndrome_to_ternary", "match_herbs", "check_incompatibility",
    "match_formula", "assign_roles", "check_dosage", "diagnose", "CaseStore",
    "check_herb_drug_interaction",
]
