import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { loginApi, registerApi, getMeApi } from '@/api/auth'
import {
  getToken,
  setToken,
  getUser,
  setUser,
  clearAuth
} from '@/utils/auth'

export const useUserStore = defineStore('user', () => {
  // 初始化统一从 auth 工具读取（含旧 userInfo 迁移）
  const token = ref(getToken())
  const user = ref(getUser())

  const isLogin = computed(() => !!token.value)
  const isAdmin = computed(() => {
    const r = user.value?.role
    return r === 'admin' || r === 'superadmin' || !!user.value?.is_admin
  })

  function persist() {
    setToken(token.value)
    setUser(user.value)
  }

  function setAuth(t, u) {
    token.value = t || ''
    user.value = u || null
    persist()
  }

  async function login(form) {
    const data = await loginApi(form)
    // 兼容 access_token / token 两种字段；登录成功立即更新响应式状态，无需刷新页面
    setAuth(data.access_token || data.token, data.user)
    return data
  }

  async function register(form) {
    const data = await registerApi(form)
    if (data?.access_token || data?.token) {
      setAuth(data.access_token || data.token, data.user)
    }
    return data
  }

  async function fetchMe() {
    if (!token.value) return null
    const me = await getMeApi()
    user.value = me
    setUser(me)
    return me
  }

  function logout() {
    token.value = ''
    user.value = null
    clearAuth()
  }

  return { token, user, isLogin, isAdmin, login, register, fetchMe, logout, setAuth }
})
