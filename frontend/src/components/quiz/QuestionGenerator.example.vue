<template>
  <div class="question-generator-example">
    <el-card>
      <template #header>
        <h2>QuestionGenerator 组件示例</h2>
      </template>

      <el-alert
        title="使用说明"
        type="info"
        :closable="false"
        style="margin-bottom: 20px"
      >
        <p>1. 先选择诗词（模拟数据已提供）</p>
        <p>2. 配置生成参数并点击"开始生成"</p>
        <p>3. 等待生成完成后可以编辑、删除或重新生成题目</p>
        <p>4. 点击"确认使用"将题目添加到测验中</p>
      </el-alert>

      <!-- 诗词选择（模拟） -->
      <el-card shadow="never" style="margin-bottom: 20px">
        <template #header>
          <div style="display: flex; justify-content: space-between; align-items: center">
            <span>已选诗词</span>
            <el-button size="small" @click="togglePoetrySelection">
              {{ selectedPoetries.length > 0 ? '清空选择' : '选择示例诗词' }}
            </el-button>
          </div>
        </template>

        <div v-if="selectedPoetries.length === 0" style="text-align: center; color: #999">
          请选择诗词
        </div>
        <div v-else>
          <el-tag
            v-for="poetry in selectedPoetries"
            :key="poetry.id"
            size="large"
            closable
            @close="removePoetry(poetry.id)"
            style="margin-right: 10px; margin-bottom: 10px"
          >
            {{ poetry.title }} - {{ poetry.author }}
          </el-tag>
        </div>
      </el-card>

      <!-- QuestionGenerator 组件 -->
      <QuestionGenerator
        v-if="selectedPoetries.length > 0"
        :poetries="selectedPoetries"
        @questions-generated="handleQuestionsGenerated"
        @update:questions="handleQuestionsUpdate"
      />

      <!-- 结果显示 -->
      <el-card v-if="confirmedQuestions.length > 0" shadow="never" style="margin-top: 20px">
        <template #header>
          <h3>已确认的题目（{{ confirmedQuestions.length }} 道）</h3>
        </template>

        <el-table :data="confirmedQuestions" border>
          <el-table-column type="index" label="序号" width="60" />
          <el-table-column prop="question_type" label="题型" width="100">
            <template #default="{ row }">
              <el-tag :type="getTypeTagType(row.question_type)" size="small">
                {{ getQuestionTypeLabel(row.question_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="content" label="题目内容" min-width="300" show-overflow-tooltip />
          <el-table-column prop="difficulty" label="难度" width="80">
            <template #default="{ row }">
              <el-tag :type="getDifficultyTagType(row.difficulty)" size="small">
                {{ getDifficultyLabel(row.difficulty) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="score" label="分值" width="80" />
        </el-table>
      </el-card>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import QuestionGenerator from './QuestionGenerator.vue'

// 模拟诗词数据
const mockPoetries = [
  {
    id: '550e8400-e29b-41d4-a716-446655440001',
    title: '静夜思',
    author: '李白',
    dynasty: '唐',
    grade_level: 'primary'
  },
  {
    id: '550e8400-e29b-41d4-a716-446655440002',
    title: '春晓',
    author: '孟浩然',
    dynasty: '唐',
    grade_level: 'primary'
  },
  {
    id: '550e8400-e29b-41d4-a716-446655440003',
    title: '登鹳雀楼',
    author: '王之涣',
    dynasty: '唐',
    grade_level: 'primary'
  }
]

const selectedPoetries = ref([])
const confirmedQuestions = ref([])

// 切换诗词选择
function togglePoetrySelection() {
  if (selectedPoetries.value.length > 0) {
    selectedPoetries.value = []
  } else {
    selectedPoetries.value = [...mockPoetries]
  }
}

// 移除诗词
function removePoetry(poetryId) {
  selectedPoetries.value = selectedPoetries.value.filter(p => p.id !== poetryId)
}

// 处理题目生成完成
function handleQuestionsGenerated(questions) {
  console.log('题目生成完成:', questions)
  ElMessage.success(`成功生成 ${questions.length} 道题目`)
}

// 处理题目确认
function handleQuestionsUpdate(questions) {
  confirmedQuestions.value = questions
  ElMessage.success(`已添加 ${questions.length} 道题目到测验`)
}

// 工具函数
function getQuestionTypeLabel(type) {
  const labels = {
    choice: '选择题',
    fill_blank: '填空题',
    short_answer: '简答题'
  }
  return labels[type] || type
}

function getTypeTagType(type) {
  const types = {
    choice: 'primary',
    fill_blank: 'warning',
    short_answer: 'success'
  }
  return types[type] || 'info'
}

function getDifficultyLabel(difficulty) {
  const labels = {
    easy: '简单',
    medium: '中等',
    hard: '困难'
  }
  return labels[difficulty] || difficulty
}

function getDifficultyTagType(difficulty) {
  const types = {
    easy: 'success',
    medium: 'warning',
    hard: 'danger'
  }
  return types[difficulty] || 'info'
}
</script>

<style scoped>
.question-generator-example {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.question-generator-example h2 {
  margin: 0;
  font-size: 20px;
}

.question-generator-example h3 {
  margin: 0;
  font-size: 16px;
}
</style>
