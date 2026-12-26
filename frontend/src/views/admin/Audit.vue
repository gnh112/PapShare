<!-- src/views/admin/Audit.vue -->
<template>
  <div>
    <div class="flex-between" style="margin-bottom: 16px">
      <h2 style="margin: 0">壁纸审核</h2>
      <!-- <el-radio-group v-model="status" size="small" @change="fetchList">
        <el-radio-button value="pending">待审核</el-radio-button>
        <el-radio-button value="approved">已通过</el-radio-button>
        <el-radio-button value="rejected">已拒绝</el-radio-button>
      </el-radio-group> -->
    </div>

    <el-card shadow="never">
      <el-table v-loading="loading" :data="list" style="width: 100%">
        <el-table-column label="预览" width="120">
          <template #default="{ row }">
            <el-image
              :src="row.thumb_url || row.url"
              fit="cover"
              style="width: 80px; height: 100px; border-radius: 6px; cursor: pointer"
              :preview-src-list="[row.url]"
              preview-teleported
            />
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
        <el-table-column label="标签" min-width="160">
          <template #default="{ row }">
            <el-tag
              v-for="t in row.tags || []"
              :key="tagName(t)"
              size="small"
              type="info"
              effect="plain"
              style="margin-right: 4px"
            >
              {{ tagName(t) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上传者" width="130">
          <template #default="{ row }">{{
            row.author?.username || row.user?.username || '-'
          }}</template>
        </el-table-column>
        <el-table-column label="提交时间" width="170">
          <template #default="{ row }">{{ formatTime(row.create_time) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button type="success" size="small" @click="approve(row)">通过</el-button>
              <el-button type="danger" size="small" @click="reject(row)">拒绝</el-button>
            </template>
            <el-tooltip
              v-else-if="row.status === 'rejected'"
              :content="row.reject_reason || '无原因'"
            >
              <el-button text type="info" size="small">查看原因</el-button>
            </el-tooltip>
            <el-button
              text
              type="primary"
              size="small"
              @click="$router.push(`/wallpaper/${row.id}`)"
            >
              查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          background
          @current-change="fetchList"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getAdminWallpapers, auditWallpaper } from '@/api/admin'

const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const status = ref('pending')
const loading = ref(false)

function tagName(t) {
  return typeof t === 'string' ? t : t.name
}

function formatTime(t) {
  if (!t) return '-'
  const d = new Date(t)
  if (Number.isNaN(d.getTime())) return t
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function fetchList() {
  loading.value = true
  try {
    const data = await getAdminWallpapers({
      page: page.value,
      page_size: pageSize.value
      // status: status.value
    })
    list.value = Array.isArray(data) ? data : data.items || []
    total.value = Array.isArray(data) ? list.value.length : (data.total ?? list.value.length)
  } finally {
    loading.value = false
  }
}

async function approve(row) {
  await ElMessageBox.confirm(`确定通过《${row.title}》吗？`, '审核确认', { type: 'success' })
  await auditWallpaper(row.id, { status: 'approved' })
  ElMessage.success('已通过')
  fetchList()
}

async function reject(row) {
  const { value } = await ElMessageBox.prompt('请输入拒绝原因', '拒绝审核', {
    inputType: 'textarea',
    inputPlaceholder: '例如：图片不清晰 / 涉嫌侵权',
    inputValidator: (v) => (v && v.trim() ? true : '请填写原因')
  })
  await auditWallpaper(row.id, { status: 'rejected', reason: value })
  ElMessage.success('已拒绝')
  fetchList()
}

onMounted(fetchList)
</script>

<style scoped>
.pager {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}
</style>
