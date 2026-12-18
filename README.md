# PapperShare

PapperShare 是一个前后端分离的壁纸分享平台：用户可浏览、搜索、上传、点赞、收藏、下载壁纸并参与评论；管理员可审核上传内容、查看用户列表。

## 功能概览

- **用户端**：壁纸瀑布流/列表、关键词搜索（标题/描述/标签/作者）、排序（最新/点赞/收藏）、壁纸详情、上传壁纸、点赞、收藏、评论与回复（壁纸作者可置顶）、浏览记录、下载记录、个人中心
- **管理端**：待审核壁纸队列、审核通过/拒绝（可填写拒绝原因）、用户列表查询
- **文件能力**：通用文件上传（后缀白名单 + 100MB 上限）、静态资源访问

## 技术栈

| 层次 | 技术 |
| --- | --- |
| 前端 | Vue 3.5、Vite 8、Vue Router 5、Pinia、Element Plus、Axios、Prettier |
| 后端 | Python、FastAPI 0.115、SQLAlchemy 2.0、Pydantic v2 / pydantic-settings、PyMySQL、bcrypt、PyJWT |
| 数据库 | MySQL 8.0（字符集 utf8mb4） |
| 部署 | Nginx、Docker / Docker Compose（可选） |

## 目录结构

```text
PapperShare/
├── README.md                  # 项目总览（本文件）
├── CHANGELOG.md               # 变更记录
├── docker-compose.yml         # Docker Compose 一键部署编排
├── .env.example               # Docker Compose 环境变量模板
├── backend/                   # FastAPI 后端
│   ├── README.md              # 后端开发说明
│   ├── .env.example           # 后端环境变量模板
│   ├── requirements.txt       # 运行依赖
│   ├── requirements-dev.txt   # 开发/测试依赖
│   ├── pytest.ini             # pytest 配置
│   ├── app/                   # 应用代码（api/service/models/schemas 等）
│   ├── tests/                 # 单元测试
│   └── uploads/               # 上传文件存储目录（运行时数据）
├── frontend/                  # Vue 3 前端
│   ├── src/                   # 源码（api/components/layouts/router/stores/views 等）
│   ├── vite.config.js         # Vite 配置（含开发代理）
│   ├── .env.development       # 开发环境变量
│   ├── .env.production        # 生产环境变量
│   └── package.json
├── deploy/                    # 部署配置
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   ├── nginx.conf             # 传统主机部署 Nginx 配置
│   ├── nginx.docker.conf      # Docker Compose 部署 Nginx 配置
│   └── init_mysql.sql         # MySQL 初始化脚本
└── docs/                      # 项目文档
    ├── README.md              # 文档索引
    ├── dev/                   # 工程开发文档
    └── *.docx                 # 项目阶段文档（可行性/需求/设计/测试等）
```

## 快速开始（本地开发）

### 环境要求

- Python 3.11+（已在 3.13 验证）
- Node.js `^22.18.0 || >=24.12.0`（已在 22.23.2 验证）
- MySQL 8.0（已启动）

### 1. 初始化数据库

使用 root 账号执行初始化脚本（会创建 `pappershare` 数据库与同名账号，默认密码 `pappershare123`，请按需修改）：

```powershell
cmd /c "mysql -uroot -p < deploy\init_mysql.sql"
```

（在 Git Bash / Linux 终端中可执行 `mysql -uroot -p < deploy/init_mysql.sql`；也可以登录 MySQL 客户端后执行 `source deploy/init_mysql.sql;`）

### 2. 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # 然后按本机情况修改 .env
uvicorn app.main:app --reload --port 8000
```

> 必须在 `backend/` 目录下启动（`uploads` 目录与静态挂载使用相对路径）。
> 首次启动会自动建表；Swagger 接口文档：<http://127.0.0.1:8000/docs>，Redoc：<http://127.0.0.1:8000/redoc>。

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>。开发服务器已把 `/api`、`/uploads` 代理到 `http://127.0.0.1:8000`。

### 4. 设置管理员

系统注册的账号默认角色为 `user`，管理员需在数据库中手动提升：

```sql
UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';
```

重新登录后即可访问 `/admin/audit`（审核）与 `/admin/users`（用户管理）。

## 配置说明

后端配置位于 `backend/.env`（模板见 `backend/.env.example`）：

| 变量 | 必填 | 示例 | 说明 |
| --- | --- | --- | --- |
| `DATABASE_URL` | 是 | `mysql+pymysql://pappershare:pappershare123@127.0.0.1:3306/pappershare?charset=utf8mb4` | SQLAlchemy 数据库连接串 |
| `SERVER_BASE_URL` | 是 | `http://127.0.0.1:8000` | 服务对外基础地址（当前代码仅保留配置项） |
| `JWT_SECRET_KEY` | 是 | 32 位以上随机字符串 | JWT 签名密钥，生产环境务必更换 |
| `JWT_EXPIRE_HOURS` | 是 | `24` | JWT 有效期（小时） |
| `JWT_ALGORITHM` | 是 | `HS256` | JWT 签名算法 |

前端配置：开发环境 `.env.development` 中 `VITE_API_BASE_URL=http://127.0.0.1:8000`（供 `src/utils/request.js` 使用）；主请求封装 `src/api/request.js` 的 `baseURL` 为 `/api`，依赖 Vite 代理或 Nginx 反向代理。生产环境 `.env.production` 中 `VITE_API_BASE_URL=/api`。

## 生产部署

### 方式一：Docker Compose 一键部署

```powershell
Copy-Item .env.example .env   # 修改 MYSQL_ROOT_PASSWORD、MYSQL_PASSWORD、JWT_SECRET_KEY 等
docker compose up -d --build
```

启动后访问 `http://localhost`（或 `.env` 中 `WEB_PORT` 指定的端口）。

### 方式二：传统主机部署

后端 `uvicorn` + MySQL + 前端 `npm run build` + Nginx 托管 `dist` 并反向代理 `/api`、`/uploads`。

完整步骤、验证清单与排错见 [docs/dev/deployment.md](docs/dev/deployment.md)。

## 文档索引

| 文档 | 说明 |
| --- | --- |
| [docs/README.md](docs/README.md) | 文档总索引与阅读路径 |
| [docs/PapperShare 用户手册.docx](docs/PapperShare%20用户手册.docx) | 用户操作手册（浏览、搜索、上传、互动、个人中心、管理后台） |
| [docs/dev/deployment.md](docs/dev/deployment.md) | 部署与运维说明（Docker Compose / 传统部署 / 验证清单） |
| [docs/dev/api.md](docs/dev/api.md) | REST API 接口文档（30 个接口） |
| [docs/dev/database.md](docs/dev/database.md) | 数据库表结构与约束说明 |
| [docs/dev/architecture.md](docs/dev/architecture.md) | 系统架构与核心业务流程 |
| [docs/dev/backend-development.md](docs/dev/backend-development.md) | 后端分层约定与编码规范 |
| [docs/dev/frontend.md](docs/dev/frontend.md) | 前端开发说明（路由、状态、请求封装、构建） |
| [docs/dev/testing.md](docs/dev/testing.md) | 测试说明（如何运行、现有用例、已知缺陷） |
| [docs/dev/git-workflow.md](docs/dev/git-workflow.md) | Git 协作规范与提交约定 |
| [docs/dev/faq.md](docs/dev/faq.md) | 常见问题与排错 |
| [CHANGELOG.md](CHANGELOG.md) | 变更记录 |
| [backend/README.md](backend/README.md) | 后端启动与开发速查 |