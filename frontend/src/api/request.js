// src/api/request.js
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { getToken, clearAuth } from '@/utils/auth'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000
})

// 请求拦截：自动带上 token
request.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 防止多个并发请求同时 401 时重复弹窗、重复跳转
let unauthorizedHandling = false

function handleUnauthorized(message) {
  const current = router.currentRoute.value
  // 无论是否跳转，都先清掉失效登录态（含历史 userInfo）
  clearAuth()

  // 已在登录页：不再重复弹窗和跳转
  if (current.name === 'login' || unauthorizedHandling) return

  unauthorizedHandling = true
  ElMessage.warning(message || '登录状态已失效，请重新登录')

  const redirect =
    current.fullPath && current.fullPath !== '/login' ? current.fullPath : undefined
  router
    .replace({ name: 'login', query: redirect ? { redirect } : {} })
    .finally(() => {
      // 路由切换完成后释放锁；迟到的并发 401 会被“已在登录页”判断挡住
      setTimeout(() => {
        unauthorizedHandling = false
      }, 500)
    })
}

// 响应拦截：统一解包 / 错误提示
request.interceptors.response.use(
  (res) => {
    const data = res.data
    // 兼容后端返回 { code, message, data } 的包装格式
    if (data && typeof data === 'object' && !Array.isArray(data) && 'code' in data) {
      if (data.code === 0 || data.code === 200) return data.data
      if (data.code === 401) {
        handleUnauthorized(data.message)
      } else {
        ElMessage.error(data.message || '请求失败')
      }
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    return data // FastAPI 直接返回裸数据的情况
  },
  (err) => {
    const status = err.response?.status

    if (status === 401) {
      // 后端会区分：过期 / 无效凭证 / 账号不存在（可能重置过数据库）/ 账号封禁
      let detail = err.response?.data?.detail || err.response?.data?.message
      if (typeof detail !== 'string' || !detail || /not authenticated/i.test(detail)) {
        detail = '请先登录'
      }
      handleUnauthorized(detail)
    } else {
      const msg =
        err.response?.data?.detail || err.response?.data?.message || err.message
      ElMessage.error(typeof msg === 'string' ? msg : '网络异常，请稍后再试')
    }
    return Promise.reject(err)
  }
)

export default request
