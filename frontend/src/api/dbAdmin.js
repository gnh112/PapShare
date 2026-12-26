import request from './request'

// 管理员通用数据库管理
export const getDbTables = () => request.get('/admin/db/tables')

export const getDbRows = (table, params) =>
  request.get(`/admin/db/${table}/rows`, { params })

export const getDbOptions = (table) =>
  request.get(`/admin/db/${table}/options`)

export const createDbRow = (table, values) =>
  request.post(`/admin/db/${table}/rows`, { values })

export const updateDbRow = (table, pk, values) =>
  request.put(`/admin/db/${table}/rows`, { pk, values })

export const deleteDbRow = (table, pk) =>
  request.post(`/admin/db/${table}/rows/delete`, { pk })
