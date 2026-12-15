import request from './request'
export const uploadFile = (formData) => request.post('/files/upload', formData)
