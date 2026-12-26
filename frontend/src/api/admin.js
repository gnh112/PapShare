// src/api/admin.js
import request from './request'

/** 待审核 / 全部壁纸 params: { page, page_size, status } */
export const getAdminWallpapers = (params) => {
  return request.get('/wallpapers/admin/pending', { params })
}

/** 审核 data: { status: 'approved' | 'rejected', reason } */
export const auditWallpaper = (id, data) => {
  return request.put(`/wallpapers/admin/${id}/review`, null, {
    params: {
      status: data.status,
      reject_reason: data.reason || ''
    }
  })
}
