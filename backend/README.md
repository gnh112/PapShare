# PapperShare 后端

基于 FastAPI + SQLAlchemy 2.0 + MySQL 的 PapperShare 后端服务，提供用户认证、壁纸管理、审核、点赞收藏、评论、历史记录与文件上传接口。

## 环境要求

- Python 3.11+（已在 Python 3.13 验证）
- MySQL 8.0（字符集 utf8mb4）
- 依赖见 `requirements.txt`（已包含 `python-multipart` 与 `cryptography`，分别用于表单文件上传和 MySQL 8 的 `caching_sha2_password` 认证）

## 本地启动

```powershell
cd backend

# 1. 创建虚拟环境
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Linux/macOS: source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 准备环境变量
Copy-Item .env.example .env         # 按本机 MySQL 账号密码修改 DATABASE_URL

# 4. 初始化数据库（首次）
cmd /c "mysql -uroot -p < ..\deploy\init_mysql.sql"

# 5. 启动开发服务器
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动成功后：

- 根路径探活：<http://127.0.0.1:8000/> 返回 `{"message":"gnh"}`
- Swagger 文档：<http://127.0.0.1:8000/docs>
- Redoc：<http://127.0.0.1:8000/redoc>
- OpenAPI JSON：<http://127.0.0.1:8000/openapi.json>

> **工作目录注意**：必须在 `backend/` 目录下启动。`main.py` 中 `StaticFiles(directory="uploads")` 与 `os.makedirs("uploads")` 使用相对路径，且 `config.py` 通过 `BASE_DIR` 定位 `backend/.env` 和 `backend/uploads/`。

## 环境变量

配置文件：`backend/.env`（模板：`backend/.env.example`）。缺少任一必填变量时，`Settings` 会在启动时报 `ValidationError`。

| 变量 | 必填 | 示例 | 说明 |
| --- | --- | --- | --- |
| `DATABASE_URL` | 是 | `mysql+pymysql://pappershare:pappershare123@127.0.0.1:3306/pappershare?charset=utf8mb4` | SQLAlchemy 连接串；本地冒烟测试也可用 SQLite：`sqlite:///./pappershare.db` |
| `SERVER_BASE_URL` | 是 | `http://127.0.0.1:8000` | 服务基础地址（当前仅定义为配置项，业务代码未直接引用） |
| `JWT_SECRET_KEY` | 是 | 32 位以上随机字符串 | JWT 签名密钥，生产环境必须替换 |
| `JWT_EXPIRE_HOURS` | 是 | `24` | Token 有效期（小时） |
| `JWT_ALGORITHM` | 是 | `HS256` | JWT 签名算法 |

## 数据库初始化

- 首次启动时 `app/main.py` 会执行 `Base.metadata.create_all(bind=engine)` 自动建表（9 张表：`users`、`wallpapers`、`tags`、`wallpaper_tags`、`likes`、`favorites`、`browse_histories`、`download_histories`、`comments`）。
- `create_all` 只创建缺失的表，**不会**修改已有表结构；目前项目未接入 Alembic，字段变更需手动 `ALTER TABLE` 或重建表。详见 [docs/dev/database.md](../docs/dev/database.md)。
- 注册账号默认 `role='user'`。设为管理员：
  ```sql
  UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';
  ```

## 目录结构

```text
backend/
├── app/
│   ├── main.py               # FastAPI 入口：CORS、静态挂载、路由注册、异常处理器
│   ├── config.py             # Settings 环境变量、上传目录/大小/后缀白名单
│   ├── database.py           # engine、SessionLocal、get_db、Base（公共 id/create_time/update_time）
│   ├── api/                  # 路由层（auth / user / wallpaper / files）
│   ├── service/              # 业务层（auth_service / user_service）
│   ├── models/               # SQLAlchemy ORM 模型（user / wallpaper）
│   ├── schemas/              # Pydantic 请求/响应模型
│   ├── dependencies/         # 鉴权依赖 get_current_user / get_current_admin
│   ├── common/               # 统一响应 Response / PageResponse、异常与处理器
│   └── utils/                # jwt、password 工具
├── tests/                    # pytest 单元测试
├── uploads/                  # 上传文件落盘目录（运行时数据，需可写、需持久化）
├── requirements.txt          # 运行依赖
├── requirements-dev.txt      # 测试依赖（-r requirements.txt + pytest + httpx）
├── pytest.ini                # pytest 配置（pythonpath=. / testpaths=tests）
└── .env.example              # 环境变量模板
```

## 常用命令

```powershell
# 启动开发服务器
uvicorn app.main:app --reload --port 8000

# 运行全部单元测试（需要 backend/.env 存在）
pip install -r requirements-dev.txt
pytest

# 运行单个测试文件
pytest tests/test_jwt.py -v

# 导出 OpenAPI 契约（用于接口文档/前后端联调）
python -c "import json; from app.main import app; open('openapi.json','w',encoding='utf-8').write(json.dumps(app.openapi(), ensure_ascii=False, indent=2))"
```

## 上传与静态资源约定

- 允许后缀：`.jpg .jpeg .png .gif .webp .pdf .doc .docx .xls .xlsx .zip`
- 单文件上限：`MAX_FILE_SIZE = 100MB`
- 落盘文件名：`{毫秒时间戳}_{8位随机十六进制}{原后缀}`，保存在 `backend/uploads/`
- 访问地址：`/uploads/{disk_name}`（`main.py` 同时把 `uploads` 挂载到了 `/static`）
- 上传接口本身不做登录校验（`POST /api/files/upload`）；壁纸上传接口 `POST /api/wallpapers` 需要登录，且初始状态为 `pending`

## 相关文档

- 接口文档：[docs/dev/api.md](../docs/dev/api.md)
- 数据库设计：[docs/dev/database.md](../docs/dev/database.md)
- 架构说明：[docs/dev/architecture.md](../docs/dev/architecture.md)
- 开发规范：[docs/dev/backend-development.md](../docs/dev/backend-development.md)
- 测试说明：[docs/dev/testing.md](../docs/dev/testing.md)
- 部署说明：[docs/dev/deployment.md](../docs/dev/deployment.md)