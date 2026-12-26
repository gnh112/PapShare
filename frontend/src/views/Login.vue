<!-- src/views/Login.vue -->
<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <div class="auth-title">
        <div class="big">🎨</div>
        <h2>登录账号</h2>
        <p>欢迎回来，请登录你的账号</p>
      </div>

      <el-form :model="form" label-position="top">
        <el-form-item label="用户名">
          <el-input
            v-model="form.username"
            size="large"
            placeholder="请输入账号"
            @keyup.enter="onLogin"
          />
        </el-form-item>

        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            size="large"
            placeholder="请输入密码"
            @keyup.enter="onLogin"
          />
        </el-form-item>

        <div class="form-extra">
          <router-link to="/forgot-password">忘记密码？</router-link>
        </div>

        <el-button
          type="primary"
          size="large"
          style="width: 100%; margin-top: 10px"
          :loading="loading"
          @click="onLogin"
        >
          登录
        </el-button>
      </el-form>

      <div class="auth-foot">还没有账号？<router-link to="/register">去注册</router-link></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const loading = ref(false)
const form = reactive({
  username: '',
  password: ''
})

const onLogin = async () => {
  if (!form.username || !form.password) {
    return ElMessage.warning('请输入账号和密码')
  }

  loading.value = true
  try {
    // 统一走 Pinia：登录成功后 token/user 立即写入响应式状态与本地存储，
    // 布局、菜单、头像无需刷新即可更新
    const res = await userStore.login(form)
    if (res && (res.token || res.access_token)) {
      ElMessage.success('登录成功')
      const redirect =
        typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/')
          ? route.query.redirect
          : '/'
      router.replace(redirect)
    } else {
      ElMessage.error('登录返回数据异常')
    }
  } catch (error) {
    // 错误提示已经在 request.js 的拦截器里统一处理了，这里不用写
  } finally {
    loading.value = false
  }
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
  width: 400px;
  max-width: calc(100vw - 32px);
  border-radius: 14px;
  padding: 10px 14px;
}
.auth-title {
  text-align: center;
  margin-bottom: 24px;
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
.form-extra {
  display: flex;
  justify-content: flex-end;
  margin: -4px 0 12px;
  font-size: 13px;
}
.form-extra a {
  color: var(--el-color-primary);
}
.auth-foot {
  margin-top: 16px;
  text-align: center;
  font-size: 13px;
  color: #606266;
}
.auth-foot a {
  color: var(--el-color-primary);
}
</style>
