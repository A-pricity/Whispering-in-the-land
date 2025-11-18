<template>
  <div class="quiz-taking-container">
    <el-card v-loading="loading" class="quiz-card">
      <!-- 顶部信息栏 -->
      <div class="quiz-header">
        <div class="quiz-info">
          <h2>{{ quizInfo.poetry_title }}</h2>
          <p class="quiz-meta">
            共 {{ questions.length }} 题 | 
            已答 {{ answeredCount }} 题
          </p>
        </div>
        <div class="timer-section">
          <div v-if="timeLimit > 0" class="timer" :class="{ 'timer-warning': timeRemaining < 300 }">
            <el-icon><Clock /></el-icon>
            <span>{{ formatTime(timeRemaining) }}</span>
          </div>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            提交测验
          </el-button>
        </div>
      </div>

      <!-- 题目导航 -->
      <div class="question-nav">
        <div
          v-for="(q, index) in questions"
          :key="q.id"
          class="nav-item"
          :class="{
            'active': currentQuestionIndex === index,
            'answered': answers[q.id] !== undefined && answers[q.id] !== ''
          }"
          @click="currentQuestionIndex = index"
        >
          {{ index + 1 }}
        </div>
      </div>

      <!-- 题目内容 -->
      <div v-if="currentQuestion" class="question-content">
        <div class="question-header">
          <span class="question-number">第 {{ currentQuestionIndex + 1 }} 题</span>
          <el-tag :type="getQuestionTypeTag(currentQuestion.question_type)">
            {{ QUESTION_TYPE_LABELS[currentQuestion.question_type] }}
          </el-tag>
        </div>

        <div class="question-text">
          {{ currentQuestion.question || currentQuestion.question_text || currentQuestion.content || '题目内容加载中...' }}
        </div>

        <!-- 选择题 -->
        <div v-if="currentQuestion.question_type === 'choice'" class="answer-section">
          <el-radio-group v-model="answers[currentQuestion.id]" class="choice-group">
            <el-radio
              v-for="(option, index) in getOptions(currentQuestion.options)"
              :key="index"
              :label="option.key"
              class="choice-option"
            >
              <span class="option-key">{{ option.key }}.</span>
              <span class="option-text">{{ option.value }}</span>
            </el-radio>
          </el-radio-group>
        </div>

        <!-- 填空题 -->
        <div v-else-if="currentQuestion.question_type === 'fill_blank'" class="answer-section">
          <el-input
            v-model="answers[currentQuestion.id]"
            type="textarea"
            :rows="3"
            placeholder="请输入答案"
            maxlength="200"
            show-word-limit
          />
        </div>

        <!-- 简答题 -->
        <div v-else-if="currentQuestion.question_type === 'short_answer'" class="answer-section">
          <el-input
            v-model="answers[currentQuestion.id]"
            type="textarea"
            :rows="6"
            placeholder="请输入答案"
            maxlength="500"
            show-word-limit
          />
        </div>
      </div>

      <!-- 底部导航按钮 -->
      <div class="question-footer">
        <el-button
          :disabled="currentQuestionIndex === 0"
          @click="handlePrevious"
        >
          上一题
        </el-button>
        <el-button
          v-if="currentQuestionIndex < questions.length - 1"
          type="primary"
          @click="handleNext"
        >
          下一题
        </el-button>
        <el-button
          v-else
          type="success"
          @click="handleSubmit"
          :loading="submitting"
        >
          提交测验
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Clock } from '@element-plus/icons-vue'
import { QUESTION_TYPE_LABELS } from '@/utils/constants'
import { formatQuizOptions } from '@/utils/helpers'
import api from '@/utils/api'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const submitting = ref(false)
const quizInfo = ref({})
const questions = ref([])
const answers = ref({})
const currentQuestionIndex = ref(0)
const timeLimit = ref(0)
const timeRemaining = ref(0)
let timerInterval = null

const currentQuestion = computed(() => {
  return questions.value[currentQuestionIndex.value]
})

const answeredCount = computed(() => {
  return Object.values(answers.value).filter(a => a !== undefined && a !== '').length
})

// 获取测验信息
async function fetchQuizInfo() {
  loading.value = true
  try {
    const response = await api.get(`/quizzes/${route.params.id}`)
    quizInfo.value = response.data
    questions.value = response.data.questions || []
    timeLimit.value = response.data.time_limit || 0
    
    // 初始化答案对象
    questions.value.forEach(q => {
      answers.value[q.id] = ''
    })

    // 启动计时器
    if (timeLimit.value > 0) {
      timeRemaining.value = timeLimit.value * 60 // 转换为秒
      startTimer()
    }
  } catch (error) {
    ElMessage.error('获取测验信息失败')
    router.back()
  } finally {
    loading.value = false
  }
}

// 启动计时器
function startTimer() {
  timerInterval = setInterval(() => {
    timeRemaining.value--
    
    if (timeRemaining.value <= 0) {
      clearInterval(timerInterval)
      ElMessage.warning('测验时间已到，自动提交')
      handleSubmit()
    }
  }, 1000)
}

// 格式化时间
function formatTime(seconds) {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60
  
  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
  }
  return `${minutes}:${String(secs).padStart(2, '0')}`
}

// 获取题型标签类型
function getQuestionTypeTag(type) {
  const typeMap = {
    'choice': 'primary',
    'fill_blank': 'success',
    'short_answer': 'warning'
  }
  return typeMap[type] || 'info'
}

// 处理选项格式
function getOptions(options) {
  return formatQuizOptions(options)
}

// 上一题
function handlePrevious() {
  if (currentQuestionIndex.value > 0) {
    currentQuestionIndex.value--
  }
}

// 下一题
function handleNext() {
  if (currentQuestionIndex.value < questions.value.length - 1) {
    currentQuestionIndex.value++
  }
}

// 提交测验
async function handleSubmit() {
  // 检查是否有未答题目
  const unansweredCount = questions.value.length - answeredCount.value
  
  if (unansweredCount > 0) {
    try {
      await ElMessageBox.confirm(
        `还有 ${unansweredCount} 道题未作答，确定要提交吗？`,
        '确认提交',
        {
          confirmButtonText: '确定提交',
          cancelButtonText: '继续答题',
          type: 'warning'
        }
      )
    } catch {
      return
    }
  }

  submitting.value = true
  try {
    // 构建答案数组
    const answerList = questions.value.map(q => ({
      question_id: q.id,
      answer: answers.value[q.id] || ''
    }))

    const response = await api.post(`/quizzes/${route.params.id}/submit`, {
      answers: answerList
    })

    // 停止计时器
    if (timerInterval) {
      clearInterval(timerInterval)
    }

    ElMessage.success('测验提交成功')
    
    // 跳转到结果页面
    router.push({
      name: 'QuizResult',
      params: { id: response.data.quiz_record_id }
    })
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    submitting.value = false
  }
}

// 页面离开前提醒
function handleBeforeUnload(e) {
  e.preventDefault()
  e.returnValue = ''
}

onMounted(() => {
  fetchQuizInfo()
  window.addEventListener('beforeunload', handleBeforeUnload)
})

onUnmounted(() => {
  if (timerInterval) {
    clearInterval(timerInterval)
  }
  window.removeEventListener('beforeunload', handleBeforeUnload)
})
</script>

<style scoped>
.quiz-taking-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.quiz-card {
  min-height: 600px;
}

.quiz-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 20px;
  border-bottom: 2px solid #eee;
  margin-bottom: 20px;
}

.quiz-info h2 {
  font-size: 24px;
  color: #333;
  margin: 0 0 8px 0;
}

.quiz-meta {
  font-size: 14px;
  color: #666;
  margin: 0;
}

.timer-section {
  display: flex;
  align-items: center;
  gap: 15px;
}

.timer {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 600;
  color: #409eff;
  padding: 8px 16px;
  background: #ecf5ff;
  border-radius: 4px;
}

.timer-warning {
  color: #f56c6c;
  background: #fef0f0;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.question-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 20px;
}

.nav-item {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid #dcdfe6;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s;
  background: white;
}

.nav-item:hover {
  border-color: #409eff;
  color: #409eff;
}

.nav-item.active {
  border-color: #409eff;
  background: #409eff;
  color: white;
}

.nav-item.answered {
  border-color: #67c23a;
  background: #f0f9ff;
  color: #67c23a;
}

.nav-item.answered.active {
  background: #67c23a;
  color: white;
}

.question-content {
  padding: 20px;
  background: #fafafa;
  border-radius: 8px;
  margin-bottom: 20px;
  min-height: 400px;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.question-number {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.question-text {
  font-size: 16px;
  line-height: 1.8;
  color: #333;
  margin-bottom: 30px;
  padding: 20px;
  background: white;
  border-radius: 4px;
  border-left: 4px solid #409eff;
}

.answer-section {
  padding: 20px;
  background: white;
  border-radius: 4px;
}

.choice-group {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.choice-option {
  padding: 15px;
  border: 2px solid #eee;
  border-radius: 4px;
  transition: all 0.3s;
  display: flex;
  align-items: center;
}

.choice-option:hover {
  border-color: #409eff;
  background: #ecf5ff;
}

.option-key {
  font-weight: 600;
  margin-right: 10px;
  color: #409eff;
}

.option-text {
  flex: 1;
}

.question-footer {
  display: flex;
  justify-content: center;
  gap: 15px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

@media (max-width: 768px) {
  .quiz-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .timer-section {
    width: 100%;
    justify-content: space-between;
  }

  .question-nav {
    gap: 5px;
  }

  .nav-item {
    width: 35px;
    height: 35px;
  }
}
</style>
