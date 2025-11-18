<template>
  <el-dialog
    v-model="visible"
    title="图像微调"
    width="900px"
    top="3vh"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="refinement-dialog"
    @close="handleClose"
  >
    <div class="dialog-content">
      <!-- 原图预览区域 -->
      <div class="image-preview-section">
        <h4 class="section-title">原图预览</h4>
        <div class="preview-container">
          <div class="image-wrapper">
            <img 
              :src="image.image_url" 
              :alt="image.title || '原图'"
              class="preview-image"
            />
            <div class="image-overlay">
              <div class="image-info">
                <div class="image-meta">
                  <el-tag size="small" :type="getGenerationTypeColor(image.generation_type)">
                    {{ getGenerationTypeLabel(image.generation_type) }}
                  </el-tag>
                  <el-tag size="small" effect="plain">
                    {{ getStyleLabel(image.style) }}
                  </el-tag>
                </div>
                <div class="image-params">
                  <span>{{ image.size }}</span>
                  <span>{{ getProviderLabel(image.provider) }}</span>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 预览操作 -->
          <div class="preview-actions">
            <el-button size="small" @click="handleZoomIn">
              <el-icon><ZoomIn /></el-icon>
              放大查看
            </el-button>
          </div>
        </div>
      </div>

      <!-- 微调配置区域 -->
      <div class="refinement-config-section">
        <h4 class="section-title">微调配置</h4>
        
        <el-form
          ref="formRef"
          :model="formData"
          :rules="formRules"
          label-width="80px"
          label-position="top"
        >
          <!-- 微调类型选择 -->
          <el-form-item label="微调类型" prop="refinement_type">
            <div class="refinement-types">
              <div
                v-for="type in refinementTypes"
                :key="type.value"
                class="type-card"
                :class="{ 'selected': formData.refinement_type === type.value }"
                @click="selectRefinementType(type.value)"
              >
                <div class="type-icon">
                  <el-icon :size="24">
                    <component :is="type.icon" />
                  </el-icon>
                </div>
                <div class="type-content">
                  <div class="type-title">{{ type.label }}</div>
                  <div class="type-description">{{ type.description }}</div>
                </div>
                <div class="type-examples">
                  <el-tag
                    v-for="example in type.examples"
                    :key="example"
                    size="small"
                    effect="light"
                    @click.stop="applyExample(example)"
                  >
                    {{ example }}
                  </el-tag>
                </div>
              </div>
            </div>
          </el-form-item>

          <!-- 微调指令 -->
          <el-form-item label="微调指令" prop="refinement_instruction">
            <el-input
              v-model="formData.refinement_instruction"
              type="textarea"
              :rows="4"
              :placeholder="getRefinementPlaceholder()"
              show-word-limit
              maxlength="300"
            />
            <div class="instruction-suggestions">
              <div class="suggestions-title">常用指令：</div>
              <div class="suggestions-list">
                <el-button
                  v-for="suggestion in getCurrentSuggestions()"
                  :key="suggestion"
                  size="small"
                  type="info"
                  plain
                  @click="applySuggestion(suggestion)"
                >
                  {{ suggestion }}
                </el-button>
              </div>
            </div>
          </el-form-item>

          <!-- 微调强度 -->
          <el-form-item label="微调强度" prop="strength">
            <div class="strength-control">
              <div class="strength-slider-container">
                <el-slider
                  v-model="formData.strength"
                  :min="0.1"
                  :max="1.0"
                  :step="0.1"
                  :format-tooltip="formatStrengthTooltip"
                  show-stops
                  @change="handleStrengthChange"
                />
                <div class="strength-labels">
                  <span>轻微 (0.1)</span>
                  <span>适中 (0.5)</span>
                  <span>强烈 (1.0)</span>
                </div>
              </div>
              <div class="strength-presets">
                <el-button-group>
                  <el-button
                    size="small"
                    :type="formData.strength === 0.3 ? 'primary' : 'default'"
                    @click="setStrength(0.3)"
                  >
                    轻微
                  </el-button>
                  <el-button
                    size="small"
                    :type="formData.strength === 0.7 ? 'primary' : 'default'"
                    @click="setStrength(0.7)"
                  >
                    适中
                  </el-button>
                  <el-button
                    size="small"
                    :type="formData.strength === 1.0 ? 'primary' : 'default'"
                    @click="setStrength(1.0)"
                  >
                    强烈
                  </el-button>
                </el-button-group>
              </div>
            </div>
            <div class="strength-description">
              <el-alert
                :title="getStrengthDescription()"
                type="info"
                :show-icon="false"
                :closable="false"
              />
            </div>
          </el-form-item>

          <!-- 高级选项 -->
          <el-collapse v-model="advancedOptionsVisible" class="advanced-options">
            <el-collapse-item title="高级选项" name="advanced">
              <el-row :gutter="16">
                <el-col :span="12">
                  <el-form-item label="保持区域">
                    <el-select 
                      v-model="formData.preserve_areas" 
                      multiple
                      placeholder="选择要保持不变的区域"
                    >
                      <el-option label="人物面部" value="faces" />
                      <el-option label="文字内容" value="text" />
                      <el-option label="主要物体" value="main_objects" />
                      <el-option label="背景" value="background" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="风格一致性">
                    <el-slider
                      v-model="formData.style_consistency"
                      :min="0.5"
                      :max="1.0"
                      :step="0.1"
                      :format-tooltip="formatConsistencyTooltip"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-collapse-item>
          </el-collapse>

          <!-- 预计效果说明 -->
          <div class="effect-preview">
            <el-card class="effect-card" shadow="never">
              <template #header>
                <div class="effect-header">
                  <el-icon><View /></el-icon>
                  <span>预计效果</span>
                </div>
              </template>
              <div class="effect-content">
                <p>{{ getEffectDescription() }}</p>
                <div class="effect-tips">
                  <el-icon><InfoFilled /></el-icon>
                  <span>{{ getEffectTips() }}</span>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 成本提示 -->
          <div class="cost-info">
            <el-alert
              title="微调将消耗 0.5 次生成配额，比完全重新生成更节省"
              type="success"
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
            微调会保持原图整体风格，创建新版本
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
            开始微调
          </el-button>
        </div>
      </div>
    </template>

    <!-- 图像放大预览对话框 -->
    <el-dialog
      v-model="showImagePreview"
      title="图像预览"
      width="80%"
      top="5vh"
      class="image-preview-dialog"
    >
      <div class="full-image-container">
        <img 
          :src="image.image_url" 
          :alt="image.title || '原图'"
          class="full-preview-image"
        />
      </div>
    </el-dialog>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ZoomIn,
  View,
  InfoFilled,
  Brush,
  Picture,
  Sunny,
  MagicStick,
  Wind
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

// 表单引用
const formRef = ref()

// 组件状态
const submitting = ref(false)
const showImagePreview = ref(false)
const advancedOptionsVisible = ref([])

// 表单数据
const formData = ref({
  refinement_type: '',
  refinement_instruction: '',
  strength: 0.7,
  preserve_areas: [],
  style_consistency: 0.8
})

// 表单验证规则
const formRules = {
  refinement_type: [
    { required: true, message: '请选择微调类型', trigger: 'change' }
  ],
  refinement_instruction: [
    { required: true, message: '请输入微调指令', trigger: 'blur' },
    { min: 3, message: '微调指令至少需要3个字符', trigger: 'blur' }
  ]
}

// 微调类型配置
const refinementTypes = [
  {
    value: 'adjust_color',
    label: '调整色彩',
    icon: 'Sunny',
    description: '调整图像的色彩饱和度、色调、明暗等',
    examples: ['增强色彩', '柔和色调', '暖色调'],
    suggestions: [
      '增加色彩饱和度',
      '调整为暖色调',
      '降低亮度',
      '增强对比度',
      '柔化色彩过渡'
    ]
  },
  {
    value: 'adjust_composition',
    label: '调整构图',
    icon: 'Picture',
    description: '调整画面布局、视角、景深等构图元素',
    examples: ['近景', '远景', '居中构图'],
    suggestions: [
      '调整为近景构图',
      '增加景深效果',
      '居中主体',
      '添加前景元素',
      '调整视角高度'
    ]
  },
  {
    value: 'adjust_detail',
    label: '调整细节',
    icon: 'MagicStick',
    description: '增强或减少图像细节，调整纹理清晰度',
    examples: ['增加细节', '简化细节', '纹理增强'],
    suggestions: [
      '增加更多细节',
      '简化背景细节',
      '增强纹理效果',
      '柔化边缘',
      '突出主体细节'
    ]
  },
  {
    value: 'adjust_lighting',
    label: '调整光影',
    icon: 'Sunny',
    description: '调整光线方向、强度和阴影效果',
    examples: ['柔和光线', '戏剧光效', '自然光'],
    suggestions: [
      '增强光影对比',
      '柔化光线效果',
      '调整光源方向',
      '增加阴影层次',
      '营造戏剧光效'
    ]
  },
  {
    value: 'adjust_atmosphere',
    label: '调整氛围',
    icon: 'Wind',
    description: '调整画面整体氛围和情感表达',
    examples: ['宁静氛围', '神秘感', '温馨感'],
    suggestions: [
      '营造宁静氛围',
      '增加神秘感',
      '温馨化处理',
      '增强诗意感',
      '调整情感色调'
    ]
  }
]

// 计算属性
const canSubmit = computed(() => {
  return formData.value.refinement_type &&
         formData.value.refinement_instruction.trim().length >= 3
})

// 方法
function selectRefinementType(type) {
  formData.value.refinement_type = type
  
  // 清空之前的指令，让用户重新输入
  if (formData.value.refinement_instruction) {
    formData.value.refinement_instruction = ''
  }
}

function getRefinementPlaceholder() {
  const type = refinementTypes.find(t => t.value === formData.value.refinement_type)
  if (!type) return '请先选择微调类型'
  
  return `描述具体的${type.label}要求，例如：${type.suggestions[0]}...`
}

function getCurrentSuggestions() {
  const type = refinementTypes.find(t => t.value === formData.value.refinement_type)
  return type ? type.suggestions : []
}

function applySuggestion(suggestion) {
  if (formData.value.refinement_instruction) {
    formData.value.refinement_instruction += '，' + suggestion
  } else {
    formData.value.refinement_instruction = suggestion
  }
}

function applyExample(example) {
  formData.value.refinement_instruction = example
}

function handleStrengthChange(value) {
  // 可以在这里添加强度变化的逻辑
}

function setStrength(value) {
  formData.value.strength = value
}

function formatStrengthTooltip(value) {
  if (value <= 0.3) return `轻微调整 (${value})`
  if (value <= 0.7) return `适中调整 (${value})`
  return `强烈调整 (${value})`
}

function formatConsistencyTooltip(value) {
  return `风格一致性: ${Math.round(value * 100)}%`
}

function getStrengthDescription() {
  const strength = formData.value.strength
  if (strength <= 0.3) {
    return '轻微调整：保持原图95%以上的特征，只进行细微优化'
  } else if (strength <= 0.7) {
    return '适中调整：保持原图80%以上的特征，进行明显但不过度的改进'
  } else {
    return '强烈调整：保持原图60%以上的特征，进行较大幅度的改变'
  }
}

function getEffectDescription() {
  const type = refinementTypes.find(t => t.value === formData.value.refinement_type)
  if (!type) return '请选择微调类型以查看预计效果'
  
  const strength = formData.value.strength
  const strengthText = strength <= 0.3 ? '轻微' : strength <= 0.7 ? '适中' : '明显'
  
  return `将对图像进行${strengthText}的${type.label}，${type.description}。原图的整体风格和主要元素将保持不变。`
}

function getEffectTips() {
  return '微调是保守的调整方式，如果需要大幅改变，建议使用"完全重新生成"功能'
}

function handleZoomIn() {
  showImagePreview.value = true
}

async function handleSubmit() {
  try {
    // 表单验证
    await formRef.value.validate()
    
    submitting.value = true
    
    // 准备提交数据
    const submitData = {
      refinement_type: formData.value.refinement_type,
      refinement_instruction: formData.value.refinement_instruction.trim(),
      strength: formData.value.strength,
      preserve_areas: formData.value.preserve_areas,
      style_consistency: formData.value.style_consistency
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
    refinement_type: '',
    refinement_instruction: '',
    strength: 0.7,
    preserve_areas: [],
    style_consistency: 0.8
  }
  
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

function handleClose() {
  emit('update:visible', false)
  emit('close')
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
    handleReset()
  }
})

// 暴露方法给父组件
defineExpose({
  resetForm: handleReset
})
</script>

<style scoped>
.refinement-dialog {
  --el-dialog-border-radius: 12px;
}

.dialog-content {
  display: flex;
  gap: 24px;
  max-height: 70vh;
  overflow-y: auto;
}

/* 原图预览区域 */
.image-preview-section {
  flex: 0 0 320px;
}

.section-title {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.preview-container {
  position: sticky;
  top: 0;
}

.image-wrapper {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  margin-bottom: 12px;
}

.preview-image {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
}

.image-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  padding: 16px 12px 12px;
  color: white;
}

.image-info {
  font-size: 12px;
}

.image-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.image-params {
  display: flex;
  justify-content: space-between;
  opacity: 0.9;
}

.preview-actions {
  text-align: center;
}

/* 微调配置区域 */
.refinement-config-section {
  flex: 1;
}

.refinement-types {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

.type-card {
  padding: 16px;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  background: #fafafa;
}

.type-card:hover {
  border-color: #409eff;
  background: #f0f9ff;
}

.type-card.selected {
  border-color: #409eff;
  background: #f0f9ff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.2);
}

.type-card .type-icon {
  float: left;
  margin-right: 12px;
  color: #409eff;
}

.type-content {
  overflow: hidden;
  margin-bottom: 8px;
}

.type-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
}

.type-description {
  color: #606266;
  font-size: 13px;
  line-height: 1.4;
}

.type-examples {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.type-examples .el-tag {
  cursor: pointer;
  transition: all 0.2s ease;
}

.type-examples .el-tag:hover {
  background: #409eff;
  color: white;
}

.instruction-suggestions {
  margin-top: 8px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
}

.suggestions-title {
  font-size: 12px;
  color: #606266;
  margin-bottom: 8px;
}

.suggestions-list {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.strength-control {
  display: flex;
  gap: 16px;
  align-items: center;
}

.strength-slider-container {
  flex: 1;
}

.strength-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.strength-presets {
  flex-shrink: 0;
}

.strength-description {
  margin-top: 8px;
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

.effect-tips {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 12px;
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

/* 图像预览对话框 */
.image-preview-dialog {
  --el-dialog-border-radius: 12px;
}

.full-image-container {
  display: flex;
  justify-content: center;
  align-items: center;
  max-height: 70vh;
  overflow: hidden;
}

.full-preview-image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 8px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .dialog-content {
    flex-direction: column;
    gap: 20px;
  }
  
  .image-preview-section {
    flex: none;
  }
  
  .preview-container {
    position: static;
  }
  
  .image-wrapper {
    max-width: 250px;
    margin: 0 auto 12px;
  }
  
  .strength-control {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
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
  .type-card {
    padding: 12px;
  }
  
  .type-card .type-icon {
    float: none;
    display: block;
    margin: 0 0 8px 0;
    text-align: center;
  }
  
  .type-content {
    text-align: center;
  }
  
  .suggestions-list {
    justify-content: center;
  }
  
  .image-params {
    flex-direction: column;
    gap: 4px;
  }
}
</style>