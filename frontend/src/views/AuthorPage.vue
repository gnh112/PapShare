<!-- src/views/AuthorPage.vue -->
<template>
  <div class="author-page">
    <!-- 顶部作者卡片 -->
    <el-card shadow="never" class="author-header">
      <div class="author-info">
        <el-avatar :size="80" :src="authorInfo?.avatar || defaultAvatar" />
        <div class="info-text">
          <h2>{{ authorInfo?.name || authorInfo?.username || '未知作者' }}</h2>
          <p class="stats">共上传了 {{ total }} 张壁纸</p>
        </div>
      </div>
    </el-card>

    <!-- 作品列表 -->
    <div class="works-section">
      <h3>他的作品</h3>

      <el-skeleton v-if="loading && list.length === 0" :rows="5" animated />
      <el-empty v-else-if="list.length === 0" description="该作者还没有上传过壁纸" />

      <el-row v-else :gutter="20">
        <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
          <WallpaperCard :wallpaper="item" />
        </el-col>
      </el-row>

      <div v-if="list.length > 0" class="load-more">
        <el-button v-if="list.length < total" :loading="loading" @click="fetchData(false)">
          加载更多
        </el-button>
        <span v-else class="no-more">— 已经到底啦 —</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import WallpaperCard from '@/components/WallpaperCard.vue'
import { getUserWallpapers } from '@/api/wallpaper'

const route = useRoute()
const authorInfo = ref(null)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(12)
const loading = ref(false)
const defaultAvatar = 'https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png'

async function fetchData(reset = true) {
  loading.value = true
  try {
    if (reset) {
      page.value = 1
      list.value = []
    }

    const data = await getUserWallpapers(route.params.id, {
      page: page.value,
      page_size: pageSize.value
    })

    const items = data.items || []
    list.value = reset ? items : [...list.value, ...items]
    total.value = data.total ?? items.length
    page.value += 1

    // 从作品里提取作者信息用于头部展示（如果列表不为空）
    if (items.length > 0 && items[0].author) {
      authorInfo.value = items[0].author
    } else if (route.query.name) {
      // 如果没作品，且路由带了名字参数，直接展示
      authorInfo.value = { name: route.query.name, avatar: route.query.avatar }
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchData(true)
})
</script>

<style scoped>
.author-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}
.author-header {
  margin-bottom: 30px;
  background: linear-gradient(135deg, #f0f2f5 0%, #ffffff 100%);
  border-radius: 12px;
}
.author-info {
  display: flex;
  align-items: center;
  gap: 20px;
}
.info-text h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: #303133;
}
.stats {
  margin: 0;
  color: #909399;
  font-size: 14px;
}
.works-section h3 {
  font-size: 20px;
  margin-bottom: 16px;
  border-left: 4px solid #409eff;
  padding-left: 10px;
}
.load-more {
  text-align: center;
  margin-top: 30px;
}
.no-more {
  color: #c0c4cc;
  font-size: 13px;
}
@media (max-width: 768px) {
  .author-page {
    padding: 0 0 24px;
  }
  .author-header {
    margin-bottom: 20px;
  }
  .author-info {
    gap: 14px;
  }
  .info-text h2 {
    font-size: 20px;
  }
  .works-section h3 {
    font-size: 18px;
  }
}
</style>
