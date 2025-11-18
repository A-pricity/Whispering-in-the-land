<template>
  <div class="quiz-result-container">
    <el-card v-loading="loading" class="result-card">
      <!-- 成绩展示 -->
      <div class="score-section">
        <div class="score-circle">
          <el-progress
            type="circle"
            :percentage="scorePercentage"
            :width="200"
            :stroke-width="15"
            :color="getScoreColor(scorePercentage)"
          >
            <template #default>
              <div class="score-content">
                <div class="score-value">{{ result.score }}</div>
                <div class="score-label">分</div>
              </div>
            </template>
          </el-progress>
        </div>

        <div class="score-stats">
          <div class="stat-item">
            <span class="stat-label">总题数</span>
            <span class="stat-value">{{ result.total_questions }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">正确数</span>
            <span class="stat-value correct">{{ result.correct_count }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">错误数</span>
            <span class="stat-value wrong">{{ result.total_questions - result.correct_count }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">正确率</span>
            <span class="stat-value">{{ scorePercentage }}%</span>
          </div>
        </div>
      </div>

      <!-- AI鼓励 -->
      <div v-if="encouragement" class="encouragement-section">
        <div class="encouragement-header">
          <el-icon class="encouragement-icon"><ChatDotRound /></el-icon>
          <h3>AI鼓励师</h3>
          <el-button
            v-if="encouragement.audio_url"
            type="primary"
            size="small"
            circle
            @click="playAudio"
          >
            <el-icon><VideoPlay /></el-icon>
          </el-button>
        </div>
        <div class="encouragement-content">
          <p class="encouragement-text">{{ encouragement.content }}</p>
          <img
            v-if="encouragement.image_url"
            :src="encouragement.image_url"
            alt="鼓励配图"
            class="encouragement-image"
          />
          <audio
            v-if="encouragement.audio_url"
            ref="audioPlayer"
            :src="encouragement.audio_url"
            @ended="isPlaying = false"
          />
        </div>
      </div>

      <!-- 答题详情 -->
      <div class="details-section">
        <h3 class="section-title">答题详情</h3>
        <div class="question-results">
          <div
            v-for="(item, index) in result.results"
            :key="item.question_id"
            class="result-item"
            :class="{ 'correct': item.is_correct, 'wrong': !item.is_correct }"
          >
            <div class="result-header">
              <div class="result-title">
                <span class="question-number">第 {{ index + 1 }} 题</span>
                <el-tag :type="item.is_correct ? 'success' : 'danger'" size="small">
                  {{ item.is_correct ? '正确' : '错误' }}
                </el-tag>
                <el-tag :type="getQuestionTypeTag(item.question_type)" size="small">
                  {{ QUESTION_TYPE_LABELS[item.question_type] }}
                </el-tag>
              </div>
            </div>

            <div class="result-content">
              <div class="question-text">
                {{ item.question || item.question_text || item.content || item.exercise?.question_text || item.exercise?.question || '题目数据异常，请联系管理员' }}
              </div>

              <div class="answer-section">
                <div class="answer-item">
                  <span class="answer-label">你的答案：</span>
                  <span class="answer-value" :class="{ 'wrong-answer': !item.is_correct }">
                    {{ item.student_answer || '未作答' }}
                  </span>
                </div>
                <div v-if="!item.is_correct" class="answer-item">
                  <span class="answer-label">正确答案：</span>
                  <span class="answer-value correct-answer">{{ item.correct_answer }}</span>
                </div>
              </div>

              <div v-if="item.explanation && !item.is_correct" class="explanation">
                <div class="explanation-header">
                  <el-icon><InfoFilled /></el-icon>
                  <span>解析</span>
                </div>
                <div class="explanation-content">{{ item.explanation }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="action-section">
        <el-button type="primary" @click="handleViewWrongQuestions">
          <el-icon><Document /></el-icon>
          查看错题本
        </el-button>
        <el-button @click="handleBackToList">
          <el-icon><Back /></el-icon>
          返回列表
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ChatDotRound, InfoFilled, Document, Back, VideoPlay } from '@element-plus/icons-vue'
import { QUESTION_TYPE_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const result = ref({
  score: 0,
  total_questions: 0,
  correct_count: 0,
  results: []
})
const encouragement = ref(null)
const audioPlayer = ref(null)
const isPlaying = ref(false)

const scorePercentage = computed(() => {
  if (result.value.total_questions === 0) return 0
  return Math.round((result.value.correct_count / result.value.total_questions) * 100)
})

// 获取测验结果
async function fetchQuizResult() {
  loading.value = true
  try {
    const response = await api.get(`/quizzes/results/${route.params.id}`)
    result.value = response.data
    encouragement.value = response.data.encouragement
  } catch (error) {
    ElMessage.error('获取测验结果失败')
    router.back()
  } finally {
    loading.value = false
  }
}

// 获取分数颜色
function getScoreColor(percentage) {
  if (percentage >= 90) return '#67c23a'
  if (percentage >= 80) return '#409eff'
  if (percentage >= 60) return '#e6a23c'
  return '#f56c6c'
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

// 查看错题本
function handleViewWrongQuestions() {
  router.push({ name: 'WrongQuestions' })
}

// 返回列表
function handleBackToList() {
  router.push({ name: 'Quizzes' })
}

// 播放音频
function playAudio() {
  if (audioPlayer.value) {
    if (isPlaying.value) {
      audioPlayer.value.pause()
      isPlaying.value = false
    } else {
      audioPlayer.value.play()
      isPlaying.value = true
    }
  }
}

onMounted(() => {
  fetchQuizResult()
})
</script>

<style scoped>
.quiz-result-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.result-card {
  padding: 20px;
}

.score-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  margin-bottom: 30px;
  color: white;
}

.score-circle {
  margin-bottom: 30px;
}

.score-content {
  text-align: center;
}

.score-value {
  font-size: 48px;
  font-weight: 700;
  line-height: 1;
}

.score-label {
  font-size: 18px;
  margin-top: 5px;
}

.score-stats {
  display: flex;
  gap: 40px;
  flex-wrap: wrap;
  justify-content: center;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.stat-label {
  font-size: 14px;
  opacity: 0.9;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
}

.stat-value.correct {
  color: #67c23a;
}

.stat-value.wrong {
  color: #f56c6c;
}

.encouragement-section {
  padding: 30px;
  background: #f0f9ff;
  border-radius: 12px;
  margin-bottom: 30px;
  border: 2px solid #409eff;
}

.encouragement-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.encouragement-icon {
  font-size: 24px;
  color: #409eff;
}

.encouragement-header h3 {
  font-size: 20px;
  color: #333;
  margin: 0;
}

.encouragement-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.encouragement-text {
  font-size: 16px;
  line-height: 1.8;
  color: #555;
  margin: 0;
}

.encouragement-image {
  max-width: 400px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.details-section {
  margin-bottom: 30px;
}

.section-title {
  font-size: 20px;
  color: #333;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 2px solid #eee;
}

.question-results {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.result-item {
  padding: 20px;
  border-radius: 8px;
  border: 2px solid #eee;
  transition: all 0.3s;
}

.result-item.correct {
  border-color: #67c23a;
  background: #f0f9ff;
}

.result-item.wrong {
  border-color: #f56c6c;
  background: #fef0f0;
}

.result-header {
  margin-bottom: 15px;
}

.result-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.question-number {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.result-content {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.question-text {
  font-size: 15px;
  line-height: 1.8;
  color: #333;
  padding: 15px;
  background: white;
  border-radius: 4px;
}

.answer-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.answer-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px;
  background: white;
  border-radius: 4px;
}

.answer-label {
  font-weight: 600;
  color: #666;
  white-space: nowrap;
}

.answer-value {
  flex: 1;
  color: #333;
}

.wrong-answer {
  color: #f56c6c;
  text-decoration: line-through;
}

.correct-answer {
  color: #67c23a;
  font-weight: 600;
}

.explanation {
  padding: 15px;
  background: #fffbf0;
  border-left: 4px solid #e6a23c;
  border-radius: 4px;
}

.explanation-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #e6a23c;
  margin-bottom: 10px;
}

.explanation-content {
  font-size: 14px;
  line-height: 1.8;
  color: #666;
}

.action-section {
  display: flex;
  justify-content: center;
  gap: 15px;
  padding-top: 20px;
  border-top: 2px solid #eee;
}

@media (max-width: 768px) {
  .score-stats {
    gap: 20px;
  }

  .encouragement-image {
    max-width: 100%;
  }

  .action-section {
    flex-direction: column;
  }
}
</style>
