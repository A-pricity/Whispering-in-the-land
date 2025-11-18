<template>
  <el-dialog
    v-model="visible"
    title="图像再生成"
    width="800px"
    top="5vh"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="regeneration-dialog"
    @close="handleClose"
  >
    <div class="dialog-content">
      <!-- 原图预览 -->
      <div class="original-image-section">
        <h4 class="section-title">原图预览</h4>
        <div class="image-preview-container">
          <img 
            :src="image.image_url" 
            :alt="image.title || '原图'"
            class="preview-image"
          />
          <div class="image-info-overlay">
            <div class="image-meta">
              <el-tag size="small" :type="getGenerationTypeColor(image.generation_type)">
                {{ getGenerationTypeLabel(image.generation_type) }}
              </el-tag>
              <el-tag size="small" effect="plain">
                {{ getStyleLabel(image.style) }}
              </el-tag>
              <span v-if="image.version > 1" class="version-info">
                v{{ image.version }}
              </span>
            </div>
            <div class="image-params">
              <span>{{ image.size }}</span>
              <span>{{ getQualityLabel(image.quality) }}</span>
              <span>{{ getProviderLabel(image.provider) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 再生成配置 -->
      <div class="regeneration-config">
        <el-form
          ref="formRef"
          :model="formData"
          :rules="formRules"
          label-width="100px"
          label-position="top"
        >
          <!-- 再生成模式选择 -->
          <el-form-item label="再生成模式" prop="regeneration_mode">
            <el-radio-group v-model="formData.regeneration_mode" @change="handleModeChange">
              <el-radio label="full" class="mode-radio">
                <div class="mode-option">
                  <div class="mode-title">完全重新生成</div>
                  <div class="mode-description">
                    基于新的调整指令重新生成图像，可能产生完全不同的效果
                  </div>
                </div>
              </el-radio>
              <el-radio label="refine" class="mode-radio" :disabled="!canRefine">
                <div class="mode-option">
                  <div class="mode-title">
                    微调优化
                    <el-tag v-if="!canRefine" size="small" type="info">需要支持的服务商</el-tag>
                  </div>
                  <div class="mode-description">
                    保持原图整体风格，只进行细微调整（色彩、构图、细节等）
                  </div>
                </div>
              </el-radio>
              <el-radio label="inpaint" class="mode-radio" :disabled="!canInpaint">
                <div class="mode-option">
                  <div class="mode-title">
                    局部重绘
                    <el-tag v-if="!canInpaint" size="small" type="info">仅OpenAI支持</el-tag>
                  </div>
                  <div class="mode-description">
                    只修改图像的特定区域，其他部分保持不变
                  </div>
                </div>
              </el-radio>
            </el-radio-group>
          </el-form-item>

          <!-- 调整指令 -->
          <el-form-item 
            :label="getInstructionLabel()" 
            prop="adjustment_instruction"
          >
            <el-input
              v-model="formData.adjustment_instruction"
              type="textarea"
              :rows="4"
              :placeholder="getInstructionPlaceholder()"
              show-word-limit
              maxlength="500"
            />
            <div class="instruction-tips">
              <el-alert
                :title="getInstructionTips()"
                type="info"
                :show-icon="false"
                :closable="false"
              />
            </div>
          </el-form-item>

          <!-- 参数调整（仅完全重新生成模式） -->
          <div v-if="formData.regeneration_mode === 'full'" class="parameter-section">
            <h5 class="subsection-title">参数调整（可选）</h5>
            
            <el-row :gutter="16">
              <!-- 艺术风格 -->
              <el-col :span="12">
                <el-form-item label="艺术风格">
                  <el-select 
                    v-model="formData.style" 
                    placeholder="保持原风格"
                    clearable
                  >
                    <el-option label="保持原风格" value="" />
                    <el-option label="水墨画" value="ink_wash" />
                    <el-option label="工笔画" value="gongbi" />
                    <el-option label="油画" value="oil_painting" />
                    <el-option label="现代插画" value="modern_illustration" />
                    <el-option label="水彩画" value="watercolor" />
                  </el-select>
                </el-form-item>
              </el-col>

              <!-- 图像尺寸 -->
              <el-col :span="12">
                <el-form-item label="图像尺寸">
                  <el-select 
                    v-model="formData.size" 
                    placeholder="保持原尺寸"
                    clearable
                  >
                    <el-option label="保持原尺寸" value="" />
                    <el-option label="方形 (1024×1024)" value="1024x1024" />
                    <el-option label="横向 (1792×1024)" value="1792x1024" />
                    <el-option label="纵向 (1024×1792)" value="1024x1792" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="16">
              <!-- 图像质量 -->
              <el-col :span="12">
                <el-form-item label="图像质量">
                  <el-select 
                    v-model="formData.quality" 
                    placeholder="保持原质量"
                    clearable
                  >
                    <el-option label="保持原质量" value="" />
                    <el-option label="标准" value="standard" />
                    <el-option label="高清" value="hd" />
                  </el-select>
                </el-form-item>
              </el-col>

              <!-- AI服务商 -->
              <el-col :span="12">
                <el-form-item label="AI服务商">
                  <el-select 
                    v-model="formData.provider" 
                    placeholder="保持原服务商"
                    clearable
                  >
                    <el-option label="保持原服务商" value="" />
                    <el-option 
                      v-for="provider in availableProviders"
                      :key="provider.value"
                      :label="provider.label"
                      :value="provider.value"
                      :disabled="!provider.available"
                    >
                      <span>{{ provider.label }}</span>
                      <span v-if="!provider.available" class="provider-status">
                        (未配置)
                      </span>
                    </el-option>
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
          </div>

          <!-- 微调参数（仅微调模式） -->
          <div v-if="formData.regeneration_mode === 'refine'" class="refine-section">
            <h5 class="subsection-title">微调参数</h5>
            
            <el-form-item label="微调类型" prop="refinement_type">
              <el-select v-model="formData.refinement_type" placeholder="选择微调类型">
                <el-option label="调整色彩" value="adjust_color" />
                <el-option label="调整构图" value="adjust_composition" />
                <el-option label="调整细节" value="adjust_detail" />
                <el-option label="调整光影" value="adjust_lighting" />
                <el-option label="调整氛围" value="adjust_atmosphere" />
              </el-select>
            </el-form-item>

            <el-form-item label="微调强度" prop="refinement_strength">
              <div class="strength-slider">
                <el-slider
                  v-model="formData.refinement_strength"
                  :min="0.1"
                  :max="1.0"
                  :step="0.1"
                  :format-tooltip="formatStrengthTooltip"
                  show-stops
                />
                <div class="strength-labels">
                  <span>轻微</span>
                  <span>适中</span>
                  <span>强烈</span>
                </div>
              </div>
            </el-form-item>
          </div>

          <!-- 预计消耗提示 -->
          <div class="cost-estimation">
            <el-alert
              :title="getCostEstimation()"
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
            再生成将创建新版本，原图像将保留在版本历史中
          </el-text>
        </div>
        <div class="footer-actions">
          <el-button @click="handleClose">取消</el-button>
          <el-button 
            type="primary" 
            @click="handleSubmit"
            :loading="submitting"
            :disabled="!canSubmit"
          >
            {{ getSubmitButtonText() }}
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  image: {
    type: Object,
    required: true
  },
  availableProviders: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:visible', 'submit', 'close'])

// 表单引用
const formRef = ref()

// 表单数据
const formData = ref({
  regeneration_mode: 'full',
  adjustment_instruction: '',
  style: '',
  size: '',
  quality: '',
  provider: '',
  refinement_type: '',
  refinement_strength: 0.7
})

// 表单验证规则
const formRules = {
  adjustment_instruction: [
    { required: true, message: '请输入调整指令', trigger: 'blur' },
    { min: 5, message: '调整指令至少需要5个字符', trigger: 'blur' }
  ],
  refinement_type: [
    { 
      required: true, 
      message: '请选择微调类型', 
      trigger: 'change',
      validator: (rule, value, callback) => {
        if (formData.value.regeneration_mode === 'refine' && !value) {
          callback(new Error('请选择微调类型'))
        } else {
          callback()
        }
      }
    }
  ]
}

// 组件状态
const submitting = ref(false)

// 计算属性
const canRefine = computed(() => {
  return ['openai', 'zhipu'].includes(props.image.provider)
})

const canInpaint = computed(() => {
  return props.image.provider === 'openai'
})

const canSubmit = computed(() => {
  return formData.value.adjustment_instruction.trim().length >= 5 &&
         (formData.value.regeneration_mode !== 'refine' || formData.value.refinement_type)
})

// 方法
function handleModeChange(mode) {
  // 清除其他模式的参数
  if (mode !== 'refine') {
    formData.value.refinement_type = ''
    formData.value.refinement_strength = 0.7
  }
  
  // 更新调整指令的占位符提示
  if (mode === 'refine' && !formData.value.adjustment_instruction) {
    formData.value.adjustment_instruction = ''
  }
}

function getInstructionLabel() {
  const labels = {
    full: '调整指令',
    refine: '微调指令',
    inpaint: '重绘指令'
  }
  return labels[formData.value.regeneration_mode] || '调整指令'
}

function getInstructionPlaceholder() {
  const placeholders = {
    full: '描述您希望如何调整图像，例如：增加色彩饱和度，改变画面构图为近景，添加更多细节...',
    refine: '描述具体的微调要求，例如：让月光更明亮一些，增强画面的层次感...',
    inpaint: '描述需要重绘区域的内容，例如：将这个区域的山改为更高耸的山峰...'
  }
  return placeholders[formData.value.regeneration_mode] || ''
}

function getInstructionTips() {
  const tips = {
    full: '💡 提示：详细描述期望的变化，AI会基于您的指令重新生成图像',
    refine: '💡 提示：微调会保持原图整体风格，只进行细微调整',
    inpaint: '💡 提示：局部重绘需要先标记要修改的区域，然后描述新内容'
  }
  return tips[formData.value.regeneration_mode] || ''
}

function getCostEstimation() {
  const costs = {
    full: '完全重新生成将消耗1次生成配额',
    refine: '微调优化将消耗0.5次生成配额',
    inpaint: '局部重绘将消耗0.7次生成配额'
  }
  return costs[formData.value.regeneration_mode] || ''
}

function getSubmitButtonText() {
  const texts = {
    full: '重新生成',
    refine: '开始微调',
    inpaint: '局部重绘'
  }
  return texts[formData.value.regeneration_mode] || '开始生成'
}

function formatStrengthTooltip(value) {
  if (value <= 0.3) return '轻微调整'
  if (value <= 0.7) return '适中调整'
  return '强烈调整'
}

async function handleSubmit() {
  try {
    // 表单验证
    await formRef.value.validate()
    
    submitting.value = true
    
    // 准备提交数据
    const submitData = {
      regeneration_mode: formData.value.regeneration_mode,
      adjustment_instruction: formData.value.adjustment_instruction.trim()
    }
    
    // 添加模式特定的参数
    if (formData.value.regeneration_mode === 'full') {
      if (formData.value.style) submitData.style = formData.value.style
      if (formData.value.size) submitData.size = formData.value.size
      if (formData.value.quality) submitData.quality = formData.value.quality
      if (formData.value.provider) submitData.provider = formData.value.provider
    } else if (formData.value.regeneration_mode === 'refine') {
      submitData.refinement_type = formData.value.refinement_type
      submitData.refinement_strength = formData.value.refinement_strength
    }
    
    // 发送提交事件
    emit('submit', submitData)
    
  } catch (error) {
    console.error('表单验证失败:', error)
  } finally {
    submitting.value = false
  }
}

function handleClose() {
  emit('update:visible', false)
  emit('close')
}

function resetForm() {
  formData.value = {
    regeneration_mode: 'full',
    adjustment_instruction: '',
    style: '',
    size: '',
    quality: '',
    provider: '',
    refinement_type: '',
    refinement_strength: 0.7
  }
  
  if (formRef.value) {
    formRef.value.clearValidate()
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

// 监听器
watch(() => props.visible, (newVisible) => {
  if (newVisible) {
    resetForm()
  }
})

// 暴露方法给父组件
defineExpose({
  resetForm
})
</script>

<style scoped>
.regeneration-dialog {
  --el-dialog-border-radius: 12px;
}

.dialog-content {
  display: flex;
  gap: 24px;
}

/* 原图预览区域 */
.original-image-section {
  flex: 0 0 300px;
}

.section-title {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.image-preview-container {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.preview-image {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
}

.image-info-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  padding: 16px 12px 12px;
  color: white;
}

.image-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.version-info {
  color: #e6e8eb;
  font-size: 12px;
}

.image-params {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  opacity: 0.9;
}

/* 再生成配置区域 */
.regeneration-config {
  flex: 1;
}

.mode-radio {
  display: block;
  margin-bottom: 16px;
  padding: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.mode-radio:hover {
  border-color: #409eff;
  background: #f0f9ff;
}

.mode-radio.is-checked {
  border-color: #409eff;
  background: #f0f9ff;
}

.mode-option {
  margin-left: 24px;
}

.mode-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.mode-description {
  color: #606266;
  font-size: 13px;
  line-height: 1.4;
}

.instruction-tips {
  margin-top: 8px;
}

.parameter-section,
.refine-section {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid #f0f2f5;
}

.subsection-title {
  margin: 0 0 16px 0;
  font-size: 14px;
  font-weight: 500;
  color: #606266;
}

.provider-status {
  color: #f56c6c;
  font-size: 12px;
}

.strength-slider {
  width: 100%;
}

.strength-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.cost-estimation {
  margin-top: 20px;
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
@media (max-width: 768px) {
  .dialog-content {
    flex-direction: column;
    gap: 20px;
  }
  
  .original-image-section {
    flex: none;
  }
  
  .image-preview-container {
    max-width: 200px;
    margin: 0 auto;
  }
  
  .mode-option {
    margin-left: 20px;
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
  .image-params {
    flex-direction: column;
    gap: 4px;
  }
  
  .mode-radio {
    padding: 12px;
  }
  
  .mode-option {
    margin-left: 16px;
  }
  
  .mode-title {
    font-size: 14px;
  }
  
  .mode-description {
    font-size: 12px;
  }
}
</style>