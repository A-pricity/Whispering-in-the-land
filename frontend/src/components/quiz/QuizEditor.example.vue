<template>
  <div class="quiz-editor-example">
    <el-card class="example-card">
      <template #header>
        <div class="card-header">
          <span>QuizEditor 组件示例</span>
          <el-button type="primary" size="small" @click="handleSaveQuiz">
            保存测验
          </el-button>
        </div>
      </template>

      <div class="example-content">
        <!-- 测验基本信息 -->
        <el-form :model="quizForm" label-width="100px" class="quiz-form">
          <el-form-item label="测验标题">
            <el-input v-model="quizForm.title" placeholder="请输入测验标题" />
          </el-form-item>
          
          <el-form-item label="测验描述">
            <el-input
              v-model="quizForm.description"
              type="textarea"
              :rows="2"
              placeholder="请输入测验描述"
            />
          </el-form-item>

          <el-form-item label="时间限制">
            <el-input-number
              v-model="quizForm.timeLimit"
              :min="0"
              :max="180"
              :step="5"
            />
            <span style="margin-left: 10px">分钟（0表示不限时）</span>
          </el-form-item>
        </el-form>

        <el-divider />

        <!-- 题目编辑器 -->
        <QuizEditor
          ref="editorRef"
          :questions="questions"
          @questionsChanged="handleQuestionsChanged"
        />

        <!-- 操作按钮 -->
        <div class="actions">
          <el-button @click="handleAddSampleQuestions">
            添加示例题目
          </el-button>
          <el-button @click="handleClearQuestions" type="danger">
            清空所有题目
          </el-button>
          <el-button @click="handleValidateQuestions" type="success">
            验证题目
          </el-button>
          <el-button @click="handleExportQuestions" type="info">
            导出题目JSON
          </el-button>
        </div>

        <!-- 题目统计 -->
        <el-card class="stats-card">
          <template #header>
            <span>题目统计</span>
          </template>
          <el-descriptions :column="3" border>
            <el-descriptions-item label="题目总数">
              {{ questions.length }}
            </el-descriptions-item>
            <el-descriptions-item label="总分">
              {{ totalScore }}
            </el-descriptions-item>
            <el-descriptions-item label="选择题">
              {{ getQuestionTypeCount('choice') }}
            </el-descriptions-item>
            <el-descriptions-item label="填空题">
              {{ getQuestionTypeCount('fill_blank') }}
            </el-descriptions-item>
            <el-descriptions-item label="简答题">
              {{ getQuestionTypeCount('short_answer') }}
            </el-descriptions-item>
            <el-descriptions-item label="平均分值">
              {{ averageScore }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </div>
    </el-card>

    <!-- JSON 预览对话框 -->
    <el-dialog
      v-model="jsonDialogVisible"
      title="题目JSON数据"
      width="70%"
    >
      <el-input
        v-model="jsonData"
        type="textarea"
        :rows="20"
        readonly
      />
      <template #footer>
        <el-button @click="handleCopyJson">复制到剪贴板</el-button>
        <el-button type="primary" @click="jsonDialogVisible = false">
          关闭
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import QuizEditor from './QuizEditor.vue'

// 编辑器引用
const editorRef = ref(null)

// 测验表单
const quizForm = ref({
  title: '《静夜思》测验',
  description: '测试对《静夜思》这首诗的理解程度',
  timeLimit: 30
})

// 题目列表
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
    explanation: '李白是唐代著名诗人，《静夜思》是其代表作之一。',
    order: 0
  },
  {
    id: 2,
    question_type: 'fill_blank',
    content: '床前明月光，疑是____。',
    options: null,
    correct_answer: '地上霜',
    score: 10,
    difficulty: 'easy',
    explanation: '这是《静夜思》的第二句诗。',
    order: 1
  },
  {
    id: 3,
    question_type: 'short_answer',
    content: '请简述《静夜思》表达的思想感情。',
    options: null,
    correct_answer: '表达了诗人在寂静的夜晚思念家乡的情感。',
    score: 20,
    difficulty: 'medium',
    explanation: '可以从诗歌意境、用词等方面分析诗人的思乡之情。',
    order: 2
  }
])

// JSON 对话框
const jsonDialogVisible = ref(false)
const jsonData = ref('')

// 计算属性
const totalScore = computed(() => {
  return questions.value.reduce((sum, q) => sum + (q.score || 0), 0)
})

const averageScore = computed(() => {
  if (questions.value.length === 0) return 0
  return (totalScore.value / questions.value.length).toFixed(1)
})

// 获取题型数量
function getQuestionTypeCount(type) {
  return questions.value.filter(q => q.question_type === type).length
}

// 题目变化处理
function handleQuestionsChanged(newQuestions) {
  console.log('题目已更改:', newQuestions)
  // 这里可以实现自动保存到本地存储
  localStorage.setItem('draft_questions', JSON.stringify(newQuestions))
}

// 添加示例题目
function handleAddSampleQuestions() {
  const sampleQuestions = [
    {
      id: `temp_${Date.now()}_1`,
      question_type: 'choice',
      content: '下列哪个选项不是《静夜思》中的诗句？',
      options: {
        A: '床前明月光',
        B: '疑是地上霜',
        C: '举头望明月',
        D: '春眠不觉晓'
      },
      correct_answer: 'D',
      score: 10,
      difficulty: 'medium',
      explanation: '"春眠不觉晓"出自孟浩然的《春晓》。',
      order: questions.value.length
    },
    {
      id: `temp_${Date.now()}_2`,
      question_type: 'fill_blank',
      content: '举头望明月，____思故乡。',
      options: null,
      correct_answer: '低头',
      score: 10,
      difficulty: 'easy',
      explanation: '这是《静夜思》的最后一句。',
      order: questions.value.length + 1
    }
  ]

  questions.value.push(...sampleQuestions)
  ElMessage.success(`已添加 ${sampleQuestions.length} 道示例题目`)
}

// 清空题目
async function handleClearQuestions() {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有题目吗？此操作不可撤销。',
      '确认清空',
      {
        type: 'warning',
        confirmButtonText: '清空',
        cancelButtonText: '取消'
      }
    )
    
    questions.value = []
    ElMessage.success('已清空所有题目')
  } catch {
    // 用户取消
  }
}

// 验证题目
function handleValidateQuestions() {
  if (!editorRef.value) {
    ElMessage.error('编辑器未初始化')
    return
  }

  const isValid = editorRef.value.validate()
  
  if (isValid) {
    const questions = editorRef.value.getQuestions()
    ElMessage.success(`验证通过！共 ${questions.length} 道题目，总分 ${totalScore.value} 分`)
  } else {
    ElMessage.error('验证失败，请检查题目信息')
  }
}

// 导出题目JSON
function handleExportQuestions() {
  if (!editorRef.value) {
    ElMessage.error('编辑器未初始化')
    return
  }

  const questions = editorRef.value.getQuestions()
  jsonData.value = JSON.stringify(questions, null, 2)
  jsonDialogVisible.value = true
}

// 复制JSON到剪贴板
async function handleCopyJson() {
  try {
    await navigator.clipboard.writeText(jsonData.value)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 保存测验
async function handleSaveQuiz() {
  // 验证题目
  if (!editorRef.value.validate()) {
    ElMessage.error('请完善题目信息')
    return
  }

  // 验证测验信息
  if (!quizForm.value.title) {
    ElMessage.error('请输入测验标题')
    return
  }

  const questions = editorRef.value.getQuestions()
  
  const quizData = {
    ...quizForm.value,
    questions: questions,
    totalScore: totalScore.value
  }

  console.log('保存测验数据:', quizData)
  
  // 这里应该调用API保存到服务器
  // await api.post('/quizzes', quizData)
  
  ElMessage.success('测验保存成功！')
}
</script>

<style scoped>
.quiz-editor-example {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.example-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.example-content {
  padding: 10px 0;
}

.quiz-form {
  margin-bottom: 20px;
}

.actions {
  display: flex;
  gap: 10px;
  margin: 20px 0;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stats-card {
  margin-top: 20px;
}

@media (max-width: 768px) {
  .quiz-editor-example {
    padding: 10px;
  }

  .actions {
    flex-direction: column;
  }

  .actions .el-button {
    width: 100%;
  }
}
</style>
