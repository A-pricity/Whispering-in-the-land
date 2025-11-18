<template>
  <div class="quiz-list-container">
    <div class="page-header">
      <div>
        <h1>{{ isStudent ? '可用测验' : '测验历史' }}</h1>
        <p class="subtitle">{{ isStudent ? '查看并参加老师发布的测验' : '查看你的测验记录和成绩' }}</p>
      </div>
      <el-button v-if="!isStudent" type="primary" @click="handleCreateQuiz">
        <el-icon><Plus /></el-icon>
        创建测验
      </el-button>
    </div>

    <!-- 切换标签 (学生端) -->
    <el-card v-if="isStudent" class="tabs-card">
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="可用测验" name="available">
          <template #label>
            <span class="tab-label">
              <el-icon><Document /></el-icon>
              可用测验
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane label="测验历史" name="history">
          <template #label>
            <span class="tab-label">
              <el-icon><Clock /></el-icon>
              测验历史
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 统计卡片 (仅历史记录显示) -->
    <div v-if="!isStudent || activeTab === 'history'" class="stats-cards">
      <el-card class="stat-card">
        <el-statistic title="总测验数" :value="stats.total_quizzes" />
      </el-card>
      <el-card class="stat-card">
        <el-statistic title="平均分" :value="stats.average_score" :precision="1" suffix="分" />
      </el-card>
      <el-card class="stat-card">
        <el-statistic title="最高分" :value="stats.highest_score" :precision="1" suffix="分" />
      </el-card>
      <el-card class="stat-card">
        <el-statistic title="平均正确率" :value="stats.average_accuracy" :precision="1" suffix="%" />
      </el-card>
    </div>

    <!-- 筛选条件 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" class="filter-form">
        <el-form-item v-if="isStudent && activeTab === 'available'" label="搜索">
          <el-input
            v-model="filterForm.search"
            placeholder="搜索测验标题"
            clearable
            style="width: 250px"
            @clear="handleFilter"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="诗词">
          <el-select
            v-model="filterForm.poetry_id"
            placeholder="全部诗词"
            clearable
            filterable
            style="width: 200px"
            @change="handleFilter"
          >
            <el-option
              v-for="poetry in poetryList"
              :key="poetry.id"
              :label="poetry.title"
              :value="poetry.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item v-if="!isStudent || activeTab === 'history'" label="时间范围">
          <el-date-picker
            v-model="filterForm.date_range"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width: 300px"
            @change="handleFilter"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            筛选
          </el-button>
          <el-button @click="handleReset">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 可用测验列表 (学生端) -->
    <el-card v-if="isStudent && activeTab === 'available'" v-loading="loading" class="quiz-card">
      <el-empty v-if="!loading && availableQuizzes.length === 0" description="暂无可用测验">
        <p>老师还没有发布测验</p>
      </el-empty>

      <div v-else class="available-quizzes">
        <div
          v-for="quiz in availableQuizzes"
          :key="quiz.id"
          class="quiz-item"
        >
          <div class="quiz-header">
            <div class="quiz-info">
              <h3>{{ quiz.title }}</h3>
              <p v-if="quiz.description" class="quiz-description">{{ quiz.description }}</p>
              <div class="quiz-meta">
                <el-tag type="success" size="small">
                  <el-icon><Document /></el-icon>
                  {{ quiz.question_count }} 道题
                </el-tag>
                <el-tag v-if="quiz.time_limit" type="warning" size="small">
                  <el-icon><Clock /></el-icon>
                  {{ quiz.time_limit }} 分钟
                </el-tag>
                <span class="publish-date">发布于 {{ formatDateTime(quiz.published_at) }}</span>
              </div>
            </div>
            <div class="quiz-actions">
              <el-button
                v-if="quiz.is_completed"
                type="success"
                plain
                @click="handleViewResult(quiz.quiz_record_id)"
              >
                <el-icon><View /></el-icon>
                查看成绩
              </el-button>
              <el-button
                v-else
                type="primary"
                @click="handleStartQuiz(quiz.id)"
              >
                <el-icon><Edit /></el-icon>
                开始测验
              </el-button>
            </div>
          </div>
          <div v-if="quiz.is_completed" class="quiz-score">
            <el-tag :type="getScoreTagType(quiz.score)" size="large">
              得分: {{ quiz.score }} 分
            </el-tag>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="totalAvailable > 0" class="pagination-container">
        <el-pagination
          :current-page="currentPage"
          :page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="totalAvailable"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 测验历史列表 -->
    <el-card v-if="!isStudent || activeTab === 'history'" v-loading="loading" class="quiz-card">
      <el-empty v-if="!loading && quizRecords.length === 0" description="暂无测验记录">
        <el-button v-if="!isStudent" type="primary" @click="handleCreateQuiz">
          开始第一次测验
        </el-button>
      </el-empty>

      <div v-else class="quiz-records">
        <div
          v-for="record in quizRecords"
          :key="record.id"
          class="record-item"
          @click="handleViewResult(record.id)"
        >
          <div class="record-header">
            <div class="record-title">
              <h3>{{ record.quiz_title || record.poetry_title }}</h3>
              <div class="record-meta">
                <el-tag v-if="record.poetry_author" type="info" size="small">{{ record.poetry_author }}</el-tag>
                <span class="record-date">{{ formatDateTime(record.completed_at) }}</span>
              </div>
            </div>
            <div class="record-score">
              <div class="score-circle" :class="getScoreClass(record.score)">
                <span class="score-value">{{ record.score }}</span>
                <span class="score-label">分</span>
              </div>
            </div>
          </div>

          <div class="record-stats">
            <div class="stat-item">
              <span class="stat-label">题目数</span>
              <span class="stat-value">{{ record.total_questions }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">正确数</span>
              <span class="stat-value correct">{{ record.correct_count }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">错误数</span>
              <span class="stat-value wrong">{{ record.total_questions - record.correct_count }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">正确率</span>
              <span class="stat-value">{{ getAccuracy(record) }}%</span>
            </div>
          </div>

          <div class="record-actions" @click.stop>
            <el-button type="primary" text @click="handleViewResult(record.id)">
              查看详情
            </el-button>
            <el-button v-if="!isStudent" type="success" text @click="handleRetry(record.poetry_id)">
              再测一次
            </el-button>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-container">
        <el-pagination
          :current-page="currentPage"
          :page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search, RefreshLeft, Document, Clock, View, Edit } from '@element-plus/icons-vue'
import { formatDateTime } from '@/utils/helpers'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/api'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const quizRecords = ref([])
const availableQuizzes = ref([])
const poetryList = ref([])
const total = ref(0)
const totalAvailable = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const activeTab = ref('available')

// 判断是否为学生
const isStudent = computed(() => {
  return authStore.isStudent
})

const stats = ref({
  total_quizzes: 0,
  average_score: 0,
  highest_score: 0,
  average_accuracy: 0
})

const filterForm = reactive({
  poetry_id: null,
  date_range: null,
  search: ''
})

// 获取可用测验列表（学生端）
async function fetchAvailableQuizzes() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      view_mode: 'available'
    }

    if (filterForm.poetry_id) params.poetry_id = filterForm.poetry_id
    if (filterForm.search) params.search = filterForm.search

    const response = await api.get('/quizzes', { params })
    availableQuizzes.value = response.data.items || []
    totalAvailable.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取可用测验失败')
  } finally {
    loading.value = false
  }
}

// 获取测验记录列表
async function fetchQuizRecords() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }

    if (filterForm.poetry_id) params.poetry_id = filterForm.poetry_id
    if (filterForm.date_range && filterForm.date_range.length === 2) {
      params.start_date = filterForm.date_range[0].toISOString()
      params.end_date = filterForm.date_range[1].toISOString()
    }

    const response = await api.get('/quizzes/history/records', { params })
    quizRecords.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取测验记录失败')
  } finally {
    loading.value = false
  }
}

// 获取统计数据
async function fetchStats() {
  try {
    const response = await api.get('/quizzes/history/stats')
    stats.value = response.data
  } catch (error) {
    // 静默失败
  }
}

// 获取诗词列表（用于筛选）
async function fetchPoetryList() {
  try {
    const response = await api.get('/poetry', {
      params: {
        page: 1,
        page_size: 100
      }
    })
    poetryList.value = response.data.items || []
  } catch (error) {
    // 静默失败
  }
}

// 标签切换
function handleTabChange(tab) {
  currentPage.value = 1
  if (tab === 'available') {
    fetchAvailableQuizzes()
  } else {
    fetchQuizRecords()
    fetchStats()
  }
}

// 获取正确率
function getAccuracy(record) {
  if (record.total_questions === 0) return 0
  return Math.round((record.correct_count / record.total_questions) * 100)
}

// 获取分数样式类
function getScoreClass(score) {
  if (score >= 90) return 'excellent'
  if (score >= 80) return 'good'
  if (score >= 60) return 'pass'
  return 'fail'
}

// 获取分数标签类型
function getScoreTagType(score) {
  if (score >= 90) return 'success'
  if (score >= 80) return 'primary'
  if (score >= 60) return 'warning'
  return 'danger'
}

// 筛选
function handleFilter() {
  currentPage.value = 1
  if (isStudent.value && activeTab.value === 'available') {
    fetchAvailableQuizzes()
  } else {
    fetchQuizRecords()
  }
}

// 重置筛选
function handleReset() {
  filterForm.poetry_id = null
  filterForm.date_range = null
  filterForm.search = ''
  handleFilter()
}

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  if (isStudent.value && activeTab.value === 'available') {
    fetchAvailableQuizzes()
  } else {
    fetchQuizRecords()
  }
}

// 每页数量变化
function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  if (isStudent.value && activeTab.value === 'available') {
    fetchAvailableQuizzes()
  } else {
    fetchQuizRecords()
  }
}

// 创建测验
function handleCreateQuiz() {
  router.push({ name: 'QuizCreate' })
}

// 开始测验
function handleStartQuiz(quizId) {
  router.push({ name: 'QuizTaking', params: { id: quizId } })
}

// 查看结果
function handleViewResult(recordId) {
  router.push({ name: 'QuizResult', params: { id: recordId } })
}

// 再测一次
function handleRetry(poetryId) {
  router.push({ name: 'QuizCreate', query: { poetry_id: poetryId } })
}

onMounted(() => {
  if (isStudent.value) {
    fetchAvailableQuizzes()
  } else {
    fetchQuizRecords()
    fetchStats()
  }
  fetchPoetryList()
})
</script>

<style scoped>
.quiz-list-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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

.tabs-card {
  margin-bottom: 20px;
}

.tab-label {
  display: flex;
  align-items: center;
  gap: 5px;
}

.available-quizzes {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.quiz-item {
  padding: 20px;
  border: 2px solid #eee;
  border-radius: 8px;
  transition: all 0.3s;
}

.quiz-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.quiz-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
}

.quiz-info {
  flex: 1;
}

.quiz-info h3 {
  font-size: 18px;
  color: #333;
  margin: 0 0 8px 0;
}

.quiz-description {
  font-size: 14px;
  color: #666;
  margin: 8px 0;
}

.quiz-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}

.publish-date {
  font-size: 13px;
  color: #999;
}

.quiz-actions {
  display: flex;
  gap: 10px;
}

.quiz-score {
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #eee;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  margin: 0;
}

.quiz-card {
  min-height: 400px;
}

.quiz-records {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.record-item {
  padding: 20px;
  border: 2px solid #eee;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.record-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
  transform: translateY(-2px);
}

.record-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.record-title {
  flex: 1;
}

.record-title h3 {
  font-size: 18px;
  color: #333;
  margin: 0 0 8px 0;
}

.record-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.record-date {
  font-size: 13px;
  color: #999;
}

.record-score {
  margin-left: 20px;
}

.score-circle {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}

.score-circle.excellent {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
  color: white;
}

.score-circle.good {
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  color: white;
}

.score-circle.pass {
  background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
  color: white;
}

.score-circle.fail {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
  color: white;
}

.score-value {
  font-size: 28px;
  line-height: 1;
}

.score-label {
  font-size: 12px;
  margin-top: 2px;
}

.record-stats {
  display: flex;
  gap: 30px;
  margin-bottom: 15px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.stat-label {
  font-size: 13px;
  color: #999;
}

.stat-value {
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

.stat-value.correct {
  color: #67c23a;
}

.stat-value.wrong {
  color: #f56c6c;
}

.record-actions {
  display: flex;
  gap: 10px;
  padding-top: 15px;
  border-top: 1px solid #eee;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .stats-cards {
    grid-template-columns: repeat(2, 1fr);
  }

  .filter-form {
    display: flex;
    flex-direction: column;
  }

  .record-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .record-score {
    margin-left: 0;
  }

  .record-stats {
    flex-wrap: wrap;
    gap: 15px;
  }
}
</style>
