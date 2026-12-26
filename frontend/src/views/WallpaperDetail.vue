<!-- src/views/WallpaperDetail.vue -->
<template>
  <div class="detail-page" v-loading="loading">
    <template v-if="wallpaper">
      <el-row :gutter="30">
        <!-- 左侧大图 -->
        <el-col :xs="24" :sm="24" :md="16">
          <div class="image-box">
            <el-image
              :src="wallpaper.url"
              fit="contain"
              class="main-img"
              :preview-src-list="[wallpaper.url]"
            />
          </div>
        </el-col>

        <!-- 右侧信息 -->
        <el-col :xs="24" :sm="24" :md="8">
          <el-card shadow="never" class="info-card">
            <h2 class="title">{{ wallpaper.title }}</h2>

            <div
              class="author-box"
              v-if="wallpaper.author"
              @click="goAuthor"
              style="cursor: pointer"
            >
              <el-avatar :size="36" :src="wallpaper.author.avatar || defaultAvatar" />
              <div class="author-info">
                <div class="name">{{ wallpaper.author.name || wallpaper.author.username }}</div>
                <div class="time" v-if="wallpaper.create_time">
                  {{ formatTime(wallpaper.create_time) }} 上传
                </div>
              </div>
            </div>

            <el-divider />

            <div class="desc" v-if="wallpaper.description">
              {{ wallpaper.description }}
            </div>
            <div class="desc" v-else>暂无描述</div>

            <div class="tags">
              <el-tag
                v-for="t in wallpaper.tags"
                :key="t"
                size="small"
                type="info"
                style="margin-right: 8px; margin-bottom: 8px"
              >
                {{ t }}
              </el-tag>
            </div>

            <el-divider />

            <div class="stats-row">
              <span
                ><el-icon><View /></el-icon> {{ wallpaper.view_count }} 浏览</span
              >
              <span
                ><el-icon><Download /></el-icon> {{ wallpaper.download_count }} 下载</span
              >
            </div>

            <!-- 操作按钮 -->
            <div class="action-btns">
              <el-button type="primary" size="large" style="flex: 1" @click="download">
                下载原图
              </el-button>
              <el-button
                :type="wallpaper.liked ? 'danger' : 'default'"
                size="large"
                circle
                @click="toggleLike"
              >
                <el-icon><Pointer /></el-icon>
              </el-button>
              <el-button
                :type="wallpaper.favorited ? 'warning' : 'default'"
                size="large"
                circle
                @click="toggleFavorite"
              >
                <el-icon><Star /></el-icon>
              </el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- ★ 评论区 -->
      <div class="comment-section">
        <h3>评论区 ({{ commentTotal }})</h3>

        <!-- 发评论框 -->
        <div class="comment-input" v-if="userStore.isLogin">
          <el-input
            v-model="newComment"
            type="textarea"
            :rows="3"
            :placeholder="
              replyTarget
                ? `回复 @${replyTarget.user?.name || replyTarget.user?.username}：`
                : '留下你的神评论吧...'
            "
            maxlength="200"
            show-word-limit
          />
          <div style="margin-top: 10px; display: flex; justify-content: space-between">
            <el-button v-if="replyTarget" @click="cancelReply" size="small">取消回复</el-button>
            <div style="flex: 1"></div>
            <el-button type="primary" :loading="submitting" @click="submitComment">
              发表评论
            </el-button>
          </div>
        </div>
        <div v-else class="login-tip">
          请 <router-link to="/login">登录</router-link> 后发表评论
        </div>

        <!-- 评论列表 -->
        <div class="comment-list" v-loading="commentLoading">
          <el-empty
            v-if="comments.length === 0 && !commentLoading"
            description="暂无评论，快来抢沙发吧~"
          />

          <div v-for="c in comments" :key="c.id" class="comment-item">
            <el-avatar
              :size="36"
              :src="c.user?.avatar || defaultAvatar"
              class="clickable"
              @click="goUserHome(c.user)"
            />
            <div class="c-content">
              <div class="c-header">
                <span class="c-name clickable" @click="goUserHome(c.user)">{{
                  c.user?.name || c.user?.username
                }}</span>

                <!-- 作者标识 -->
                <el-tag
                  v-if="c.user_id === wallpaper.author?.id"
                  type="danger"
                  size="small"
                  effect="dark"
                  >作者</el-tag
                >
                <!-- 置顶标识 -->
                <el-tag v-if="c.is_pinned" type="warning" size="small" effect="dark">置顶</el-tag>

                <span class="c-time">{{ formatTime(c.create_time) }}</span>

                <div class="c-actions">
                  <el-button type="primary" text size="small" @click="startReply(c)"
                    >回复</el-button
                  >

                  <!-- 只有壁纸作者能置顶 -->
                  <el-button
                    v-if="userStore.user?.id === wallpaper.author?.id"
                    type="warning"
                    text
                    size="small"
                    @click="handlePin(c)"
                  >
                    {{ c.is_pinned ? '取消置顶' : '置顶' }}
                  </el-button>

                  <!-- 自己或者管理员能删除 -->
                  <el-button
                    v-if="userStore.user?.id === c.user?.id || userStore.isAdmin"
                    type="danger"
                    text
                    size="small"
                    @click="handleDeleteComment(c.id)"
                  >
                    删除
                  </el-button>
                </div>
              </div>
              <div class="c-text">{{ c.content }}</div>

              <!-- 楼中楼（子回复） -->
              <div class="sub-replies" v-if="c.replies && c.replies.length > 0">
                <div v-for="r in c.replies" :key="r.id" class="reply-item">
                  <div class="c-header">
                    <span class="c-name clickable" @click="goUserHome(r.user)">{{
                      r.user?.name || r.user?.username
                    }}</span>
                    <el-tag
                      v-if="r.user_id === wallpaper.author?.id"
                      type="danger"
                      size="small"
                      effect="dark"
                      >作者</el-tag
                    >
                    <span class="c-time">{{ formatTime(r.create_time) }}</span>

                    <div class="c-actions">
                      <!-- 回复子评论时，传 c 作为父级，r 作为回复目标 -->
                      <el-button type="primary" text size="small" @click="startReply(c, r)"
                        >回复</el-button
                      >
                      <el-button
                        v-if="userStore.user?.id === r.user?.id || userStore.isAdmin"
                        type="danger"
                        text
                        size="small"
                        @click="handleDeleteComment(r.id)"
                      >
                        删除
                      </el-button>
                    </div>
                  </div>
                  <div class="c-text">
                    <!-- 如果这层楼中楼的父级ID不是顶级评论的ID，说明是回复同级的其他人 -->
                    <span class="reply-to" v-if="r.parent_id !== c.id">
                      回复 @{{ findReplyUsername(r.parent_id) }}：
                    </span>
                    {{ r.content }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 评论分页：加载更多顶级评论 -->
        <div v-if="comments.length" class="comment-more">
          <el-button
            v-if="comments.length < commentTotal"
            text
            :loading="commentLoading"
            @click="fetchComments(false)"
          >
            加载更多评论（{{ comments.length }} / {{ commentTotal }}）
          </el-button>
          <span v-else class="no-more-comments">— 没有更多评论了 —</span>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { View, Download, Pointer, Star } from '@element-plus/icons-vue'
import {
  getWallpaperDetail,
  likeWallpaper,
  favoriteWallpaper,
  downloadWallpaper,
  getComments,
  addComment,
  deleteComment,
  togglePinComment // ★ 新增的置顶接口
} from '@/api/wallpaper'
import { useUserStore } from '@/stores/user'
import { useRouter } from 'vue-router'
const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const wallpaper = ref(null)
const loading = ref(true)
const defaultAvatar = 'https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png'

// --- 原有逻辑 ---
async function fetchDetail() {
  loading.value = true
  try {
    const data = await getWallpaperDetail(route.params.id)
    wallpaper.value = data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString()
}

async function toggleLike() {
  if (!userStore.isLogin) return ElMessage.warning('请先登录')
  try {
    await likeWallpaper(wallpaper.value.id)
    wallpaper.value.liked = !wallpaper.value.liked
    wallpaper.value.like_count += wallpaper.value.liked ? 1 : -1
  } catch (e) {}
}

async function toggleFavorite() {
  if (!userStore.isLogin) return ElMessage.warning('请先登录')
  try {
    await favoriteWallpaper(wallpaper.value.id)
    wallpaper.value.favorited = !wallpaper.value.favorited
    wallpaper.value.favorite_count += wallpaper.value.favorited ? 1 : -1
    ElMessage.success(wallpaper.value.favorited ? '收藏成功' : '已取消收藏')
  } catch (e) {}
}

async function download() {
  try {
    const res = await downloadWallpaper(wallpaper.value.id)
    wallpaper.value.download_count += 1
    ElMessage.success('开始下载...')
    const link = document.createElement('a')
    link.href = res.url || wallpaper.value.url
    link.target = '_blank'
    link.download = wallpaper.value.title + '.jpg'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (e) {
    console.error('下载出错', e)
  }
}

// --- ★ 评论与回复逻辑 ---
const comments = ref([])
const commentTotal = ref(0)
const commentPage = ref(1)
const COMMENT_PAGE_SIZE = 10
const newComment = ref('')
const submitting = ref(false)
const commentLoading = ref(false)
const replyTarget = ref(null) // 记录正在回复的对象

// reset=true 回到第一页并替换；false 加载下一页并追加
async function fetchComments(reset = true) {
  if (reset) {
    commentPage.value = 1
    comments.value = []
  }
  commentLoading.value = true
  try {
    const res = await getComments(route.params.id, {
      page: commentPage.value,
      page_size: COMMENT_PAGE_SIZE
    })
    const items = res.items || []
    comments.value = reset ? items : [...comments.value, ...items]
    commentTotal.value = res.total || 0
    commentPage.value += 1
  } finally {
    commentLoading.value = false
  }
}

// 开始回复
function startReply(parComment, replyComment = null) {
  if (!userStore.isLogin) return ElMessage.warning('请先登录')

  // parent_id 永远传顶级评论的ID（维护二级树结构）
  // user 传被回复的那个人
  replyTarget.value = {
    id: parComment.id,
    user: replyComment ? replyComment.user : parComment.user
  }
}

function cancelReply() {
  replyTarget.value = null
}

async function submitComment() {
  if (!newComment.value.trim()) return ElMessage.warning('评论不能为空')
  submitting.value = true
  try {
    await addComment(route.params.id, {
      content: newComment.value.trim(),
      parent_id: replyTarget.value ? replyTarget.value.id : null // ★ 传 parent_id
    })
    ElMessage.success('发表成功')
    newComment.value = ''
    replyTarget.value = null
    fetchComments(true)
  } finally {
    submitting.value = false
  }
}

// 作者置顶/取消置顶
async function handlePin(comment) {
  try {
    await togglePinComment(route.params.id, comment.id)
    ElMessage.success(comment.is_pinned ? '已取消置顶' : '已置顶')
    fetchComments(true) // 刷新列表，后端会按置顶和时间重新排序
  } catch (e) {}
}

// 查找子回复被回复人的名字（用于显示 回复 @XXX：）
function findReplyUsername(parentId) {
  // 把所有顶级评论和子回复扁平化到一个数组
  const allReplies = comments.value.flatMap((c) => [c, ...(c.replies || [])])
  const target = allReplies.find((r) => r.id === parentId)
  return target?.user?.name || target?.user?.username || '未知'
}

async function handleDeleteComment(id) {
  try {
    await ElMessageBox.confirm('确定删除这条评论吗？', '提示', { type: 'warning' })
    await deleteComment(id)
    ElMessage.success('已删除')
    fetchComments(true)
  } catch (e) {
    if (e !== 'cancel') console.error(e)
  }
}

function goAuthor() {
  const author = wallpaper.value.author
  if (!author) return
  router.push({
    name: 'author',
    params: { id: author.id },
    query: { name: author.name || author.username, avatar: author.avatar }
  })
}

function goUserHome(user) {
  if (!user) return
  router.push({
    name: 'author',
    params: { id: user.id },
    query: { name: user.name || user.username, avatar: user.avatar }
  })
}
onMounted(() => {
  fetchDetail()
  fetchComments(true)
})
</script>

<style scoped>
/* 原有样式保留 */
.detail-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  min-height: 80vh;
}
.image-box {
  background: #f5f7fa;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 600px;
  overflow: hidden;
}
.main-img {
  max-width: 100%;
  max-height: 80vh;
  cursor: zoom-in;
}
.info-card {
  border-radius: 12px;
}
.title {
  margin: 0 0 16px 0;
  font-size: 24px;
  color: #303133;
}
.author-box {
  display: flex;
  align-items: center;
  gap: 12px;
}
.author-info .name {
  font-size: 15px;
  font-weight: 500;
}
.author-info .time {
  font-size: 12px;
  color: #909399;
}
.desc {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}
.tags {
  margin-top: 16px;
}
.stats-row {
  display: flex;
  gap: 20px;
  color: #909399;
  font-size: 14px;
  margin-bottom: 24px;
}
.stats-row span {
  display: flex;
  align-items: center;
  gap: 4px;
}
.action-btns {
  display: flex;
  gap: 12px;
}

/* ★ 评论区样式 */
.comment-section {
  max-width: 800px;
  margin: 40px auto 0;
  background: #fff;
  padding: 20px;
  border-radius: 12px;
}
.comment-section h3 {
  margin-top: 0;
  margin-bottom: 16px;
}
.comment-input {
  margin-bottom: 30px;
}
.login-tip {
  text-align: center;
  color: #909399;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 20px;
}
.comment-list {
  min-height: 100px;
}
.comment-item {
  display: flex;
  gap: 12px;
  padding: 16px 0;
  border-bottom: 1px solid #ebeef5;
}
.c-content {
  flex: 1;
}
.c-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.c-name {
  font-weight: 500;
  color: #409eff;
}
.c-time {
  font-size: 12px;
  color: #909399;
}
.c-text {
  font-size: 14px;
  color: #303133;
  line-height: 1.6;
}

/* 操作栏与楼中楼样式 */
.c-actions {
  margin-left: auto;
  display: flex;
  gap: 2px;
}
.sub-replies {
  margin-top: 10px;
  background: #f9f9f9;
  padding: 10px 16px;
  border-radius: 8px;
}
.reply-item {
  padding: 8px 0;
  border-bottom: 1px dashed #ebeef5;
}
.reply-item:last-child {
  border-bottom: none;
}
.reply-to {
  color: #909399;
  font-size: 13px;
}
/* 可点击元素的交互反馈 */
.clickable {
  cursor: pointer;
  transition: opacity 0.2s;
}
.clickable:hover {
  opacity: 0.8;
}
/* 名字悬停时加下划线 */
.c-name.clickable:hover {
  text-decoration: underline;
}

/* 移动端：大图与信息卡上下堆叠 */
@media (max-width: 768px) {
  .detail-page {
    padding: 0 0 24px;
    min-height: auto;
  }
  /* 取消 30px 栅格槽的负外边距，避免窄屏出现横向滚动 */
  .detail-page :deep(.el-row) {
    margin-left: 0 !important;
    margin-right: 0 !important;
  }
  .detail-page :deep(.el-col) {
    padding-left: 0 !important;
    padding-right: 0 !important;
  }
  .image-box {
    min-height: 0;
    padding: 8px;
  }
  .main-img {
    max-height: 52vh;
  }
  .info-card {
    margin-top: 16px;
  }
  .title {
    font-size: 20px;
    margin-bottom: 12px;
  }
  .stats-row {
    margin-bottom: 16px;
  }
  .comment-section {
    margin-top: 16px;
    padding: 14px;
  }
  .comment-input {
    margin-bottom: 20px;
  }
  .c-header {
    flex-wrap: wrap;
    gap: 6px 8px;
  }
  .comment-item {
    padding: 12px 0;
  }
  .sub-replies {
    padding: 8px 10px;
  }
}

.comment-more {
  text-align: center;
  margin-top: 16px;
}
.no-more-comments {
  color: #c0c4cc;
  font-size: 13px;
}
</style>
