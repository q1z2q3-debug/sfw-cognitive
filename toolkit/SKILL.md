# 技能复用：SFW 工程工作流

把已跑通的「加密凭据 → 内存环境变量 → 零依赖发布 → GitHub 分支同步」沉淀为配置驱动执行器。
**换项目只改 `job.json`，不改代码。**

## 触发场景
- 「加密保存环境变量」「用起来」「沙箱中直接推」
- 「同步 GitHub」「推分支」「发布」「给 zip」

## 一条命令
```bash
bash reuse.sh env        # 凭据链路自检（只报变量名与长度）
bash reuse.sh selftest   # 本地 mock 跑通 PyPI + Zenodo 全流程，不触网
bash reuse.sh build      # 标准库构 wheel + sdist（无需 setuptools/wheel/twine）
bash reuse.sh git        # 同步目录到指定分支，临时克隆用完即焚
bash reuse.sh pypi       # 发布 dist（零依赖 multipart，无需 twine）
bash reuse.sh zenodo     # draft → 上传 → publish（RDM/legacy 双兼容）
```
也可用 `python3 sfw_reuse.py <子命令> --job 别的配置.json`。

## 设计要点
| 能力 | 实现 |
|---|---|
| 凭据 | Fernet 加密落盘，仅注入子进程内存；输出与 URL 内嵌凭据自动脱敏 |
| 命令行 | 无明文 token；git remote 用后还原匿名 URL；临时目录即焚 |
| 构建 | 标准库直接产出 METADATA/WHEEL/RECORD 与 PKG-INFO 齐全的合规包 |
| 上传 | urllib multipart 自行实现，不依赖 twine |
| Zenodo | 自动探测 InvenioRDM `/api/records` 与 legacy `/api/deposit/depositions` |
| 分支同步 | 分支不存在自动新建；`git add -f` 绕过仓库 `dist/` 忽略规则 |

## 复用记录（已实跑）
1. `sfw-tcm-v1` 分支推送 `tcm/`（61 条目）→ `09806cc`
2. 发布套件 `publish-kit/` → `b3f8660`
3. 补推被忽略的 wheel/sdist → `9a37707`
4. 本工具包自身同步（自举验证）

## 边界
- 沙箱网络白名单仅放行 GitHub；PyPI/Zenodo 上传需在可出网环境执行
- PyPI 同名同版本不可覆盖；Zenodo publish 后公开不可删
- 套件不含任何 token 或密钥文件
