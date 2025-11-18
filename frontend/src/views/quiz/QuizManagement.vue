<template>
  <div class="quiz-management-container">
    <div class="page-header">
      <div>
        <h1>测验管理</h1>
        <p class="subtitle">管理你创建的所有测验</p>
      </div>
      <el-button type="primary" @click="handleCreateQuiz">
        <el-icon><Plus /></el-icon>
        创建测验
      </el-button>
    </div>

    <!-- 筛选和搜索 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" class="filter-form">
        <el-form-item label="状态">
          <el-select
            v-model="filterForm.status"
            placeholder="全部状态"
            clearable
            style="width: 150px"
            @change="handleFilter"
          >
            <el-option label="全部状态" value="" />
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已归档" value="archived" />
          </el-select>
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

        <el-form-item label="搜索">
          <el-input
            v-model="filterForm.keyword"
            placeholder="搜索测验标题"
            clearable
            style="width: 200px"
            @input="handleSearchInput"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 测验列表 -->
    <el-card v-loading="loading" class="quiz-table-card">
      <el-empty v-if="!loading && quizzes.length === 0" description="暂无测验">
        <el-button type="primary" @click="handleCreateQuiz">
          创建第一个测验
        </el-button>
      </el-empty>

      <el-table v-else :data="quizzes" stripe style="width: 100%">
        <el-table-column prop="title" label="标题" min-width="200">
          <template #default="{ row }">
            <div class="quiz-title">
              <span class="title-text">{{ row.title }}</span>
              <div v-if="row.description" class="title-description">
                {{ row.description }}
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="poetry_title" label="诗词" width="180">
          <template #default="{ row }">
            <div class="poetry-info">
              <div class="poetry-title">{{ row.poetry_title }}</div>
              <div class="poetry-author">{{ row.poetry_author }}</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="exercise_count" label="题目数" width="80" align="center">
          <template #default="{ row }">
            <span class="exercise-count">{{ row.exercise_count || 0 }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="time_limit" label="时长" width="80" align="center">
          <template #default="{ row }">
            <span>{{ row.time_limit || '不限时' }}{{ row.time_limit ? '分钟' : '' }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column prop="published_at" label="发布时间" width="160">
          <template #default="{ row }">
            {{ row.published_at ? formatDateTime(row.published_at) : '-' }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button
                type="primary"
                text
                size="small"
                @click="handleViewQuiz(row)"
              >
                查看
              </el-button>
              
              <el-button
                v-if="row.status === 'draft'"
                type="success"
                text
                size="small"
                @click="handleEditQuiz(row)"
              >
                编辑
              </el-button>
              
              <el-dropdown
                @command="(command) => handleDropdownCommand(command, row)"
                trigger="click"
              >
                <el-button type="info" text size="small">
                  更多<el-icon class="el-icon--right"><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item
                      v-if="row.status === 'draft'"
                      command="publish"
                    >
                      <el-icon><Check /></el-icon>
                      发布
                    </el-dropdown-item>
                    <el-dropdown-item
                      v-if="row.status === 'published'"
                      command="unpublish"
                    >
                      <el-icon><Close /></el-icon>
                      取消发布
                    </el-dropdown-item>
                    <el-dropdown-item
                      v-if="row.status === 'draft'"
                      command="delete"
                      divided
                    >
                      <el-icon><Delete /></el-icon>
                      删除
                    </el-dropdown-item>
                    <el-dropdown-item command="duplicate">
                      <el-icon><CopyDocument /></el-icon>
                      复制
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>
        </el-table-column>
      </el-table>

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

    <!-- 删除确认对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="确认删除"
      width="400px"
      :before-close="handleCloseDeleteDialog"
    >
      <div class="delete-content">
        <el-icon class="delete-icon"><WarningFilled /></el-icon>
        <div class="delete-text">
          <p>确定要删除测验 <strong>"{{ deleteQuiz?.title }}"</strong> 吗？</p>
          <p class="delete-warning">此操作不可撤销，请谨慎操作。</p>
        </div>
      </div>
      <template #footer>
        <el-button @click="handleCloseDeleteDialog">取消</el-button>
        <el-button type="danger" @click="handleConfirmDelete" :loading="deleting">
          确认删除
        </el-button>
      </template>
    </el-dialog>

    <!-- 发布/取消发布确认对话框 -->
    <el-dialog
      v-model="publishDialogVisible"
      :title="publishAction === 'publish' ? '确认发布' : '确认取消发布'"
      width="400px"
      :before-close="handleClosePublishDialog"
    >
      <div class="publish-content">
        <el-icon class="publish-icon"><QuestionFilled /></el-icon>
        <div class="publish-text">
          <p v-if="publishAction === 'publish'">
            确定要发布测验 <strong>"{{ publishQuiz?.title }}"</strong> 吗？
          </p>
          <p v-else>
            确定要取消发布测验 <strong>"{{ publishQuiz?.title }}"</strong> 吗？
          </p>
          <p class="publish-note">
            {{ publishAction === 'publish' ? '发布后学生可以参加此测验。' : '取消发布后学生将无法参加此测验。' }}
          </p>
        </div>
      </div>
      <template #footer>
        <el-button @click="handleClosePublishDialog">取消</el-button>
        <el-button
          :type="publishAction === 'publish' ? 'success' : 'warning'"
          @click="handleConfirmPublish"
          :loading="publishing"
        >
          {{ publishAction === 'publish' ? '确认发布' : '确认取消发布' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus,
  Search,
  RefreshLeft,
  ArrowDown,
  Check,
  Close,
  Delete,
  CopyDocument,
  WarningFilled,
  QuestionFilled
} from '@element-plus/icons-vue'
import { debounce } from 'lodash-es'
import { formatDateTime } from '@/utils/helpers'
import api from '@/utils/api'

const router = useRouter()

const loading = ref(false)
const deleting = ref(false)
const publishing = ref(false)
const quizzes = ref([])
const poetryList = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 对话框状态
const deleteDialogVisible = ref(false)
const deleteQuiz = ref(null)
const publishDialogVisible = ref(false)
const publishQuiz = ref(null)
const publishAction = ref('publish') // 'publish' | 'unpublish'

const filterForm = reactive({
  status: '',
  poetry_id: '',
  keyword: ''
})

// 获取测验列表
async function fetchQuizzes() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }

    if (filterForm.status) params.status = filterForm.status
    if (filterForm.poetry_id) params.poetry_id = filterForm.poetry_id
    if (filterForm.keyword) params.keyword = filterForm.keyword

    const response = await api.get('/quizzes', { params })
    quizzes.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取测验列表失败')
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

// 筛选和搜索
function handleFilter() {
  currentPage.value = 1
  fetchQuizzes()
}

function handleReset() {
  filterForm.status = ''
  filterForm.poetry_id = ''
  filterForm.keyword = ''
  handleFilter()
}

const handleSearchInput = debounce(() => {
  handleFilter()
}, 500)

// 分页
function handlePageChange(page) {
  currentPage.value = page
  fetchQuizzes()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchQuizzes()
}

// 操作方法
function handleCreateQuiz() {
  router.push({ name: 'QuizCreate' })
}

function handleViewQuiz(quiz) {
  router.push({ name: 'QuizEditor', params: { id: quiz.id } })
}

function handleEditQuiz(quiz) {
  router.push({ name: 'QuizEditor', params: { id: quiz.id } })
}

function handleDropdownCommand(command, quiz) {
  switch (command) {
    case 'publish':
      handleShowPublishDialog(quiz, 'publish')
      break
    case 'unpublish':
      handleShowPublishDialog(quiz, 'unpublish')
      break
    case 'delete':
      handleShowDeleteDialog(quiz)
      break
    case 'duplicate':
      handleDuplicateQuiz(quiz)
      break
  }
}

// 删除相关
function handleShowDeleteDialog(quiz) {
  deleteQuiz.value = quiz
  deleteDialogVisible.value = true
}

function handleCloseDeleteDialog() {
  deleteDialogVisible.value = false
  deleteQuiz.value = null
}

async function handleConfirmDelete() {
  if (!deleteQuiz.value) return

  deleting.value = true
  try {
    await api.delete(`/quizzes/${deleteQuiz.value.id}`)
    ElMessage.success('测验删除成功')
    handleCloseDeleteDialog()
    await fetchQuizzes()
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    deleting.value = false
  }
}

// 发布/取消发布相关
function handleShowPublishDialog(quiz, action) {
  publishQuiz.value = quiz
  publishAction.value = action
  publishDialogVisible.value = true
}

function handleClosePublishDialog() {
  publishDialogVisible.value = false
  publishQuiz.value = null
  publishAction.value = 'publish'
}

async function handleConfirmPublish() {
  if (!publishQuiz.value) return

  publishing.value = true
  try {
    const endpoint = publishAction.value === 'publish' ? 'publish' : 'unpublish'
    await api.post(`/quizzes/${publishQuiz.value.id}/${endpoint}`)
    
    const message = publishAction.value === 'publish' ? '测验发布成功' : '测验取消发布成功'
    ElMessage.success(message)
    
    handleClosePublishDialog()
    await fetchQuizzes()
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    publishing.value = false
  }
}

// 复制测验
async function handleDuplicateQuiz(quiz) {
  try {
    const response = await api.post(`/quizzes/${quiz.id}/duplicate`)
    ElMessage.success('测验复制成功')
    await fetchQuizzes()
  } catch (error) {
    ElMessage.error('测验复制失败')
  }
}

// 工具方法
function getStatusLabel(status) {
  const statusLabels = {
    'draft': '草稿',
    'published': '已发布',
    'archived': '已归档'
  }
  return statusLabels[status] || status
}

function getStatusTagType(status) {
  const statusTypes = {
    'draft': 'info',
    'published': 'success',
    'archived': 'warning'
  }
  return statusTypes[status] || 'info'
}

onMounted(() => {
  fetchQuizzes()
  fetchPoetryList()
})
</script>

<style scoped>
.quiz-management-container {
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

.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  margin: 0;
}

.quiz-table-card {
  min-height: 400px;
}

.quiz-title {
  max-width: 200px;
}

.title-text {
  font-weight: 600;
  color: #333;
  display: block;
  margin-bottom: 4px;
}

.title-description {
  font-size: 12px;
  color: #666;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.poetry-info {
  max-width: 160px;
}

.poetry-title {
  font-weight: 500;
  color: #333;
  margin-bottom: 2px;
}

.poetry-author {
  font-size: 12px;
  color: #666;
}

.exercise-count {
  font-weight: 600;
  color: #409eff;
}

.action-buttons {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

/* 对话框样式 */
.delete-content,
.publish-content {
  display: flex;
  align-items: flex-start;
  gap: 15px;
  padding: 10px 0;
}

.delete-icon,
.publish-icon {
  font-size: 24px;
  color: #f56c6c;
  flex-shrink: 0;
  margin-top: 2px;
}

.publish-icon {
  color: #409eff;
}

.delete-text,
.publish-text {
  flex: 1;
}

.delete-text p,
.publish-text p {
  margin: 0 0 10px 0;
  line-height: 1.5;
}

.delete-warning,
.publish-note {
  font-size: 13px;
  color: #666;
}

.delete-warning {
  color: #f56c6c;
}

@media (max-width: 768px) {
  .quiz-management-container {
    padding: 15px;
  }
  
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .filter-form {
    display: flex;
    flex-direction: column;
    gap: 15px;
  }
  
  .filter-form .el-form-item {
    margin-bottom: 0;
  }
  
  .action-buttons {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
  }
}
</style>