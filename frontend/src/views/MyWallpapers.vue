<!-- src/views/MyWallpapers.vue -->
<template>
  <div class="my-wallpapers">
    <div class="header">
      <h2>我的上传</h2>
      <el-button type="primary" @click="$router.push('/upload')">继续上传</el-button>
    </div>

    <el-skeleton v-if="loading && list.length === 0" :rows="6" animated />

    <el-empty v-else-if="list.length === 0" description="你还没有上传过壁纸哦~" />

    <el-row v-else :gutter="20" class="card-grid">
      <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
        <div class="card-wrapper">
          <WallpaperCard :wallpaper="item" />
          <div class="manage-actions">
            <el-button
              type="danger"
              size="small"
              plain
              style="width: 100%"
              @click="handleDelete(item)"
            >
              删除
            </el-button>
          </div>
        </div>
      </el-col>
    </el-row>

    <div v-if="list.length > 0" class="load-more">
      <el-button v-if="list.length < total" :loading="loading" @click="fetchList(false)">
        加载更多
      </el-button>
      <span v-else class="no-more">— 已经到底啦 —</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import WallpaperCard from '@/components/WallpaperCard.vue'
import { getMyWallpapers, deleteWallpaper } from '@/api/wallpaper'

const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(12)
const loading = ref(false)

async function fetchList(reset = true) {
  loading.value = true
  try {
    if (reset) {
      page.value = 1
      list.value = []
    }
    const data = await getMyWallpapers({
      page: page.value,
      page_size: pageSize.value
    })
    const items = data.items || []
    list.value = reset ? items : [...list.value, ...items]
    total.value = data.total ?? items.length
    page.value += 1
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

async function handleDelete(item) {
  try {
    await ElMessageBox.confirm(`确定要删除壁纸《${item.title}》吗？此操作不可恢复。`, '删除确认', {
      type: 'warning'
    })
    await deleteWallpaper(item.id)
    ElMessage.success('删除成功')
    // 从本地列表移除，不用重新请求接口，体验更好
    list.value = list.value.filter((w) => w.id !== item.id)
    total.value -= 1
  } catch (e) {
    if (e !== 'cancel') console.error(e)
  }
}

onMounted(() => {
  fetchList(true)
})
</script>

<style scoped>
.my-wallpapers {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}
.card-wrapper {
  margin-bottom: 20px;
}
.manage-actions {
  margin-top: -10px; /* 往卡片下面贴合一点 */
  margin-bottom: 16px;
}
.load-more {
  text-align: center;
  margin-top: 20px;
}
.no-more {
  color: #c0c4cc;
  font-size: 13px;
}
.header h2 {
  margin: 0;
}
@media (max-width: 768px) {
  .my-wallpapers {
    padding: 0 0 24px;
  }
}
</style>
