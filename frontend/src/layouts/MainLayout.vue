<!-- src/layouts/MainLayout.vue -->
<template>
  <div class="layout">
    <header class="header">
      <div class="header-inner">
        <router-link to="/" class="logo">
          <img src="@/assets/logo.ico" alt="壁纸站Logo" class="logo-img" />
          <span class="logo-text">壁纸站</span>
        </router-link>

        <el-menu
          class="nav"
          mode="horizontal"
          :default-active="activeMenu"
          :ellipsis="false"
          router
        >
          <el-menu-item index="/">首页</el-menu-item>
          <el-menu-item index="/search">发现</el-menu-item>
          <el-menu-item index="/upload">上传</el-menu-item>
          <el-menu-item v-if="userStore.isAdmin" index="/admin/audit">审核</el-menu-item>
          <el-menu-item v-if="userStore.isAdmin" index="/admin/users">用户管理</el-menu-item>
          <el-menu-item v-if="userStore.isAdmin" index="/admin/db">数据库</el-menu-item>
        </el-menu>

        <div class="search-box">
          <el-input
            v-model="keyword"
            placeholder="搜索壁纸 / 标签"
            clearable
            @keyup.enter="doSearch"
          >
            <template #prefix
              ><el-icon><Search /></el-icon
            ></template>
          </el-input>
        </div>

        <div class="right">
          <template v-if="userStore.isLogin">
            <el-dropdown @command="onCommand">
              <span class="user-trigger">
                <el-avatar :size="30" :src="userStore.user?.avatar || undefined">
                  {{ userStore.user?.username?.[0]?.toUpperCase() }}
                </el-avatar>
                <span class="uname">{{ userStore.user?.name || userStore.user?.username }}</span>
                <el-icon><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                  <el-dropdown-item command="myWallpapers">我的上传</el-dropdown-item>
                  <el-dropdown-item command="favorites">我的收藏</el-dropdown-item>
                  <el-dropdown-item command="history">浏览 / 下载记录</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin" command="admin" divided
                    >审核管理</el-dropdown-item
                  >
                  <el-dropdown-item v-if="userStore.isAdmin" command="adminUsers" divided
                    >用户管理</el-dropdown-item
                  >
                  <el-dropdown-item v-if="userStore.isAdmin" command="adminDb" divided
                    >数据库管理</el-dropdown-item
                  >
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
          <template v-else>
            <el-button @click="$router.push('/login')">登录</el-button>
            <el-button type="primary" @click="$router.push('/register')">注册</el-button>
          </template>
        </div>
      </div>
    </header>

    <main class="page-container">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { Search, ArrowDown } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const keyword = ref(route.query.keyword || '')

// 从标签/作者页跳转到搜索页时，同步顶部搜索框里的关键词
watch(
  () => route.query.keyword,
  (val) => {
    keyword.value = val || ''
  }
)

const activeMenu = computed(() => {
  if (route.path.startsWith('/search')) return '/search'
  if (route.path.startsWith('/upload')) return '/upload'
  if (route.path.startsWith('/admin/db')) return '/admin/db'
  if (route.path.startsWith('/admin/users')) return '/admin/users'
  if (route.path.startsWith('/admin')) return '/admin/audit'
  if (route.path === '/') return '/'
  return ''
})

function doSearch() {
  router.push({ name: 'search', query: keyword.value ? { keyword: keyword.value } : {} })
}

async function onCommand(cmd) {
  if (cmd === 'logout') {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
    userStore.logout()
    router.push('/login')
    return
  }
  const map = {
    profile: '/profile',
    myWallpapers: '/my/wallpapers',
    favorites: '/my/favorites',
    history: '/my/history',
    admin: '/admin/audit',
    adminUsers: '/admin/users',
    adminDb: '/admin/db'
  }
  if (map[cmd]) router.push(map[cmd])
}
onMounted(async () => {
  // 如果用户已登录，每次刷新页面都静默拉取一次最新资料
  if (userStore.isLogin) {
    try {
      await userStore.fetchMe()
    } catch (e) {
      // 如果拉取失败（比如 token 过期），拦截器会自己处理，这里不用管
    }
  }
})
</script>

<style scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
}
.header-inner {
  max-width: 1320px;
  margin: 0 auto;
  height: 60px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  gap: 20px;
}
.logo {
  display: flex;
  align-items: center;
  font-size: 18px;
  font-weight: 700;
  white-space: nowrap;
}
.logo-emoji {
  font-size: 20px;
}
.nav {
  border-bottom: none !important;
  flex: 1;
}
.search-box {
  width: 260px;
}
.right {
  display: flex;
  align-items: center;
  gap: 10px;
}
.user-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  outline: none;
}
.uname {
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.logo-img {
  width: 32px;
  height: 32px;
  object-fit: contain;
  margin-right: 6px;
}

/* 移动端：收紧头部间距，隐藏搜索框与用户名，保留图标 + 导航 + 头像 */
@media (max-width: 768px) {
  .header-inner {
    height: 54px;
    padding: 0 12px;
    gap: 8px;
  }
  .nav {
    min-width: 0;
    --el-menu-horizontal-height: 54px;
  }
  .nav :deep(.el-menu-item) {
    padding: 0 8px;
    font-size: 14px;
  }
  .search-box {
    display: none;
  }
  .right {
    gap: 6px;
    flex-shrink: 0;
  }
  .uname {
    display: none;
  }
  .right :deep(.el-button) {
    padding: 8px 12px;
  }
  .right :deep(.el-button + .el-button) {
    margin-left: 0;
  }
  .logo-img {
    width: 28px;
    height: 28px;
    margin-right: 0;
  }
}

@media (max-width: 480px) {
  .logo-text {
    display: none;
  }
}
</style>
