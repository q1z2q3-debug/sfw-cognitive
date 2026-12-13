# 发布套件（PyPI / Zenodo）

与 `tcm/` 同属分支 `sfw-tcm-v1`。用于把 SFW-TCM v1.0 发布到 PyPI 与 Zenodo。

- `PUBLISH.md`：实况说明、网络限制、安全提醒、一键发布用法
- `dist/`：合规 wheel + sdist（可离线 pip 安装验证）
- `publish_pypi.py` / `publish_zenodo.py`：零第三方依赖的发布实现
- `run_with_creds.py`：加密凭据 → 内存环境变量 → 输出脱敏
- `publish_all.sh`：`bash publish_all.sh` 一键发布
- `SFW_TCM_Cognitive_Engine_v1.zip`：Zenodo 待上传归档

> 本目录**不含**任何 token 或密钥文件。凭据通过环境变量或 `SFW_CREDS_DIR` 提供。
> 沙箱网络白名单仅放行 GitHub，故 PyPI/Zenodo 上传需在可出网环境执行。
