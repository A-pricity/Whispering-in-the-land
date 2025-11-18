<template>
  <div class="material-generate-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">生成教学材料</span>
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

        <!-- 选择材料类型 -->
        <el-form-item label="材料类型" prop="material_types">
          <el-checkbox-group v-model="form.material_types">
            <el-checkbox
              v-for="(label, type) in MATERIAL_TYPE_LABELS"
              :key="type"
              :label="type"
            >
              {{ label }}
            </el-checkbox>
          </el-checkbox-group>
          <div class="form-tip">可以选择多个类型，系统将依次生成</div>
        </el-form-item>

        <!-- 自定义要求 -->
        <el-form-item label="自定义要求">
          <el-input
            v-model="form.custom_requirements"
            type="textarea"
            :rows="4"
            placeholder="请输入您的自定义要求，例如：重点分析诗词的意境营造、适合小学生理解的语言、包含具体的教学建议等..."
          />
          <div class="form-tip">可选项，如果不填写将使用默认的生成模板</div>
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
        <el-result icon="success" title="生成成功！">
          <template #extra>
            <el-button type="primary" @click="viewResults">查看结果</el-button>
            <el-button @click="handleReset">继续生成</el-button>
          </template>
        </el-result>
      </div>
    </el-card>

    <!-- 生成结果列表 -->
    <el-card v-if="results.length > 0" class="results-card">
      <template #header>
        <span>生成结果</span>
      </template>
      
      <el-collapse v-model="activeResults">
        <el-collapse-item
          v-for="result in results"
          :key="result.id"
          :name="result.id"
        >
          <template #title>
            <div class="result-title">
              <el-icon><Document /></el-icon>
              <span>{{ MATERIAL_TYPE_LABELS[result.material_type] }}</span>
              <el-tag size="small" type="success">已生成</el-tag>
            </div>
          </template>
          <div class="result-content">
            <MarkdownRenderer :content="result.content" />
            <div class="result-actions">
              <el-button size="small" @click="copyContent(result.content)">
                <el-icon><CopyDocument /></el-icon>
                复制
              </el-button>
              <el-button size="small" type="primary" @click="exportContent(result)">
                <el-icon><Download /></el-icon>
                导出
              </el-button>
              <el-button size="small" @click="editResult(result)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button size="small" @click="regenerateWithBase(result)">
                <el-icon><Refresh /></el-icon>
                优化
              </el-button>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { MagicStick, Document, CopyDocument, Download, Edit, Refresh } from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import { useAuthStore } from '@/stores/auth'
import { MATERIAL_TYPE_LABELS, TASK_STATUS, TASK_STATUS_LABELS } from '@/utils/constants'
import { wsClient } from '@/utils/websocket'
import api from '@/utils/api'
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const router = useRouter()
const { checkTextGenerationKey } = useApiKeyCheck()
const authStore = useAuthStore()
const formRef = ref(null)

const form = ref({
  poetry_id: '',
  material_types: [],
  custom_requirements: ''
})

const rules = {
  poetry_id: [
    { required: true, message: '请选择诗词', trigger: 'change' }
  ],
  material_types: [
    { type: 'array', required: true, message: '请至少选择一种材料类型', trigger: 'change' },
    { type: 'array', min: 1, message: '请至少选择一种材料类型', trigger: 'change' }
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
const results = ref([])
const activeResults = ref([])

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
    // 如果在列表中找不到，从服务器获取
    try {
      const response = await api.get(`/poetry/${poetryId}`)
      selectedPoetry.value = response.data
    } catch (error) {
      console.error('获取诗词详情失败:', error)
    }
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
    
    generating.value = true
    taskStatus.value = 'pending'
    progress.value = 0
    errorMessage.value = ''
    results.value = []
    
    try {
      const response = await api.post('/teaching-materials/batch', {
        poetry_id: form.value.poetry_id,
        material_types: form.value.material_types,
        custom_requirements: form.value.custom_requirements
      })
      
      taskId.value = response.data.task_id
      ElMessage.success('任务已提交，正在生成中...')
      
      // 连接WebSocket监听任务进度
      connectWebSocket()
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

// 处理任务更新
function handleTaskUpdate(data) {
  console.log('收到任务更新:', data)
  console.log('当前任务ID:', taskId.value)
  console.log('消息任务ID:', data.task_id)
  console.log('消息AI任务ID:', data.ai_task_id)
  console.log('消息类型:', data.type)
  console.log('消息状态:', data.status)
  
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
    console.log('Progress updated to:', data.progress)
  }
  
  if (data.message) {
    console.log('Task message:', data.message)
  }
  
  if (data.status === 'completed' || data.status === TASK_STATUS.COMPLETED) {
    console.log('Task completed, result:', data.result)
    generating.value = false
    progress.value = 100
    
    // 显示成功消息
    const successMsg = data.message || '教学材料生成成功！'
    ElMessage.success(successMsg)
    
    // 获取生成结果
    setTimeout(() => {
      fetchResults()
    }, 1000)
  } else if (data.status === 'failed' || data.status === TASK_STATUS.FAILED) {
    console.log('Task failed:', data.error || data.message)
    generating.value = false
    errorMessage.value = data.error || data.message || '生成失败'
    ElMessage.error('教学材料生成失败: ' + errorMessage.value)
  } else if (data.status === 'processing' || data.status === 'progress' || data.status === TASK_STATUS.PROGRESS) {
    // 更新进度信息
    if (data.message) {
      console.log('Processing:', data.message)
    }
  }
}

// 获取生成结果
async function fetchResults() {
  try {
    console.log('Fetching results for poetry_id:', form.value.poetry_id)
    
    const response = await api.get(`/teaching-materials`, {
      params: {
        poetry_id: form.value.poetry_id,
        limit: 20  // 增加限制以确保获取到所有新生成的材料
      }
    })
    
    console.log('Fetched results response:', response.data)
    
    // 后端返回的是数组
    const items = Array.isArray(response.data) ? response.data : []
    
    console.log('Total items fetched:', items.length)
    
    // 后端已经按诗词ID筛选并按创建时间倒序排列，直接使用
    results.value = items
    
    // 默认展开所有结果
    activeResults.value = results.value.map(r => r.id)
    
    console.log('Processed results count:', results.value.length)
    console.log('Results:', results.value)
    
    if (results.value.length === 0) {
      console.warn('No results found, retrying in 2 seconds...')
      // 如果没有结果，可能是数据库还没有完全提交，再试一次
      setTimeout(() => {
        fetchResults()
      }, 2000)
    }
  } catch (error) {
    console.error('获取生成结果失败:', error)
    console.error('Error details:', error.response?.data)
    ElMessage.error('获取生成结果失败')
  }
}

// 查看结果
function viewResults() {
  // 滚动到结果区域
  const resultsCard = document.querySelector('.results-card')
  if (resultsCard) {
    resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

// 复制内容
async function copyContent(content) {
  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('内容已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 导出内容
function exportContent(result) {
  const content = `${MATERIAL_TYPE_LABELS[result.material_type]}\n\n${result.content}`
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${selectedPoetry.value?.title || '教学材料'}_${MATERIAL_TYPE_LABELS[result.material_type]}.txt`
  link.click()
  URL.revokeObjectURL(url)
}

// 编辑结果
function editResult(result) {
  router.push({
    name: 'TeachingMaterialList',
    query: { material_id: result.id }
  })
}

// 基于已有内容优化
async function regenerateWithBase(result) {
  try {
    const { value: requirements } = await ElMessageBox.prompt(
      '请输入优化要求，系统将基于当前内容进行改进：',
      '内容优化',
      {
        confirmButtonText: '开始优化',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputPlaceholder: '例如：语言更加生动、增加具体例子、适合低年级学生等...'
      }
    )
    
    if (!requirements) {
      ElMessage.warning('请输入优化要求')
      return
    }
    
    generating.value = true
    taskStatus.value = 'pending'
    progress.value = 0
    
    const response = await api.post('/teaching-materials/optimize', {
      material_id: result.id,
      optimization_requirements: requirements
    })
    
    taskId.value = response.data.task_id
    ElMessage.success('优化任务已提交，正在处理中...')
    
    // 连接WebSocket监听任务进度
    connectWebSocket()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('优化失败:', error)
      ElMessage.error('优化失败')
    }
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
  results.value = []
  activeResults.value = []
}

// 返回
function handleBack() {
  router.back()
}

onMounted(() => {
  fetchPoetryList()
  
  // 连接 WebSocket 并设置监听器
  console.log('页面加载，初始化 WebSocket')
  if (!wsClient.isConnected.value) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  // 设置监听器（即使没有任务也设置，以便接收消息）
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
  
  wsClient.on('task_progress', handleTaskUpdate)
  wsClient.on('task_completed', handleTaskUpdate)
  wsClient.on('task_failed', handleTaskUpdate)
  wsClient.on('task_started', handleTaskUpdate)
  wsClient.on('task_update', handleTaskUpdate)
  
  console.log('WebSocket 监听器已在 onMounted 中设置')
})

onUnmounted(() => {
  // 移除所有任务更新监听器
  wsClient.off('task_progress', handleTaskUpdate)
  wsClient.off('task_completed', handleTaskUpdate)
  wsClient.off('task_failed', handleTaskUpdate)
  wsClient.off('task_started', handleTaskUpdate)
  wsClient.off('task_update', handleTaskUpdate)
})
</script>

<style scoped>
.material-generate-container {
  padding: 16px 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.form-card {
  margin-top: 16px;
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
  margin-top: 16px;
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

.result-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.result-content {
  padding: 15px;
}



.result-actions {
  display: flex;
  gap: 10px;
}

@media (max-width: 768px) {
  .material-generate-container {
    padding: 10px;
  }
}
</style>
