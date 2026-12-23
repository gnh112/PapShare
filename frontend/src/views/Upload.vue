<!-- src/views/Upload.vue -->
<template>
  <el-card shadow="never" class="upload-card">
    <div class="section-title"><span>上传壁纸</span></div>
    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="上传后需要管理员审核通过才会公开展示，请确保图片版权合规。"
      style="margin-bottom: 20px"
    />

    <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
      <el-form-item label="图片文件" prop="file">
        <el-upload
          drag
          class="uploader"
          :auto-upload="false"
          :limit="1"
          accept="image/jpeg,image/png,image/webp,image/gif"
          :file-list="fileList"
          :on-change="onFileChange"
          :on-remove="onFileRemove"
          :on-exceed="onExceed"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">拖拽图片到此处，或 <em>点击选择</em></div>
          <template #tip>
            <div class="el-upload__tip">
              支持 jpg / png / webp / gif，单张不超过 20MB，建议分辨率 1920×1080 以上
            </div>
          </template>
        </el-upload>
        <div v-if="previewUrl" class="preview">
          <el-image :src="previewUrl" fit="contain" />
        </div>
      </el-form-item>

      <el-form-item label="标题" prop="title">
        <el-input
          v-model="form.title"
          maxlength="60"
          show-word-limit
          placeholder="给壁纸起个名字"
        />
      </el-form-item>

      <el-form-item label="描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          maxlength="300"
          show-word-limit
          placeholder="介绍一下这张壁纸（选填）"
        />
      </el-form-item>

      <el-form-item label="标签" prop="tags">
        <el-select
          v-model="form.tags"
          multiple
          filterable
          allow-create
          default-first-option
          :multiple-limit="10"
          placeholder="选择或输入标签后回车创建"
          style="width: 100%"
        >
          <el-option
            v-for="t in tagOptions"
            :key="t.id || t.name"
            :label="tagName(t)"
            :value="tagName(t)"
          />
        </el-select>
        <div class="tip">最多 10 个标签，便于别人搜索到你</div>
      </el-form-item>

      <el-form-item>
        <el-button type="primary" :loading="uploading" @click="submit">
          {{ uploading ? `上传中 ${progress}%` : '提交审核' }}
        </el-button>
        <el-button @click="$router.back()">取消</el-button>
      </el-form-item>
    </el-form>

    <el-progress v-if="uploading" :percentage="progress" :stroke-width="10" />
  </el-card>
</template>

<script setup>
import { ref, reactive, onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadWallpaper } from '@/api/wallpaper'
import { compressImage, needsCompress } from '@/utils/image'

const router = useRouter()
const formRef = ref()
const fileList = ref([])
const uploading = ref(false)
const progress = ref(0)
const previewUrl = ref('')
const tagOptions = ref([])

const form = reactive({
  file: null,
  title: '',
  description: '',
  tags: []
})

const rules = {
  file: [{ required: true, message: '请选择图片', trigger: 'change' }],
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  tags: [
    { required: true, type: 'array', min: 1, message: '请至少添加一个标签', trigger: 'change' }
  ]
}

const MAX_SIZE = 20 * 1024 * 1024

function tagName(t) {
  return typeof t === 'string' ? t : t.name
}

function onFileChange(uploadFile) {
  const raw = uploadFile.raw
  if (!raw) return
  if (raw.size > MAX_SIZE) {
    ElMessage.error('图片不能超过 20MB')
    fileList.value = []
    form.file = null
    return
  }
  form.file = raw
  fileList.value = [uploadFile]
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = URL.createObjectURL(raw)
  formRef.value?.validateField('file')
}

function onFileRemove() {
  form.file = null
  fileList.value = []
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
}

function onExceed(files) {
  fileList.value = []
  form.file = null
  const el = document.querySelector('.uploader input[type=file]')
  if (el) el.value = ''
  onFileChange({ raw: files[0], name: files[0].name, url: '' })
}

async function submit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    uploading.value = true
    progress.value = 0
    try {
      let file = form.file
      // 大图先压缩，避免弱网下超过 30 秒被前端判成超时
      if (needsCompress(file)) {
        ElMessage.info('图片较大，正在压缩后上传…')
        file = await compressImage(file)
      }

      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', form.title)
      fd.append('description', form.description || '')
      form.tags.forEach((t) => fd.append('tags', t))
      await uploadWallpaper(fd, (p) => (progress.value = p))
      ElMessage.success('提交成功，请等待管理员审核')
      router.push('/')
    } catch (e) {
      /* 拦截器已提示 */
    } finally {
      uploading.value = false
    }
  })
}

// async function loadTags() {
//   try {
//     const data = await getTags({ limit: 100 })
//     tagOptions.value = Array.isArray(data) ? data : data.items || []
//   } catch (e) {}
// }

// onMounted(loadTags)
onBeforeUnmount(() => {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
})
</script>

<style scoped>
.upload-card {
  border-radius: 10px;
  max-width: 860px;
  margin: 0 auto;
}
.uploader {
  width: 100%;
}
.preview {
  margin-top: 12px;
  max-width: 320px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;
}
.tip {
  font-size: 12px;
  color: #a8abb2;
  margin-top: 4px;
}
@media (max-width: 768px) {
  .upload-card :deep(.el-card__body) {
    padding: 14px;
  }
  /* 窄屏下表单标签放到输入框上方，避免 90px 标签把内容压窄 */
  .upload-card :deep(.el-form-item) {
    display: block;
  }
  .upload-card :deep(.el-form-item__label) {
    width: auto !important;
    justify-content: flex-start;
    margin-bottom: 6px;
  }
  .upload-card :deep(.el-form-item__content) {
    margin-left: 0 !important;
  }
  .preview {
    max-width: 100%;
  }
}
</style>
