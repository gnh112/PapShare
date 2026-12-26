// src/api/auth.js
import request from './request'

// baseURL 已是 /api，这里不要带 /api
export const loginApi = (data) => request.post('/auth/login', data)
export const registerApi = (data) => request.post('/auth/register', data)

// 密码找回：发送邮箱验证码 / 用验证码重置密码
export const sendResetCodeApi = (email) =>
  request.post('/auth/password/forgot-code', { email })
export const resetPasswordApi = (data) =>
  request.post('/auth/password/reset', data)

// /me 在后端 user 路由下，完整路径 /api/user/me
export const getMeApi = () => request.get('/user/me')
