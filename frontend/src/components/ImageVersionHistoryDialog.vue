<template>
  <el-dialog
    v-model="visible"
    title="版本历史"
    width="1200px"
    top="3vh"
    :close-on-click-modal="false"
    class="version-history-dialog"
    @close="handleClose"
  >
    <div class="dialog-content">
      <!-- 版本时间线 -->
      <div class="timeline-section">
        <div class="section-header">
          <h4 class="section-title">版本时间线</h4>
          <div class="timeline-controls">
            <el-radio-group v-model="timelineView" size="small">
              <el-radio-button label="timeline">时间线</el-radio-button>
              <el-radio-button label="grid">网格</el-radio-button>
            </el-radio-group>
          </div>
        </div>

        <!-- 时间线视图 -->
        <div v-if="timelineView === 'timeline'" class="timeline-container">
          <div class="timeline">
            <div
              v-for="(version, index) in sortedVersions"
              :key="version.id"
              class="timeline-item"
              :class="{ 
                'current': version.id === currentImage.id,
                'selected': selectedVersions.includes(version.id)
              }"
            >
              <!-- 时间线节点 -->
              <div class="timeline-node">
                <div class="node-dot" :class="getVersionTypeClass(version)">
                  <el-icon>
                    <component :is="getVersionIcon(version)" />
                  </el-icon>
                </div>
                <div v-if="index < sortedVersions.length - 1" class="node-line"></div>
              </div>

              <!-- 版本内容 -->
              <div class="timeline-content" @click="selectVersion(version)">
                <div class="version-card">
                  <!-- 版本图像 -->
                  <div class="version-image-container">
                    <img 
                      :src="version.image_url" 
                      :alt="`版本 ${version.version}`"
                      class="version-image"
                      @error="handleImageError"
                    />
                    <div class="version-overlay">
                      <div class="version-actions">
                        <el-button 
                          size="small" 
                          circle 
                          @click.stop="previewVersion(version)"
                        >
                          <el-icon><ZoomIn /></el-icon>
                        </el-button>
                        <el-button 
                          size="small" 
                          circle 
                          @click.stop="downloadVersion(version)"
                        >
                          <el-icon><Download /></el-icon>
                        </el-button>
                      </div>
                    </div>
                    
                    <!-- 当前版本标识 -->
                    <div v-if="version.id === currentImage.id" class="current-badge">
                      <el-tag type="success" size="small">当前版本</el-tag>
                    </div>
                  </div>

                  <!-- 版本信息 -->
                  <div class="version-info">
                    <div class="version-header">
                      <h5 class="version-title">
                        版本 {{ version.version }}
                        <el-tag 
                          size="small" 
                          :type="getVersionTypeColor(version)"
                          effect="light"
                        >
                          {{ getVersionTypeLabel(version) }}
                        </el-tag>
                      </h5>
                      <div class="version-time">
                        {{ formatTime(version.created_at) }}
                      </div>
                    </div>

                    <!-- 调整信息 -->
                    <div v-if="version.adjustment_instruction" class="adjustment-info">
                      <div class="adjustment-label">调整说明：</div>
                      <div class="adjustment-text">{{ version.adjustment_instruction }}</div>
                    </div>

                    <!-- 技术参数 -->
                    <div class="version-params">
                      <div class="param-item">
                        <span class="param-label">风格:</span>
                        <span class="param-value">{{ getStyleLabel(version.style) }}</span>
                      </div>
                      <div class="param-item">
                        <span class="param-label">尺寸:</span>
                        <span class="param-value">{{ version.size }}</span>
                      </div>
                      <div v-if="version.generation_time" class="param-item">
                        <span class="param-label">耗时:</span>
                        <span class="param-value">{{ formatDuration(version.generation_time) }}</span>
                      </div>
                    </div>

                    <!-- 版本操作 -->
                    <div class="version-actions-bar">
                      <el-button 
                        size="small" 
                        type="primary"
                        :disabled="version.id === currentImage.id"
                        @click="restoreVersion(version)"
                      >
                        <el-icon><RefreshRight /></el-icon>
                        恢复此版本
                      </el-button>
                      <el-dropdown @command="(cmd) => handleVersionAction(cmd, version)">
                        <el-button size="small">
                          更多<el-icon class="el-icon--right"><ArrowDown /></el-icon>
                        </el-button>
                        <template #dropdown>
                          <el-dropdown-menu>
                            <el-dropdown-item command="compare">对比版本</el-dropdown-item>
                            <el-dropdown-item command="regenerate">基于此版本再生成</el-dropdown-item>
                            <el-dropdown-item command="download">下载图像</el-dropdown-item>
                            <el-dropdown-item 
                              command="delete" 
                              :disabled="version.id === currentImage.id || sortedVersions.length <= 1"
                              divided
                            >
                              删除版本
                            </el-dropdown-item>
                          </el-dropdown-menu>
                        </template>
                      </el-dropdown>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 网格视图 -->
        <div v-else class="grid-container">
          <div class="versions-grid">
            <div
              v-for="version in sortedVersions"
              :key="version.id"
              class="grid-version-item"
              :class="{ 
                'current': version.id === currentImage.id,
                'selected': selectedVersions.includes(version.id)
              }"
              @click="selectVersion(version)"
            >
              <div class="grid-image-container">
                <img 
                  :src="version.image_url" 
                  :alt="`版本 ${version.version}`"
                  class="grid-version-image"
                />
                <div class="grid-overlay">
                  <div class="grid-actions">
                    <el-button size="small" circle @click.stop="previewVersion(version)">
                      <el-icon><ZoomIn /></el-icon>
                    </el-button>
                  </div>
                </div>
                <div v-if="version.id === currentImage.id" class="current-indicator">
                  <el-icon><Check /></el-icon>
                </div>
              </div>
              <div class="grid-version-info">
                <div class="grid-version-title">v{{ version.version }}</div>
                <div class="grid-version-time">{{ formatTimeShort(version.created_at) }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 版本对比区域 -->
      <div v-if="showComparison" class="comparison-section">
        <div class="section-header">
          <h4 class="section-title">版本对比</h4>
          <div class="comparison-controls">
            <el-button size="small" @click="clearComparison">
              <el-icon><Close /></el-icon>
              关闭对比
            </el-button>
          </div>
        </div>

        <div class="comparison-container">
          <div
            v-for="version in comparisonVersions"
            :key="version.id"
            class="comparison-item"
          >
            <div class="comparison-image-container">
              <img 
                :src="version.image_url" 
                :alt="`版本 ${version.version}`"
                class="comparison-image"
              />
              <div class="comparison-info">
                <h5>版本 {{ version.version }}</h5>
                <div class="comparison-meta">
                  <el-tag size="small" :type="getVersionTypeColor(version)">
                    {{ getVersionTypeLabel(version) }}
                  </el-tag>
                  <span class="comparison-time">{{ formatTime(version.created_at) }}</span>
                </div>
                <div v-if="version.adjustment_instruction" class="comparison-adjustment">
                  {{ version.adjustment_instruction }}
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 对比差异分析 -->
        <div class="comparison-analysis">
          <el-card class="analysis-card" shadow="never">
            <template #header>
              <div class="analysis-header">
                <el-icon><DataAnalysis /></el-icon>
                <span>差异分析</span>
              </div>
            </template>
            <div class="analysis-content">
              <div class="analysis-item">
                <span class="analysis-label">生成方式:</span>
                <span class="analysis-value">{{ getComparisonAnalysis().method }}</span>
              </div>
              <div class="analysis-item">
                <span class="analysis-label">主要变化:</span>
                <span class="analysis-value">{{ getComparisonAnalysis().changes }}</span>
              </div>
              <div class="analysis-item">
                <span class="analysis-label">时间间隔:</span>
                <span class="analysis-value">{{ getComparisonAnalysis().timeGap }}</span>
              </div>
            </div>
          </el-card>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <div class="footer-stats">
          <el-text type="info" size="small">
            共 {{ versions.length }} 个版本，当前版本 {{ currentImage.version }}
          </el-text>
        </div>
        <div class="footer-actions">
          <el-button @click="handleClose">关闭</el-button>
          <el-button 
            v-if="selectedVersions.length === 2" 
            type="primary" 
            @click="compareSelectedVersions"
          >
            对比选中版本
          </el-button>
        </div>
      </div>
    </template>

    <!-- 图像预览对话框 -->
    <el-dialog
      v-model="showPreview"
      :title="`版本 ${previewVersion?.version} 预览`"
      width="80%"
      top="5vh"
      class="preview-dialog"
    >
      <div class="preview-container">
        <img 
          v-if="previewVersion"
          :src="previewVersion.image_url" 
          :alt="`版本 ${previewVersion.version}`"
          class="preview-image"
        />
      </div>
      <template #footer>
        <div class="preview-footer">
          <el-button @click="showPreview = false">关闭</el-button>
          <el-button type="primary" @click="downloadVersion(previewVersion)">
            下载图像
          </el-button>
        </div>
      </template>
    </el-dialog>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ZoomIn,
  Download,
  RefreshRight,
  ArrowDown,
  Close,
  Check,
  DataAnalysis,
  Picture,
  Refresh,
  Edit,
  Brush
} from '@element-plus/icons-vue'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  currentImage: {
    type: Object,
    required: true
  },
  versions: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits([
  'update:visible', 
  'close', 
  'restore-version',
  'delete-version',
  'regenerate-from-version',
  'download-version'
])

// 组件状态
const timelineView = ref('timeline')
const selectedVersions = ref([])
const showComparison = ref(false)
const comparisonVersions = ref([])
const showPreview = ref(false)
const previewVersion = ref(null)

// 计算属性
const sortedVersions = computed(() => {
  return [...props.versions].sort((a, b) => b.version - a.version)
})

// 方法
function selectVersion(version) {
  const index = selectedVersions.value.indexOf(version.id)
  if (index > -1) {
    selectedVersions.value.splice(index, 1)
  } else {
    if (selectedVersions.value.length >= 2) {
      selectedVersions.value.shift()
    }
    selectedVersions.value.push(version.id)
  }
}

function previewVersion(version) {
  previewVersion.value = version
  showPreview.value = true
}

function downloadVersion(version) {
  const link = document.createElement('a')
  link.href = version.image_url
  link.download = `poetry-image-v${version.version}-${version.id}.jpg`
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  
  emit('download-version', version)
  ElMessage.success(`版本 ${version.version} 下载已开始`)
}

async function restoreVersion(version) {
  const confirmed = await ElMessageBox.confirm(
    `确定要恢复到版本 ${version.version} 吗？这将创建一个新的版本。`,
    '确认恢复版本',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).catch(() => false)
  
  if (confirmed) {
    emit('restore-version', version)
  }
}

function handleVersionAction(command, version) {
  switch (command) {
    case 'compare':
      addToComparison(version)
      break
    case 'regenerate':
      emit('regenerate-from-version', version)
      break
    case 'download':
      downloadVersion(version)
      break
    case 'delete':
      deleteVersion(version)
      break
  }
}

function addToComparison(version) {
  if (comparisonVersions.value.length >= 2) {
    comparisonVersions.value.shift()
  }
  comparisonVersions.value.push(version)
  showComparison.value = true
}

function compareSelectedVersions() {
  const versions = selectedVersions.value.map(id => 
    props.versions.find(v => v.id === id)
  ).filter(Boolean)
  
  if (versions.length === 2) {
    comparisonVersions.value = versions
    showComparison.value = true
  }
}

function clearComparison() {
  showComparison.value = false
  comparisonVersions.value = []
}

async function deleteVersion(version) {
  if (version.id === props.currentImage.id) {
    ElMessage.warning('不能删除当前版本')
    return
  }
  
  if (props.versions.length <= 1) {
    ElMessage.warning('至少需要保留一个版本')
    return
  }
  
  const confirmed = await ElMessageBox.confirm(
    `确定要删除版本 ${version.version} 吗？此操作不可恢复。`,
    '确认删除版本',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).catch(() => false)
  
  if (confirmed) {
    emit('delete-version', version)
  }
}

function getVersionTypeClass(version) {
  if (version.regeneration_mode === 'refine') return 'refine'
  if (version.regeneration_mode === 'inpaint') return 'inpaint'
  if (version.version === 1) return 'original'
  return 'regenerate'
}

function getVersionTypeColor(version) {
  if (version.regeneration_mode === 'refine') return 'warning'
  if (version.regeneration_mode === 'inpaint') return 'danger'
  if (version.version === 1) return 'success'
  return 'primary'
}

function getVersionTypeLabel(version) {
  if (version.regeneration_mode === 'refine') return '微调'
  if (version.regeneration_mode === 'inpaint') return '局部重绘'
  if (version.version === 1) return '原始版本'
  return '重新生成'
}

function getVersionIcon(version) {
  if (version.regeneration_mode === 'refine') return 'Edit'
  if (version.regeneration_mode === 'inpaint') return 'Brush'
  if (version.version === 1) return 'Picture'
  return 'Refresh'
}

function getComparisonAnalysis() {
  if (comparisonVersions.value.length !== 2) {
    return { method: '', changes: '', timeGap: '' }
  }
  
  const [v1, v2] = comparisonVersions.value.sort((a, b) => a.version - b.version)
  
  const method = v2.regeneration_mode === 'refine' ? '微调优化' :
                 v2.regeneration_mode === 'inpaint' ? '局部重绘' : '完全重新生成'
  
  const changes = v2.adjustment_instruction || '参数调整'
  
  const timeDiff = new Date(v2.created_at) - new Date(v1.created_at)
  const minutes = Math.floor(timeDiff / 60000)
  const timeGap = minutes < 60 ? `${minutes}分钟` : `${Math.floor(minutes / 60)}小时${minutes % 60}分钟`
  
  return { method, changes, timeGap }
}

function handleImageError(event) {
  event.target.src = '/placeholder-image.jpg'
}

function handleClose() {
  emit('update:visible', false)
  emit('close')
}

// 工具函数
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

function formatTimeShort(timeString) {
  if (!timeString) return ''
  const date = new Date(timeString)
  return date.toLocaleString('zh-CN', {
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

// 监听器
watch(() => props.visible, (newVisible) => {
  if (newVisible) {
    selectedVersions.value = []
    showComparison.value = false
    comparisonVersions.value = []
  }
})
</script>

<style scoped>
.version-history-dialog {
  --el-dialog-border-radius: 12px;
}

.dialog-content {
  max-height: 70vh;
  overflow-y: auto;
}

/* 区域头部 */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.timeline-controls {
  display: flex;
  gap: 12px;
}

/* 时间线视图 */
.timeline-container {
  position: relative;
}

.timeline {
  position: relative;
}

.timeline-item {
  display: flex;
  margin-bottom: 24px;
  position: relative;
}

.timeline-item.selected .version-card {
  border-color: #409eff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.timeline-item.current .version-card {
  border-color: #67c23a;
  background: #f0f9ff;
}

.timeline-node {
  flex: 0 0 40px;
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-right: 20px;
}

.node-dot {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 14px;
  position: relative;
  z-index: 2;
}

.node-dot.original {
  background: #67c23a;
}

.node-dot.regenerate {
  background: #409eff;
}

.node-dot.refine {
  background: #e6a23c;
}

.node-dot.inpaint {
  background: #f56c6c;
}

.node-line {
  width: 2px;
  flex: 1;
  background: #e4e7ed;
  margin-top: 8px;
}

.timeline-content {
  flex: 1;
  cursor: pointer;
}

.version-card {
  display: flex;
  gap: 16px;
  padding: 16px;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  background: white;
  transition: all 0.3s ease;
}

.version-card:hover {
  border-color: #c0c4cc;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 版本图像 */
.version-image-container {
  position: relative;
  flex: 0 0 120px;
}

.version-image {
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 6px;
}

.version-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.version-image-container:hover .version-overlay {
  opacity: 1;
}

.version-actions {
  display: flex;
  gap: 8px;
}

.current-badge {
  position: absolute;
  top: 8px;
  right: 8px;
}

/* 版本信息 */
.version-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.version-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.version-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.version-time {
  color: #909399;
  font-size: 12px;
}

.adjustment-info {
  background: #f8f9fa;
  padding: 8px;
  border-radius: 4px;
  font-size: 12px;
}

.adjustment-label {
  color: #606266;
  font-weight: 500;
  margin-bottom: 2px;
}

.adjustment-text {
  color: #303133;
  line-height: 1.4;
}

.version-params {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.param-item {
  font-size: 12px;
}

.param-label {
  color: #909399;
}

.param-value {
  color: #303133;
  font-weight: 500;
}

.version-actions-bar {
  display: flex;
  gap: 8px;
  margin-top: auto;
}

/* 网格视图 */
.versions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 16px;
}

.grid-version-item {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s ease;
}

.grid-version-item:hover {
  border-color: #c0c4cc;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.grid-version-item.selected {
  border-color: #409eff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.grid-version-item.current {
  border-color: #67c23a;
  background: #f0f9ff;
}

.grid-image-container {
  position: relative;
  aspect-ratio: 1;
}

.grid-version-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.grid-overlay {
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

.grid-image-container:hover .grid-overlay {
  opacity: 1;
}

.grid-actions {
  display: flex;
  gap: 8px;
}

.current-indicator {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 24px;
  height: 24px;
  background: #67c23a;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

.grid-version-info {
  padding: 12px;
  text-align: center;
}

.grid-version-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
}

.grid-version-time {
  color: #909399;
  font-size: 11px;
}

/* 版本对比 */
.comparison-section {
  margin-top: 32px;
  padding-top: 24px;
  border-top: 1px solid #e4e7ed;
}

.comparison-controls {
  display: flex;
  gap: 8px;
}

.comparison-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.comparison-item {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
}

.comparison-image-container {
  position: relative;
}

.comparison-image {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
}

.comparison-info {
  padding: 16px;
}

.comparison-info h5 {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
}

.comparison-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.comparison-time {
  color: #909399;
  font-size: 12px;
}

.comparison-adjustment {
  color: #606266;
  font-size: 13px;
  line-height: 1.4;
}

/* 差异分析 */
.comparison-analysis {
  margin-top: 16px;
}

.analysis-card {
  border: 1px solid #e4e7ed;
}

.analysis-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.analysis-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.analysis-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.analysis-label {
  color: #606266;
  font-size: 13px;
}

.analysis-value {
  color: #303133;
  font-weight: 500;
  font-size: 13px;
}

/* 对话框底部 */
.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-stats {
  flex: 1;
}

.footer-actions {
  display: flex;
  gap: 12px;
}

/* 预览对话框 */
.preview-dialog {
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
  .timeline-item {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .timeline-node {
    flex-direction: row;
    margin-right: 0;
    margin-bottom: 12px;
  }
  
  .node-line {
    width: auto;
    height: 2px;
    flex: 1;
    margin-top: 0;
    margin-left: 8px;
  }
  
  .version-card {
    flex-direction: column;
    gap: 12px;
  }
  
  .version-image-container {
    flex: none;
    align-self: center;
  }
  
  .version-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .version-params {
    flex-direction: column;
    gap: 4px;
  }
  
  .versions-grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
  }
  
  .comparison-container {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  
  .analysis-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
  }
  
  .dialog-footer {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }
  
  .footer-actions {
    justify-content: stretch;
  }
  
  .footer-actions .el-button {
    flex: 1;
  }
}

@media (max-width: 480px) {
  .section-header {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
  }
  
  .timeline-controls {
    justify-content: center;
  }
  
  .version-image {
    width: 100px;
    height: 100px;
  }
  
  .version-actions-bar {
    flex-direction: column;
    gap: 6px;
  }
  
  .versions-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>