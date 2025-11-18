<template>
  <div class="quiz-create-container">
    <div class="page-header">
      <h1>创建测验</h1>
      <p class="subtitle">通过多步骤流程创建自定义测验</p>
    </div>

    <!-- 步骤导航 -->
    <el-card class="steps-card">
      <el-steps :active="currentStep" align-center finish-status="success">
        <el-step title="测验类型" description="选择测验类型" />
        <el-step title="选择诗词" description="选择相关诗词" />
        <el-step title="题目来源" description="选择题目来源" />
        <el-step title="配置题目" description="配置或选择题目" />
        <el-step title="编辑预览" description="编辑和预览" />
        <el-step title="发布设置" description="设置发布选项" />
      </el-steps>
    </el-card>

    <el-card v-loading="loading" class="form-card">
      <!-- 步骤1：选择测验类型 -->
      <div v-if="currentStep === 0" class="step-content">
        <h2 class="step-title">选择测验类型</h2>
        <div class="quiz-type-selection">
          <el-radio-group v-model="quizType" size="large" class="type-radio-group">
            <el-radio-button value="single">
              <div class="type-option">
                <el-icon class="type-icon"><Document /></el-icon>
                <div class="type-info">
                  <div class="type-title">单首诗词测验</div>
                  <div class="type-desc">针对一首诗词的专项测验</div>
                </div>
              </div>
            </el-radio-button>
            <el-radio-button value="comprehensive">
              <div class="type-option">
                <el-icon class="type-icon"><Collection /></el-icon>
                <div class="type-info">
                  <div class="type-title">综合测验</div>
                  <div class="type-desc">包含多首诗词的综合性测验</div>
                </div>
              </div>
            </el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <!-- 步骤2：选择诗词 -->
      <div v-if="currentStep === 1" class="step-content">
        <h2 class="step-title">选择诗词</h2>
        <PoetrySelector
          :quiz-type="quizType"
          :selected-poetries="selectedPoetries"
          @update:selected-poetries="handlePoetrySelection"
        />
      </div>

      <!-- 步骤3：选择题目来源 -->
      <div v-if="currentStep === 2" class="step-content">
        <h2 class="step-title">选择题目来源</h2>
        <div class="source-selection">
          <el-radio-group v-model="questionSource" size="large" class="source-radio-group">
            <el-radio-button value="bank">
              <div class="source-option">
                <el-icon class="source-icon"><FolderOpened /></el-icon>
                <div class="source-info">
                  <div class="source-title">从题库选择</div>
                  <div class="source-desc">从已有练习题中选择</div>
                </div>
              </div>
            </el-radio-button>
            <el-radio-button value="generate">
              <div class="source-option">
                <el-icon class="source-icon"><MagicStick /></el-icon>
                <div class="source-info">
                  <div class="source-title">AI生成</div>
                  <div class="source-desc">使用AI自动生成题目</div>
                </div>
              </div>
            </el-radio-button>
            <el-radio-button value="import">
              <div class="source-option">
                <el-icon class="source-icon"><Upload /></el-icon>
                <div class="source-info">
                  <div class="source-title">批量导入</div>
                  <div class="source-desc">从文件导入题目</div>
                </div>
              </div>
            </el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <!-- 步骤4：配置题目 -->
      <div v-if="currentStep === 3" class="step-content">
        <h2 class="step-title">配置题目</h2>
        
        <!-- 从题库选择 -->
        <div v-if="questionSource === 'bank'" class="question-config">
          <QuestionSelector
            :poetries="selectedPoetries"
            :selected-questions="questions"
            @update:selected-questions="handleQuestionsUpdate"
          />
        </div>

        <!-- AI生成 -->
        <div v-else-if="questionSource === 'generate'" class="question-config">
          <QuestionGenerator
            :poetries="selectedPoetries"
            @update:questions="handleQuestionsUpdate"
          />
        </div>

        <!-- 批量导入 -->
        <div v-else-if="questionSource === 'import'" class="question-config">
          <QuestionImporter
            @update:questions="handleQuestionsUpdate"
          />
        </div>

        <el-empty v-else description="请选择题目来源" />
      </div>

      <!-- 步骤5：编辑和预览 -->
      <div v-if="currentStep === 4" class="step-content">
        <h2 class="step-title">编辑和预览</h2>
        
        <el-tabs v-model="editTab" class="edit-tabs">
          <el-tab-pane label="编辑题目" name="edit">
            <QuizEditor
              ref="quizEditorRef"
              :questions="questions"
              @update:questions="handleQuestionsUpdate"
            />
          </el-tab-pane>
          
          <el-tab-pane label="预览测验" name="preview">
            <div class="quiz-preview">
              <div class="preview-header">
                <h3>{{ quizConfig.title || '未命名测验' }}</h3>
                <div class="preview-meta">
                  <el-tag type="info">{{ quizType === 'single' ? '单首诗词测验' : '综合测验' }}</el-tag>
                  <el-tag type="warning">时长：{{ quizConfig.timeLimit || '不限' }}分钟</el-tag>
                  <el-tag type="success">总分：{{ totalScore }}分</el-tag>
                  <el-tag>题目数：{{ questions.length }}</el-tag>
                </div>
              </div>
              
              <el-divider />
              
              <div class="preview-questions">
                <div
                  v-for="(question, index) in questions"
                  :key="question.id || index"
                  class="preview-question-item"
                >
                  <div class="question-header">
                    <span class="question-number">{{ index + 1 }}.</span>
                    <el-tag size="small">{{ getQuestionTypeLabel(question.question_type) }}</el-tag>
                    <span class="question-score">{{ question.score }}分</span>
                  </div>
                  <div class="question-content">{{ question.question_text || question.content }}</div>
                  
                  <!-- 选择题选项 -->
                  <div v-if="question.question_type === 'choice' && question.options" class="question-options">
                    <div
                      v-for="(option, key) in question.options"
                      :key="key"
                      class="option-item"
                    >
                      <span class="option-label">{{ key }}.</span>
                      <span>{{ option }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>

      <!-- 步骤6：发布设置 -->
      <div v-if="currentStep === 5" class="step-content">
        <h2 class="step-title">发布设置</h2>
        <el-form
          ref="publishFormRef"
          :model="quizConfig"
          :rules="publishRules"
          label-width="120px"
          class="publish-form"
        >
          <el-form-item label="测验标题" prop="title">
            <el-input
              v-model="quizConfig.title"
              placeholder="请输入测验标题"
              maxlength="100"
              show-word-limit
            />
          </el-form-item>

          <el-form-item label="测验描述" prop="description">
            <el-input
              v-model="quizConfig.description"
              type="textarea"
              :rows="3"
              placeholder="请输入测验描述（可选）"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="测验时长" prop="timeLimit">
                <el-input-number
                  v-model="quizConfig.timeLimit"
                  :min="0"
                  :max="180"
                  :step="5"
                  style="width: 100%"
                />
                <span class="hint-text">分钟（0表示不限时）</span>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="及格分数" prop="passScore">
                <el-input-number
                  v-model="quizConfig.passScore"
                  :min="0"
                  :max="totalScore"
                  :step="1"
                  style="width: 100%"
                />
                <span class="hint-text">总分：{{ totalScore }}分</span>
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="选择班级（可选）" prop="classId">
            <el-select
              v-model="quizConfig.classId"
              placeholder="请选择班级"
              filterable
              style="width: 100%"
            >
              <el-option
                v-for="cls in classList"
                :key="cls.id"
                :label="cls.name"
                :value="cls.id"
              />
            </el-select>
            <div v-if="classList.length === 0 && !loading" style="margin-top: 8px;">
              <el-alert
                type="info"
                :closable="false"
                show-icon
              >
                <template #title>
                  <span>暂无班级，</span>
                  <el-link type="primary" @click="$router.push('/classes')">
                    点击前往创建班级
                  </el-link>
                </template>
              </el-alert>
            </div>
          </el-form-item>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="开始时间" prop="startTime">
                <el-date-picker
                  v-model="quizConfig.startTime"
                  type="datetime"
                  placeholder="选择开始时间"
                  style="width: 100%"
                  :disabled-date="disabledStartDate"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="结束时间" prop="endTime">
                <el-date-picker
                  v-model="quizConfig.endTime"
                  type="datetime"
                  placeholder="选择结束时间"
                  style="width: 100%"
                  :disabled-date="disabledEndDate"
                />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>
      </div>

      <!-- 步骤导航按钮 -->
      <div class="step-actions">
        <el-button v-if="currentStep > 0" @click="handlePrevStep">
          上一步
        </el-button>
        <el-button
          v-if="currentStep < 5"
          type="primary"
          @click="handleNextStep"
          :disabled="!canProceedToNext"
        >
          下一步
        </el-button>
        <el-button
          v-if="currentStep === 5"
          type="primary"
          @click="handleSubmit"
          :loading="submitting"
          :disabled="!canProceedToNext"
        >
          创建测验
        </el-button>
        <el-button @click="handleCancel">
          取消
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Document, Collection, FolderOpened, MagicStick, Upload } from '@element-plus/icons-vue'
import PoetrySelector from '@/components/quiz/PoetrySelector.vue'
import QuestionSelector from '@/components/quiz/QuestionSelector.vue'
import QuestionGenerator from '@/components/quiz/QuestionGenerator.vue'
import QuestionImporter from '@/components/quiz/QuestionImporter.vue'
import QuizEditor from '@/components/quiz/QuizEditor.vue'
import api from '@/utils/api'

const router = useRouter()

const loading = ref(false)
const submitting = ref(false)
const currentStep = ref(0)
const classList = ref([])

// 步骤1：测验类型
const quizType = ref('single') // single, comprehensive

// 步骤2：选择诗词
const selectedPoetries = ref([])

// 步骤3：题目来源
const questionSource = ref('') // bank, generate, import

// 步骤4：题目列表
const questions = ref([])

// 步骤5：编辑预览
const editTab = ref('edit')
const quizEditorRef = ref(null)

// 步骤6：发布设置
const publishFormRef = ref(null)
const quizConfig = reactive({
  title: '',
  description: '',
  timeLimit: 30,
  totalScore: 100,
  passScore: 60,
  classId: null,
  startTime: null,
  endTime: null
})

const publishRules = {
  title: [
    { required: true, message: '请输入测验标题', trigger: 'blur' },
    { min: 2, max: 100, message: '标题长度应在2-100个字符之间', trigger: 'blur' }
  ],
  classId: [
    { required: false, message: '请选择班级', trigger: 'change' }
  ],
  timeLimit: [
    { type: 'number', min: 0, message: '时长不能为负数', trigger: 'blur' }
  ],
  passScore: [
    { type: 'number', min: 0, message: '及格分数不能为负数', trigger: 'blur' }
  ]
}

// 计算属性
const totalScore = computed(() => {
  return questions.value.reduce((sum, q) => sum + (q.score || 0), 0)
})

const canProceedToNext = computed(() => {
  switch (currentStep.value) {
    case 0: // 测验类型
      return !!quizType.value
    case 1: // 选择诗词
      return selectedPoetries.value.length > 0
    case 2: // 题目来源
      return !!questionSource.value
    case 3: // 配置题目
      return questions.value.length > 0
    case 4: // 编辑预览
      return questions.value.length > 0
    case 5: // 发布设置
      return quizConfig.title && quizConfig.classId
    default:
      return true
  }
})

// 获取班级列表
async function fetchClassList() {
  loading.value = true
  try {
    console.log('正在获取班级列表...')
    console.log('API URL:', '/classes')
    const response = await api.get('/classes')
    console.log('API响应状态:', response.status)
    console.log('API响应:', response)
    console.log('响应数据:', response.data)
    console.log('数据类型:', typeof response.data, Array.isArray(response.data))
    console.log('数据内容:', JSON.stringify(response.data, null, 2))
    
    // 处理后端返回的数据格式
    if (Array.isArray(response.data)) {
      // 直接返回数组
      classList.value = response.data
      console.log('设置班级列表（数组）:', classList.value)
    } else if (response.data && response.data.classes) {
      // 返回 {classes: [...]} 格式
      classList.value = response.data.classes
      console.log('设置班级列表（classes字段）:', classList.value)
    } else if (response.data && response.data.items) {
      // 返回 {items: [...]} 格式
      classList.value = response.data.items
      console.log('设置班级列表（items字段）:', classList.value)
    } else {
      classList.value = []
      console.log('未找到班级数据，设置为空数组')
    }
    
    console.log('最终班级列表:', classList.value)
    console.log('班级数量:', classList.value.length)
    
    // 只在真的没有班级时才提示
    if (classList.value.length === 0) {
      console.warn('当前用户没有班级，可能需要先创建班级')
    }
  } catch (error) {
    console.error('获取班级列表失败:', error)
    console.error('错误详情:', error.response)
    if (error.response?.status !== 404) {
      ElMessage.error('获取班级列表失败：' + (error.response?.data?.detail || error.message))
    }
    classList.value = []
  } finally {
    loading.value = false
  }
}

// 诗词选择处理
function handlePoetrySelection(poetries) {
  selectedPoetries.value = poetries
}

// 题目更新处理
function handleQuestionsUpdate(newQuestions) {
  // 确保每个题目都有必要的字段
  questions.value = newQuestions.map(q => ({
    ...q,
    // 确保有 question_text 和 content 字段
    question_text: q.question_text || q.content || '',
    content: q.content || q.question_text || '',
    // 确保有 score 字段
    score: q.score || 10,
    // 确保有 difficulty 字段
    difficulty: q.difficulty || 3
  }))
}

// 获取题目类型标签
function getQuestionTypeLabel(type) {
  const typeLabels = {
    'choice': '选择题',
    'fill_blank': '填空题',
    'short_answer': '简答题'
  }
  return typeLabels[type] || type
}

// 日期禁用
function disabledStartDate(time) {
  return time.getTime() < Date.now() - 8.64e7 // 不能选择今天之前的日期
}

function disabledEndDate(time) {
  if (!quizConfig.startTime) {
    return time.getTime() < Date.now() - 8.64e7
  }
  return time.getTime() < new Date(quizConfig.startTime).getTime()
}

// 下一步
async function handleNextStep() {
  // 验证当前步骤
  if (!canProceedToNext.value) {
    const messages = {
      0: '请选择测验类型',
      1: '请至少选择一首诗词',
      2: '请选择题目来源',
      3: '请至少添加一道题目',
      4: '请完善题目信息',
      5: '请完善发布设置'
    }
    ElMessage.warning(messages[currentStep.value] || '请完善当前步骤')
    return
  }

  // 步骤5需要验证发布表单
  if (currentStep.value === 5) {
    if (!publishFormRef.value) return
    try {
      await publishFormRef.value.validate()
    } catch {
      return
    }
  }

  // 步骤4需要验证题目编辑器
  if (currentStep.value === 4 && quizEditorRef.value) {
    if (!quizEditorRef.value.validate()) {
      return
    }
  }

  currentStep.value++
}

// 上一步
function handlePrevStep() {
  if (currentStep.value > 0) {
    currentStep.value--
  }
}

// 提交表单
async function handleSubmit() {
  if (!publishFormRef.value) return

  try {
    await publishFormRef.value.validate()
  } catch {
    ElMessage.warning('请完善发布设置')
    return
  }

  if (questions.value.length === 0) {
    ElMessage.warning('请至少添加一道题目')
    return
  }
  
  // 班级是可选的，不再强制要求
  // if (!quizConfig.classId && classList.value.length === 0) {
  //   ElMessage.warning('暂无班级数据，请先创建班级')
  //   return
  // }
  
  // if (!quizConfig.classId) {
  //   ElMessage.warning('请选择要发布的班级')
  //   return
  // }

  submitting.value = true
  try {
    // 如果题目没有exercise_id，说明是AI生成的新题目，需要先保存
    const questionsToSave = questions.value.filter(q => !q.id && !q.source_exercise_id)
    
    if (questionsToSave.length > 0) {
      console.log('需要先保存AI生成的题目:', questionsToSave.length, '道')
      
      // 批量保存题目到数据库
      for (const question of questionsToSave) {
        try {
          console.log('正在保存题目到 /exercises/save...')
          const saveResponse = await api.post('/exercises/save', {
            poetry_id: question.poetry_id || selectedPoetries.value[0]?.id,
            question_type: question.question_type,
            question_text: question.question_text || question.content,
            options: question.options,
            correct_answer: question.correct_answer,
            explanation: question.explanation || '',
            difficulty: typeof question.difficulty === 'string' 
              ? {'easy': 1, 'medium': 3, 'hard': 5}[question.difficulty] || 3
              : question.difficulty || 3
          })
          
          // 更新题目ID
          question.id = saveResponse.data.id
          question.source_exercise_id = saveResponse.data.id
          console.log('题目保存成功:', saveResponse.data.id)
        } catch (saveError) {
          console.error('保存题目失败:', saveError)
          throw new Error(`保存题目失败: ${saveError.response?.data?.detail || saveError.message}`)
        }
      }
      
      console.log('所有题目保存完成')
    }
    
    // 准备题目数据 - 后端期望的是 exercise_id，不是完整的题目数据
    const questionsData = questions.value.map((q, index) => ({
      exercise_id: q.source_exercise_id || q.id,  // 使用 source_exercise_id 作为 exercise_id
      poetry_id: q.poetry_id || (selectedPoetries.value[0]?.id),
      source_exercise_id: q.source_exercise_id || q.id,
      order: index
    }))

    const requestData = {
      quiz_type: quizType.value,
      poetry_ids: selectedPoetries.value.map(p => p.id),
      title: quizConfig.title,
      description: quizConfig.description || '',
      time_limit: quizConfig.timeLimit || 0,
      total_score: totalScore.value,
      pass_score: quizConfig.passScore || 60,
      class_id: quizConfig.classId,
      start_time: quizConfig.startTime || null,
      end_time: quizConfig.endTime || null,
      questions: questionsData
    }

    console.log('提交的数据:', requestData)

    await api.post('/quizzes', requestData)

    ElMessage.success('测验创建成功')
    
    // 跳转到测验管理页面
    router.push({ name: 'QuizManagement' })
  } catch (error) {
    console.error('创建测验失败:', error)
    console.error('错误响应:', error.response)
    console.error('错误数据:', error.response?.data)
    
    // 显示详细的错误信息
    let errorMessage = '创建测验失败'
    if (error.response?.data) {
      if (error.response.data.detail) {
        if (Array.isArray(error.response.data.detail)) {
          // 验证错误
          console.error('验证错误详情:', error.response.data.detail)
          const errors = error.response.data.detail.map(e => `${e.loc?.join('.')}: ${e.msg}`).join('; ')
          errorMessage = `数据验证失败: ${errors}`
        } else {
          errorMessage = error.response.data.detail
        }
      } else if (error.response.data.error?.message) {
        errorMessage = error.response.data.error.message
      }
    }
    
    ElMessage.error(errorMessage)
  } finally {
    submitting.value = false
  }
}

// 取消
function handleCancel() {
  router.back()
}

onMounted(() => {
  fetchClassList()
})
</script>

<style scoped>
.quiz-create-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  font-size: 28px;
  color: #333;
  margin-bottom: 8px;
}

.subtitle {
  font-size: 14px;
  color: #666;
}

.steps-card {
  margin-bottom: 20px;
}

.form-card {
  min-height: 500px;
}

.step-content {
  padding: 20px 0;
  min-height: 400px;
}

.step-title {
  font-size: 20px;
  color: #333;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 2px solid #f0f0f0;
}

/* 测验类型选择 */
.quiz-type-selection {
  display: flex;
  justify-content: center;
  padding: 40px 0;
}

.type-radio-group {
  display: flex;
  gap: 30px;
}

.type-radio-group :deep(.el-radio-button) {
  border: none;
}

.type-radio-group :deep(.el-radio-button__inner) {
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  padding: 30px 40px;
  min-width: 280px;
  height: auto;
  transition: all 0.3s;
}

.type-radio-group :deep(.el-radio-button__inner:hover) {
  border-color: #409eff;
  background: #f0f8ff;
}

.type-radio-group :deep(.el-radio-button.is-active .el-radio-button__inner) {
  border-color: #409eff;
  background: #409eff;
  color: white;
}

.type-option {
  display: flex;
  align-items: center;
  gap: 20px;
}

.type-icon {
  font-size: 48px;
}

.type-info {
  text-align: left;
}

.type-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 8px;
}

.type-desc {
  font-size: 14px;
  opacity: 0.8;
}

/* 题目来源选择 */
.source-selection {
  display: flex;
  justify-content: center;
  padding: 40px 0;
}

.source-radio-group {
  display: flex;
  gap: 20px;
}

.source-radio-group :deep(.el-radio-button) {
  border: none;
}

.source-radio-group :deep(.el-radio-button__inner) {
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  padding: 25px 30px;
  min-width: 200px;
  height: auto;
  transition: all 0.3s;
}

.source-radio-group :deep(.el-radio-button__inner:hover) {
  border-color: #409eff;
  background: #f0f8ff;
}

.source-radio-group :deep(.el-radio-button.is-active .el-radio-button__inner) {
  border-color: #409eff;
  background: #409eff;
  color: white;
}

.source-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 15px;
}

.source-icon {
  font-size: 40px;
}

.source-info {
  text-align: center;
}

.source-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 5px;
}

.source-desc {
  font-size: 13px;
  opacity: 0.8;
}

/* 题目配置 */
.question-config {
  padding: 20px 0;
}

/* 编辑预览 */
.edit-tabs {
  margin-top: 20px;
}

.quiz-preview {
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
}

.preview-header {
  margin-bottom: 20px;
}

.preview-header h3 {
  font-size: 22px;
  color: #333;
  margin-bottom: 15px;
}

.preview-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.preview-questions {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.preview-question-item {
  background: white;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
}

.preview-question-item .question-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #f0f0f0;
}

.question-number {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.question-score {
  margin-left: auto;
  color: #409eff;
  font-weight: 600;
}

.question-content {
  font-size: 15px;
  color: #333;
  line-height: 1.6;
  margin-bottom: 15px;
}

.question-options {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.option-item {
  display: flex;
  gap: 10px;
  padding: 10px;
  background: #f8f9fa;
  border-radius: 6px;
}

.option-label {
  font-weight: 600;
  color: #409eff;
  min-width: 24px;
}

/* 发布设置 */
.publish-form {
  max-width: 700px;
  margin: 0 auto;
  padding: 20px 0;
}

.hint-text {
  margin-left: 10px;
  font-size: 13px;
  color: #999;
}

/* 步骤导航按钮 */
.step-actions {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

@media (max-width: 768px) {
  .quiz-create-container {
    padding: 15px;
  }
  
  .type-radio-group,
  .source-radio-group {
    flex-direction: column;
    gap: 15px;
  }
  
  .type-radio-group :deep(.el-radio-button__inner),
  .source-radio-group :deep(.el-radio-button__inner) {
    min-width: 100%;
  }
  
  .publish-form {
    max-width: 100%;
  }
  
  .step-actions {
    flex-direction: column;
  }
  
  .step-actions .el-button {
    width: 100%;
  }
}
</style>
