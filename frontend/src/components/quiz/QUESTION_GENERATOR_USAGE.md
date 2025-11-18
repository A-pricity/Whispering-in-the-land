# QuestionGenerator 组件使用说明

## 概述

`QuestionGenerator.vue` 是一个用于 AI 生成测验题目的 Vue 组件。它提供了配置界面、进度显示和结果预览功能。

## 功能特性

### 1. 生成配置（子任务 8.1）
- **题型数量配置**：支持配置选择题、填空题、简答题的数量（0-20道）
- **难度选择**：简单、中等、困难三个难度级别
- **自定义要求**：支持输入特殊生成要求（最多500字）
- **开始生成按钮**：至少选择一种题型后才能开始生成

### 2. 生成进度显示（子任务 8.2）
- **WebSocket 连接**：实时监听生成进度
- **进度条**：显示当前生成进度百分比
- **状态信息**：显示当前生成状态和已完成数量
- **取消功能**：支持取消正在进行的生成任务

### 3. 生成结果预览（子任务 8.3）
- **题目列表**：显示所有生成的题目
- **题目详情**：显示题目内容、选项、答案、解析
- **编辑功能**：支持编辑单个题目的所有属性
- **删除功能**：支持删除不满意的题目
- **重新生成**：支持重新生成单个题目或全部题目
- **确认使用**：将生成的题目添加到测验中

## 使用方法

### 基本用法

```vue
<template>
  <QuestionGenerator
    :poetries="selectedPoetries"
    @questions-generated="handleQuestionsGenerated"
    @update:questions="handleQuestionsUpdate"
  />
</template>

<script setup>
import { ref } from 'vue'
import QuestionGenerator from '@/components/quiz/QuestionGenerator.vue'

const selectedPoetries = ref([
  { id: 'uuid-1', title: '静夜思', author: '李白' },
  { id: 'uuid-2', title: '春晓', author: '孟浩然' }
])

function handleQuestionsGenerated(questions) {
  console.log('生成完成:', questions)
}

function handleQuestionsUpdate(questions) {
  console.log('用户确认使用:', questions)
  // 将题目添加到测验中
}
</script>
```

### Props

| 属性 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| poetries | Array | 是 | [] | 选中的诗词列表，每个诗词对象需包含 id 属性 |

### Events

| 事件名 | 参数 | 说明 |
|--------|------|------|
| questions-generated | questions: Array | 题目生成完成时触发，返回生成的题目数组 |
| update:questions | questions: Array | 用户点击"确认使用"时触发，返回最终的题目数组 |

### 题目数据结构

```javascript
{
  tempId: 'temp_1234567890_0',  // 临时ID
  poetry_id: 'uuid',             // 诗词ID
  question_type: 'choice',       // 题型：choice, fill_blank, short_answer
  content: '题目内容',           // 题目内容
  options: ['选项A', '选项B'],   // 选择题选项（仅选择题）
  correct_answer: 'A',           // 正确答案
  score: 10,                     // 分值
  difficulty: 'medium',          // 难度：easy, medium, hard
  explanation: '答案解析'        // 解析（可选）
}
```

## WebSocket 事件

组件监听以下 WebSocket 事件：

### task_progress
任务进度更新事件
```javascript
{
  task_id: 'task-uuid',
  completed: 2,
  message: '正在生成第2首诗词的题目...'
}
```

### task_completed
任务完成事件
```javascript
{
  task_id: 'task-uuid',
  result: {
    exercises: [
      // 生成的题目数组
    ]
  }
}
```

### task_failed
任务失败事件
```javascript
{
  task_id: 'task-uuid',
  error: '错误信息'
}
```

## API 接口

### POST /api/v1/exercises/generate-batch

批量生成题目接口

**请求体：**
```json
{
  "poetry_ids": ["uuid1", "uuid2"],
  "question_config": {
    "choice_count": 5,
    "fill_blank_count": 3,
    "short_answer_count": 2,
    "difficulty": "medium",
    "custom_requirements": "侧重考查诗歌意境"
  }
}
```

**响应：**
```json
{
  "task_id": "task-uuid"
}
```

## 注意事项

1. **WebSocket 连接**：组件依赖 WebSocket 连接来接收生成进度，确保在使用前已建立连接
2. **诗词数据**：必须传入至少一首诗词才能开始生成
3. **题型配置**：至少选择一种题型（数量 > 0）才能开始生成
4. **生成时间**：生成时间取决于诗词数量和题目数量，请耐心等待
5. **编辑保存**：编辑题目后需要点击"保存"才会更新题目
6. **确认使用**：点击"确认使用"后才会触发 `update:questions` 事件

## 样式定制

组件使用 scoped 样式，如需定制样式，可以通过以下方式：

```vue
<style>
/* 覆盖卡片样式 */
.question-generator .el-card {
  border-radius: 12px;
}

/* 覆盖题目项样式 */
.question-generator .question-item {
  background: #f5f7fa;
}
</style>
```

## 完整示例

```vue
<template>
  <div class="quiz-create-page">
    <el-steps :active="currentStep" align-center>
      <el-step title="选择诗词" />
      <el-step title="生成题目" />
      <el-step title="编辑测验" />
    </el-steps>

    <!-- 步骤1：选择诗词 -->
    <div v-if="currentStep === 0">
      <PoetrySelector
        v-model:selected="selectedPoetries"
        @confirm="currentStep = 1"
      />
    </div>

    <!-- 步骤2：生成题目 -->
    <div v-if="currentStep === 1">
      <QuestionGenerator
        :poetries="selectedPoetries"
        @update:questions="handleQuestionsConfirmed"
      />
    </div>

    <!-- 步骤3：编辑测验 -->
    <div v-if="currentStep === 2">
      <QuizEditor
        v-model:questions="quizQuestions"
        @save="handleSaveQuiz"
      />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import QuestionGenerator from '@/components/quiz/QuestionGenerator.vue'

const currentStep = ref(0)
const selectedPoetries = ref([])
const quizQuestions = ref([])

function handleQuestionsConfirmed(questions) {
  quizQuestions.value = questions
  currentStep.value = 2
}

function handleSaveQuiz() {
  // 保存测验逻辑
}
</script>
```

## 相关组件

- `PoetrySelector.vue` - 诗词选择器
- `QuestionSelector.vue` - 题库选择器
- `QuestionImporter.vue` - 批量导入器
- `QuizEditor.vue` - 题目编辑器

## 技术栈

- Vue 3 Composition API
- Element Plus
- WebSocket (实时通信)
- Axios (HTTP 请求)

## 更新日志

### v1.0.0 (2024-11-14)
- ✅ 实现题型数量配置
- ✅ 实现难度选择
- ✅ 实现自定义要求输入
- ✅ 实现 WebSocket 进度监听
- ✅ 实现进度条显示
- ✅ 实现生成结果预览
- ✅ 实现题目编辑功能
- ✅ 实现题目删除功能
- ✅ 实现单个题目重新生成
- ✅ 实现全部重新生成
