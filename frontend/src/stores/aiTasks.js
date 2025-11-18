import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'
import { wsClient } from '@/utils/websocket'

export const useAITasksStore = defineStore('aiTasks', () => {
  const tasks = ref([])
  const loading = ref(false)

  // 计算活动任务数量（排队中和处理中的任务）
  const activeTaskCount = computed(() => {
    return tasks.value.filter(
      task => task.status === 'pending' || task.status === 'processing'
    ).length
  })

  // 获取任务列表
  async function fetchTasks() {
    loading.value = true
    try {
      const response = await api.get('/ai-tasks', {
        params: {
          page: 1,
          page_size: 100 // 获取足够多的任务来计算活动任务数
        }
      })
      tasks.value = response.data.items || []
    } catch (error) {
      console.error('获取任务列表失败:', error)
    } finally {
      loading.value = false
    }
  }

  // 更新任务状态
  function updateTask(taskId, updates) {
    const taskIndex = tasks.value.findIndex(t => t.id === taskId)
    if (taskIndex !== -1) {
      tasks.value[taskIndex] = { ...tasks.value[taskIndex], ...updates }
    } else {
      // 如果任务不在列表中，重新获取
      fetchTasks()
    }
  }

  // 添加新任务
  function addTask(task) {
    tasks.value.unshift(task)
  }

  // 删除任务
  function removeTask(taskId) {
    const taskIndex = tasks.value.findIndex(t => t.id === taskId)
    if (taskIndex !== -1) {
      tasks.value.splice(taskIndex, 1)
    }
  }

  // 设置WebSocket监听
  function setupWebSocketListeners() {
    wsClient.on('task_update', (data) => {
      const { task_id, status, progress, error_message } = data
      
      const updates = { status }
      if (progress !== undefined) {
        updates.progress = progress
      }
      if (error_message) {
        updates.error_message = error_message
      }
      if (status === 'completed' || status === 'failed') {
        updates.completed_at = new Date().toISOString()
      }
      
      updateTask(task_id, updates)
    })

    wsClient.on('task_created', (data) => {
      addTask(data.task)
    })
  }

  // 移除WebSocket监听
  function removeWebSocketListeners() {
    wsClient.off('task_update')
    wsClient.off('task_created')
  }

  return {
    tasks,
    loading,
    activeTaskCount,
    fetchTasks,
    updateTask,
    addTask,
    removeTask,
    setupWebSocketListeners,
    removeWebSocketListeners
  }
})
