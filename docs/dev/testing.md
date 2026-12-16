# 测试说明

后端单元测试使用 `pytest`，测试代码位于 `backend/tests/`；完整的测试计划、用例明细、缺陷记录见 [PapperShare 系统测试报告.docx](../PapperShare%20系统测试报告.docx)。

## 1. 环境准备

测试会导入 `app.config.settings`，而 `Settings` 要求 5 个环境变量必须存在，因此运行测试前需要保证 `backend/.env` 已创建（无需真实连接数据库，单元测试不会访问数据库）：

```powershell
cd backend

# 首次准备
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt     # 包含 -r requirements.txt + pytest + httpx
Copy-Item .env.example .env             # 保持默认值即可跑单元测试
```

`backend/pytest.ini` 已配置 `pythonpath = .`、`testpaths = tests`、`addopts = -v --tb=short`。

## 2. 运行方式

```powershell
# 在 backend/ 目录下运行全部测试
pytest

# 指定文件
pytest tests/test_jwt.py

# 指定用例（-k 按名称过滤）
pytest -k "password"

# 查看详细输出
pytest -vv
```

## 3. 现有测试用例

当前共 5 个测试文件、31 条用例，全部通过（2026-12-16 实测：`31 passed, 1 warning`）。

| 测试文件 | 被测对象 | 用例数 | 覆盖要点 |
| --- | --- | --- | --- |
| `tests/test_file_rules.py` | `app/config.py` 上传常量与文件名安全规则 | 7 | 图片后缀在白名单、危险后缀被拒绝、100MB 上限合理、`os.path.basename` 防目录穿越、后缀小写化、磁盘文件名唯一性 |
| `tests/test_jwt.py` | `app/utils/jwt.py` | 5 | 签发与解析、有效期配置 > 0、过期令牌抛 `ExpiredSignatureError`、签名篡改抛 `InvalidSignatureError`、错误密钥抛异常 |
| `tests/test_password.py` | `app/utils/password.py` | 5 | bcrypt 哈希格式（`$2b$`、60 位）、正确/错误密码校验、随机盐、空串可哈希（当前实现现状） |
| `tests/test_response.py` | `app/common/response.py` | 7 | `Response.success` / `Response.error` 默认值与自定义值、序列化、`PageResponse` 默认与带数据 |
| `tests/test_user_schema.py` | `app/schemas/user.py` | 7 | 注册/登录模型校验、邮箱可选、缺必填字段报错；固化 D-08 现状（空用户名/空昵称当前可通过） |

## 4. 已知缺陷与测试标记

测试文件头部以注释形式记录了与《PapperShare 系统测试报告》对应的已知缺陷，修改相关代码时请同步更新测试与文档：

| 编号 | 说明 | 关联测试 |
| --- | --- | --- |
| D-04 | 上传接口仅校验后缀，未校验文件真实格式（文件头可伪装） | `test_file_rules.py` 文件头注释 |
| D-08 | `UserRegister` 未对 `username`/`name` 做非空与长度校验，空串可通过 | `test_user_schema.py` 中 `test_empty_username_currently_accepted`、`test_empty_name_currently_accepted` 等 |

> 修复 D-08 时，应给 `UserRegister` 字段增加 `min_length` 等约束，并把 `test_user_schema.py` 中固化现状的用例改为断言 `pytest.raises(ValidationError)`，同时更新系统测试报告的《缺陷修复与回归记录》。

运行 `test_jwt.py` 时 PyJWT 会对测试中故意使用的短密钥输出一条 `InsecureKeyLengthWarning` 警告，属于预期现象，不影响测试结果；正式环境的 `JWT_SECRET_KEY` 应不少于 32 字节。

## 5. 测试覆盖缺口与建议

当前自动化测试集中在**纯函数与配置常量**的单元测试，尚未覆盖：

- 接口级/集成测试：可基于 FastAPI `TestClient`（`httpx` 已在开发依赖中）配合临时 SQLite 数据库覆盖注册→登录→上传→审核→列表主流程
- service 层分支：`auth_service`（账号不存在、密码错误、封禁）、`user_service`（原密码错误、新旧密码相同、关键词分页）
- 权限边界：非作者删除壁纸、非管理员访问审核接口、非壁纸作者置顶评论
- 文件上传接口的端到端校验（超限删除、非法后缀）

新增测试约定：

- 文件放在 `backend/tests/`，命名为 `test_<模块>.py`，测试类 `TestXxx`，函数 `test_xxx`
- 与业务缺陷相关的用例在 docstring 中写明缺陷编号
- 测试应可独立重复运行，不依赖顺序，不污染真实数据库与 `backend/uploads/`

## 6. 构建与冒烟验证记录

2026-12-16 在本地环境完成了部署前验证，供后续回归对照：

| 验证项 | 结果 |
| --- | --- |
| 全新虚拟环境执行 `pip install -r requirements-dev.txt` | 成功（fastapi 0.115.13、sqlalchemy 2.0.41、pymysql 1.1.1、python-multipart、cryptography 等安装正常） |
| `pytest` | 31 条用例全部通过 |
| 临时 SQLite 配置启动 `uvicorn app.main:app` | 启动成功，`GET /` 返回 `{"message":"gnh"}`，`GET /api/wallpapers` 返回 `code=200` |
| 接口冒烟：注册 → 登录 → 携带 token 访问 `/api/user/me` | 全部返回 `code=200`，用户信息与角色正确 |
| 前端 `npm ci` + `npm run build` | 构建成功，生成 `frontend/dist`（仅有 chunk 体积提示） |
| `docker compose config` | 配置语法校验通过（本机 Docker 守护进程未启动，容器构建/运行未实测） |