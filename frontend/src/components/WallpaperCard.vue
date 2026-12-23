<!-- src/components/WallpaperCard.vue -->
<template>
  <div class="wp-card" @click="goDetail">
    <div class="cover">
      <el-image :src="cover" fit="cover" lazy class="img">
        <template #placeholder>
          <div class="img-ph">
            <el-icon class="is-loading"><Loading /></el-icon>
          </div>
        </template>
        <template #error>
          <div class="img-ph">加载失败</div>
        </template>
      </el-image>

      <el-tag
        v-if="wallpaper.status && wallpaper.status !== 'approved'"
        class="status-tag"
        :type="statusType"
        effect="dark"
        size="small"
      >
        {{ statusText }}
      </el-tag>

      <div class="actions">
        <button
          class="act"
          :class="{ active: wallpaper.liked }"
          title="点赞"
          @click.stop="toggleLike"
        >
          <el-icon><Pointer /></el-icon>
          <span>{{ wallpaper.like_count ?? 0 }}</span>
        </button>
        <button
          class="act"
          :class="{ active: wallpaper.favorited }"
          title="收藏"
          @click.stop="toggleFavorite"
        >
          <el-icon><Star /></el-icon>
          <span>{{ wallpaper.favorite_count ?? 0 }}</span>
        </button>
      </div>
    </div>

    <div class="meta">
      <div class="title" :title="wallpaper.title">{{ wallpaper.title }}</div>

      <!-- ★ 新增：作者显示 -->
      <div class="author-row" v-if="wallpaper.author">
        <!-- 用 @click.stop 阻止触发卡片本身的 goDetail -->
        <span class="author" @click.stop="goAuthor">
          @{{ wallpaper.author.name || wallpaper.author.username }}
        </span>
      </div>

      <div class="tag-row">
        <el-tag
          v-for="t in (wallpaper.tags || []).slice(0, 3)"
          :key="tagName(t)"
          size="small"
          type="info"
          effect="plain"
          @click.stop="goTag(tagName(t))"
        >
          {{ tagName(t) }}
        </el-tag>
      </div>

      <div class="stats">
        <span
          ><el-icon><View /></el-icon>{{ wallpaper.view_count ?? 0 }}</span
        >
        <span
          ><el-icon><Download /></el-icon>{{ wallpaper.download_count ?? 0 }}</span
        >
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Pointer, Star, View, Download, Loading } from '@element-plus/icons-vue'
// ★ 1. 引入真实的接口
import { likeWallpaper, favoriteWallpaper } from '@/api/wallpaper'
import { useUserStore } from '@/stores/user'

const props = defineProps({
  wallpaper: { type: Object, required: true }
})

const router = useRouter()
const userStore = useUserStore()

const cover = computed(
  () => props.wallpaper.thumb_url || props.wallpaper.thumbnail || props.wallpaper.url
)

const statusText = computed(
  () =>
    ({ pending: '审核中', rejected: '未通过', approved: '已通过' })[props.wallpaper.status] || ''
)
const statusType = computed(
  () =>
    ({ pending: 'warning', rejected: 'danger', approved: 'success' })[props.wallpaper.status] ||
    'info'
)

function tagName(t) {
  return typeof t === 'string' ? t : t.name
}

function goDetail() {
  router.push({ name: 'wallpaper', params: { id: props.wallpaper.id } })
}

function goTag(name) {
  router.push({ name: 'search', query: { keyword: name } })
}

function requireLogin() {
  if (!userStore.isLogin) {
    ElMessage.warning('请先登录')
    router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
    return false
  }
  return true
}

function goAuthor() {
  const author = props.wallpaper.author
  if (!author) return
  router.push({
    name: 'author',
    params: { id: author.id },
    // 把名字和头像带过去，防止对方主页没作品时头部为空
    query: { name: author.name || author.username, avatar: author.avatar }
  })
}

// ★ 2. 恢复真实的点赞请求
async function toggleLike() {
  if (!requireLogin()) return
  const wp = props.wallpaper
  try {
    // 你的后端把点赞/取消点赞写在同一个接口里了
    await likeWallpaper(wp.id)
    wp.liked = !wp.liked
    wp.like_count = wp.liked ? (wp.like_count || 0) + 1 : Math.max(0, (wp.like_count || 1) - 1)
  } catch (e) {
    /* 拦截器已提示 */
  }
}

// ★ 3. 恢复真实的收藏请求
async function toggleFavorite() {
  if (!requireLogin()) return
  const wp = props.wallpaper
  try {
    await favoriteWallpaper(wp.id)
    wp.favorited = !wp.favorited
    wp.favorite_count = wp.favorited
      ? (wp.favorite_count || 0) + 1
      : Math.max(0, (wp.favorite_count || 1) - 1)
    ElMessage.success(wp.favorited ? '收藏成功' : '已取消收藏')
  } catch (e) {
    /* 拦截器已提示 */
  }
}
</script>

<style scoped>
/* 样式保持你原来的不变 */
.wp-card {
  background: #fff;
  border-radius: 10px;
  overflow: hidden;
  cursor: pointer;
  transition:
    transform 0.2s,
    box-shadow 0.2s;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.wp-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
}
.cover {
  position: relative;
  width: 100%;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  background: #f0f2f5;
}
.img {
  width: 100%;
  height: 100%;
}
.img-ph {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;
  font-size: 13px;
}
.status-tag {
  position: absolute;
  top: 8px;
  left: 8px;
}
.actions {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 8px 10px;
  display: flex;
  gap: 8px;
  background: linear-gradient(to top, rgba(0, 0, 0, 0.55), transparent);
  opacity: 0;
  transition: opacity 0.2s;
}
.wp-card:hover .actions {
  opacity: 1;
}
.act {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: none;
  border-radius: 14px;
  padding: 2px 10px;
  font-size: 12px;
  color: #fff;
  background: rgba(255, 255, 255, 0.22);
  backdrop-filter: blur(4px);
  cursor: pointer;
}
.act:hover {
  background: rgba(255, 255, 255, 0.4);
}
.act.active {
  color: #ffd04b;
}
.meta {
  padding: 10px 12px 12px;
}
.title {
  font-size: 14px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ★ 新增作者行的样式 */
.author-row {
  margin-top: 4px;
  font-size: 12px;
}
.author {
  color: #409eff;
  cursor: pointer;
}
.author:hover {
  text-decoration: underline;
}

.tag-row {
  margin-top: 6px;
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  min-height: 20px;
}
.stats {
  margin-top: 8px;
  display: flex;
  gap: 14px;
  font-size: 12px;
  color: #909399;
}
.stats span {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}
/* 触屏设备没有 hover，点赞/收藏浮层常显，便于直接操作 */
@media (hover: none) {
  .actions {
    opacity: 1;
  }
}
</style>
