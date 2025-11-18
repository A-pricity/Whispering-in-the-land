import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'
import { ElNotification } from 'element-plus'

export const useAchievementsStore = defineStore('achievements', () => {
  const achievements = ref([])
  const userAchievements = ref([])  // 用户成就记录（包含解锁时间等详细信息）
  const stats = ref({
    total_achievements: 0,
    unlocked_count: 0,
    locked_count: 0,
    total_points: 0,
    completion_rate: 0
  })
  const categoryStats = ref({
    learning: {
      total: 0,
      unlocked: 0,
      in_progress: 0,
      completion_rate: 0.0,
      total_points: 0,
      earned_points: 0
    },
    teaching: {
      total: 0,
      unlocked: 0,
      in_progress: 0,
      completion_rate: 0.0,
      total_points: 0,
      earned_points: 0
    },
    poetry: {
      total: 0,
      unlocked: 0,
      in_progress: 0,
      completion_rate: 0.0,
      total_points: 0,
      earned_points: 0
    },
    other: {
      total: 0,
      unlocked: 0,
      in_progress: 0,
      completion_rate: 0.0,
      total_points: 0,
      earned_points: 0
    }
  })
  const loading = ref(false)
  const showUnlockAnimation = ref(false)
  const currentUnlockedAchievement = ref(null)

  // 计算属性
  const unlockedAchievements = computed(() => 
    achievements.value.filter(a => a.is_unlocked)
  )
  
  const lockedAchievements = computed(() => 
    achievements.value.filter(a => !a.is_unlocked)
  )

  const inProgressAchievements = computed(() =>
    achievements.value.filter(a => !a.is_unlocked && a.progress > 0)
  )

  // 计算进行中的成就数量
  const inProgressCount = computed(() => 
    achievements.value.filter(a => !a.is_unlocked && a.progress > 0).length
  )

  // 获取成就列表
  async function fetchAchievements(includeLocked = true) {
    loading.value = true
    try {
      const response = await api.get('/achievements', {
        params: { include_locked: includeLocked }
      })
      achievements.value = response.data
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        message: error.response?.data?.detail || '获取成就列表失败'
      }
    } finally {
      loading.value = false
    }
  }

  // 获取用户成就记录（包含解锁时间等详细信息）
  async function fetchUserAchievements() {
    try {
      const response = await api.get('/achievements/unlocked')
      userAchievements.value = response.data
      return { success: true, data: response.data }
    } catch (error) {
      console.error('Failed to fetch user achievements:', error)
      return {
        success: false,
        message: error.response?.data?.detail || '获取用户成就记录失败'
      }
    }
  }

  // 按类别获取成就
  async function fetchAchievementsByCategory() {
    loading.value = true
    try {
      const response = await api.get('/achievements/by-category')
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        message: error.response?.data?.detail || '获取成就分类失败'
      }
    } finally {
      loading.value = false
    }
  }

  // 获取成就进度详情
  async function fetchAchievementProgress(achievementId) {
    try {
      const response = await api.get(`/achievements/progress/${achievementId}`)
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        message: error.response?.data?.detail || '获取成就进度失败'
      }
    }
  }

  // 获取成就统计
  async function fetchStats() {
    try {
      const response = await api.get('/achievements/stats')
      stats.value = response.data
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        message: error.response?.data?.detail || '获取成就统计失败'
      }
    }
  }

  // 获取类别统计
  async function fetchCategoryStats() {
    try {
      const response = await api.get('/achievements/category-stats')
      categoryStats.value = response.data
      return { success: true, data: response.data }
    } catch (error) {
      return {
        success: false,
        message: error.response?.data?.detail || '获取类别统计失败'
      }
    }
  }

  // 处理成就解锁通知（优化版）
  function handleAchievementUnlocked(data) {
    try {
      // 验证数据完整性
      if (!data || !data.achievement_id) {
        console.error('Invalid achievement unlock data:', data)
        return
      }

      // 更新成就列表中的对应项
      const index = achievements.value.findIndex(a => a.id === data.achievement_id)
      if (index !== -1) {
        // 创建新对象以触发响应式更新
        achievements.value[index] = {
          ...achievements.value[index],
          is_unlocked: true,
          unlocked_at: data.unlocked_at || new Date().toISOString(),
          progress: 100,
          current_value: data.current_value || achievements.value[index].target_value,
          target_value: data.target_value || achievements.value[index].target_value
        }
        
        // 强制触发数组更新
        achievements.value = [...achievements.value]
      } else {
        // 如果成就不在列表中，重新获取成就列表
        console.warn('Achievement not found in list, refreshing...')
        fetchAchievements()
      }

      // 更新统计数据 - 创建新对象以触发响应式更新
      const newUnlockedCount = stats.value.unlocked_count + 1
      stats.value = {
        ...stats.value,
        unlocked_count: newUnlockedCount,
        locked_count: Math.max(0, stats.value.locked_count - 1),
        total_points: stats.value.total_points + (data.points || 0),
        completion_rate: stats.value.total_achievements > 0 
          ? Math.round(newUnlockedCount / stats.value.total_achievements * 10000) / 100
          : 0
      }

      // 显示解锁动画
      currentUnlockedAchievement.value = {
        id: data.achievement_id,
        name: data.achievement_name || '未知成就',
        description: data.achievement_description || '',
        icon_url: data.achievement_icon_url || null,
        points: data.points || 0,
        unlocked_at: data.unlocked_at || new Date().toISOString()
      }
      showUnlockAnimation.value = true

      // 显示通知
      ElNotification({
        title: '🎉 成就解锁！',
        message: `恭喜你解锁了成就：${data.achievement_name || '未知成就'}`,
        type: 'success',
        duration: 5000,
        position: 'top-right'
      })
      
      // 异步重新获取最新统计数据以确保同步
      fetchStats().catch(err => {
        console.error('Failed to refresh stats after achievement unlock:', err)
      })
    } catch (error) {
      console.error('Error handling achievement unlock:', error)
      // 发生错误时重新获取数据
      fetchAchievements()
      fetchStats()
    }
  }

  // 处理成就进度更新（优化版）
  function handleProgressUpdate(data) {
    try {
      // 验证数据完整性
      if (!data || !data.achievement_id) {
        console.error('Invalid progress update data:', data)
        return
      }

      const index = achievements.value.findIndex(a => a.id === data.achievement_id)
      if (index !== -1) {
        // 只有在进度真正变化时才更新
        const currentProgress = achievements.value[index].progress || 0
        if (data.progress !== currentProgress) {
          // 创建新对象以触发响应式更新
          achievements.value[index] = {
            ...achievements.value[index],
            progress: data.progress || 0,
            current_value: data.current_value || 0,
            target_value: data.target_value || achievements.value[index].target_value || 1
          }
          
          // 强制触发数组更新
          achievements.value = [...achievements.value]

          // 显示进度通知（仅在关键里程碑时显示，避免过于频繁）
          const milestones = [25, 50, 75]
          if (milestones.includes(data.progress) && data.progress < 100) {
            ElNotification({
              title: '成就进度更新',
              message: `${data.achievement_name || '成就'}: ${data.current_value || 0}/${data.target_value || '?'} (${data.progress}%)`,
              type: 'info',
              duration: 3000,
              position: 'bottom-right'
            })
          }
        }
      } else {
        // 如果成就不在列表中，可能是新成就，重新获取列表
        console.warn('Achievement not found for progress update, refreshing...')
        fetchAchievements()
      }
    } catch (error) {
      console.error('Error handling progress update:', error)
    }
  }

  // 关闭解锁动画
  function closeUnlockAnimation() {
    showUnlockAnimation.value = false
    currentUnlockedAchievement.value = null
  }

  // 根据ID获取成就
  function getAchievementById(id) {
    return achievements.value.find(a => a.id === id)
  }

  // 重置状态
  function reset() {
    achievements.value = []
    stats.value = {
      total_achievements: 0,
      unlocked_count: 0,
      locked_count: 0,
      total_points: 0,
      completion_rate: 0
    }
    categoryStats.value = {
      learning: { total: 0, unlocked: 0, in_progress: 0, completion_rate: 0.0, total_points: 0, earned_points: 0 },
      teaching: { total: 0, unlocked: 0, in_progress: 0, completion_rate: 0.0, total_points: 0, earned_points: 0 },
      poetry: { total: 0, unlocked: 0, in_progress: 0, completion_rate: 0.0, total_points: 0, earned_points: 0 },
      other: { total: 0, unlocked: 0, in_progress: 0, completion_rate: 0.0, total_points: 0, earned_points: 0 }
    }
    loading.value = false
    showUnlockAnimation.value = false
    currentUnlockedAchievement.value = null
  }

  return {
    achievements,
    userAchievements,  // 新增
    stats,
    categoryStats,
    loading,
    showUnlockAnimation,
    currentUnlockedAchievement,
    unlockedAchievements,
    lockedAchievements,
    inProgressAchievements,
    inProgressCount,
    fetchAchievements,
    fetchUserAchievements,  // 新增
    fetchAchievementsByCategory,
    fetchAchievementProgress,
    fetchStats,
    fetchCategoryStats,
    handleAchievementUnlocked,
    handleProgressUpdate,
    closeUnlockAnimation,
    getAchievementById,
    reset
  }
})
