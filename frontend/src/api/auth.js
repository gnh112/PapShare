// src/api/auth.js
import request from './request'

// baseURL 已是 /api，这里不要带 /api
export const loginApi = (data) => request.post('/auth/login', data)
export const registerApi = (data) => request.post('/auth/register', data)

// /me 在后端 user 路由下，完整路径 /api/user/me
export const getMeApi = () => request.get('/user/me')
