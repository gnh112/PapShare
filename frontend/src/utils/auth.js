// 登录态本地存储的唯一出口：token 与用户信息统一 key，
// 并兼容早期版本使用的 `userInfo` key，避免老用户刷新后丢失用户资料。

const TOKEN_KEY = 'token'
const USER_KEY = 'user'
const LEGACY_USER_KEY = 'userInfo'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export function getUser() {
  const raw = localStorage.getItem(USER_KEY)
  if (raw) {
    try {
      return JSON.parse(raw)
    } catch (e) {
      return null
    }
  }
  // 兼容旧版本：userInfo -> user，并迁移到新 key
  const legacy = localStorage.getItem(LEGACY_USER_KEY)
  if (legacy) {
    try {
      const user = JSON.parse(legacy)
      if (user) {
        localStorage.setItem(USER_KEY, JSON.stringify(user))
        return user
      }
    } catch (e) {
      /* 忽略损坏的旧数据 */
    }
  }
  return null
}

export function setUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  } else {
    localStorage.removeItem(USER_KEY)
  }
  // 写入新 key 后清理旧 key，避免两份数据不一致
  localStorage.removeItem(LEGACY_USER_KEY)
}

export function removeUser() {
  localStorage.removeItem(USER_KEY)
  localStorage.removeItem(LEGACY_USER_KEY)
}

// 同时清除 token、当前用户与历史遗留用户信息
export function clearAuth() {
  removeToken()
  removeUser()
}

// 兼容旧命名（utils/user.js 曾使用）
export const getUserInfo = getUser
export const setUserInfo = setUser
export const removeUserInfo = removeUser
export function logout() {
  clearAuth()
}

/**
 * 解析 JWT 的过期时间（不校验签名，仅用于前端预判）。
 * 返回 true 表示已过期或无法解析出有效 exp。
 */
export function isTokenExpired(token = getToken()) {
  if (!token) return true
  try {
    const payloadPart = token.split('.')[1]
    if (!payloadPart) return true
    // base64url -> base64 -> JSON
    const base64 = payloadPart.replace(/-/g, '+').replace(/_/g, '/')
    const payload = JSON.parse(
      decodeURIComponent(
        atob(base64)
          .split('')
          .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
          .join('')
      )
    )
    if (!payload.exp) return false // 无 exp 的令牌不做前端预判
    // 预留 10 秒时钟偏差
    return payload.exp * 1000 <= Date.now() + 10_000
  } catch (e) {
    return true
  }
}
