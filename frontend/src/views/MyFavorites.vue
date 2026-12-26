<!-- src/views/MyFavorites.vue -->
<template>
  <div class="my-favorites">
    <div class="header">
      <h2>我的收藏</h2>
    </div>

    <el-skeleton v-if="loading && list.length === 0" :rows="6" animated />

    <el-empty v-else-if="list.length === 0" description="你还没有收藏过壁纸哦~" />

    <el-row v-else :gutter="20" class="card-grid">
      <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
        <div class="card-wrapper">
          <!-- 复用你的壁纸卡片 -->
          <WallpaperCard :wallpaper="item" />

          <!-- 卡片下方加一个取消收藏按钮，方便操作 -->
          <div class="manage-actions">
            <el-button
              type="warning"
              size="small"
              plain
              style="width: 100%"
              :loading="item.unfavoriting"
              @click="handleUnfavorite(item)"
            >
              取消收藏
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
import { ElMessage } from 'element-plus'
import WallpaperCard from '@/components/WallpaperCard.vue'
// 引入接口
import { getMyFavorites, favoriteWallpaper } from '@/api/wallpaper'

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
    const data = await getMyFavorites({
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

// 取消收藏逻辑
async function handleUnfavorite(item) {
  item.unfavoriting = true
  try {
    // 再次调用这个接口，就是取消收藏（后端逻辑是 toggle）
    await favoriteWallpaper(item.id)
    ElMessage.success('已取消收藏')
    // 从当前列表中移除该项，不用刷新整个页面
    list.value = list.value.filter((w) => w.id !== item.id)
    total.value -= 1
  } catch (e) {
    console.error(e)
  } finally {
    item.unfavoriting = false
  }
}

onMounted(() => {
  fetchList(true)
})
</script>

<style scoped>
.my-favorites {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}
.header {
  margin-bottom: 24px;
}
.card-wrapper {
  margin-bottom: 20px;
}
.manage-actions {
  margin-top: -10px;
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
  .my-favorites {
    padding: 0 0 24px;
  }
}
</style>
