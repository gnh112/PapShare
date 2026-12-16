# Git 协作规范

## 1. 仓库与分支

- 默认主干分支：`master`（远程 `origin`）
- 远程仓库地址若在 GitHub 上重命名，请在本地同步：
  ```powershell
  git remote set-url origin <新的仓库地址>
  ```
- 分支命名建议：

| 分支 | 用途 | 示例 |
| --- | --- | --- |
| `master` | 可发布、可部署的稳定代码，禁止直接推送大改动 | - |
| `feature/<模块>-<简述>` | 新功能 | `feature/wallpaper-comment-pin` |
| `fix/<issue或简述>` | 缺陷修复 | `fix/upload-ext-case` |
| `docs/<简述>` | 文档补充 | `docs/dev-guide` |
| `refactor/<简述>` | 重构（不改接口行为） | `refactor/wallpaper-service` |

常规流程：从 `master` 拉功能分支开发 → 本地自测（`pytest`、`npm run build`）→ 推送并创建 Pull Request → 至少一名成员 Review → 合并回 `master`，合并后删除功能分支。

```powershell
git checkout master
git pull
git checkout -b feature/xxx
# ...开发与提交...
git push -u origin feature/xxx
```

## 2. 提交信息规范

推荐使用 Conventional Commits 风格，格式：`<type>(<scope>): <简述>`。

| type | 说明 |
| --- | --- |
| `feat` | 新功能 |
| `fix` | 修复缺陷 |
| `docs` | 仅文档变更 |
| `refactor` | 重构（非新功能、非修复） |
| `style` | 代码格式调整（不影响逻辑） |
| `test` | 测试相关 |
| `chore` | 构建、依赖、配置、脚手架等杂项 |
| `rename` | 文件/目录重命名（不修改内容） |

示例：

```text
feat(wallpaper): 支持按标签名称搜索壁纸
fix(auth): 封禁用户登录时返回业务错误
docs(deploy): 补充 Docker Compose 部署说明
chore(deps): 后端依赖补充 python-multipart 与 cryptography
```

避免使用 `1`、`测试`、`测试2` 这类无法表达变更内容的提交信息；一次提交只做一件事，提交前确认无敏感信息（`.env`、真实密码、个人 token）。

## 3. 忽略文件说明

- 根目录 `.gitignore`：`.venv/`、`__pycache__/`、`*.pyc`、`.env`、`.idea/`
  - `.env` 已被忽略，环境变量模板使用 `.env.example` / `backend/.env.example`
- `frontend/.gitignore`（Vite 默认）：`node_modules`、`dist`、`dist-ssr`、`coverage`、`*.local`、`.vscode/*`（保留 `extensions.json`）等
- 当前仓库中 `backend/uploads/` 下的示例图片已被 Git 跟踪。上传目录属于运行时数据，建议后续执行以下命令将其移出版本控制（保留本地文件）：
  ```powershell
  git rm -r --cached backend/uploads
  # 并在根目录 .gitignore 追加 backend/uploads/
  ```
- 锁文件 `frontend/package-lock.json` 需要提交，保证依赖版本可复现

## 4. 文档与版本记录

- 接口、数据库结构、部署方式变更时，同步更新 `docs/dev/` 对应文档
- 每个合并到 `master` 的功能/修复在 [CHANGELOG.md](../../CHANGELOG.md) 的 `[Unreleased]` 下补充一条记录；发布时整理为版本条目并打 tag：
  ```powershell
  git tag -a v1.0.0 -m "PapperShare v1.0.0"
  git push origin v1.0.0
  ```
- 项目阶段 Word 文档（`docs/*.docx`）的版本变更按《项目开发计划书》配置管理计划执行，文件命名统一使用 `PapperShare` 前缀

## 5. 提交前自检清单

- [ ] 后端：`cd backend && pytest` 全部通过
- [ ] 前端：`cd frontend && npm run build` 构建成功
- [ ] 未提交 `.env`、密钥、本地上传文件等敏感/临时内容
- [ ] 新增接口/表结构已同步 `docs/dev/api.md`、`docs/dev/database.md`
- [ ] 提交信息符合规范，描述清楚改动原因