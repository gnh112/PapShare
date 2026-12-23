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
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUser } from '@/utils/user' // 引入你刚写的 Hook
import { loginApi } from '@/api/auth' // 引入接口

const router = useRouter()
const { saveLoginData } = useUser() // 从 Hook 里解构出保存登录数据的方法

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
    // 1. 调用接口
    const res = await loginApi(form)

    // 2. 打印出来看看！（建议你测试时加上这句，看看结构）
    console.log('登录接口返回的数据:', res)

    // 3. 关键：因为拦截器 return 的是整个 data，所以真实数据在 res.data 里
    // res = { code: 200, message: '操作成功', data: { token: 'eyJ...', user: {...} } }
    if (res && res.token) {
      saveLoginData(res) // res 里面包含 token 和 user，直接传进去
      ElMessage.success('登录成功')
      router.push('/')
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
