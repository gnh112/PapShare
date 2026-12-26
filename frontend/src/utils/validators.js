// 与后端 app/utils/email.py 保持一致的邮箱校验规则
const EMAIL_RE =
  /^[A-Za-z0-9](?:[A-Za-z0-9._%+\-]*[A-Za-z0-9])?@[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}$/

export const EMAIL_MAX_LENGTH = 50

// 归一化：去空格、转小写
export function normalizeEmail(email) {
  if (email === null || email === undefined) return ''
  return String(email).trim().toLowerCase()
}

// 仅判断格式是否合法（空值按“未填写”处理，返回 false 由调用方决定是否必填）
export function isValidEmail(email) {
  const value = normalizeEmail(email)
  if (!value || value.length > EMAIL_MAX_LENGTH) return false
  const localPart = value.split('@')[0] || ''
  if (localPart.includes('..')) return false
  return EMAIL_RE.test(value)
}

// Element Plus 表单校验器：邮箱可选，填写了就必须合法
export function optionalEmailValidator(_rule, value, callback) {
  if (!value || !String(value).trim()) {
    callback()
    return
  }
  if (!isValidEmail(value)) {
    callback(new Error('邮箱格式不正确，请输入有效的邮箱地址'))
    return
  }
  callback()
}
