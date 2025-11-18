<template>
  <div class="achievements-page">
    <!-- 统计卡片 -->
    <div class="stats-section">
      <div class="stats-container">
        <el-card class="stat-card total">
          <div class="stat-content">
            <el-icon class="stat-icon"><Trophy /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_achievements }}</div>
              <div class="stat-label">总成就数</div>
            </div>
          </div>
        </el-card>
        
        <el-card class="stat-card unlocked">
          <div class="stat-content">
            <el-icon class="stat-icon"><Medal /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.unlocked_count }}</div>
              <div class="stat-label">已解锁</div>
            </div>
          </div>
        </el-card>
        
        <el-card class="stat-card points">
          <div class="stat-content">
            <el-icon class="stat-icon"><Star /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_points }}</div>
              <div class="stat-label">总积分</div>
            </div>
          </div>
        </el-card>
        
        <el-card class="stat-card completion">
          <div class="stat-content">
            <el-icon class="stat-icon"><TrendCharts /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ stats.completion_rate }}%</div>
              <div class="stat-label">完成率</div>
            </div>
          </div>
        </el-card>
        
        <el-card class="stat-card in-progress">
          <div class="stat-content">
            <el-icon class="stat-icon"><Loading /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ inProgressCount }}</div>
              <div class="stat-label">进行中</div>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 类别统计 -->
    <el-card class="category-stats-section">
      <template #header>
        <div class="card-header">
          <span class="header-title">📊 分类统计</span>
        </div>
      </template>
      
      <el-row :gutter="20">
        <el-col :xs="24" :sm="12" :md="6" v-for="(category, key) in categoryStats" :key="key">
          <div class="category-card" :class="`category-${key}`">
            <div class="category-header">
              <span class="category-icon">{{ getCategoryIcon(key) }}</span>
              <span class="category-name">{{ getCategoryName(key) }}</span>
            </div>
            
            <div class="category-stats">
              <div class="stat-row">
                <span class="stat-label-small">完成率</span>
                <span class="stat-value-small">{{ category.completion_rate }}%</span>
              </div>
              
              <el-progress 
                :percentage="category.completion_rate" 
                :color="getCategoryColor(key)"
                :stroke-width="8"
                style="margin: 10px 0;"
              />
              
              <div class="stat-row">
                <span class="stat-label-small">已解锁</span>
                <span class="stat-value-small">{{ category.unlocked }} / {{ category.total }}</span>
              </div>
              
              <div class="stat-row">
                <span class="stat-label-small">进行中</span>
                <span class="stat-value-small">{{ category.in_progress }}</span>
              </div>
              
              <div class="stat-row">
                <span class="stat-label-small">积分</span>
                <span class="stat-value-small">{{ category.earned_points }} / {{ category.total_points }}</span>
              </div>
            </div>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 筛选和排序 -->
    <el-card class="filter-section">
      <el-row :gutter="16" align="middle">
        <el-col :xs="12" :sm="8" :md="6" :lg="4">
          <div class="filter-group">
            <span class="filter-label">状态筛选</span>
            <el-select v-model="filterType" placeholder="选择状态" @change="handleFilterChange" size="small" style="width: 100%">
              <el-option label="全部" value="all" />
              <el-option label="已解锁" value="unlocked" />
              <el-option label="未解锁" value="locked" />
              <el-option label="进行中" value="in-progress" />
            </el-select>
          </div>
        </el-col>
        
        <el-col :xs="12" :sm="8" :md="6" :lg="4">
          <div class="filter-group">
            <span class="filter-label">类别筛选</span>
            <el-select v-model="categoryFilter" placeholder="选择类别" @change="handleCategoryChange" size="small" style="width: 100%">
              <el-option :label="`全部类别 (${categoryCounts.all})`" value="all" />
              <el-option :label="`学习成就 (${categoryCounts.learning})`" value="learning" />
              <el-option :label="`教学成就 (${categoryCounts.teaching})`" value="teaching" />
              <el-option :label="`诗词成就 (${categoryCounts.poetry})`" value="poetry" />
            </el-select>
          </div>
        </el-col>
        
        <el-col :xs="12" :sm="8" :md="6" :lg="4">
          <div class="filter-group">
            <span class="filter-label">排序方式</span>
            <el-select v-model="sortBy" placeholder="排序方式" @change="handleSortChange" size="small" style="width: 100%">
              <el-option label="默认排序" value="default" />
              <el-option label="积分从高到低" value="points-desc" />
              <el-option label="积分从低到高" value="points-asc" />
              <el-option label="进度从高到低" value="progress-desc" />
              <el-option label="最近解锁" value="recent" />
            </el-select>
          </div>
        </el-col>
        
        <el-col :xs="12" :sm="8" :md="6" :lg="4">
          <div class="filter-group">
            <span class="filter-label">筛选结果</span>
            <el-tag type="info" size="default" style="width: 100%; justify-content: center;">
              显示 {{ filteredAchievements.length }} 个成就
            </el-tag>
          </div>
        </el-col>
        
        <el-col :xs="24" :sm="8" :md="6" :lg="8" class="refresh-col">
          <div class="filter-group">
            <span class="filter-label" style="visibility: hidden;">占位</span>
            <el-button 
              type="primary" 
              :icon="Refresh" 
              @click="refreshData"
              :loading="loading"
              size="small"
              style="width: 100%"
            >
              刷新数据
            </el-button>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 成就列表 -->
    <div v-loading="loading" class="achievements-list">
      <el-empty 
        v-if="filteredAchievements.length === 0" 
        description="暂无成就"
      />
      
      <TransitionGroup name="achievement-list" tag="div" class="achievements-grid card-grid">
        <AchievementCard
          v-for="achievement in filteredAchievements"
          :key="`achievement-${achievement.id}-${achievement.is_unlocked}-${achievement.progress}`"
          :achievement="achievement"
        />
      </TransitionGroup>
    </div>

    <!-- 解锁动画 -->
    <AchievementUnlockAnimation
      :show="showUnlockAnimation"
      :achievement="currentUnlockedAchievement"
      @close="closeUnlockAnimation"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Trophy, Medal, Star, TrendCharts, Refresh, Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAchievementsStore } from '@/stores/achievements'
import { useAuthStore } from '@/stores/auth'
import { wsClient } from '@/utils/websocket'
import AchievementCard from '@/components/AchievementCard.vue'
import AchievementUnlockAnimation from '@/components/AchievementUnlockAnimation.vue'

const achievementsStore = useAchievementsStore()
const authStore = useAuthStore()

const filterType = ref('all')
const categoryFilter = ref('all')
const sortBy = ref('default')

// 从store获取数据
const achievements = computed(() => achievementsStore.achievements)
const stats = computed(() => achievementsStore.stats)
const categoryStats = computed(() => achievementsStore.categoryStats)
const loading = computed(() => achievementsStore.loading)
const showUnlockAnimation = computed(() => achievementsStore.showUnlockAnimation)
const currentUnlockedAchievement = computed(() => achievementsStore.currentUnlockedAchievement)
const unlockedAchievements = computed(() => achievementsStore.unlockedAchievements)
const lockedAchievements = computed(() => achievementsStore.lockedAchievements)
const inProgressAchievements = computed(() => achievementsStore.inProgressAchievements)
const inProgressCount = computed(() => achievementsStore.inProgressCount)

// 成就类别映射
const ACHIEVEMENT_CATEGORIES = {
  learning: ['quiz_completed', 'high_score', 'perfect_score', 'consecutive_days'],
  teaching: ['material_generated', 'exercise_generated', 'quiz_created', 'course_design_created'],
  poetry: ['poetry_added', 'image_generated']
}

// 根据触发条件判断成就类别
const getAchievementCategory = (achievement) => {
  if (!achievement || !achievement.trigger_condition) {
    console.warn('Achievement missing trigger_condition:', achievement)
    return 'other'
  }
  
  const eventType = achievement.trigger_condition.event_type
  
  if (!eventType) {
    console.warn('Achievement missing event_type:', achievement)
    return 'other'
  }
  
  for (const [category, events] of Object.entries(ACHIEVEMENT_CATEGORIES)) {
    if (events.includes(eventType)) {
      return category
    }
  }
  
  return 'other'
}

// 筛选后的成就列表
const filteredAchievements = computed(() => {
  let result = []
  
  // 根据状态筛选
  switch (filterType.value) {
    case 'unlocked':
      result = unlockedAchievements.value
      break
    case 'locked':
      result = lockedAchievements.value
      break
    case 'in-progress':
      result = inProgressAchievements.value
      break
    default:
      result = achievements.value
  }
  
  // 根据类别筛选
  if (categoryFilter.value !== 'all') {
    result = result.filter(achievement => {
      const category = getAchievementCategory(achievement)
      return category === categoryFilter.value
    })
  }
  
  // 排序
  switch (sortBy.value) {
    case 'points-desc':
      result = [...result].sort((a, b) => b.points - a.points)
      break
    case 'points-asc':
      result = [...result].sort((a, b) => a.points - b.points)
      break
    case 'progress-desc':
      result = [...result].sort((a, b) => b.progress - a.progress)
      break
    case 'recent':
      result = [...result].sort((a, b) => {
        if (!a.unlocked_at) return 1
        if (!b.unlocked_at) return -1
        return new Date(b.unlocked_at) - new Date(a.unlocked_at)
      })
      break
    default:
      // 默认排序：已解锁在前，按积分排序
      result = [...result].sort((a, b) => {
        if (a.is_unlocked && !b.is_unlocked) return -1
        if (!a.is_unlocked && b.is_unlocked) return 1
        return b.points - a.points
      })
  }
  
  return result
})

// 获取类别图标
const getCategoryIcon = (category) => {
  const icons = {
    learning: '📚',
    teaching: '👨‍🏫',
    poetry: '🎨',
    other: '🏆'
  }
  return icons[category] || '🏆'
}

// 获取类别名称
const getCategoryName = (category) => {
  const names = {
    learning: '学习成就',
    teaching: '教学成就',
    poetry: '诗词成就',
    other: '其他成就'
  }
  return names[category] || '其他成就'
}

// 获取类别颜色
const getCategoryColor = (category) => {
  const colors = {
    learning: '#409eff',
    teaching: '#67c23a',
    poetry: '#e6a23c',
    other: '#909399'
  }
  return colors[category] || '#909399'
}

// 加载数据
const loadData = async () => {
  const [achievementsResult, statsResult, categoryStatsResult] = await Promise.all([
    achievementsStore.fetchAchievements(true),
    achievementsStore.fetchStats(),
    achievementsStore.fetchCategoryStats()
  ])
  
  if (!achievementsResult.success) {
    ElMessage.error(achievementsResult.message)
  }
  
  if (!statsResult.success) {
    ElMessage.error(statsResult.message)
  }
  
  if (!categoryStatsResult.success) {
    ElMessage.error(categoryStatsResult.message)
  }
}

// 刷新数据
const refreshData = async () => {
  await loadData()
  ElMessage.success('数据已刷新')
}

// 处理筛选变化
const handleFilterChange = () => {
  // 筛选变化时可以添加额外逻辑
}

// 处理类别变化
const handleCategoryChange = () => {
  // 类别变化时可以添加额外逻辑
  console.log('Category changed to:', categoryFilter.value)
  console.log('Filtered achievements count:', filteredAchievements.value.length)
}

// 计算每个类别的成就数量（用于调试）
const categoryCounts = computed(() => {
  const counts = {
    all: achievements.value.length,
    learning: 0,
    teaching: 0,
    poetry: 0,
    other: 0
  }
  
  achievements.value.forEach(achievement => {
    const category = getAchievementCategory(achievement)
    counts[category]++
  })
  
  return counts
})

// 处理排序变化
const handleSortChange = () => {
  // 排序变化时可以添加额外逻辑
}

// 关闭解锁动画
const closeUnlockAnimation = () => {
  achievementsStore.closeUnlockAnimation()
}

// WebSocket消息处理（带错误处理）
const handleAchievementUnlocked = (data) => {
  try {
    console.log('Received achievement unlock notification:', data)
    achievementsStore.handleAchievementUnlocked(data)
  } catch (error) {
    console.error('Error handling achievement unlock:', error)
    // 降级处理：重新加载成就列表
    ElMessage.warning('成就数据更新失败，正在刷新...')
    loadData()
  }
}

const handleProgressUpdate = (data) => {
  try {
    console.log('Received achievement progress update:', data)
    achievementsStore.handleProgressUpdate(data)
  } catch (error) {
    console.error('Error handling progress update:', error)
    // 静默失败，不影响用户体验
  }
}

// 生命周期
onMounted(async () => {
  await loadData()
  
  // 连接WebSocket（带错误处理）
  if (authStore.user?.id && authStore.token) {
    try {
      wsClient.connect(authStore.user.id, authStore.token)
      
      // 监听成就相关消息
      wsClient.on('achievement_unlocked', handleAchievementUnlocked)
      wsClient.on('achievement_progress', handleProgressUpdate)
      
      console.log('Achievement WebSocket listeners registered')
    } catch (error) {
      console.error('Failed to setup WebSocket for achievements:', error)
      ElMessage.warning('实时通知连接失败，成就更新可能会有延迟')
    }
  } else {
    console.warn('Cannot connect WebSocket: missing user ID or token')
  }
})

onUnmounted(() => {
  try {
    // 移除监听器
    wsClient.off('achievement_unlocked', handleAchievementUnlocked)
    wsClient.off('achievement_progress', handleProgressUpdate)
    console.log('Achievement WebSocket listeners removed')
  } catch (error) {
    console.error('Error removing WebSocket listeners:', error)
  }
})
</script>

<style scoped>
.achievements-page {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

/* 统计卡片 */
.stats-section {
  margin-bottom: 20px;
}

.stats-container {
  display: flex;
  gap: 16px;
  justify-content: center;
  flex-wrap: wrap;
}

.stat-card {
  flex: 1;
  min-width: 160px;
  max-width: 220px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 0;
}

.stat-icon {
  font-size: 40px;
  flex-shrink: 0;
}

.stat-card.total .stat-icon {
  color: #409eff;
}

.stat-card.unlocked .stat-icon {
  color: #67c23a;
}

.stat-card.points .stat-icon {
  color: #f59e0b;
}

.stat-card.completion .stat-icon {
  color: #e6a23c;
}

.stat-card.in-progress .stat-icon {
  color: #409eff;
}

.stat-info {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
  margin-bottom: 6px;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  white-space: nowrap;
}

/* 筛选区域 */
.filter-section {
  margin-bottom: 20px;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.filter-label {
  font-size: 12px;
  color: #606266;
  font-weight: 500;
  line-height: 1;
}

.refresh-col {
  display: flex;
  justify-content: flex-end;
}

.refresh-col .filter-group {
  width: 100%;
  max-width: 200px;
}

/* 成就列表 */
.achievements-list {
  min-height: 400px;
}

.achievements-grid {
  margin-top: 20px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(450px, 1fr));
  gap: 20px;
}

/* 列表动画 */
.achievement-list-move,
.achievement-list-enter-active,
.achievement-list-leave-active {
  transition: all 0.5s ease;
}

.achievement-list-enter-from {
  opacity: 0;
  transform: translateY(30px);
}

.achievement-list-leave-to {
  opacity: 0;
  transform: translateY(-30px);
}

.achievement-list-leave-active {
  position: absolute;
}

/* 类别统计 */
.category-stats-section {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.category-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #ebeef5;
  transition: all 0.3s ease;
  height: 100%;
}

.category-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.category-card.category-learning {
  border-left: 4px solid #409eff;
}

.category-card.category-teaching {
  border-left: 4px solid #67c23a;
}

.category-card.category-poetry {
  border-left: 4px solid #e6a23c;
}

.category-card.category-other {
  border-left: 4px solid #909399;
}

.category-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.category-icon {
  font-size: 24px;
}

.category-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.category-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stat-label-small {
  font-size: 13px;
  color: #909399;
}

.stat-value-small {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

/* 响应式 */
@media (max-width: 1200px) {
  .card-grid {
    grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  }
  
  .stat-icon {
    font-size: 36px;
  }
  
  .stat-value {
    font-size: 24px;
  }
}

@media (max-width: 768px) {
  .achievements-page {
    padding: 10px;
  }

  .card-grid {
    grid-template-columns: 1fr;
  }

  .stats-container {
    gap: 10px;
  }
  
  .stat-card {
    min-width: 140px;
    max-width: 100%;
  }

  .stat-value {
    font-size: 22px;
  }

  .stat-icon {
    font-size: 32px;
  }
  
  .stat-content {
    gap: 10px;
  }

  .refresh-col {
    justify-content: flex-start;
    margin-top: 12px;
  }
  
  .refresh-col .filter-group {
    max-width: 100%;
  }

  .filter-section :deep(.el-col) {
    margin-bottom: 12px;
  }
  
  .filter-group {
    gap: 6px;
  }

  .category-stats-section :deep(.el-col) {
    margin-bottom: 15px;
  }
}
</style>
