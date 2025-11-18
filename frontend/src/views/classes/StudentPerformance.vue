<template>
  <div class="performance-container">
    <!-- 返回按钮 -->
    <el-page-header @back="handleBack" class="page-header">
      <template #content>
        <span class="page-title">学情监控</span>
      </template>
    </el-page-header>

    <!-- 班级信息 -->
    <el-card v-loading="loading" class="class-info-card">
      <template v-if="classInfo">
        <div class="class-summary">
          <div class="summary-item">
            <h3>{{ classInfo.name }}</h3>
            <p>{{ classInfo.description || '暂无描述' }}</p>
          </div>
        </div>
      </template>
    </el-card>

    <!-- 班级整体统计 -->
    <el-card class="stats-card">
      <template #header>
        <span class="card-title">班级整体数据</span>
      </template>

      <div v-loading="statsLoading" class="stats-grid">
        <div class="stat-box">
          <div class="stat-icon" style="background: #409eff;">
            <el-icon><User /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ classStats.total_students || 0 }}</div>
            <div class="stat-label">学生总数</div>
          </div>
        </div>

        <div class="stat-box">
          <div class="stat-icon" style="background: #67c23a;">
            <el-icon><Edit /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ classStats.total_quizzes || 0 }}</div>
            <div class="stat-label">完成测验</div>
          </div>
        </div>

        <div class="stat-box">
          <div class="stat-icon" style="background: #e6a23c;">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ classStats.avg_score?.toFixed(1) || 0 }}%</div>
            <div class="stat-label">平均分</div>
          </div>
        </div>

        <div class="stat-box">
          <div class="stat-icon" style="background: #f56c6c;">
            <el-icon><Warning /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ classStats.total_wrong_questions || 0 }}</div>
            <div class="stat-label">错题总数</div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 筛选器 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filters">
        <el-form-item label="诗词">
          <el-select 
            v-model="filters.poetry_id" 
            placeholder="全部诗词"
            clearable
            style="width: 200px"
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
            v-model="filters.question_type" 
            placeholder="全部题型"
            clearable
            style="width: 150px"
          >
            <el-option
              v-for="(label, value) in questionTypeLabels"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width: 240px"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            筛选
          </el-button>
          <el-button @click="handleResetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 学生列表 -->
    <el-card class="students-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">学生学情列表</span>
          <el-input
            v-model="searchKeyword"
            placeholder="搜索学生姓名"
            style="width: 250px"
            clearable
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
      </template>

      <el-table 
        v-loading="studentsLoading"
        :data="filteredStudents" 
        stripe
        @row-click="handleViewStudentDetail"
        style="cursor: pointer"
      >
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="username" label="姓名" width="150">
          <template #default="{ row }">
            <div class="student-info">
              <el-avatar :size="32" :src="row.avatar_url" :icon="UserFilled" />
              <span>{{ row.student_name || row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="quiz_count" label="完成测验" width="120" align="center">
          <template #default="{ row }">
            <el-tag type="info">{{ row.quiz_count || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="avg_score" label="平均分" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getScoreType(row.avg_score)">
              {{ row.avg_score?.toFixed(1) || 0 }}%
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="correct_rate" label="正确率" width="120" align="center">
          <template #default="{ row }">
            {{ row.correct_rate?.toFixed(1) || 0 }}%
          </template>
        </el-table-column>
        <el-table-column prop="wrong_question_count" label="错题数" width="120" align="center">
          <template #default="{ row }">
            <el-tag type="warning">{{ row.wrong_question_count || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_quiz_time" label="最近测验" width="180">
          <template #default="{ row }">
            {{ row.last_quiz_time ? formatDateTime(row.last_quiz_time) : '暂无' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button 
              type="primary" 
              size="small"
              text
              @click.stop="handleViewStudentDetail(row)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 学生详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="`${selectedStudent?.student_name || selectedStudent?.username || 'undefined'} 的学情详情`"
      width="900px"
      :close-on-click-modal="false"
    >
      <div v-loading="detailLoading">
        <el-tabs v-model="activeTab">
          <!-- 答题记录 -->
          <el-tab-pane label="答题记录" name="quizzes">
            <el-table :data="studentQuizzes" stripe max-height="400">
              <el-table-column prop="poetry_title" label="诗词" min-width="150" />
              <el-table-column prop="score" label="得分" width="120" align="center">
                <template #default="{ row }">
                  <el-tag :type="getScoreType(row.score)">
                    {{ row.score?.toFixed(1) }}%
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="correct_count" label="正确/总题数" width="140" align="center">
                <template #default="{ row }">
                  {{ row.correct_count }}/{{ row.total_questions }}
                </template>
              </el-table-column>
              <el-table-column prop="completed_at" label="完成时间" min-width="180">
                <template #default="{ row }">
                  {{ formatDateTime(row.completed_at) }}
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- 错题列表 -->
          <el-tab-pane label="错题列表" name="wrong">
            <el-table :data="studentWrongQuestions" stripe max-height="400">
              <el-table-column prop="poetry_title" label="诗词" width="120" />
              <el-table-column prop="question_type" label="题型" width="100">
                <template #default="{ row }">
                  {{ questionTypeLabels[row.question_type] }}
                </template>
              </el-table-column>
              <el-table-column prop="question_text" label="题目" min-width="150" show-overflow-tooltip />
              <el-table-column prop="wrong_answer" label="学生答案" width="120" align="center">
                <template #default="{ row }">
                  <el-tag type="danger">{{ row.wrong_answer || '未作答' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="correct_answer" label="正确答案" width="120" align="center">
                <template #default="{ row }">
                  <el-tag type="success">{{ row.correct_answer }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="wrong_count" label="错误次数" width="100" align="center">
                <template #default="{ row }">
                  <el-tag type="warning">{{ row.wrong_count }}</el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { 
  User, 
  Edit, 
  TrendCharts, 
  Warning, 
  Search, 
  UserFilled 
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { QUESTION_TYPE_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const loading = ref(false)
const statsLoading = ref(false)
const studentsLoading = ref(false)
const detailLoading = ref(false)

const classInfo = ref(null)
const classStats = ref({})
const students = ref([])
const poetryList = ref([])
const searchKeyword = ref('')

const classId = computed(() => route.params.classId)
const questionTypeLabels = QUESTION_TYPE_LABELS

// 筛选器
const filters = ref({
  poetry_id: null,
  question_type: null,
  dateRange: null
})

// 学生详情对话框
const detailDialogVisible = ref(false)
const selectedStudent = ref(null)
const activeTab = ref('quizzes')
const studentQuizzes = ref([])
const studentWrongQuestions = ref([])

// 过滤后的学生列表
const filteredStudents = computed(() => {
  if (!searchKeyword.value) return students.value
  
  const keyword = searchKeyword.value.toLowerCase()
  return students.value.filter(student => 
    (student.student_name || student.username || '').toLowerCase().includes(keyword)
  )
})

// 获取班级信息
async function fetchClassInfo() {
  loading.value = true
  try {
    const response = await api.get(`/classes/${classId.value}`)
    classInfo.value = response.data
  } catch (error) {
    ElMessage.error('获取班级信息失败')
  } finally {
    loading.value = false
  }
}

// 获取班级整体统计
async function fetchClassStats() {
  statsLoading.value = true
  try {
    const response = await api.get(`/classes/${classId.value}/stats`, {
      params: buildFilterParams()
    })
    const data = response.data
    // 转换后端数据结构为前端期望的格式
    classStats.value = {
      total_students: data.student_count || 0,
      total_quizzes: data.statistics?.total_quizzes || 0,
      avg_score: data.statistics?.average_score || 0,
      average_correct_rate: data.statistics?.average_correct_rate || 0,
      total_wrong_questions: data.statistics?.total_wrong_questions || 0
    }
  } catch (error) {
    ElMessage.error('获取统计数据失败')
  } finally {
    statsLoading.value = false
  }
}

// 获取学生列表
async function fetchStudents() {
  studentsLoading.value = true
  try {
    const response = await api.get(`/classes/${classId.value}/students/performance`, {
      params: buildFilterParams()
    })
    students.value = response.data.students || []
  } catch (error) {
    ElMessage.error('获取学生列表失败')
  } finally {
    studentsLoading.value = false
  }
}

// 获取诗词列表（用于筛选）
async function fetchPoetryList() {
  try {
    const response = await api.get('/poetry', {
      params: { limit: 100 }
    })
    poetryList.value = response.data.items || []
  } catch (error) {
    console.error('获取诗词列表失败:', error)
  }
}

// 构建筛选参数
function buildFilterParams() {
  const params = {}
  
  if (filters.value.poetry_id) {
    params.poetry_id = filters.value.poetry_id
  }
  
  if (filters.value.question_type) {
    params.question_type = filters.value.question_type
  }
  
  if (filters.value.dateRange && filters.value.dateRange.length === 2) {
    params.start_date = filters.value.dateRange[0].toISOString()
    params.end_date = filters.value.dateRange[1].toISOString()
  }
  
  return params
}

// 应用筛选
function handleFilter() {
  fetchClassStats()
  fetchStudents()
}

// 重置筛选
function handleResetFilter() {
  filters.value = {
    poetry_id: null,
    question_type: null,
    dateRange: null
  }
  handleFilter()
}

// 查看学生详情
async function handleViewStudentDetail(student) {
  selectedStudent.value = student
  detailDialogVisible.value = true
  activeTab.value = 'quizzes'
  
  await fetchStudentDetail(student.student_id)
}

// 获取学生详细学情
async function fetchStudentDetail(studentId) {
  detailLoading.value = true
  try {
    const response = await api.get(
      `/classes/${classId.value}/students/${studentId}/performance`,
      { params: buildFilterParams() }
    )
    
    studentQuizzes.value = response.data.quiz_records || []
    studentWrongQuestions.value = response.data.wrong_questions || []
  } catch (error) {
    ElMessage.error('获取学生详情失败')
  } finally {
    detailLoading.value = false
  }
}

// 获取分数类型（用于标签颜色）
function getScoreType(score) {
  if (!score) return 'info'
  if (score >= 90) return 'success'
  if (score >= 70) return 'warning'
  return 'danger'
}

// 返回
function handleBack() {
  router.push({ name: 'Classes' })
}

// 格式化日期时间
function formatDateTime(dateString) {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(() => {
  fetchClassInfo()
  fetchClassStats()
  fetchStudents()
  fetchPoetryList()
})
</script>

<style scoped>
.performance-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
}

.class-info-card {
  margin-bottom: 20px;
}

.class-summary h3 {
  font-size: 20px;
  color: #333;
  margin: 0 0 8px 0;
}

.class-summary p {
  font-size: 14px;
  color: #666;
  margin: 0;
}

.stats-card {
  margin-bottom: 20px;
}

.card-title {
  font-weight: 600;
  font-size: 16px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
}

.stat-box {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  transition: all 0.3s;
}

.stat-box:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 24px;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #666;
}

.filter-card {
  margin-bottom: 20px;
}

.students-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.student-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

@media (max-width: 768px) {
  .performance-container {
    padding: 10px;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
