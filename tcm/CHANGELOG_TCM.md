# Changelog - SFW-TCM 中医认知引擎

## v1.0.0 (2026-10)

### Added
- 证候九维三值向量 `{表,里,寒,热,虚,实,湿,瘀,燥}` × `{-1,0,+1}`
- 50 味高频中药结构化库（四气/五味/归经/功效/毒性/剂量区间/妊娠禁忌/中西药相互作用）
- 12 首经典方剂（君臣佐使已标注，含出处）
- 十八反 16 组 + 十九畏 9 组硬编码禁忌
- 中西药相互作用 9 条
- 辨证函数 `syndrome_to_ternary` / `match_herbs` / `match_formula` / `assign_roles`
- 剂量安全校验 `check_dosage`
- 妊娠禁忌自动过滤
- 病案持久化 `CaseStore`（SQLite WAL + 事件溯源 + 回放）
- FastAPI 服务化 `CognitiveTCMService`
- Prometheus 指标 `/metrics`
- WebSocket 实时证候流
- 理论证明：三值辨证完备性定理 + 配伍守恒律形式化
- K8s Deployment (3副本) + HPA + Prometheus 8条告警 + Grafana 8面板
- 测试 26 项 + 验证 27 项

### Mapped from SFW-20
| SFW-20 | SFW-TCM |
|--------|---------|
| T1 稀疏状态 | 证候九维三值 |
| T3 守恒监测 | 配伍禁忌检测 |
| T4 群体协议 | 多证素加权共识 |
| T5 服务化 | FastAPI + WS |
| T6 持久化 | SQLite 事件溯源 |
| T7 可观测 | 守恒度/合规率/置信度 |

### Safety
- 所有输出强制带 "需执业中医师复核" 水印
- 有毒药材（附子、半夏）强制标注
- 孕妇忌用药自动剔除
- 剂量超药典上限拒绝
- 十八反十九畏硬拦截

### License
Apache-2.0

### Disclaimer
**辨证辅助决策支持，不替代执业医师。**
