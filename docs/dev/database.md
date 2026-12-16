# 数据库设计说明

PapperShare 使用 MySQL 8.0，数据库名 `pappershare`，推荐字符集 `utf8mb4`、排序规则 `utf8mb4_unicode_ci`。表结构由 SQLAlchemy ORM 模型定义（`backend/app/models/user.py`、`backend/app/models/wallpaper.py`），应用启动时通过 `Base.metadata.create_all(bind=engine)` 自动创建。

## 1. 实体关系

```mermaid
erDiagram
    users ||--o{ wallpapers : "上传(user_id)"
    users ||--o{ likes : "点赞"
    users ||--o{ favorites : "收藏"
    users ||--o{ browse_histories : "浏览"
    users ||--o{ download_histories : "下载"
    users ||--o{ comments : "发表"
    wallpapers ||--o{ likes : ""
    wallpapers ||--o{ favorites : ""
    wallpapers ||--o{ browse_histories : ""
    wallpapers ||--o{ download_histories : ""
    wallpapers ||--o{ comments : ""
    wallpapers }o--o{ tags : "wallpaper_tags"
    comments ||--o{ comments : "parent_id(自关联)"
```

- 所有业务表继承 `Base`，自带公共字段：`id`（自增主键）、`create_time`、`update_time`。
- 多对多关联表 `wallpaper_tags` 是独立的 `Table` 定义，不继承 `Base`，只有 `wallpaper_id`、`tag_id` 两列并组成联合主键。
- 所有外键均设置 `ON DELETE CASCADE`；`comments.parent_id` 自关联同样为 `ON DELETE CASCADE`。

## 2. 表结构

> 所有时间字段为 `DATETIME`（无时区），默认值由 Python 的 `datetime.now()` 写入。注意 `update_time` 仅设置了插入默认值，**没有 `onupdate`**，更新记录时不会自动刷新。

### 2.1 users（用户表）

| 字段 | 类型 | 可空 | 默认 | 约束/说明 |
| --- | --- | --- | --- | --- |
| id | INT | 否 | 自增 | 主键 |
| create_time | DATETIME | 是 | datetime.now | 创建时间 |
| update_time | DATETIME | 是 | datetime.now | 更新时间（不自动更新） |
| username | VARCHAR(50) | 否 | - | 账号，唯一 |
| password | VARCHAR(255) | 否 | - | bcrypt 哈希后的密码 |
| name | VARCHAR(50) | 否 | - | 昵称 |
| email | VARCHAR(50) | 是 | NULL | 邮箱 |
| role | VARCHAR(50) | 否 | - | 角色：`user` 普通用户，`admin` 管理员 |
| status | INT | 否 | 1 | 状态：`1` 正常，`0` 封禁 |
| avatar | VARCHAR(50) | 是 | NULL | 头像地址 |

### 2.2 wallpapers（壁纸表）

| 字段 | 类型 | 可空 | 默认 | 约束/说明 |
| --- | --- | --- | --- | --- |
| id | INT | 否 | 自增 | 主键 |
| create_time | DATETIME | 是 | datetime.now | 创建时间 |
| update_time | DATETIME | 是 | datetime.now | 更新时间（不自动更新） |
| title | VARCHAR(50) | 否 | - | 标题 |
| description | TEXT | 是 | `""` | 描述 |
| status | VARCHAR(20) | 否 | `pending` | 审核状态：`pending` / `approved` / `rejected` |
| reject_reason | VARCHAR(255) | 是 | NULL | 拒绝原因（rejected 时记录） |
| user_id | INT | 否 | - | 上传者，FK → `users.id`，级联删除 |
| like_count | INT | 否 | 0 | 点赞数 |
| favorite_count | INT | 否 | 0 | 收藏数 |
| download_count | INT | 否 | 0 | 下载数 |
| view_count | INT | 否 | 0 | 浏览数 |
| url | VARCHAR(500) | 否 | - | 原图访问地址，如 `/uploads/xxx.jpg` |
| thumb_url | VARCHAR(500) | 否 | - | 缩略图地址（当前与 url 相同） |

### 2.3 tags（标签表）

| 字段 | 类型 | 可空 | 默认 | 约束/说明 |
| --- | --- | --- | --- | --- |
| id | INT | 否 | 自增 | 主键 |
| create_time | DATETIME | 是 | datetime.now | 创建时间 |
| update_time | DATETIME | 是 | datetime.now | 更新时间 |
| name | VARCHAR(50) | 否 | - | 标签名，唯一且建索引 |

### 2.4 wallpaper_tags（壁纸-标签关联表）

| 字段 | 类型 | 约束 |
| --- | --- | --- |
| wallpaper_id | INT | 联合主键之一，FK → `wallpapers.id`，级联删除 |
| tag_id | INT | 联合主键之一，FK → `tags.id`，级联删除 |

### 2.5 likes（点赞表）

| 字段 | 类型 | 约束/说明 |
| --- | --- | --- |
| id | INT | 主键，自增 |
| create_time / update_time | DATETIME | 公共时间字段 |
| user_id | INT | FK → `users.id`，级联删除 |
| wallpaper_id | INT | FK → `wallpapers.id`，级联删除 |
| - | - | 唯一约束 `uq_like(user_id, wallpaper_id)`：同一用户对同一壁纸只能点赞一次 |

### 2.6 favorites（收藏表）

| 字段 | 类型 | 约束/说明 |
| --- | --- | --- |
| id | INT | 主键，自增 |
| create_time / update_time | DATETIME | 公共时间字段 |
| user_id | INT | FK → `users.id`，级联删除 |
| wallpaper_id | INT | FK → `wallpapers.id`，级联删除 |
| - | - | 唯一约束 `uq_favorite(user_id, wallpaper_id)` |

### 2.7 browse_histories（浏览记录表）

| 字段 | 类型 | 约束/说明 |
| --- | --- | --- |
| id | INT | 主键，自增（同时用于记录倒序） |
| create_time / update_time | DATETIME | 公共时间字段 |
| user_id | INT | FK → `users.id`，级联删除 |
| wallpaper_id | INT | FK → `wallpapers.id`，级联删除 |

同一用户可重复浏览同一壁纸，每次访问详情追加一条记录；无唯一约束。

### 2.8 download_histories（下载记录表）

字段与 `browse_histories` 相同；每次调用下载接口追加一条记录。

### 2.9 comments（评论表）

| 字段 | 类型 | 可空 | 默认 | 约束/说明 |
| --- | --- | --- | --- | --- |
| id | INT | 否 | 自增 | 主键 |
| create_time / update_time | DATETIME | 是 | datetime.now | 公共时间字段 |
| content | TEXT | 否 | - | 评论内容 |
| user_id | INT | 否 | - | 评论者，FK → `users.id`，级联删除 |
| wallpaper_id | INT | 否 | - | 所属壁纸，FK → `wallpapers.id`，级联删除 |
| parent_id | INT | 是 | NULL | 父评论 ID，FK → `comments.id`，级联删除；NULL 表示顶级评论 |
| is_pinned | TINYINT(1) / BOOLEAN | 否 | 0 | 是否置顶（仅壁纸作者可操作） |

ORM 关系 `Comment.replies` 配置了 `cascade="all, delete-orphan"`，通过 ORM 删除父评论时子回复一并删除；数据库层面 `parent_id` 外键也设置了 `ON DELETE CASCADE`。

## 3. 状态与枚举约定

| 表.字段 | 取值 | 含义 |
| --- | --- | --- |
| `wallpapers.status` | `pending` | 待审核（上传后的初始状态） |
| | `approved` | 审核通过（公开列表/作者主页仅展示该状态） |
| | `rejected` | 审核拒绝（记录 `reject_reason`） |
| `users.role` | `user` | 普通用户（注册默认） |
| | `admin` | 管理员（需数据库手动设置） |
| `users.status` | `1` | 正常 |
| | `0` | 封禁（无法登录，已有 token 也会被 `get_current_user` 拒绝） |
| `comments.is_pinned` | `true` / `false` | 是否置顶 |

## 4. 初始化与管理员设置

建库与建账号脚本见 `deploy/init_mysql.sql`：

```sql
CREATE DATABASE IF NOT EXISTS pappershare
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
```

表结构由后端首次启动自动创建。系统没有内置管理员账号，也没有用户封禁/角色修改接口，需通过 SQL 设置管理员：

```sql
UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';
```

## 5. 结构变更（迁移）说明

- 当前项目**未接入 Alembic 等迁移工具**，`Base.metadata.create_all()` 只会在表不存在时建表，不会为已有表新增字段、修改类型或删除列。
- 开发阶段修改模型后的可选做法：
  1. 手动执行 `ALTER TABLE ...` 同步数据库；
  2. 或删除数据库后重新创建并让应用重新建表（会丢失数据，仅限本地开发环境）。
- 后续若引入 Alembic，建议流程：`alembic init` → 配置 `sqlalchemy.url` 读取 `app.config.settings.DATABASE_URL` → `alembic revision --autogenerate` → `alembic upgrade head`。
- 生产环境做任何结构变更前先备份数据库（见下节）。

## 6. 备份与恢复

```bash
# 备份数据库
mysqldump -uroot -p --single-transaction --routines --triggers --default-character-set=utf8mb4 pappershare > pappershare_backup.sql

# 恢复
mysql -uroot -p pappershare < pappershare_backup.sql
```

上传的图片文件保存在 `backend/uploads/`（Docker 部署时为 `uploads_data` 数据卷），需与数据库一并备份，否则会出现数据库有记录但图片 404 的情况。

```bash
# 主机部署示例
tar -czf uploads_backup.tar.gz -C backend uploads

# Docker Compose 示例（备份 uploads 数据卷）
docker run --rm -v pappershare_uploads_data:/data -v "$(pwd):/backup" alpine tar -czf /backup/uploads_data.tar.gz -C /data .
```