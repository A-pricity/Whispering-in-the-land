# Quiz Creation Store 使用文档

## 概述

`quizCreation` store 是一个使用 Pinia 构建的状态管理模块，用于管理测验创建流程的所有状态。它提供了完整的状态管理、步骤控制、数据持久化等功能。

## 功能特性

- ✅ 完整的测验创建流程状态管理（6个步骤）
- ✅ 支持单首诗词测验和综合测验两种模式
- ✅ 支持三种题目来源（题库选择、AI生成、批量导入）
- ✅ 题目管理（增删改查、排序、分值调整）
- ✅ 自动草稿保存到 localStorage
- ✅ 步骤验证和导航控制
- ✅ 自动计算总分

## 快速开始

### 1. 导入 Store

```javascript
import { useQuizCreationStore } from '@/stores/quizCreation'

// 在组件中使用
const quizStore = useQuizCreationStore()
```

### 2. 基本使用示例

```vue
<script setup>
import { useQuizCreationStore } from '@/stores/quizCreation'

const quizStore = useQuizCreationStore()

// 设置测验类型
quizStore.setQuizType('single')

// 添加诗词
quizStore.addPoetry({
  id: 'poetry-uuid',
  title: '静夜思',
  author: '李白'
})

// 添加题目
quizStore.addQuestion({
  question_type: 'choice',
  content: '《静夜思》的作者是谁？',
  options: { A: '李白', B: '杜甫', C: '白居易', D: '王维' },
  correct_answer: 'A',
  score: 5,
  difficulty: 'easy'
})

// 前往下一步
quizStore.nextStep()
</script>
```

## 状态说明

### 核心状态

| 状态 | 类型 | 说明 |
|------|------|------|
| `currentStep` | Number | 当前步骤 (1-6) |
| `quizType` | String | 测验类型: 'single' \| 'comprehensive' |
| `selectedPoetries` | Array | 选中的诗词列表 |
| `questionSource` | String | 题目来源: 'bank' \| 'generate' \| 'import' |
| `questions` | Array | 题目列表 |
| `quizConfig` | Object | 测验配置（标题、时长、分数等） |
| `generationConfig` | Object | AI 生成配置 |
| `importState` | Object | 导入状态 |
| `isDraft` | Boolean | 是否为草稿 |
| `lastSaved` | Date | 最后保存时间 |

### 计算属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `isSinglePoetry` | Boolean | 是否为单首诗词测验 |
| `isComprehensive` | Boolean | 是否为综合测验 |
| `selectedPoetryCount` | Number | 已选诗词数量 |
| `questionCount` | Number | 题目总数 |
| `calculatedTotalScore` | Number | 计算的总分 |
| `canProceedToNextStep` | Boolean | 是否可以进入下一步 |
| `stepValidation` | Object | 各步骤的验证状态 |

## API 方法

### 步骤控制

#### `nextStep()`
前往下一步（会自动保存草稿）

```javascript
quizStore.nextStep()
```

#### `previousStep()`
返回上一步

```javascript
quizStore.previousStep()
```

#### `goToStep(step)`
跳转到指定步骤

```javascript
quizStore.goToStep(3) // 跳转到第3步
```

### 测验类型管理

#### `setQuizType(type)`
设置测验类型（会清空已选诗词）

```javascript
quizStore.setQuizType('single')      // 单首诗词测验
quizStore.setQuizType('comprehensive') // 综合测验
```

### 诗词管理

#### `setSelectedPoetries(poetries)`
设置选中的诗词列表

```javascript
quizStore.setSelectedPoetries([
  { id: 'uuid1', title: '静夜思', author: '李白' },
  { id: 'uuid2', title: '春晓', author: '孟浩然' }
])
```

#### `addPoetry(poetry)`
添加诗词（单首模式会替换，综合模式会追加）

```javascript
quizStore.addPoetry({
  id: 'uuid',
  title: '静夜思',
  author: '李白',
  dynasty: '唐',
  grade_level: 'grade_1'
})
```

#### `removePoetry(poetryId)`
移除诗词（会同时移除相关题目）

```javascript
quizStore.removePoetry('poetry-uuid')
```

#### `clearPoetries()`
清空所有诗词和题目

```javascript
quizStore.clearPoetries()
```

### 题目来源管理

#### `setQuestionSource(source)`
设置题目来源

```javascript
quizStore.setQuestionSource('bank')     // 题库选择
quizStore.setQuestionSource('generate') // AI生成
quizStore.setQuestionSource('import')   // 批量导入
```

### 题目管理

#### `setQuestions(questions)`
设置题目列表（会自动添加 order 并更新总分）

```javascript
quizStore.setQuestions([
  {
    question_type: 'choice',
    content: '题目内容',
    options: { A: '选项A', B: '选项B' },
    correct_answer: 'A',
    score: 5,
    difficulty: 'easy',
    poetry_id: 'uuid'
  }
])
```

#### `addQuestion(question)`
添加单个题目

```javascript
quizStore.addQuestion({
  question_type: 'fill_blank',
  content: '床前明月光，疑是____。',
  correct_answer: '地上霜',
  score: 5,
  difficulty: 'easy',
  poetry_id: 'uuid'
})
```

#### `addQuestions(questions)`
添加多个题目

```javascript
quizStore.addQuestions([
  { /* 题目1 */ },
  { /* 题目2 */ }
])
```

#### `updateQuestion(index, updatedQuestion)`
更新指定索引的题目

```javascript
quizStore.updateQuestion(0, {
  score: 10,
  difficulty: 'medium'
})
```

#### `removeQuestion(index)`
删除指定索引的题目

```javascript
quizStore.removeQuestion(0)
```

#### `removeQuestionById(questionId)`
通过 ID 删除题目

```javascript
quizStore.removeQuestionById('question-id')
```

#### `clearQuestions()`
清空所有题目

```javascript
quizStore.clearQuestions()
```

#### `reorderQuestions(newOrder)`
重新排序题目（用于拖拽排序）

```javascript
// 在 draggable 组件的 @end 事件中使用
const handleDragEnd = () => {
  quizStore.reorderQuestions(questions.value)
}
```

#### `updateQuestionScore(index, score)`
更新题目分值

```javascript
quizStore.updateQuestionScore(0, 10)
```

### AI 生成配置

#### `setGenerationConfig(config)`
设置生成配置

```javascript
quizStore.setGenerationConfig({
  choiceCount: 5,
  fillBlankCount: 3,
  shortAnswerCount: 2,
  difficulty: 'medium',
  customRequirements: '重点考察诗词理解'
})
```

#### `resetGenerationConfig()`
重置生成配置为默认值

```javascript
quizStore.resetGenerationConfig()
```

### 导入状态管理

#### `setImportFile(file)`
设置导入文件

```javascript
quizStore.setImportFile(file)
```

#### `setImportParseResult(result)`
设置导入解析结果

```javascript
quizStore.setImportParseResult({
  success: 10,
  failed: 2,
  questions: [...],
  errors: [...]
})
```

#### `clearImportState()`
清空导入状态

```javascript
quizStore.clearImportState()
```

### 测验配置管理

#### `updateQuizConfig(config)`
更新测验配置

```javascript
quizStore.updateQuizConfig({
  title: '第一单元测验',
  description: '测验说明',
  timeLimit: 60,
  passScore: 60,
  classId: 123
})
```

#### 单独设置方法

```javascript
quizStore.setQuizTitle('测验标题')
quizStore.setQuizDescription('测验描述')
quizStore.setTimeLimit(60)
quizStore.setPassScore(60)
quizStore.setClassId(123)
quizStore.setStartTime(new Date())
quizStore.setEndTime(new Date())
```

### 数据持久化

#### `saveDraft()`
保存草稿到 localStorage（nextStep 会自动调用）

```javascript
quizStore.saveDraft()
```

#### `loadDraft()`
从 localStorage 加载草稿

```javascript
const loaded = quizStore.loadDraft()
if (loaded) {
  console.log('草稿加载成功')
}
```

#### `deleteDraft()`
删除草稿

```javascript
quizStore.deleteDraft()
```

#### `hasDraft()`
检查是否有草稿

```javascript
if (quizStore.hasDraft()) {
  // 提示用户是否恢复草稿
}
```

### 重置和完成

#### `reset()`
重置所有状态

```javascript
quizStore.reset()
```

#### `completeCreation()`
完成创建并重置（会删除草稿）

```javascript
quizStore.completeCreation()
```

### 导出数据

#### `getQuizData()`
获取用于提交的测验数据

```javascript
const quizData = quizStore.getQuizData()
// 提交到后端
await api.post('/quizzes', quizData)
```

## 完整使用示例

### 测验创建向导组件

```vue
<template>
  <div class="quiz-creator">
    <!-- 步骤指示器 -->
    <el-steps :active="quizStore.currentStep - 1" align-center>
      <el-step title="选择类型" />
      <el-step title="选择诗词" />
      <el-step title="选择来源" />
      <el-step title="配置题目" />
      <el-step title="编辑预览" />
      <el-step title="发布设置" />
    </el-steps>

    <!-- 步骤内容 -->
    <div class="step-content">
      <!-- 步骤 1: 选择测验类型 -->
      <div v-if="quizStore.currentStep === 1">
        <el-radio-group v-model="quizStore.quizType" @change="handleTypeChange">
          <el-radio-button value="single">单首诗词测验</el-radio-button>
          <el-radio-button value="comprehensive">综合测验</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 步骤 2: 选择诗词 -->
      <div v-if="quizStore.currentStep === 2">
        <PoetrySelector
          :mode="quizStore.isSinglePoetry ? 'single' : 'multiple'"
          :selected="quizStore.selectedPoetries"
          @update:selected="quizStore.setSelectedPoetries"
        />
      </div>

      <!-- 步骤 3: 选择题目来源 -->
      <div v-if="quizStore.currentStep === 3">
        <el-radio-group v-model="quizStore.questionSource">
          <el-radio-button value="bank">从题库选择</el-radio-button>
          <el-radio-button value="generate">AI生成</el-radio-button>
          <el-radio-button value="import">批量导入</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 步骤 4: 配置题目 -->
      <div v-if="quizStore.currentStep === 4">
        <QuestionSelector
          v-if="quizStore.questionSource === 'bank'"
          :poetries="quizStore.selectedPoetries"
          @questions-selected="quizStore.setQuestions"
        />
        <QuestionGenerator
          v-else-if="quizStore.questionSource === 'generate'"
          :poetries="quizStore.selectedPoetries"
          @questions-generated="quizStore.setQuestions"
        />
        <QuestionImporter
          v-else-if="quizStore.questionSource === 'import'"
          @questions-imported="quizStore.setQuestions"
        />
      </div>

      <!-- 步骤 5: 编辑和预览 -->
      <div v-if="quizStore.currentStep === 5">
        <QuizEditor
          v-model:questions="quizStore.questions"
          @reorder="quizStore.reorderQuestions"
        />
        <div class="total-score">
          总分: {{ quizStore.calculatedTotalScore }}
        </div>
      </div>

      <!-- 步骤 6: 发布设置 -->
      <div v-if="quizStore.currentStep === 6">
        <el-form :model="quizStore.quizConfig" label-width="100px">
          <el-form-item label="测验标题">
            <el-input v-model="quizStore.quizConfig.title" />
          </el-form-item>
          <el-form-item label="测验描述">
            <el-input v-model="quizStore.quizConfig.description" type="textarea" />
          </el-form-item>
          <el-form-item label="时长(分钟)">
            <el-input-number v-model="quizStore.quizConfig.timeLimit" :min="1" />
          </el-form-item>
          <el-form-item label="及格分">
            <el-input-number v-model="quizStore.quizConfig.passScore" :min="0" />
          </el-form-item>
          <el-form-item label="选择班级">
            <el-select v-model="quizStore.quizConfig.classId">
              <el-option
                v-for="cls in classes"
                :key="cls.id"
                :label="cls.name"
                :value="cls.id"
              />
            </el-select>
          </el-form-item>
        </el-form>
      </div>
    </div>

    <!-- 导航按钮 -->
    <div class="navigation">
      <el-button
        v-if="quizStore.currentStep > 1"
        @click="quizStore.previousStep"
      >
        上一步
      </el-button>
      <el-button
        v-if="quizStore.currentStep < 6"
        type="primary"
        :disabled="!quizStore.canProceedToNextStep"
        @click="quizStore.nextStep"
      >
        下一步
      </el-button>
      <el-button
        v-if="quizStore.currentStep === 6"
        type="success"
        :disabled="!quizStore.canProceedToNextStep"
        @click="handlePublish"
      >
        发布测验
      </el-button>
    </div>

    <!-- 草稿提示 -->
    <div v-if="quizStore.isDraft" class="draft-info">
      <el-icon><Document /></el-icon>
      草稿已保存于 {{ formatTime(quizStore.lastSaved) }}
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useQuizCreationStore } from '@/stores/quizCreation'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/api'

const quizStore = useQuizCreationStore()

// 组件挂载时检查草稿
onMounted(async () => {
  if (quizStore.hasDraft()) {
    try {
      await ElMessageBox.confirm(
        '检测到未完成的测验草稿，是否继续编辑？',
        '提示',
        {
          confirmButtonText: '继续编辑',
          cancelButtonText: '重新开始',
          type: 'info'
        }
      )
      quizStore.loadDraft()
    } catch {
      quizStore.deleteDraft()
      quizStore.reset()
    }
  }
})

// 处理类型变更
const handleTypeChange = (type) => {
  quizStore.setQuizType(type)
}

// 发布测验
const handlePublish = async () => {
  try {
    const quizData = quizStore.getQuizData()
    const response = await api.post('/quizzes', quizData)
    
    ElMessage.success('测验发布成功')
    quizStore.completeCreation()
    
    // 跳转到测验详情页
    router.push(`/quizzes/${response.data.id}`)
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '发布失败')
  }
}

// 格式化时间
const formatTime = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleString('zh-CN')
}
</script>
```

## 注意事项

1. **自动保存**: `nextStep()` 方法会自动调用 `saveDraft()`，无需手动保存
2. **数据验证**: 使用 `canProceedToNextStep` 和 `stepValidation` 进行步骤验证
3. **总分计算**: 添加、删除、更新题目时会自动更新总分
4. **诗词关联**: 删除诗词时会自动删除相关题目
5. **草稿恢复**: 建议在组件挂载时检查并提示用户恢复草稿
6. **localStorage 限制**: 注意 localStorage 有大小限制（通常 5-10MB），大量题目可能超限

## 最佳实践

### 1. 在路由守卫中保存草稿

```javascript
// router/index.js
router.beforeEach((to, from, next) => {
  if (from.path === '/quiz/create' && to.path !== '/quiz/create') {
    const quizStore = useQuizCreationStore()
    quizStore.saveDraft()
  }
  next()
})
```

### 2. 定期自动保存

```javascript
// 在创建页面中
import { onMounted, onUnmounted } from 'vue'

let autoSaveTimer = null

onMounted(() => {
  // 每30秒自动保存一次
  autoSaveTimer = setInterval(() => {
    quizStore.saveDraft()
  }, 30000)
})

onUnmounted(() => {
  if (autoSaveTimer) {
    clearInterval(autoSaveTimer)
  }
})
```

### 3. 错误处理

```javascript
try {
  const quizData = quizStore.getQuizData()
  await api.post('/quizzes', quizData)
  quizStore.completeCreation()
} catch (error) {
  // 保存草稿以防数据丢失
  quizStore.saveDraft()
  ElMessage.error('发布失败，草稿已保存')
}
```

## 相关文档

- [Pinia 官方文档](https://pinia.vuejs.org/)
- [测验功能增强需求文档](/.kiro/specs/quiz-enhancement/requirements_zh.md)
- [测验功能增强设计文档](/.kiro/specs/quiz-enhancement/design_zh.md)
