# PapperShare API 接口文档

- 基础路径：`/api`（本地开发：`http://127.0.0.1:8000/api`）
- 在线文档：运行后端后访问 `/docs`（Swagger UI）、`/redoc`、`/openapi.json`
- 本文档与代码保持一致，共 30 个 `/api` 接口；根路径 `GET /` 返回 `{"message":"gnh"}` 用于探活

## 1. 通用约定

### 1.1 请求格式

- JSON 请求：`Content-Type: application/json`
- 文件/表单上传：`Content-Type: multipart/form-data`
- 时间字段为 ISO 8601 字符串（例如 `2026-12-16T10:00:00`，来自 Python `datetime.now()` 的本地时间）

### 1.2 鉴权方式

需要登录的接口在请求头携带登录返回的 JWT：

```http
Authorization: Bearer <token>
```

| 标记 | 含义 |
| --- | --- |
| 公开 | 无需登录 |
| 登录 | `Depends(get_current_user)`：token 有效且账号 `status == 1` |
| 管理员 | `Depends(get_current_admin)`：在登录基础上要求 `role == "admin"` |

### 1.3 统一响应体

```json
{ "code": 200, "message": "请求成功", "data": null }
```

| 场景 | HTTP 状态码 | 响应体 |
| --- | --- | --- |
| 成功 | 200 | `{"code": 200, "message": "请求成功", "data": ...}` |
| 业务异常 `BusinessException` | **200** | `{"code": exc.code, "message": "...", "data": null}`，`code` 默认 500，无权限常为 403 |
| HTTP 异常（如未登录/Token 失效 401） | 401 等 | `{"code": 401, "message": "登录已失效,请重新登录", "data": null}` |
| 参数校验失败 | 422 | `{"code": 422, "message": "请求参数校验错误", "data": null}` |
| 未捕获异常 | 500 | `{"code": 500, "message": "服务器内部错误", "data": null}` |

> 前端需同时判断 HTTP 状态码与响应体 `code`（业务失败也可能返回 HTTP 200）。

### 1.4 分页约定

项目内存在两种命名，请按接口区分：

- 全项目分页参数统一为 `page`（页码，从 1 开始）、`page_size`（每页条数）
- 壁纸列表/我的上传/收藏/审核/作者主页/评论，以及用户浏览下载历史均响应 `data: {items: [...], total: 0}`；用户列表响应 `data: {list: [...], total: 0}`

## 2. 接口总览

### 认证（`/api/auth`）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | 公开 | 账号密码登录，返回 token 与用户信息 |
| POST | `/api/auth/register` | 公开 | 注册普通用户（role=user） |

### 用户（`/api/user`）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/user/me` | 登录 | 获取当前登录用户信息 |
| PUT | `/api/user/me` | 登录 | 更新当前用户资料 |
| PUT | `/api/user/password` | 登录 | 修改密码 |
| GET | `/api/user/userpage` | 管理员 | 用户分页列表（支持关键词） |
| GET | `/api/user/history/browse` | 登录 | 浏览记录分页 |
| DELETE | `/api/user/history/browse/{wallpaper_id}` | 登录 | 删除某条浏览记录 |
| DELETE | `/api/user/history/browse` | 登录 | 清空浏览记录 |
| GET | `/api/user/history/download` | 登录 | 下载记录分页 |
| DELETE | `/api/user/history/download/{wallpaper_id}` | 登录 | 删除某条下载记录 |
| DELETE | `/api/user/history/download` | 登录 | 清空下载记录 |

### 壁纸（`/api/wallpapers`）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/wallpapers` | 公开 | 已通过壁纸分页列表，支持搜索与排序 |
| POST | `/api/wallpapers` | 登录 | 上传壁纸（multipart），初始待审核 |
| GET | `/api/wallpapers/mine` | 登录 | 我上传的壁纸（全部状态） |
| GET | `/api/wallpapers/favorites` | 登录 | 我收藏的壁纸 |
| GET | `/api/wallpapers/tags` | 公开 | 热门标签 |
| GET | `/api/wallpapers/user/{user_id}` | 公开 | 指定用户已通过的壁纸 |
| GET | `/api/wallpapers/{wallpaper_id}` | 登录 | 壁纸详情（浏览计数 + 记录浏览历史） |
| DELETE | `/api/wallpapers/{wallpaper_id}` | 登录（仅作者） | 删除自己的壁纸 |
| POST | `/api/wallpapers/{wallpaper_id}/like` | 登录 | 点赞/取消点赞（切换） |
| POST | `/api/wallpapers/{wallpaper_id}/favorite` | 登录 | 收藏/取消收藏（切换） |
| GET | `/api/wallpapers/{wallpaper_id}/download` | 登录 | 下载壁纸（计数 + 记录下载历史） |
| GET | `/api/wallpapers/{wallpaper_id}/comments` | 公开 | 评论列表（顶级评论，含嵌套回复） |
| POST | `/api/wallpapers/{wallpaper_id}/comments` | 登录 | 发表评论/回复 |
| POST | `/api/wallpapers/{wallpaper_id}/comments/{comment_id}/pin` | 登录（仅壁纸作者） | 置顶/取消置顶评论 |
| DELETE | `/api/wallpapers/comments/{comment_id}` | 登录（评论作者或管理员） | 删除评论 |
| GET | `/api/wallpapers/admin/pending` | 管理员 | 待审核壁纸列表 |
| PUT | `/api/wallpapers/admin/{wallpaper_id}/review` | 管理员 | 审核壁纸（通过/拒绝） |

### 文件（`/api/files`）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/files/upload` | 公开 | 通用文件上传（无登录校验） |

> 路由声明顺序提示：`/mine`、`/favorites`、`/tags`、`/admin/...` 等静态路径在代码中位于 `/{wallpaper_id}` 之前，避免被动态路径吞掉；新增子路径时请保持该顺序。

## 3. 接口明细

### 3.1 认证

#### POST /api/auth/login

请求体：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| username | string | 是 | 账号 |
| password | string | 是 | 密码（明文传输，生产环境请使用 HTTPS） |

响应 `data`：

```json
{
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "user": {
    "id": 1, "username": "alice", "name": "爱丽丝", "role": "user",
    "email": "alice@example.com", "status": 1, "avatar": null,
    "create_time": "2026-12-16T10:00:00"
  }
}
```

常见业务错误（HTTP 200，`code=500`）：`账号或密码错误`、`账号被封禁`。

#### POST /api/auth/register

请求体：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| username | string | 是 | 账号，唯一 |
| password | string | 是 | 密码 |
| name | string | 是 | 昵称 |
| email | string \| null | 否 | 邮箱 |

响应：`{"code":200,"message":"注册成功","data":null}`；重复账号返回业务错误 `账号已存在`。
说明：注册固定 `role='user'`、`status=1`；当前未对用户名/密码做长度与非空校验（见 [testing.md](testing.md) 已知缺陷 D-08）。

### 3.2 用户

#### GET /api/user/me（登录）

响应 `data`：`UserResponse`（见 4.1）。

#### PUT /api/user/me（登录）

请求体 `UserUpdate`：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| name | string | 是 | 昵称 |
| email | string \| null | 否 | 邮箱 |
| avatar | string \| null | 否 | 头像地址 |

响应 `data`：更新后的 `UserResponse`。

#### PUT /api/user/password（登录）

请求体：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| old_password | string | 是 | 原密码 |
| new_password | string | 是 | 新密码 |

响应：`{"code":200,"message":"请求成功","data":null}`；业务错误：`原密码错误`、`新密码不能和原密码相同`。

#### GET /api/user/userpage（管理员）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| page | query | int | 1 | 页码 |
| page_size | query | int | 10 | 每页条数 |
| keywords | query | string | 无 | 按 username 或 name 模糊匹配 |

响应 `data`：`{"list": [UserResponse, ...], "total": 100}`（按 id 倒序）。

#### GET /api/user/history/browse（登录）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| page | query | int | 1 | 页码 |
| page_size | query | int | 20 | 每页条数 |

响应 `data`：`{"items": [WallpaperResponse, ...], "total": 10}`（按浏览记录 id 倒序）。浏览记录在访问 `GET /api/wallpapers/{id}` 时自动写入。

#### GET /api/user/history/download（登录）

参数同上；响应 `data`：`{"items": [WallpaperResponse, ...], "total": 10}`（按下载记录 id 倒序）。下载记录在调用 `GET /api/wallpapers/{id}/download` 时写入。

#### 删除历史记录（登录）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| DELETE | `/api/user/history/browse/{wallpaper_id}` | 删除该用户对指定壁纸的全部浏览记录，message：`已删除该记录` |
| DELETE | `/api/user/history/browse` | 清空当前用户浏览记录，message：`已清空浏览记录` |
| DELETE | `/api/user/history/download/{wallpaper_id}` | 删除该用户对指定壁纸的下载记录，message：`已删除该记录` |
| DELETE | `/api/user/history/download` | 清空当前用户下载记录，message：`已清空下载记录` |

### 3.3 壁纸

#### GET /api/wallpapers（公开）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| page | query | int | 1 | 页码 |
| page_size | query | int | 10 | 每页条数 |
| keyword | query | string | 无 | 模糊匹配标题、描述、标签名、作者昵称、作者账号 |
| sort | query | string | `latest` | `latest` 最新 / `likes` 点赞数倒序 / `favorites` 收藏数倒序；其他值按最新处理 |

仅返回 `status='approved'` 的壁纸。响应 `data`：`{"items": [WallpaperResponse, ...], "total": 20}`，每项 `author` 含 `id/username/name`。

#### POST /api/wallpapers（登录，multipart/form-data）

| 字段 | 类型 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| file | file | 是 | - | 壁纸文件，后缀需在白名单内，≤100MB |
| title | string | 是 | - | 标题 |
| description | string | 否 | 空串 | 描述 |
| tags | string | 否 | 空串 | 逗号分隔标签，例如 `风景,极简`；不存在的标签自动创建 |

响应 `data`：`{"id": 12, "url": "/uploads/1794754425830_7cad576a.jpg"}`，message：`上传成功`；新壁纸 `status='pending'`，`thumb_url` 与 `url` 相同。

#### GET /api/wallpapers/mine（登录）

参数：`page=1`、`page_size=10`；返回当前用户上传的全部状态壁纸 `{"items": [...], "total": n}`（按创建时间倒序）。

#### GET /api/wallpapers/favorites（登录）

参数：`page=1`、`page_size=10`；返回当前用户收藏的壁纸 `{"items": [...], "total": n}`，每项 `favorited=true`（按壁纸创建时间倒序）。

#### GET /api/wallpapers/tags（公开）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| limit | query | int | 30 | 返回数量上限 |

响应 `data`：`[{"id": 1, "name": "风景", "count": 8}, ...]`，仅统计 `approved` 壁纸关联数量，按 count 倒序。

#### GET /api/wallpapers/user/{user_id}（公开）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| user_id | path | int | - | 作者用户 ID |
| page | query | int | 1 | 页码 |
| page_size | query | int | 12 | 每页条数 |

响应 `data`：`{"items": [WallpaperResponse, ...], "total": n}`，仅该用户 `approved` 壁纸，`author` 含 `id/username/name/avatar`。

#### GET /api/wallpapers/{wallpaper_id}（登录）

- 浏览次数 `view_count` 自增 1，并写入一条 `browse_histories` 记录
- 响应 `data`：`WallpaperResponse`，其中 `liked` / `favorited` 表示当前用户是否已点赞/收藏，`author` 含 `id/username/name/avatar`
- 不存在时业务错误：`壁纸不存在或已被删除`（注意：该接口要求登录，前端未登录时不会请求详情）

#### DELETE /api/wallpapers/{wallpaper_id}（登录，仅作者）

- 仅上传者可删除，否则业务错误 `code=403`：`无权删除他人的壁纸`；不存在：`壁纸不存在`
- 响应 message：`删除成功`

#### POST /api/wallpapers/{wallpaper_id}/like（登录）

切换式：未点赞 → 新增并 `like_count + 1`，message `点赞成功`；已点赞 → 删除并 `like_count - 1`，message `已取消点赞`。`data` 为 `null`。

#### POST /api/wallpapers/{wallpaper_id}/favorite（登录）

切换式：未收藏 → 新增并 `favorite_count + 1`，message `收藏成功`；已收藏 → 删除并 `favorite_count - 1`，message `已取消收藏`。`data` 为 `null`。

#### GET /api/wallpapers/{wallpaper_id}/download（登录）

- `download_count + 1`，写入一条 `download_histories` 记录
- 响应 `data`：`{"url": "/uploads/xxxx.jpg"}`；前端拿到 URL 后通过 `/uploads/...` 访问文件

#### GET /api/wallpapers/{wallpaper_id}/comments（公开）

| 参数 | 位置 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| wallpaper_id | path | int | - | 壁纸 ID |
| page | query | int | 1 | 页码 |
| page_size | query | int | 20 | 每页条数 |

响应 `data`：`{"items": [CommentResponse, ...], "total": n}`；仅顶级评论分页，按 `is_pinned` 倒序、`create_time` 倒序，每条评论的 `replies` 内含全部回复。

#### POST /api/wallpapers/{wallpaper_id}/comments（登录）

请求体 `CommentCreate`：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| content | string | 是 | 评论内容（去除首尾空白后非空） |
| parent_id | int \| null | 否 | 回复的父评论 ID |

响应：`{"code":200,"message":"评论成功","data":null}`；空内容业务错误：`评论内容不能为空`。

#### POST /api/wallpapers/{wallpaper_id}/comments/{comment_id}/pin（登录，仅壁纸作者）

切换置顶状态。非壁纸作者：业务错误 `code=403` `只有壁纸作者才能置顶评论`；评论不存在：`评论不存在`。
响应 `data`：`{"is_pinned": true}`，message：`操作成功`。

#### DELETE /api/wallpapers/comments/{comment_id}（登录）

评论作者或 `role='admin'` 可删除；否则业务错误 `code=403` `无权删除他人的评论`。响应 message：`删除成功`。

#### GET /api/wallpapers/admin/pending（管理员）

参数：`page=1`、`page_size=10`；按创建时间升序返回待审核壁纸 `{"items": [...], "total": n}`。每项除 `WallpaperResponse` 字段外，额外包含 `author_name`（上传者昵称，缺失时为 `未知`）。

#### PUT /api/wallpapers/admin/{wallpaper_id}/review（管理员）

| 参数 | 位置 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| wallpaper_id | path | int | 是 | 壁纸 ID |
| status | query | string | 是 | `approved` 或 `rejected`，其他值业务错误 `无效的审核状态` |
| reject_reason | query | string | 否，默认空串 | 拒绝原因（仅 rejected 时写入） |

响应 message：`审核完成`；不存在：`壁纸不存在`。

### 3.4 文件

#### POST /api/files/upload（公开，multipart/form-data）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| file | file | 是 | 待上传文件 |

- 后缀白名单：`.jpg .jpeg .png .gif .webp .pdf .doc .docx .xls .xlsx .zip`
- 大小上限：100MB（写盘后会再次校验真实大小，超限删除文件）
- 响应 `data`：

```json
{
  "original_name": "photo.jpg",
  "disk_name": "1794754425830_7cad576a.jpg",
  "size": 102400,
  "url": "/uploads/1794754425830_7cad576a.jpg"
}
```

- 业务错误：`文件名不能为空`、`不支持的文件后缀:.exe`、`文件大小不能超过100MB`

### 3.5 调用示例

```bash
# 登录
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"Smoke@12345"}'

# 携带 token 获取当前用户
curl http://127.0.0.1:8000/api/user/me \
  -H "Authorization: Bearer <token>"

# 公开列表
curl "http://127.0.0.1:8000/api/wallpapers?page=1&page_size=10&sort=likes&keyword=风景"
```

PowerShell 等价写法：

```powershell
$login = Invoke-RestMethod http://127.0.0.1:8000/api/auth/login -Method Post `
  -ContentType "application/json" -Body (@{username="alice"; password="Smoke@12345"} | ConvertTo-Json)
Invoke-RestMethod http://127.0.0.1:8000/api/user/me -Headers @{ Authorization = "Bearer $($login.data.token)" }
```

## 4. 数据结构

### 4.1 UserResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | int | 用户 ID |
| username | string | 账号 |
| name | string | 昵称 |
| role | string | `user` 或 `admin` |
| email | string \| null | 邮箱 |
| status | int | `1` 正常，`0` 封禁 |
| avatar | string \| null | 头像地址 |
| create_time | datetime \| null | 创建时间 |

### 4.2 AuthorInfo

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | int | 用户 ID |
| username | string | 账号 |
| name | string \| null | 昵称 |
| avatar | string \| null | 头像 |

### 4.3 WallpaperResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | int | 壁纸 ID |
| title | string | 标题 |
| description | string \| null | 描述 |
| url | string | 原图地址，如 `/uploads/xxx.jpg` |
| thumb_url | string | 缩略图地址（当前与 `url` 相同） |
| status | string | `pending` / `approved` / `rejected` |
| like_count / favorite_count / download_count / view_count | int | 统计计数 |
| liked / favorited | bool | 当前用户是否已点赞/已收藏（详情/收藏列表会填充） |
| tags | string[] | 标签名数组 |
| author | AuthorInfo \| null | 作者信息（列表接口可能只返回部分字段） |

管理端待审核列表额外返回 `author_name`。

### 4.4 CommentResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | int | 评论 ID |
| content | string | 评论内容 |
| create_time | datetime \| null | 创建时间 |
| user_id | int | 评论者 ID |
| user | AuthorInfo \| null | 评论者信息 |
| parent_id | int \| null | 父评论 ID，顶级评论为 null |
| is_pinned | bool | 是否置顶 |
| replies | CommentResponse[] | 子回复列表（递归嵌套） |

### 4.5 FileResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| original_name | string | 原始文件名（已去除路径部分） |
| disk_name | string | 落盘文件名 |
| size | int | 文件字节数 |
| url | string | 访问路径 `/uploads/{disk_name}` |

## 5. 契约维护建议

- 以 `/openapi.json` 作为接口契约基线，接口变更后同步更新本文档
- 前后端联调字段以 `backend/app/schemas/*.py` 为准
- 若接口有破坏性变更，在 [CHANGELOG.md](../../CHANGELOG.md) 中记录并在 PR 说明中标注