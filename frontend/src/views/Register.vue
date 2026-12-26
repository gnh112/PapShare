<!-- src/views/Register.vue -->
<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <div class="auth-title">
        <div class="big">🎨</div>
        <h2>注册账号</h2>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="账号" prop="username">
          <el-input v-model="form.username" size="large" placeholder="6-20 位字符" />
        </el-form-item>
        <el-form-item label="昵称" prop="name">
          <el-input v-model="form.name" size="large" placeholder="展示用的名字" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" size="large" placeholder="用于找回密码（可选）" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" size="large" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input
            v-model="form.confirm"
            size="large"
            type="password"
            show-password
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          style="width: 100%"
          :loading="loading"
          @click="onSubmit"
        >
          注册
        </el-button>
      </el-form>

      <div class="auth-foot">已有账号？<router-link to="/login">去登录</router-link></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { optionalEmailValidator, normalizeEmail } from '@/utils/validators'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const loading = ref(false)

const form = reactive({ username: '', name: '', email: '', password: '', confirm: '' })

const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    { min: 6, max: 20, message: '长度 6-20 位', trigger: 'blur' }
  ],
  name: [{ required: true, message: '请输入昵称', trigger: 'blur' }],
  email: [{ validator: optionalEmailValidator, trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' }
  ],
  confirm: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_, value, cb) =>
        value === form.password ? cb() : cb(new Error('两次输入的密码不一致')),
      trigger: 'blur'
    }
  ]
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    try {
      await userStore.register({
        username: form.username,
        name: form.name,
        email: normalizeEmail(form.email) || undefined,
        password: form.password
      })
      ElMessage.success('注册成功')
      router.replace('/')
    } catch (e) {
      /* ignore */
    } finally {
      loading.value = false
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
  max-width: calc(100vw - 32px);
  border-radius: 14px;
  padding: 10px 14px;
}
.auth-title {
  text-align: center;
  margin-bottom: 16px;
}
.auth-title .big {
  font-size: 40px;
}
.auth-title h2 {
  margin: 8px 0;
}
.auth-foot {
  margin-top: 10px;
  text-align: center;
  font-size: 13px;
  color: #606266;
}
.auth-foot a {
  color: var(--el-color-primary);
}
</style>
