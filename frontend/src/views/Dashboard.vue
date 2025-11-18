<template>
  <div class="dashboard">
    <!-- 三栏布局 -->
    <div class="dashboard-grid">
      <!-- 左侧：欢迎横幅 + 统计 -->
      <div class="left-section">
        <!-- 欢迎横幅 -->
        <div class="welcome-banner">
          <div class="welcome-content">
            <div class="welcome-text">
              <h1 class="welcome-title">
                <span class="greeting">{{ greeting }}，</span>
                <span class="username">{{ user?.username }}</span>
                <span class="wave">👋</span>
              </h1>
              <p class="welcome-subtitle">{{ welcomeMessage }}</p>
            </div>
            <div class="welcome-avatar">
              <el-avatar :size="64" :src="avatarUrl" :icon="UserFilled" />
              <el-tag :type="roleTagType" size="default" class="role-tag">
                {{ roleLabel }}
              </el-tag>
            </div>
          </div>
        </div>

        <!-- 快速统计 -->
        <div class="stats-grid">
          <el-card class="stat-card" shadow="hover" v-loading="loading.stats">
            <div class="stat-content">
              <div class="stat-icon primary">
                <el-icon :size="28"><Reading /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.poems }}</div>
                <div class="stat-label">诗词总数</div>
              </div>
            </div>
          </el-card>

          <el-card class="stat-card" shadow="hover" v-loading="loading.stats">
            <div class="stat-content">
              <div class="stat-icon success">
                <el-icon :size="28"><Document /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.materials }}</div>
                <div class="stat-label">教学材料</div>
              </div>
            </div>
          </el-card>

          <el-card class="stat-card" shadow="hover" v-loading="loading.stats">
            <div class="stat-content">
              <div class="stat-icon warning">
                <el-icon :size="28"><Edit /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.exercises }}</div>
                <div class="stat-label">练习题</div>
              </div>
            </div>
          </el-card>

          <el-card class="stat-card" shadow="hover" v-loading="loading.stats">
            <div class="stat-content">
              <div class="stat-icon danger">
                <el-icon :size="28"><Trophy /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.achievements }}</div>
                <div class="stat-label">成就解锁</div>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 中间：快速操作 -->
      <div class="quick-actions">
        <h2 class="section-title">
          <el-icon><Lightning /></el-icon>
          快速操作
        </h2>
        <div class="actions-grid">
          <el-card 
            v-for="action in quickActions" 
            :key="action.path"
            class="action-card" 
            shadow="hover"
            @click="handleQuickAction(action.path)"
          >
            <div class="action-content">
              <div :class="['action-icon', action.color]">
                <el-icon :size="24">
                  <component :is="action.icon" />
                </el-icon>
              </div>
              <div class="action-info">
                <div class="action-title">{{ action.title }}</div>
                <div class="action-desc">{{ action.description }}</div>
              </div>
              <el-icon class="action-arrow"><ArrowRight /></el-icon>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 右侧：最近活动 -->
      <div class="recent-activity">
        <h2 class="section-title">
          <el-icon><Clock /></el-icon>
          最近活动
        </h2>
        <el-card shadow="hover" class="activity-card" v-loading="loading.activities">
          <el-timeline v-if="!loading.activities">
            <el-timeline-item
              v-for="activity in recentActivities"
              :key="activity.id"
              :timestamp="activity.time"
              :type="activity.type"
              :icon="activity.icon"
            >
              {{ activity.content }}
            </el-timeline-item>
          </el-timeline>
          <el-empty v-if="!loading.activities && recentActivities.length === 0" description="暂无活动记录" />
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, markRaw } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAchievementsStore } from '@/stores/achievements'
import { USER_ROLES } from '@/utils/constants'
import api from '@/utils/api'
import {
  UserFilled,
  Reading,
  Document,
  Edit,
  Trophy,
  Lightning,
  Clock,
  ArrowRight,
  MagicStick,
  School,
  Notebook,
  Files
} from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()
const achievementsStore = useAchievementsStore()
const user = computed(() => authStore.user)
const isTeacher = computed(() => authStore.isTeacher)
const isAdmin = computed(() => authStore.isAdmin)

// 头像URL
const avatarUrl = computed(() => {
  if (!user.value?.avatar_url) return ''
  
  let url = ''
  if (user.value.avatar_url.startsWith('http://') || user.value.avatar_url.startsWith('https://')) {
    url = user.value.avatar_url
  } else {
    const apiBaseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
    const serverURL = apiBaseURL.replace(/\/api\/v1$/, '')
    url = `${serverURL}${user.value.avatar_url.startsWith('/') ? '' : '/'}${user.value.avatar_url}`
  }
  
  const cacheKey = user.value.avatar_url.split('/').pop()
  const separator = url.includes('?') ? '&' : '?'
  return `${url}${separator}v=${cacheKey}`
})

// 角色标签
const roleLabel = computed(() => {
  const roleMap = {
    [USER_ROLES.ADMIN]: '管理员',
    [USER_ROLES.TEACHER]: '教师',
    [USER_ROLES.STUDENT]: '学生'
  }
  return roleMap[user.value?.role] || '未知'
})

const roleTagType = computed(() => {
  const typeMap = {
    [USER_ROLES.ADMIN]: 'danger',
    [USER_ROLES.TEACHER]: 'success',
    [USER_ROLES.STUDENT]: 'primary'
  }
  return typeMap[user.value?.role] || 'info'
})

// 问候语
const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 9) return '早上好'
  if (hour < 12) return '上午好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  if (hour < 22) return '晚上好'
  return '夜深了'
})

const welcomeMessage = computed(() => {
  if (isAdmin.value) return '欢迎使用古诗文AI教辅备课平台管理后台'
  if (isTeacher.value) return '开始今天的教学准备工作吧'
  return '继续你的古诗文学习之旅'
})

// 统计数据
const stats = ref({
  poems: 0,
  materials: 0,
  exercises: 0,
  achievements: 0
})

// 加载状态
const loading = ref({
  stats: true,
  activities: true
})

// 从成就store获取成就数据
const achievementStats = computed(() => achievementsStore.stats)

// 快速操作
const quickActions = computed(() => {
  const actions = []
  
  if (isTeacher.value || isAdmin.value) {
    actions.push(
      {
        title: 'AI生成材料',
        description: '使用AI快速生成教学材料',
        icon: MagicStick,
        color: 'primary',
        path: '/ai/teaching-materials'
      },
      {
        title: '诗词库',
        description: '浏览和管理诗词资源',
        icon: Reading,
        color: 'success',
        path: '/poetry'
      },
      {
        title: '教学大纲',
        description: '查看和编辑教学大纲',
        icon: Notebook,
        color: 'warning',
        path: '/syllabi'
      },
      {
        title: '教学材料',
        description: '管理所有教学材料',
        icon: Files,
        color: 'danger',
        path: '/teaching-materials'
      }
    )
  } else {
    actions.push(
      {
        title: '我的班级',
        description: '查看班级信息和作业',
        icon: School,
        color: 'primary',
        path: '/classes'
      },
      {
        title: '练习测验',
        description: '完成老师布置的测验',
        icon: Edit,
        color: 'success',
        path: '/quizzes'
      },
      {
        title: '我的成就',
        description: '查看学习成就和进度',
        icon: Trophy,
        color: 'warning',
        path: '/achievements'
      },
      {
        title: '诗词学习',
        description: '浏览和学习古诗词',
        icon: Reading,
        color: 'danger',
        path: '/poetry'
      }
    )
  }
  
  return actions
})

// 最近活动
const recentActivities = ref([])

// 格式化相对时间
function formatRelativeTime(dateString) {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now - date
  
  const seconds = Math.floor(diff / 1000)
  const minutes = Math.floor(seconds / 60)
  const hours = Math.floor(minutes / 60)
  const days = Math.floor(hours / 24)
  
  if (days > 7) {
    return date.toLocaleDateString('zh-CN')
  } else if (days > 0) {
    return `${days}天前`
  } else if (hours > 0) {
    return `${hours}小时前`
  } else if (minutes > 0) {
    return `${minutes}分钟前`
  } else {
    return '刚刚'
  }
}

// 处理快速操作
function handleQuickAction(path) {
  router.push(path)
}

// 加载数据
onMounted(async () => {
  // 并行加载统计数据和活动数据
  Promise.all([
    loadStats(),
    loadActivities()
  ]).catch(error => {
    console.error('Failed to load dashboard data:', error)
  })
})

// 加载统计数据
async function loadStats() {
  try {
    loading.value.stats = true
    
    // 并行加载所有统计数据
    const promises = []
    
    // 1. 加载成就统计
    promises.push(
      achievementsStore.fetchStats().then(() => {
        stats.value.achievements = achievementStats.value.unlocked_count || 0
      }).catch(error => {
        console.error('Failed to load achievements:', error)
        stats.value.achievements = 0
      })
    )
    
    // 2. 加载诗词统计
    promises.push(
      api.get('/poetry', { params: { page: 1, page_size: 1 } })
        .then(response => {
          stats.value.poems = response.data.total || 0
        })
        .catch(error => {
          console.error('Failed to load poems count:', error)
          stats.value.poems = 0
        })
    )
    
    // 3. 加载教学材料和练习题统计（仅教师）
    if (isTeacher.value || isAdmin.value) {
      promises.push(
        api.get('/teaching-materials', { params: { page: 1, page_size: 1 } })
          .then(async response => {
            if (Array.isArray(response.data)) {
              const allResponse = await api.get('/teaching-materials')
              stats.value.materials = Array.isArray(allResponse.data) 
                ? allResponse.data.length 
                : 0
            } else {
              stats.value.materials = response.data.total || 0
            }
          })
          .catch(error => {
            console.error('Failed to load materials count:', error)
            stats.value.materials = 0
          })
      )
      
      promises.push(
        api.get('/exercises', { params: { page: 1, page_size: 1 } })
          .then(response => {
            stats.value.exercises = response.data.total || 0
          })
          .catch(error => {
            console.error('Failed to load exercises count:', error)
            stats.value.exercises = 0
          })
      )
    }
    
    await Promise.all(promises)
  } finally {
    loading.value.stats = false
  }
}

// 加载活动数据
async function loadActivities() {
  try {
    loading.value.activities = true
    const activities = []
    
    // 1. 获取最近解锁的成就
    try {
        await achievementsStore.fetchUserAchievements()
        const recentUnlocked = achievementsStore.userAchievements
          .filter(ua => ua.unlocked_at)
          .sort((a, b) => new Date(b.unlocked_at) - new Date(a.unlocked_at))
          .slice(0, 3)
        
        recentUnlocked.forEach(ua => {
          activities.push({
            id: `achievement-${ua.id}`,
            content: `解锁成就：${ua.achievement.name}`,
            time: formatRelativeTime(ua.unlocked_at),
            timestamp: new Date(ua.unlocked_at),
            type: 'warning',
            icon: markRaw(Trophy)
          })
        })
    } catch (error) {
      console.error('Failed to load achievements:', error)
    }
    
    // 2. 获取最近的教学材料（教师）
    if (isTeacher.value || isAdmin.value) {
      try {
        const materialsResponse = await api.get('/teaching-materials', {
          params: { limit: 3 }
        })
        const materials = Array.isArray(materialsResponse.data) 
          ? materialsResponse.data 
          : materialsResponse.data.items || []
        
        materials.forEach(material => {
          activities.push({
            id: `material-${material.id}`,
            content: `生成教学材料：${material.title}`,
            time: formatRelativeTime(material.created_at),
            timestamp: new Date(material.created_at),
            type: 'success',
            icon: markRaw(Document)
          })
        })
      } catch (error) {
        console.error('Failed to load materials:', error)
      }
      
      // 3. 获取最近的练习题（教师）
      try {
        const exercisesResponse = await api.get('/exercises', {
          params: { page: 1, page_size: 3 }
        })
        const exercises = exercisesResponse.data.items || []
        
        exercises.forEach(exercise => {
          activities.push({
            id: `exercise-${exercise.id}`,
            content: `创建练习题：${exercise.question_text || '新题目'}`,
            time: formatRelativeTime(exercise.created_at),
            timestamp: new Date(exercise.created_at),
            type: 'primary',
            icon: markRaw(Edit)
          })
        })
      } catch (error) {
        console.error('Failed to load exercises:', error)
      }
    }
    
    // 4. 获取最近浏览的诗词
    try {
      const poetryResponse = await api.get('/poetry', {
        params: { page: 1, page_size: 2 }
      })
      const poems = poetryResponse.data.items || []
      
      poems.forEach(poem => {
        activities.push({
          id: `poetry-${poem.id}`,
          content: `浏览诗词：《${poem.title}》- ${poem.author}`,
          time: formatRelativeTime(poem.created_at),
          timestamp: new Date(poem.created_at),
          type: 'info',
          icon: markRaw(Reading)
        })
      })
    } catch (error) {
      console.error('Failed to load poetry:', error)
    }
    
    // 按时间排序并取前8条
    activities.sort((a, b) => b.timestamp - a.timestamp)
    recentActivities.value = activities.slice(0, 8)
    
    // 如果没有任何活动记录，显示欢迎信息
    if (recentActivities.value.length === 0) {
      recentActivities.value = [
        {
          id: 'welcome',
          content: '欢迎使用诗词里的山河！开始你的学习之旅吧',
          time: '刚刚',
          type: 'primary',
          icon: markRaw(Reading)
        }
      ]
    }
  } catch (error) {
    console.error('Failed to load recent activities:', error)
    recentActivities.value = [
      {
        id: 'welcome',
        content: '欢迎使用诗词里的山河！',
        time: '刚刚',
        type: 'primary',
        icon: markRaw(Reading)
      }
    ]
  } finally {
    loading.value.activities = false
  }
}
</script>

<style scoped>
.dashboard {
  width: 100%;
}

/* 三栏布局 */
.dashboard-grid {
  display: grid;
  grid-template-columns: 420px 1fr 380px;
  gap: 16px;
  align-items: stretch;
  max-width: 1600px;
  margin: 0 auto;
  padding: 16px 16px 8px 16px;
}

/* 左侧区域 */
.left-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
}

/* 欢迎横幅 */
.welcome-banner {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: var(--radius-lg);
  padding: 20px 16px;
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.25);
  color: white;
  position: relative;
  overflow: hidden;
}

.welcome-banner::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
  border-radius: 50%;
}

.welcome-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--spacing-lg);
  position: relative;
  z-index: 1;
}

.welcome-text {
  flex: 1;
  min-width: 0;
}

.welcome-title {
  font-size: var(--font-size-xl);
  font-weight: 600;
  margin: 0 0 var(--spacing-sm) 0;
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  flex-wrap: wrap;
  line-height: 1.3;
}

.greeting {
  opacity: 0.95;
  font-weight: 500;
}

.username {
  color: white;
  font-weight: 700;
}

.wave {
  display: inline-block;
  animation: wave 2s ease-in-out infinite;
  font-size: 1.2em;
}

@keyframes wave {
  0%, 100% { transform: rotate(0deg); }
  10%, 30% { transform: rotate(14deg); }
  20% { transform: rotate(-8deg); }
  40% { transform: rotate(-4deg); }
  50% { transform: rotate(10deg); }
}

.welcome-subtitle {
  font-size: var(--font-size-base);
  opacity: 0.95;
  margin: 0;
  line-height: 1.5;
}

.welcome-avatar {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--spacing-sm);
  flex-shrink: 0;
}

.welcome-avatar .el-avatar {
  border: 3px solid rgba(255, 255, 255, 0.4);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  transition: transform var(--transition-base);
}

.welcome-avatar .el-avatar:hover {
  transform: scale(1.05);
}

.role-tag {
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  grid-template-rows: repeat(2, 1fr);
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.stat-card {
  cursor: default;
  transition: all var(--transition-base);
  border: 1px solid var(--border-lighter);
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 0;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
  border-color: transparent;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 20px 16px;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.stat-icon .el-icon {
  font-size: 32px;
}

.stat-icon.primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.stat-icon.success {
  background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
  color: white;
}

.stat-icon.warning {
  background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
  color: #8b4513;
}

.stat-icon.danger {
  background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%);
  color: #c41e3a;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  margin-bottom: 6px;
}

.stat-label {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: 500;
  white-space: nowrap;
}

/* 区块标题 */
.section-title {
  font-size: var(--font-size-lg);
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 12px 0;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--border-lighter);
}

/* 快速操作 */
.quick-actions {
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.actions-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.action-card {
  cursor: pointer;
  transition: all var(--transition-base);
  border: 1px solid var(--border-lighter);
  background: linear-gradient(to right, var(--bg-color) 0%, var(--bg-page) 100%);
}

.action-card:hover {
  transform: translateX(8px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  border-color: var(--primary-color);
  background: var(--bg-color);
}

.action-content {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
}

.action-icon {
  width: 52px;
  height: 52px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all var(--transition-base);
}

.action-card:hover .action-icon {
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.action-icon.primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.action-icon.success {
  background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
  color: white;
}

.action-icon.warning {
  background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
  color: #8b4513;
}

.action-icon.danger {
  background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%);
  color: #c41e3a;
}

.action-info {
  flex: 1;
  min-width: 0;
}

.action-title {
  font-size: var(--font-size-md);
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
  line-height: 1.3;
}

.action-desc {
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}

.action-arrow {
  color: var(--text-placeholder);
  transition: all var(--transition-base);
  flex-shrink: 0;
  font-size: 18px;
}

.action-card:hover .action-arrow {
  color: var(--primary-color);
  transform: translateX(6px);
}

/* 最近活动 */
.recent-activity {
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.activity-card {
  overflow-y: auto;
  flex: 1;
  border: 1px solid var(--border-lighter);
  background: linear-gradient(to bottom, var(--bg-color) 0%, var(--bg-page) 100%);
  min-height: 300px;
}

.activity-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.activity-card :deep(.el-card__body) {
  padding: var(--spacing-lg);
}

.activity-card :deep(.el-timeline) {
  padding-left: var(--spacing-sm);
}

.activity-card :deep(.el-timeline-item__timestamp) {
  font-size: var(--font-size-xs);
  color: var(--text-secondary);
}

.activity-card :deep(.el-timeline-item__content) {
  font-size: var(--font-size-sm);
  color: var(--text-regular);
  line-height: 1.6;
}

.activity-card :deep(.el-empty) {
  padding: var(--spacing-xl) 0;
}

/* 响应式设计 */
@media (max-width: 1400px) {
  .dashboard-grid {
    grid-template-columns: 380px 1fr 340px;
    padding: 12px;
  }
}

@media (max-width: 1200px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
    gap: 12px;
    padding: 12px;
  }

  .welcome-banner {
    padding: 16px 12px;
  }

  .stats-grid {
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
  }
  
  .left-section {
    order: 1;
    gap: 12px;
  }

  .quick-actions {
    order: 2;
  }

  .recent-activity {
    order: 3;
  }
  
  .activity-card {
    max-height: 400px;
  }
}

@media (max-width: 768px) {
  .welcome-content {
    flex-direction: column;
    text-align: center;
  }

  .welcome-title {
    font-size: var(--font-size-md);
    justify-content: center;
  }

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .stat-icon {
    width: 40px;
    height: 40px;
  }
  
  .stat-icon .el-icon {
    font-size: 20px !important;
  }

  .stat-value {
    font-size: 20px;
  }
  
  .stat-label {
    font-size: 12px;
  }

  .action-desc {
    white-space: normal;
  }
  
  .activity-card {
    max-height: 400px;
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .action-icon {
    width: 40px;
    height: 40px;
  }

  .action-title {
    font-size: var(--font-size-sm);
  }
}
</style>
