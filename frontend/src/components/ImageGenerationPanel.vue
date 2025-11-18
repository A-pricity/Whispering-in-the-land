<template>
  <div class="image-generation-panel">
    <el-card class="generation-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <h3 class="card-title">
            <el-icon><Picture /></el-icon>
            诗词意境图像生成
          </h3>
          <el-tag v-if="poetry" type="info">{{ poetry.title }}</el-tag>
        </div>
      </template>

      <!-- 诗词信息展示 -->
      <div v-if="poetry" class="poetry-info-section">
        <h4 class="section-title">诗词信息</h4>
        <div class="poetry-display">
          <div class="poetry-meta">
            <span class="poetry-title">{{ poetry.title }}</span>
            <span class="poetry-author">{{ poetry.author }}</span>
            <el-tag size="small">{{ poetry.dynasty || '未知' }}</el-tag>
          </div>
          <div class="poetry-content">{{ poetry.content }}</div>
        </div>
      </div>

      <el-divider />

      <!-- 生成参数配置 -->
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
        label-position="left"
      >
        <!-- 生成类型选择 -->
        <el-form-item label="生成类型" prop="generation_type" required>
          <el-radio-group v-model="formData.generation_type" @change="onGenerationTypeChange">
            <el-radio-button
              v-for="(label, value) in IMAGE_GENERATION_TYPE_LABELS"
              :key="value"
              :value="value"
            >
              {{ label }}
            </el-radio-button>
          </el-radio-group>
          <div class="form-help-text">
            <span v-if="formData.generation_type === 'teacher_teaching'">
              为教学场景生成标准化的意境图像
            </span>
            <span v-else-if="formData.generation_type === 'student_creative'">
              根据个人理解创作个性化意境图像
            </span>
            <span v-else-if="formData.generation_type === 'knowledge_fusion'">
              融合诗词知识点的教学辅助图像
            </span>
          </div>
        </el-form-item>

        <!-- 用户描述输入 -->
        <el-form-item 
          :label="formData.generation_type === 'student_creative' ? '创作描述' : '补充描述'"
          prop="user_description"
        >
          <el-input
            v-model="formData.user_description"
            type="textarea"
            :rows="3"
            :placeholder="getDescriptionPlaceholder()"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>

        <!-- 知识点选择（知识融合模式） -->
        <el-form-item 
          v-if="formData.generation_type === 'knowledge_fusion'"
          label="融合知识点"
          prop="knowledge_points"
        >
          <div class="knowledge-points-section">
            <div class="knowledge-category" v-for="(label, type) in KNOWLEDGE_POINT_TYPE_LABELS" :key="type">
              <div class="category-header">
                <el-icon><Collection /></el-icon>
                <span>{{ label }}</span>
              </div>
              <el-checkbox-group v-model="formData.knowledge_points">
                <el-checkbox
                  v-for="point in getKnowledgePointsByType(type)"
                  :key="`${type}:${point}`"
                  :value="`${type}:${point}`"
                >
                  {{ point }}
                </el-checkbox>
              </el-checkbox-group>
            </div>
          </div>
        </el-form-item>

        <!-- 艺术风格选择 -->
        <el-form-item label="艺术风格" prop="style" required>
          <el-select v-model="formData.style" placeholder="选择艺术风格" style="width: 100%">
            <el-option
              v-for="(label, value) in IMAGE_STYLE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            >
              <div class="style-option">
                <span class="style-name">{{ label }}</span>
                <span class="style-desc">{{ getStyleDescription(value) }}</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- 图像参数配置 -->
        <el-form-item label="图像尺寸" prop="size" required>
          <el-radio-group v-model="formData.size">
            <el-radio
              v-for="(label, value) in IMAGE_SIZE_LABELS"
              :key="value"
              :value="value"
            >
              {{ label }}
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="图像质量" prop="quality" required>
          <el-radio-group v-model="formData.quality">
            <el-radio
              v-for="(label, value) in IMAGE_QUALITY_LABELS"
              :key="value"
              :value="value"
            >
              {{ label }}
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- AI服务商选择 -->
        <el-form-item label="AI服务商" prop="provider" required>
          <el-select 
            v-model="formData.provider" 
            placeholder="选择AI服务商" 
            style="width: 100%"
            @change="onProviderChange"
          >
            <el-option
              v-for="provider in availableProviders"
              :key="provider.value"
              :label="provider.label"
              :value="provider.value"
              :disabled="!provider.enabled"
            >
              <div class="provider-option">
                <span class="provider-name">{{ provider.label }}</span>
                <el-tag v-if="!provider.enabled" type="warning" size="small">未配置</el-tag>
                <el-tag v-else-if="provider.recommended" type="success" size="small">推荐</el-tag>
              </div>
            </el-option>
          </el-select>
          <div v-if="!hasConfiguredProvider" class="form-help-text warning">
            <el-icon><Warning /></el-icon>
            请先在 <router-link to="/api-keys">API密钥管理</router-link> 中配置图像生成服务
          </div>
        </el-form-item>

        <!-- 操作按钮 -->
        <el-form-item>
          <div class="action-buttons">
            <el-button 
              type="primary" 
              size="large"
              :loading="generating"
              :disabled="!canGenerate"
              @click="handleGenerate"
            >
              <el-icon v-if="!generating"><Picture /></el-icon>
              {{ generating ? '生成中...' : '开始生成' }}
            </el-button>
            <el-button size="large" @click="handleReset">
              <el-icon><Refresh /></el-icon>
              重置参数
            </el-button>
          </div>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { 
  Picture, 
  Collection, 
  Warning, 
  Refresh 
} from '@element-plus/icons-vue'
import {
  IMAGE_GENERATION_TYPE_LABELS,
  IMAGE_STYLE_LABELS,
  IMAGE_SIZE_LABELS,
  IMAGE_QUALITY_LABELS,
  KNOWLEDGE_POINT_TYPE_LABELS,
  AI_PROVIDER_LABELS
} from '@/utils/constants'
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const props = defineProps({
  poetry: {
    type: Object,
    required: true
  },
  generating: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['generate', 'reset'])

// 表单引用
const formRef = ref()

// 表单数据
const formData = ref({
  generation_type: 'teacher_teaching',
  user_description: '',
  knowledge_points: [],
  style: 'ink_wash',
  size: '1024x1024',
  quality: 'standard',
  provider: ''
})

// 表单验证规则
const formRules = {
  generation_type: [
    { required: true, message: '请选择生成类型', trigger: 'change' }
  ],
  style: [
    { required: true, message: '请选择艺术风格', trigger: 'change' }
  ],
  size: [
    { required: true, message: '请选择图像尺寸', trigger: 'change' }
  ],
  quality: [
    { required: true, message: '请选择图像质量', trigger: 'change' }
  ],
  provider: [
    { required: true, message: '请选择AI服务商', trigger: 'change' }
  ]
}

// API密钥检查
const { checkApiKeys, getConfiguredProviders } = useApiKeyCheck()

// 可用的服务商
const availableProviders = ref([])

// 是否有已配置的服务商
const hasConfiguredProvider = computed(() => {
  return availableProviders.value.some(p => p.enabled)
})

// 是否可以生成
const canGenerate = computed(() => {
  return !props.generating && 
         formData.value.provider && 
         hasConfiguredProvider.value &&
         props.poetry
})

// 获取描述占位符文本
function getDescriptionPlaceholder() {
  switch (formData.value.generation_type) {
    case 'teacher_teaching':
      return '可以补充描述希望强调的意境特点，如"突出月光的清冷感"...'
    case 'student_creative':
      return '描述你对这首诗的理解和想象，如"我觉得诗人此时的心情是..."'
    case 'knowledge_fusion':
      return '可以补充描述希望如何展现选中的知识点...'
    default:
      return '请输入描述...'
  }
}

// 获取风格描述
function getStyleDescription(style) {
  const descriptions = {
    ink_wash: '传统中国水墨画风格，意境深远',
    gongbi: '工笔画风格，细腻精致',
    oil_painting: '西方油画风格，色彩丰富',
    modern_illustration: '现代插画风格，时尚简约',
    watercolor: '水彩画风格，清新淡雅'
  }
  return descriptions[style] || ''
}

// 根据类型获取知识点
function getKnowledgePointsByType(type) {
  // 这里应该根据诗词内容动态生成知识点
  // 暂时使用示例数据
  const knowledgePoints = {
    imagery: ['月', '床', '霜', '故乡'],
    emotion: ['思乡', '孤独', '怀念'],
    background: ['唐代', '夜晚', '客居'],
    technique: ['借景抒情', '对比', '想象'],
    theme: ['思乡之情', '游子心境']
  }
  return knowledgePoints[type] || []
}

// 生成类型改变处理
function onGenerationTypeChange(value) {
  if (value !== 'knowledge_fusion') {
    formData.value.knowledge_points = []
  }
}

// 服务商改变处理
function onProviderChange(value) {
  console.log('Selected provider:', value)
}

// 处理生成
async function handleGenerate() {
  try {
    // 表单验证
    const valid = await formRef.value.validate()
    if (!valid) return

    // 知识融合模式需要选择知识点
    if (formData.value.generation_type === 'knowledge_fusion' && 
        formData.value.knowledge_points.length === 0) {
      ElMessage.warning('知识融合模式请至少选择一个知识点')
      return
    }

    // 发送生成请求
    emit('generate', {
      poetry_id: props.poetry.id,
      ...formData.value
    })
  } catch (error) {
    console.error('Form validation failed:', error)
  }
}

// 重置表单
function handleReset() {
  formData.value = {
    generation_type: 'teacher_teaching',
    user_description: '',
    knowledge_points: [],
    style: 'ink_wash',
    size: '1024x1024',
    quality: 'standard',
    provider: formData.value.provider // 保持服务商选择
  }
  emit('reset')
}

// 检查可用服务商
async function checkAvailableProviders() {
  try {
    const configuredProviders = await getConfiguredProviders('image_generation')
    
    availableProviders.value = [
      {
        value: 'modelscope',
        label: AI_PROVIDER_LABELS.modelscope,
        enabled: configuredProviders.includes('modelscope'),
        recommended: true
      },
      {
        value: 'zhipu',
        label: AI_PROVIDER_LABELS.zhipu,
        enabled: configuredProviders.includes('zhipu'),
        recommended: false
      },
      {
        value: 'openai',
        label: AI_PROVIDER_LABELS.openai,
        enabled: configuredProviders.includes('openai'),
        recommended: false
      }
    ]

    // 自动选择第一个可用的服务商
    if (!formData.value.provider && hasConfiguredProvider.value) {
      const firstEnabled = availableProviders.value.find(p => p.enabled)
      if (firstEnabled) {
        formData.value.provider = firstEnabled.value
      }
    }
  } catch (error) {
    console.error('Failed to check available providers:', error)
  }
}

// 监听诗词变化
watch(() => props.poetry, (newPoetry) => {
  if (newPoetry) {
    // 重置知识点选择
    formData.value.knowledge_points = []
  }
}, { immediate: true })

onMounted(() => {
  checkAvailableProviders()
})
</script>

<style scoped>
.image-generation-panel {
  width: 100%;
}

.generation-card {
  border-radius: 12px;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.poetry-info-section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.poetry-display {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 16px;
  border-left: 4px solid #409eff;
}

.poetry-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.poetry-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.poetry-author {
  color: #606266;
  font-size: 14px;
}

.poetry-content {
  font-size: 16px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
  text-align: center;
  background: white;
  padding: 12px;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
}

.form-help-text {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

.form-help-text.warning {
  color: #e6a23c;
  display: flex;
  align-items: center;
  gap: 4px;
}

.form-help-text a {
  color: #409eff;
  text-decoration: none;
}

.form-help-text a:hover {
  text-decoration: underline;
}

.knowledge-points-section {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px;
  background: #fafafa;
}

.knowledge-category {
  margin-bottom: 16px;
}

.knowledge-category:last-child {
  margin-bottom: 0;
}

.category-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
  font-size: 14px;
}

.style-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.style-name {
  font-weight: 500;
}

.style-desc {
  font-size: 12px;
  color: #909399;
}

.provider-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.provider-name {
  font-weight: 500;
}

.action-buttons {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 20px;
}

:deep(.el-radio-group) {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

:deep(.el-checkbox-group) {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

:deep(.el-checkbox) {
  margin-right: 0;
}

@media (max-width: 768px) {
  .poetry-meta {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .action-buttons {
    flex-direction: column;
  }

  .action-buttons .el-button {
    width: 100%;
  }
}
</style>