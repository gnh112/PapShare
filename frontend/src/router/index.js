// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { guest: true }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/Register.vue'),
    meta: { guest: true }
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/views/Home.vue') },
      { path: 'search', name: 'search', component: () => import('@/views/Search.vue') },
      {
        path: 'wallpaper/:id',
        name: 'wallpaper',
        component: () => import('@/views/WallpaperDetail.vue')
      },
      {
        path: 'upload',
        name: 'upload',
        component: () => import('@/views/Upload.vue'),
        meta: { auth: true }
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/Profile.vue'),
        meta: { auth: true }
      },
      {
        path: 'my/wallpapers',
        name: 'myWallpapers',
        component: () => import('@/views/MyWallpapers.vue'),
        meta: { auth: true }
      },
      {
        path: 'my/favorites',
        name: 'myFavorites',
        component: () => import('@/views/MyFavorites.vue'),
        meta: { auth: true }
      },
      {
        path: 'my/history',
        name: 'myHistory',
        component: () => import('@/views/History.vue'),
        meta: { auth: true }
      },
      {
        path: 'admin/audit',
        name: 'adminAudit',
        component: () => import('@/views/admin/Audit.vue'),
        meta: { auth: true, admin: true }
      },
      {
        path: 'admin/users',
        name: 'adminUsers',
        component: () => import('@/views/admin/UserManage.vue'),
        meta: { auth: true, admin: true } // ★ 只有管理员能进
      },
      {
        path: 'author/:id',
        name: 'author',
        component: () => import('@/views/AuthorPage.vue')
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')
  const isAdmin = user?.role === 'admin' || user?.role === 'superadmin' || !!user?.is_admin

  if (to.meta.auth && !token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.admin && !isAdmin) {
    return { name: 'home' }
  }
  if (to.meta.guest && token) {
    return { name: 'home' }
  }
  return true
})

export default router
