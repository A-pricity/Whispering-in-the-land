<template>
  <div class="course-design-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">生成课程设计</span>
      </template>
      <template #extra>
        <el-button type="primary" @click="goToManagement">
          <el-icon><FolderOpened /></el-icon>
          前往管理
        </el-button>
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
        <!-- 课程主题 -->
        <el-form-item label="课程主题" prop="theme">
          <el-input
            v-model="form.theme"
            placeholder="例如：唐诗鉴赏、宋词意境分析"
            maxlength="100"
            show-word-limit
          />
        </el-form-item>

        <!-- 年级选择 -->
        <el-form-item label="适用年级" prop="grade_level">
          <el-select v-model="form.grade_level" placeholder="请选择年级" style="width: 100%">
            <el-option
              v-for="(label, value) in GRADE_LEVEL_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <!-- 课时数 -->
        <el-form-item label="课时数">
          <el-input-number
            v-model="form.class_hours"
            :min="1"
            :max="20"
          />
          <span class="form-tip">建议1-4课时</span>
        </el-form-item>

        <!-- 教学目标 -->
        <el-form-item label="教学目标">
          <el-input
            v-model="form.objectives"
            type="textarea"
            :rows="4"
            placeholder="请输入教学目标，例如：掌握唐诗的基本特点、理解诗歌意境..."
            maxlength="500"
            show-word-limit
          />
        </el-form-item>

        <!-- 重点难点 -->
        <el-form-item label="重点难点">
          <el-input
            v-model="form.key_points"
            type="textarea"
            :rows="3"
            placeholder="请输入教学重点和难点"
            maxlength="300"
            show-word-limit
          />
        </el-form-item>

        <!-- 自定义要求 -->
        <el-form-item label="自定义要求">
          <el-input
            v-model="form.custom_requirements"
            type="textarea"
            :rows="4"
            placeholder="请输入其他特殊要求，例如：需要包含互动环节、使用多媒体教学..."
            maxlength="500"
            show-word-limit
          />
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
        <el-result icon="success" title="课程设计生成成功！">
          <template #sub-title>
            <p>课程设计已生成完成，点击下方按钮查看详情</p>
            <p v-if="lastGeneratedId" class="generated-info">
              课程设计ID: {{ lastGeneratedId }}
            </p>
          </template>
          <template #extra>
            <el-button type="primary" size="large" @click="viewCourseDesignDetail">
              <el-icon><View /></el-icon>
              查看课程设计
            </el-button>
            <el-button @click="handleReset">继续生成</el-button>
          </template>
        </el-result>
      </div>
      
      <div v-if="generating && progress === 0" class="loading-tip">
        <el-alert type="info" :closable="false">
          <template #title>
            正在连接AI服务，请稍候...
          </template>
        </el-alert>
      </div>
    </el-card>

    <!-- 历史记录 - 只显示最近5条 -->
    <el-card v-if="historyList.length > 0" class="history-card">
      <template #header>
        <div class="card-header">
          <span>最近生成记录</span>
          <el-button size="small" type="primary" @click="goToManagement">
            查看全部
          </el-button>
        </div>
      </template>
      
      <el-table :data="historyList" stripe>
        <el-table-column prop="theme" label="课程主题" min-width="200" />
        <el-table-column prop="grade_level" label="年级" width="100">
          <template #default="{ row }">
            {{ GRADE_LEVEL_LABELS[row.grade_level] }}
          </template>
        </el-table-column>
        <el-table-column prop="class_hours" label="课时" width="80" />
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="viewCourseDesignDetailById(row.id)">
              查看结果
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { MagicStick, View, FolderOpened } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { GRADE_LEVEL_LABELS, TASK_STATUS_LABELS } from '@/utils/constants'
import { wsClient } from '@/utils/websocket'
import api from '@/utils/api'
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const router = useRouter()
const route = useRoute()
const { checkTextGenerationKey } = useApiKeyCheck()
const authStore = useAuthStore()
const formRef = ref(null)

const form = ref({
  theme: '',
  grade_level: '',
  class_hours: 2,
  objectives: '',
  key_points: '',
  custom_requirements: ''
})

const rules = {
  theme: [
    { required: true, message: '请输入课程主题', trigger: 'blur' }
  ],
  grade_level: [
    { required: true, message: '请选择适用年级', trigger: 'change' }
  ]
}

const generating = ref(false)
const taskId = ref(null)
const taskStatus = ref('')
const progress = ref(0)
const errorMessage = ref('')
const lastGeneratedId = ref(null)
const historyList = ref([])
const historyPageSize = ref(5) // 只显示最近5条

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
    
    try {
      const response = await api.post('/course-designs', form.value)
      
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
  
  if (data.status === 'completed') {
    console.log('任务完成')
    generating.value = false
    progress.value = 100
    console.log('生成完成，课程设计ID:', data.result?.course_design_id)
    
    // 保存生成的ID
    if (data.result?.course_design_id) {
      lastGeneratedId.value = data.result.course_design_id
      console.log('已保存课程设计ID:', lastGeneratedId.value)
    }
    
    ElMessage.success('课程设计生成成功！请点击"查看课程设计"按钮查看详情')
    
    // 刷新历史记录
    fetchHistory()
    
    // 自动滚动到结果区域
    setTimeout(() => {
      const progressCard = document.querySelector('.progress-card')
      if (progressCard) {
        progressCard.scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    }, 500)
  } else if (data.status === 'failed') {
    console.log('任务失败:', data.error || data.message)
    generating.value = false
    errorMessage.value = data.error || data.message || '生成失败'
    ElMessage.error('课程设计生成失败: ' + errorMessage.value)
  } else if (data.status === 'processing' || data.status === 'progress') {
    console.log('任务处理中:', data.message)
  }
}

// 查看课程设计详情（跳转到详情页面）
function viewCourseDesignDetail() {
  console.log('跳转到课程设计详情页面，ID:', lastGeneratedId.value)
  
  if (lastGeneratedId.value) {
    router.push({
      name: 'CourseDesignDetail',
      params: { id: lastGeneratedId.value }
    })
  } else {
    ElMessage.warning('未找到生成的课程设计ID，请从历史记录中查看')
    // 尝试跳转到最新的一条记录
    if (historyList.value.length > 0) {
      router.push({
        name: 'CourseDesignDetail',
        params: { id: historyList.value[0].id }
      })
    }
  }
}

// 通过ID查看课程设计详情
function viewCourseDesignDetailById(id) {
  console.log('跳转到课程设计详情页面，ID:', id)
  router.push({
    name: 'CourseDesignDetail',
    params: { id }
  })
}

// 前往管理页面
function goToManagement() {
  router.push({ name: 'CourseDesignList' })
}

// 获取历史记录（只获取最近5条）
async function fetchHistory() {
  try {
    const response = await api.get('/course-designs', {
      params: {
        page: 1,
        limit: historyPageSize.value
      }
    })
    historyList.value = response.data.items || []
  } catch (error) {
    console.error('获取历史记录失败:', error)
  }
}

// 重置表单
function handleReset() {
  formRef.value?.resetFields()
  generating.value = false
  taskId.value = null
  taskStatus.value = ''
  progress.value = 0
  errorMessage.value = ''
}

// 返回
function handleBack() {
  router.back()
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(async () => {
  console.log('CourseDesignGenerate 组件已挂载')
  
  // 获取历史记录（只显示最近5条）
  await fetchHistory()
  
  // 初始化 WebSocket
  if (!wsClient.isConnected.value) {
    console.log('初始化WebSocket连接')
    wsClient.connect(authStore.user.id, authStore.token)
  } else {
    console.log('WebSocket已连接')
  }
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
.course-design-container {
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

.form-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #999;
}

.progress-card,
.history-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.error-message,
.success-message {
  margin-top: 20px;
}

.generated-info {
  margin-top: 10px;
  font-size: 12px;
  color: #999;
  font-family: monospace;
}

.loading-tip {
  margin-top: 20px;
}



@media (max-width: 768px) {
  .course-design-container {
    padding: 10px;
  }
  
  .header-actions {
    flex-direction: column;
  }
}
</style>
