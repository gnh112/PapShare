<!-- src/views/History.vue -->
<template>
  <div class="history-page">
    <el-card shadow="never">
      <div class="header-row">
        <el-tabs v-model="activeTab" @tab-change="handleTabChange">
          <el-tab-pane label="浏览记录" name="browse" />
          <el-tab-pane label="下载记录" name="download" />
        </el-tabs>

        <!-- 清空全部按钮 -->
        <el-button v-if="list.length > 0" type="danger" plain size="small" @click="handleClearAll">
          清空当前记录
        </el-button>
      </div>

      <div v-if="loading" class="skeleton-wrap">
        <el-skeleton :rows="5" animated />
      </div>

      <el-empty
        v-else-if="list.length === 0"
        :description="`暂无${activeTab === 'browse' ? '浏览' : '下载'}记录`"
      />

      <el-row v-else :gutter="20">
        <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
          <div class="card-wrapper">
            <WallpaperCard :wallpaper="item" />

            <!-- 单条删除按钮 -->
            <div class="delete-action">
              <el-button
                type="danger"
                size="small"
                plain
                style="width: 100%"
                @click="handleDelete(item.id)"
              >
                删除记录
              </el-button>
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 分页 -->
      <div class="pagination-wrap" v-if="total > 0">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import WallpaperCard from '@/components/WallpaperCard.vue'
import {
  getBrowseHistory,
  getDownloadHistory,
  deleteBrowseHistory,
  clearBrowseHistory,
  deleteDownloadHistory,
  clearDownloadHistory
} from '@/api/user'

const activeTab = ref('browse')
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(12)
const loading = ref(false)

async function fetchData() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }

    // 根据当前 Tab 调不同的接口
    const api = activeTab.value === 'browse' ? getBrowseHistory : getDownloadHistory
    const res = await api(params)

    list.value = res.items || []
    total.value = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

function handleTabChange() {
  page.value = 1
  list.value = []
  fetchData()
}

// 删除单条记录
async function handleDelete(id) {
  try {
    await ElMessageBox.confirm('确定要删除这条记录吗？', '提示', { type: 'warning' })

    if (activeTab.value === 'browse') {
      await deleteBrowseHistory(id)
    } else {
      await deleteDownloadHistory(id)
    }

    ElMessage.success('删除成功')
    // 前端移除，不用重新请求整个列表
    list.value = list.value.filter((item) => item.id !== id)
    total.value = Math.max(0, total.value - 1)
  } catch (e) {
    if (e !== 'cancel') console.error(e)
  }
}

// 清空全部记录
async function handleClearAll() {
  try {
    await ElMessageBox.confirm('确定要清空所有记录吗？此操作不可恢复。', '警告', { type: 'error' })

    if (activeTab.value === 'browse') {
      await clearBrowseHistory()
    } else {
      await clearDownloadHistory()
    }

    ElMessage.success('已清空记录')
    list.value = []
    total.value = 0
  } catch (e) {
    if (e !== 'cancel') console.error(e)
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.history-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}
.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
/* 去掉 tab 下边框，让头部更紧凑 */
:deep(.el-tabs__header) {
  margin-bottom: 0;
}
.card-wrapper {
  margin-bottom: 20px;
}
.delete-action {
  margin-top: -10px;
  margin-bottom: 16px;
}
.skeleton-wrap {
  padding: 20px;
}
.pagination-wrap {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
@media (max-width: 768px) {
  .history-page {
    padding: 0 0 24px;
  }
  .history-page :deep(.el-card__body) {
    padding: 14px;
  }
  .header-row {
    flex-wrap: wrap;
    gap: 6px;
  }
}
</style>
