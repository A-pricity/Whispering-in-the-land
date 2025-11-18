<template>
  <div class="question-importer">
    <!-- 上传区域 -->
    <div v-if="!importResult" class="upload-section">
      <el-card shadow="never">
        <template #header>
          <div class="card-header">
            <el-icon><Upload /></el-icon>
            <span>批量导入题目</span>
          </div>
        </template>

        <!-- 模板下载 -->
        <div class="template-section">
          <el-alert
            title="使用说明"
            type="info"
            :closable="false"
            show-icon
          >
            <p>1. 点击下方按钮下载导入模板</p>
            <p>2. 按照模板格式填写题目信息</p>
            <p>3. 上传填写好的文件进行导入</p>
          </el-alert>

          <el-button
            type="primary"
            :icon="Download"
            :loading="downloadingTemplate"
            @click="handleDownloadTemplate"
            class="download-btn"
          >
            下载导入模板
          </el-button>
        </div>

        <!-- 文件上传 -->
        <el-divider />

        <el-upload
          ref="uploadRef"
          class="upload-area"
          drag
          :auto-upload="false"
          :on-change="handleFileChange"
          :before-upload="beforeUpload"
          :limit="1"
          :accept="'.xlsx,.csv'"
          :show-file-list="false"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="upload-text">
            <p class="upload-title">将文件拖到此处，或<em>点击上传</em></p>
            <p class="upload-hint">支持 .xlsx 和 .csv 格式，文件大小不超过 10MB</p>
          </div>
        </el-upload>

        <!-- 已选文件 -->
        <div v-if="selectedFile" class="selected-file">
          <el-icon><Document /></el-icon>
          <span class="file-name">{{ selectedFile.name }}</span>
          <span class="file-size">{{ formatFileSize(selectedFile.size) }}</span>
          <el-button
            type="danger"
            text
            :icon="Delete"
            @click="handleRemoveFile"
          >
            移除
          </el-button>
        </div>

        <!-- 上传按钮 -->
        <div v-if="selectedFile" class="upload-actions">
          <el-button
            type="primary"
            size="large"
            :loading="uploading"
            @click="handleUpload"
          >
            <el-icon><Upload /></el-icon>
            开始导入
          </el-button>
        </div>
      </el-card>
    </div>

    <!-- 导入结果预览 -->
    <div v-if="importResult" class="result-section">
      <el-card shadow="never">
        <template #header>
          <div class="result-header">
            <div class="header-left">
              <el-icon :class="importResult.failed > 0 ? 'warning-icon' : 'success-icon'">
                <component :is="importResult.failed > 0 ? WarningFilled : SuccessFilled" />
              </el-icon>
              <span>导入结果</span>
            </div>
            <div class="header-actions">
              <el-button size="small" @click="handleReimport">
                <el-icon><Refresh /></el-icon>
                重新导入
              </el-button>
              <el-button
                v-if="importResult.success > 0"
                type="primary"
                size="small"
                @click="handleConfirmImport"
              >
                <el-icon><Check /></el-icon>
                确认导入 ({{ importResult.success }} 道题)
              </el-button>
            </div>
          </div>
        </template>

        <!-- 统计信息 -->
        <div class="result-stats">
          <el-statistic title="成功" :value="importResult.success">
            <template #suffix>
              <span>道</span>
            </template>
          </el-statistic>
          <el-statistic title="失败" :value="importResult.failed">
            <template #suffix>
              <span>道</span>
            </template>
          </el-statistic>
          <el-statistic title="总计" :value="importResult.success + importResult.failed">
            <template #suffix>
              <span>道</span>
            </template>
          </el-statistic>
        </div>

        <el-divider />

        <!-- 成功题目列表 -->
        <div v-if="successQuestions.length > 0" class="success-section">
          <div class="section-title">
            <el-icon class="success-icon"><SuccessFilled /></el-icon>
            <span>成功导入的题目 ({{ successQuestions.length }})</span>
            <el-button
              text
              size="small"
              @click="successExpanded = !successExpanded"
            >
              {{ successExpanded ? '收起' : '展开' }}
              <el-icon><component :is="successExpanded ? ArrowUp : ArrowDown" /></el-icon>
            </el-button>
          </div>

          <el-collapse-transition>
            <div v-show="successExpanded" class="question-list">
              <div
                v-for="(question, index) in successQuestions"
                :key="index"
                class="question-item success-item"
              >
                <div class="question-header">
                  <el-icon class="check-icon"><CircleCheckFilled /></el-icon>
                  <span class="question-number">第 {{ index + 1 }} 题</span>
                  <el-tag :type="getTypeTagType(question.question_type)" size="small">
                    {{ getQuestionTypeLabel(question.question_type) }}
                  </el-tag>
                  <el-tag type="success" size="small" effect="plain">
                    {{ question.score }} 分
                  </el-tag>
                </div>
                <div class="question-content">
                  <div class="question-text">{{ question.question_text || question.content }}</div>
                  
                  <!-- 选择题选项 -->
                  <div v-if="question.question_type === 'choice' && question.options" class="question-options">
                    <div
                      v-for="(option, optKey) in question.options"
                      :key="optKey"
                      class="option-item"
                      :class="{ 'correct': optKey === question.correct_answer }"
                    >
                      <span class="option-label">{{ optKey }}.</span>
                      <span class="option-text">{{ option }}</span>
                    </div>
                  </div>

                  <!-- 答案 -->
                  <div class="question-answer">
                    <span class="answer-label">答案：</span>
                    <span class="answer-text">{{ question.correct_answer }}</span>
                  </div>
                </div>
              </div>
            </div>
          </el-collapse-transition>
        </div>

        <!-- 失败题目列表 -->
        <div v-if="failedQuestions.length > 0" class="failed-section">
          <div class="section-title">
            <el-icon class="error-icon"><CircleCloseFilled /></el-icon>
            <span>导入失败的题目 ({{ failedQuestions.length }})</span>
          </div>

          <div class="question-list">
            <div
              v-for="(item, index) in failedQuestions"
              :key="index"
              class="question-item failed-item"
            >
              <div class="question-header">
                <el-icon class="error-icon"><CircleCloseFilled /></el-icon>
                <span class="question-number">第 {{ item.row }} 行</span>
                <el-button
                  type="primary"
                  text
                  size="small"
                  @click="handleEditFailedQuestion(index)"
                >
                  <el-icon><Edit /></el-icon>
                  修正
                </el-button>
              </div>
              <div class="error-list">
                <el-alert
                  v-for="(error, errIndex) in item.errors"
                  :key="errIndex"
                  :title="`${error.field}: ${error.message}`"
                  type="error"
                  :closable="false"
                  show-icon
                />
              </div>
            </div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 编辑失败题目对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="修正题目"
      width="700px"
      :before-close="handleCloseEdit"
    >
      <el-form
        v-if="editingQuestion"
        :model="editingQuestion"
        :rules="formRules"
        ref="editFormRef"
        label-width="100px"
        label-position="top"
      >
        <el-form-item label="题型" prop="question_type" required>
          <el-select v-model="editingQuestion.question_type" @change="handleTypeChange">
            <el-option value="choice" label="选择题" />
            <el-option value="fill_blank" label="填空题" />
            <el-option value="short_answer" label="简答题" />
          </el-select>
        </el-form-item>

        <el-form-item label="题目内容" prop="content" required>
          <el-input
            v-model="editingQuestion.content"
            type="textarea"
            :rows="3"
            placeholder="请输入题目内容"
          />
        </el-form-item>

        <!-- 选择题选项 -->
        <div v-if="editingQuestion.question_type === 'choice'">
          <el-form-item
            v-for="opt in ['A', 'B', 'C', 'D']"
            :key="opt"
            :label="`选项 ${opt}`"
            :prop="`options.${opt}`"
            :required="opt === 'A' || opt === 'B'"
          >
            <el-input
              v-model="editingQuestion.options[opt]"
              placeholder="请输入选项内容"
            />
          </el-form-item>
        </div>

        <el-form-item label="正确答案" prop="correct_answer" required>
          <el-input
            v-if="editingQuestion.question_type !== 'choice'"
            v-model="editingQuestion.correct_answer"
            placeholder="请输入正确答案"
          />
          <el-select
            v-else
            v-model="editingQuestion.correct_answer"
            placeholder="请选择正确答案"
          >
            <el-option
              v-for="opt in getAvailableOptions()"
              :key="opt"
              :label="`${opt}. ${editingQuestion.options[opt] || ''}`"
              :value="opt"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="分值" prop="score" required>
          <el-input-number
            v-model="editingQuestion.score"
            :min="1"
            :max="100"
          />
        </el-form-item>

        <el-form-item label="难度" prop="difficulty">
          <el-radio-group v-model="editingQuestion.difficulty">
            <el-radio-button value="easy">简单</el-radio-button>
            <el-radio-button value="medium">中等</el-radio-button>
            <el-radio-button value="hard">困难</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="答案解析" prop="explanation">
          <el-input
            v-model="editingQuestion.explanation"
            type="textarea"
            :rows="3"
            placeholder="请输入答案解析（可选）"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="handleCloseEdit">取消</el-button>
        <el-button type="primary" @click="handleSaveEdit">保存并重新验证</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Upload,
  UploadFilled,
  Download,
  Document,
  Delete,
  SuccessFilled,
  WarningFilled,
  Refresh,
  Check,
  CircleCheckFilled,
  CircleCloseFilled,
  Edit,
  ArrowUp,
  ArrowDown
} from '@element-plus/icons-vue'
import api from '@/utils/api'

const props = defineProps({
  poetryId: {
    type: String,
    default: null
  }
})

const emit = defineEmits(['questions-imported', 'update:questions'])

// 模板下载
const downloadingTemplate = ref(false)

// 文件上传
const uploadRef = ref(null)
const selectedFile = ref(null)
const uploading = ref(false)

// 导入结果
const importResult = ref(null)
const successExpanded = ref(true)

// 编辑状态
const editDialogVisible = ref(false)
const editingQuestion = ref(null)
const editingQuestionIndex = ref(-1)
const editFormRef = ref(null)

// 表单验证规则
const formRules = {
  question_type: [
    { required: true, message: '请选择题型', trigger: 'change' }
  ],
  content: [
    { required: true, message: '请输入题目内容', trigger: 'blur' }
  ],
  correct_answer: [
    { required: true, message: '请输入正确答案', trigger: 'blur' }
  ],
  score: [
    { required: true, message: '请输入分值', trigger: 'blur' },
    { type: 'number', min: 1, max: 100, message: '分值必须在1-100之间', trigger: 'blur' }
  ]
}

// 计算属性
const successQuestions = computed(() => {
  if (!importResult.value || !importResult.value.questions) return []
  return importResult.value.questions
})

const failedQuestions = computed(() => {
  if (!importResult.value || !importResult.value.errors) return []
  
  // 按行号分组错误
  const errorsByRow = {}
  importResult.value.errors.forEach(error => {
    if (!errorsByRow[error.row]) {
      errorsByRow[error.row] = {
        row: error.row,
        errors: []
      }
    }
    errorsByRow[error.row].errors.push(error)
  })
  
  return Object.values(errorsByRow)
})

// 下载模板
async function handleDownloadTemplate() {
  downloadingTemplate.value = true
  
  try {
    const response = await api.get('/quizzes/template', {
      responseType: 'blob'
    })
    
    // 创建下载链接
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', '题目导入模板.xlsx')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    
    ElMessage.success('模板下载成功')
  } catch (error) {
    console.error('模板下载失败:', error)
    ElMessage.error('模板下载失败')
  } finally {
    downloadingTemplate.value = false
  }
}

// 文件选择
function handleFileChange(file) {
  selectedFile.value = file.raw
}

// 文件上传前验证
function beforeUpload(file) {
  // 验证文件类型
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  const isCSV = file.type === 'text/csv' || file.name.endsWith('.csv')
  
  if (!isExcel && !isCSV) {
    ElMessage.error('只支持 .xlsx 和 .csv 格式的文件')
    return false
  }
  
  // 验证文件大小（10MB）
  const isLt10M = file.size / 1024 / 1024 < 10
  if (!isLt10M) {
    ElMessage.error('文件大小不能超过 10MB')
    return false
  }
  
  return true
}

// 移除文件
function handleRemoveFile() {
  selectedFile.value = null
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

// 上传文件
async function handleUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  
  uploading.value = true
  
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    
    if (props.poetryId) {
      formData.append('poetry_id', props.poetryId)
    }
    
    const response = await api.post('/quizzes/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    
    importResult.value = response.data
    
    if (response.data.success > 0) {
      ElMessage.success(`成功导入 ${response.data.success} 道题目`)
    }
    
    if (response.data.failed > 0) {
      ElMessage.warning(`有 ${response.data.failed} 道题目导入失败，请检查并修正`)
    }
  } catch (error) {
    console.error('导入失败:', error)
    ElMessage.error('导入失败，请检查文件格式')
  } finally {
    uploading.value = false
  }
}

// 重新导入
function handleReimport() {
  importResult.value = null
  selectedFile.value = null
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

// 确认导入
function handleConfirmImport() {
  if (successQuestions.value.length === 0) {
    ElMessage.warning('没有可导入的题目')
    return
  }
  
  emit('questions-imported', successQuestions.value)
  emit('update:questions', successQuestions.value)
  ElMessage.success('题目已添加')
}

// 编辑失败的题目
function handleEditFailedQuestion(index) {
  const failedItem = failedQuestions.value[index]
  
  // 创建一个空的题目对象用于编辑
  editingQuestion.value = {
    row: failedItem.row,
    question_type: 'choice',
    content: '',
    options: { A: '', B: '', C: '', D: '' },
    correct_answer: '',
    score: 10,
    difficulty: 'medium',
    explanation: ''
  }
  
  editingQuestionIndex.value = index
  editDialogVisible.value = true
}

// 题型改变
function handleTypeChange(type) {
  if (type === 'choice' && !editingQuestion.value.options) {
    editingQuestion.value.options = { A: '', B: '', C: '', D: '' }
  }
}

// 获取可用选项
function getAvailableOptions() {
  if (!editingQuestion.value || !editingQuestion.value.options) return []
  
  return Object.keys(editingQuestion.value.options).filter(key => {
    return editingQuestion.value.options[key] && editingQuestion.value.options[key].trim() !== ''
  })
}

// 保存编辑
async function handleSaveEdit() {
  if (!editFormRef.value) return
  
  try {
    await editFormRef.value.validate()
    
    // 验证选择题选项
    if (editingQuestion.value.question_type === 'choice') {
      const availableOptions = getAvailableOptions()
      if (availableOptions.length < 2) {
        ElMessage.warning('选择题至少需要2个选项')
        return
      }
      
      if (!availableOptions.includes(editingQuestion.value.correct_answer)) {
        ElMessage.warning('正确答案必须是已填写的选项之一')
        return
      }
    }
    
    // 重新验证这道题目
    const validatedQuestion = await validateQuestion(editingQuestion.value)
    
    if (validatedQuestion.valid) {
      // 添加到成功列表
      if (!importResult.value.questions) {
        importResult.value.questions = []
      }
      importResult.value.questions.push(validatedQuestion.question)
      
      // 从失败列表中移除
      const failedItem = failedQuestions.value[editingQuestionIndex.value]
      importResult.value.errors = importResult.value.errors.filter(
        error => error.row !== failedItem.row
      )
      
      // 更新统计
      importResult.value.success++
      importResult.value.failed--
      
      ElMessage.success('题目修正成功')
      handleCloseEdit()
    } else {
      ElMessage.error('题目验证失败：' + validatedQuestion.errors.join(', '))
    }
  } catch (error) {
    console.error('保存失败:', error)
  }
}

// 验证单个题目
async function validateQuestion(question) {
  // 前端验证
  const errors = []
  
  if (!question.content || question.content.trim() === '') {
    errors.push('题目内容不能为空')
  }
  
  if (!question.correct_answer || question.correct_answer.trim() === '') {
    errors.push('正确答案不能为空')
  }
  
  if (question.question_type === 'choice') {
    const availableOptions = Object.keys(question.options).filter(key => 
      question.options[key] && question.options[key].trim() !== ''
    )
    
    if (availableOptions.length < 2) {
      errors.push('选择题至少需要2个选项')
    }
    
    if (!availableOptions.includes(question.correct_answer)) {
      errors.push('正确答案必须是已填写的选项之一')
    }
  }
  
  if (!question.score || question.score < 1 || question.score > 100) {
    errors.push('分值必须在1-100之间')
  }
  
  if (errors.length > 0) {
    return { valid: false, errors }
  }
  
  // 清理选择题选项（移除空选项）
  if (question.question_type === 'choice') {
    const cleanedOptions = {}
    Object.keys(question.options).forEach(key => {
      if (question.options[key] && question.options[key].trim() !== '') {
        cleanedOptions[key] = question.options[key]
      }
    })
    question.options = cleanedOptions
  } else {
    question.options = null
  }
  
  return { valid: true, question }
}

// 关闭编辑对话框
function handleCloseEdit() {
  editDialogVisible.value = false
  editingQuestion.value = null
  editingQuestionIndex.value = -1
}

// 工具函数
function formatFileSize(bytes) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

function getQuestionTypeLabel(type) {
  const labels = {
    choice: '选择题',
    fill_blank: '填空题',
    short_answer: '简答题'
  }
  return labels[type] || type
}

function getTypeTagType(type) {
  const types = {
    choice: 'primary',
    fill_blank: 'warning',
    short_answer: 'success'
  }
  return types[type] || 'info'
}
</script>

<style scoped>
.question-importer {
  width: 100%;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
}

/* 模板部分 */
.template-section {
  margin-bottom: 20px;
}

.template-section .el-alert {
  margin-bottom: 15px;
}

.template-section .el-alert p {
  margin: 5px 0;
  line-height: 1.6;
}

.download-btn {
  width: 100%;
}

/* 上传区域 */
.upload-area {
  margin: 20px 0;
}

.upload-area :deep(.el-upload-dragger) {
  padding: 40px 20px;
  border: 2px dashed #d9d9d9;
  border-radius: 8px;
  background: #fafafa;
  transition: all 0.3s;
}

.upload-area :deep(.el-upload-dragger:hover) {
  border-color: #409eff;
  background: #f5f7fa;
}

.upload-icon {
  font-size: 67px;
  color: #c0c4cc;
  margin-bottom: 16px;
}

.upload-text {
  color: #606266;
}

.upload-title {
  font-size: 16px;
  margin-bottom: 8px;
}

.upload-title em {
  color: #409eff;
  font-style: normal;
}

.upload-hint {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

/* 已选文件 */
.selected-file {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-top: 15px;
}

.selected-file .el-icon {
  font-size: 24px;
  color: #409eff;
}

.file-name {
  flex: 1;
  font-weight: 500;
  color: #303133;
}

.file-size {
  color: #909399;
  font-size: 13px;
}

/* 上传按钮 */
.upload-actions {
  margin-top: 20px;
  text-align: center;
}

/* 结果部分 */
.result-section {
  margin-top: 20px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
}

.success-icon {
  color: #67c23a;
  font-size: 20px;
}

.warning-icon {
  color: #e6a23c;
  font-size: 20px;
}

.error-icon {
  color: #f56c6c;
  font-size: 18px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

/* 统计信息 */
.result-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin: 20px 0;
}

.result-stats :deep(.el-statistic) {
  text-align: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}

/* 题目列表部分 */
.success-section,
.failed-section {
  margin-top: 20px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 2px solid #e4e7ed;
}

.section-title .el-button {
  margin-left: auto;
}

.question-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.question-item {
  border-radius: 8px;
  padding: 15px;
  transition: all 0.3s;
}

.success-item {
  background: #f0f9ff;
  border: 1px solid #b3e19d;
}

.failed-item {
  background: #fef0f0;
  border: 1px solid #fbc4c4;
}

.question-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}

.check-icon {
  color: #67c23a;
  font-size: 18px;
}

.question-number {
  font-weight: 600;
  color: #303133;
}

.question-header .el-button {
  margin-left: auto;
}

.question-content {
  padding: 10px 0;
}

.question-text {
  font-size: 15px;
  color: #303133;
  line-height: 1.6;
  margin-bottom: 15px;
  font-weight: 500;
}

.question-options {
  margin-bottom: 15px;
}

.option-item {
  display: flex;
  align-items: flex-start;
  padding: 8px 12px;
  margin-bottom: 8px;
  background: #fff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
}

.option-item.correct {
  background: #f0f9ff;
  border-color: #b3e19d;
}

.option-label {
  font-weight: 600;
  color: #409eff;
  margin-right: 8px;
  min-width: 24px;
}

.option-text {
  flex: 1;
  color: #606266;
  line-height: 1.5;
}

.question-answer {
  padding: 10px 12px;
  background: rgba(103, 194, 58, 0.1);
  border-radius: 6px;
}

.answer-label {
  font-weight: 600;
  color: #303133;
  margin-right: 8px;
}

.answer-text {
  color: #67c23a;
  font-weight: 500;
}

/* 错误列表 */
.error-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.error-list .el-alert {
  margin: 0;
}

/* 响应式 */
@media (max-width: 768px) {
  .result-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .header-actions {
    width: 100%;
  }

  .header-actions .el-button {
    flex: 1;
  }

  .result-stats {
    grid-template-columns: 1fr;
  }

  .question-header {
    flex-wrap: wrap;
  }

  .question-header .el-button {
    width: 100%;
    margin-left: 0;
    margin-top: 10px;
  }
}
</style>
