<template>
  <div class="question-generator">
    <!-- 生成配置 -->
    <div v-if="!generating && !generatedQuestions.length" class="config-section">
      <el-card shadow="never">
        <template #header>
          <div class="card-header">
            <el-icon><MagicStick /></el-icon>
            <span>AI 生成配置</span>
          </div>
        </template>

        <el-form :model="config" label-width="120px" label-position="left">
          <!-- 题型数量配置 -->
          <el-divider content-position="left">题型数量</el-divider>
          
          <el-form-item label="选择题">
            <el-input-number
              v-model="config.choiceCount"
              :min="0"
              :max="20"
              :step="1"
            />
            <span class="form-tip">道</span>
          </el-form-item>

          <el-form-item label="填空题">
            <el-input-number
              v-model="config.fillBlankCount"
              :min="0"
              :max="20"
              :step="1"
            />
            <span class="form-tip">道</span>
          </el-form-item>

          <el-form-item label="简答题">
            <el-input-number
              v-model="config.shortAnswerCount"
              :min="0"
              :max="20"
              :step="1"
            />
            <span class="form-tip">道</span>
          </el-form-item>

          <!-- 难度选择 -->
          <el-divider content-position="left">难度设置</el-divider>
          
          <el-form-item label="题目难度">
            <el-radio-group v-model="config.difficulty">
              <el-radio-button value="easy">简单</el-radio-button>
              <el-radio-button value="medium">中等</el-radio-button>
              <el-radio-button value="hard">困难</el-radio-button>
            </el-radio-group>
          </el-form-item>

          <!-- 自定义要求 -->
          <el-divider content-position="left">自定义要求</el-divider>
          
          <el-form-item label="生成要求">
            <el-input
              v-model="config.customRequirements"
              type="textarea"
              :rows="4"
              placeholder="请输入对题目生成的特殊要求，例如：侧重考查诗歌意境、包含诗句默写等"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>

          <!-- 生成按钮 -->
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :disabled="!canGenerate"
              @click="handleGenerate"
            >
              <el-icon><MagicStick /></el-icon>
              开始生成
            </el-button>
            <span v-if="!canGenerate" class="error-tip">
              请至少选择一种题型
            </span>
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <!-- 生成进度 -->
    <div v-if="generating" class="progress-section">
      <el-card shadow="never">
        <div class="progress-content">
          <el-icon class="generating-icon"><Loading /></el-icon>
          <h3>正在生成题目...</h3>
          <p class="progress-status">{{ progressStatus }}</p>
          
          <el-progress
            :percentage="progressPercentage"
            :status="progressPercentage === 100 ? 'success' : undefined"
            :stroke-width="12"
          />

          <div class="progress-details">
            <span>已生成：{{ completedCount }} / {{ totalCount }} 首诗词</span>
          </div>

          <el-button
            type="danger"
            plain
            size="small"
            @click="handleCancelGeneration"
          >
            取消生成
          </el-button>
        </div>
      </el-card>
    </div>

    <!-- 生成结果预览 -->
    <div v-if="!generating && generatedQuestions.length > 0" class="result-section">
      <el-card shadow="never">
        <template #header>
          <div class="result-header">
            <div class="header-left">
              <el-icon><SuccessFilled /></el-icon>
              <span>生成完成</span>
              <el-tag type="success">共 {{ generatedQuestions.length }} 道题目</el-tag>
            </div>
            <div class="header-actions">
              <el-button size="small" @click="handleRegenerate">
                <el-icon><Refresh /></el-icon>
                重新生成
              </el-button>
              <el-button type="primary" size="small" @click="handleConfirmQuestions">
                <el-icon><Check /></el-icon>
                确认使用
              </el-button>
            </div>
          </div>
        </template>

        <!-- 题目列表 -->
        <div class="question-list">
          <div
            v-for="(question, index) in generatedQuestions"
            :key="question.tempId || index"
            class="question-item"
          >
            <div class="question-header">
              <span class="question-number">第 {{ index + 1 }} 题</span>
              <el-tag :type="getTypeTagType(question.question_type)" size="small">
                {{ getQuestionTypeLabel(question.question_type) }}
              </el-tag>
              <el-tag :type="getDifficultyTagType(question.difficulty)" size="small" effect="plain">
                {{ getDifficultyLabel(question.difficulty) }}
              </el-tag>
              <span class="question-score">{{ question.score || 10 }} 分</span>
              <div class="question-actions">
                <el-button
                  type="primary"
                  text
                  size="small"
                  @click="handleEditQuestion(index)"
                >
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-button>
                <el-button
                  type="warning"
                  text
                  size="small"
                  @click="handleRegenerateOne(index)"
                >
                  <el-icon><Refresh /></el-icon>
                  重新生成
                </el-button>
                <el-button
                  type="danger"
                  text
                  size="small"
                  @click="handleDeleteQuestion(index)"
                >
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>

            <div class="question-content">
              <div class="question-text">{{ question.question_text || question.content || question.question }}</div>
              
              <!-- 选择题选项 -->
              <div v-if="question.question_type === 'choice' && question.options" class="question-options">
                <div
                  v-for="(option, optIndex) in (Array.isArray(question.options) ? question.options : Object.values(question.options))"
                  :key="optIndex"
                  class="option-item"
                  :class="{ 'correct': isCorrectOption(question, optIndex) }"
                >
                  <span class="option-label">{{ String.fromCharCode(65 + optIndex) }}.</span>
                  <span class="option-text">{{ option }}</span>
                </div>
              </div>

              <!-- 答案 -->
              <div class="question-answer">
                <span class="answer-label">答案：</span>
                <span class="answer-text">{{ formatAnswer(question) }}</span>
              </div>

              <!-- 解析 -->
              <div v-if="question.explanation" class="question-explanation">
                <span class="explanation-label">解析：</span>
                <span class="explanation-text">{{ question.explanation }}</span>
              </div>
            </div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 编辑题目对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑题目"
      width="700px"
      :before-close="handleCloseEdit"
    >
      <el-form
        v-if="editingQuestion"
        :model="editingQuestion"
        label-width="100px"
        label-position="top"
      >
        <el-form-item label="题型">
          <el-select v-model="editingQuestion.question_type" disabled>
            <el-option value="choice" label="选择题" />
            <el-option value="fill_blank" label="填空题" />
            <el-option value="short_answer" label="简答题" />
          </el-select>
        </el-form-item>

        <el-form-item label="题目内容" required>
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
            v-for="(option, index) in editingQuestionOptions"
            :key="index"
            :label="`选项 ${String.fromCharCode(65 + index)}`"
            required
          >
            <el-input
              v-model="editingQuestionOptions[index]"
              placeholder="请输入选项内容"
            />
          </el-form-item>
        </div>

        <el-form-item label="正确答案" required>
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
              v-for="(option, index) in editingQuestionOptions"
              :key="index"
              :label="`${String.fromCharCode(65 + index)}. ${option}`"
              :value="String.fromCharCode(65 + index)"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="分值">
          <el-input-number
            v-model="editingQuestion.score"
            :min="1"
            :max="100"
          />
        </el-form-item>

        <el-form-item label="难度">
          <el-radio-group v-model="editingQuestion.difficulty">
            <el-radio-button value="easy">简单</el-radio-button>
            <el-radio-button value="medium">中等</el-radio-button>
            <el-radio-button value="hard">困难</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="答案解析">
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
        <el-button type="primary" @click="handleSaveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  MagicStick,
  Loading,
  SuccessFilled,
  Refresh,
  Check,
  Edit,
  Delete
} from '@element-plus/icons-vue'
import api from '@/utils/api'
import { wsClient } from '@/utils/websocket'
import { useAuthStore } from '@/stores/auth'

const props = defineProps({
  poetries: {
    type: Array,
    required: true,
    default: () => []
  }
})

const emit = defineEmits(['questions-generated', 'update:questions'])

const authStore = useAuthStore()

// 生成配置
const config = ref({
  choiceCount: 5,
  fillBlankCount: 3,
  shortAnswerCount: 2,
  difficulty: 'medium',
  customRequirements: ''
})

// 生成状态
const generating = ref(false)
const taskId = ref(null)
const progressStatus = ref('准备生成...')
const completedCount = ref(0)
const totalCount = ref(0)

// 生成结果
const generatedQuestions = ref([])

// 编辑状态
const editDialogVisible = ref(false)
const editingQuestion = ref(null)
const editingQuestionIndex = ref(-1)
const editingQuestionOptions = ref([])

// 计算属性
const canGenerate = computed(() => {
  return config.value.choiceCount > 0 ||
         config.value.fillBlankCount > 0 ||
         config.value.shortAnswerCount > 0
})

const progressPercentage = computed(() => {
  if (totalCount.value === 0) return 0
  return Math.round((completedCount.value / totalCount.value) * 100)
})

// 监听诗词变化
watch(() => props.poetries, (newPoetries) => {
  if (newPoetries && newPoetries.length > 0) {
    totalCount.value = newPoetries.length
  }
}, { immediate: true })

// 开始生成
async function handleGenerate() {
  if (!canGenerate.value) {
    ElMessage.warning('请至少选择一种题型')
    return
  }

  if (!props.poetries || props.poetries.length === 0) {
    ElMessage.warning('请先选择诗词')
    return
  }

  // 确保 WebSocket 连接
  if (!wsClient.isConnected.value) {
    console.log('WebSocket未连接，正在重新连接...')
    wsClient.connect(authStore.user.id, authStore.token)
    // 等待连接建立
    await new Promise(resolve => setTimeout(resolve, 1000))
  }

  if (!wsClient.isConnected.value) {
    ElMessage.error('WebSocket连接失败，请刷新页面后重试')
    return
  }

  generating.value = true
  completedCount.value = 0
  progressStatus.value = '正在提交生成任务...'

  try {
    const response = await api.post('/exercises/generate-batch', {
      poetry_ids: props.poetries.map(p => p.id),
      question_config: {
        choice_count: config.value.choiceCount,
        fill_blank_count: config.value.fillBlankCount,
        short_answer_count: config.value.shortAnswerCount,
        difficulty: config.value.difficulty,
        custom_requirements: config.value.customRequirements || undefined
      }
    })

    taskId.value = response.data.task_id
    progressStatus.value = '任务已提交，正在生成题目...'
    console.log('任务已提交，task_id:', taskId.value)

    // 监听 WebSocket 消息
    setupWebSocketListeners()
  } catch (error) {
    generating.value = false
    ElMessage.error('生成任务提交失败')
  }
}

// 设置 WebSocket 监听器
function setupWebSocketListeners() {
  // 监听任务进度更新
  wsClient.on('task_progress', handleTaskProgress)
  
  // 监听任务完成
  wsClient.on('task_completed', handleTaskCompleted)
  
  // 监听任务失败
  wsClient.on('task_failed', handleTaskFailed)
}

// 清理 WebSocket 监听器
function cleanupWebSocketListeners() {
  wsClient.off('task_progress', handleTaskProgress)
  wsClient.off('task_completed', handleTaskCompleted)
  wsClient.off('task_failed', handleTaskFailed)
}

// 处理任务进度
function handleTaskProgress(data) {
  console.log('Received task_progress:', data)
  console.log('Current taskId:', taskId.value)
  
  if (data.task_id === taskId.value || data.ai_task_id === taskId.value) {
    completedCount.value = data.completed || data.completed_count || 0
    totalCount.value = data.poetry_count || totalCount.value
    progressStatus.value = data.message || '正在生成题目...'
  }
}

// 处理任务完成
function handleTaskCompleted(data) {
  console.log('Received task_completed:', data)
  console.log('Current taskId:', taskId.value)
  
  if (data.task_id === taskId.value || data.ai_task_id === taskId.value) {
    generating.value = false
    
    if (data.result && data.result.exercises) {
      // 为每个题目添加临时ID
      generatedQuestions.value = data.result.exercises.map((q, index) => ({
        ...q,
        tempId: `temp_${Date.now()}_${index}`,
        score: q.score || 10
      }))
      
      ElMessage.success(`成功生成 ${generatedQuestions.value.length} 道题目`)
      emit('questions-generated', generatedQuestions.value)
    } else {
      console.warn('Task completed but no exercises in result:', data)
      ElMessage.warning('生成完成，但未返回题目')
    }
  } else {
    console.warn('Task ID mismatch:', {
      received_task_id: data.task_id,
      received_ai_task_id: data.ai_task_id,
      expected_task_id: taskId.value
    })
  }
}

// 处理任务失败
function handleTaskFailed(data) {
  console.log('Received task_failed:', data)
  console.log('Current taskId:', taskId.value)
  
  if (data.task_id === taskId.value || data.ai_task_id === taskId.value) {
    generating.value = false
    progressStatus.value = '生成失败'
    ElMessage.error(data.error || data.message || '题目生成失败')
  }
}

// 取消生成
async function handleCancelGeneration() {
  try {
    await ElMessageBox.confirm('确定要取消生成吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    generating.value = false
    taskId.value = null
    progressStatus.value = '已取消'
    ElMessage.info('已取消生成')
  } catch {
    // 用户取消
  }
}

// 重新生成全部
function handleRegenerate() {
  generatedQuestions.value = []
  handleGenerate()
}

// 确认使用题目
function handleConfirmQuestions() {
  if (generatedQuestions.value.length === 0) {
    ElMessage.warning('没有可用的题目')
    return
  }
  
  emit('update:questions', generatedQuestions.value)
  ElMessage.success('题目已添加')
}

// 编辑题目
function handleEditQuestion(index) {
  editingQuestionIndex.value = index
  editingQuestion.value = { ...generatedQuestions.value[index] }
  
  // 处理选择题选项
  if (editingQuestion.value.question_type === 'choice') {
    if (Array.isArray(editingQuestion.value.options)) {
      editingQuestionOptions.value = [...editingQuestion.value.options]
    } else if (typeof editingQuestion.value.options === 'object') {
      editingQuestionOptions.value = Object.values(editingQuestion.value.options)
    } else {
      editingQuestionOptions.value = ['', '', '', '']
    }
  }
  
  editDialogVisible.value = true
}

// 保存编辑
function handleSaveEdit() {
  if (!editingQuestion.value.content) {
    ElMessage.warning('请输入题目内容')
    return
  }
  
  if (!editingQuestion.value.correct_answer) {
    ElMessage.warning('请输入正确答案')
    return
  }
  
  // 更新选择题选项
  if (editingQuestion.value.question_type === 'choice') {
    editingQuestion.value.options = editingQuestionOptions.value
  }
  
  generatedQuestions.value[editingQuestionIndex.value] = editingQuestion.value
  handleCloseEdit()
  ElMessage.success('保存成功')
}

// 关闭编辑对话框
function handleCloseEdit() {
  editDialogVisible.value = false
  editingQuestion.value = null
  editingQuestionIndex.value = -1
  editingQuestionOptions.value = []
}

// 重新生成单个题目
async function handleRegenerateOne(index) {
  try {
    await ElMessageBox.confirm('确定要重新生成这道题目吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const question = generatedQuestions.value[index]
    
    // 调用单个题目生成API（如果存在）
    // 这里暂时使用批量生成API，只生成一道题
    const response = await api.post('/exercises/generate-batch', {
      poetry_ids: [question.poetry_id],
      question_config: {
        choice_count: question.question_type === 'choice' ? 1 : 0,
        fill_blank_count: question.question_type === 'fill_blank' ? 1 : 0,
        short_answer_count: question.question_type === 'short_answer' ? 1 : 0,
        difficulty: question.difficulty,
        custom_requirements: config.value.customRequirements || undefined
      }
    })
    
    ElMessage.info('正在重新生成，请稍候...')
    
    // 监听这个特定任务的完成
    const regenerateTaskId = response.data.task_id
    
    const handleRegenerateComplete = (data) => {
      if (data.task_id === regenerateTaskId) {
        if (data.result && data.result.exercises && data.result.exercises.length > 0) {
          const newQuestion = {
            ...data.result.exercises[0],
            tempId: `temp_${Date.now()}_${index}`,
            score: data.result.exercises[0].score || 10
          }
          generatedQuestions.value[index] = newQuestion
          ElMessage.success('重新生成成功')
        }
        wsClient.off('task_completed', handleRegenerateComplete)
      }
    }
    
    wsClient.on('task_completed', handleRegenerateComplete)
  } catch {
    // 用户取消
  }
}

// 删除题目
async function handleDeleteQuestion(index) {
  try {
    await ElMessageBox.confirm('确定要删除这道题目吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    generatedQuestions.value.splice(index, 1)
    ElMessage.success('删除成功')
  } catch {
    // 用户取消
  }
}

// 工具函数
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

function getDifficultyLabel(difficulty) {
  const labels = {
    easy: '简单',
    medium: '中等',
    hard: '困难'
  }
  return labels[difficulty] || difficulty
}

function getDifficultyTagType(difficulty) {
  const types = {
    easy: 'success',
    medium: 'warning',
    hard: 'danger'
  }
  return types[difficulty] || 'info'
}

function isCorrectOption(question, optIndex) {
  if (question.question_type !== 'choice') return false
  
  const answer = question.correct_answer
  if (typeof answer === 'string') {
    // 答案是字母形式 (A, B, C, D)
    return answer.toUpperCase() === String.fromCharCode(65 + optIndex)
  } else if (typeof answer === 'number') {
    // 答案是索引形式
    return answer === optIndex
  }
  
  return false
}

function formatAnswer(question) {
  if (question.question_type === 'choice') {
    const answer = question.correct_answer
    if (typeof answer === 'string') {
      return answer.toUpperCase()
    } else if (typeof answer === 'number') {
      return String.fromCharCode(65 + answer)
    }
  }
  return question.correct_answer || question.answer || ''
}

// 生命周期
onMounted(() => {
  // 确保 WebSocket 已连接
  if (!wsClient.isConnected.value && authStore.user) {
    wsClient.connect(authStore.user.id, authStore.token)
  }
  
  setupWebSocketListeners()
})

onBeforeUnmount(() => {
  cleanupWebSocketListeners()
})
</script>

<style scoped>
.question-generator {
  width: 100%;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
}

.form-tip {
  margin-left: 10px;
  color: #666;
}

.error-tip {
  margin-left: 15px;
  color: #f56c6c;
  font-size: 13px;
}

/* 进度部分 */
.progress-section {
  margin-top: 20px;
}

.progress-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
}

.generating-icon {
  font-size: 48px;
  color: #409eff;
  animation: rotate 2s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.progress-content h3 {
  margin: 20px 0 10px;
  font-size: 18px;
  color: #303133;
}

.progress-status {
  color: #606266;
  margin-bottom: 20px;
}

.progress-content .el-progress {
  width: 100%;
  max-width: 500px;
  margin-bottom: 20px;
}

.progress-details {
  color: #909399;
  font-size: 14px;
  margin-bottom: 20px;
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

.header-actions {
  display: flex;
  gap: 10px;
}

.question-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.question-item {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
  background: #fafafa;
  transition: all 0.3s;
}

.question-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

.question-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e4e7ed;
}

.question-number {
  font-weight: 600;
  color: #303133;
}

.question-score {
  color: #409eff;
  font-weight: 500;
}

.question-actions {
  margin-left: auto;
  display: flex;
  gap: 5px;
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
  background: #f0f9ff;
  border-radius: 6px;
  margin-bottom: 10px;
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

.question-explanation {
  padding: 10px 12px;
  background: #fffbf0;
  border-radius: 6px;
}

.explanation-label {
  font-weight: 600;
  color: #303133;
  margin-right: 8px;
}

.explanation-text {
  color: #606266;
  line-height: 1.6;
}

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

  .question-header {
    flex-wrap: wrap;
  }

  .question-actions {
    width: 100%;
    margin-left: 0;
    margin-top: 10px;
    justify-content: flex-end;
  }
}
</style>
