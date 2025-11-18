import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import { wsClient } from '@/utils/websocket'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/api'

export function useImageGeneration() {
  const authStore = useAuthStore()
  
  // 响应式状态
  const isConnected = ref(false)
  const activeTasks = reactive(new Map())
  const taskHistory = ref([])
  const connectionError = ref(null)
  
  // WebSocket 消息处理器
  const messageHandlers = new Map()
  
  // 计算属性
  const hasActiveTasks = computed(() => activeTasks.size > 0)
  const activeTasksList = computed(() => Array.from(activeTasks.values()))
  
  /**
   * 初始化 WebSocket 连接
   */
  function initializeConnection() {
    if (!authStore.isAuthenticated || !authStore.user?.id) {
      console.warn('用户未认证，无法建立WebSocket连接')
      return
    }
    
    try {
      // 连接 WebSocket
      wsClient.connect(authStore.user.id, authStore.token)
      
      // 监听连接状态
      isConnected.value = wsClient.isConnected.value
      
      // 注册消息处理器
      registerMessageHandlers()
      
      // 加载任务历史
      loadTaskHistory()
      
      console.log('图像生成WebSocket连接已初始化')
    } catch (error) {
      console.error('WebSocket连接初始化失败:', error)
      connectionError.value = error.message
    }
  }
  
  /**
   * 加载任务历史
   */
  async function loadTaskHistory() {
    try {
      const response = await api.get('/poetry-images/tasks/list', {
        params: {
          limit: 50
        }
      })
      
      const tasks = response.data || []
      
      // 分离活跃任务和历史任务
      tasks.forEach(task => {
        if (task.status === 'pending' || task.status === 'processing') {
          // 活跃任务
          if (!activeTasks.has(task.task_id)) {
            activeTasks.set(task.task_id, {
              id: task.task_id,
              status: task.status,
              progress: task.progress || 0,
              created_at: task.created_at,
              result_image_id: task.result_image_id,
              error: task.error_message
            })
            
            // 开始轮询
            startPolling(task.task_id)
          }
        } else {
          // 历史任务
          taskHistory.value.push({
            id: task.task_id,
            status: task.status,
            progress: task.progress || 0,
            created_at: task.created_at,
            completed_at: task.completed_at,
            result_image_id: task.result_image_id,
            error: task.error_message
          })
        }
      })
      
      console.log(`加载了 ${tasks.length} 个任务，其中 ${activeTasks.size} 个活跃任务`)
    } catch (error) {
      console.error('加载任务历史失败:', error)
    }
  }
  
  /**
   * 注册 WebSocket 消息处理器
   */
  function registerMessageHandlers() {
    // 图像生成任务状态更新
    wsClient.on('image_generation_progress', handleTaskProgress)
    wsClient.on('image_generation_completed', handleTaskCompleted)
    wsClient.on('image_generation_failed', handleTaskFailed)
    
    // 连接状态变化
    wsClient.on('connection_status', handleConnectionStatus)
    
    // 通用错误处理
    wsClient.on('error', handleError)
  }
  
  /**
   * 处理任务进度更新
   */
  function handleTaskProgress(data) {
    const { task_id, progress, current_step, step_description, estimated_time } = data
    
    if (activeTasks.has(task_id)) {
      const task = activeTasks.get(task_id)
      Object.assign(task, {
        status: 'progress',
        progress: Math.max(0, Math.min(100, progress)),
        current_step,
        step_description,
        estimated_time,
        updated_at: new Date().toISOString()
      })
      
      // 触发进度更新回调
      if (messageHandlers.has(`progress_${task_id}`)) {
        messageHandlers.get(`progress_${task_id}`)(task)
      }
    }
  }
  
  /**
   * 处理任务完成
   */
  function handleTaskCompleted(data) {
    const { 
      task_id, 
      image_id, 
      image_url, 
      generation_time, 
      style_label,
      size,
      prompt 
    } = data
    
    if (activeTasks.has(task_id)) {
      const task = activeTasks.get(task_id)
      Object.assign(task, {
        status: 'completed',
        progress: 100,
        result: {
          image_id,
          image_url,
          generation_time,
          style_label,
          size,
          prompt,
          title: `${task.poetry_title}意境图`
        },
        completed_at: new Date().toISOString()
      })
      
      // 移动到历史记录
      taskHistory.value.unshift({ ...task })
      
      // 触发完成回调
      if (messageHandlers.has(`completed_${task_id}`)) {
        messageHandlers.get(`completed_${task_id}`)(task)
      }
      
      // 显示成功通知
      ElNotification({
        title: '图像生成完成',
        message: `《${task.poetry_title}》的意境图像已生成完成`,
        type: 'success',
        duration: 5000,
        onClick: () => {
          // 可以跳转到图像详情页
          if (messageHandlers.has(`view_${task_id}`)) {
            messageHandlers.get(`view_${task_id}`)(task.result)
          }
        }
      })
      
      // 从活跃任务中移除
      activeTasks.delete(task_id)
    }
  }
  
  /**
   * 处理任务失败
   */
  function handleTaskFailed(data) {
    const { task_id, error_message, error_code, retry_count } = data
    
    if (activeTasks.has(task_id)) {
      const task = activeTasks.get(task_id)
      Object.assign(task, {
        status: 'failed',
        error: {
          message: error_message,
          code: error_code,
          title: '生成失败'
        },
        retry_count,
        failed_at: new Date().toISOString()
      })
      
      // 触发失败回调
      if (messageHandlers.has(`failed_${task_id}`)) {
        messageHandlers.get(`failed_${task_id}`)(task)
      }
      
      // 显示错误通知
      ElNotification({
        title: '图像生成失败',
        message: error_message || '图像生成过程中发生错误',
        type: 'error',
        duration: 8000
      })
    }
  }
  
  /**
   * 处理连接状态变化
   */
  function handleConnectionStatus(data) {
    const { connected, reason } = data
    isConnected.value = connected
    
    if (!connected) {
      connectionError.value = reason
      ElMessage.warning('WebSocket连接已断开，正在尝试重连...')
    } else {
      connectionError.value = null
      ElMessage.success('WebSocket连接已恢复')
    }
  }
  
  /**
   * 处理通用错误
   */
  function handleError(data) {
    const { message, code } = data
    console.error('WebSocket错误:', message, code)
    ElMessage.error(message || 'WebSocket通信错误')
  }
  
  /**
   * 轮询任务状态
   */
  async function pollTaskStatus(taskId) {
    try {
      // 使用更长的超时时间，避免频繁超时
      const response = await api.get(`/poetry-images/tasks/${taskId}`, {
        timeout: 30000 // 30秒超时
      })
      const taskData = response.data
      
      if (activeTasks.has(taskId)) {
        const task = activeTasks.get(taskId)
        
        // 更新任务状态
        Object.assign(task, {
          status: taskData.status,
          progress: taskData.progress || 0,
          error: taskData.error_message
        })
        
        // 如果任务完成，获取图像信息
        if (taskData.status === 'completed' && taskData.result_image_id) {
          try {
            const imageResponse = await api.get(`/poetry-images/${taskData.result_image_id}`)
            const imageData = imageResponse.data
            
            task.result = {
              image_id: imageData.id,
              image_url: imageData.image_url,
              generation_time: imageData.generation_time,
              style_label: imageData.style,
              size: imageData.size,
              prompt: imageData.prompt,
              title: `${task.poetry_title}意境图`
            }
            
            // 触发完成回调
            if (messageHandlers.has(`completed_${taskId}`)) {
              messageHandlers.get(`completed_${taskId}`)(task)
            }
            
            // 显示成功通知
            ElNotification({
              title: '图像生成完成',
              message: `《${task.poetry_title}》的意境图像已生成完成`,
              type: 'success',
              duration: 5000
            })
            
            // 移动到历史记录
            taskHistory.value.unshift({ ...task })
            activeTasks.delete(taskId)
            
            return true // 任务完成，停止轮询
          } catch (error) {
            console.error('获取图像信息失败:', error)
          }
        } else if (taskData.status === 'failed') {
          // 触发失败回调
          if (messageHandlers.has(`failed_${taskId}`)) {
            messageHandlers.get(`failed_${taskId}`)(task)
          }
          
          ElNotification({
            title: '图像生成失败',
            message: task.error || '生成过程中出现错误',
            type: 'error',
            duration: 5000
          })
          
          taskHistory.value.unshift({ ...task })
          activeTasks.delete(taskId)
          
          return true // 任务失败，停止轮询
        } else {
          // 触发进度回调
          if (messageHandlers.has(`progress_${taskId}`)) {
            messageHandlers.get(`progress_${taskId}`)(task)
          }
        }
      }
      
      return false // 继续轮询
    } catch (error) {
      console.error('轮询任务状态失败:', error)
      
      // 如果是超时错误，不影响继续轮询
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        console.warn(`Task ${taskId} polling timeout, will retry...`)
        return false // 继续轮询
      }
      
      // 如果是网络错误，也继续轮询
      if (error.code === 'ERR_NETWORK' || !error.response) {
        console.warn(`Task ${taskId} network error, will retry...`)
        return false // 继续轮询
      }
      
      // 如果是404或其他严重错误，停止轮询
      if (error.response?.status === 404) {
        console.error(`Task ${taskId} not found, stopping polling`)
        activeTasks.delete(taskId)
        ElMessage.error('任务不存在')
        return true // 停止轮询
      }
      
      return false // 其他错误继续轮询
    }
  }
  
  /**
   * 开始轮询任务
   */
  function startPolling(taskId) {
    const startTime = Date.now()
    const maxDuration = 15 * 60 * 1000 // 15分钟超时（增加超时时间）
    let pollCount = 0
    let consecutiveErrors = 0
    const maxConsecutiveErrors = 5 // 最多连续5次错误
    
    const pollInterval = setInterval(async () => {
      pollCount++
      const elapsed = Date.now() - startTime
      
      // 检查是否超时
      if (elapsed > maxDuration) {
        console.warn(`Task ${taskId} polling timeout after ${elapsed}ms`)
        clearInterval(pollInterval)
        
        // 标记任务为超时
        if (activeTasks.has(taskId)) {
          const task = activeTasks.get(taskId)
          task.status = 'timeout'
          task.error = '任务执行超时'
          taskHistory.value.unshift({ ...task })
          activeTasks.delete(taskId)
        }
        
        ElNotification({
          title: '任务超时',
          message: '图像生成任务超时，请稍后查看任务历史',
          type: 'warning',
          duration: 5000
        })
        
        if (window._imageTaskPolls) {
          window._imageTaskPolls.delete(taskId)
        }
        
        return
      }
      
      // 检查连续错误次数
      if (consecutiveErrors >= maxConsecutiveErrors) {
        console.error(`Task ${taskId} has ${consecutiveErrors} consecutive errors, stopping polling`)
        clearInterval(pollInterval)
        
        if (activeTasks.has(taskId)) {
          const task = activeTasks.get(taskId)
          task.status = 'error'
          task.error = '轮询失败次数过多'
          taskHistory.value.unshift({ ...task })
          activeTasks.delete(taskId)
        }
        
        ElNotification({
          title: '轮询失败',
          message: '任务状态查询失败次数过多，请检查网络连接',
          type: 'error',
          duration: 5000
        })
        
        if (window._imageTaskPolls) {
          window._imageTaskPolls.delete(taskId)
        }
        
        return
      }
      
      try {
        const shouldStop = await pollTaskStatus(taskId)
        consecutiveErrors = 0 // 成功后重置错误计数
        
        if (shouldStop) {
          clearInterval(pollInterval)
          if (window._imageTaskPolls) {
            window._imageTaskPolls.delete(taskId)
          }
        }
      } catch (error) {
        consecutiveErrors++
        console.warn(`Task ${taskId} polling error (${consecutiveErrors}/${maxConsecutiveErrors}):`, error.message)
      }
    }, 5000) // 每5秒轮询一次（增加轮询间隔，减少服务器压力）
    
    // 保存轮询定时器，以便后续清理
    if (!window._imageTaskPolls) {
      window._imageTaskPolls = new Map()
    }
    window._imageTaskPolls.set(taskId, { interval: pollInterval, startTime })
  }
  
  /**
   * 停止轮询任务
   */
  function stopPolling(taskId) {
    if (window._imageTaskPolls && window._imageTaskPolls.has(taskId)) {
      const pollData = window._imageTaskPolls.get(taskId)
      if (pollData && pollData.interval) {
        clearInterval(pollData.interval)
      } else {
        // 兼容旧格式
        clearInterval(pollData)
      }
      window._imageTaskPolls.delete(taskId)
    }
  }
  
  /**
   * 开始图像生成任务
   */
  async function startImageGeneration(params) {
    try {
      // 调用API创建任务
      const response = await api.post('/poetry-images/generate', params)
      const { task_id } = response.data
      
      // 创建任务状态对象
      const task = {
        id: task_id,
        poetry_id: params.poetry_id,
        poetry_title: params.poetry_title || '未知诗词',
        generation_type: params.generation_type,
        style: params.style,
        size: params.size,
        status: 'pending',
        progress: 0,
        current_step: '',
        step_description: '等待开始',
        created_at: new Date().toISOString(),
        params
      }
      
      // 添加到活跃任务
      activeTasks.set(task_id, task)
      
      // 开始轮询任务状态（作为 WebSocket 的备用方案）
      startPolling(task_id)
      
      return {
        success: true,
        task_id,
        task
      }
    } catch (error) {
      console.error('创建图像生成任务失败:', error)
      ElMessage.error(error.response?.data?.detail || '创建任务失败')
      
      return {
        success: false,
        error: error.message
      }
    }
  }
  
  /**
   * 取消图像生成任务
   */
  async function cancelImageGeneration(taskId) {
    try {
      await api.post(`/poetry-images/tasks/${taskId}/cancel`)
      
      // 停止轮询
      stopPolling(taskId)
      
      if (activeTasks.has(taskId)) {
        const task = activeTasks.get(taskId)
        task.status = 'cancelled'
        task.cancelled_at = new Date().toISOString()
        
        // 移动到历史记录
        taskHistory.value.unshift({ ...task })
        activeTasks.delete(taskId)
      }
      
      ElMessage.success('任务已取消')
      return true
    } catch (error) {
      console.error('取消任务失败:', error)
      ElMessage.error('取消任务失败')
      return false
    }
  }
  
  /**
   * 重试失败的任务
   */
  async function retryImageGeneration(taskId) {
    const task = activeTasks.get(taskId)
    if (!task) {
      ElMessage.error('任务不存在')
      return false
    }
    
    // 重置任务状态
    Object.assign(task, {
      status: 'pending',
      progress: 0,
      current_step: '',
      step_description: '准备重试',
      error: null,
      retry_count: (task.retry_count || 0) + 1
    })
    
    try {
      await api.post(`/poetry-images/tasks/${taskId}/retry`)
      ElMessage.success('任务已重新提交')
      return true
    } catch (error) {
      console.error('重试任务失败:', error)
      ElMessage.error('重试任务失败')
      return false
    }
  }
  
  /**
   * 获取任务状态
   */
  async function getTaskStatus(taskId) {
    try {
      const response = await api.get(`/poetry-images/tasks/${taskId}`)
      return response.data
    } catch (error) {
      console.error('获取任务状态失败:', error)
      return null
    }
  }
  
  /**
   * 注册任务事件监听器
   */
  function onTaskProgress(taskId, callback) {
    messageHandlers.set(`progress_${taskId}`, callback)
  }
  
  function onTaskCompleted(taskId, callback) {
    messageHandlers.set(`completed_${taskId}`, callback)
  }
  
  function onTaskFailed(taskId, callback) {
    messageHandlers.set(`failed_${taskId}`, callback)
  }
  
  function onTaskView(taskId, callback) {
    messageHandlers.set(`view_${taskId}`, callback)
  }
  
  /**
   * 移除任务事件监听器
   */
  function offTaskEvents(taskId) {
    messageHandlers.delete(`progress_${taskId}`)
    messageHandlers.delete(`completed_${taskId}`)
    messageHandlers.delete(`failed_${taskId}`)
    messageHandlers.delete(`view_${taskId}`)
  }
  
  /**
   * 清理历史记录
   */
  function clearHistory() {
    taskHistory.value = []
  }
  
  /**
   * 获取任务统计信息
   */
  const taskStats = computed(() => {
    const total = taskHistory.value.length + activeTasks.size
    const completed = taskHistory.value.filter(t => t.status === 'completed').length
    const failed = taskHistory.value.filter(t => t.status === 'failed').length
    const active = activeTasks.size
    
    return {
      total,
      completed,
      failed,
      active,
      success_rate: total > 0 ? Math.round((completed / total) * 100) : 0
    }
  })
  
  /**
   * 重新连接 WebSocket
   */
  function reconnect() {
    wsClient.disconnect()
    setTimeout(() => {
      initializeConnection()
    }, 1000)
  }
  
  // 生命周期钩子
  onMounted(() => {
    if (authStore.isAuthenticated) {
      initializeConnection()
    }
  })
  
  onUnmounted(() => {
    // 清理事件监听器
    wsClient.off('image_generation_progress', handleTaskProgress)
    wsClient.off('image_generation_completed', handleTaskCompleted)
    wsClient.off('image_generation_failed', handleTaskFailed)
    wsClient.off('connection_status', handleConnectionStatus)
    wsClient.off('error', handleError)
    
    // 清理消息处理器
    messageHandlers.clear()
  })
  
  return {
    // 状态
    isConnected,
    activeTasks: activeTasksList,
    taskHistory,
    connectionError,
    hasActiveTasks,
    taskStats,
    
    // 方法
    initializeConnection,
    reconnect,
    loadTaskHistory,
    startImageGeneration,
    cancelImageGeneration,
    retryImageGeneration,
    getTaskStatus,
    clearHistory,
    
    // 事件监听
    onTaskProgress,
    onTaskCompleted,
    onTaskFailed,
    onTaskView,
    offTaskEvents
  }
}