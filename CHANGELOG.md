# 变更记录

本文件记录 PapperShare 项目的功能、配置与文档变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本约定。

## [Unreleased] - 2026-12-16

### 新增

- 项目总览 `README.md`
- 后端开发说明 `backend/README.md`、环境变量模板 `backend/.env.example`、开发/测试依赖 `backend/requirements-dev.txt`
- 工程开发文档 `docs/README.md` 与 `docs/dev/`：
  - `architecture.md`（系统架构与核心流程）
  - `api.md`（30 个接口明细与数据结构）
  - `database.md`（9 张表结构与约束说明）
  - `backend-development.md`（后端分层与编码规范）
  - `frontend.md`（前端开发说明）
  - `testing.md`（测试说明与验证记录）
  - `git-workflow.md`（Git 协作规范）
  - `deployment.md`（部署与运维说明）
  - `faq.md`（常见问题与排错）
- 部署配置：
  - `docker-compose.yml`（MySQL + 后端 + 前端 Nginx 一键部署）
  - `deploy/Dockerfile.backend`、`deploy/Dockerfile.frontend`
  - `deploy/nginx.conf`（传统主机部署）、`deploy/nginx.docker.conf`（Docker Compose 部署）
  - `deploy/init_mysql.sql`（建库与建账号脚本）
  - 根目录 `.env.example`（Docker Compose 环境变量模板）
  - `frontend/.env.production`（生产构建环境变量）

### 修改

- `backend/requirements.txt` 补充运行必需依赖 `python-multipart`（表单/文件上传）与 `cryptography`（MySQL 8 认证）
- 统一项目命名与文件名称为 **PapperShare**：
  - `docs/PaperShare 详细设计说明书.docx` → `docs/PapperShare 详细设计说明书.docx`
  - `docs/PapperShare系统测试报告.docx` → `docs/PapperShare 系统测试报告.docx`
  - 项目根目录 `PapShare/` → `PapperShare/`（文档内容未做修改）

### 验证

- 全新虚拟环境安装依赖成功；`pytest` 31 条用例全部通过
- 临时 SQLite 配置启动后端成功，注册 → 登录 → 鉴权接口冒烟通过
- 前端 `npm ci` + `npm run build` 构建成功
- `docker compose config` 配置校验通过（本机未启动 Docker 守护进程，容器运行未实测）