<template>
  <div class="wrong-questions-container">
    <div class="page-header">
      <div>
        <h1>错题本</h1>
        <p class="subtitle">查看和管理你的错题，针对性复习</p>
      </div>
      <div class="header-stats">
        <el-statistic title="总错题数" :value="globalTotal" />
        <el-statistic title="已掌握" :value="globalMasteredCount" />
        <el-statistic title="待掌握" :value="globalTotal - globalMasteredCount" />
      </div>
    </div>

    <!-- 筛选条件 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" class="filter-form">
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

        <el-form-item label="题型">
          <el-select
            v-model="filterForm.question_type"
            placeholder="全部题型"
            clearable
            style="width: 150px"
            @change="handleFilter"
          >
            <el-option
              v-for="(label, value) in QUESTION_TYPE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="状态">
          <el-select
            v-model="filterForm.is_mastered"
            placeholder="全部状态"
            clearable
            style="width: 150px"
            @change="handleFilter"
          >
            <el-option label="待掌握" :value="false" />
            <el-option label="已掌握" :value="true" />
          </el-select>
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

    <!-- 错题列表 -->
    <el-card v-loading="loading" class="questions-card">
      <el-empty v-if="!loading && wrongQuestions.length === 0" description="暂无错题">
        <el-button type="primary" @click="handleGoToQuiz">
          开始测验
        </el-button>
      </el-empty>

      <div v-else class="questions-list">
        <div
          v-for="(item, index) in wrongQuestions"
          :key="item.id"
          class="question-item"
          :class="{ 'mastered': item.is_mastered }"
        >
          <div class="question-header">
            <div class="question-title">
              <span class="question-number">错题 {{ (currentPage - 1) * pageSize + index + 1 }}</span>
              <el-tag :type="getQuestionTypeTag(item.question_type)" size="small">
                {{ QUESTION_TYPE_LABELS[item.question_type] }}
              </el-tag>
              <el-tag v-if="item.is_mastered" type="success" size="small">
                已掌握
              </el-tag>
              <el-tag v-else type="warning" size="small">
                待掌握
              </el-tag>
              <span class="wrong-count">错误 {{ item.wrong_count }} 次</span>
            </div>
            <div class="question-actions">
              <el-button
                v-if="!item.is_mastered"
                type="success"
                size="small"
                @click="handleMarkMastered(item)"
              >
                标记已掌握
              </el-button>
              <el-button
                v-else
                type="warning"
                size="small"
                @click="handleUnmarkMastered(item)"
              >
                取消掌握
              </el-button>
            </div>
          </div>

          <div class="question-content">
            <div class="poetry-info">
              <el-tag type="info" size="small">{{ item.poetry_title }}</el-tag>
              <span class="poetry-author">{{ item.poetry_author }}</span>
            </div>

            <div class="question-text">{{ item.question_text }}</div>

            <div class="answer-section">
              <div class="answer-item wrong">
                <span class="answer-label">你的答案：</span>
                <span class="answer-value">{{ item.wrong_answer || '未作答' }}</span>
              </div>
              <div class="answer-item correct">
                <span class="answer-label">正确答案：</span>
                <span class="answer-value">{{ item.correct_answer }}</span>
              </div>
            </div>

            <div v-if="item.ai_explanation" class="explanation">
              <div class="explanation-header">
                <el-icon><InfoFilled /></el-icon>
                <span>AI解析</span>
              </div>
              <div class="explanation-content">{{ item.ai_explanation }}</div>
            </div>

            <div class="question-footer">
              <span class="question-date">
                错误时间：{{ formatDateTime(item.created_at) }}
              </span>
            </div>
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
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, RefreshLeft, InfoFilled } from '@element-plus/icons-vue'
import { QUESTION_TYPE_LABELS } from '@/utils/constants'
import { formatDateTime } from '@/utils/helpers'
import api from '@/utils/api'

const router = useRouter()

const loading = ref(false)
const wrongQuestions = ref([])
const poetryList = ref([])
const total = ref(0)
const masteredCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 全局统计数据（不受筛选条件影响）
const globalTotal = ref(0)
const globalMasteredCount = ref(0)

const filterForm = reactive({
  poetry_id: null,
  question_type: null,
  is_mastered: null
})

// 获取全局统计数据（不带筛选条件）
async function fetchGlobalStats() {
  try {
    const response = await api.get('/wrong-questions', {
      params: {
        page: 1,
        page_size: 1  // 只需要统计数据，不需要列表
      }
    })
    globalTotal.value = response.data.total || 0
    globalMasteredCount.value = response.data.mastered_count || 0
    console.log('全局统计更新:', {
      total: globalTotal.value,
      mastered: globalMasteredCount.value,
      unmastered: globalTotal.value - globalMasteredCount.value
    })
  } catch (error) {
    console.error('获取全局统计失败:', error)
  }
}

// 获取错题列表
async function fetchWrongQuestions() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }

    if (filterForm.poetry_id) params.poetry_id = filterForm.poetry_id
    if (filterForm.question_type) params.question_type = filterForm.question_type
    if (filterForm.is_mastered !== null) params.is_mastered = filterForm.is_mastered

    const response = await api.get('/wrong-questions', { params })
    wrongQuestions.value = response.data.items || []
    total.value = response.data.total || 0
    masteredCount.value = response.data.mastered_count || 0
  } catch (error) {
    ElMessage.error('获取错题列表失败')
  } finally {
    loading.value = false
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

// 获取题型标签类型
function getQuestionTypeTag(type) {
  const typeMap = {
    'choice': 'primary',
    'fill_blank': 'success',
    'short_answer': 'warning'
  }
  return typeMap[type] || 'info'
}

// 筛选
function handleFilter() {
  currentPage.value = 1
  fetchWrongQuestions()
}

// 重置筛选
function handleReset() {
  filterForm.poetry_id = null
  filterForm.question_type = null
  filterForm.is_mastered = null
  handleFilter()
}

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  fetchWrongQuestions()
}

// 每页数量变化
function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchWrongQuestions()
}

// 标记已掌握
async function handleMarkMastered(item) {
  try {
    console.log('标记已掌握:', item.id)
    await api.put(`/wrong-questions/${item.id}/mastered`, {
      is_mastered: true
    })
    ElMessage.success('已标记为掌握')
    console.log('开始更新统计数据...')
    // 同时更新全局统计和当前列表
    await Promise.all([
      fetchGlobalStats(),
      fetchWrongQuestions()
    ])
    console.log('统计数据更新完成')
  } catch (error) {
    console.error('标记掌握失败:', error)
  }
}

// 取消掌握
async function handleUnmarkMastered(item) {
  try {
    console.log('取消掌握:', item.id)
    await api.put(`/wrong-questions/${item.id}/mastered`, {
      is_mastered: false
    })
    ElMessage.success('已取消掌握标记')
    console.log('开始更新统计数据...')
    // 同时更新全局统计和当前列表
    await Promise.all([
      fetchGlobalStats(),
      fetchWrongQuestions()
    ])
    console.log('统计数据更新完成')
  } catch (error) {
    console.error('取消掌握失败:', error)
  }
}

// 前往测验
function handleGoToQuiz() {
  router.push({ name: 'QuizCreate' })
}

onMounted(() => {
  fetchGlobalStats()
  fetchWrongQuestions()
  fetchPoetryList()
})
</script>

<style scoped>
.wrong-questions-container {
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

.header-stats {
  display: flex;
  gap: 40px;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  margin: 0;
}

.questions-card {
  min-height: 400px;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.question-item {
  padding: 20px;
  border: 2px solid #eee;
  border-radius: 8px;
  transition: all 0.3s;
}

.question-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.question-item.mastered {
  background: #f0f9ff;
  border-color: #67c23a;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.question-title {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.question-number {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.wrong-count {
  font-size: 13px;
  color: #f56c6c;
  font-weight: 600;
}

.question-content {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.poetry-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.poetry-author {
  font-size: 14px;
  color: #666;
}

.question-text {
  font-size: 15px;
  line-height: 1.8;
  color: #333;
  padding: 15px;
  background: #fafafa;
  border-radius: 4px;
  border-left: 4px solid #409eff;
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
  padding: 12px;
  border-radius: 4px;
}

.answer-item.wrong {
  background: #fef0f0;
  border-left: 4px solid #f56c6c;
}

.answer-item.correct {
  background: #f0f9ff;
  border-left: 4px solid #67c23a;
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

.question-footer {
  padding-top: 10px;
  border-top: 1px solid #eee;
}

.question-date {
  font-size: 13px;
  color: #999;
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

  .header-stats {
    width: 100%;
    justify-content: space-around;
    gap: 20px;
  }

  .filter-form {
    display: flex;
    flex-direction: column;
  }

  .question-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .question-actions {
    width: 100%;
  }
}
</style>
