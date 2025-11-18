<template>
  <el-dialog
    v-model="visible"
    title="图像局部重绘"
    width="1000px"
    top="2vh"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="inpaint-dialog"
    @close="handleClose"
  >
    <div class="dialog-content">
      <!-- 画布编辑区域 -->
      <div class="canvas-section">
        <div class="canvas-header">
          <h4 class="section-title">标记重绘区域</h4>
          <div class="canvas-tools">
            <!-- 绘图工具 -->
            <el-radio-group v-model="currentTool" size="small">
              <el-radio-button label="brush">
                <el-icon><Brush /></el-icon>
                画笔
              </el-radio-button>
              <el-radio-button label="eraser">
                <el-icon><Delete /></el-icon>
                橡皮擦
              </el-radio-button>
              <el-radio-button label="rectangle">
                <el-icon><Crop /></el-icon>
                矩形选区
              </el-radio-button>
            </el-radio-group>
            
            <!-- 画笔大小 -->
            <div class="brush-size-control">
              <span class="control-label">大小:</span>
              <el-slider
                v-model="brushSize"
                :min="5"
                :max="50"
                :step="5"
                style="width: 100px"
                size="small"
              />
              <span class="size-value">{{ brushSize }}px</span>
            </div>
            
            <!-- 操作按钮 -->
            <div class="canvas-actions">
              <el-button size="small" @click="clearMask">
                <el-icon><RefreshLeft /></el-icon>
                清除
              </el-button>
              <el-button size="small" @click="undoLastAction" :disabled="!canUndo">
                <el-icon><Back /></el-icon>
                撤销
              </el-button>
            </div>
          </div>
        </div>
        
        <!-- 画布容器 -->
        <div class="canvas-container">
          <div class="canvas-wrapper" ref="canvasWrapper">
            <!-- 原图 -->
            <img
              ref="originalImage"
              :src="image.image_url"
              :alt="image.title || '原图'"
              class="original-image"
              @load="handleImageLoad"
              @error="handleImageError"
            />
            
            <!-- 遮罩画布 -->
            <canvas
              ref="maskCanvas"
              class="mask-canvas"
              @mousedown="startDrawing"
              @mousemove="draw"
              @mouseup="stopDrawing"
              @mouseleave="stopDrawing"
              @touchstart="handleTouchStart"
              @touchmove="handleTouchMove"
              @touchend="handleTouchEnd"
            ></canvas>
            
            <!-- 预览遮罩 -->
            <canvas
              ref="previewCanvas"
              class="preview-canvas"
              v-show="showMaskPreview"
            ></canvas>
          </div>
          
          <!-- 画布状态提示 -->
          <div class="canvas-status">
            <div v-if="!imageLoaded" class="status-loading">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>加载图像中...</span>
            </div>
            <div v-else-if="imageError" class="status-error">
              <el-icon><Warning /></el-icon>
              <span>图像加载失败</span>
            </div>
            <div v-else-if="!hasMask" class="status-hint">
              <el-icon><InfoFilled /></el-icon>
              <span>请使用画笔或矩形工具标记需要重绘的区域</span>
            </div>
            <div v-else class="status-ready">
              <el-icon><SuccessFilled /></el-icon>
              <span>已标记 {{ maskArea }}% 的区域</span>
            </div>
          </div>
        </div>
        
        <!-- 遮罩预览控制 -->
        <div class="mask-preview-controls">
          <el-checkbox v-model="showMaskPreview">
            显示遮罩预览
          </el-checkbox>
          <el-slider
            v-model="maskOpacity"
            :min="0.1"
            :max="1.0"
            :step="0.1"
            style="width: 120px; margin-left: 12px"
            @change="updateMaskOpacity"
          />
          <span class="opacity-label">透明度: {{ Math.round(maskOpacity * 100) }}%</span>
        </div>
      </div>

      <!-- 重绘配置区域 -->
      <div class="inpaint-config-section">
        <h4 class="section-title">重绘配置</h4>
        
        <el-form
          ref="formRef"
          :model="formData"
          :rules="formRules"
          label-width="80px"
          label-position="top"
        >
          <!-- 重绘指令 -->
          <el-form-item label="重绘指令" prop="inpaint_instruction">
            <el-input
              v-model="formData.inpaint_instruction"
              type="textarea"
              :rows="4"
              placeholder="描述您希望在标记区域生成的内容，例如：将这个区域的山改为更高耸的山峰，添加飞鸟..."
              show-word-limit
              maxlength="300"
            />
            <div class="instruction-tips">
              <el-alert
                title="💡 提示：详细描述期望的内容，AI会只修改标记的区域"
                type="info"
                :show-icon="false"
                :closable="false"
              />
            </div>
          </el-form-item>

          <!-- 重绘强度 -->
          <el-form-item label="重绘强度" prop="inpaint_strength">
            <div class="strength-control">
              <el-slider
                v-model="formData.inpaint_strength"
                :min="0.3"
                :max="1.0"
                :step="0.1"
                :format-tooltip="formatStrengthTooltip"
                show-stops
              />
              <div class="strength-labels">
                <span>保守 (0.3)</span>
                <span>平衡 (0.7)</span>
                <span>创新 (1.0)</span>
              </div>
            </div>
            <div class="strength-description">
              <el-text type="info" size="small">
                {{ getStrengthDescription() }}
              </el-text>
            </div>
          </el-form-item>

          <!-- 边缘融合 -->
          <el-form-item label="边缘融合">
            <el-slider
              v-model="formData.edge_blending"
              :min="0"
              :max="20"
              :step="2"
              :format-tooltip="formatBlendingTooltip"
            />
            <div class="blending-description">
              <el-text type="info" size="small">
                控制重绘区域与原图的边缘融合程度，值越大融合越自然
              </el-text>
            </div>
          </el-form-item>

          <!-- 快速指令模板 -->
          <el-form-item label="快速指令">
            <div class="quick-instructions">
              <el-button
                v-for="template in instructionTemplates"
                :key="template.text"
                size="small"
                type="info"
                plain
                @click="applyTemplate(template.text)"
              >
                {{ template.label }}
              </el-button>
            </div>
          </el-form-item>

          <!-- 高级选项 -->
          <el-collapse v-model="advancedOptionsVisible" class="advanced-options">
            <el-collapse-item title="高级选项" name="advanced">
              <el-row :gutter="16">
                <el-col :span="12">
                  <el-form-item label="保持风格">
                    <el-switch
                      v-model="formData.preserve_style"
                      active-text="是"
                      inactive-text="否"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="细节增强">
                    <el-switch
                      v-model="formData.enhance_details"
                      active-text="开启"
                      inactive-text="关闭"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
              
              <el-form-item label="参考区域">
                <el-select 
                  v-model="formData.reference_area" 
                  placeholder="选择参考区域来保持一致性"
                >
                  <el-option label="整体风格" value="global" />
                  <el-option label="相邻区域" value="adjacent" />
                  <el-option label="相似区域" value="similar" />
                </el-select>
              </el-form-item>
            </el-collapse-item>
          </el-collapse>

          <!-- 预计效果 -->
          <div class="effect-preview">
            <el-card class="effect-card" shadow="never">
              <template #header>
                <div class="effect-header">
                  <el-icon><View /></el-icon>
                  <span>预计效果</span>
                </div>
              </template>
              <div class="effect-content">
                <p>将只修改您标记的区域（约{{ maskArea }}%），其他部分保持完全不变</p>
                <div class="effect-stats">
                  <div class="stat-item">
                    <span class="stat-label">重绘区域:</span>
                    <span class="stat-value">{{ maskArea }}%</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-label">保持区域:</span>
                    <span class="stat-value">{{ 100 - maskArea }}%</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-label">预计耗时:</span>
                    <span class="stat-value">{{ getEstimatedTime() }}</span>
                  </div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 成本提示 -->
          <div class="cost-info">
            <el-alert
              title="局部重绘将消耗 0.7 次生成配额"
              type="warning"
              :show-icon="true"
              :closable="false"
            />
          </div>
        </el-form>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <div class="footer-info">
          <el-text type="info" size="small">
            局部重绘会创建新版本，原图像将保留
          </el-text>
        </div>
        <div class="footer-actions">
          <el-button @click="handleClose">取消</el-button>
          <el-button @click="handleReset">重置</el-button>
          <el-button 
            type="primary" 
            @click="handleSubmit"
            :loading="submitting"
            :disabled="!canSubmit"
          >
            开始重绘
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Brush,
  Delete,
  Crop,
  RefreshLeft,
  Back,
  Loading,
  Warning,
  InfoFilled,
  SuccessFilled,
  View
} from '@element-plus/icons-vue'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  image: {
    type: Object,
    required: true
  }
})

const emit = defineEmits(['update:visible', 'submit', 'close'])

// 模板引用
const formRef = ref()
const canvasWrapper = ref()
const originalImage = ref()
const maskCanvas = ref()
const previewCanvas = ref()

// 组件状态
const submitting = ref(false)
const imageLoaded = ref(false)
const imageError = ref(false)
const advancedOptionsVisible = ref([])

// 画布状态
const currentTool = ref('brush')
const brushSize = ref(15)
const isDrawing = ref(false)
const showMaskPreview = ref(true)
const maskOpacity = ref(0.5)
const hasMask = ref(false)
const maskArea = ref(0)
const canUndo = ref(false)

// 绘图历史
const drawingHistory = ref([])
const currentHistoryIndex = ref(-1)

// 表单数据
const formData = ref({
  inpaint_instruction: '',
  inpaint_strength: 0.7,
  edge_blending: 10,
  preserve_style: true,
  enhance_details: false,
  reference_area: 'adjacent'
})

// 表单验证规则
const formRules = {
  inpaint_instruction: [
    { required: true, message: '请输入重绘指令', trigger: 'blur' },
    { min: 5, message: '重绘指令至少需要5个字符', trigger: 'blur' }
  ]
}

// 快速指令模板
const instructionTemplates = [
  { label: '添加云朵', text: '在天空中添加白云' },
  { label: '改变颜色', text: '改变这个区域的颜色' },
  { label: '添加细节', text: '在这个区域添加更多细节' },
  { label: '移除对象', text: '移除这个区域的对象' },
  { label: '改变材质', text: '改变这个区域的材质纹理' },
  { label: '添加光效', text: '在这个区域添加光线效果' }
]

// 计算属性
const canSubmit = computed(() => {
  return hasMask.value && 
         formData.value.inpaint_instruction.trim().length >= 5 &&
         imageLoaded.value
})

// 画布相关方法
function handleImageLoad() {
  imageLoaded.value = true
  imageError.value = false
  nextTick(() => {
    initializeCanvas()
  })
}

function handleImageError() {
  imageLoaded.value = false
  imageError.value = true
}

function initializeCanvas() {
  if (!originalImage.value || !maskCanvas.value) return
  
  const img = originalImage.value
  const canvas = maskCanvas.value
  const previewCanvas = previewCanvas.value
  
  // 设置画布尺寸
  const rect = img.getBoundingClientRect()
  canvas.width = img.naturalWidth
  canvas.height = img.naturalHeight
  canvas.style.width = rect.width + 'px'
  canvas.style.height = rect.height + 'px'
  
  if (previewCanvas) {
    previewCanvas.width = canvas.width
    previewCanvas.height = canvas.height
    previewCanvas.style.width = canvas.style.width
    previewCanvas.style.height = canvas.style.height
  }
  
  // 初始化画布上下文
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = 'rgba(255, 0, 0, 0.5)'
  ctx.strokeStyle = 'rgba(255, 0, 0, 0.8)'
  ctx.lineWidth = brushSize.value
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  
  // 清空历史
  drawingHistory.value = []
  currentHistoryIndex.value = -1
  saveState()
}

function getCanvasCoordinates(event) {
  const canvas = maskCanvas.value
  const rect = canvas.getBoundingClientRect()
  const scaleX = canvas.width / rect.width
  const scaleY = canvas.height / rect.height
  
  let clientX, clientY
  if (event.touches && event.touches.length > 0) {
    clientX = event.touches[0].clientX
    clientY = event.touches[0].clientY
  } else {
    clientX = event.clientX
    clientY = event.clientY
  }
  
  return {
    x: (clientX - rect.left) * scaleX,
    y: (clientY - rect.top) * scaleY
  }
}

function startDrawing(event) {
  if (!imageLoaded.value) return
  
  isDrawing.value = true
  const coords = getCanvasCoordinates(event)
  
  if (currentTool.value === 'rectangle') {
    startRectangleSelection(coords)
  } else {
    startBrushDrawing(coords)
  }
  
  event.preventDefault()
}

function draw(event) {
  if (!isDrawing.value || !imageLoaded.value) return
  
  const coords = getCanvasCoordinates(event)
  
  if (currentTool.value === 'rectangle') {
    updateRectangleSelection(coords)
  } else {
    continueBrushDrawing(coords)
  }
  
  event.preventDefault()
}

function stopDrawing(event) {
  if (!isDrawing.value) return
  
  isDrawing.value = false
  
  if (currentTool.value === 'rectangle') {
    finishRectangleSelection()
  }
  
  saveState()
  updateMaskArea()
  event.preventDefault()
}

let rectangleStart = null

function startRectangleSelection(coords) {
  rectangleStart = coords
}

function updateRectangleSelection(coords) {
  if (!rectangleStart) return
  
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  
  // 恢复到开始绘制矩形前的状态
  if (drawingHistory.value.length > 0) {
    const imageData = drawingHistory.value[currentHistoryIndex.value]
    ctx.putImageData(imageData, 0, 0)
  }
  
  // 绘制矩形
  const width = coords.x - rectangleStart.x
  const height = coords.y - rectangleStart.y
  
  ctx.fillRect(rectangleStart.x, rectangleStart.y, width, height)
}

function finishRectangleSelection() {
  rectangleStart = null
}

function startBrushDrawing(coords) {
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  
  ctx.globalCompositeOperation = currentTool.value === 'eraser' ? 'destination-out' : 'source-over'
  ctx.lineWidth = brushSize.value
  
  ctx.beginPath()
  ctx.moveTo(coords.x, coords.y)
}

function continueBrushDrawing(coords) {
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  
  ctx.lineTo(coords.x, coords.y)
  ctx.stroke()
}

function clearMask() {
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  
  hasMask.value = false
  maskArea.value = 0
  saveState()
}

function saveState() {
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height)
  
  // 移除当前索引之后的历史
  drawingHistory.value = drawingHistory.value.slice(0, currentHistoryIndex.value + 1)
  
  // 添加新状态
  drawingHistory.value.push(imageData)
  currentHistoryIndex.value = drawingHistory.value.length - 1
  
  // 限制历史记录数量
  if (drawingHistory.value.length > 20) {
    drawingHistory.value.shift()
    currentHistoryIndex.value--
  }
  
  canUndo.value = currentHistoryIndex.value > 0
}

function undoLastAction() {
  if (currentHistoryIndex.value > 0) {
    currentHistoryIndex.value--
    const canvas = maskCanvas.value
    const ctx = canvas.getContext('2d')
    const imageData = drawingHistory.value[currentHistoryIndex.value]
    ctx.putImageData(imageData, 0, 0)
    
    updateMaskArea()
    canUndo.value = currentHistoryIndex.value > 0
  }
}

function updateMaskArea() {
  const canvas = maskCanvas.value
  const ctx = canvas.getContext('2d')
  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height)
  const data = imageData.data
  
  let maskedPixels = 0
  let totalPixels = canvas.width * canvas.height
  
  for (let i = 3; i < data.length; i += 4) {
    if (data[i] > 0) { // Alpha channel
      maskedPixels++
    }
  }
  
  maskArea.value = Math.round((maskedPixels / totalPixels) * 100)
  hasMask.value = maskedPixels > 0
}

function updateMaskOpacity() {
  const canvas = maskCanvas.value
  if (canvas) {
    canvas.style.opacity = maskOpacity.value
  }
}

// 触摸事件处理
function handleTouchStart(event) {
  startDrawing(event)
}

function handleTouchMove(event) {
  draw(event)
}

function handleTouchEnd(event) {
  stopDrawing(event)
}

// 表单相关方法
function applyTemplate(text) {
  formData.value.inpaint_instruction = text
}

function formatStrengthTooltip(value) {
  if (value <= 0.4) return `保守重绘 (${value})`
  if (value <= 0.8) return `平衡重绘 (${value})`
  return `创新重绘 (${value})`
}

function formatBlendingTooltip(value) {
  return `边缘融合: ${value}px`
}

function getStrengthDescription() {
  const strength = formData.value.inpaint_strength
  if (strength <= 0.4) {
    return '保守模式：尽量保持原有风格，变化较小'
  } else if (strength <= 0.8) {
    return '平衡模式：在保持风格的同时进行明显改变'
  } else {
    return '创新模式：允许较大的创意变化'
  }
}

function getEstimatedTime() {
  const area = maskArea.value
  if (area < 10) return '30-60秒'
  if (area < 30) return '60-90秒'
  return '90-120秒'
}

async function handleSubmit() {
  try {
    // 表单验证
    await formRef.value.validate()
    
    if (!hasMask.value) {
      ElMessage.warning('请先标记需要重绘的区域')
      return
    }
    
    submitting.value = true
    
    // 获取遮罩数据
    const canvas = maskCanvas.value
    const maskDataUrl = canvas.toDataURL('image/png')
    
    // 准备提交数据
    const submitData = {
      mask_data: maskDataUrl,
      inpaint_instruction: formData.value.inpaint_instruction.trim(),
      inpaint_strength: formData.value.inpaint_strength,
      edge_blending: formData.value.edge_blending,
      preserve_style: formData.value.preserve_style,
      enhance_details: formData.value.enhance_details,
      reference_area: formData.value.reference_area,
      mask_coordinates: {
        area_percentage: maskArea.value
      }
    }
    
    // 发送提交事件
    emit('submit', submitData)
    
  } catch (error) {
    console.error('表单验证失败:', error)
  } finally {
    submitting.value = false
  }
}

function handleReset() {
  formData.value = {
    inpaint_instruction: '',
    inpaint_strength: 0.7,
    edge_blending: 10,
    preserve_style: true,
    enhance_details: false,
    reference_area: 'adjacent'
  }
  
  clearMask()
  
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

function handleClose() {
  emit('update:visible', false)
  emit('close')
}

// 监听器
watch(() => props.visible, (newVisible) => {
  if (newVisible) {
    handleReset()
    nextTick(() => {
      if (imageLoaded.value) {
        initializeCanvas()
      }
    })
  }
})

watch(brushSize, (newSize) => {
  const canvas = maskCanvas.value
  if (canvas) {
    const ctx = canvas.getContext('2d')
    ctx.lineWidth = newSize
  }
})

watch(currentTool, (newTool) => {
  // 工具切换时的处理
  if (isDrawing.value) {
    stopDrawing({ preventDefault: () => {} })
  }
})

// 暴露方法给父组件
defineExpose({
  resetForm: handleReset
})
</script>

<style scoped>
.inpaint-dialog {
  --el-dialog-border-radius: 12px;
}

.dialog-content {
  display: flex;
  gap: 24px;
  max-height: 75vh;
  overflow-y: auto;
}

/* 画布区域 */
.canvas-section {
  flex: 1;
  min-width: 500px;
}

.canvas-header {
  margin-bottom: 16px;
}

.section-title {
  margin: 0 0 12px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.canvas-tools {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
}

.brush-size-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

.control-label {
  font-size: 12px;
  color: #606266;
}

.size-value {
  font-size: 12px;
  color: #909399;
  min-width: 30px;
}

.canvas-actions {
  display: flex;
  gap: 8px;
}

.canvas-container {
  position: relative;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
  background: #f5f7fa;
}

.canvas-wrapper {
  position: relative;
  display: inline-block;
  max-width: 100%;
}

.original-image {
  display: block;
  max-width: 100%;
  height: auto;
}

.mask-canvas,
.preview-canvas {
  position: absolute;
  top: 0;
  left: 0;
  cursor: crosshair;
  pointer-events: auto;
}

.mask-canvas {
  z-index: 2;
}

.preview-canvas {
  z-index: 1;
  pointer-events: none;
}

.canvas-status {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 12px;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  color: white;
  font-size: 12px;
}

.canvas-status > div {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-loading .el-icon {
  font-size: 14px;
}

.mask-preview-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
  padding: 8px 12px;
  background: #f8f9fa;
  border-radius: 6px;
  font-size: 12px;
}

.opacity-label {
  color: #606266;
  white-space: nowrap;
}

/* 配置区域 */
.inpaint-config-section {
  flex: 0 0 350px;
}

.instruction-tips {
  margin-top: 8px;
}

.strength-control {
  margin-bottom: 8px;
}

.strength-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.strength-description,
.blending-description {
  margin-top: 4px;
}

.quick-instructions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.advanced-options {
  margin-top: 16px;
}

.effect-preview {
  margin-top: 20px;
}

.effect-card {
  border: 1px solid #e4e7ed;
}

.effect-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.effect-content p {
  margin: 0 0 12px 0;
  color: #606266;
  line-height: 1.6;
}

.effect-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.stat-item {
  text-align: center;
  padding: 8px;
  background: #f8f9fa;
  border-radius: 4px;
}

.stat-label {
  display: block;
  font-size: 11px;
  color: #909399;
  margin-bottom: 2px;
}

.stat-value {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.cost-info {
  margin-top: 16px;
}

/* 对话框底部 */
.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-info {
  flex: 1;
}

.footer-actions {
  display: flex;
  gap: 12px;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .dialog-content {
    flex-direction: column;
    gap: 20px;
  }
  
  .canvas-section {
    min-width: auto;
  }
  
  .inpaint-config-section {
    flex: none;
  }
}

@media (max-width: 768px) {
  .canvas-tools {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
  }
  
  .brush-size-control {
    justify-content: space-between;
  }
  
  .canvas-actions {
    justify-content: center;
  }
  
  .mask-preview-controls {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  
  .effect-stats {
    grid-template-columns: 1fr;
    gap: 8px;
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
  .canvas-tools .el-radio-group {
    width: 100%;
  }
  
  .canvas-tools .el-radio-button {
    flex: 1;
  }
  
  .quick-instructions {
    justify-content: center;
  }
}

/* 画布工具样式 */
.canvas-wrapper[data-tool="brush"] .mask-canvas {
  cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20"><circle cx="10" cy="10" r="8" fill="none" stroke="red" stroke-width="2"/></svg>') 10 10, crosshair;
}

.canvas-wrapper[data-tool="eraser"] .mask-canvas {
  cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20"><rect x="2" y="6" width="16" height="8" fill="none" stroke="blue" stroke-width="2"/></svg>') 10 10, crosshair;
}

.canvas-wrapper[data-tool="rectangle"] .mask-canvas {
  cursor: crosshair;
}
</style>