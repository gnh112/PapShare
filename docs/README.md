# PapperShare 文档索引

本目录包含两类文档：**项目阶段文档**（课程/评审用的 Word 文档）与 **工程开发文档**（面向开发、部署、维护的 Markdown 文档）。所有文档与新文件统一使用 **PapperShare** 作为项目名称。

## 1. 工程开发文档（docs/dev/）

| 文档 | 适用读者 | 内容 |
| --- | --- | --- |
| [deployment.md](dev/deployment.md) | 运维 / 全体开发 | 部署架构、Docker Compose 一键部署、传统主机部署、环境变量、验证清单、备份升级与排错 |
| [api.md](dev/api.md) | 前后端开发 | 接口约定、鉴权方式、统一响应格式、30 个接口明细、主要数据结构 |
| [database.md](dev/database.md) | 后端开发 | 9 张数据表字段与约束、ER 关系、状态枚举、初始化 SQL、迁移与备份建议 |
| [architecture.md](dev/architecture.md) | 全体开发 | 系统架构、后端分层、认证/上传审核/浏览下载/互动流程、错误处理机制 |
| [backend-development.md](dev/backend-development.md) | 后端开发 | 分层职责、统一响应与异常、路由顺序注意事项、新增接口步骤、代码风格 |
| [frontend.md](dev/frontend.md) | 前端开发 | 环境要求、目录结构、路由与权限守卫、状态管理、两套请求封装、构建与格式化 |
| [testing.md](dev/testing.md) | 全体开发 | 测试环境与运行方式、现有 31 条用例覆盖点、已知缺陷标记、新增测试建议 |
| [git-workflow.md](dev/git-workflow.md) | 全体开发 | 分支模型、提交信息规范、PR 流程、忽略文件说明、版本发布约定 |
| [faq.md](dev/faq.md) | 全体开发 | 启动、鉴权、上传、静态资源、构建部署等常见问题排查 |

## 2. 项目阶段文档（docs/ 根目录）

| 文件 | 说明 |
| --- | --- |
| [PapperShare 可行性分析报告.docx](PapperShare%20可行性分析报告.docx) | 技术、经济、操作、进度、市场可行性分析 |
| [PapperShare 项目开发计划书.docx](PapperShare%20项目开发计划书.docx) | 项目目标、范围、WBS、预算、风险与配置管理计划 |
| [PapperShare 项目甘特图.xml](PapperShare%20项目甘特图.xml) | 项目进度甘特图源文件 |
| [PapperShare 需求规格说明书.docx](PapperShare%20需求规格说明书.docx) | 用户角色、功能需求（FR01–FR09）、界面原型、外部接口与非功能需求 |
| [PapperShare 总体设计报告.docx](PapperShare%20总体设计报告.docx) | 总体架构、接口设计、数据结构设计、运行设计、测试计划、实现计划 |
| [PapperShare 详细设计说明书.docx](PapperShare%20详细设计说明书.docx) | 结构程序设计、审核状态机、界面与过程设计、关键算法、度量与文档控制 |
| [PapperShare 系统测试报告.docx](PapperShare%20系统测试报告.docx) | 测试计划、单元测试、白盒测试、集成测试、系统测试、缺陷修复与回归记录 |
| [PapperShare 用户手册.docx](PapperShare%20用户手册.docx) | 面向普通用户、创作者与管理员的系统操作说明（浏览、搜索、上传、互动、个人中心、管理后台） |
| `会议纪要/` | 可行性分析、SRS、总体设计、详细设计、编码实现与系统测试各阶段会议纪要 |
| `PapperShare-Logo/` | 项目 Logo 源文件（SVG）与各尺寸 PNG、favicon |

> 说明：`frontend/README.md` 为 Vite 脚手架生成的默认说明，前端开发请以 [dev/frontend.md](dev/frontend.md) 为准。

## 3. 部署相关文件（仓库根目录与 deploy/）

| 路径 | 说明 |
| --- | --- |
| [../README.md](../README.md) | 项目总览与快速开始 |
| [../CHANGELOG.md](../CHANGELOG.md) | 变更记录 |
| [../docker-compose.yml](../docker-compose.yml) | Docker Compose 编排（MySQL + 后端 + 前端 Nginx） |
| [../.env.example](../.env.example) | Docker Compose 环境变量模板 |
| [../deploy/Dockerfile.backend](../deploy/Dockerfile.backend) | 后端的 Python 镜像构建文件 |
| [../deploy/Dockerfile.frontend](../deploy/Dockerfile.frontend) | 前端构建 + Nginx 镜像构建文件 |
| [../deploy/nginx.conf](../deploy/nginx.conf) | 传统主机部署 Nginx 配置（反向代理 127.0.0.1:8000） |
| [../deploy/nginx.docker.conf](../deploy/nginx.docker.conf) | Docker Compose 部署 Nginx 配置（反向代理 backend:8000） |
| [../deploy/init_mysql.sql](../deploy/init_mysql.sql) | MySQL 建库与建账号脚本 |

## 4. 推荐阅读路径

- **新成员上手**：根目录 [README.md](../README.md) → [dev/deployment.md](dev/deployment.md)（本地启动章节）→ [dev/architecture.md](dev/architecture.md) → 所负责模块的文档（[dev/frontend.md](dev/frontend.md) 或 [dev/backend-development.md](dev/backend-development.md)）
- **联调接口**：先看 [dev/api.md](dev/api.md) 的「通用约定」，再查具体接口；也可直接访问运行中的 `/docs`
- **上线部署**：直接按 [dev/deployment.md](dev/deployment.md) 的验证清单逐项执行
- **遇到报错**：先查 [dev/faq.md](dev/faq.md)