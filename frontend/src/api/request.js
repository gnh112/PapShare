// src/api/request.js
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000
})

// 请求拦截：自动带上 token
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 响应拦截：统一解包 / 错误提示
request.interceptors.response.use(
  (res) => {
    const data = res.data
    // 兼容后端返回 { code, message, data } 的包装格式
    if (data && typeof data === 'object' && !Array.isArray(data) && 'code' in data) {
      if (data.code === 0 || data.code === 200) return data.data
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    return data // FastAPI 直接返回裸数据的情况
  },
  (err) => {
    const status = err.response?.status
    const msg = err.response?.data?.detail || err.response?.data?.message || err.message

    if (status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.warning('登录已过期，请重新登录')
      const cur = router.currentRoute.value
      if (cur.name !== 'login') {
        router.push({ name: 'login', query: { redirect: cur.fullPath } })
      }
    } else {
      ElMessage.error(typeof msg === 'string' ? msg : '网络异常，请稍后再试')
    }
    return Promise.reject(err)
  }
)

export default request
