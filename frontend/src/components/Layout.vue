<template>
  <el-container class="layout-container">
    <!-- 顶部导航栏 -->
    <el-header class="layout-header">
      <div class="header-content">
        <div class="logo-section">
          <router-link to="/dashboard" class="logo">
            <h2>诗词里的山河</h2>
          </router-link>
        </div>

        <el-menu
          :default-active="activeMenu"
          mode="horizontal"
          :ellipsis="true"
          class="main-menu"
          router
        >
          <el-menu-item index="/dashboard">
            <el-icon><HomeFilled /></el-icon>
            <span>首页</span>
          </el-menu-item>

          <el-menu-item v-if="isTeacher || isAdmin" index="/poetry">
            <el-icon><Reading /></el-icon>
            <span>诗词库</span>
          </el-menu-item>

          <el-menu-item v-if="isTeacher || isAdmin" index="/syllabi">
            <el-icon><Document /></el-icon>
            <span>教学大纲</span>
          </el-menu-item>

          <el-sub-menu v-if="isTeacher || isAdmin" index="ai">
            <template #title>
              <el-icon><MagicStick /></el-icon>
              <span>AI生成</span>
            </template>
            <el-menu-item index="/ai/tasks">
              <el-icon><List /></el-icon>
              <span>任务中心</span>
              <el-badge
                v-if="activeTaskCount > 0"
                :value="activeTaskCount"
                :max="99"
                class="task-badge"
              />
            </el-menu-item>
            <el-menu-item index="/ai/teaching-materials">
              <el-icon><Document /></el-icon>
              <span>生成材料</span>
            </el-menu-item>
            <el-menu-item index="/ai/exercises">
              <el-icon><Edit /></el-icon>
              <span>生成练习题</span>
            </el-menu-item>
            <el-menu-item index="/ai/course-designs">
              <el-icon><Notebook /></el-icon>
              <span>课程设计</span>
            </el-menu-item>
          </el-sub-menu>

          <el-menu-item v-if="isTeacher || isAdmin" index="/teaching-materials">
            <el-icon><Files /></el-icon>
            <span>教学材料</span>
          </el-menu-item>

          <el-menu-item v-if="isTeacher || isAdmin" index="/exercises">
            <el-icon><Edit /></el-icon>
            <span>练习题管理</span>
          </el-menu-item>

          <el-menu-item v-if="isTeacher || isAdmin" index="/course-designs">
            <el-icon><Notebook /></el-icon>
            <span>课程设计管理</span>
          </el-menu-item>

          <el-menu-item index="/classes">
            <el-icon><School /></el-icon>
            <span>班级</span>
          </el-menu-item>

          <el-menu-item index="/quizzes">
            <el-icon><Edit /></el-icon>
            <span>测验</span>
          </el-menu-item>

          <el-menu-item v-if="isStudent" index="/wrong-questions">
            <el-icon><Warning /></el-icon>
            <span>错题本</span>
          </el-menu-item>

          <el-menu-item index="/achievements">
            <el-icon><Trophy /></el-icon>
            <span>成就</span>
          </el-menu-item>
        </el-menu>

        <div class="user-section">
          <el-dropdown @command="handleCommand">
            <div class="user-info">
              <el-avatar 
                :key="user?.avatar_url"
                :size="32" 
                :src="avatarUrl" 
                :icon="UserFilled"
                class="user-avatar"
              />
              <span class="username">{{ user?.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>
                  个人中心
                </el-dropdown-item>
                <el-dropdown-item v-if="isTeacher || isAdmin" command="api-keys">
                  <el-icon><Key /></el-icon>
                  API密钥
                </el-dropdown-item>
                <el-dropdown-item v-if="isAdmin" command="admin" divided>
                  <el-icon><Setting /></el-icon>
                  管理后台
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </el-header>

    <!-- 主内容区 -->
    <el-main class="layout-main">
      <router-view />
    </el-main>

    <!-- 页脚 -->
    <el-footer class="layout-footer">
      <div class="footer-content">
        <p>&copy; 2025 诗词里的山河 - 古诗文AI教辅备课平台</p>
      </div>
    </el-footer>

    <!-- 全局成就解锁动画 -->
    <AchievementUnlockAnimation
      :show="showUnlockAnimation"
      :achievement="currentUnlockedAchievement"
      @close="closeUnlockAnimation"
    />
  </el-container>
</template>

<script setup>
import { computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAchievementsStore } from '@/stores/achievements'
import { useAITasksStore } from '@/stores/aiTasks'
import { ElMessageBox } from 'element-plus'
import AchievementUnlockAnimation from '@/components/AchievementUnlockAnimation.vue'
import {
  HomeFilled,
  Reading,
  Document,
  School,
  Edit,
  Warning,
  Trophy,
  Key,
  Setting,
  UserFilled,
  User,
  ArrowDown,
  SwitchButton,
  MagicStick,
  Notebook,
  Files,
  List
} from '@element-plus/icons-vue'
import { wsClient } from '@/utils/websocket'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const achievementsStore = useAchievementsStore()
const aiTasksStore = useAITasksStore()

const user = computed(() => authStore.user)
const isTeacher = computed(() => authStore.isTeacher)
const isStudent = computed(() => authStore.isStudent)
const isAdmin = computed(() => authStore.isAdmin)
const activeMenu = computed(() => route.path)

// 头像URL处理 - 确保从正确的URL加载，添加时间戳避免缓存
const avatarUrl = computed(() => {
  if (!user.value?.avatar_url) {
    console.log('No avatar_url in user:', user.value)
    return ''
  }
  
  console.log('Computing avatar URL for:', user.value.avatar_url)
  
  let url = ''
  
  // 如果是完整URL（http/https开头），直接使用
  if (user.value.avatar_url.startsWith('http://') || user.value.avatar_url.startsWith('https://')) {
    url = user.value.avatar_url
  } else {
    // 如果是相对路径，需要拼接服务器地址
    // 注意：静态文件路径不需要 /api/v1 前缀
    const apiBaseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
    // 从API基础URL中提取服务器地址（去掉/api/v1）
    const serverURL = apiBaseURL.replace(/\/api\/v1$/, '')
    url = `${serverURL}${user.value.avatar_url.startsWith('/') ? '' : '/'}${user.value.avatar_url}`
  }
  
  // 使用avatar_url作为缓存键，而不是时间戳
  // 这样只有当avatar_url改变时才会重新加载
  const cacheKey = user.value.avatar_url.split('/').pop() // 使用文件名作为缓存键
  const separator = url.includes('?') ? '&' : '?'
  const finalUrl = `${url}${separator}v=${cacheKey}`
  
  console.log('Final avatar URL:', finalUrl)
  return finalUrl
})

// 成就相关
const showUnlockAnimation = computed(() => achievementsStore.showUnlockAnimation)
const currentUnlockedAchievement = computed(() => achievementsStore.currentUnlockedAchievement)

// AI任务相关
const activeTaskCount = computed(() => aiTasksStore.activeTaskCount)

function closeUnlockAnimation() {
  achievementsStore.closeUnlockAnimation()
}

function handleCommand(command) {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'api-keys') {
    router.push('/api-keys')
  } else if (command === 'admin') {
    router.push('/admin')
  } else if (command === 'logout') {
    handleLogout()
  }
}

async function handleLogout() {
  try {
    await ElMessageBox.confirm(
      '确定要退出登录吗？',
      '确认退出',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 断开WebSocket连接
    wsClient.disconnect()
    
    // 清除认证信息
    authStore.logout()
    
    // 跳转到登录页
    router.push('/login')
  } catch {
    // 用户取消
  }
}

// 生命周期
onMounted(() => {
  // 如果是教师或管理员，获取AI任务列表并设置WebSocket监听
  if (isTeacher.value || isAdmin.value) {
    aiTasksStore.fetchTasks()
    aiTasksStore.setupWebSocketListeners()
  }
})

onUnmounted(() => {
  // 移除WebSocket监听
  if (isTeacher.value || isAdmin.value) {
    aiTasksStore.removeWebSocketListeners()
  }
})
</script>

<style scoped>
.layout-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout-header {
  background: var(--bg-color);
  box-shadow: var(--shadow-sm);
  padding: 0;
  height: 64px;
  line-height: 64px;
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: var(--z-index-sticky);
  width: 100%;
  border-bottom: 1px solid var(--border-lighter);
}

.header-content {
  display: flex;
  align-items: center;
  height: 100%;
  max-width: var(--container-xl);
  margin: 0 auto;
  padding: 0 var(--spacing-lg);
  gap: var(--spacing-md);
}

.logo-section {
  flex-shrink: 0;
  min-width: 160px;
}

.logo {
  display: flex;
  align-items: center;
  text-decoration: none;
  transition: opacity var(--transition-fast);
}

.logo:hover {
  opacity: 0.8;
}

.logo h2 {
  font-size: var(--font-size-lg);
  font-weight: 600;
  margin: 0;
  white-space: nowrap;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

@supports not (-webkit-background-clip: text) {
  .logo h2 {
    color: var(--primary-color);
    background: none;
  }
}

.main-menu {
  flex: 1;
  border: none;
  margin: 0;
  min-width: 0;
}

.user-section {
  flex-shrink: 0;
  min-width: 140px;
  display: flex;
  justify-content: flex-end;
}

.user-info {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  cursor: pointer;
  padding: var(--spacing-sm) var(--spacing-md);
  border-radius: var(--radius-md);
  transition: all var(--transition-fast);
}

.user-info:hover {
  background-color: var(--bg-page);
  box-shadow: var(--shadow-sm);
}

.username {
  font-size: var(--font-size-base);
  color: var(--text-primary);
  font-weight: 500;
}

.user-avatar {
  flex-shrink: 0;
  border: 2px solid var(--border-lighter);
}

.layout-main {
  flex: 1;
  background: var(--bg-page);
  min-height: calc(100vh - 124px);
  margin-top: 64px;
  padding: 12px var(--spacing-md) 6px var(--spacing-md);
  max-width: var(--container-xl);
  margin-left: auto;
  margin-right: auto;
  width: 100%;
}

.layout-footer {
  background: var(--bg-color);
  border-top: 1px solid var(--border-lighter);
  height: 60px;
  line-height: 60px;
  padding: 0;
}

.footer-content {
  max-width: var(--container-xl);
  margin: 0 auto;
  padding: 0 var(--spacing-lg);
  text-align: center;
}

.footer-content p {
  margin: 0;
  font-size: var(--font-size-sm);
  color: var(--text-secondary);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .layout-header {
    height: 56px;
    line-height: 56px;
  }

  .header-content {
    padding: 0 var(--spacing-md);
    gap: var(--spacing-sm);
  }

  .logo-section {
    min-width: 120px;
  }

  .logo h2 {
    font-size: var(--font-size-md);
  }

  .main-menu {
    display: none;
  }

  .username {
    display: none;
  }

  .user-section {
    min-width: auto;
  }

  .user-info {
    padding: var(--spacing-sm);
  }

  .layout-main {
    margin-top: 56px;
    padding: 12px var(--spacing-md) 6px var(--spacing-md);
  }
}

@media (min-width: 769px) and (max-width: 1024px) {
  .header-content {
    padding: 0 var(--spacing-md);
    gap: var(--spacing-sm);
  }

  .logo-section {
    min-width: 140px;
  }

  .logo h2 {
    font-size: var(--font-size-md);
  }

  .layout-main {
    padding: 12px var(--spacing-md) 6px var(--spacing-md);
  }
}

@media (min-width: 1440px) {
  .header-content {
    padding: 0 var(--spacing-xl);
  }

  .layout-main {
    padding: 24px var(--spacing-xl) 10px var(--spacing-xl);
  }
}

.task-badge {
  margin-left: var(--spacing-sm);
}

/* 菜单样式优化 */
:deep(.el-menu--horizontal) {
  border-bottom: none;
}

:deep(.el-menu--horizontal > .el-menu-item) {
  padding: 0 var(--spacing-md);
  height: 64px;
  line-height: 64px;
  border-bottom: 2px solid transparent;
  transition: all var(--transition-fast);
}

:deep(.el-menu--horizontal > .el-menu-item:hover),
:deep(.el-menu--horizontal > .el-menu-item.is-active) {
  border-bottom-color: var(--primary-color);
  background-color: transparent;
}

:deep(.el-menu--horizontal > .el-sub-menu .el-sub-menu__title) {
  padding: 0 var(--spacing-md);
  height: 64px;
  line-height: 64px;
  border-bottom: 2px solid transparent;
  transition: all var(--transition-fast);
}

:deep(.el-menu--horizontal > .el-sub-menu:hover .el-sub-menu__title),
:deep(.el-menu--horizontal > .el-sub-menu.is-active .el-sub-menu__title) {
  border-bottom-color: var(--primary-color);
  background-color: transparent;
}

/* 下拉菜单样式 */
:deep(.el-dropdown-menu) {
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--border-lighter);
  padding: var(--spacing-sm);
}

:deep(.el-dropdown-menu__item) {
  border-radius: var(--radius-sm);
  padding: var(--spacing-sm) var(--spacing-md);
  transition: all var(--transition-fast);
}

:deep(.el-dropdown-menu__item:hover) {
  background-color: var(--bg-page);
}

.user-info {
  white-space: nowrap;
}
</style>
