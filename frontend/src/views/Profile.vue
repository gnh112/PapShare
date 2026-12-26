<!-- src/views/Profile.vue -->
<template>
  <div class="profile-page">
    <el-row :gutter="20" class="profile-row">
      <!-- 左侧：基本信息卡片 -->
      <el-col :xs="24" :md="8">
        <el-card shadow="never" class="user-card">
          <div class="avatar-box">
            <el-avatar :size="100" :src="userStore.user?.avatar || defaultAvatar" />
            <div class="username">{{ userStore.user?.name || userStore.user?.username }}</div>
            <div style="font-size: 12px; color: #909399; margin-bottom: 8px">
              账号：{{ userStore.user?.username }}
            </div>
            <el-tag size="small" :type="userStore.isAdmin ? 'danger' : 'info'">
              {{ userStore.isAdmin ? '管理员' : '普通用户' }}
            </el-tag>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：修改表单 -->
      <el-col :xs="24" :md="16">
        <el-card shadow="never">
          <el-tabs v-model="activeTab">
            <!-- Tab 1: 修改资料 -->
            <el-tab-pane label="修改资料" name="profile">
              <el-form
                :model="profileForm"
                label-width="80px"
                style="max-width: 400px; margin-top: 20px"
              >
                <el-form-item label="头像">
                  <el-upload
                    class="avatar-uploader"
                    action="/api/files/upload"
                    :show-file-list="false"
                    :headers="uploadHeaders"
                    :on-success="handleAvatarSuccess"
                    :before-upload="beforeAvatarUpload"
                  >
                    <el-avatar v-if="profileForm.avatar" :src="profileForm.avatar" :size="60" />
                    <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
                  </el-upload>
                </el-form-item>

                <el-form-item label="昵称">
                  <el-input v-model="profileForm.name" placeholder="请输入昵称" />
                </el-form-item>

                <el-form-item label="邮箱">
                  <el-input v-model="profileForm.email" placeholder="请输入邮箱" />
                </el-form-item>

                <el-form-item>
                  <el-button type="primary" :loading="saving" @click="saveProfile"
                    >保存修改</el-button
                  >
                </el-form-item>
              </el-form>
            </el-tab-pane>

            <!-- Tab 2: 修改密码 -->
            <el-tab-pane label="修改密码" name="password">
              <el-form
                :model="passwordForm"
                label-width="80px"
                style="max-width: 400px; margin-top: 20px"
              >
                <el-form-item label="原密码">
                  <el-input v-model="passwordForm.old_password" type="password" show-password />
                </el-form-item>

                <el-form-item label="新密码">
                  <el-input v-model="passwordForm.new_password" type="password" show-password />
                </el-form-item>

                <el-form-item label="确认密码">
                  <el-input v-model="passwordForm.confirm_password" type="password" show-password />
                </el-form-item>

                <el-form-item>
                  <el-button type="danger" :loading="changingPwd" @click="changePassword"
                    >确认修改</el-button
                  >
                </el-form-item>
              </el-form>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { updateProfile, updatePassword } from '@/api/user'
import { isValidEmail, normalizeEmail } from '@/utils/validators'
import { getToken } from '@/utils/auth'

const userStore = useUserStore()
const activeTab = ref('profile')
const saving = ref(false)
const changingPwd = ref(false)
const defaultAvatar = 'https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png'

// 携带 token 上传头像
const uploadHeaders = {
  Authorization: `Bearer ${getToken()}`
}

// 表单数据
const profileForm = reactive({
  name: '',
  email: '',
  avatar: ''
})

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

// 初始化数据
onMounted(async () => {
  // 1. 先用缓存里的数据垫底（防止页面闪烁）
  if (userStore.user) {
    profileForm.name = userStore.user.name || ''
    profileForm.email = userStore.user.email || ''
    profileForm.avatar = userStore.user.avatar || ''
  }

  // 2. 强制向后端请求 GET /user/me 拉取最新数据
  try {
    const freshUser = await userStore.fetchMe()
    if (freshUser) {
      // 3. 拿到最新数据后，覆盖表单，保证和数据库一模一样
      profileForm.name = freshUser.name || freshUser.username // 兜底
      profileForm.email = freshUser.email || ''
      profileForm.avatar = freshUser.avatar || ''
      console.log('从后端拉到的最新资料:', freshUser)
    }
  } catch (e) {
    console.error('拉取最新资料失败', e)
  }
})

// 头像上传前校验
function beforeAvatarUpload(file) {
  const isImage = file.type === 'image/jpeg' || file.type === 'image/png'
  const isLt2M = file.size / 1024 / 1024 < 2
  if (!isImage) ElMessage.error('头像只能是 JPG 或 PNG 格式!')
  if (!isLt2M) ElMessage.error('头像大小不能超过 2MB!')
  return isImage && isLt2M
}

// 头像上传成功
function handleAvatarSuccess(res) {
  console.log('头像上传返回的原始数据:', res) // 建议先打印看看

  // ★ 重点：原生上传不走 Axios 拦截器，所以真实数据在 res.data 里
  if (res && res.code === 200 && res.data && res.data.url) {
    profileForm.avatar = res.data.url
    ElMessage.success('头像上传成功，请点击下方“保存修改”生效')
  } else {
    ElMessage.error(res.message || '上传失败')
  }
}

// 保存资料
async function saveProfile() {
  if (!profileForm.name) return ElMessage.warning('昵称不能为空')
  const email = normalizeEmail(profileForm.email)
  if (email && !isValidEmail(email)) {
    return ElMessage.warning('邮箱格式不正确，请输入有效的邮箱地址')
  }
  profileForm.email = email
  saving.value = true
  try {
    await updateProfile({ ...profileForm, email })
    ElMessage.success('资料修改成功')
    // 刷新 store 里的用户信息
    await userStore.fetchMe()
  } catch (e) {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

// 修改密码
async function changePassword() {
  if (!passwordForm.old_password || !passwordForm.new_password) {
    return ElMessage.warning('请填写完整密码')
  }
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    return ElMessage.warning('两次输入的新密码不一致')
  }

  changingPwd.value = true
  try {
    await updatePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    ElMessage.success('密码修改成功，请重新登录')
    // 清空 token 并跳转登录
    userStore.logout()
    window.location.href = '/login'
  } catch (e) {
    /* 拦截器已提示 */
  } finally {
    changingPwd.value = false
  }
}
</script>

<style scoped>
.profile-page {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;
}
.profile-row {
  row-gap: 16px;
}
.user-card {
  text-align: center;
  padding: 20px 0;
}
.avatar-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.username {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}
.avatar-uploader {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: 0.3s;
}
.avatar-uploader:hover {
  border-color: #409eff;
}
.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 60px;
  height: 60px;
  line-height: 60px;
  text-align: center;
}
@media (max-width: 768px) {
  .profile-page {
    padding: 0 0 24px;
  }
  .user-card {
    padding: 12px 0;
  }
}
</style>
