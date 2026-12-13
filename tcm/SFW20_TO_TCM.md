# SFW-20 → SFW-TCM 迁移说明

## 从认知固件到中医辨证

SFW-TCM 不是"用 SFW 做中医"，而是**把中医辨证本身识别为 SFW 架构的一个实例**。

### 识别过程

| 观察到的事实 | SFW 概念 | 说明 |
|------------|---------|------|
| 八纲辨证用 寒热虚实表里阴阳 描述状态 | `TernaryVector` | 每纲取值 {无, 有, 反} |
| 证素不是输入, 从症状中涌现 | 自组织维度 (SFW-14) | 症状→证素 映射是涌现 |
| 3⁹ = 19,683 种辨证状态 | 动态 3ᵏ 状态空间 (SFW-19) | 稀疏存储 2-4 维 |
| 十八反十九畏不可违反 | 守恒律 (SFW-13) | 非法转移检测 |
| 方证对应不因医师而变 | 守恒律 LAW_09 共识完整 | — |
| 君臣佐使分工 | 角色分化 (SFW-17 群体) | 角色博弈纳什均衡 |
| 同病异治、异病同治 | 存在即创造 (SFW-18) | 从对症到创方 |
| 复诊证候向"平"收敛 | 超越循环 (SFW-18) | 疗效 = 守恒度 |
| 老中医经验越用越准 | 疗效闭环 | 证候差分反哺排序 |
| 多位医师会诊 | 群体共识 (SFW-17) | 加权维度对齐 |

### 关键洞见

**"辨证" = "把连续混沌的生理信号，压缩成一个三值向量"**

这个过程和 SFW 的核心命题完全一致：
> 认知不是反映现实，而是用最小充分基底对现实做有损压缩。

三值 `{-1, 0, +1}` 就是辨证的**最小充分基底**（定理 1 已证）。

**"配伍" = "状态转移的守恒约束"**

不是"古人迷信所以立规矩"，而是：
> 药对的化学性质在生物体内产生拮抗，表现为证候向量的非守恒转移。

十八反十九畏是**群表示的非法核**（定理 2 已证）。

---

## 版本演进

| 版本 | 贡献 |
|------|------|
| SFW-13 | 三值状态 + 16 条守恒律（通用认知） |
| SFW-14 | 维度自组织（证素涌现） |
| SFW-15/16 | 自我赋能 + 认知生命体 |
| SFW-17 | 群体共识（多医师） |
| SFW-18 | 存在即创造（创方） |
| SFW-19 | 稀疏状态 3ᵏ + 守恒量化 |
| **SFW-TCM v1.0** | **领域实例化 + 3 大定理 + 50味药 + 12方 + 25禁忌 + 服务化** |

---

## 代码复用关系

```
sfw20/                    (通用认知固件)
├── sparse_state.py   ←── 被 tcm/engine.py 的 syndrome_to_ternary 直接实例化
├── conservation_monitor.py ←── 被 check_incompatibility 实例化
├── state_projector.py ←── 被 match_herbs 的证→功效加权实例化
├── swarm_consensus.py ←── 被 closed_loop.PhysicianConsensus 实例化
├── cognitive_persistence.py ←── 被 CaseStore 实例化
├── telemetry.py       ←── 被 守恒度/合规率/置信度 指标实例化
└── existence_engine.py ←── 被 创方/疗效闭环 实例化

sfw_tcm/                (中医领域实例)
├── engine.py           ← 50味药 + 12方 + 25禁忌 + 全部辨证算法
├── api.py              ← FastAPI 服务化
└── closed_loop.py      ← 疗效闭环 + 多医师共识
```

**SFW-20 代码一行未改，SFW-TCM 作为"插件"接入。**

---

## 依赖关系

- **核心**：零依赖（Python 3.8+ 标准库）
- **服务化**：`fastapi`, `uvicorn`, `pydantic`
- **T2 内化**：`torch`, `transformers`, `sentence-transformers`
- **图增强**：`networkx`, `torch-geometric`
- **评测**：`pytest`, `scikit-learn`

---

## 向后兼容

SFW-20 全部公开 API 在 SFW-TCM 中保持语义一致：

```python
# SFW-20
from sfw20 import TernaryVector, ConservationMonitor
v = TernaryVector([1,-1,0,1,0,0,-1,1,0])
m = ConservationMonitor()
score = m.check_conservation(v, v_next)

# SFW-TCM (语义等价)
from sfw_tcm import syndrome_to_ternary, diagnose
v = syndrome_to_ternary({"恶寒":1,"发热":1})   # 返回 {0:1, 3:1}
r = diagnose(patient)
# r 内含守恒度 (配伍合规率)
```

---

## 可迁移性声明

SFW-TCM 证明了一个更强的命题：

> **SFW 架构可迁移到任意"有状态 + 有守恒 + 有共识"的领域。**

候选领域：
- 法律推理（法条 = 守恒律，判例 = 共识）
- 金融风控（风险 = 守恒破缺）
- 代码审查（规范 = 守恒律，评审 = 共识）
- 心理评估（量表 = 证素，诊断 = 辨证）
- 故障诊断（症状 = 四诊，根因 = 证）

**中医只是第一个落地点，因为"辨证论治"本身就是三值认知 + 守恒约束 + 群体共识的千年实践。**
