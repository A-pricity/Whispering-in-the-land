<template>
  <div class="poetry-image-generation">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">诗词意境图像生成</span>
      </template>
      <template #extra>
        <el-button 
          v-if="hasActiveTasks" 
          type="info" 
          @click="showTaskManager = true"
        >
          <el-icon><List /></el-icon>
          任务管理 ({{ activeTasks.length }})
        </el-button>
      </template>
    </el-page-header>

    <div class="generation-container">
      <el-row :gutter="24">
        <!-- 左侧：参数配置面板 -->
        <el-col :xs="24" :lg="12">
          <el-card v-if="!poetry" v-loading="true" style="min-height: 400px;">
            <el-skeleton :rows="8" animated />
          </el-card>
          <ImageGenerationPanel
            v-else
            :poetry="poetry"
            :generating="currentTask?.status === 'progress'"
            @generate="handleGenerate"
            @reset="handleReset"
          />
        </el-col>

        <!-- 右侧：进度显示和结果 -->
        <el-col :xs="24" :lg="12">
          <!-- 当前任务进度 -->
          <ImageGenerationProgress
            v-if="currentTask"
            :visible="true"
            :task-id="currentTask.id"
            :status="currentTask.status"
            :progress="currentTask.progress"
            :current-step="currentTask.current_step"
            :error="currentTask.error"
            :result="currentTask.result"
            @close="handleCloseProgress"
            @retry="handleRetry"
            @cancel="handleCancel"
            @view-result="handleViewResult"
            @download="handleDownload"
            @generate-another="handleGenerateAnother"
          />

          <!-- 历史生成结果 -->
          <el-card v-if="!currentTask && recentImages.length > 0" class="recent-images-card">
            <template #header>
              <div class="card-header">
                <h4>最近生成的图像</h4>
                <el-button type="text" @click="goToImageGallery">
                  查看全部
                  <el-icon><ArrowRight /></el-icon>
                </el-button>
              </div>
            </template>
            <div class="recent-images-grid">
              <div
                v-for="image in recentImages.slice(0, 6)"
                :key="image.id"
                class="image-item"
                @click="handleViewImage(image)"
              >
                <img :src="image.image_url" :alt="image.title" />
                <div class="image-overlay">
                  <div class="image-info">
                    <div class="image-title">{{ image.title }}</div>
                    <div class="image-meta">
                      <el-tag size="small">{{ image.style_label }}</el-tag>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 空状态 -->
          <el-card v-if="!currentTask && recentImages.length === 0" class="empty-state-card">
            <el-empty description="还没有生成过图像">
              <template #image>
                <el-icon size="60"><Picture /></el-icon>
              </template>
              <p class="empty-description">
                选择左侧的参数配置，开始为《{{ poetry?.title }}》生成意境图像
              </p>
            </el-empty>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 任务管理对话框 -->
    <el-dialog
      v-model="showTaskManager"
      title="图像生成任务管理"
      width="80%"
      top="5vh"
    >
      <div class="task-manager">
        <!-- 活跃任务 -->
        <div v-if="activeTasks.length > 0" class="task-section">
          <h4>正在进行的任务</h4>
          <div class="task-list">
            <div
              v-for="task in activeTasks"
              :key="task.id"
              class="task-item active-task"
            >
              <div class="task-info">
                <div class="task-title">{{ task.poetry_title }}</div>
                <div class="task-meta">
                  <el-tag :type="getTaskStatusType(task.status)">
                    {{ getTaskStatusLabel(task.status) }}
                  </el-tag>
                  <span class="task-time">{{ formatTime(task.created_at) }}</span>
                </div>
                <div v-if="task.status === 'progress'" class="task-progress">
                  <el-progress :percentage="task.progress" :show-text="false" />
                  <span class="progress-text">{{ task.step_description }}</span>
                </div>
              </div>
              <div class="task-actions">
                <el-button
                  v-if="task.status === 'progress'"
                  type="danger"
                  size="small"
                  @click="handleCancelTask(task.id)"
                >
                  取消
                </el-button>
                <el-button
                  v-if="task.status === 'failed'"
                  type="primary"
                  size="small"
                  @click="handleRetryTask(task.id)"
                >
                  重试
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- 历史任务 -->
        <div v-if="taskHistory.length > 0" class="task-section">
          <h4>历史任务</h4>
          <div class="task-list">
            <div
              v-for="task in taskHistory.slice(0, 10)"
              :key="task.id"
              class="task-item history-task"
            >
              <div class="task-info">
                <div class="task-title">{{ task.poetry_title }}</div>
                <div class="task-meta">
                  <el-tag :type="getTaskStatusType(task.status)">
                    {{ getTaskStatusLabel(task.status) }}
                  </el-tag>
                  <span class="task-time">{{ formatTime(task.completed_at || task.failed_at) }}</span>
                </div>
              </div>
              <div class="task-actions">
                <el-button
                  v-if="task.status === 'completed'"
                  type="primary"
                  size="small"
                  @click="handleViewTaskResult(task)"
                >
                  查看
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- 统计信息 -->
        <div class="task-stats">
          <el-descriptions :column="4" border>
            <el-descriptions-item label="总任务数">
              {{ taskStats.total }}
            </el-descriptions-item>
            <el-descriptions-item label="已完成">
              {{ taskStats.completed }}
            </el-descriptions-item>
            <el-descriptions-item label="失败">
              {{ taskStats.failed }}
            </el-descriptions-item>
            <el-descriptions-item label="成功率">
              {{ taskStats.success_rate }}%
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showTaskManager = false">关闭</el-button>
          <el-button type="danger" @click="handleClearHistory">清空历史</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 图像预览对话框 -->
    <el-dialog
      v-model="imagePreviewDialog.visible"
      title="图像详情"
      width="80%"
      top="5vh"
    >
      <div v-if="imagePreviewDialog.image" class="image-preview">
        <div class="preview-image">
          <img :src="imagePreviewDialog.image.image_url" :alt="imagePreviewDialog.image.title" />
        </div>
        <div class="preview-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="标题">
              {{ imagePreviewDialog.image.title }}
            </el-descriptions-item>
            <el-descriptions-item label="风格">
              {{ imagePreviewDialog.image.style_label }}
            </el-descriptions-item>
            <el-descriptions-item label="尺寸">
              {{ imagePreviewDialog.image.size }}
            </el-descriptions-item>
            <el-descriptions-item label="生成时间">
              {{ imagePreviewDialog.image.generation_time ? `${imagePreviewDialog.image.generation_time.toFixed(2)}秒` : '未知' }}
            </el-descriptions-item>
            <el-descriptions-item label="提示词" :span="2">
              <div class="prompt-text">{{ imagePreviewDialog.image.prompt }}</div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="imagePreviewDialog.visible = false">关闭</el-button>
          <el-button type="primary" @click="handleDownloadImage(imagePreviewDialog.image)">
            <el-icon><Download /></el-icon>
            下载图像
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- WebSocket 连接状态提示 -->
    <div v-if="connectionError" class="connection-error">
      <el-alert
        title="连接异常"
        :description="`WebSocket连接异常: ${connectionError}`"
        type="warning"
        :closable="false"
        show-icon
      >
        <template #default>
          <el-button type="primary" size="small" @click="handleReconnect">
            重新连接
          </el-button>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  List,
  ArrowRight,
  Picture,
  Download
} from '@element-plus/icons-vue'
import ImageGenerationPanel from '@/components/ImageGenerationPanel.vue'
import ImageGenerationProgress from '@/components/ImageGenerationProgress.vue'
import { useImageGeneration } from '@/composables/useImageGeneration'
import { TASK_STATUS_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()

// 图像生成相关状态
const {
  isConnected,
  activeTasks,
  taskHistory,
  connectionError,
  hasActiveTasks,
  taskStats,
  startImageGeneration,
  cancelImageGeneration,
  retryImageGeneration,
  clearHistory,
  reconnect,
  onTaskProgress,
  onTaskCompleted,
  onTaskFailed,
  onTaskView,
  offTaskEvents
} = useImageGeneration()

// 组件状态
const poetry = ref(null)
const currentTask = ref(null)
const recentImages = ref([])
const showTaskManager = ref(false)

// 获取诗词详情
async function fetchPoetryDetail() {
  try {
    const poetryId = route.params.id
    const response = await api.get(`/poetry/${poetryId}`)
    poetry.value = response.data
  } catch (error) {
    ElMessage.error('获取诗词详情失败')
    handleBack()
  }
}

// 获取最近生成的图像
async function fetchRecentImages() {
  if (!poetry.value) {
    console.warn('fetchRecentImages: poetry.value is null')
    return
  }
  
  try {
    console.log('fetchRecentImages: 开始加载图像，poetry_id:', poetry.value.id)
    const response = await api.get('/poetry-images', {
      params: {
        poetry_id: poetry.value.id,
        page: 1,
        page_size: 6,
        include_public: true  // 包含公开图像
      }
    })
    recentImages.value = response.data.images || []
    console.log('fetchRecentImages: 加载完成，图像数量:', recentImages.value.length)
  } catch (error) {
    console.error('获取最近图像失败:', error)
  }
}

// 处理生成请求
async function handleGenerate(params) {
  if (!poetry.value) {
    ElMessage.error('诗词信息不存在')
    return
  }

  const generateParams = {
    ...params,
    poetry_title: poetry.value.title
  }

  const result = await startImageGeneration(generateParams)
  
  if (result.success) {
    currentTask.value = result.task
    
    // 注册任务事件监听
    onTaskProgress(result.task_id, (task) => {
      currentTask.value = { ...task }
    })
    
    onTaskCompleted(result.task_id, (task) => {
      currentTask.value = { ...task }
      // 刷新最近图像列表
      fetchRecentImages()
    })
    
    onTaskFailed(result.task_id, (task) => {
      currentTask.value = { ...task }
    })
    
    onTaskView(result.task_id, (result) => {
      handleViewResult(result)
    })
    
    ElMessage.success('图像生成任务已创建')
  }
}

// 处理重置
function handleReset() {
  if (currentTask.value) {
    offTaskEvents(currentTask.value.id)
  }
  currentTask.value = null
}

// 处理关闭进度
function handleCloseProgress() {
  if (currentTask.value) {
    offTaskEvents(currentTask.value.id)
  }
  currentTask.value = null
}

// 处理重试
async function handleRetry() {
  if (currentTask.value) {
    await retryImageGeneration(currentTask.value.id)
  }
}

// 处理取消
async function handleCancel() {
  if (currentTask.value) {
    const confirmed = await ElMessageBox.confirm(
      '确定要取消当前的图像生成任务吗？',
      '确认取消',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    ).catch(() => false)
    
    if (confirmed) {
      await cancelImageGeneration(currentTask.value.id)
      handleCloseProgress()
    }
  }
}

// 图像预览对话框状态
const imagePreviewDialog = ref({
  visible: false,
  image: null
})

// 处理查看结果
function handleViewResult(result) {
  if (result?.image_url) {
    // 使用对话框显示图像
    imagePreviewDialog.value = {
      visible: true,
      image: result
    }
  } else if (result?.image_id) {
    // 如果只有ID，先加载图像信息
    loadAndShowImage(result.image_id)
  }
}

// 加载并显示图像
async function loadAndShowImage(imageId) {
  try {
    const response = await api.get(`/poetry-images/${imageId}`)
    const imageData = response.data
    
    imagePreviewDialog.value = {
      visible: true,
      image: {
        image_id: imageData.id,
        image_url: imageData.image_url,
        title: imageData.poetry?.title || '诗词意境图',
        style_label: imageData.style,
        size: imageData.size,
        generation_time: imageData.generation_time,
        prompt: imageData.prompt
      }
    }
  } catch (error) {
    console.error('加载图像详情失败:', error)
    ElMessage.error('加载图像详情失败')
  }
}

// 处理下载
function handleDownload(result) {
  if (result?.image_url) {
    handleDownloadImage(result)
  }
}

// 下载图像
function handleDownloadImage(image) {
  if (!image?.image_url) {
    ElMessage.warning('图像URL不存在')
    return
  }
  
  // 创建一个临时链接并触发下载
  const link = document.createElement('a')
  link.href = image.image_url
  link.download = `${image.title || '诗词意境图'}_${Date.now()}.png`
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  
  ElMessage.success('开始下载图像')
}

// 处理再生成一张
function handleGenerateAnother() {
  handleCloseProgress()
}

// 处理查看图像
function handleViewImage(image) {
  // 使用预览对话框显示图像
  imagePreviewDialog.value = {
    visible: true,
    image: {
      image_id: image.id,
      image_url: image.image_url,
      title: image.poetry?.title || image.title || '诗词意境图',
      style_label: image.style,
      size: image.size,
      generation_time: image.generation_time,
      prompt: image.prompt
    }
  }
}

// 跳转到图像画廊
function goToImageGallery() {
  router.push({
    name: 'ImageGallery',
    query: { poetry_id: poetry.value?.id }
  })
}

// 任务管理相关方法
function getTaskStatusType(status) {
  const types = {
    pending: 'info',
    progress: 'warning',
    completed: 'success',
    failed: 'danger',
    cancelled: 'info'
  }
  return types[status] || 'info'
}

function getTaskStatusLabel(status) {
  return TASK_STATUS_LABELS[status] || status
}

function formatTime(timeString) {
  if (!timeString) return ''
  const date = new Date(timeString)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

async function handleCancelTask(taskId) {
  await cancelImageGeneration(taskId)
}

async function handleRetryTask(taskId) {
  await retryImageGeneration(taskId)
}

async function handleViewTaskResult(task) {
  // 如果有result对象，直接使用
  if (task.result?.image_id) {
    handleViewResult(task.result)
    return
  }
  
  // 否则，从result_image_id加载图像信息
  if (task.result_image_id) {
    try {
      const response = await api.get(`/poetry-images/${task.result_image_id}`)
      const imageData = response.data
      
      handleViewResult({
        image_id: imageData.id,
        image_url: imageData.image_url,
        title: imageData.poetry?.title || '诗词意境图',
        style_label: imageData.style,
        size: imageData.size,
        generation_time: imageData.generation_time,
        prompt: imageData.prompt
      })
    } catch (error) {
      console.error('加载图像详情失败:', error)
      ElMessage.error('加载图像详情失败')
    }
  } else {
    ElMessage.warning('该任务没有生成结果')
  }
}

async function handleClearHistory() {
  const confirmed = await ElMessageBox.confirm(
    '确定要清空所有历史任务记录吗？此操作不可恢复。',
    '确认清空',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).catch(() => false)
  
  if (confirmed) {
    clearHistory()
    ElMessage.success('历史记录已清空')
  }
}

// 处理重新连接
function handleReconnect() {
  reconnect()
}

// 返回
function handleBack() {
  router.push({ name: 'PoetryDetail', params: { id: route.params.id } })
}

// 监听连接状态
watch(isConnected, (connected) => {
  if (connected) {
    ElMessage.success('WebSocket连接已建立')
  }
})

onMounted(async () => {
  await fetchPoetryDetail()
  await fetchRecentImages()
})
</script>

<style scoped>
.poetry-image-generation {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.generation-container {
  margin-top: 20px;
}

.recent-images-card,
.empty-state-card {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.recent-images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 16px;
}

.image-item {
  position: relative;
  aspect-ratio: 1;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.3s ease;
}

.image-item:hover {
  transform: scale(1.05);
}

.image-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.image-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.7));
  padding: 12px 8px 8px;
  color: white;
}

.image-info {
  font-size: 12px;
}

.image-title {
  font-weight: 500;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-meta {
  display: flex;
  align-items: center;
  gap: 4px;
}

.empty-description {
  color: #909399;
  font-size: 14px;
  margin-top: 12px;
  line-height: 1.5;
}

/* 任务管理对话框样式 */
.task-manager {
  max-height: 60vh;
  overflow-y: auto;
}

.task-section {
  margin-bottom: 24px;
}

.task-section h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.task-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.task-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #fafafa;
}

.active-task {
  border-color: #409eff;
  background: #f0f9ff;
}

.task-info {
  flex: 1;
}

.task-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 8px;
}

.task-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.task-time {
  color: #909399;
  font-size: 12px;
}

.task-progress {
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-text {
  color: #606266;
  font-size: 12px;
  white-space: nowrap;
}

.task-actions {
  display: flex;
  gap: 8px;
}

.task-stats {
  margin-top: 20px;
}

.connection-error {
  position: fixed;
  top: 80px;
  left: 20px;
  right: 20px;
  z-index: 1000;
}

.dialog-footer {
  display: flex;
  justify-content: space-between;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .poetry-image-generation {
    padding: 10px;
  }

  .recent-images-grid {
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 12px;
  }

  .task-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .task-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .connection-error {
    left: 10px;
    right: 10px;
  }
}

/* 图像预览对话框样式 */
.image-preview {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.preview-image {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #f5f5f5;
  border-radius: 8px;
  padding: 20px;
}

.preview-image img {
  max-width: 100%;
  max-height: 600px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.preview-info {
  width: 100%;
}

.prompt-text {
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background: #f9f9f9;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
  color: #666;
}
</style>