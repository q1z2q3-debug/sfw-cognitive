# SFW → TCM 映射对照表

## 核心概念映射

| SFW-20 概念 | TCM 中医概念 | 说明 |
|------------|------------|------|
| `TernaryVector` | 证候向量 | 九维三值, 只存非零证素 |
| 值 `+1` | 证素成立 | 有该证 |
| 值 `-1` | 证素反向 | 无/反该证 |
| 值 `0` | 悬置 | 未显/平/夹杂 |
| `active_dims` | 活跃证素 | 通常 2-4 个 |
| `state_space_size()` | 辨证状态空间 | 3⁹ = 19,683 |
| `to_dense()` | 展开八纲 | 补齐全部维度 |
| `fold()` | 证候归一 | 多证素冲突→悬置 |
| `sparse_hamming()` | 证候差异度 | 两证相差几个证素 |
| `sparse_cosine()` | 证候相似度 | 用于方证匹配 |

## 模块映射

| SFW-20 模块 | SFW-TCM 实现 | 文件 |
|------------|-------------|------|
| T1 稀疏状态 | `syndrome_to_ternary()` | engine.py |
| T2 L2 内化 | (待接 LLM embedding) | — |
| T3 守恒监测 | `check_incompatibility()` | engine.py |
| T4 群体协议 | `PhysicianConsensus` | closed_loop.py |
| T5 服务化 | FastAPI `/cognitive/diagnose` | api.py |
| T6 持久化 | `CaseStore` (SQLite WAL) | engine.py |
| T7 可观测 | 守恒度/合规率/置信度 | closed_loop.py |
| E8 基准 | `TCMBenchmark` (10 任务) | benchmarks/tcm_tasks.py |
| E9 实验 | 5 组对照 + Wilcoxon | experiments/run_tcm_experiment.py |
| T10 三值完备 | `ternary_completeness.md` | theory/ |
| T11 守恒形式化 | `conservation_formal.md` | theory/ |

## 守恒律映射

| SFW-20 守恒律 | TCM 含义 | 实现 |
|--------------|---------|------|
| LAW_01 状态闭包 | 方剂药味有限 | 君臣佐使 ≤ 13 味 |
| LAW_02 维度完整性 | 四气五味归经字段完整 | HERBS 字段校验 |
| LAW_03 象限平衡 | 寒药热药比例平衡 | 寒/热证素不可同时 +1 |
| LAW_04 能量守恒 | 药力总量守恒 | 君药量 > 佐使量 |
| LAW_05 信息守恒 | 方义不丢失 | 君臣佐使角色不空 |
| LAW_06 可逆性 | 药味可增减 | 中病即止 |
| LAW_07 裂变边界 | 配伍禁忌 | 十八反/十九畏 |
| LAW_08 涌现相干 | 君臣协同 | 方效 > 单味药效之和 |
| LAW_09 共识完整 | 方证对应 | 证→方 映射单值 |
| LAW_10 维度可译 | 症状→证素 | 关键词表 |
| LAW_11 投影精度 | 证素→药味 | match_herbs 得分 |
| LAW_12 群体同步 | 多医师一致性 | PhysicianConsensus |
| LAW_13 创造有界 | 新方不得违规 | 守恒度 < 0.75 拒方 |
| LAW_14 现实自洽 | 剂量不超限 | check_dosage |
| LAW_15 存在意义 | 方有方义 | 君臣佐使可解释 |
| LAW_16 超越单调 | 疗效单调改善 | 复诊证候差分 < 0 |

## 群体协议映射

| SFW-17 群体概念 | TCM 实现 |
|---------------|---------|
| `LifeformNode` | 医师 / 模型 Agent |
| `DimensionTranslator` | 证素词典 (统一术语) |
| `StateProjector` | 症状→证素 映射 |
| `ConsensusEngine` | `PhysicianConsensus.weighted_consensus()` |
| `SwarmEmergence` | 方证对应规律涌现 |
| `SwarmSafety` | 配伍守恒 + 剂量 + 妊娠 |
| HMAC 签名 | 医案签名 (防篡改) |
| TTL | 辨证有效期 (症状变化需重辨) |
| 加权投票 | 年资/置信度/证据加权 |
| 拜占庭容错 | 异常辨证隔离 (偏离>2证素) |

## 理论映射

| SFW-20 理论 | TCM 理论 |
|------------|---------|
| 三值完备性定理 | 寒/热/平 三态为辨证最小完备基底 |
| 守恒律群表示 | 十八反十九畏 = 非法不可约表示 |
| 状态空间 3ᵏ | 3⁹ = 19,683 辨证状态 |
| 信息量 14.265 bits | 9 × log₂3 = log₂(19683) |
| Noether 对应 | 时间→方证不变 / 空间→君臣可换 / 相位→炮制守恒 / 尺度→剂量等比 |
| 取反对合 | 寒热互根 (真寒假热 / 真热假寒) |
| 27 卦 | 三阴三阳 × 三部九候 |

## 算法映射

| SFW-20 算法 | TCM 算法 |
|------------|---------|
| 状态转移 | 证候演化 (初诊→复诊) |
| 呼吸节律 | 四诊循环 (望闻问切 → 辨证 → 处方 → 复诊) |
| L7 裂变 | 拆方 / 换方 / 拒方 |
| 维度涌现 | 证素从症状中涌现 |
| 自重构 | 疗效反哺排序权重 |
| 超越循环 | 疗效提升 → 守恒度↑ → 模型升级 |

## 工程映射

| SFW-20 工程 | TCM 工程 |
|------------|---------|
| FastAPI | `/cognitive/diagnose` |
| SQLite WAL | `tcm_cases.db` |
| 事件溯源 | 病案 event log |
| Prometheus | 9 项指标 |
| Grafana | 8 面板 |
| K8s HPA | CPU 70%, Mem 80% |
| 告警规则 | 8 条 (L7/毒性/妊娠/交互/置信度/延迟/错误) |
| Docker | Alpine 多阶段 |

## 实证映射

| SFW-20 评测 | TCM 评测 |
|------------|---------|
| 一致性测试 | 辨证稳定性 (同一证候多次结果一致) |
| 推理链追踪 | 方义可解释 (君臣佐使) |
| 长期记忆 | 病案回放 |
| 群体共识 | 多医师一致性 |
| 创造性 | 新方生成 (超越经典方) |
| 对抗鲁棒 | 干扰症状不误辨 |

## 下一步 (SFW-21 方向)

1. **接本草典 365 味** → 种子库 50 → 365 (make fetch-bencao)
2. **接 LLM embedding** → 症状→证素 软映射 (T2 内化)
3. **接 HERB/TCMBank/ETCM** → 8980 级药材 + 成分靶点
4. **图神经网络** → 草药-成分-靶点-疾病 候选药排序
5. **疗效闭环** → 接真实复诊, 守恒度反哺
6. **多医师共识** → 辨证质控 + 权重自举
7. **论文** → 投 NeurIPS/ACL/Cognitive Science
