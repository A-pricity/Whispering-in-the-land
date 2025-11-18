<template>
  <div class="question-importer-example">
    <h2>QuestionImporter 组件示例</h2>

    <el-card class="example-card">
      <template #header>
        <h3>示例 1: 基本用法</h3>
      </template>

      <QuestionImporter
        @questions-imported="handleQuestionsImported"
      />

      <el-divider />

      <div v-if="importedQuestions.length > 0" class="result-display">
        <h4>已导入的题目 ({{ importedQuestions.length }})</h4>
        <el-table :data="importedQuestions" border>
          <el-table-column prop="question_type" label="题型" width="100">
            <template #default="{ row }">
              {{ getQuestionTypeLabel(row.question_type) }}
            </template>
          </el-table-column>
          <el-table-column prop="content" label="题目内容" />
          <el-table-column prop="score" label="分值" width="80" />
          <el-table-column prop="difficulty" label="难度" width="80">
            <template #default="{ row }">
              {{ getDifficultyLabel(row.difficulty) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>

    <el-card class="example-card">
      <template #header>
        <h3>示例 2: 关联诗词ID</h3>
      </template>

      <el-form inline>
        <el-form-item label="选择诗词">
          <el-select v-model="selectedPoetryId" placeholder="请选择诗词">
            <el-option
              v-for="poetry in mockPoetries"
              :key="poetry.id"
              :label="`${poetry.title} - ${poetry.author}`"
              :value="poetry.id"
            />
          </el-select>
        </el-form-item>
      </el-form>

      <QuestionImporter
        :poetry-id="selectedPoetryId"
        @questions-imported="handleQuestionsImportedWithPoetry"
      />
    </el-card>

    <el-card class="example-card">
      <template #header>
        <h3>示例 3: 在测验创建流程中使用</h3>
      </template>

      <el-steps :active="currentStep" finish-status="success" align-center>
        <el-step title="选择诗词" />
        <el-step title="选择题目来源" />
        <el-step title="配置题目" />
        <el-step title="完成" />
      </el-steps>

      <div class="step-content">
        <!-- 步骤 1: 选择诗词 -->
        <div v-if="currentStep === 0">
          <el-select
            v-model="quizPoetryId"
            placeholder="请选择诗词"
            style="width: 100%"
          >
            <el-option
              v-for="poetry in mockPoetries"
              :key="poetry.id"
              :label="`${poetry.title} - ${poetry.author}`"
              :value="poetry.id"
            />
          </el-select>
          <el-button
            type="primary"
            :disabled="!quizPoetryId"
            @click="currentStep++"
            style="margin-top: 20px"
          >
            下一步
          </el-button>
        </div>

        <!-- 步骤 2: 选择题目来源 -->
        <div v-if="currentStep === 1">
          <el-radio-group v-model="questionSource" style="margin-bottom: 20px">
            <el-radio-button value="bank">从题库选择</el-radio-button>
            <el-radio-button value="generate">AI生成</el-radio-button>
            <el-radio-button value="import">批量导入</el-radio-button>
          </el-radio-group>
          <el-button @click="currentStep--">上一步</el-button>
          <el-button
            type="primary"
            :disabled="!questionSource"
            @click="currentStep++"
          >
            下一步
          </el-button>
        </div>

        <!-- 步骤 3: 配置题目 -->
        <div v-if="currentStep === 2">
          <div v-if="questionSource === 'import'">
            <QuestionImporter
              :poetry-id="quizPoetryId"
              @questions-imported="handleQuizQuestionsImported"
            />
          </div>
          <div v-else>
            <p>其他题目来源的组件...</p>
          </div>
          <el-button @click="currentStep--" style="margin-top: 20px">
            上一步
          </el-button>
        </div>

        <!-- 步骤 4: 完成 -->
        <div v-if="currentStep === 3">
          <el-result
            icon="success"
            title="题目导入成功"
            :sub-title="`已导入 ${quizQuestions.length} 道题目`"
          >
            <template #extra>
              <el-button type="primary" @click="resetQuizCreation">
                创建新测验
              </el-button>
            </template>
          </el-result>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import QuestionImporter from './QuestionImporter.vue'
import { ElMessage } from 'element-plus'

// 示例 1: 基本用法
const importedQuestions = ref([])

function handleQuestionsImported(questions) {
  importedQuestions.value = questions
  ElMessage.success(`成功导入 ${questions.length} 道题目`)
}

// 示例 2: 关联诗词ID
const selectedPoetryId = ref('')
const mockPoetries = ref([
  { id: 'poetry-1', title: '静夜思', author: '李白' },
  { id: 'poetry-2', title: '春晓', author: '孟浩然' },
  { id: 'poetry-3', title: '登鹳雀楼', author: '王之涣' }
])

function handleQuestionsImportedWithPoetry(questions) {
  console.log('导入的题目（关联诗词）:', questions)
  ElMessage.success(`成功导入 ${questions.length} 道题目，已关联到诗词`)
}

// 示例 3: 在测验创建流程中使用
const currentStep = ref(0)
const quizPoetryId = ref('')
const questionSource = ref('')
const quizQuestions = ref([])

function handleQuizQuestionsImported(questions) {
  quizQuestions.value = questions
  currentStep.value = 3
  ElMessage.success(`成功导入 ${questions.length} 道题目`)
}

function resetQuizCreation() {
  currentStep.value = 0
  quizPoetryId.value = ''
  questionSource.value = ''
  quizQuestions.value = []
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

function getDifficultyLabel(difficulty) {
  const labels = {
    easy: '简单',
    medium: '中等',
    hard: '困难'
  }
  return labels[difficulty] || difficulty
}
</script>

<style scoped>
.question-importer-example {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.question-importer-example h2 {
  margin-bottom: 30px;
  color: #303133;
}

.example-card {
  margin-bottom: 30px;
}

.example-card h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
}

.result-display {
  margin-top: 20px;
}

.result-display h4 {
  margin-bottom: 15px;
  color: #606266;
}

.step-content {
  margin-top: 30px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  min-height: 300px;
}
</style>
