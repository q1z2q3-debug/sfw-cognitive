# SFW-TCM 部署指南

## 零依赖运行（推荐起步）

```bash
python3 verify_sfw_tcm.py        # 验证
python3 examples/tcm_demo.py     # 演示
```

无需 pip install，纯 Python 3.8+ 标准库。

## 服务化部署（FastAPI）

```bash
pip install fastapi uvicorn
uvicorn sfw_tcm.api:build_app --host 0.0.0.0 --port 8080
```

### 验证服务

```bash
curl -X POST http://localhost:8080/cognitive/diagnose \
  -H "Content-Type: application/json" \
  -d '{"symptoms":{"恶寒":1,"发热":1,"无汗":1,"脉浮紧":1},"age":35,"gender":"男","pregnancy":false,"western_drugs":[]}'

curl http://localhost:8080/metrics
```

## Docker

```bash
docker build -f Dockerfile_tcm -t sfw-tcm:1.0.0 .
docker run -p 8080:8080 sfw-tcm:1.0.0
```

## Kubernetes

```bash
kubectl apply -f deploy/tcm_deploy.yaml
```

含：Deployment(3副本) + Service + HPA(CPU 70%, Mem 80%)

## 监控

### Prometheus 指标

| 指标 | 含义 |
|------|------|
| `tcm_cases_total` | 累计病案数 |
| `tcm_conservation_score` | 配伍守恒度 |
| `tcm_requests_total` | 请求数 |
| `tcm_request_duration_seconds` | 延迟直方图 |
| `tcm_incompatibility_total` | 禁忌命中数 |
| `tcm_herb_drug_interaction_total` | 中西药相互作用数 |
| `tcm_l7_fission_total` | L7 裂变触发数 |
| `tcm_candidate_herbs_count` | 候选药数 |
| `tcm_syndrome_confidence` | 辨证置信度 |

### 告警规则（8条）

1. `TCM_ConservationLow` — 守恒度 < 0.75（critical）
2. `TCM_FissionTriggered` — 5min 裂变 > 10（warning）
3. `TCM_ToxicOveruse` — 有毒药超限（critical）
4. `TCM_PregnancyContraLeak` — 孕妇忌用药泄漏（critical）
5. `TCM_HerbDrugInteract` — 中西药相互作用（warning）
6. `TCM_LowConfidence` — 辨证置信度 < 0.4（info）
7. `TCM_HighLatency` — P95 > 500ms（warning）
8. `TCM_HighErrorRate` — 错误率 > 1%（critical）

### Grafana 面板（8个）

- 认知层：配伍守恒度（gauge）、证候证素分布（bar）
- 服务层：辨证 QPS（graph）、P95 延迟（graph）、候选药数（histogram）
- 安全层：禁忌命中率（graph）、方剂推荐分布（pie）
- 系统层：病案累计（stat）

## 合规

- 输出强制带 `disclaimer: "须执业中医师面诊复核"`
- 严禁自动开出最终处方
- 严禁绕过妊娠/毒性/剂量校验
- 建议：生产环境加鉴权 + 审计日志 + 用量限额

## 数据扩展

### 50 → 365 味（本草典）

```bash
make fetch-bencao   # 需网络，下载 herbs.json (CC BY-SA)
make expand         # 合并入 engine.py HERBS
```

### 365 → 8980 级（HERB/TCMBank/ETCM）

需合规申请结构化数据授权，写导入器：

```python
def import_herb_2_0(csv_path):
    """HERB 2.0: 6892 草药 / 38298 成分 / 8045 疾病"""
    ...

def import_tcmbank(json_path):
    """TCMBank: 9192 草药 / 61966 成分 + 3D"""
    ...

def import_etcm2(sqlite_path):
    """ETCM 2.0: 48442 方剂 / 9872 中成药 / 2079 药材"""
    ...
```

导入后去重（药名归一、拉丁名对齐），重建索引。
