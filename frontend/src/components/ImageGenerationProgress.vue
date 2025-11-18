<template>
  <div class="image-generation-progress">
    <el-card v-if="visible" class="progress-card" shadow="hover">
      <template #header>
        <div class="progress-header">
          <h4 class="progress-title">
            <el-icon class="rotating" v-if="isGenerating"><Loading /></el-icon>
            <el-icon v-else-if="isCompleted"><CircleCheck /></el-icon>
            <el-icon v-else-if="isFailed"><CircleClose /></el-icon>
            <el-icon v-else><Clock /></el-icon>
            {{ getStatusText() }}
          </h4>
          <el-button 
            v-if="!isGenerating" 
            type="text" 
            size="small" 
            @click="handleClose"
          >
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </template>

      <!-- 整体进度条 -->
      <div class="overall-progress">
        <el-progress
          :percentage="overallProgress"
          :status="progressStatus"
          :stroke-width="8"
          :show-text="false"
        />
        <div class="progress-text">
          <span class="progress-percentage">{{ overallProgress }}%</span>
          <span class="progress-description">{{ currentStepDescription }}</span>
        </div>
      </div>

      <!-- 分步骤进度展示 -->
      <div class="steps-progress">
        <el-steps 
          :active="currentStepIndex" 
          :process-status="stepProcessStatus"
          :finish-status="stepFinishStatus"
          direction="vertical"
          size="small"
        >
          <el-step
            v-for="(step, index) in steps"
            :key="index"
            :title="step.title"
            :description="step.description"
            :status="getStepStatus(index)"
          >
            <template #icon>
              <el-icon v-if="getStepStatus(index) === 'process'">
                <Loading class="rotating" />
              </el-icon>
              <el-icon v-else-if="getStepStatus(index) === 'finish'">
                <CircleCheck />
              </el-icon>
              <el-icon v-else-if="getStepStatus(index) === 'error'">
                <CircleClose />
              </el-icon>
              <span v-else class="step-number">{{ index + 1 }}</span>
            </template>
          </el-step>
        </el-steps>
      </div>

      <!-- 错误信息显示 -->
      <div v-if="error" class="error-section">
        <el-alert
          :title="error.title || '生成失败'"
          :description="error.message"
          type="error"
          :closable="false"
          show-icon
        />
        <div class="error-actions">
          <el-button type="primary" @click="handleRetry">
            <el-icon><Refresh /></el-icon>
            重试
          </el-button>
          <el-button @click="handleClose">关闭</el-button>
        </div>
      </div>

      <!-- 成功结果展示 -->
      <div v-if="isCompleted && result" class="result-section">
        <div class="result-preview">
          <img 
            :src="result.image_url" 
            :alt="result.title || '生成的意境图像'"
            class="result-image"
            @load="onImageLoad"
            @error="onImageError"
          />
          <div class="result-info">
            <h5>生成完成</h5>
            <p class="result-description">{{ result.description || '图像已成功生成' }}</p>
            <div class="result-meta">
              <el-tag size="small">{{ result.style_label }}</el-tag>
              <el-tag size="small" type="info">{{ result.size }}</el-tag>
              <span class="generation-time">耗时 {{ formatDuration(result.generation_time) }}</span>
            </div>
          </div>
        </div>
        <div class="result-actions">
          <el-button type="primary" @click="handleViewResult">
            <el-icon><View /></el-icon>
            查看详情
          </el-button>
          <el-button @click="handleDownload">
            <el-icon><Download /></el-icon>
            下载图像
          </el-button>
          <el-button @click="handleGenerateAnother">
            <el-icon><Plus /></el-icon>
            再生成一张
          </el-button>
        </div>
      </div>

      <!-- 取消按钮 -->
      <div v-if="isGenerating" class="cancel-section">
        <el-button type="danger" plain @click="handleCancel">
          <el-icon><Close /></el-icon>
          取消生成
        </el-button>
      </div>
    </el-card>

    <!-- 浮动通知 -->
    <div v-if="showFloatingNotification" class="floating-notification">
      <el-card class="notification-card" shadow="always">
        <div class="notification-content">
          <el-icon class="notification-icon">
            <Loading v-if="isGenerating" class="rotating" />
            <CircleCheck v-else-if="isCompleted" />
            <CircleClose v-else-if="isFailed" />
          </el-icon>
          <div class="notification-text">
            <div class="notification-title">{{ getNotificationTitle() }}</div>
            <div class="notification-progress">{{ overallProgress }}%</div>
          </div>
        </div>
        <el-button 
          type="text" 
          size="small" 
          @click="showFloatingNotification = false"
        >
          <el-icon><Close /></el-icon>
        </el-button>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Loading,
  CircleCheck,
  CircleClose,
  Clock,
  Close,
  Refresh,
  View,
  Download,
  Plus
} from '@element-plus/icons-vue'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  taskId: {
    type: String,
    default: ''
  },
  status: {
    type: String,
    default: 'pending' // pending, progress, completed, failed
  },
  progress: {
    type: Number,
    default: 0
  },
  currentStep: {
    type: String,
    default: ''
  },
  error: {
    type: Object,
    default: null
  },
  result: {
    type: Object,
    default: null
  },
  showFloating: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'close',
  'retry', 
  'cancel',
  'view-result',
  'download',
  'generate-another'
])

// 浮动通知显示状态
const showFloatingNotification = ref(props.showFloating)

// 生成步骤定义
const steps = ref([
  {
    title: '准备生成',
    description: '验证参数并创建任务'
  },
  {
    title: '分析诗词',
    description: '提取意象、情感和艺术特征'
  },
  {
    title: '构建提示词',
    description: '生成AI图像提示词'
  },
  {
    title: '调用AI服务',
    description: '发送请求到图像生成服务'
  },
  {
    title: '处理结果',
    description: '保存图像并更新数据库'
  }
])

// 计算属性
const isGenerating = computed(() => props.status === 'progress')
const isCompleted = computed(() => props.status === 'completed')
const isFailed = computed(() => props.status === 'failed')
const isPending = computed(() => props.status === 'pending')

const overallProgress = computed(() => {
  if (isFailed.value) return 100
  if (isCompleted.value) return 100
  return Math.max(0, Math.min(100, props.progress))
})

const progressStatus = computed(() => {
  if (isFailed.value) return 'exception'
  if (isCompleted.value) return 'success'
  return undefined
})

const stepProcessStatus = computed(() => {
  if (isFailed.value) return 'error'
  return 'process'
})

const stepFinishStatus = computed(() => {
  if (isFailed.value) return 'error'
  return 'finish'
})

const currentStepIndex = computed(() => {
  if (isFailed.value || isCompleted.value) return steps.value.length
  
  // 根据进度计算当前步骤
  const progressPerStep = 100 / steps.value.length
  return Math.floor(overallProgress.value / progressPerStep)
})

const currentStepDescription = computed(() => {
  if (isFailed.value) return '生成失败'
  if (isCompleted.value) return '生成完成'
  if (isPending.value) return '等待开始'
  
  const stepIndex = Math.min(currentStepIndex.value, steps.value.length - 1)
  return steps.value[stepIndex]?.description || '处理中...'
})

// 获取状态文本
function getStatusText() {
  switch (props.status) {
    case 'pending':
      return '等待生成'
    case 'progress':
      return '正在生成'
    case 'completed':
      return '生成完成'
    case 'failed':
      return '生成失败'
    default:
      return '未知状态'
  }
}

// 获取步骤状态
function getStepStatus(index) {
  if (isFailed.value) {
    return index <= currentStepIndex.value ? 'error' : 'wait'
  }
  
  if (index < currentStepIndex.value) {
    return 'finish'
  } else if (index === currentStepIndex.value && isGenerating.value) {
    return 'process'
  } else if (index < steps.value.length && isCompleted.value) {
    return 'finish'
  }
  
  return 'wait'
}

// 获取通知标题
function getNotificationTitle() {
  switch (props.status) {
    case 'progress':
      return '正在生成图像'
    case 'completed':
      return '图像生成完成'
    case 'failed':
      return '图像生成失败'
    default:
      return '图像生成'
  }
}

// 格式化持续时间
function formatDuration(seconds) {
  if (!seconds) return '未知'
  if (seconds < 60) return `${Math.round(seconds)}秒`
  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = Math.round(seconds % 60)
  return `${minutes}分${remainingSeconds}秒`
}

// 事件处理
function handleClose() {
  emit('close')
}

function handleRetry() {
  emit('retry')
}

function handleCancel() {
  emit('cancel')
}

function handleViewResult() {
  emit('view-result', props.result)
}

function handleDownload() {
  if (props.result?.image_url) {
    // 创建下载链接
    const link = document.createElement('a')
    link.href = props.result.image_url
    link.download = `poetry-image-${Date.now()}.jpg`
    link.target = '_blank'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    
    ElMessage.success('开始下载图像')
  }
  emit('download', props.result)
}

function handleGenerateAnother() {
  emit('generate-another')
}

function onImageLoad() {
  console.log('Result image loaded successfully')
}

function onImageError() {
  console.error('Failed to load result image')
  ElMessage.error('图像加载失败')
}

// 监听浮动通知状态
watch(() => props.showFloating, (newValue) => {
  showFloatingNotification.value = newValue
})

// 监听状态变化，自动显示通知
watch(() => props.status, (newStatus, oldStatus) => {
  if (newStatus === 'completed' && oldStatus === 'progress') {
    ElMessage.success('图像生成完成！')
  } else if (newStatus === 'failed' && oldStatus === 'progress') {
    ElMessage.error('图像生成失败')
  }
})
</script>

<style scoped>
.image-generation-progress {
  position: relative;
}

.progress-card {
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 20px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.progress-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.rotating {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.overall-progress {
  margin-bottom: 24px;
}

.progress-text {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}

.progress-percentage {
  font-weight: 600;
  color: #409eff;
  font-size: 14px;
}

.progress-description {
  color: #606266;
  font-size: 14px;
}

.steps-progress {
  margin-bottom: 20px;
}

.step-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #e4e7ed;
  color: #909399;
  font-size: 12px;
  font-weight: 600;
}

.error-section {
  margin-top: 16px;
}

.error-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 16px;
}

.result-section {
  margin-top: 16px;
}

.result-preview {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
}

.result-image {
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 8px;
  border: 2px solid #e4e7ed;
}

.result-info {
  flex: 1;
}

.result-info h5 {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.result-description {
  margin: 0 0 12px 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
}

.result-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.generation-time {
  color: #909399;
  font-size: 12px;
}

.result-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
}

.cancel-section {
  margin-top: 16px;
  text-align: center;
}

/* 浮动通知样式 */
.floating-notification {
  position: fixed;
  top: 80px;
  right: 20px;
  z-index: 2000;
  animation: slideInRight 0.3s ease-out;
}

@keyframes slideInRight {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.notification-card {
  min-width: 280px;
  border-radius: 8px;
}

.notification-content {
  display: flex;
  align-items: center;
  gap: 12px;
}

.notification-icon {
  font-size: 20px;
  color: #409eff;
}

.notification-text {
  flex: 1;
}

.notification-title {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.notification-progress {
  color: #606266;
  font-size: 12px;
  margin-top: 2px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .result-preview {
    flex-direction: column;
    text-align: center;
  }

  .result-image {
    width: 100%;
    height: 200px;
    align-self: center;
  }

  .result-actions {
    flex-direction: column;
  }

  .result-actions .el-button {
    width: 100%;
  }

  .error-actions {
    flex-direction: column;
  }

  .error-actions .el-button {
    width: 100%;
  }

  .floating-notification {
    right: 10px;
    left: 10px;
  }

  .notification-card {
    min-width: auto;
  }
}

/* Element Plus 组件样式覆盖 */
:deep(.el-steps--vertical .el-step__main) {
  padding-left: 10px;
}

:deep(.el-step__title) {
  font-size: 14px;
  font-weight: 500;
}

:deep(.el-step__description) {
  font-size: 12px;
  color: #909399;
}

:deep(.el-progress-bar__outer) {
  border-radius: 4px;
}

:deep(.el-progress-bar__inner) {
  border-radius: 4px;
}
</style>