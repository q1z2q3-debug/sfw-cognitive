# SFW-TCM v1.0 发布套件

## ⚠️ 实况：发布被沙箱网络策略拦截，未实际执行
2026-12-14 在沙箱内实测：网络出口为域名白名单，仅 `github.com` / `api.github.com` 放行（HTTP 200）。
以下端点统一返回网关拒绝页 `403 {"title":"Request denied", "reason":"policy_default_denied"}`：
`pypi.org`、`upload.pypi.org`、`files.pythonhosted.org`、`zenodo.org`。
因此 **PyPI 包未上传、Zenodo record 未创建**，不是凭据或代码问题。

已成功执行的是 GitHub 同步：分支 `sfw-tcm-v1` @ `09806cc37012`，`main` 未动。

## 已完成到"只差网络"的全部准备
| 项 | 状态 |
|---|---|
| 合规 wheel `sfw_tcm_cognitive_engine-1.0.0-py3-none-any.whl` | ✅ 标准库构建，METADATA/WHEEL/RECORD 完整 |
| 合规 sdist `sfw-tcm-cognitive-engine-1.0.0.tar.gz` | ✅ PKG-INFO/setup.py/pyproject.toml |
| 离线 pip 安装 + 导入 + 辨证实测 | ✅ 风寒表实→麻黄汤、无配伍违规、复核标记 True |
| `publish_pypi.py`（零依赖 multipart，无需 twine） | ✅ mock 全流程通过 |
| `publish_zenodo.py`（RDM/legacy 双兼容） | ✅ mock 全流程通过 |
| `run_with_creds.py`（加密凭据→内存环境变量→输出脱敏） | ✅ 加密链路复验通过 |
| 凭据洁净检查 | ✅ 套件内 0 处明文凭据 |

## 在允许访问 PyPI/Zenodo 的环境一键发布
```bash
# 方式 a：直接给环境变量
export TWINE_USERNAME=__token__
export TWINE_PASSWORD=<pypi-token>
export ZENODO_TOKEN=<zenodo-token>
bash publish_all.sh

# 方式 b：用加密凭据目录（不接触明文）
SFW_CREDS_DIR=/path/to/.secrets bash publish_all.sh
```
单独执行：
```bash
python3 run_with_creds.py python3 publish_pypi.py
python3 run_with_creds.py python3 publish_zenodo.py
```

## 发布内容与元数据
- PyPI：包名 `sfw-tcm-cognitive-engine` 1.0.0，Apache-2.0，Requires-Python >=3.8，纯库无依赖
- Zenodo：upload_type `software`，标题 `SFW-TCM Cognitive Engine v1.0: Ternary Syndrome Differentiation with Compatibility Conservation`，
  creator `q1z2q3-debug`，license `Apache-2.0`，关联 GitHub 分支，上传 `SFW_TCM_Cognitive_Engine_v1.zip`

## ⚠️ 不可逆提醒
- PyPI 同名同版本文件上传后不可覆盖（只能 yank，版本号永久占用）
- Zenodo publish 后记录公开、不可删除，更正需新建版本
- 建议先在 TestPyPI（`PYPI_UPLOAD_URL=https://test.pypi.org/legacy/`）演练

## 安全
- 套件**不含** `master.key` / `credentials.enc` / 任何 token
- 原始明文 `/data/inputs/pypi.txt` 未复制进任何交付包，用完建议删除
- 所有输出经脱敏，URL 内嵌凭据亦被替换
