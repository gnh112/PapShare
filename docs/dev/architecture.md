# 系统架构与核心流程

## 1. 总体架构

PapperShare 采用前后端分离架构：Vue 3 单页应用负责界面与交互，FastAPI 提供 RESTful 接口，MySQL 存储业务数据，上传文件保存在后端本地磁盘 `backend/uploads/`。

```mermaid
flowchart LR
    U[浏览器] -->|HTTP| W[前端 Web 应用<br/>Vue 3 + Vite + Element Plus]
    W -->|/api/* 代理| B[后端服务<br/>FastAPI + Uvicorn]
    W -->|/uploads/* 图片| B
    B -->|SQLAlchemy + PyMySQL| DB[(MySQL 8.0<br/>pappershare)]
    B -->|读写文件| FS[(backend/uploads<br/>本地磁盘)]
```

- **开发环境**：浏览器访问 Vite Dev Server（`http://127.0.0.1:5173`），Vite 将 `/api`、`/uploads` 代理到 `http://127.0.0.1:8000`（见 `frontend/vite.config.js`）。
- **生产环境**：Nginx 托管 `frontend/dist` 静态文件，并把 `/api/`、`/uploads/` 反向代理到后端 `uvicorn`（见 `deploy/nginx.conf`、`deploy/nginx.docker.conf`）。

## 2. 后端分层

```text
backend/app/
├── main.py            入口：CORS、静态挂载（/uploads、/static）、注册路由与异常处理器
├── config.py          Settings（.env）+ 上传配置常量（ALLOWED_EXTENSIONS / MAX_FILE_SIZE / UPLOAD_DIR）
├── database.py        engine / SessionLocal / get_db() / Base（公共字段 id、create_time、update_time）
├── api/               路由层：接收参数、调用业务逻辑、返回统一响应
│   ├── auth.py        /api/auth      登录、注册
│   ├── user.py        /api/user      个人信息、密码、用户分页、浏览/下载记录
│   ├── wallpaper.py   /api/wallpapers 壁纸列表/详情/上传/删除/点赞/收藏/审核/标签/评论
│   └── files.py       /api/files     通用文件上传
├── service/           业务层：auth_service（登录/注册）、user_service（用户资料/密码/分页）
├── models/            ORM 模型：User、Wallpaper、Tag、Like、Favorite、BrowseHistory、DownloadHistory、Comment
├── schemas/           Pydantic 请求/响应模型
├── dependencies/      auth.py：oauth2_scheme、get_current_user、get_current_admin
├── common/            response.py（Response/PageResponse）、exception.py（BusinessException 与处理器）
└── utils/             jwt.py（签发/解析）、password.py（bcrypt 哈希/校验）
```

> 当前实现中 `auth`、`files`、`user` 多数逻辑走 `service/`，而 `wallpaper` 的业务逻辑主要写在 `api/wallpaper.py` 中；后续重构可将复杂逻辑下沉到 `service/`，接口路径与行为保持不变。

### 请求处理链路

```text
请求 → CORS 中间件 → 路由匹配 → Depends(get_db) / Depends(get_current_user|get_current_admin)
     → 路由/业务逻辑 → Response.success(...) 返回 {code, message, data}
异常 → BusinessException / HTTPException / RequestValidationError / Exception 专属处理器 → 统一 JSON
```

## 3. 认证与鉴权

### 3.1 注册与登录

1. `POST /api/auth/register`：校验用户名唯一 → `bcrypt` 加盐哈希密码 → 写入 `users`（`role='user'`、`status=1`）。
2. `POST /api/auth/login`：按用户名查询 → `bcrypt` 校验密码 → 校验 `status == 1` → 签发 JWT（payload 含 `user_id`、`exp`，算法 `JWT_ALGORITHM`，有效期 `JWT_EXPIRE_HOURS`）→ 返回 `{token, user}`。

```mermaid
sequenceDiagram
    participant C as 前端
    participant A as FastAPI
    participant D as MySQL
    C->>A: POST /api/auth/login {username, password}
    A->>D: 查询 users
    D-->>A: user 记录
    A->>A: bcrypt 校验 + 检查 status==1
    A-->>C: {code:200, data:{token, user}}
    C->>A: 后续请求 Header: Authorization: Bearer <token>
    A->>A: decode_access_token → payload.user_id
    A->>D: 查用户（不存在/被封禁 → 401）
    A-->>C: 业务响应
```

### 3.2 依赖注入

- `get_current_user`（`app/dependencies/auth.py`）：从 `Authorization: Bearer <token>` 解析 JWT，查用户并校验存在且 `status == 1`；否则抛出 HTTP 401。
- `get_current_admin`：在 `get_current_user` 基础上校验 `role == "admin"`，不满足抛出 `BusinessException(code=403)`。
- 前端在 `localStorage` 保存 `token` 与 `user`；`src/api/request.js` 自动附加 `Authorization` 头，遇到 HTTP 401 会清理登录态并跳转登录页。

## 4. 核心业务流程

### 4.1 上传与审核状态机

```mermaid
stateDiagram-v2
    [*] --> pending: POST /api/wallpapers 上传成功
    pending --> approved: PUT /api/wallpapers/admin/{id}/review?status=approved
    pending --> rejected: status=rejected（同时记录 reject_reason）
    approved --> [*]
    rejected --> [*]
```

- 上传时保存文件到 `backend/uploads/`，落库 `url` 与 `thumb_url` 相同（均为 `/uploads/{disk_name}`），初始 `status='pending'`；`tags` 为逗号分隔字符串，自动去重并关联 `tags` 表。
- 公开列表 `GET /api/wallpapers` 只返回 `status='approved'` 的壁纸；作者主页 `GET /api/wallpapers/user/{user_id}` 同样只返回已通过内容。
- 管理员审核队列 `GET /api/wallpapers/admin/pending` 按创建时间升序（先传先审），审核接口在 `app/api/wallpaper.py`。

### 4.2 浏览与下载

- `GET /api/wallpapers/{id}`（需登录）：`view_count + 1`，新增一条 `browse_histories` 记录，并返回壁纸详情及当前用户的 `liked` / `favorited` 状态。
- `GET /api/wallpapers/{id}/download`（需登录）：`download_count + 1`，新增一条 `download_histories` 记录，返回 `{url}` 由前端触发下载。
- 历史列表按记录 id 倒序返回；支持单条删除与全部清空。

### 4.3 点赞与收藏

- `POST /api/wallpapers/{id}/like`、`POST /api/wallpapers/{id}/favorite` 为**切换式**接口：已存在记录则删除并计数 -1，否则新增记录并计数 +1。
- `likes`、`favorites` 通过唯一约束 `(user_id, wallpaper_id)` 保证同一用户对同一壁纸只有一条记录。

### 4.4 评论

- 顶级评论 `parent_id IS NULL`，回复通过 `parent_id` 指向父评论，列表接口嵌套返回 `replies`。
- 排序：置顶（`is_pinned`）优先，其次按创建时间倒序。
- 置顶/取消置顶仅壁纸作者可操作；删除评论仅评论作者或管理员可操作；删除父评论会级联删除其回复（ORM 关系 `cascade="all, delete-orphan"`）。

### 4.5 文件上传

- 通用上传 `POST /api/files/upload`：校验文件名、后缀白名单（图片 + 文档 + zip）、大小上限 100MB，按时间戳+随机串重命名落盘并返回访问 URL。
- 壁纸上传 `POST /api/wallpapers`：使用同一套后缀/大小规则，额外写入 `wallpapers` 表与标签关系。

## 5. 统一响应与异常处理

### 5.1 响应结构

```json
{ "code": 200, "message": "请求成功", "data": null }
```

- 成功：`Response.success(message, data)` → `code=200`
- 业务失败：`BusinessException(message, code)` → 处理器返回 **HTTP 200**，响应体 `{"code": <code>, "message": "...", "data": null}`（默认 `code=500`，无权限常用 `403`）
- HTTP 异常（如 401）：HTTP 状态码保持原值，响应体 `{"code": <status>, "message": <detail>, "data": null}`
- 参数校验失败：HTTP 422，`{"code": 422, "message": "请求参数校验错误", "data": null}`
- 未捕获异常：HTTP 500，`{"code": 500, "message": "服务器内部错误", "data": null}`

> 前端判断业务成功统一看响应体中的 `code === 200`（`src/api/request.js` 兼容 `0` 或 `200`）。

## 6. 数据存储

- 关系型数据：MySQL 8.0，共 9 张表，详见 [database.md](database.md)。
- 文件数据：`backend/uploads/`。容器部署时使用独立数据卷 `uploads_data` 持久化；主机部署需把该目录纳入备份。
- 初始化：应用启动时 `Base.metadata.create_all(bind=engine)` 自动建表，无迁移框架。

## 7. 与项目阶段文档的对应关系

- 需求与功能编号（FR01–FR09）：见 `docs/PapperShare 需求规格说明书.docx`
- 总体架构与模块划分：见 `docs/PapperShare 总体设计报告.docx`
- 审核状态机、关键算法与界面设计：见 `docs/PapperShare 详细设计说明书.docx`
- 测试策略与缺陷记录：见 `docs/PapperShare 系统测试报告.docx` 与 [testing.md](testing.md)