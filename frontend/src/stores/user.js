// src/stores/user.js
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { loginApi, registerApi, getMeApi } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isLogin = computed(() => !!token.value)
  const isAdmin = computed(() => {
    const r = user.value?.role
    return r === 'admin' || r === 'superadmin' || !!user.value?.is_admin
  })

  function persist() {
    localStorage.setItem('token', token.value)
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  function setAuth(t, u) {
    token.value = t
    user.value = u
    persist()
  }

  async function login(form) {
    const data = await loginApi(form)
    // 兼容 access_token / token 两种字段
    setAuth(data.access_token || data.token, data.user)
    return data
  }

  async function register(form) {
    const data = await registerApi(form)
    if (data?.access_token || data?.token) setAuth(data.access_token || data.token, data.user)
    return data
  }

  async function fetchMe() {
    if (!token.value) return null
    const me = await getMeApi()
    user.value = me
    persist()
    return me
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  return { token, user, isLogin, isAdmin, login, register, fetchMe, logout, setAuth }
})
