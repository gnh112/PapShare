# 后端开发说明与编码规范

技术栈：FastAPI 0.115 + SQLAlchemy 2.0 + Pydantic v2 + pydantic-settings + PyMySQL + bcrypt + PyJWT，数据库 MySQL 8.0。启动方式见 [backend/README.md](../../backend/README.md)。

## 1. 分层职责

| 目录/文件 | 职责 | 约定 |
| --- | --- | --- |
| `app/api/*.py` | 路由层：声明路径、接收并校验参数、获取 DB/当前用户依赖、返回 `Response` | 每个模块一个 `APIRouter`，带 `prefix` 与 `tags`；路由统一注册到 `app/api/__init__.py` 的 `/api` 前缀下 |
| `app/service/*.py` | 业务层：可复用的业务逻辑（登录/注册、用户资料、密码修改、用户分页） | 接收 `db: Session` 作为参数，失败抛 `BusinessException`；函数返回模型或数据，不直接拼 HTTP 响应 |
| `app/models/*.py` | ORM 模型：表结构、外键、关系、约束 | 继承 `app.database.Base`，使用 SQLAlchemy 2.0 `Mapped[...]` + `mapped_column(...)` 写法，字段带中文 `comment` |
| `app/schemas/*.py` | Pydantic 请求/响应模型 | 响应模型配置 `ConfigDict(from_attributes=True)`；命名：请求 `XxxCreate/XxxUpdate/XxxLogin`，响应 `XxxResponse` |
| `app/dependencies/auth.py` | 鉴权依赖 | `get_current_user`、`get_current_admin`；新接口需要登录/管理员时通过 `Depends(...)` 注入 |
| `app/common/response.py` | 统一响应模型 | 成功一律 `Response.success(message=..., data=...)` |
| `app/common/exception.py` | 业务异常与全局异常处理器 | 业务错误抛 `BusinessException(message, code)`；不要直接返回裸 dict 或 `HTTPException(200)` |
| `app/utils/*.py` | 无状态工具函数 | 如 JWT 签发/解析、bcrypt 哈希/校验 |
| `app/config.py` | 配置 | `settings` 读取 `backend/.env`；上传常量 `UPLOAD_DIR`、`MAX_FILE_SIZE`、`ALLOWED_EXTENSIONS` |

> 现状说明：`wallpaper.py` 中的业务逻辑目前直接写在路由函数内，`auth_service`/`user_service` 已下沉到 `service/`。新增或重构壁纸相关复杂逻辑时，建议放入 `app/service/` 并在路由中调用。

## 2. 接口开发约定

### 2.1 返回格式

```python
from app.common.response import Response

return Response.success()                                  # {"code":200,"message":"请求成功","data":null}
return Response.success(message="删除成功")
return Response.success(data={"items": items, "total": total})
```

分页统一返回 `{"items": [...], "total": total}`；用户列表使用 `PageResponse(list=[...], total=...)`，序列化后为 `{"list": [...], "total": ...}`。**不要混用这两种键名**，新增接口请沿用所属模块现有风格。

### 2.2 错误处理

```python
from app.common.exception import BusinessException

raise BusinessException(message="壁纸不存在")            # code 默认 500，HTTP 200
raise BusinessException(message="无权删除他人的壁纸", code=403)
```

- 业务错误：`BusinessException(message, code)` → HTTP 200 + 响应体 `code/message/data`
- 未登录/Token 失效：由 `get_current_user` 抛 `HTTPException(401)` → HTTP 401
- 参数缺失/类型错误：由 FastAPI 校验 → HTTP 422，统一消息 `请求参数校验错误`
- 未捕获异常：全局处理器兜底 → HTTP 500 `服务器内部错误`，具体异常不会回传前端（调试时查看后端控制台日志）

### 2.3 路由顺序（重要）

`app/api/wallpaper.py` 中存在动态路径 `/{wallpaper_id}`，所有静态子路径（如 `/mine`、`/favorites`、`/tags`、`/admin/pending`、`/admin/{wallpaper_id}/review`、`/user/{user_id}`）必须声明在 `/{wallpaper_id}` **之前**，否则会被当作 `wallpaper_id` 解析导致 422 或匹配错误。新增静态路径时请同样放在文件上部，并在注释中说明。

### 2.4 鉴权使用

```python
from fastapi import Depends
from app.dependencies.auth import get_current_admin, get_current_user
from app.models.user import User

@router.get("/xxx")
def xxx(current_user: User = Depends(get_current_user)):
    ...
```

- 仅需登录：`Depends(get_current_user)`
- 需管理员：`Depends(get_current_admin)`
- 资源归属校验（如仅作者可删除）在路由/业务内比较 `wp.user_id != current_user.id` 后抛 `BusinessException(code=403)`

### 2.5 新增一个接口的步骤

1. 在 `app/schemas/` 定义请求/响应模型（如需要）
2. 在 `app/service/` 实现业务逻辑（简单逻辑可先在路由内实现）
3. 在对应 `app/api/<module>.py` 添加路由函数，注入 `db: Session = Depends(get_db)` 和鉴权依赖
4. 注意静态路径放在动态路径之前
5. 补充 [api.md](api.md) 文档与 `tests/` 单元测试
6. 本地启动后用 `/docs` 或 curl 自测，更新 [CHANGELOG.md](../../CHANGELOG.md)

## 3. 数据模型规范

- 新表继承 `Base`，自动获得 `id`、`create_time`、`update_time` 公共字段，不要重复声明
- 外键统一 `ForeignKey("表名.id", ondelete="CASCADE")`（与现有模型保持一致）
- 需要唯一性的关联表使用 `__table_args__ = (UniqueConstraint("a", "b", name="uq_xxx"),)`
- 状态字段使用字符串枚举（如 `pending/approved/rejected`）时，在字段 `comment` 中写明取值
- 数据库结构变更需同步更新 [database.md](database.md)；当前无迁移工具，改表后需手动 `ALTER TABLE`（见 database.md 第 5 节）

## 4. 文件上传规范

- 后缀白名单与大小上限统一从 `app.config` 读取：`ALLOWED_EXTENSIONS`、`MAX_FILE_SIZE`、`UPLOAD_DIR`
- 原始文件名先取 `os.path.basename` 去掉路径部分，后缀转小写后校验
- 落盘文件名使用 `{毫秒时间戳}_{ uuid4().hex[:8] }{后缀}`，避免重名覆盖与目录穿越
- 保存后用 `os.path.getsize` 再校验真实大小，超限删除文件并抛业务异常
- 静态访问路径固定为 `/uploads/{disk_name}`

## 5. 代码风格

- 遵循 PEP 8，4 空格缩进，函数与变量 `snake_case`，类名 `CamelCase`，常量 `UPPER_SNAKE_CASE`
- 使用 `from app.xxx import ...` 绝对导入
- 类型注解：使用现代写法 `str | None`、`list[...]`、`Mapped[...]`
- 注释用中文，关键业务分支写清楚原因
- 提交前至少运行 `pytest`（见 [testing.md](testing.md)）
- 项目尚未配置 ruff/black 等后端格式化工具，如需统一风格可引入：
  ```powershell
  pip install ruff
  ruff check app tests
  ruff format app tests
  ```
  （引入后请把命令写入本节与 CI 流程）

## 6. 安全注意事项（开发时留意）

- `POST /api/files/upload` 当前无登录校验，仅做后缀与大小检查，未校验文件真实内容（Magic Number），生产环境建议仅内网开放或补充鉴权与内容校验
- 密码使用 bcrypt 加盐哈希存储，禁止明文落库或写日志
- JWT 密钥来自 `JWT_SECRET_KEY`，不要提交 `.env` 到仓库
- `main.py` 的 CORS `allow_origins` 目前固定为 `http://127.0.0.1:5173`；生产环境通过 Nginx 同源反向代理规避跨域，如需跨域访问请按部署域名修改
- 所有用户输入（标题、描述、评论、标签）均通过 ORM 参数化查询落库，避免拼接 SQL