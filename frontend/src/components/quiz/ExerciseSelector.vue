<template>
  <div class="exercise-selector">
    <!-- 筛选器 -->
    <div class="filter-section">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-select
            v-model="filters.question_type"
            placeholder="题目类型"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="全部类型" value="" />
            <el-option label="单选题" value="single_choice" />
            <el-option label="多选题" value="multiple_choice" />
            <el-option label="填空题" value="fill_blank" />
            <el-option label="判断题" value="true_false" />
          </el-select>
        </el-col>
        <el-col :span="8">
          <el-select
            v-model="filters.difficulty"
            placeholder="难度等级"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="全部难度" value="" />
            <el-option label="简单" value="easy" />
            <el-option label="中等" value="medium" />
            <el-option label="困难" value="hard" />
          </el-select>
        </el-col>
        <el-col :span="8">
          <el-input
            v-model="filters.keyword"
            placeholder="搜索题目内容"
            clearable
            @input="handleSearchInput"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>
      </el-row>
    </div>

    <!-- 选择统计和导入 -->
    <div class="selection-stats">
      <div class="stats-info">
        <span>已选择 <strong>{{ selectedExercises.length }}</strong> 道题目</span>
        <span class="total-info">共 {{ total }} 道题目</span>
      </div>
      <div class="selection-actions">
        <el-button
          size="small"
          type="success"
          @click="handleShowImport"
        >
          <el-icon><Upload /></el-icon>
          导入练习题
        </el-button>
        <el-button
          size="small"
          @click="handleSelectAll"
          :disabled="exercises.length === 0"
        >
          全选当前页
        </el-button>
        <el-button
          size="small"
          @click="handleClearSelection"
          :disabled="selectedExercises.length === 0"
        >
          清空选择
        </el-button>
      </div>
    </div>

    <!-- 练习题列表 -->
    <div v-loading="loading" class="exercise-list">
      <el-empty v-if="!loading && exercises.length === 0" description="暂无练习题">
        <el-button type="primary" @click="$emit('create-exercise')">
          生成练习题
        </el-button>
      </el-empty>

      <div v-else class="exercise-grid">
        <div
          v-for="exercise in exercises"
          :key="exercise.id"
          class="exercise-card"
          :class="{ 'selected': isSelected(exercise.id) }"
          @click="handleToggleSelection(exercise)"
        >
          <div class="exercise-header">
            <el-checkbox
              :model-value="isSelected(exercise.id)"
              @change="handleToggleSelection(exercise)"
              @click.stop
            />
            <el-tag :type="getTypeTagType(exercise.question_type)" size="small">
              {{ getExerciseTypeLabel(exercise.question_type) }}
            </el-tag>
            <el-tag
              :type="getDifficultyTagType(exercise.difficulty)"
              size="small"
              effect="plain"
            >
              {{ getDifficultyLabel(exercise.difficulty) }}
            </el-tag>
          </div>

          <div class="exercise-content">
            <div class="exercise-question">{{ exercise.question }}</div>
            
            <!-- 选择题选项预览 -->
            <div
              v-if="exercise.question_type === 'single_choice' || exercise.question_type === 'multiple_choice'"
              class="exercise-options"
            >
              <div
                v-for="(option, index) in exercise.options.slice(0, 2)"
                :key="index"
                class="option-preview"
              >
                {{ String.fromCharCode(65 + index) }}. {{ option }}
              </div>
              <div v-if="exercise.options.length > 2" class="more-options">
                还有 {{ exercise.options.length - 2 }} 个选项...
              </div>
            </div>

            <!-- 填空题答案预览 -->
            <div v-if="exercise.question_type === 'fill_blank'" class="exercise-answer">
              <span class="answer-label">答案：</span>
              <span class="answer-text">{{ exercise.answer }}</span>
            </div>

            <!-- 判断题答案预览 -->
            <div v-if="exercise.question_type === 'true_false'" class="exercise-answer">
              <span class="answer-label">答案：</span>
              <el-tag :type="exercise.answer === 'true' ? 'success' : 'danger'" size="small">
                {{ exercise.answer === 'true' ? '正确' : '错误' }}
              </el-tag>
            </div>
          </div>

          <div class="exercise-footer">
            <span class="exercise-id">ID: {{ exercise.id.slice(-8) }}</span>
            <el-button
              type="primary"
              text
              size="small"
              @click.stop="handlePreviewExercise(exercise)"
            >
              预览
            </el-button>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-container">
        <el-pagination
          :current-page="currentPage"
          :page-size="pageSize"
          :page-sizes="[12, 24, 48]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <!-- 练习题预览对话框 -->
    <el-dialog
      v-model="previewDialogVisible"
      title="题目详情预览"
      width="650px"
      :before-close="handleClosePreview"
    >
      <div v-if="previewExercise" class="exercise-preview">
        <div class="preview-header">
          <el-tag :type="getTypeTagType(previewExercise.question_type)" size="large">
            {{ getExerciseTypeLabel(previewExercise.question_type) }}
          </el-tag>
          <el-tag :type="getDifficultyTagType(previewExercise.difficulty)" effect="plain" size="large">
            {{ getDifficultyLabel(previewExercise.difficulty) }}
          </el-tag>
          <el-tag v-if="previewExercise.score" type="info" effect="plain" size="large">
            {{ previewExercise.score }} 分
          </el-tag>
        </div>

        <div class="preview-question">
          <h4>题目内容：</h4>
          <p class="question-text">{{ previewExercise.question }}</p>
        </div>

        <!-- 选择题选项 -->
        <div
          v-if="previewExercise.question_type === 'single_choice' || previewExercise.question_type === 'multiple_choice'"
          class="preview-options"
        >
          <h4>选项：</h4>
          <div
            v-for="(option, index) in previewExercise.options"
            :key="index"
            class="preview-option"
            :class="{ 'correct-option': isCorrectOption(index) }"
          >
            <span class="option-label">{{ String.fromCharCode(65 + index) }}.</span>
            <span class="option-text">{{ option }}</span>
          </div>
        </div>

        <!-- 答案部分 -->
        <div class="preview-answer">
          <h4>正确答案：</h4>
          <div class="answer-content">
            <div v-if="previewExercise.question_type === 'single_choice'" class="answer-text">
              <el-tag type="success" size="large">
                {{ String.fromCharCode(65 + previewExercise.correct_answer) }}
              </el-tag>
              <span class="answer-detail">{{ previewExercise.options[previewExercise.correct_answer] }}</span>
            </div>
            <div v-else-if="previewExercise.question_type === 'multiple_choice'" class="answer-text">
              <el-tag
                v-for="(answerIndex, index) in previewExercise.correct_answer"
                :key="index"
                type="success"
                size="large"
                style="margin-right: 8px;"
              >
                {{ String.fromCharCode(65 + answerIndex) }}
              </el-tag>
            </div>
            <div v-else class="answer-text">
              <el-tag type="success" size="large">{{ previewExercise.answer }}</el-tag>
            </div>
          </div>
        </div>

        <!-- 解析部分 -->
        <div v-if="previewExercise.explanation" class="preview-explanation">
          <h4>答案解析：</h4>
          <p class="explanation-text">{{ previewExercise.explanation }}</p>
        </div>

        <!-- 题目元信息 -->
        <div class="preview-meta">
          <el-divider />
          <div class="meta-info">
            <span v-if="previewExercise.created_at" class="meta-item">
              <el-icon><Clock /></el-icon>
              创建时间：{{ formatDate(previewExercise.created_at) }}
            </span>
            <span class="meta-item">
              <el-icon><Document /></el-icon>
              题目ID：{{ previewExercise.id }}
            </span>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="handleClosePreview">关闭</el-button>
        <el-button
          type="primary"
          @click="handleToggleSelectionFromPreview"
        >
          {{ isSelected(previewExercise?.id) ? '取消选择' : '选择此题' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 练习题导入对话框 -->
    <el-dialog
      v-model="importDialogVisible"
      title="导入练习题"
      width="600px"
      :before-close="handleCloseImport"
    >
      <div class="import-content">
        <el-alert
          title="导入说明"
          type="info"
          :closable="false"
          show-icon
        >
          <template #default>
            <p>支持导入 CSV 和 JSON 格式的练习题文件</p>
            <p><strong>CSV 格式要求：</strong>题目,类型,选项,答案,解析,难度</p>
            <p><strong>JSON 格式要求：</strong>包含 question, question_type, options, answer, explanation, difficulty 字段</p>
          </template>
        </el-alert>

        <div class="file-upload-section">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".csv,.json"
            @change="handleFileChange"
            @remove="handleFileRemove"
          >
            <template #trigger>
              <el-button type="primary">
                <el-icon><Upload /></el-icon>
                选择文件
              </el-button>
            </template>
            <template #tip>
              <div class="el-upload__tip">
                只能上传 CSV/JSON 文件，且不超过 10MB
              </div>
            </template>
          </el-upload>
        </div>

        <!-- 文件预览 -->
        <div v-if="importPreview.length > 0" class="import-preview">
          <h4>导入预览（前5条）</h4>
          <div class="preview-list">
            <div
              v-for="(item, index) in importPreview.slice(0, 5)"
              :key="index"
              class="preview-item"
              :class="{ 'error': item.error }"
            >
              <div class="preview-header">
                <span class="preview-index">{{ index + 1 }}</span>
                <el-tag v-if="item.error" type="danger" size="small">错误</el-tag>
                <el-tag v-else :type="getTypeTagType(item.question_type)" size="small">
                  {{ getExerciseTypeLabel(item.question_type) }}
                </el-tag>
              </div>
              <div class="preview-content">
                <div class="preview-question">{{ item.question }}</div>
                <div v-if="item.error" class="preview-error">{{ item.error }}</div>
              </div>
            </div>
          </div>
          <div v-if="importPreview.length > 5" class="more-preview">
            还有 {{ importPreview.length - 5 }} 条数据...
          </div>
          <div class="import-stats">
            <span>总计：{{ importPreview.length }} 条</span>
            <span class="error-count" v-if="importErrors > 0">
              错误：{{ importErrors }} 条
            </span>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="handleCloseImport">取消</el-button>
        <el-button
          type="primary"
          @click="handleConfirmImport"
          :loading="importing"
          :disabled="!selectedFile || importErrors > 0"
        >
          确认导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Upload, Clock, Document } from '@element-plus/icons-vue'
import { debounce } from 'lodash-es'
import api from '@/utils/api'

const props = defineProps({
  poetryId: {
    type: String,
    required: true
  },
  selectedExercises: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:selected-exercises', 'create-exercise'])

const loading = ref(false)
const exercises = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)
const previewDialogVisible = ref(false)
const previewExercise = ref(null)

// 导入相关状态
const importDialogVisible = ref(false)
const importing = ref(false)
const selectedFile = ref(null)
const importPreview = ref([])
const uploadRef = ref(null)

const filters = reactive({
  question_type: '',
  difficulty: '',
  keyword: ''
})

// 计算属性
const selectedExerciseIds = computed(() => {
  return new Set(props.selectedExercises.map(ex => ex.id))
})

const importErrors = computed(() => {
  return importPreview.value.filter(item => item.error).length
})

// 监听诗词ID变化
watch(() => props.poetryId, (newPoetryId) => {
  if (newPoetryId) {
    resetFilters()
    fetchExercises()
  }
}, { immediate: true })

// 获取练习题列表
async function fetchExercises() {
  if (!props.poetryId) return

  loading.value = true
  try {
    const params = {
      poetry_id: props.poetryId,
      page: currentPage.value,
      page_size: pageSize.value
    }

    if (filters.question_type) params.question_type = filters.question_type
    if (filters.difficulty) params.difficulty = filters.difficulty
    if (filters.keyword) params.keyword = filters.keyword

    const response = await api.get('/exercises', { params })
    exercises.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取练习题失败')
  } finally {
    loading.value = false
  }
}

// 重置筛选器
function resetFilters() {
  filters.question_type = ''
  filters.difficulty = ''
  filters.keyword = ''
  currentPage.value = 1
}

// 筛选变化处理
function handleFilterChange() {
  currentPage.value = 1
  fetchExercises()
}

// 搜索输入处理（防抖）
const handleSearchInput = debounce(() => {
  handleFilterChange()
}, 500)

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  fetchExercises()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchExercises()
}

// 选择相关方法
function isSelected(exerciseId) {
  return selectedExerciseIds.value.has(exerciseId)
}

function handleToggleSelection(exercise) {
  const newSelected = [...props.selectedExercises]
  const index = newSelected.findIndex(ex => ex.id === exercise.id)
  
  if (index > -1) {
    newSelected.splice(index, 1)
  } else {
    newSelected.push(exercise)
  }
  
  emit('update:selected-exercises', newSelected)
}

function handleSelectAll() {
  const newSelected = [...props.selectedExercises]
  
  exercises.value.forEach(exercise => {
    if (!isSelected(exercise.id)) {
      newSelected.push(exercise)
    }
  })
  
  emit('update:selected-exercises', newSelected)
}

function handleClearSelection() {
  emit('update:selected-exercises', [])
}

// 预览相关方法
function handlePreviewExercise(exercise) {
  previewExercise.value = exercise
  previewDialogVisible.value = true
}

function handleClosePreview() {
  previewDialogVisible.value = false
  previewExercise.value = null
}

function handleToggleSelectionFromPreview() {
  if (previewExercise.value) {
    handleToggleSelection(previewExercise.value)
  }
}

// 检查选项是否为正确答案
function isCorrectOption(index) {
  if (!previewExercise.value) return false
  
  if (previewExercise.value.question_type === 'single_choice') {
    return previewExercise.value.correct_answer === index
  } else if (previewExercise.value.question_type === 'multiple_choice') {
    return previewExercise.value.correct_answer.includes(index)
  }
  
  return false
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return ''
  
  try {
    const date = new Date(dateString)
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch (error) {
    return dateString
  }
}

// 导入相关方法
function handleShowImport() {
  importDialogVisible.value = true
}

function handleCloseImport() {
  importDialogVisible.value = false
  selectedFile.value = null
  importPreview.value = []
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

function handleFileChange(file) {
  selectedFile.value = file.raw
  parseImportFile(file.raw)
}

function handleFileRemove() {
  selectedFile.value = null
  importPreview.value = []
}

async function parseImportFile(file) {
  try {
    const text = await readFileAsText(file)
    
    if (file.name.endsWith('.csv')) {
      parseCSVContent(text)
    } else if (file.name.endsWith('.json')) {
      parseJSONContent(text)
    } else {
      ElMessage.error('不支持的文件格式')
    }
  } catch (error) {
    ElMessage.error('文件解析失败：' + error.message)
  }
}

function readFileAsText(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => resolve(e.target.result)
    reader.onerror = (e) => reject(new Error('文件读取失败'))
    reader.readAsText(file, 'UTF-8')
  })
}

function parseCSVContent(text) {
  const lines = text.split('\n').filter(line => line.trim())
  const preview = []
  
  // 跳过标题行
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i].trim()
    if (!line) continue
    
    try {
      const columns = parseCSVLine(line)
      if (columns.length < 4) {
        preview.push({
          question: line.substring(0, 50) + '...',
          error: '列数不足，需要至少4列（题目,类型,选项,答案）'
        })
        continue
      }
      
      const [question, type, options, answer, explanation = '', difficulty = 'medium'] = columns
      
      const item = {
        question: question.trim(),
        question_type: mapQuestionType(type.trim()),
        options: type.includes('choice') ? options.split('|').map(opt => opt.trim()) : [],
        answer: answer.trim(),
        explanation: explanation.trim(),
        difficulty: difficulty.trim() || 'medium'
      }
      
      // 验证数据
      const error = validateExerciseData(item)
      if (error) {
        item.error = error
      }
      
      preview.push(item)
    } catch (error) {
      preview.push({
        question: line.substring(0, 50) + '...',
        error: '解析错误：' + error.message
      })
    }
  }
  
  importPreview.value = preview
}

function parseJSONContent(text) {
  try {
    const data = JSON.parse(text)
    const exercises = Array.isArray(data) ? data : [data]
    
    const preview = exercises.map(item => {
      const exercise = {
        question: item.question || '',
        question_type: item.question_type || '',
        options: item.options || [],
        answer: item.answer || '',
        explanation: item.explanation || '',
        difficulty: item.difficulty || 'medium'
      }
      
      const error = validateExerciseData(exercise)
      if (error) {
        exercise.error = error
      }
      
      return exercise
    })
    
    importPreview.value = preview
  } catch (error) {
    ElMessage.error('JSON 格式错误：' + error.message)
  }
}

function parseCSVLine(line) {
  const result = []
  let current = ''
  let inQuotes = false
  
  for (let i = 0; i < line.length; i++) {
    const char = line[i]
    
    if (char === '"') {
      inQuotes = !inQuotes
    } else if (char === ',' && !inQuotes) {
      result.push(current)
      current = ''
    } else {
      current += char
    }
  }
  
  result.push(current)
  return result.map(item => item.replace(/^"|"$/g, ''))
}

function mapQuestionType(type) {
  const typeMap = {
    '单选': 'single_choice',
    '单选题': 'single_choice',
    '多选': 'multiple_choice',
    '多选题': 'multiple_choice',
    '填空': 'fill_blank',
    '填空题': 'fill_blank',
    '判断': 'true_false',
    '判断题': 'true_false'
  }
  return typeMap[type] || type
}

function validateExerciseData(item) {
  if (!item.question) return '题目不能为空'
  if (!item.question_type) return '题目类型不能为空'
  
  const validTypes = ['single_choice', 'multiple_choice', 'fill_blank', 'true_false']
  if (!validTypes.includes(item.question_type)) {
    return '无效的题目类型'
  }
  
  if ((item.question_type === 'single_choice' || item.question_type === 'multiple_choice') && 
      (!item.options || item.options.length < 2)) {
    return '选择题至少需要2个选项'
  }
  
  if (!item.answer) return '答案不能为空'
  
  return null
}

async function handleConfirmImport() {
  if (!selectedFile.value || importErrors.value > 0) return
  
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('title', `导入的测验 - ${new Date().toLocaleString()}`)
    formData.append('poetry_id', props.poetryId)
    formData.append('time_limit', '30')
    
    const response = await api.post('/quizzes/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    
    ElMessage.success('练习题导入成功')
    handleCloseImport()
    
    // 刷新练习题列表
    await fetchExercises()
    
    // 如果导入成功，可以选择自动选中导入的练习题
    if (response.data.imported_exercises) {
      const newSelected = [...props.selectedExercises, ...response.data.imported_exercises]
      emit('update:selected-exercises', newSelected)
    }
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    importing.value = false
  }
}

// 工具方法
function getExerciseTypeLabel(type) {
  const typeLabels = {
    'single_choice': '单选题',
    'multiple_choice': '多选题',
    'fill_blank': '填空题',
    'true_false': '判断题'
  }
  return typeLabels[type] || type
}

function getTypeTagType(type) {
  const typeMap = {
    'single_choice': 'primary',
    'multiple_choice': 'success',
    'fill_blank': 'warning',
    'true_false': 'info'
  }
  return typeMap[type] || 'info'
}

function getDifficultyLabel(difficulty) {
  const difficultyLabels = {
    'easy': '简单',
    'medium': '中等',
    'hard': '困难'
  }
  return difficultyLabels[difficulty] || difficulty
}

function getDifficultyTagType(difficulty) {
  const difficultyMap = {
    'easy': 'success',
    'medium': 'warning',
    'hard': 'danger'
  }
  return difficultyMap[difficulty] || 'info'
}

onMounted(() => {
  if (props.poetryId) {
    fetchExercises()
  }
})
</script>

<style scoped>
.exercise-selector {
  width: 100%;
}

.filter-section {
  margin-bottom: 20px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
}

.selection-stats {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 15px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
}

.stats-info {
  display: flex;
  align-items: center;
  gap: 20px;
}

.total-info {
  color: #666;
  font-size: 14px;
}

.selection-actions {
  display: flex;
  gap: 10px;
}

.exercise-list {
  min-height: 400px;
}

.exercise-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.exercise-card {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
  cursor: pointer;
  transition: all 0.3s;
  background: #fff;
}

.exercise-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.exercise-card.selected {
  border-color: #409eff;
  background: #f0f8ff;
}

.exercise-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
}

.exercise-content {
  margin-bottom: 15px;
}

.exercise-question {
  font-size: 14px;
  color: #333;
  line-height: 1.5;
  margin-bottom: 10px;
  font-weight: 500;
}

.exercise-options {
  font-size: 13px;
  color: #666;
}

.option-preview {
  margin-bottom: 5px;
  padding-left: 10px;
}

.more-options {
  color: #999;
  font-style: italic;
  padding-left: 10px;
}

.exercise-answer {
  font-size: 13px;
  color: #666;
}

.answer-label {
  font-weight: 500;
  color: #333;
}

.answer-text {
  color: #409eff;
  font-weight: 500;
}

.exercise-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 10px;
  border-top: 1px solid #eee;
}

.exercise-id {
  font-size: 12px;
  color: #999;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

/* 预览对话框样式 */
.exercise-preview {
  padding: 10px 0;
}

.preview-header {
  display: flex;
  gap: 10px;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 2px solid #f0f0f0;
}

.preview-question,
.preview-options,
.preview-answer,
.preview-explanation {
  margin-bottom: 24px;
}

.preview-question h4,
.preview-options h4,
.preview-answer h4,
.preview-explanation h4 {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
}

.preview-question h4::before,
.preview-options h4::before,
.preview-answer h4::before,
.preview-explanation h4::before {
  content: '';
  display: inline-block;
  width: 4px;
  height: 16px;
  background: #409eff;
  margin-right: 8px;
  border-radius: 2px;
}

.question-text {
  color: #303133;
  line-height: 1.8;
  font-size: 15px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
  border-left: 3px solid #409eff;
}

.preview-option {
  padding: 10px 12px;
  margin-bottom: 8px;
  color: #606266;
  background: #f8f9fa;
  border-radius: 6px;
  display: flex;
  align-items: flex-start;
  transition: all 0.3s;
  border: 1px solid transparent;
}

.preview-option:hover {
  background: #ecf5ff;
  border-color: #b3d8ff;
}

.preview-option.correct-option {
  background: #f0f9ff;
  border: 1px solid #b3e19d;
}

.option-label {
  font-weight: 600;
  color: #409eff;
  margin-right: 8px;
  min-width: 24px;
}

.option-text {
  flex: 1;
  line-height: 1.6;
}

.answer-content {
  padding: 12px;
  background: #f0f9ff;
  border-radius: 6px;
  border-left: 3px solid #67c23a;
}

.answer-text {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.answer-detail {
  color: #606266;
  font-size: 14px;
}

.explanation-text {
  color: #606266;
  line-height: 1.8;
  font-size: 14px;
  padding: 12px;
  background: #fffbf0;
  border-radius: 6px;
  border-left: 3px solid #e6a23c;
}

.preview-meta {
  margin-top: 20px;
}

.meta-info {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  font-size: 13px;
  color: #909399;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 导入对话框样式 */
.import-content {
  padding: 10px 0;
}

.file-upload-section {
  margin: 20px 0;
}

.import-preview {
  margin-top: 20px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
}

.import-preview h4 {
  font-size: 14px;
  color: #333;
  margin-bottom: 15px;
}

.preview-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.preview-item {
  padding: 10px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  background: #f8f9fa;
}

.preview-item.error {
  border-color: #f56c6c;
  background: #fef0f0;
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.preview-index {
  width: 20px;
  height: 20px;
  background: #409eff;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.preview-content {
  font-size: 13px;
}

.preview-question {
  color: #333;
  margin-bottom: 5px;
}

.preview-error {
  color: #f56c6c;
  font-weight: 500;
}

.more-preview {
  text-align: center;
  color: #666;
  font-size: 13px;
  margin-top: 10px;
  padding: 10px;
  background: #f0f0f0;
  border-radius: 6px;
}

.import-stats {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #e4e7ed;
  font-size: 14px;
}

.error-count {
  color: #f56c6c;
  font-weight: 500;
}

@media (max-width: 768px) {
  .filter-section .el-row {
    flex-direction: column;
    gap: 15px;
  }
  
  .selection-stats {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .exercise-grid {
    grid-template-columns: 1fr;
  }
  
  .stats-info {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .selection-actions {
    flex-wrap: wrap;
  }
}
</style>