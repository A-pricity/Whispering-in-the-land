# QuizEditor 组件使用文档

## 概述

QuizEditor 是一个功能完整的题目编辑器组件，支持题目的添加、编辑、删除和拖拽排序功能。该组件专为测验创建流程设计，提供直观的用户界面和完善的数据验证。

## 功能特性

### 核心功能

1. **题目列表显示**
   - 显示题目序号、题型、内容、分值
   - 支持选择题选项预览
   - 显示答案和难度标签
   - 实时计算总分

2. **拖拽排序**
   - 使用 vue-draggable-next 实现
   - 拖拽手柄设计，防止误操作
   - 拖拽结束自动更新题目顺序

3. **题目编辑**
   - 点击题目进入编辑模式
   - 支持编辑所有题目属性
   - 表单验证确保数据完整性
   - 选择题选项动态管理

4. **题目管理**
   - 添加新题目
   - 删除题目（带确认）
   - 保存前验证
   - 取消编辑恢复原状态

## 安装依赖

```bash
npm install vuedraggable@next
```

## 基本用法

```vue
<template>
  <div>
    <QuizEditor
      :questions="questions"
      @update:questions="handleQuestionsUpdate"
      @questionsChanged="handleQuestionsChanged"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import QuizEditor from '@/components/quiz/QuizEditor.vue'

const questions = ref([
  {
    id: 1,
    question_type: 'choice',
    content: '《静夜思》的作者是谁？',
    options: {
      A: '李白',
      B: '杜甫',
      C: '白居易',
      D: '王维'
    },
    correct_answer: 'A',
    score: 10,
    difficulty: 'easy',
    explanation: '李白是唐代著名诗人',
    order: 0
  }
])

function handleQuestionsUpdate(newQuestions) {
  questions.value = newQuestions
}

function handleQuestionsChanged(newQuestions) {
  console.log('题目已更改:', newQuestions)
  // 可以在这里执行自动保存等操作
}
</script>
```

## Props

| 属性名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| questions | Array | [] | 题目列表数组 |

### 题目对象结构

```javascript
{
  id: String | Number,           // 题目ID（必需）
  question_type: String,         // 题型：'choice', 'fill_blank', 'short_answer'
  content: String,               // 题目内容
  options: Object,               // 选择题选项 { A: '', B: '', C: '', D: '' }
  correct_answer: String,        // 正确答案
  score: Number,                 // 分值
  difficulty: String,            // 难度：'easy', 'medium', 'hard'
  explanation: String,           // 解析（可选）
  order: Number                  // 顺序
}
```

## Events

| 事件名 | 参数 | 说明 |
|--------|------|------|
| update:questions | (questions: Array) | 题目列表更新时触发（支持 v-model） |
| questionsChanged | (questions: Array) | 题目列表变化时触发 |

## 暴露的方法

组件通过 `defineExpose` 暴露了以下方法，可以通过 ref 访问：

```vue
<template>
  <QuizEditor ref="editorRef" :questions="questions" />
  <el-button @click="handleValidate">验证题目</el-button>
</template>

<script setup>
import { ref } from 'vue'

const editorRef = ref(null)

function handleValidate() {
  const isValid = editorRef.value.validate()
  if (isValid) {
    const questions = editorRef.value.getQuestions()
    console.log('所有题目:', questions)
  }
}
</script>
```

### validate()

验证所有题目是否完整。

**返回值：** `Boolean`
- `true`: 所有题目都完整有效
- `false`: 存在未完善的题目

### getQuestions()

获取当前所有题目。

**返回值：** `Array` - 题目列表

## 完整示例

### 在测验创建流程中使用

```vue
<template>
  <div class="quiz-create">
    <el-steps :active="currentStep" finish-status="success">
      <el-step title="选择诗词" />
      <el-step title="选择题目" />
      <el-step title="编辑题目" />
      <el-step title="发布设置" />
    </el-steps>

    <div v-show="currentStep === 2" class="step-content">
      <QuizEditor
        ref="editorRef"
        :questions="selectedQuestions"
        @questionsChanged="handleQuestionsChanged"
      />
      
      <div class="step-actions">
        <el-button @click="handlePrevStep">上一步</el-button>
        <el-button type="primary" @click="handleNextStep">下一步</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import QuizEditor from '@/components/quiz/QuizEditor.vue'

const currentStep = ref(2)
const editorRef = ref(null)
const selectedQuestions = ref([])

function handleQuestionsChanged(questions) {
  // 自动保存到本地存储
  localStorage.setItem('draft_questions', JSON.stringify(questions))
}

function handlePrevStep() {
  currentStep.value--
}

function handleNextStep() {
  // 验证题目
  if (!editorRef.value.validate()) {
    return
  }
  
  const questions = editorRef.value.getQuestions()
  
  if (questions.length === 0) {
    ElMessage.warning('请至少添加一道题目')
    return
  }
  
  // 进入下一步
  currentStep.value++
}
</script>
```

### 与其他题目来源组件集成

```vue
<template>
  <div class="question-source-selector">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="从题库选择" name="bank">
        <ExerciseSelector
          :poetry-id="poetryId"
          @update:selected-exercises="handleExercisesSelected"
        />
      </el-tab-pane>
      
      <el-tab-pane label="AI生成" name="generate">
        <QuestionGenerator
          :poetry-id="poetryId"
          @questions-generated="handleQuestionsGenerated"
        />
      </el-tab-pane>
      
      <el-tab-pane label="批量导入" name="import">
        <QuestionImporter
          @questions-imported="handleQuestionsImported"
        />
      </el-tab-pane>
    </el-tabs>

    <!-- 题目编辑器 -->
    <div class="editor-section">
      <h3>题目编辑</h3>
      <QuizEditor
        ref="editorRef"
        :questions="allQuestions"
        @questionsChanged="handleQuestionsChanged"
      />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import QuizEditor from '@/components/quiz/QuizEditor.vue'
import ExerciseSelector from '@/components/quiz/ExerciseSelector.vue'
import QuestionGenerator from '@/components/quiz/QuestionGenerator.vue'
import QuestionImporter from '@/components/quiz/QuestionImporter.vue'

const activeTab = ref('bank')
const allQuestions = ref([])
const editorRef = ref(null)

function handleExercisesSelected(exercises) {
  // 将练习题转换为题目格式
  const questions = exercises.map((ex, index) => ({
    id: `ex_${ex.id}`,
    question_type: ex.question_type,
    content: ex.question,
    options: ex.options,
    correct_answer: ex.answer,
    score: 10,
    difficulty: ex.difficulty,
    explanation: ex.explanation,
    order: allQuestions.value.length + index,
    source_exercise_id: ex.id
  }))
  
  allQuestions.value.push(...questions)
}

function handleQuestionsGenerated(questions) {
  allQuestions.value.push(...questions)
}

function handleQuestionsImported(questions) {
  allQuestions.value.push(...questions)
}

function handleQuestionsChanged(questions) {
  allQuestions.value = questions
}
</script>
```

## 样式定制

组件使用 scoped 样式，如需定制，可以通过以下方式：

### 1. 使用 CSS 变量（推荐）

```vue
<style>
.quiz-editor {
  --primary-color: #409eff;
  --border-color: #e4e7ed;
  --hover-border-color: #c0c4cc;
  --editing-border-color: #409eff;
}
</style>
```

### 2. 深度选择器

```vue
<style>
:deep(.quiz-editor .question-item) {
  border-radius: 12px;
}

:deep(.quiz-editor .question-number) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
</style>
```

## 数据验证

组件内置了完善的数据验证：

### 表单验证规则

- **题型**：必填
- **题目内容**：必填，2-500字符
- **正确答案**：必填
- **分值**：必填，1-100之间的数字

### 选择题特殊验证

- 至少需要2个选项
- 所有选项内容不能为空
- 必须选择正确答案
- 正确答案必须对应已填写的选项

### 自定义验证

```javascript
// 在父组件中添加额外验证
function validateQuestions(questions) {
  // 检查总分是否合理
  const totalScore = questions.reduce((sum, q) => sum + q.score, 0)
  if (totalScore !== 100) {
    ElMessage.warning('题目总分应为100分')
    return false
  }
  
  // 检查题型分布
  const typeCount = {}
  questions.forEach(q => {
    typeCount[q.question_type] = (typeCount[q.question_type] || 0) + 1
  })
  
  if (!typeCount.choice) {
    ElMessage.warning('建议至少包含一道选择题')
    return false
  }
  
  return true
}
```

## 性能优化

### 1. 虚拟滚动（大量题目时）

如果题目数量超过50道，建议使用虚拟滚动：

```vue
<template>
  <virtual-list
    :data-key="'id'"
    :data-sources="questions"
    :data-component="QuestionItem"
    :estimate-size="150"
  />
</template>
```

### 2. 防抖保存

```javascript
import { debounce } from '@/utils/debounce'

const debouncedSave = debounce((questions) => {
  // 保存到服务器
  api.post('/quizzes/draft', { questions })
}, 1000)

function handleQuestionsChanged(questions) {
  debouncedSave(questions)
}
```

## 常见问题

### Q: 如何设置题目的初始顺序？

A: 在传入的题目数组中设置 `order` 属性：

```javascript
const questions = [
  { id: 1, order: 0, ... },
  { id: 2, order: 1, ... },
  { id: 3, order: 2, ... }
]
```

### Q: 如何禁用拖拽功能？

A: 可以通过修改组件或添加 prop 来控制：

```vue
<draggable
  v-model="localQuestions"
  :disabled="disableDrag"
  ...
>
```

### Q: 如何自定义题目ID生成规则？

A: 在添加题目时使用自定义ID：

```javascript
function handleAddQuestion() {
  const newQuestion = {
    id: `custom_${uuid()}`,  // 使用自定义ID
    ...
  }
  localQuestions.value.push(newQuestion)
}
```

### Q: 如何实现题目的批量操作？

A: 可以扩展组件添加批量选择功能：

```vue
<el-checkbox-group v-model="selectedQuestionIds">
  <div v-for="question in questions" :key="question.id">
    <el-checkbox :label="question.id" />
    <!-- 题目内容 -->
  </div>
</el-checkbox-group>

<el-button @click="batchDelete">批量删除</el-button>
<el-button @click="batchUpdateScore">批量修改分值</el-button>
```

## 最佳实践

1. **及时保存**：使用 `questionsChanged` 事件实现自动保存
2. **数据验证**：在提交前调用 `validate()` 方法
3. **用户提示**：操作成功/失败时给予明确反馈
4. **草稿功能**：将编辑中的题目保存到本地存储
5. **撤销功能**：保存操作历史，支持撤销/重做

## 相关组件

- **ExerciseSelector**: 从题库选择练习题
- **QuestionGenerator**: AI生成题目
- **QuestionImporter**: 批量导入题目
- **PoetrySelector**: 诗词选择器

## 更新日志

### v1.0.0 (2024-11-14)
- 初始版本发布
- 支持题目的增删改查
- 支持拖拽排序
- 支持三种题型（选择题、填空题、简答题）
- 完善的表单验证
- 实时总分计算

## 技术栈

- Vue 3 Composition API
- Element Plus
- vue-draggable-next
- Vite

## 许可证

MIT
