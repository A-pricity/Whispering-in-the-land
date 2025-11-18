# QuizEditor 组件集成指南

## 概述

本指南说明如何将 QuizEditor 组件集成到测验创建流程中，以及如何与其他题目来源组件（ExerciseSelector、QuestionGenerator、QuestionImporter）协同工作。

## 集成架构

```
┌─────────────────────────────────────────────────────────┐
│                  QuizCreate.vue (父组件)                 │
│                    (测验创建向导)                         │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  步骤1: 选择诗词                                         │
│  ├─ PoetrySelector.vue                                  │
│                                                          │
│  步骤2: 选择题目来源                                     │
│  ├─ ExerciseSelector.vue (从题库选择)                   │
│  ├─ QuestionGenerator.vue (AI生成)                      │
│  └─ QuestionImporter.vue (批量导入)                     │
│                                                          │
│  步骤3: 编辑题目                                         │
│  └─ QuizEditor.vue ⭐ (本组件)                          │
│                                                          │
│  步骤4: 发布设置                                         │
│  └─ 测验配置表单                                         │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

## 完整集成示例

### 1. 在 QuizCreate.vue 中集成

```vue
<template>
  <div class="quiz-create-wizard">
    <!-- 步骤指示器 -->
    <el-steps :active="currentStep" finish-status="success" align-center>
      <el-step title="选择诗词" />
      <el-step title="选择题目" />
      <el-step title="编辑题目" />
      <el-step title="发布设置" />
    </el-steps>

    <div class="wizard-content">
      <!-- 步骤1: 选择诗词 -->
      <div v-show="currentStep === 0" class="step-panel">
        <PoetrySelector
          v-model:selected-poetries="selectedPoetries"
          :mode="quizType === 'single' ? 'single' : 'multiple'"
        />
      </div>

      <!-- 步骤2: 选择题目来源 -->
      <div v-show="currentStep === 1" class="step-panel">
        <el-tabs v-model="questionSource">
          <el-tab-pane label="从题库选择" name="bank">
            <ExerciseSelector
              :poetry-ids="selectedPoetryIds"
              @update:selected-exercises="handleExercisesSelected"
            />
          </el-tab-pane>
          
          <el-tab-pane label="AI生成" name="generate">
            <QuestionGenerator
              :poetry-ids="selectedPoetryIds"
              @questions-generated="handleQuestionsGenerated"
            />
          </el-tab-pane>
          
          <el-tab-pane label="批量导入" name="import">
            <QuestionImporter
              @questions-imported="handleQuestionsImported"
            />
          </el-tab-pane>
        </el-tabs>
      </div>

      <!-- 步骤3: 编辑题目 ⭐ -->
      <div v-show="currentStep === 2" class="step-panel">
        <QuizEditor
          ref="editorRef"
          :questions="questions"
          @questionsChanged="handleQuestionsChanged"
        />
      </div>

      <!-- 步骤4: 发布设置 -->
      <div v-show="currentStep === 3" class="step-panel">
        <el-form :model="quizConfig" label-width="120px">
          <el-form-item label="测验标题">
            <el-input v-model="quizConfig.title" />
          </el-form-item>
          <el-form-item label="测验描述">
            <el-input v-model="quizConfig.description" type="textarea" />
          </el-form-item>
          <el-form-item label="时间限制">
            <el-input-number v-model="quizConfig.timeLimit" :min="0" />
            <span style="margin-left: 10px">分钟</span>
          </el-form-item>
          <!-- 更多配置项... -->
        </el-form>
      </div>
    </div>

    <!-- 步骤导航按钮 -->
    <div class="wizard-actions">
      <el-button
        v-if="currentStep > 0"
        @click="handlePrevStep"
      >
        上一步
      </el-button>
      <el-button
        v-if="currentStep < 3"
        type="primary"
        @click="handleNextStep"
      >
        下一步
      </el-button>
      <el-button
        v-if="currentStep === 3"
        type="success"
        @click="handlePublish"
        :loading="publishing"
      >
        发布测验
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import PoetrySelector from '@/components/quiz/PoetrySelector.vue'
import ExerciseSelector from '@/components/quiz/ExerciseSelector.vue'
import QuestionGenerator from '@/components/quiz/QuestionGenerator.vue'
import QuestionImporter from '@/components/quiz/QuestionImporter.vue'
import QuizEditor from '@/components/quiz/QuizEditor.vue'
import api from '@/utils/api'

const router = useRouter()

// 当前步骤
const currentStep = ref(0)

// 测验类型
const quizType = ref('single') // 'single' | 'comprehensive'

// 选中的诗词
const selectedPoetries = ref([])

// 题目来源
const questionSource = ref('bank')

// 题目列表
const questions = ref([])

// 编辑器引用
const editorRef = ref(null)

// 测验配置
const quizConfig = ref({
  title: '',
  description: '',
  timeLimit: 30,
  totalScore: 100,
  passScore: 60,
  classId: null,
  startTime: null,
  endTime: null
})

// 发布状态
const publishing = ref(false)

// 计算选中的诗词ID列表
const selectedPoetryIds = computed(() => {
  return selectedPoetries.value.map(p => p.id)
})

// 处理从题库选择的练习题
function handleExercisesSelected(exercises) {
  const newQuestions = exercises.map((ex, index) => ({
    id: `ex_${ex.id}_${Date.now()}`,
    question_type: ex.question_type,
    content: ex.question || ex.content,
    options: ex.options,
    correct_answer: ex.answer || ex.correct_answer,
    score: 10,
    difficulty: ex.difficulty || 'medium',
    explanation: ex.explanation,
    order: questions.value.length + index,
    poetry_id: ex.poetry_id,
    source_exercise_id: ex.id
  }))
  
  questions.value.push(...newQuestions)
  ElMessage.success(`已添加 ${newQuestions.length} 道题目`)
}

// 处理AI生成的题目
function handleQuestionsGenerated(generatedQuestions) {
  const newQuestions = generatedQuestions.map((q, index) => ({
    ...q,
    id: `gen_${Date.now()}_${index}`,
    order: questions.value.length + index
  }))
  
  questions.value.push(...newQuestions)
  ElMessage.success(`已生成 ${newQuestions.length} 道题目`)
}

// 处理导入的题目
function handleQuestionsImported(importedQuestions) {
  const newQuestions = importedQuestions.map((q, index) => ({
    ...q,
    id: `imp_${Date.now()}_${index}`,
    order: questions.value.length + index
  }))
  
  questions.value.push(...newQuestions)
  ElMessage.success(`已导入 ${newQuestions.length} 道题目`)
}

// 处理题目变化（自动保存草稿）
function handleQuestionsChanged(newQuestions) {
  // 保存到本地存储
  const draft = {
    quizType: quizType.value,
    selectedPoetries: selectedPoetries.value,
    questions: newQuestions,
    quizConfig: quizConfig.value,
    timestamp: Date.now()
  }
  localStorage.setItem('quiz_draft', JSON.stringify(draft))
}

// 上一步
function handlePrevStep() {
  if (currentStep.value > 0) {
    currentStep.value--
  }
}

// 下一步
function handleNextStep() {
  // 验证当前步骤
  if (!validateCurrentStep()) {
    return
  }
  
  if (currentStep.value < 3) {
    currentStep.value++
  }
}

// 验证当前步骤
function validateCurrentStep() {
  switch (currentStep.value) {
    case 0: // 选择诗词
      if (selectedPoetries.value.length === 0) {
        ElMessage.warning('请至少选择一首诗词')
        return false
      }
      return true
      
    case 1: // 选择题目
      if (questions.value.length === 0) {
        ElMessage.warning('请至少添加一道题目')
        return false
      }
      return true
      
    case 2: // 编辑题目
      if (!editorRef.value) {
        ElMessage.error('编辑器未初始化')
        return false
      }
      
      if (!editorRef.value.validate()) {
        ElMessage.warning('请完善题目信息')
        return false
      }
      
      // 获取最新的题目列表
      questions.value = editorRef.value.getQuestions()
      
      // 计算总分
      const totalScore = questions.value.reduce((sum, q) => sum + q.score, 0)
      quizConfig.value.totalScore = totalScore
      
      return true
      
    case 3: // 发布设置
      if (!quizConfig.value.title) {
        ElMessage.warning('请输入测验标题')
        return false
      }
      return true
      
    default:
      return true
  }
}

// 发布测验
async function handlePublish() {
  // 最终验证
  if (!validateCurrentStep()) {
    return
  }
  
  publishing.value = true
  
  try {
    const quizData = {
      quiz_type: quizType.value,
      poetry_ids: selectedPoetryIds.value,
      title: quizConfig.value.title,
      description: quizConfig.value.description,
      time_limit: quizConfig.value.timeLimit,
      total_score: quizConfig.value.totalScore,
      pass_score: quizConfig.value.passScore,
      class_id: quizConfig.value.classId,
      start_time: quizConfig.value.startTime,
      end_time: quizConfig.value.endTime,
      questions: questions.value.map(q => ({
        question_type: q.question_type,
        content: q.content,
        options: q.options,
        correct_answer: q.correct_answer,
        score: q.score,
        difficulty: q.difficulty,
        explanation: q.explanation,
        poetry_id: q.poetry_id,
        source_exercise_id: q.source_exercise_id,
        order: q.order
      }))
    }
    
    const response = await api.post('/quizzes', quizData)
    
    ElMessage.success('测验创建成功！')
    
    // 清除草稿
    localStorage.removeItem('quiz_draft')
    
    // 跳转到测验详情页
    router.push({ name: 'QuizEditor', params: { id: response.data.id } })
  } catch (error) {
    ElMessage.error('测验创建失败，请重试')
    console.error('创建测验失败:', error)
  } finally {
    publishing.value = false
  }
}

// 页面加载时恢复草稿
function restoreDraft() {
  const draftStr = localStorage.getItem('quiz_draft')
  if (!draftStr) return
  
  try {
    const draft = JSON.parse(draftStr)
    
    // 检查草稿是否过期（24小时）
    const age = Date.now() - draft.timestamp
    if (age > 24 * 60 * 60 * 1000) {
      localStorage.removeItem('quiz_draft')
      return
    }
    
    // 恢复数据
    quizType.value = draft.quizType
    selectedPoetries.value = draft.selectedPoetries
    questions.value = draft.questions
    quizConfig.value = draft.quizConfig
    
    ElMessage.info('已恢复上次编辑的草稿')
  } catch (error) {
    console.error('恢复草稿失败:', error)
    localStorage.removeItem('quiz_draft')
  }
}

// 组件挂载时恢复草稿
onMounted(() => {
  restoreDraft()
})
</script>

<style scoped>
.quiz-create-wizard {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.wizard-content {
  margin: 30px 0;
  min-height: 400px;
}

.step-panel {
  animation: fadeIn 0.3s;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.wizard-actions {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #e4e7ed;
}
</style>
```

## 数据流转

### 1. 题目来源 → QuizEditor

```javascript
// 从题库选择
ExerciseSelector → handleExercisesSelected() → questions.value

// AI生成
QuestionGenerator → handleQuestionsGenerated() → questions.value

// 批量导入
QuestionImporter → handleQuestionsImported() → questions.value

// 传递给编辑器
questions.value → QuizEditor (props)
```

### 2. QuizEditor → 父组件

```javascript
// 题目变化
QuizEditor → @questionsChanged → handleQuestionsChanged()

// 获取题目
editorRef.value.getQuestions() → questions.value

// 验证题目
editorRef.value.validate() → Boolean
```

### 3. 数据格式转换

不同来源的题目可能有不同的数据格式，需要统一转换：

```javascript
// 练习题 → 题目
function convertExerciseToQuestion(exercise) {
  return {
    id: `ex_${exercise.id}_${Date.now()}`,
    question_type: exercise.question_type,
    content: exercise.question || exercise.content,
    options: exercise.options,
    correct_answer: exercise.answer || exercise.correct_answer,
    score: 10, // 默认分值
    difficulty: exercise.difficulty || 'medium',
    explanation: exercise.explanation,
    order: 0,
    poetry_id: exercise.poetry_id,
    source_exercise_id: exercise.id
  }
}

// AI生成题目 → 题目
function convertGeneratedToQuestion(generated, index) {
  return {
    id: `gen_${Date.now()}_${index}`,
    question_type: generated.question_type,
    content: generated.content,
    options: generated.options,
    correct_answer: generated.correct_answer,
    score: generated.score || 10,
    difficulty: generated.difficulty || 'medium',
    explanation: generated.explanation,
    order: index,
    poetry_id: generated.poetry_id
  }
}

// 导入题目 → 题目
function convertImportedToQuestion(imported, index) {
  return {
    id: `imp_${Date.now()}_${index}`,
    question_type: imported.question_type,
    content: imported.content,
    options: imported.options,
    correct_answer: imported.correct_answer,
    score: imported.score || 10,
    difficulty: imported.difficulty || 'medium',
    explanation: imported.explanation,
    order: index
  }
}
```

## 状态管理（使用 Pinia）

对于复杂的测验创建流程，建议使用 Pinia 进行状态管理：

```javascript
// stores/quizCreation.js
import { defineStore } from 'pinia'

export const useQuizCreationStore = defineStore('quizCreation', {
  state: () => ({
    currentStep: 0,
    quizType: 'single',
    selectedPoetries: [],
    questionSource: 'bank',
    questions: [],
    quizConfig: {
      title: '',
      description: '',
      timeLimit: 30,
      totalScore: 100,
      passScore: 60,
      classId: null,
      startTime: null,
      endTime: null
    }
  }),
  
  getters: {
    selectedPoetryIds: (state) => {
      return state.selectedPoetries.map(p => p.id)
    },
    
    totalScore: (state) => {
      return state.questions.reduce((sum, q) => sum + (q.score || 0), 0)
    },
    
    questionCount: (state) => {
      return state.questions.length
    },
    
    canProceedToNextStep: (state) => {
      switch (state.currentStep) {
        case 0:
          return state.selectedPoetries.length > 0
        case 1:
          return state.questions.length > 0
        case 2:
          return state.questions.every(q => q.content && q.correct_answer)
        case 3:
          return !!state.quizConfig.title
        default:
          return true
      }
    }
  },
  
  actions: {
    nextStep() {
      if (this.canProceedToNextStep && this.currentStep < 3) {
        this.currentStep++
      }
    },
    
    prevStep() {
      if (this.currentStep > 0) {
        this.currentStep--
      }
    },
    
    addQuestions(newQuestions) {
      const startOrder = this.questions.length
      const questionsWithOrder = newQuestions.map((q, index) => ({
        ...q,
        order: startOrder + index
      }))
      this.questions.push(...questionsWithOrder)
    },
    
    updateQuestions(newQuestions) {
      this.questions = newQuestions
    },
    
    saveDraft() {
      const draft = {
        ...this.$state,
        timestamp: Date.now()
      }
      localStorage.setItem('quiz_draft', JSON.stringify(draft))
    },
    
    restoreDraft() {
      const draftStr = localStorage.getItem('quiz_draft')
      if (!draftStr) return false
      
      try {
        const draft = JSON.parse(draftStr)
        
        // 检查是否过期（24小时）
        const age = Date.now() - draft.timestamp
        if (age > 24 * 60 * 60 * 1000) {
          localStorage.removeItem('quiz_draft')
          return false
        }
        
        // 恢复状态
        this.$patch(draft)
        return true
      } catch (error) {
        console.error('恢复草稿失败:', error)
        localStorage.removeItem('quiz_draft')
        return false
      }
    },
    
    clearDraft() {
      localStorage.removeItem('quiz_draft')
    },
    
    reset() {
      this.$reset()
    }
  }
})
```

### 在组件中使用 Store

```vue
<script setup>
import { useQuizCreationStore } from '@/stores/quizCreation'

const store = useQuizCreationStore()

// 使用 store 的状态
const { currentStep, questions, quizConfig } = storeToRefs(store)

// 使用 store 的方法
function handleNextStep() {
  store.nextStep()
}

function handleQuestionsChanged(newQuestions) {
  store.updateQuestions(newQuestions)
  store.saveDraft() // 自动保存草稿
}
</script>
```

## 错误处理

### 1. 题目验证错误

```javascript
function handleNextStep() {
  if (currentStep.value === 2) {
    // 验证题目
    if (!editorRef.value.validate()) {
      ElMessage.warning('请完善题目信息')
      return
    }
    
    // 额外的业务验证
    const questions = editorRef.value.getQuestions()
    
    // 检查总分
    const totalScore = questions.reduce((sum, q) => sum + q.score, 0)
    if (totalScore === 0) {
      ElMessage.warning('题目总分不能为0')
      return
    }
    
    // 检查题型分布
    const hasChoice = questions.some(q => q.question_type === 'choice')
    if (!hasChoice) {
      ElMessageBox.confirm(
        '建议至少包含一道选择题，是否继续？',
        '提示',
        { type: 'warning' }
      ).then(() => {
        currentStep.value++
      }).catch(() => {})
      return
    }
  }
  
  currentStep.value++
}
```

### 2. 保存失败处理

```javascript
async function handlePublish() {
  publishing.value = true
  
  try {
    const response = await api.post('/quizzes', quizData)
    ElMessage.success('测验创建成功！')
    localStorage.removeItem('quiz_draft')
    router.push({ name: 'QuizEditor', params: { id: response.data.id } })
  } catch (error) {
    // 根据错误类型给出不同提示
    if (error.response?.status === 400) {
      ElMessage.error('数据验证失败，请检查输入')
    } else if (error.response?.status === 401) {
      ElMessage.error('登录已过期，请重新登录')
      router.push('/login')
    } else if (error.response?.status === 500) {
      ElMessage.error('服务器错误，请稍后重试')
    } else {
      ElMessage.error('网络错误，请检查网络连接')
    }
    
    // 保存草稿以防数据丢失
    handleQuestionsChanged(questions.value)
  } finally {
    publishing.value = false
  }
}
```

## 性能优化

### 1. 防抖保存草稿

```javascript
import { debounce } from '@/utils/debounce'

const debouncedSaveDraft = debounce((questions) => {
  const draft = {
    quizType: quizType.value,
    selectedPoetries: selectedPoetries.value,
    questions: questions,
    quizConfig: quizConfig.value,
    timestamp: Date.now()
  }
  localStorage.setItem('quiz_draft', JSON.stringify(draft))
}, 1000)

function handleQuestionsChanged(newQuestions) {
  debouncedSaveDraft(newQuestions)
}
```

### 2. 懒加载步骤组件

```vue
<script setup>
import { defineAsyncComponent } from 'vue'

const PoetrySelector = defineAsyncComponent(() =>
  import('@/components/quiz/PoetrySelector.vue')
)

const ExerciseSelector = defineAsyncComponent(() =>
  import('@/components/quiz/ExerciseSelector.vue')
)

const QuestionGenerator = defineAsyncComponent(() =>
  import('@/components/quiz/QuestionGenerator.vue')
)

const QuestionImporter = defineAsyncComponent(() =>
  import('@/components/quiz/QuestionImporter.vue')
)

const QuizEditor = defineAsyncComponent(() =>
  import('@/components/quiz/QuizEditor.vue')
)
</script>
```

## 测试建议

### 1. 单元测试

```javascript
import { mount } from '@vue/test-utils'
import { describe, it, expect } from 'vitest'
import QuizEditor from '@/components/quiz/QuizEditor.vue'

describe('QuizEditor Integration', () => {
  it('should accept questions from different sources', () => {
    const wrapper = mount(QuizEditor, {
      props: {
        questions: [
          { id: 'ex_1', source: 'exercise' },
          { id: 'gen_1', source: 'generated' },
          { id: 'imp_1', source: 'imported' }
        ]
      }
    })
    
    expect(wrapper.vm.localQuestions).toHaveLength(3)
  })
  
  it('should emit questionsChanged event', async () => {
    const wrapper = mount(QuizEditor, {
      props: { questions: [] }
    })
    
    await wrapper.vm.handleAddQuestion()
    
    expect(wrapper.emitted('questionsChanged')).toBeTruthy()
  })
})
```

### 2. 集成测试

```javascript
describe('Quiz Creation Flow', () => {
  it('should complete full quiz creation flow', async () => {
    const wrapper = mount(QuizCreate)
    
    // 步骤1: 选择诗词
    await wrapper.vm.handlePoetrySelected([{ id: 1, title: '静夜思' }])
    await wrapper.vm.handleNextStep()
    
    // 步骤2: 添加题目
    await wrapper.vm.handleExercisesSelected([
      { id: 1, question: '测试题目' }
    ])
    await wrapper.vm.handleNextStep()
    
    // 步骤3: 编辑题目
    expect(wrapper.vm.currentStep).toBe(2)
    expect(wrapper.vm.questions).toHaveLength(1)
    
    // 验证并进入下一步
    await wrapper.vm.handleNextStep()
    
    // 步骤4: 发布
    wrapper.vm.quizConfig.title = '测试测验'
    await wrapper.vm.handlePublish()
    
    expect(wrapper.vm.publishing).toBe(false)
  })
})
```

## 常见问题

### Q: 如何在不同步骤之间保持题目数据？

A: 使用响应式数据或 Pinia store，确保数据在组件间共享。

### Q: 如何处理大量题目的性能问题？

A: 在 QuizEditor 中使用虚拟滚动，或者分页显示题目。

### Q: 如何实现撤销/重做功能？

A: 维护一个操作历史栈，记录每次题目变化。

```javascript
const history = ref([])
const historyIndex = ref(-1)

function saveToHistory(questions) {
  // 移除当前位置之后的历史
  history.value = history.value.slice(0, historyIndex.value + 1)
  // 添加新状态
  history.value.push(JSON.parse(JSON.stringify(questions)))
  historyIndex.value++
}

function undo() {
  if (historyIndex.value > 0) {
    historyIndex.value--
    questions.value = JSON.parse(JSON.stringify(history.value[historyIndex.value]))
  }
}

function redo() {
  if (historyIndex.value < history.value.length - 1) {
    historyIndex.value++
    questions.value = JSON.parse(JSON.stringify(history.value[historyIndex.value]))
  }
}
```

## 总结

QuizEditor 组件可以无缝集成到测验创建流程中，与其他题目来源组件协同工作。关键点：

1. **统一数据格式**：确保不同来源的题目转换为统一格式
2. **状态管理**：使用 Pinia 或响应式数据管理状态
3. **草稿保存**：自动保存到本地存储，防止数据丢失
4. **数据验证**：在每个步骤进行验证，确保数据完整性
5. **错误处理**：提供友好的错误提示和恢复机制
6. **性能优化**：使用防抖、懒加载等技术优化性能

通过以上集成方案，可以构建一个完整、流畅的测验创建体验。
