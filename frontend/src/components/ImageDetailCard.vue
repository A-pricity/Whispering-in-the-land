<template>
  <div class="image-detail-card">
    <el-card class="image-card" :body-style="{ padding: '0' }">
      <!-- 图像展示区域 -->
      <div class="image-container">
        <div class="image-wrapper" @click="handleImageClick">
          <img 
            :src="image.image_url" 
            :alt="image.title || '诗词意境图像'"
            class="main-image"
            @load="handleImageLoad"
            @error="handleImageError"
          />
          <div v-if="imageLoading" class="image-loading">
            <el-icon class="is-loading"><Loading /></el-icon>
          </div>
          <div v-if="imageError" class="image-error">
            <el-icon><Picture /></el-icon>
            <span>图像加载失败</span>
          </div>
          <!-- 图像预览遮罩 -->
          <div class="image-overlay">
            <el-button type="primary" circle @click.stop="handlePreview">
              <el-icon><ZoomIn /></el-icon>
            </el-button>
          </div>
        </div>
        
        <!-- 版本标签 -->
        <div v-if="image.version > 1" class="version-badge">
          <el-tag type="info" size="small">
            v{{ image.version }}
          </el-tag>
        </div>
      </div>

      <!-- 图像信息区域 -->
      <div class="image-info">
        <!-- 基本信息 -->
        <div class="basic-info">
          <h3 class="image-title">
            {{ image.title || image.poetry?.title || '未命名图像' }}
          </h3>
          <div class="image-meta">
            <el-tag 
              :type="getGenerationTypeColor(image.generation_type)" 
              size="small"
            >
              {{ getGenerationTypeLabel(image.generation_type) }}
            </el-tag>
            <el-tag 
              :type="getStyleColor(image.style)" 
              size="small"
              effect="plain"
            >
              {{ getStyleLabel(image.style) }}
            </el-tag>
            <span class="creation-time">
              {{ formatTime(image.created_at) }}
            </span>
          </div>
        </div>

        <!-- 知识点标签 -->
        <div v-if="image.knowledge_points && image.knowledge_points.length > 0" class="knowledge-points">
          <div class="section-title">融合知识点</div>
          <div class="tags-container">
            <el-tag
              v-for="point in image.knowledge_points"
              :key="point"
              size="small"
              type="success"
              effect="light"
            >
              {{ point }}
            </el-tag>
          </div>
        </div>

        <!-- 用户描述 -->
        <div v-if="image.user_description" class="user-description">
          <div class="section-title">创作说明</div>
          <p class="description-text">{{ image.user_description }}</p>
        </div>

        <!-- 技术参数 -->
        <div class="technical-params">
          <div class="section-title">生成参数</div>
          <div class="params-grid">
            <div class="param-item">
              <span class="param-label">尺寸</span>
              <span class="param-value">{{ image.size }}</span>
            </div>
            <div class="param-item">
              <span class="param-label">质量</span>
              <span class="param-value">{{ getQualityLabel(image.quality) }}</span>
            </div>
            <div class="param-item">
              <span class="param-label">服务商</span>
              <span class="param-value">{{ getProviderLabel(image.provider) }}</span>
            </div>
            <div v-if="image.generation_time" class="param-item">
              <span class="param-label">生成耗时</span>
              <span class="param-value">{{ formatDuration(image.generation_time) }}</span>
            </div>
          </div>
        </div>

        <!-- 统计信息 -->
        <div class="stats-info">
          <div class="stat-item">
            <el-icon><View /></el-icon>
            <span>{{ image.view_count || 0 }} 次浏览</span>
          </div>
          <div v-if="image.is_shared_to_class" class="stat-item">
            <el-icon><Share /></el-icon>
            <span>已分享到班级</span>
          </div>
        </div>

        <!-- 操作按钮区域 -->
        <div class="action-buttons">
          <el-button-group>
            <el-button 
              type="primary" 
              @click="handleRegenerate"
              :disabled="!canRegenerate"
            >
              <el-icon><Refresh /></el-icon>
              重新生成
            </el-button>
            <el-button @click="handleDownload">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
            <el-button 
              v-if="canShare" 
              @click="handleShare"
            >
              <el-icon><Share /></el-icon>
              分享
            </el-button>
          </el-button-group>
          
          <el-dropdown @command="handleMoreAction" trigger="click">
            <el-button type="info" plain>
              更多
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="versions" :disabled="!hasVersions">
                  <el-icon><Clock /></el-icon>
                  版本历史
                </el-dropdown-item>
                <el-dropdown-item command="refine" :disabled="!canRefine">
                  <el-icon><Edit /></el-icon>
                  微调图像
                </el-dropdown-item>
                <el-dropdown-item command="inpaint" :disabled="!canInpaint">
                  <el-icon><Brush /></el-icon>
                  局部重绘
                </el-dropdown-item>
                <el-dropdown-item command="edit" :disabled="!canEdit">
                  <el-icon><EditPen /></el-icon>
                  编辑信息
                </el-dropdown-item>
                <el-dropdown-item command="delete" :disabled="!canDelete" divided>
                  <el-icon><Delete /></el-icon>
                  删除图像
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </el-card>

    <!-- 图像预览对话框 -->
    <el-dialog
      v-model="showPreview"
      title="图像预览"
      width="80%"
      top="5vh"
      :show-close="true"
      class="image-preview-dialog"
    >
      <div class="preview-container">
        <img 
          :src="image.image_url" 
          :alt="image.title || '诗词意境图像'"
          class="preview-image"
        />
      </div>
      <template #footer>
        <div class="preview-footer">
          <el-button @click="showPreview = false">关闭</el-button>
          <el-button type="primary" @click="handleDownload">下载图像</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Loading,
  Picture,
  ZoomIn,
  View,
  Share,
  Refresh,
  Download,
  ArrowDown,
  Clock,
  Edit,
  Brush,
  EditPen,
  Delete
} from '@element-plus/icons-vue'

const props = defineProps({
  image: {
    type: Object,
    required: true
  },
  currentUser: {
    type: Object,
    default: () => ({})
  },
  showActions: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits([
  'regenerate',
  'download', 
  'share',
  'view-versions',
  'refine',
  'inpaint',
  'edit',
  'delete',
  'preview'
])

// 组件状态
const imageLoading = ref(true)
const imageError = ref(false)
const showPreview = ref(false)

// 计算属性
const canRegenerate = computed(() => {
  return props.image.user_id === props.currentUser.id
})

const canShare = computed(() => {
  return props.currentUser.role === 'teacher' && 
         props.image.user_id === props.currentUser.id &&
         !props.image.is_shared_to_class
})

const canEdit = computed(() => {
  return props.image.user_id === props.currentUser.id
})

const canDelete = computed(() => {
  return props.image.user_id === props.currentUser.id
})

const canRefine = computed(() => {
  return props.image.user_id === props.currentUser.id &&
         ['openai', 'zhipu'].includes(props.image.provider)
})

const canInpaint = computed(() => {
  return props.image.user_id === props.currentUser.id &&
         props.image.provider === 'openai'
})

const hasVersions = computed(() => {
  return props.image.version > 1 || 
         (props.image.versions && props.image.versions.length > 1)
})

// 事件处理
function handleImageLoad() {
  imageLoading.value = false
  imageError.value = false
}

function handleImageError() {
  imageLoading.value = false
  imageError.value = true
}

function handleImageClick() {
  handlePreview()
}

function handlePreview() {
  showPreview.value = true
  emit('preview', props.image)
}

function handleRegenerate() {
  emit('regenerate', props.image)
}

function handleDownload() {
  const link = document.createElement('a')
  link.href = props.image.image_url
  link.download = `poetry-image-${props.image.id}.jpg`
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  
  emit('download', props.image)
  ElMessage.success('图像下载已开始')
}

function handleShare() {
  emit('share', props.image)
}

function handleMoreAction(command) {
  switch (command) {
    case 'versions':
      emit('view-versions', props.image)
      break
    case 'refine':
      emit('refine', props.image)
      break
    case 'inpaint':
      emit('inpaint', props.image)
      break
    case 'edit':
      emit('edit', props.image)
      break
    case 'delete':
      handleDelete()
      break
  }
}

async function handleDelete() {
  const confirmed = await ElMessageBox.confirm(
    '确定要删除这张图像吗？此操作不可恢复。',
    '确认删除',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).catch(() => false)
  
  if (confirmed) {
    emit('delete', props.image)
  }
}

// 工具函数
function getGenerationTypeLabel(type) {
  const labels = {
    teacher_teaching: '教学用图',
    student_creative: '学生创作',
    knowledge_fusion: '知识融合'
  }
  return labels[type] || type
}

function getGenerationTypeColor(type) {
  const colors = {
    teacher_teaching: 'primary',
    student_creative: 'success',
    knowledge_fusion: 'warning'
  }
  return colors[type] || 'info'
}

function getStyleLabel(style) {
  const labels = {
    ink_wash: '水墨画',
    gongbi: '工笔画',
    oil_painting: '油画',
    modern_illustration: '现代插画',
    watercolor: '水彩画'
  }
  return labels[style] || style
}

function getStyleColor(style) {
  const colors = {
    ink_wash: 'info',
    gongbi: 'success',
    oil_painting: 'warning',
    modern_illustration: 'primary',
    watercolor: 'danger'
  }
  return colors[style] || 'info'
}

function getQualityLabel(quality) {
  const labels = {
    standard: '标准',
    hd: '高清'
  }
  return labels[quality] || quality
}

function getProviderLabel(provider) {
  const labels = {
    modelscope: '魔搭',
    zhipu: '智谱',
    openai: 'OpenAI'
  }
  return labels[provider] || provider
}

function formatTime(timeString) {
  if (!timeString) return ''
  const date = new Date(timeString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function formatDuration(seconds) {
  if (!seconds) return ''
  if (seconds < 60) {
    return `${seconds.toFixed(1)}秒`
  }
  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = seconds % 60
  return `${minutes}分${remainingSeconds.toFixed(0)}秒`
}
</script>

<style scoped>
.image-detail-card {
  width: 100%;
}

.image-card {
  border-radius: 12px;
  overflow: hidden;
  transition: box-shadow 0.3s ease;
}

.image-card:hover {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

/* 图像展示区域 */
.image-container {
  position: relative;
}

.image-wrapper {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  overflow: hidden;
  cursor: pointer;
  background: #f5f7fa;
}

.main-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.image-wrapper:hover .main-image {
  transform: scale(1.05);
}

.image-loading,
.image-error {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  color: #909399;
}

.image-loading .el-icon {
  font-size: 24px;
  margin-bottom: 8px;
}

.image-error .el-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.image-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.image-wrapper:hover .image-overlay {
  opacity: 1;
}

.version-badge {
  position: absolute;
  top: 12px;
  right: 12px;
}

/* 图像信息区域 */
.image-info {
  padding: 20px;
}

.basic-info {
  margin-bottom: 16px;
}

.image-title {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  line-height: 1.4;
}

.image-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.creation-time {
  color: #909399;
  font-size: 12px;
  margin-left: auto;
}

.section-title {
  font-size: 14px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 8px;
}

/* 知识点标签 */
.knowledge-points {
  margin-bottom: 16px;
}

.tags-container {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* 用户描述 */
.user-description {
  margin-bottom: 16px;
}

.description-text {
  margin: 0;
  color: #606266;
  line-height: 1.6;
  font-size: 14px;
}

/* 技术参数 */
.technical-params {
  margin-bottom: 16px;
}

.params-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
}

.param-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.param-label {
  font-size: 12px;
  color: #909399;
}

.param-value {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
}

/* 统计信息 */
.stats-info {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
  padding-top: 12px;
  border-top: 1px solid #f0f2f5;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #909399;
  font-size: 12px;
}

.stat-item .el-icon {
  font-size: 14px;
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

/* 预览对话框 */
.image-preview-dialog {
  --el-dialog-border-radius: 12px;
}

.preview-container {
  display: flex;
  justify-content: center;
  align-items: center;
  max-height: 70vh;
  overflow: hidden;
}

.preview-image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 8px;
}

.preview-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .image-info {
    padding: 16px;
  }
  
  .image-title {
    font-size: 16px;
  }
  
  .action-buttons {
    flex-direction: column;
    gap: 8px;
  }
  
  .action-buttons .el-button-group {
    width: 100%;
  }
  
  .action-buttons .el-button-group .el-button {
    flex: 1;
  }
  
  .params-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .stats-info {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
}

@media (max-width: 480px) {
  .image-meta {
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
  }
  
  .creation-time {
    margin-left: 0;
  }
  
  .params-grid {
    grid-template-columns: 1fr;
  }
}
</style>