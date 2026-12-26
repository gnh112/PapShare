<!-- src/views/Search.vue -->
<template>
  <div class="search-page">
    <div class="header" v-if="keyword">
      搜索 "<span class="highlight">{{ keyword }}</span
      >" 的结果
      <span class="total">(共 {{ total }} 张)</span>
    </div>
    <div class="header" v-else>发现壁纸</div>

    <el-skeleton v-if="loading && list.length === 0" :rows="6" animated />

    <el-empty
      v-else-if="list.length === 0"
      :description="keyword ? '没有找到相关的壁纸，换个词试试？' : '暂无壁纸'"
    />

    <el-row v-else :gutter="16" class="card-grid">
      <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
        <WallpaperCard :wallpaper="item" />
      </el-col>
    </el-row>

    <!-- 加载更多 -->
    <div v-if="list.length > 0" class="load-more">
      <el-button v-if="list.length < total" :loading="loading" @click="fetchList(false)">
        加载更多（{{ list.length }} / {{ total }}）
      </el-button>
      <span v-else class="no-more">— 已经到底啦 —</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import WallpaperCard from '@/components/WallpaperCard.vue'
import { getWallpapers } from '@/api/wallpaper'

const route = useRoute()
const keyword = ref('')
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(24)
const loading = ref(false)

// 监听路由参数变化（如果在搜索页再次搜索，页面不会刷新，只会变参数）
watch(
  () => route.query.keyword,
  (newVal) => {
    keyword.value = newVal || ''
    fetchList(true)
  },
  { immediate: true } // 首次进入页面立即执行
)

async function fetchList(reset = true) {
  loading.value = true
  try {
    if (reset) {
      page.value = 1
      list.value = []
    }

    const params = {
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined // 没关键词就查全部
    }

    const data = await getWallpapers(params)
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

onMounted(() => {
  // watch 里已经用了 immediate，这里其实可以不写 fetchList
})
</script>

<style scoped>
.search-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}
.header {
  font-size: 20px;
  font-weight: 500;
  margin-bottom: 24px;
  color: #303133;
}
.highlight {
  color: #409eff;
  margin: 0 4px;
}
.total {
  font-size: 14px;
  color: #909399;
  font-weight: normal;
}
.load-more {
  text-align: center;
  margin-top: 32px;
}
.no-more {
  color: #c0c4cc;
  font-size: 13px;
}
@media (max-width: 768px) {
  .search-page {
    padding: 4px 0 24px;
  }
  .header {
    font-size: 17px;
    margin-bottom: 14px;
  }
  .load-more {
    margin-top: 20px;
  }
}
</style>
