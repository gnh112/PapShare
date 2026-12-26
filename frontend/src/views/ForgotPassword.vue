<!-- src/views/ForgotPassword.vue -->
<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <div class="auth-title">
        <div class="big">🔑</div>
        <h2>找回密码</h2>
        <p>输入注册时绑定的邮箱，用验证码重置密码</p>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="注册邮箱" prop="email">
          <el-input
            v-model="form.email"
            size="large"
            placeholder="请输入注册时绑定的邮箱"
            clearable
          />
        </el-form-item>

        <el-form-item label="邮箱验证码" prop="code">
          <div class="code-row">
            <el-input
              v-model="form.code"
              size="large"
              placeholder="6 位验证码"
              maxlength="6"
              @keyup.enter="onSubmit"
            />
            <el-button
              size="large"
              class="code-btn"
              :disabled="countdown > 0 || sendingCode"
              :loading="sendingCode"
              @click="onSendCode"
            >
              {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
            </el-button>
          </div>
        </el-form-item>

        <el-form-item label="新密码" prop="new_password">
          <el-input
            v-model="form.new_password"
            type="password"
            show-password
            size="large"
            placeholder="至少 6 位"
          />
        </el-form-item>

        <el-form-item label="确认新密码" prop="confirm">
          <el-input
            v-model="form.confirm"
            type="password"
            show-password
            size="large"
            placeholder="请再次输入新密码"
            @keyup.enter="onSubmit"
          />
        </el-form-item>

        <el-button
          type="primary"
          size="large"
          style="width: 100%; margin-top: 10px"
          :loading="resetting"
          @click="onSubmit"
        >
          重置密码
        </el-button>
      </el-form>

      <div class="auth-foot">想起密码了？<router-link to="/login">返回登录</router-link></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { sendResetCodeApi, resetPasswordApi } from '@/api/auth'
import { isValidEmail, normalizeEmail } from '@/utils/validators'

const router = useRouter()
const formRef = ref()
const sendingCode = ref(false)
const resetting = ref(false)
const countdown = ref(0)
let timer = null

const form = reactive({
  email: '',
  code: '',
  new_password: '',
  confirm: ''
})

const validateEmail = (_rule, value, callback) => {
  if (!value || !String(value).trim()) {
    callback(new Error('请输入注册邮箱'))
  } else if (!isValidEmail(value)) {
    callback(new Error('邮箱格式不正确，请输入有效的邮箱地址'))
  } else {
    callback()
  }
}

const rules = {
  email: [{ validator: validateEmail, trigger: 'blur' }],
  code: [
    { required: true, message: '请输入邮箱验证码', trigger: 'blur' },
    { pattern: /^\d{6}$/, message: '验证码为 6 位数字', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' }
  ],
  confirm: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_, value, cb) =>
        value === form.new_password ? cb() : cb(new Error('两次输入的密码不一致')),
      trigger: 'blur'
    }
  ]
}

function startCountdown(seconds = 60) {
  countdown.value = seconds
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})

async function onSendCode() {
  // 发送前单独校验邮箱
  if (!form.email || !String(form.email).trim()) {
    return ElMessage.warning('请先输入注册邮箱')
  }
  if (!isValidEmail(form.email)) {
    return ElMessage.warning('邮箱格式不正确')
  }

  sendingCode.value = true
  try {
    const res = await sendResetCodeApi(normalizeEmail(form.email))
    ElMessage.success('验证码已发送，请注意查收（10 分钟内有效）')
    startCountdown(60)

    // 开发模式：后端未配置 SMTP 且开启 RESET_CODE_ECHO 时直接回显验证码
    if (res?.dev_code) {
      form.code = res.dev_code
      ElMessage.warning(`开发模式未配置邮箱服务，验证码为：${res.dev_code}（已自动填入）`)
    }
  } catch (e) {
    /* 错误提示由请求拦截器统一处理 */
  } finally {
    sendingCode.value = false
  }
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    resetting.value = true
    try {
      await resetPasswordApi({
        email: normalizeEmail(form.email),
        code: form.code.trim(),
        new_password: form.new_password
      })
      ElMessage.success('密码重置成功，请使用新密码登录')
      router.replace('/login')
    } catch (e) {
      /* 拦截器已提示（如验证码错误、过期等） */
    } finally {
      resetting.value = false
    }
  })
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.auth-card {
  width: 420px;
  border-radius: 14px;
  padding: 10px 14px;
}
.auth-title {
  text-align: center;
  margin-bottom: 20px;
}
.auth-title .big {
  font-size: 40px;
}
.auth-title h2 {
  margin: 8px 0 4px;
}
.auth-title p {
  margin: 0;
  font-size: 13px;
  color: #909399;
}
.code-row {
  display: flex;
  gap: 10px;
  width: 100%;
}
.code-btn {
  flex-shrink: 0;
  width: 120px;
}
.auth-foot {
  margin-top: 14px;
  text-align: center;
  font-size: 13px;
  color: #606266;
}
.auth-foot a {
  color: var(--el-color-primary);
}
</style>
