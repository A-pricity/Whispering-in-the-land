<template>
  <div class="exercise-list-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">练习题管理</span>
      </template>
    </el-page-header>

    <!-- 筛选和操作栏 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filters">
        <el-form-item label="诗词">
          <el-select
            v-model="filters.poetry_id"
            placeholder="全部诗词"
            clearable
            filterable
            style="width: 200px"
            @change="handleFilter"
          >
            <el-option
              v-for="item in poetryList"
              :key="item.id"
              :label="item.title"
              :value="item.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="题型">
          <el-select
            v-model="filters.question_type"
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

        <el-form-item label="难度">
          <el-select
            v-model="filters.difficulty"
            placeholder="全部难度"
            clearable
            style="width: 120px"
            @change="handleFilter"
          >
            <el-option label="1星" :value="1" />
            <el-option label="2星" :value="2" />
            <el-option label="3星" :value="3" />
            <el-option label="4星" :value="4" />
            <el-option label="5星" :value="5" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>

      <div class="action-bar">
        <el-button type="primary" @click="goToGenerate">
          <el-icon><Plus /></el-icon>
          生成练习题
        </el-button>
        <el-button v-if="selectedExercises.length > 0" type="danger" @click="handleBatchDelete">
          <el-icon><Delete /></el-icon>
          批量删除 ({{ selectedExercises.length }})
        </el-button>
      </div>
    </el-card>

    <!-- 练习题列表 -->
    <el-card class="list-card" v-loading="loading">
      <div v-if="exercises.length === 0" class="empty-state">
        <el-empty description="暂无练习题">
          <el-button type="primary" @click="goToGenerate">立即生成</el-button>
        </el-empty>
      </div>

      <div v-else class="exercise-list">
        <el-checkbox
          v-model="selectAll"
          :indeterminate="isIndeterminate"
          @change="handleSelectAll"
          class="select-all-checkbox"
        >
          全选
        </el-checkbox>

        <el-card
          v-for="(exercise, index) in exercises"
          :key="exercise.id"
          shadow="hover"
          class="exercise-item"
          :class="{ selected: selectedExercises.includes(exercise.id) }"
        >
          <div class="exercise-header">
            <el-checkbox
              v-if="exercise.id"
              :model-value="selectedExercises.includes(exercise.id)"
              @change="handleSelectExercise(exercise.id, $event)"
            />
            <el-tag size="small" type="primary">
              {{ exercise.question_type_display }}
            </el-tag>
            <el-rate
              :model-value="exercise.difficulty"
              disabled
              show-score
              text-color="#ff9900"
              score-template="{value}星"
            />
            <span class="exercise-number">第 {{ index + 1 }} 题</span>
          </div>

          <div class="exercise-poetry">
            <el-icon><Document /></el-icon>
            <span>{{ exercise.poetry_title }}</span>
          </div>

          <div class="exercise-question">
            {{ exercise.question_text }}
          </div>

          <!-- 选择题选项 -->
          <div
            v-if="exercise.question_type === 'choice' && exercise.options"
            class="exercise-options"
          >
            <div
              v-for="(option, index) in getOptionsArray(exercise.options)"
              :key="index"
              class="option-item"
              :class="{ correct: getOptionKey(index) === exercise.correct_answer }"
            >
              <span class="option-label">{{ getOptionKey(index) }}.</span>
              <span>{{ option }}</span>
            </div>
          </div>

          <el-divider />

          <div class="exercise-answer">
            <div class="answer-label">答案：</div>
            <div class="answer-content">{{ exercise.correct_answer }}</div>
          </div>

          <div v-if="exercise.explanation" class="exercise-explanation">
            <div class="explanation-label">解析：</div>
            <div class="explanation-content">{{ exercise.explanation }}</div>
          </div>

          <div class="exercise-actions">
            <el-button size="small" @click="viewExercise(exercise)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button size="small" @click="editExercise(exercise)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button size="small" @click="copyExercise(exercise)">
              <el-icon><CopyDocument /></el-icon>
              复制
            </el-button>
            <el-button 
              v-if="exercise.id" 
              size="small" 
              type="danger" 
              @click="deleteExercise(exercise.id)"
            >
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 分页 -->
      <el-pagination
        v-if="total > 0"
        :current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
        class="pagination"
      />
    </el-card>

    <!-- 查看对话框 -->
    <el-dialog
      v-model="viewDialogVisible"
      title="练习题详情"
      width="600px"
    >
      <div v-if="currentExercise" class="exercise-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="诗词">
            {{ currentExercise.poetry_title }}
          </el-descriptions-item>
          <el-descriptions-item label="题型">
            {{ currentExercise.question_type_display }}
          </el-descriptions-item>
          <el-descriptions-item label="难度">
            <el-rate
              :model-value="currentExercise.difficulty"
              disabled
              show-score
              text-color="#ff9900"
            />
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDate(currentExercise.created_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <div class="detail-section">
          <h4>题目</h4>
          <p>{{ currentExercise.question_text }}</p>
        </div>

        <div
          v-if="currentExercise.question_type === 'choice' && currentExercise.options"
          class="detail-section"
        >
          <h4>选项</h4>
          <div
            v-for="(option, index) in getOptionsArray(currentExercise.options)"
            :key="index"
            class="option-item"
          >
            <span class="option-label">{{ getOptionKey(index) }}.</span>
            <span>{{ option }}</span>
          </div>
        </div>

        <div class="detail-section">
          <h4>答案</h4>
          <p class="answer-text">{{ currentExercise.correct_answer }}</p>
        </div>

        <div v-if="currentExercise.explanation" class="detail-section">
          <h4>解析</h4>
          <p>{{ currentExercise.explanation }}</p>
        </div>
      </div>

      <template #footer>
        <el-button @click="viewDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="editExercise(currentExercise)">编辑</el-button>
      </template>
    </el-dialog>

    <!-- 编辑对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑练习题"
      width="700px"
    >
      <el-form
        v-if="editForm"
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-width="100px"
      >
        <el-form-item label="题目" prop="question_text">
          <el-input
            v-model="editForm.question_text"
            type="textarea"
            :rows="3"
            placeholder="请输入题目"
          />
        </el-form-item>

        <el-form-item
          v-if="editForm.question_type === 'choice'"
          label="选项"
          prop="options"
        >
          <div class="options-editor">
            <div
              v-for="(option, index) in editForm.options"
              :key="index"
              class="option-editor-item"
            >
              <span class="option-label">{{ String.fromCharCode(65 + index) }}.</span>
              <el-input
                v-model="editForm.options[index]"
                placeholder="请输入选项内容"
              />
              <el-button
                v-if="editForm.options.length > 2"
                type="danger"
                size="small"
                circle
                @click="removeOption(index)"
              >
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
            <el-button
              v-if="editForm.options.length < 6"
              type="primary"
              size="small"
              @click="addOption"
            >
              <el-icon><Plus /></el-icon>
              添加选项
            </el-button>
          </div>
        </el-form-item>

        <el-form-item label="答案" prop="correct_answer">
          <el-input
            v-model="editForm.correct_answer"
            placeholder="请输入正确答案"
          />
        </el-form-item>

        <el-form-item label="解析" prop="explanation">
          <el-input
            v-model="editForm.explanation"
            type="textarea"
            :rows="4"
            placeholder="请输入答案解析"
          />
        </el-form-item>

        <el-form-item label="难度" prop="difficulty">
          <el-rate v-model="editForm.difficulty" show-text />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Delete,
  View,
  Edit,
  CopyDocument,
  Document,
  Close
} from '@element-plus/icons-vue'
import { QUESTION_TYPE_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()

// 筛选条件
const filters = ref({
  poetry_id: null,
  question_type: null,
  difficulty: null
})

// 列表数据
const exercises = ref([])
const poetryList = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 选择相关
const selectedExercises = ref([])
const selectAll = ref(false)
const isIndeterminate = computed(() => {
  const count = selectedExercises.value.length
  return count > 0 && count < exercises.value.length
})

// 对话框
const viewDialogVisible = ref(false)
const editDialogVisible = ref(false)
const currentExercise = ref(null)
const editForm = ref(null)
const editFormRef = ref(null)
const saving = ref(false)

// 表单验证规则
const editRules = {
  question_text: [
    { required: true, message: '请输入题目', trigger: 'blur' }
  ],
  correct_answer: [
    { required: true, message: '请输入答案', trigger: 'blur' }
  ]
}

// 获取练习题列表
async function fetchExercises() {
  loading.value = true
  try {
    const params = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }

    if (filters.value.poetry_id) {
      params.poetry_id = filters.value.poetry_id
    }
    if (filters.value.question_type) {
      params.question_type = filters.value.question_type
    }
    if (filters.value.difficulty) {
      params.difficulty = filters.value.difficulty
    }

    const response = await api.get('/exercises', { params })
    // 处理不同的响应结构
    if (response.data && response.data.items) {
      exercises.value = response.data.items || []
      total.value = response.data.total || exercises.value.length
    } else {
      exercises.value = response.data || []
      total.value = exercises.value.length
    }
  } catch (error) {
    console.error('获取练习题列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 获取诗词列表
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

// 筛选
function handleFilter() {
  currentPage.value = 1
  fetchExercises()
}

// 重置
function handleReset() {
  filters.value = {
    poetry_id: null,
    question_type: null,
    difficulty: null
  }
  currentPage.value = 1
  fetchExercises()
}

// 分页
function handlePageChange(page) {
  currentPage.value = page
  fetchExercises()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchExercises()
}

// 全选
function handleSelectAll(val) {
  if (val) {
    // 只选择有有效ID的练习题
    selectedExercises.value = exercises.value
      .filter(e => e.id !== undefined && e.id !== null)
      .map(e => e.id)
  } else {
    selectedExercises.value = []
  }
}

// 选择单个
function handleSelectExercise(id, checked) {
  // 检查ID是否有效
  if (!id) {
    return
  }
  
  if (checked) {
    selectedExercises.value.push(id)
  } else {
    const index = selectedExercises.value.indexOf(id)
    if (index > -1) {
      selectedExercises.value.splice(index, 1)
    }
  }
  
  // 计算全选状态时只考虑有有效ID的练习题
  const validExercises = exercises.value.filter(e => e.id !== undefined && e.id !== null)
  selectAll.value = selectedExercises.value.length === validExercises.length
}

// 查看
function viewExercise(exercise) {
  currentExercise.value = exercise
  viewDialogVisible.value = true
}

// 编辑
function editExercise(exercise) {
  viewDialogVisible.value = false
  currentExercise.value = exercise
  
  // 处理选项数据，支持数组和对象格式
  let options = []
  if (exercise.options) {
    if (Array.isArray(exercise.options)) {
      options = [...exercise.options]
    } else if (typeof exercise.options === 'object') {
      // 如果是对象，转换为数组
      options = Object.values(exercise.options)
    }
  }
  
  editForm.value = {
    id: exercise.id,
    question_text: exercise.question_text,
    options: options,
    correct_answer: exercise.correct_answer,
    explanation: exercise.explanation || '',
    difficulty: exercise.difficulty,
    question_type: exercise.question_type
  }
  editDialogVisible.value = true
}

// 添加选项
function addOption() {
  if (editForm.value.options.length < 6) {
    editForm.value.options.push('')
  }
}

// 删除选项
function removeOption(index) {
  if (editForm.value.options.length > 2) {
    editForm.value.options.splice(index, 1)
  }
}

// 保存编辑
async function handleSave() {
  if (!editFormRef.value) return

  await editFormRef.value.validate(async (valid) => {
    if (!valid) return

    saving.value = true
    try {
      await api.put(`/exercises/${editForm.value.id}`, {
        question_text: editForm.value.question_text,
        options: editForm.value.options.length > 0 ? editForm.value.options : null,
        correct_answer: editForm.value.correct_answer,
        explanation: editForm.value.explanation,
        difficulty: editForm.value.difficulty
      })

      ElMessage.success('保存成功')
      editDialogVisible.value = false
      fetchExercises()
    } catch (error) {
      console.error('保存失败:', error)
    } finally {
      saving.value = false
    }
  })
}

// 复制
async function copyExercise(exercise) {
  let content = `${exercise.question_type_display}\n\n`
  content += `题目：${exercise.question_text}\n\n`

  if (exercise.question_type === 'choice' && exercise.options) {
    let optionsArray = []
    if (Array.isArray(exercise.options)) {
      optionsArray = exercise.options
    } else if (typeof exercise.options === 'object') {
      optionsArray = Object.values(exercise.options)
    }
    
    optionsArray.forEach((option, index) => {
      content += `${String.fromCharCode(65 + index)}. ${option}\n`
    })
    content += '\n'
  }

  content += `答案：${exercise.correct_answer}\n\n`

  if (exercise.explanation) {
    content += `解析：${exercise.explanation}`
  }

  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('题目已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 删除
async function deleteExercise(exerciseId) {
  if (!exerciseId) {
    ElMessage.error('练习题ID无效')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      '确定要删除这道题目吗？此操作不可恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await api.delete(`/exercises/${exerciseId}`)
    ElMessage.success('删除成功')
    fetchExercises()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      
      // 显示详细的错误信息
      let errorMessage = '删除失败'
      if (error.response) {
        // 服务器返回了错误响应
        errorMessage = error.response.data?.error?.message || error.response.data?.detail || `服务器错误 (${error.response.status})`
      } else if (error.request) {
        // 请求已发送但没有收到响应
        errorMessage = '无法连接到服务器，请检查后端服务是否正常运行'
      } else {
        // 其他错误
        errorMessage = error.message || '未知错误'
      }
      
      ElMessage.error(errorMessage)
    }
  }
}

// 批量删除
async function handleBatchDelete() {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedExercises.value.length} 道题目吗？此操作不可恢复。`,
      '确认批量删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 过滤掉无效的ID
    const validIds = selectedExercises.value.filter(id => id !== undefined && id !== null)
    if (validIds.length === 0) {
      ElMessage.error('没有有效的练习题ID')
      return
    }
    
    const promises = validIds.map(id => api.delete(`/exercises/${id}`))
    const results = await Promise.allSettled(promises)
    
    // 统计成功和失败的数量
    const successCount = results.filter(r => r.status === 'fulfilled').length
    const failCount = results.filter(r => r.status === 'rejected').length
    
    if (failCount === 0) {
      ElMessage.success(`成功删除 ${successCount} 道题目`)
    } else if (successCount === 0) {
      ElMessage.error(`删除失败，请检查后端服务是否正常运行`)
    } else {
      ElMessage.warning(`成功删除 ${successCount} 道题目，${failCount} 道题目删除失败`)
    }
    
    selectedExercises.value = []
    selectAll.value = false
    fetchExercises()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除操作失败')
    }
  }
}

// 跳转到生成页面
function goToGenerate() {
  router.push({ name: 'ExerciseGenerate' })
}

// 返回
function handleBack() {
  router.back()
}

// 格式化日期
function formatDate(dateString) {
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN')
}

// 选项处理辅助函数
function getOptionsArray(options) {
  if (!options) return []
  if (Array.isArray(options)) return options
  if (typeof options === 'object') return Object.values(options)
  return []
}

function getOptionKey(index) {
  return String.fromCharCode(65 + index) // A, B, C, D...
}

onMounted(() => {
  // 从URL查询参数中获取诗词ID
  if (route.query.poetry_id) {
    filters.value.poetry_id = route.query.poetry_id
  }
  
  fetchExercises()
  fetchPoetryList()
})
</script>

<style scoped>
.exercise-list-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.filter-card {
  margin-top: 20px;
}

.action-bar {
  margin-top: 15px;
  display: flex;
  gap: 10px;
}

.list-card {
  margin-top: 20px;
}

.empty-state {
  padding: 40px 0;
}

.exercise-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.select-all-checkbox {
  margin-bottom: 15px;
}

.exercise-item {
  border: 1px solid #e4e7ed;
  transition: all 0.3s;
}

.exercise-item.selected {
  border-color: #409eff;
  background-color: #f0f9ff;
}

.exercise-header {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-bottom: 15px;
}

.exercise-number {
  margin-left: auto;
  font-weight: 600;
  color: #333;
}

.exercise-poetry {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  color: #666;
  font-size: 14px;
}

.exercise-question {
  font-size: 16px;
  line-height: 1.8;
  color: #333;
  margin-bottom: 15px;
}

.exercise-options {
  margin-bottom: 15px;
}

.option-item {
  padding: 8px 0;
  display: flex;
  gap: 10px;
}

.option-label {
  font-weight: 600;
  color: #666;
  min-width: 25px;
}

.exercise-answer,
.exercise-explanation {
  margin-bottom: 10px;
}

.answer-label,
.explanation-label {
  font-weight: 600;
  color: #333;
  margin-bottom: 5px;
}

.answer-content {
  color: #67c23a;
  font-weight: 500;
}

.explanation-content {
  color: #666;
  line-height: 1.6;
}

.exercise-actions {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.exercise-detail {
  padding: 10px 0;
}

.detail-section {
  margin-top: 20px;
}

.detail-section h4 {
  margin-bottom: 10px;
  color: #333;
}

.detail-section p {
  line-height: 1.8;
  color: #666;
}

.answer-text {
  color: #67c23a;
  font-weight: 500;
}

.options-editor {
  width: 100%;
}

.option-editor-item {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.option-editor-item .option-label {
  min-width: 25px;
}

@media (max-width: 768px) {
  .exercise-list-container {
    padding: 10px;
  }

  .exercise-header {
    flex-wrap: wrap;
  }

  .exercise-actions {
    flex-wrap: wrap;
  }
}
</style>
