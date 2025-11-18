<template>
  <div class="exercise-generate-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">生成练习题</span>
      </template>
    </el-page-header>

    <el-card class="form-card">
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="120px"
        label-position="top"
      >
        <!-- 选择诗词 -->
        <el-form-item label="选择诗词" prop="poetry_id">
          <el-select
            v-model="form.poetry_id"
            placeholder="请选择诗词"
            filterable
            remote
            :remote-method="searchPoetry"
            :loading="searchLoading"
            style="width: 100%"
            @change="handlePoetryChange"
          >
            <el-option
              v-for="item in poetryList"
              :key="item.id"
              :label="`${item.title} - ${item.author}`"
              :value="item.id"
            >
              <div class="poetry-option">
                <span class="poetry-title">{{ item.title }}</span>
                <span class="poetry-author">{{ item.author }}</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- 选择题型 -->
        <el-form-item label="题型配置" prop="question_types">
          <div class="question-type-config">
            <div
              v-for="(label, type) in QUESTION_TYPE_LABELS"
              :key="type"
              class="type-item"
            >
              <el-checkbox
                v-model="form.question_types[type].enabled"
                @change="handleTypeChange(type)"
              >
                {{ label }}
              </el-checkbox>
              <el-input-number
                v-if="form.question_types[type].enabled"
                v-model="form.question_types[type].count"
                :min="1"
                :max="20"
                size="small"
                style="margin-left: 10px"
              />
              <span v-if="form.question_types[type].enabled" class="count-label">题</span>
            </div>
          </div>
          <div class="form-tip">
            总计：{{ totalQuestions }} 题
          </div>
        </el-form-item>

        <!-- 难度选择 -->
        <el-form-item label="难度等级">
          <el-radio-group v-model="form.difficulty">
            <el-radio label="easy">简单</el-radio>
            <el-radio label="medium">中等</el-radio>
            <el-radio label="hard">困难</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 诗词预览 -->
        <el-form-item v-if="selectedPoetry" label="诗词预览">
          <el-card shadow="never" class="poetry-preview">
            <h3>{{ selectedPoetry.title }}</h3>
            <p class="author">{{ selectedPoetry.dynasty }} · {{ selectedPoetry.author }}</p>
            <div class="content">{{ selectedPoetry.content }}</div>
          </el-card>
        </el-form-item>

        <!-- 操作按钮 -->
        <el-form-item>
          <el-button type="primary" :loading="generating" @click="handleGenerate">
            <el-icon v-if="!generating"><MagicStick /></el-icon>
            {{ generating ? '生成中...' : '开始生成' }}
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 生成进度 -->
    <el-card v-if="taskId" class="progress-card">
      <template #header>
        <div class="card-header">
          <span>生成进度</span>
          <el-tag :type="taskStatusType">{{ taskStatusLabel }}</el-tag>
        </div>
      </template>
      
      <el-progress
        :percentage="progress"
        :status="progressStatus"
        :stroke-width="20"
      />
      
      <div v-if="taskStatus === 'failed'" class="error-message">
        <el-alert type="error" :closable="false">
          <template #title>
            生成失败：{{ errorMessage }}
          </template>
        </el-alert>
      </div>

      <div v-if="taskStatus === 'completed'" class="success-message">
        <el-result icon="success" :title="`成功生成 ${generatedCount} 道题目！`">
          <template #extra>
            <el-button type="primary" @click="viewResults">查看题目</el-button>
            <el-button @click="handleReset">继续生成</el-button>
          </template>
        </el-result>
      </div>
    </el-card>

    <!-- 生成结果列表 -->
    <el-card v-if="results.length > 0" class="results-card">
      <template #header>
        <div class="card-header">
          <span>生成的题目（{{ results.length }}）</span>
          <el-button size="small" type="primary" @click="exportAllExercises">
            <el-icon><Download /></el-icon>
            导出全部
          </el-button>
        </div>
      </template>
      
      <div class="exercise-list">
        <el-card
          v-for="(exercise, index) in results"
          :key="exercise.id"
          shadow="hover"
          class="exercise-item"
        >
          <div class="exercise-header">
            <el-tag size="small">{{ QUESTION_TYPE_LABELS[exercise.question_type] }}</el-tag>
            <span class="exercise-number">第 {{ index + 1 }} 题</span>
          </div>
          
          <div class="exercise-question">
            {{ exercise.question_text }}
          </div>
          
          <!-- 选择题选项 -->
          <div v-if="exercise.question_type === 'choice' && exercise.options" class="exercise-options">
            <div
              v-for="(option, optIndex) in exercise.options"
              :key="optIndex"
              class="option-item"
            >
              <span class="option-label">{{ String.fromCharCode(65 + optIndex) }}.</span>
              <span>{{ option }}</span>
            </div>
          </div>
          
          <el-divider />
          
          <div class="exercise-answer">
            <div class="answer-label">答案：</div>
            <div class="answer-content">{{ exercise.correct_answer }}</div>
          </div>
          
          <div v-if="exercise.explanation" class="exercise-explanation">
            <div class="explanation-label">解析：</div>
            <div class="explanation-content">{{ exercise.explanation }}</div>
          </div>
          
          <div class="exercise-actions">
            <el-button size="small" @click="copyExercise(exercise)">
              <el-icon><CopyDocument /></el-icon>
              复制
            </el-button>
            <el-button size="small" type="danger" @click="deleteExercise(exercise.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MagicStick, CopyDocument, Download, Delete } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { QUESTION_TYPE_LABELS, TASK_STATUS, TASK_STATUS_LABELS } from '@/utils/constants'
import { wsClient } from '@/utils/websocket'
import api from '@/utils/api'
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const router = useRouter()
const { checkTextGenerationKey } = useApiKeyCheck()
const authStore = useAuthStore()
const formRef = ref(null)

const form = ref({
  poetry_id: '',
  question_types: {
    choice: { enabled: true, count: 5 },
    fill_blank: { enabled: true, count: 3 },
    short_answer: { enabled: false, count: 2 }
  },
  difficulty: 'medium'
})

const rules = {
  poetry_id: [
    { required: true, message: '请选择诗词', trigger: 'change' }
  ]
}

const poetryList = ref([])
const searchLoading = ref(false)
const selectedPoetry = ref(null)
const generating = ref(false)
const taskId = ref(null)
const taskStatus = ref('')
const progress = ref(0)
const errorMessage = ref('')
const generatedCount = ref(0)
const results = ref([])

const totalQuestions = computed(() => {
  let total = 0
  Object.values(form.value.question_types).forEach(type => {
    if (type.enabled) {
      total += type.count
    }
  })
  return total
})

const taskStatusType = computed(() => {
  const typeMap = {
    pending: 'info',
    progress: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return typeMap[taskStatus.value] || 'info'
})

const taskStatusLabel = computed(() => {
  return TASK_STATUS_LABELS[taskStatus.value] || '未知'
})

const progressStatus = computed(() => {
  if (taskStatus.value === 'completed') return 'success'
  if (taskStatus.value === 'failed') return 'exception'
  return undefined
})

// 搜索诗词
async function searchPoetry(query) {
  if (!query) {
    await fetchPoetryList()
    return
  }
  
  searchLoading.value = true
  try {
    const response = await api.get('/poetry', {
      params: { search: query, limit: 20 }
    })
    poetryList.value = response.data.items || []
  } catch (error) {
    console.error('搜索诗词失败:', error)
  } finally {
    searchLoading.value = false
  }
}

// 获取诗词列表
async function fetchPoetryList() {
  searchLoading.value = true
  try {
    const response = await api.get('/poetry', {
      params: { limit: 20 }
    })
    poetryList.value = response.data.items || []
  } catch (error) {
    console.error('获取诗词列表失败:', error)
  } finally {
    searchLoading.value = false
  }
}

// 诗词选择变化
async function handlePoetryChange(poetryId) {
  const poetry = poetryList.value.find(p => p.id === poetryId)
  if (poetry) {
    selectedPoetry.value = poetry
  } else {
    try {
      const response = await api.get(`/poetry/${poetryId}`)
      selectedPoetry.value = response.data
    } catch (error) {
      console.error('获取诗词详情失败:', error)
    }
  }
}

// 题型变化
function handleTypeChange(type) {
  if (!form.value.question_types[type].enabled) {
    form.value.question_types[type].count = 0
  } else if (form.value.question_types[type].count === 0) {
    form.value.question_types[type].count = 1
  }
}

// 开始生成
async function handleGenerate() {
  if (!formRef.value) return
  
  // 先检查API密钥
  const hasKey = await checkTextGenerationKey()
  if (!hasKey) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    if (totalQuestions.value === 0) {
      ElMessage.warning('请至少选择一种题型并设置题目数量')
      return
    }
    
    generating.value = true
    taskStatus.value = 'pending'
    progress.value = 0
    errorMessage.value = ''
    generatedCount.value = 0
    results.value = []
    
    try {
      // 构建请求数据
      const questionTypes = []
      Object.entries(form.value.question_types).forEach(([type, config]) => {
        if (config.enabled && config.count > 0) {
          questionTypes.push({
            type: type,
            count: config.count
          })
        }
      })
      
      const response = await api.post('/exercises', {
        poetry_id: form.value.poetry_id,
        question_types: questionTypes,
        difficulty: form.value.difficulty
      })
      
      taskId.value = response.data.task_id
      ElMessage.success('任务已提交，正在生成中...')
      
      // 连接WebSocket监听任务进度
      connectWebSocket()
      
      // 同时启动轮询作为备用方案
      startPolling()
    } catch (error) {
      generating.value = false
      taskStatus.value = 'failed'
      errorMessage.value = error.response?.data?.detail || '提交任务失败'
    }
  })
}

// 连接WebSocket
function connectWebSocket() {
  console.log('连接WebSocket...')
  console.log('用户ID:', authStore.user.id)
  console.log('Token:', authStore.token ? '已设置' : '未设置')
  console.log('WebSocket连接状态:', wsClient.isConnected.value)
  
  if (!wsClient.isConnected.value) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  // 移除旧的监听器（如果存在）
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
  
  // 添加新的监听器 - 监听所有类型的任务更新消息
  wsClient.on('task_progress', handleTaskUpdate)
  wsClient.on('task_completed', handleTaskUpdate)
  wsClient.on('task_failed', handleTaskUpdate)
  wsClient.on('task_started', handleTaskUpdate)
  wsClient.on('task_update', handleTaskUpdate)
  
  console.log('WebSocket监听器已设置')
}

// 轮询任务状态
let pollInterval = null
let consecutiveErrors = 0
const maxConsecutiveErrors = 5
const maxPollDuration = 15 * 60 * 1000 // 15分钟
let pollStartTime = null

function startPolling() {
  if (pollInterval) {
    clearInterval(pollInterval)
  }
  
  consecutiveErrors = 0
  pollStartTime = Date.now()
  
  pollInterval = setInterval(async () => {
    if (!taskId.value || !generating.value) {
      clearInterval(pollInterval)
      return
    }
    
    // 检查是否超时
    const elapsed = Date.now() - pollStartTime
    if (elapsed > maxPollDuration) {
      console.warn(`Task ${taskId.value} polling timeout after ${elapsed}ms`)
      clearInterval(pollInterval)
      generating.value = false
      taskStatus.value = 'timeout'
      errorMessage.value = '任务执行超时'
      ElMessage.error('任务执行超时，请稍后查看任务历史')
      return
    }
    
    // 检查连续错误次数
    if (consecutiveErrors >= maxConsecutiveErrors) {
      console.error(`Task ${taskId.value} has ${consecutiveErrors} consecutive errors, stopping polling`)
      clearInterval(pollInterval)
      generating.value = false
      taskStatus.value = 'error'
      errorMessage.value = '轮询失败次数过多'
      ElMessage.error('任务状态查询失败次数过多，请检查网络连接')
      return
    }
    
    try {
      const response = await api.get(`/ai-tasks/${taskId.value}`, {
        timeout: 30000 // 30秒超时
      })
      const task = response.data
      
      consecutiveErrors = 0 // 成功后重置错误计数
      console.log('轮询任务状态:', task)
      
      if (task.progress !== undefined) {
        progress.value = task.progress
      }
      
      if (task.status === 'COMPLETED') {
        clearInterval(pollInterval)
        generating.value = false
        progress.value = 100
        
        const count = task.result_data?.total_generated || task.result_data?.count || 0
        generatedCount.value = count
        
        ElMessage.success(`练习题生成成功！共生成 ${count} 道题目`)
        
        setTimeout(() => {
          router.push({
            name: 'ExerciseList',
            query: { poetry_id: form.value.poetry_id }
          })
        }, 2000)
      } else if (task.status === 'FAILED') {
        clearInterval(pollInterval)
        generating.value = false
        errorMessage.value = task.error_message || '生成失败'
        ElMessage.error('练习题生成失败: ' + errorMessage.value)
      }
    } catch (error) {
      consecutiveErrors++
      console.warn(`轮询任务状态失败 (${consecutiveErrors}/${maxConsecutiveErrors}):`, error.message)
      
      // 如果是超时或网络错误，继续轮询
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        console.warn(`Task ${taskId.value} polling timeout, will retry...`)
      } else if (error.code === 'ERR_NETWORK' || !error.response) {
        console.warn(`Task ${taskId.value} network error, will retry...`)
      } else if (error.response?.status === 404) {
        // 任务不存在，停止轮询
        console.error(`Task ${taskId.value} not found, stopping polling`)
        clearInterval(pollInterval)
        generating.value = false
        errorMessage.value = '任务不存在'
        ElMessage.error('任务不存在')
      }
    }
  }, 5000) // 每5秒轮询一次
}

// 处理任务更新
function handleTaskUpdate(data) {
  console.log('收到任务更新:', data)
  console.log('当前任务ID:', taskId.value)
  console.log('消息任务ID:', data.task_id)
  console.log('消息AI任务ID:', data.ai_task_id)
  
  // 检查任务ID匹配（支持 task_id 或 ai_task_id）
  const receivedTaskId = data.task_id || data.ai_task_id
  if (receivedTaskId !== taskId.value) {
    console.log('任务ID不匹配，忽略此消息. Expected:', taskId.value, 'Received:', receivedTaskId)
    return
  }
  
  console.log('处理当前任务的更新')
  
  taskStatus.value = data.status
  
  if (data.progress !== undefined) {
    progress.value = data.progress
    console.log('更新进度:', progress.value)
  }
  
  if (data.status === 'completed' || data.status === TASK_STATUS.COMPLETED) {
    console.log('任务完成，准备跳转')
    if (pollInterval) clearInterval(pollInterval)
    generating.value = false
    progress.value = 100
    // 兼容多种字段名
    generatedCount.value = data.result?.total_generated || data.result?.count || data.total_generated || 0
    console.log('生成完成，题目数量:', generatedCount.value)
    ElMessage.success(`练习题生成成功！共生成 ${generatedCount.value} 道题目`)
    
    // 延迟2秒后跳转到练习题管理页面
    setTimeout(() => {
      console.log('跳转到练习题列表页面')
      router.push({
        name: 'ExerciseList',
        query: { poetry_id: form.value.poetry_id }
      })
    }, 2000)
  } else if (data.status === 'failed' || data.status === TASK_STATUS.FAILED) {
    console.log('任务失败:', data.error || data.message)
    if (pollInterval) clearInterval(pollInterval)
    generating.value = false
    errorMessage.value = data.error || data.message || '生成失败'
    ElMessage.error('练习题生成失败: ' + errorMessage.value)
  } else if (data.status === 'processing' || data.status === 'progress' || data.status === TASK_STATUS.PROGRESS) {
    console.log('任务处理中:', data.message)
  }
}

// 获取生成结果
async function fetchResults() {
  try {
    const response = await api.get(`/exercises`, {
      params: {
        poetry_id: form.value.poetry_id,
        limit: 50
      }
    })
    results.value = response.data.items || []
  } catch (error) {
    console.error('获取生成结果失败:', error)
  }
}

// 查看结果
function viewResults() {
  if (selectedPoetry.value) {
    router.push({ name: 'PoetryDetail', params: { id: selectedPoetry.value.id } })
  }
}

// 复制题目
async function copyExercise(exercise) {
  let content = `${QUESTION_TYPE_LABELS[exercise.question_type]}\n\n`
  content += `题目：${exercise.question_text}\n\n`
  
  if (exercise.question_type === 'choice' && exercise.options) {
    exercise.options.forEach((option, index) => {
      content += `${String.fromCharCode(65 + index)}. ${option}\n`
    })
    content += '\n'
  }
  
  content += `答案：${exercise.correct_answer}\n\n`
  
  if (exercise.explanation) {
    content += `解析：${exercise.explanation}`
  }
  
  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('题目已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 导出所有题目
function exportAllExercises() {
  let content = `${selectedPoetry.value?.title || '练习题'}\n`
  content += `作者：${selectedPoetry.value?.author || '未知'}\n\n`
  content += '=' .repeat(50) + '\n\n'
  
  results.value.forEach((exercise, index) => {
    content += `${index + 1}. ${QUESTION_TYPE_LABELS[exercise.question_type]}\n\n`
    content += `题目：${exercise.question_text}\n\n`
    
    if (exercise.question_type === 'choice' && exercise.options) {
      exercise.options.forEach((option, optIndex) => {
        content += `${String.fromCharCode(65 + optIndex)}. ${option}\n`
      })
      content += '\n'
    }
    
    content += `答案：${exercise.correct_answer}\n\n`
    
    if (exercise.explanation) {
      content += `解析：${exercise.explanation}\n\n`
    }
    
    content += '-'.repeat(50) + '\n\n'
  })
  
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${selectedPoetry.value?.title || '练习题'}_题库.txt`
  link.click()
  URL.revokeObjectURL(url)
}

// 删除题目
async function deleteExercise(exerciseId) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这道题目吗？此操作不可恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    try {
      await api.delete(`/exercises/${exerciseId}`)
      ElMessage.success('题目删除成功')
      results.value = results.value.filter(e => e.id !== exerciseId)
    } catch (error) {
      // 错误已在拦截器中处理
    }
  } catch {
    // 用户取消
  }
}

// 重置表单
function handleReset() {
  formRef.value?.resetFields()
  selectedPoetry.value = null
  generating.value = false
  taskId.value = null
  taskStatus.value = ''
  progress.value = 0
  errorMessage.value = ''
  generatedCount.value = 0
  results.value = []
}

// 返回
function handleBack() {
  router.back()
}

onMounted(async () => {
  console.log('ExerciseGenerate 组件已挂载')
  
  // 从URL参数中获取诗词ID
  const route = useRoute()
  if (route.query.poetry_id) {
    form.value.poetry_id = route.query.poetry_id
    // 获取诗词详情
    await handlePoetryChange(route.query.poetry_id)
  }
  
  fetchPoetryList()
  
  if (!wsClient.isConnected.value) {
    console.log('初始化WebSocket连接')
    wsClient.connect(authStore.user.id, authStore.token)
  } else {
    console.log('WebSocket已连接')
  }
})

onUnmounted(() => {
  // 清理轮询
  if (pollInterval) {
    clearInterval(pollInterval)
  }
  
  // 移除所有任务更新监听器
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
})
</script>

<style scoped>
.exercise-generate-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.form-card {
  margin-top: 20px;
}

.poetry-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.poetry-title {
  font-weight: 500;
}

.poetry-author {
  color: #999;
  font-size: 12px;
}

.question-type-config {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.type-item {
  display: flex;
  align-items: center;
}

.count-label {
  margin-left: 5px;
  color: #666;
}

.form-tip {
  margin-top: 8px;
  font-size: 12px;
  color: #999;
}

.poetry-preview {
  background-color: #f9f9f9;
}

.poetry-preview h3 {
  font-size: 20px;
  margin-bottom: 10px;
  text-align: center;
}

.poetry-preview .author {
  text-align: center;
  color: #666;
  margin-bottom: 15px;
}

.poetry-preview .content {
  white-space: pre-wrap;
  line-height: 2;
  text-align: center;
}

.progress-card,
.results-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.error-message,
.success-message {
  margin-top: 20px;
}

.exercise-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.exercise-item {
  border: 1px solid #e4e7ed;
}

.exercise-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.exercise-number {
  font-weight: 600;
  color: #333;
}

.exercise-question {
  font-size: 16px;
  line-height: 1.8;
  color: #333;
  margin-bottom: 15px;
}

.exercise-options {
  margin-bottom: 15px;
}

.option-item {
  padding: 8px 0;
  display: flex;
  gap: 10px;
}

.option-label {
  font-weight: 600;
  color: #666;
}

.exercise-answer,
.exercise-explanation {
  margin-bottom: 10px;
}

.answer-label,
.explanation-label {
  font-weight: 600;
  color: #333;
  margin-bottom: 5px;
}

.answer-content {
  color: #67c23a;
  font-weight: 500;
}

.explanation-content {
  color: #666;
  line-height: 1.6;
}

.exercise-actions {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

@media (max-width: 768px) {
  .exercise-generate-container {
    padding: 10px;
  }
  
  .type-item {
    flex-wrap: wrap;
  }
}
</style>
