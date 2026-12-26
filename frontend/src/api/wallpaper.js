// src/api/wallpaper.js
import request from './request'

// 这个域被 Cloudflare 的 Browser Cache TTL 改写成 4 小时，
// 列表类接口带上时间戳参数，避免浏览器拿旧 JSON；Worker 算缓存键时会把这个参数剔掉。
const bust = (params) => ({ ...(params || {}), _t: Date.now() })

/** 列表 params: { page, page_size, keyword, tags, sort } */
export const getWallpapers = (params) =>
  request.get('/wallpapers', { params: bust(params) })

/** 推荐壁纸：params { limit, seed, exclude(逗号分隔id) }；登录后自动个性化 */
export const getRecommend = (params) =>
  request.get('/wallpapers/recommend', { params: bust(params) })

/** 详情（后端可在此记录浏览记录） */
export const getWallpaperDetail = (id) => request.get(`/wallpapers/${id}`)

/** 上传（FormData） */
export const uploadWallpaper = (formData, onProgress) =>
  request.post('/wallpapers', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    // 上传走隧道回源，弱网下比普通接口慢很多，单独放宽超时
    timeout: 180000,
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
    }
  })

export const likeWallpaper = (id) => request.post(`/wallpapers/${id}/like`)
//export const unlikeWallpaper = (id) => request.delete(`/wallpapers/${id}/like`)

export const favoriteWallpaper = (id) => request.post(`/wallpapers/${id}/favorite`)
//export const unfavoriteWallpaper = (id) => request.delete(`/wallpapers/${id}/favorite`)

/** 下载：后端记录下载记录并返回文件地址 { url } */
export const downloadWallpaper = (id) => request.get(`/wallpapers/${id}/download`)

/** 评论 */
export const getComments = (id, params) => request.get(`/wallpapers/${id}/comments`, { params })
export const addComment = (id, data) => request.post(`/wallpapers/${id}/comments`, data)
export const deleteComment = (commentId) => request.delete(`/wallpapers/comments/${commentId}`)

/** 标签 */
// 获取热门标签
export const getTags = (params) =>
  request.get('/wallpapers/tags', { params: bust(params) })

// 获取当前用户上传的壁纸
export const getMyWallpapers = (params) => request.get('/wallpapers/mine', { params })

// 删除壁纸
export const deleteWallpaper = (id) => request.delete(`/wallpapers/${id}`)

// 获取我收藏的壁纸
export const getMyFavorites = (params) => request.get('/wallpapers/favorites', { params })

// 浏览记录
export const deleteBrowseHistory = (wallpaperId) =>
  request.delete(`/user/history/browse/${wallpaperId}`)
export const clearBrowseHistory = () => request.delete('/user/history/browse')

// 下载记录
export const deleteDownloadHistory = (wallpaperId) =>
  request.delete(`/user/history/download/${wallpaperId}`)
export const clearDownloadHistory = () => request.delete('/user/history/download')

//评论
export const togglePinComment = (wallpaperId, commentId) =>
  request.post(`/wallpapers/${wallpaperId}/comments/${commentId}/pin`)

//获取主页
export const getUserWallpapers = (userId, params) =>
  request.get(`/wallpapers/user/${userId}`, { params: bust(params) })
