# 前端开发说明

PapperShare 前端基于 Vue 3 + Vite 8 + Element Plus + Pinia + Vue Router + Axios，采用单页应用（SPA）架构。

> 仓库根目录的 `frontend/README.md` 是 Vite 脚手架默认说明，前端开发请以本文档与 [根 README](../../README.md) 为准。

## 1. 环境要求与命令

- Node.js：`^22.18.0 || >=24.12.0`（`package.json` 的 `engines` 约束，已在 22.23.2 验证）
- 包管理器：npm（仓库包含 `package-lock.json`）

```powershell
cd frontend
npm install        # 或 npm ci（按锁文件精确安装）
npm run dev        # 开发服务器，http://127.0.0.1:5173
npm run build      # 生产构建，产物输出到 frontend/dist
npm run preview    # 本地预览构建产物
npm run format     # 使用 Prettier 格式化 src/
```

## 2. 目录结构

```text
frontend/
├── index.html                 # HTML 入口
├── vite.config.js             # Vite 配置：别名 @、端口 5173、/api 与 /uploads 代理
├── jsconfig.json              # 路径别名提示：@/* → ./src/*
├── .prettierrc.json           # 格式化规则（无分号、单引号、宽度 100）
├── .env.development           # 开发环境变量
├── .env.production            # 生产环境变量
├── public/favicon.ico
└── src/
    ├── main.js                # 应用入口：Pinia、Router、Element Plus（中文语言包）、图标全局注册
    ├── App.vue                # 根组件：<router-view />
    ├── api/                   # 接口封装（主用）
    │   ├── request.js         # Axios 实例（baseURL=/api）+ 请求/响应拦截
    │   ├── auth.js            # 登录、注册、获取当前用户
    │   ├── user.js            # 个人资料、密码、用户分页、浏览/下载历史
    │   ├── wallpaper.js       # 壁纸列表/详情/上传/点赞/收藏/下载/评论/标签
    │   ├── admin.js           # 管理端待审核列表、审核
    │   └── file.js            # 通用文件上传
    ├── utils/
    │   ├── auth.js            # localStorage 工具（token / userInfo）
    │   ├── user.js            # 用户相关辅助函数
    │   └── request.js         # 旧版 Axios 封装（baseURL 取 VITE_API_BASE_URL，当前未被引用）
    ├── stores/user.js         # Pinia 用户状态（token、user、isLogin、isAdmin）
    ├── router/index.js        # 路由表与全局前置守卫（登录/管理员/游客）
    ├── layouts/MainLayout.vue # 主布局（顶部导航等）
    ├── components/WallpaperCard.vue  # 壁纸卡片组件
    ├── views/                 # 页面组件
    └── styles/global.css      # 全局样式
```

## 3. 路由与页面

路由定义于 `src/router/index.js`，使用 `createWebHistory`（History 模式，生产环境 Nginx 需配置 `try_files $uri $uri/ /index.html` 兜底）。

| 路径 | 页面组件 | 访问权限 | 说明 |
| --- | --- | --- | --- |
| `/login` | `views/Login.vue` | 游客（已登录会被重定向到首页） | 登录 |
| `/register` | `views/Register.vue` | 游客 | 注册 |
| `/` | `layouts/MainLayout.vue` → `views/Home.vue` | 公开 | 首页壁纸列表 |
| `/search` | `views/Search.vue` | 公开 | 搜索与筛选 |
| `/wallpaper/:id` | `views/WallpaperDetail.vue` | 公开路由（详情接口本身需登录，未登录访问会触发 401 跳转登录） | 壁纸详情、评论 |
| `/author/:id` | `views/AuthorPage.vue` | 公开 | 作者主页 |
| `/upload` | `views/Upload.vue` | 登录 | 上传壁纸 |
| `/profile` | `views/Profile.vue` | 登录 | 个人中心/资料修改 |
| `/my/wallpapers` | `views/MyWallpapers.vue` | 登录 | 我的上传 |
| `/my/favorites` | `views/MyFavorites.vue` | 登录 | 我的收藏 |
| `/my/history` | `views/History.vue` | 登录 | 浏览/下载记录 |
| `/admin/audit` | `views/admin/Audit.vue` | 登录 + 管理员 | 待审核壁纸 |
| `/admin/users` | `views/admin/UserManage.vue` | 登录 + 管理员 | 用户列表 |
| 其他 | - | - | 重定向到 `/` |

### 路由守卫

`router.beforeEach` 读取 `localStorage`：

- `meta.auth` 且无 `token` → 跳转 `/login?redirect=<原路径>`
- `meta.admin` 且非管理员 → 跳转首页
- `meta.guest` 且已有 `token` → 跳转首页

管理员判定：`user.role === 'admin' || user.role === 'superadmin' || !!user.is_admin`（`router/index.js` 与 `stores/user.js` 保持一致）。

## 4. 状态管理与登录态

`src/stores/user.js`（Pinia，setup 风格）：

- `token`、`user` 初始化自 `localStorage`（键：`token`、`user`）
- `login(form)` 调用 `loginApi` → `setAuth(data.access_token || data.token, data.user)` → 写入 `localStorage`
- `fetchMe()` 刷新当前用户信息
- `logout()` 清空状态与 `localStorage`
- `isLogin`、`isAdmin` 计算属性

> 注意：`src/utils/auth.js` 中的 `USER_KEY` 为 `userInfo`，与 `stores/user.js` 使用的 `user` 不一致；当前主流程使用 `stores/user.js` 与 `api/request.js`，若启用 `utils/request.js` 体系需统一存储键。

## 5. 请求封装

主请求封装：`src/api/request.js`（所有 `src/api/*.js` 均引用它）

- `baseURL: '/api'`，`timeout: 30000`
- 请求拦截：从 `localStorage.token` 读取并添加 `Authorization: Bearer <token>`
- 响应拦截：后端返回 `{code, message, data}` 时自动解包，`code` 为 `0` 或 `200` 直接返回 `data`；否则 `ElMessage.error(message)` 并 reject
- HTTP 401：清除 `token`/`user`、提示登录已过期、跳转登录页并携带 `redirect`
- 若响应不是包装结构则原样返回

旧版封装：`src/utils/request.js` 使用 `import.meta.env.VITE_API_BASE_URL` 作为 baseURL，返回完整响应对象；目前没有模块引用，新增代码请统一使用 `src/api/request.js`。

### 开发代理

`vite.config.js` 中：

- `/api` → `http://127.0.0.1:8000`（不做 rewrite，后端路由本身带 `/api` 前缀）
- `/uploads` → `http://127.0.0.1:8000`

因此本地开发无需处理跨域；请求走 Vite 开发服务器同源代理。

### 环境变量

| 文件 | 变量 | 值 | 说明 |
| --- | --- | --- | --- |
| `.env.development` | `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | 供 `src/utils/request.js` 使用 |
| `.env.production` | `VITE_API_BASE_URL` | `/api` | 生产同源部署，由 Nginx 代理 |

主请求封装 `src/api/request.js` 的 baseURL 固定为 `/api`，生产环境依赖 Nginx 把 `/api/`、`/uploads/` 反向代理到后端，配置见 [deployment.md](deployment.md)。

## 6. 接口模块速查

| 文件 | 导出函数 | 对应后端接口 |
| --- | --- | --- |
| `api/auth.js` | `loginApi` / `registerApi` / `getMeApi` | `/api/auth/login`、`/api/auth/register`、`/api/user/me` |
| `api/user.js` | `updateProfile` / `updatePassword` / `getUserPage` / `getBrowseHistory` / `deleteBrowseHistory` / `clearBrowseHistory` / `getDownloadHistory` / `deleteDownloadHistory` / `clearDownloadHistory` | `/api/user/*` |
| `api/wallpaper.js` | `getWallpapers` / `getWallpaperDetail` / `uploadWallpaper` / `likeWallpaper` / `favoriteWallpaper` / `downloadWallpaper` / `getComments` / `addComment` / `deleteComment` / `getTags` / `getMyWallpapers` / `deleteWallpaper` / `getMyFavorites` / `togglePinComment` / `getUserWallpapers` 等 | `/api/wallpapers/*` |
| `api/admin.js` | `getAdminWallpapers` / `auditWallpaper` | `/api/wallpapers/admin/*` |
| `api/file.js` | `uploadFile` | `/api/files/upload` |

完整字段与参数见 [api.md](api.md)。

## 7. 新增页面/功能的步骤

1. 在 `src/views/` 新建页面组件（管理端放 `src/views/admin/`）
2. 在 `src/api/` 对应模块补充请求函数（或新建模块）
3. 在 `src/router/index.js` 注册路由，并按需设置 `meta: { auth: true }` / `meta: { auth: true, admin: true }` / `meta: { guest: true }`
4. 如需全局状态，在 `src/stores/` 新建或扩展 store
5. 执行 `npm run format` 与 `npm run build` 自检，并更新文档

## 8. 样式与代码规范

- 格式化配置：`.prettierrc.json`（`semi: false`、`singleQuote: true`、`printWidth: 100`、`trailingComma: none`），提交前运行 `npm run format`
- 路径别名：`@/` 指向 `src/`（`vite.config.js` 与 `jsconfig.json`）
- UI 组件库：Element Plus，图标从 `@element-plus/icons-vue` 全局注册，可直接使用 `<el-xxx>` 与图标组件
- 全局样式：`src/styles/global.css`，页面私有样式写在单文件组件 `<style scoped>` 中
- 组件文件：大驼峰命名（如 `WallpaperCard.vue`），页面文件同样大驼峰（如 `WallpaperDetail.vue`）

## 9. 构建与发布注意点

- `npm run build` 产物位于 `frontend/dist/`，需部署该目录并由 Nginx 托管
- 构建时 `index.html` 的标题当前为 Vite 默认的 `Vite App`，如需修改可在 `index.html` 中调整 `<title>`
- 构建告警 `Some chunks are larger than 500 kB` 为 Element Plus 体积提示，不影响构建成功；如需优化可做路由级代码分割或按需引入
- 生产环境必须保证 Nginx 对 `/api/` 与 `/uploads/` 的代理，以及 SPA history 回退配置，详见 [deployment.md](deployment.md)