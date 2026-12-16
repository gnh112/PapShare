# 常见问题与排错（FAQ）

## 启动与数据库

**Q1：启动后端报 `pydantic_core._pydantic_core.ValidationError`，提示 `DATABASE_URL` / `JWT_SECRET_KEY` 等字段缺失？**
`app/config.py` 的 `Settings` 要求 5 个环境变量全部存在。请在 `backend/` 下执行 `Copy-Item .env.example .env`（Linux：`cp .env.example .env`）并按本机环境修改 `.env`。

**Q2：导入 `app.main` 或上传接口报 `RuntimeError: Form data requires "python-multipart" to be installed.`？**
`python-multipart` 是 FastAPI 处理 `Form`/`File` 的必需依赖，已补充到 `backend/requirements.txt`。重新执行 `pip install -r requirements.txt` 即可。

**Q3：连接 MySQL 报 `cryptography package is required for sha256_password or caching_sha2_password auth methods`？**
MySQL 8 默认使用 `caching_sha2_password`，PyMySQL 需要 `cryptography`。已补充到 `backend/requirements.txt`，重新安装依赖即可。

**Q4：报 `Can't connect to MySQL server on '127.0.0.1'`（2003）或 `Access denied`（1045）？**
1. 确认 MySQL 服务已启动：`Get-Service MySQL80`（Windows）或 `systemctl status mysql`；
2. 确认 `pappershare` 数据库与账号已创建：执行 `deploy/init_mysql.sql`；
3. 核对 `backend/.env` 中 `DATABASE_URL` 的用户名、密码、端口（密码含 `@ : / ? #` 等字符需 URL 编码）；
4. 用命令行验证：`mysql -u pappershare -p pappershare`。

**Q5：启动后数据库里没有表？**
应用启动时执行 `Base.metadata.create_all(bind=engine)` 自动建表，前提是 `pappershare` 数据库已存在（`create_all` 不会创建数据库本身）。如仍无表，查看后端启动日志是否有数据库连接异常。

**Q6：启动报 `RuntimeError: Directory 'uploads' does not exist` 或上传后图片访问 404？**
后端必须在 `backend/` 目录下启动（`StaticFiles(directory="uploads")` 使用相对路径），且 `backend/uploads/` 目录存在、可写。

## 接口与鉴权

**Q7：接口返回 HTTP 200，但响应体是 `{"code":500,"message":"账号或密码错误"}`？**
这是项目约定的业务异常格式（`BusinessException` 统一返回 HTTP 200 + 业务 `code`）。前端 `src/api/request.js` 会判断响应体 `code` 是否为 200/0 并弹出 `message`。排查时请以响应体 `code` 为准。

**Q8：请求返回 401 `登录已失效,请重新登录` 或 `账户已被封禁!`？**
- Token 过期：`JWT_EXPIRE_HOURS` 到期后需重新登录；
- 修改过 `JWT_SECRET_KEY`：旧 token 全部失效，重新登录；
- 用户 `status` 字段为 0：在数据库中改为 1。

**Q9：登录成功但进不了 `/admin/audit`，或调用管理接口返回 `code=403 无权限访问`？**
注册账号默认 `role='user'`，系统没有提升角色的接口。执行：
```sql
UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';
```
然后**退出重新登录**（前端登录态与角色缓存在 `localStorage` 的 `user` 中）。

**Q10：返回 422 `{"code":422,"message":"请求参数校验错误"}`？**
请求体/查询参数缺失或类型不符。常见情况：
- `PUT /api/wallpapers/admin/{id}/review` 的 `status`、`reject_reason` 是 **query 参数**，不是 JSON body；
- `PUT /api/user/me` 必须携带 `name`；
- 路径参数（如 `wallpaper_id`）传了非数字。

**Q11：上传文件提示 `不支持的文件后缀:.xxx` 或 `文件大小不能超过100MB`？**
后端白名单：`.jpg .jpeg .png .gif .webp .pdf .doc .docx .xls .xlsx .zip`（后缀大小写不敏感）；单文件上限 100MB。检查 `backend/app/config.py` 的 `ALLOWED_EXTENSIONS` 与 `MAX_FILE_SIZE`。

**Q12：为什么点赞/收藏接口返回 `data: null`，没有最新计数？**
点赞、收藏为切换式接口，只返回 `message`（如 `点赞成功` / `已取消点赞`）。重新请求壁纸列表或详情即可获得最新 `like_count` / `favorite_count` / `liked` / `favorited`。

**Q13：访问壁纸详情接口提示 401，但列表接口正常？**
`GET /api/wallpapers/{id}` 在代码中要求登录（用于写入浏览记录与返回个人点赞收藏状态），属于当前设计行为。

## 前端开发

**Q14：`npm install` / `npm run dev` 报 Node 版本不满足？**
`package.json` 要求 `node ^22.18.0 || >=24.12.0`，请升级 Node 后重试：`node --version` 检查当前版本。

**Q15：前端页面能打开，但请求全部 404 或提示"网络异常,请检查后端服务"？**
1. 确认后端已在 `http://127.0.0.1:8000` 启动；
2. 确认通过 `npm run dev` 的 Vite 开发服务器访问（`http://127.0.0.1:5173`），由其代理 `/api`、`/uploads` 到后端；不要直接双击打开 `index.html`；
3. `vite.config.js` 中代理**不能**做 rewrite：后端路由本身带 `/api` 前缀。

**Q16：生产环境刷新 `/wallpaper/1` 等子路由出现 Nginx 404？**
History 路由需要 Nginx 配置 `try_files $uri $uri/ /index.html;`，请直接使用 `deploy/nginx.conf` 或 `deploy/nginx.docker.conf`。

**Q17：生产环境页面能打开，但接口 404 或图片不显示？**
Nginx 需把 `/api/` 和 `/uploads/` 反代到后端 8000 端口。检查 `deploy/nginx.conf` 的 `location ^~ /api/`、`location ^~ /uploads/` 是否被删除或 `root` 路径配置错误。

**Q18：`npm run build` 提示 `Some chunks are larger than 500 kB`？**
Element Plus 全量引入导致的体积提示，构建仍然成功，不影响部署。需要优化时可做路由懒加载（当前路由已使用动态 import）或按需引入。

**Q19：`src/utils/request.js` 和 `src/api/request.js` 有什么区别？**
`src/api/request.js` 是当前主用封装（`baseURL: '/api'`、自动解包统一响应、401 自动跳登录）；`src/utils/request.js` 是旧封装（`baseURL: import.meta.env.VITE_API_BASE_URL`），目前没有模块引用，新代码请统一使用 `src/api/request.js`。

**Q20：`localStorage` 中 `user` 和 `userInfo` 两个键的问题？**
`stores/user.js` 与路由守卫使用 `token`、`user`；`src/utils/auth.js` 使用 `token`、`userInfo`。当前主流程不经过 `utils/auth.js`，请勿混用。

## 构建与部署

**Q21：上传大文件时 Nginx 返回 `413 Request Entity Too Large`？**
Nginx 的 `client_max_body_size` 默认仅 1m，部署配置中已设置为 `100m`；自定义 Nginx 配置时请保持一致并 reload。

**Q22：执行 `docker compose up` 报 `failed to connect to the docker API ... dockerDesktopLinuxEngine`？**
Docker 守护进程未启动。Windows 请先启动 Docker Desktop，等待其运行后再执行 `docker compose up -d --build`。

**Q23：Docker Compose 中 backend 反复重启或连接 MySQL 失败？**
1. `docker compose logs backend` 查看错误；
2. 确认 `.env` 的 `MYSQL_PASSWORD` 不含 URL 特殊字符（`@ : / ? #`），否则 DATABASE_URL 解析错误；
3. 首次启动 MySQL 初始化需要 30 秒左右，backend 配置了 `depends_on: condition: service_healthy`，若 MySQL 健康检查一直失败，执行 `docker compose logs mysql` 排查；
4. 修改过 `MYSQL_PASSWORD` 但保留了旧 `mysql_data` 卷时，卷内密码不会自动更新，需要进入 MySQL 手动改密或删除卷重新初始化（`docker compose down -v` 会清空数据，慎用）。

**Q24：执行 `docker compose config` 输出里的服务名/网络名是什么？**
compose 文件顶部固定了 `name: pappershare`，数据卷名固定为 `pappershare_mysql_data`、`pappershare_uploads_data`，不随所在目录名变化。

## 测试

**Q25：`pytest` 收集用例时报错 `ValidationError`？**
测试会导入 `app.config.settings`，需要 `backend/.env` 存在（不要求连上数据库）。按 `docs/dev/testing.md` 第 1 节准备 `.env` 即可。

**Q26：运行 `test_jwt.py` 出现 `InsecureKeyLengthWarning`？**
测试中故意使用短密钥验证错误密钥分支，PyJWT 发出的提示，不影响结果。正式环境 `JWT_SECRET_KEY` 请使用不少于 32 字节的随机串。

更多部署步骤见 [deployment.md](deployment.md)，接口细节见 [api.md](api.md)。