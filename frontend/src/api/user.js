import request from './request'

export const updateProfile = (data) => request.put('/user/me', data) // 你原来写 /user/profile，错
export const updatePassword = (data) => request.put('/user/password', data)
export const getUserPage = (params) => request.get('/user/userpage', { params })

// 后端没有这 5 个，注释掉：
// export const getMyWallpapers = (params) => request.get('/user/wallpapers', { params })
// export const getMyFavorites = (params) => request.get('/user/favorites', { params })
//浏览记录
export const getBrowseHistory = (params) => request.get('/user/history/browse', { params })
export const deleteBrowseHistory = (id) => request.delete(`/user/history/browse/${id}`)
export const clearBrowseHistory = () => request.delete('/user/history/browse')
//下载记录
export const getDownloadHistory = (params) => request.get('/user/history/download', { params })
export const deleteDownloadHistory = (id) => request.delete(`/user/history/download/${id}`)
export const clearDownloadHistory = () => request.delete('/user/history/download')

export const getUserInfoById = (userId) => request.get(`/user/${userId}`)
