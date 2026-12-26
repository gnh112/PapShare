<!-- src/views/Home.vue -->
<template>
  <div class="home">
    <!-- 推荐位：没有推荐数据时不占位，避免首页首屏被空状态占掉半屏 -->
    <section class="recommend" v-if="recLoading || recommendList.length">
      <div class="section-title">
        <span>为你推荐</span>
        <el-button text :icon="Refresh" :loading="recLoading" @click="loadRecommend">换一批</el-button>
      </div>

      <el-skeleton v-if="recLoading" :rows="4" animated />
      <el-row v-else :gutter="16" class="card-grid">
        <el-col
          v-for="item in recommendList"
          :key="item.id"
          :xs="12"
          :sm="8"
          :md="6"
          :lg="6"
          :xl="4"
        >
          <WallpaperCard :wallpaper="item" />
        </el-col>
      </el-row>
    </section>

    <div class="main-area">
      <!-- 左侧标签栏 -->
      <aside class="sidebar">
        <div class="side-card">
          <div class="side-title">热门标签</div>
          <div v-if="hotTags.length" class="tag-cloud">
            <el-tag
              v-for="t in hotTags"
              :key="t.id"
              type="info"
              effect="plain"
              class="cloud-tag"
              style="cursor: pointer; margin-bottom: 8px"
              @click="toggleTag(t.name)"
            >
              {{ t.name }} ({{ t.count }})
            </el-tag>
          </div>
          <div v-else class="tag-empty">暂无标签</div>
        </div>
      </aside>

      <!-- 右侧列表 -->
      <div class="content">
        <div class="toolbar">
          <div class="section-title" style="margin: 0">
            <span>{{ activeTags.length ? '筛选结果' : sortLabel }}</span>
          </div>
          <div class="toolbar-right">
            <el-radio-group v-model="sort" size="small" @change="fetchList(true)">
              <el-radio-button value="latest">最新</el-radio-button>
              <el-radio-button value="hot">最热</el-radio-button>
              <el-radio-button value="likes">点赞</el-radio-button>
              <el-radio-button value="favorites">收藏</el-radio-button>
              <el-radio-button value="downloads">下载</el-radio-button>
            </el-radio-group>
          </div>
        </div>

        <div v-if="activeTags.length" class="active-filters">
          <el-tag v-for="t in activeTags" :key="t" closable type="primary" @close="toggleTag(t)">
            {{ t }}
          </el-tag>
          <el-button text size="small" @click="clearTags">清空</el-button>
        </div>

        <el-skeleton v-if="loading && !list.length" :rows="6" animated />
        <el-empty v-else-if="!list.length" description="还没有壁纸，快去上传第一张吧~" />

        <el-row v-else :gutter="16" class="card-grid">
          <el-col v-for="item in list" :key="item.id" :xs="12" :sm="8" :md="6" :lg="6" :xl="4">
            <WallpaperCard :wallpaper="item" />
          </el-col>
        </el-row>

        <div v-if="list.length" class="load-more">
          <el-button v-if="list.length < total" :loading="loading" @click="fetchList(false)">
            加载更多（{{ list.length }} / {{ total }}）
          </el-button>
          <span v-else class="no-more">— 已经到底啦 —</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import WallpaperCard from '@/components/WallpaperCard.vue'
import { getWallpapers, getTags, getRecommend } from '@/api/wallpaper'
import { useRouter } from 'vue-router'
const router = useRouter()
const recommendList = ref([])
const recLoading = ref(false)
const hotTags = ref([])

const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(24)
const sort = ref('latest')

// 列表标题跟随当前排序
const SORT_LABELS = {
  latest: '最新壁纸',
  hot: '最热壁纸',
  likes: '点赞最多',
  favorites: '收藏最多',
  downloads: '下载最多'
}
const sortLabel = computed(() => SORT_LABELS[sort.value] || '壁纸列表')
const loading = ref(false)
const activeTags = ref([])

function tagName(t) {
  return typeof t === 'string' ? t : t.name
}

// 推荐：登录用户由后端按浏览/下载/点赞/收藏标签偏好个性化，访客走热门；
// “换一批”时带上新的随机种子和当前屏 id（exclude），尽量避免连续重复
const recSeed = ref(Date.now())
async function loadRecommend() {
  recLoading.value = true
  try {
    const params = { limit: 12, seed: recSeed.value }
    if (recommendList.value.length) {
      params.exclude = recommendList.value.map((item) => item.id).join(',')
    }
    const data = await getRecommend(params)
    recommendList.value = data.items || []
    recSeed.value = Math.floor(Math.random() * 1_000_000_000)
  } catch (e) {
    // 请求拦截器已统一提示；失败时保留当前推荐，不清空成“暂无推荐”
  } finally {
    recLoading.value = false
  }
}

// ★ 3. 标签接口（后端暂无，直接返回空）
async function loadTags() {
  try {
    // 调接口获取热门标签
    const data = await getTags({ limit: 30 })
    hotTags.value = data || []
  } catch (e) {
    console.error('获取热门标签失败', e)
  }
}

// ★ 4. 列表接口（去掉 tags 参数）
async function fetchList(reset = true) {
  loading.value = true
  try {
    if (reset) {
      page.value = 1
      list.value = []
    }
    const data = await getWallpapers({
      page: page.value,
      page_size: pageSize.value,
      sort: sort.value
    })
    const items = data.items || []
    list.value = reset ? items : [...list.value, ...items]
    total.value = data.total ?? items.length
    page.value += 1
  } catch (e) {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

function toggleTag(name) {
  // 点击标签直接跳到搜索页
  router.push({ name: 'search', query: { keyword: name } })
}

function clearTags() {
  activeTags.value = []
  fetchList(true)
}

onMounted(() => {
  loadTags()
  loadRecommend()
  fetchList(true)
})
</script>

<style scoped>
.recommend {
  margin-bottom: 32px;
}
.main-area {
  display: flex;
  gap: 20px;
  align-items: flex-start;
}
.sidebar {
  width: 220px;
  flex-shrink: 0;
  position: sticky;
  top: 80px;
}
.side-card {
  background: #fff;
  border-radius: 10px;
  padding: 16px;
}
.side-title {
  font-weight: 600;
  margin-bottom: 12px;
}
.tag-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.cloud-tag {
  cursor: pointer;
}
.tag-empty {
  color: #c0c4cc;
  font-size: 13px;
}
.content {
  flex: 1;
  min-width: 0;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 10px;
}
.active-filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.load-more {
  text-align: center;
  margin-top: 28px;
}
.no-more {
  color: #c0c4cc;
  font-size: 13px;
}
@media (max-width: 768px) {
  .sidebar {
    display: none;
  }
  .toolbar-right {
    width: 100%;
  }
  .load-more {
    margin-top: 20px;
  }
}
</style>
