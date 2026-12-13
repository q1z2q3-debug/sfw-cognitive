# SFW-TCM API 参考

## 核心函数

### `syndrome_to_ternary(symptoms: Dict[str, int]) -> Dict[int, int]`

症状关键词 → 九维三值证素向量。

**输入**：症状词典，key 为症状词，value 为 1（有症状）

**输出**：`{维度索引: 值}`，值 ∈ {-1, 0, +1}

| 索引 | 证素 | 触发症状 |
|-----|------|---------|
| 0 | 表 | 恶寒、发热、无汗、头痛项强、脉浮、鼻塞 |
| 1 | 里 | 腹痛、便秘、腹泻、脘痞、呕吐 |
| 2 | 寒 | 畏寒、肢冷、喜暖、小便清长、大便溏 |
| 3 | 热 | 口渴、面红、舌红、脉数、咽喉红肿 |
| 4 | 虚 | 乏力、气短、自汗、脉细、声低、消瘦 |
| 5 | 实 | 胀痛、便秘、脉洪、烦躁、痰多 |
| 6 | 湿 | 苔腻、身重、水肿、泄泻、头重如裹 |
| 7 | 瘀 | 刺痛、舌紫暗、脉涩、固定痛、瘀斑 |
| 8 | 燥 | 口干、便干、皮肤干、干咳、少津 |

### `match_herbs(syndrome_vec, herbs, top_n) -> List[(herb, score)]`

按证素权重匹配候选药，加权打分排序（**非投票，是维度对齐**）。

**权重**：
- 表证 × 解表药 = 3.0；表寒 × 辛温 = +1.0；表热 × 辛凉 = +1.0
- 寒证 × 温性 = 3.0
- 热证 × 寒性 = 3.0
- 虚证 × 补虚 = 3.0
- 湿证 × 化湿/利水 = 3.0
- 瘀证 × 活血 = 3.0
- 燥证 × 补阴 = 2.5

### `check_incompatibility(herb_names) -> List[str]`

配伍禁忌检测（十八反 16 组 + 十九畏 9 组）。

返回违反的禁忌规则列表，空列表 = 合规。

### `match_formula(syndrome_vec) -> List[(formula, score)]`

经典方剂按证素召回 + 打分。

### `assign_roles(herbs, syndrome_vec) -> Dict[str, List[str]]`

君臣佐使自动分配：
- **君**：得分最高，直接对证
- **臣**：辅助君药
- **佐**：制约 / 兼治 / 反佐
- **使**：甘草优先（调和诸药），否则引经报使

### `check_dosage(herb_name, dosage_g) -> (bool, str)`

剂量合法性校验，对比药典上下限。

### `diagnose(patient) -> Dict`

端到端辨证，返回完整报告。

**输入 patient**：
```python
{
  "symptoms": {"恶寒": 1, "发热": 1, "无汗": 1, ...},
  "age": 35,
  "gender": "男",
  "pregnancy": False,
  "western_drugs": ["降压药"]
}
```

**输出**：
```python
{
  "syndrome_vector": {"表": 1, "寒": 1, "实": 1},
  "candidate_herbs": [...],     # 候选药 + 得分 + 建议剂量
  "formula": [...],             # 推荐经典方 (top3)
  "roles": {"君":[...],"臣":[...],"佐":[...],"使":[...]},
  "incompatibility": [],         # 配伍禁忌
  "herb_drug_interaction": [],   # 中西药相互作用
  "safety_warnings": [],         # 安全警告
  "must_review": True,
  "disclaimer": "须执业中医师复核"
}
```

### `CaseStore(db_path)`

病案持久化：
- `save(patient, result) -> case_id`
- `replay(limit) -> List[case]`

SQLite WAL 模式 + 事件溯源，支持按时间回放。

## HTTP 接口（需 FastAPI）

| Method | Path | 说明 |
|--------|------|------|
| POST | `/cognitive/diagnose` | 辨证 |
| GET | `/cognitive/herb/{name}` | 单味药详情 |
| GET | `/metrics` | Prometheus 指标 |
| WS | `/cognitive/stream` | 实时证候流 |

## 数据模型

### Herb
```python
{
  "id": int,
  "name": str,
  "pinyin": str,
  "class": "解表|清热|泻下|祛风湿|化湿|利水|温里|理气|消食|止血|活血|化痰|安神|补气|补血|补阴|补阳",
  "nature": "寒|大寒|微寒|凉|平|微温|温|热|大热",
  "flavor": "辛|甘|酸|苦|咸 及组合",
  "meridians": ["肺","脾","胃",...],  # 归经
  "actions": ["功效1","功效2",...],
  "contra": ["禁忌1",...],
  "toxic": 0|1,
  "max_g": str,   # 药典上限 (g)
  "min_g": str,   # 药典下限 (g)
  "pregnancy": "可|慎|忌"
}
```

### Formula
```python
{
  "name": str,
  "class": str,
  "syndrome": str,
  "jun": [药名],    # 君
  "chen": [药名],   # 臣
  "zuo": [药名],    # 佐
  "shi": [药名],    # 使
  "actions": str,   # 方义
  "source": str     # 出处
}
```
