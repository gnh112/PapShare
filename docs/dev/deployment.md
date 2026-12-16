# 部署与运维说明

本文档覆盖 PapperShare 的两种部署方式：**Docker Compose 一键部署**（推荐）与**传统主机部署**（Python + MySQL + Nginx），以及环境变量、验证清单、备份升级与常见问题。

## 1. 部署架构

```text
                     ┌─────────────────────────────┐
  浏览器 ── HTTP ──▶ │ Nginx (80)                  │
                     │  ├─ /            → 前端 dist │
                     │  ├─ /api/        → 后端 8000  │
                     │  └─ /uploads/    → 后端 8000  │
                     └──────────┬──────────────────┘
                                │
                     ┌──────────▼──────────┐       ┌──────────────────────┐
                     │ 后端 FastAPI/Uvicorn │──────▶│ MySQL 8.0 (3306)     │
                     │ 端口 8000            │       │ 数据库 pappershare    │
                     └──────────┬──────────┘       └──────────────────────┘
                                │ 读写上传文件
                     ┌──────────▼──────────┐
                     │ backend/uploads/     │
                     │ (Docker: uploads_data)│
                     └──────────────────────┘
```

- 前端 `src/api/request.js` 的 `baseURL` 固定为 `/api`，因此生产环境必须通过 Nginx 同源反向代理 `/api/` 与 `/uploads/` 到后端（此时不受后端 CORS 白名单限制）。
- 上传文件落盘在后端本地目录，**容器/主机迁移时需一并迁移或挂载数据卷**。
- 文件上传上限 100MB，Nginx 配置中需设置 `client_max_body_size 100m;`（部署配置已包含）。

## 2. 环境要求

| 组件 | 版本要求 | 说明 |
| --- | --- | --- |
| Python | 3.11+（已在 3.13 验证） | 仅传统主机部署需要 |
| Node.js | `^22.18.0 \|\| >=24.12.0`（已在 22.23.2 验证） | 仅传统主机部署构建前端需要 |
| MySQL | 8.0+ | 字符集 utf8mb4 |
| Nginx | 1.20+ | 传统主机部署；Docker 方案已内置 |
| Docker / Docker Compose | Docker 24+、Compose v2 | Docker 方案需要 |

## 3. 方案一：Docker Compose 一键部署

仓库根目录提供 `docker-compose.yml`，包含三个服务：

| 服务 | 镜像/构建 | 说明 |
| --- | --- | --- |
| `mysql` | `mysql:8.0` | 自动创建数据库 `pappershare` 与账号 `pappershare`，数据卷 `mysql_data` |
| `backend` | `deploy/Dockerfile.backend` | Python 3.12 + uvicorn，启动时自动建表，上传目录使用数据卷 `uploads_data` |
| `frontend` | `deploy/Dockerfile.frontend` | 多阶段构建：Node 22 构建 `dist` → Nginx 1.27 托管并反向代理后端 |

### 3.1 部署步骤

```powershell
# 1. 进入项目根目录（确认 Docker Desktop / Docker 守护进程已启动）
cd PapperShare

# 2. 准备环境变量（必做：修改密码与密钥）
Copy-Item .env.example .env
notepad .env

# 3. 构建并启动
docker compose up -d --build

# 4. 查看状态（等待 mysql/backend 变为 healthy、frontend 启动）
docker compose ps

# 5. 查看日志
docker compose logs -f backend
```

`.env` 关键变量：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MYSQL_ROOT_PASSWORD` | `pappershare_root_change_me` | **生产必改**，MySQL root 密码 |
| `MYSQL_PASSWORD` | `pappershare123` | **生产必改**，业务账号 `pappershare` 密码；请勿包含 `@ : / ? #` 等 URL 特殊字符（会拼入连接串） |
| `JWT_SECRET_KEY` | 示例值 | **生产必改**，JWT 签名密钥，建议 32 位以上随机串 |
| `JWT_EXPIRE_HOURS` | `24` | Token 有效期（小时） |
| `JWT_ALGORITHM` | `HS256` | JWT 算法 |
| `SERVER_BASE_URL` | `http://localhost` | 对外访问地址 |
| `WEB_PORT` | `80` | 宿主机映射的 Nginx 端口（被占用时可改为如 `8080`） |

启动完成后访问：`http://localhost`（或 `http://localhost:<WEB_PORT>`）。

### 3.2 初始化管理员

容器内数据库名为 `pappershare`，注册账号后执行 SQL 提升为管理员：

```powershell
# 进入 MySQL 容器（按提示输入 .env 中的 MYSQL_ROOT_PASSWORD）
docker compose exec mysql mysql -uroot -p pappershare

mysql> UPDATE users SET role = 'admin' WHERE username = '你的账号';
mysql> exit
```

然后重新登录前端，访问 `/admin/audit`、`/admin/users`。

### 3.3 常用运维命令

```powershell
docker compose ps                    # 查看服务状态
docker compose logs -f --tail 100    # 查看日志
docker compose restart backend       # 重启后端
docker compose down                  # 停止并移除容器（保留数据卷）
docker compose up -d --build         # 拉取代码后重建并启动（升级）
docker compose down -v               # 危险：连同 mysql_data、uploads_data 数据卷一起删除
```

- 数据持久化：数据库在 `mysql_data` 卷，上传文件在 `uploads_data` 卷；只要不执行 `down -v`，重建镜像不会丢失数据。
- 备份数据卷示例：
  ```bash
  docker run --rm -v pappershare_uploads_data:/data -v "$(pwd):/backup" alpine tar -czf /backup/uploads_data.tar.gz -C /data .
  docker run --rm -v pappershare_mysql_data:/data -v "$(pwd):/backup" alpine tar -czf /backup/mysql_data.tar.gz -C /data .
  ```
  （数据库更推荐逻辑备份：`docker compose exec mysql mysqldump -uroot -p --single-transaction --default-character-set=utf8mb4 pappershare > pappershare_backup.sql`）

### 3.4 说明与限制

- 首次启动时后端会等待 MySQL 健康检查通过后再启动，并自动建表；若后端日志出现连接失败，可稍等后 `docker compose restart backend`。
- 容器时区为默认 UTC，`create_time` 等字段由 Python `datetime.now()` 生成，如需东八区时间可在 compose 中为 backend 增加 `TZ=Asia/Shanghai`。
- 修改 `.env` 中的 `MYSQL_PASSWORD` 后，已有 `mysql_data` 卷里的账号密码不会自动更新；首次部署前确定好密码，或进入 MySQL 手动 `ALTER USER`。

## 4. 方案二：传统主机部署（手动）

以下以 Linux 服务器路径 `/opt/pappershare` 为例（Windows Server 步骤相同，注意 PowerShell 命令差异）。

### 4.1 初始化数据库

```bash
# 1. 编辑 deploy/init_mysql.sql，把示例密码 pappershare123 改为自己的强密码
# 2. 执行初始化（创建 pappershare 数据库与同名账号）
mysql -uroot -p < deploy/init_mysql.sql
```

- 建表无需手动执行：后端首次启动会自动 `create_all` 创建 9 张表。
- PyMySQL 连接 MySQL 8 默认认证插件 `caching_sha2_password` 需要 `cryptography`，已加入 `backend/requirements.txt`。

### 4.2 部署后端

```bash
cd /opt/pappershare/backend

python3 -m venv .venv
source .venv/bin/activate              # Windows: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

cp .env.example .env                   # Windows: Copy-Item .env.example .env
vi .env                                # 修改 DATABASE_URL / JWT_SECRET_KEY 等
```

`backend/.env` 示例：

```dotenv
DATABASE_URL=mysql+pymysql://pappershare:你的数据库密码@127.0.0.1:3306/pappershare?charset=utf8mb4
SERVER_BASE_URL=http://你的服务器地址
JWT_SECRET_KEY=请替换为至少32位的随机字符串
JWT_EXPIRE_HOURS=24
JWT_ALGORITHM=HS256
```

先手动验证启动：

```bash
# 必须在 backend 目录下执行（uploads 相对路径依赖工作目录）
uvicorn app.main:app --host 127.0.0.1 --port 8000
# 另开终端验证：curl http://127.0.0.1:8000/  → {"message":"gnh"}
```

生产环境建议用 systemd 守护（`/etc/systemd/system/pappershare-backend.service`）：

```ini
[Unit]
Description=PapperShare Backend (FastAPI)
After=network.target mysql.service

[Service]
WorkingDirectory=/opt/pappershare/backend
ExecStart=/opt/pappershare/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now pappershare-backend
systemctl status pappershare-backend
```

> 说明：`--workers` 多进程下每个进程都会执行 `create_all`（幂等建表），一般无影响；若使用 SQLite 做演示则请使用单 worker。
> 确保运行用户对 `backend/uploads/` 有读写权限，并将该目录纳入定期备份。

Windows 本机快速启动（PowerShell）：

```powershell
cd C:\path\to\PapperShare\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# 修改 .env 后启动
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4.3 构建前端

```bash
cd /opt/pappershare/frontend
npm ci
npm run build
```

构建产物位于 `frontend/dist/`。`.env.production` 中已配置 `VITE_API_BASE_URL=/api`；主请求封装使用相对路径 `/api`，由 Nginx 代理到后端。

### 4.4 配置 Nginx

```bash
# 复制配置模板到 Nginx 配置目录（路径按实际 Nginx 安装方式调整）
sudo cp /opt/pappershare/deploy/nginx.conf /etc/nginx/conf.d/pappershare.conf

# 编辑 root 为前端 dist 的绝对路径：
#   root /opt/pappershare/frontend/dist;
sudo vi /etc/nginx/conf.d/pappershare.conf

sudo nginx -t && sudo systemctl reload nginx
```

`deploy/nginx.conf` 已包含：

- `location /` → `try_files $uri $uri/ /index.html;`（History 路由刷新不 404）
- `location ^~ /api/` → `proxy_pass http://127.0.0.1:8000;`（保留 `/api` 前缀）
- `location ^~ /uploads/` → `proxy_pass http://127.0.0.1:8000;`
- `client_max_body_size 100m;`（与后端 100MB 上传上限一致）
- 静态资源（js/css/图片等）7 天缓存

> 若 Nginx 与后端不在同一台机器，把 `127.0.0.1:8000` 改为后端内网地址，并注意后端需监听 `0.0.0.0`。

### 4.5 设置管理员

```sql
-- 先用前端注册一个账号，再执行：
UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';
```

## 5. 环境变量速查

### 后端变量（`backend/.env`，模板 `backend/.env.example`）

| 变量 | 必填 | 示例 | 说明 |
| --- | --- | --- | --- |
| `DATABASE_URL` | 是 | `mysql+pymysql://pappershare:密码@127.0.0.1:3306/pappershare?charset=utf8mb4` | SQLAlchemy 连接串 |
| `SERVER_BASE_URL` | 是 | `http://127.0.0.1:8000` | 服务基础地址（当前仅配置项，代码未直接引用） |
| `JWT_SECRET_KEY` | 是 | 随机长字符串 | JWT 签名密钥 |
| `JWT_EXPIRE_HOURS` | 是 | `24` | Token 有效期（小时） |
| `JWT_ALGORITHM` | 是 | `HS256` | JWT 算法 |

### Compose 变量（根目录 `.env`，模板 `.env.example`）

见 3.1 节表格；Compose 会把这些值注入 `mysql` / `backend` 服务，并配置前端端口。

## 6. 部署验证清单

部署完成后逐项确认：

- [ ] `docker compose ps` 三个服务均为 Up（mysql、backend 为 healthy）或 `systemctl status pappershare-backend` 为 active
- [ ] 后端探活（直连）：`curl http://127.0.0.1:8000/` 返回 `{"message":"gnh"}`
- [ ] 经 Nginx 访问接口：`curl http://<域名或IP>/api/wallpapers` 返回 `{"code":200,"message":"请求成功","data":{"items":[],"total":0}}`
- [ ] 浏览器访问 `http://<域名或IP>/` 能打开前端首页；在 `/search` 等子路由刷新不出现 404
- [ ] 注册 → 登录成功；刷新页面登录态保持；未登录访问 `/upload` 会跳转 `/login`
- [ ] 上传一张图片（<100MB，jpg/png 等白名单后缀），提示上传成功；管理员界面可见并可通过审核
- [ ] 审核通过后首页可见，图片通过 `/uploads/...` 正常加载（不是 404）
- [ ] 执行管理员 SQL 后重新登录可进入 `/admin/audit`、`/admin/users`
- [ ] 访问直接后端 `/docs` 可打开 Swagger（生产可关闭/仅内网）

## 7. 升级、备份与回滚

1. **升级前备份**：
   ```bash
   mysqldump -uroot -p --single-transaction --default-character-set=utf8mb4 pappershare > backup_$(date +%F).sql
   tar -czf uploads_$(date +%F).tar.gz -C backend uploads
   ```
2. **更新代码**：`git pull`（或拉取新镜像/标签）
3. **重建/重启**：
   - Docker：`docker compose up -d --build`
   - 主机：后端 `pip install -r requirements.txt` 后 `systemctl restart pappershare-backend`；前端 `npm ci && npm run build` 后无需重启 Nginx
4. **回滚**：切回上一个 Git tag/提交后重新构建；如涉及数据库结构变更（当前无迁移工具，手动 ALTER），使用升级前的 SQL 备份恢复并同时恢复 `uploads` 目录
5. **日常备份**：数据库每日逻辑备份；`backend/uploads/` 或 `uploads_data` 卷与数据库同周期备份

## 8. 生产安全建议

- 修改 `.env` 中所有默认密码与 `JWT_SECRET_KEY`，`.env` 不提交 Git、不对外泄露
- 使用 HTTPS（在 Nginx 配置证书并 301 跳转 80 → 443）；登录密码为明文提交，必须依赖 HTTPS
- 防火墙仅开放 80/443；MySQL 3306 与后端 8000 仅监听内网/本机
- 及时修改默认管理员密码，避免使用弱密码
- 生产环境如不需要在线接口文档，可在 Nginx 层禁止访问后端 `/docs`、`/redoc`、`/openapi.json`（当前 Nginx 配置本就只代理 `/api/`、`/uploads/`，不暴露 `/docs`）
- `POST /api/files/upload` 当前无鉴权且只校验后缀，若公网暴露建议在 Nginx 层限制该路径来源或后续补充鉴权
- 若前后端跨域部署（不同域名），需在 `backend/app/main.py` 的 `origins` 中加入实际前端地址并同步调整 `allow_credentials`

## 9. 本次部署验证记录

2026-12-16 在本机（Windows 11、Python 3.13.16、Node 22.23.2、MySQL 8.0 运行中）完成以下验证：

| 验证项 | 结果 |
| --- | --- |
| 新建虚拟环境 `pip install -r requirements-dev.txt`（含完整运行依赖） | 通过；补充 `python-multipart`（文件上传必需）与 `cryptography`（MySQL 8 认证必需）后无缺包 |
| `uvicorn app.main:app` 启动（临时 SQLite 连接串） | 启动成功，自动建表；`GET /`、`GET /api/wallpapers` 返回 200 |
| 冒烟链路：注册 → 登录 → `GET /api/user/me` | 全部 `code=200`，JWT 鉴权正常 |
| `pytest` | 31 passed |
| 前端 `npm ci` → `npm run build` | 构建成功，`dist/` 生成完整 |
| `docker compose config` | 语法与变量插值校验通过；本机 Docker 守护进程未启动，未执行容器构建/运行 |

> 首次手动部署时，如 MySQL 账号密码与示例不同，请以 `backend/.env` 中实际配置为准。