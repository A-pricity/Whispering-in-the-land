<template>
  <div class="quiz-editor">
    <!-- 题目列表头部 -->
    <div class="editor-header">
      <div class="header-left">
        <h3>题目列表</h3>
        <span class="question-count">共 {{ questions.length }} 题</span>
      </div>
      <div class="header-right">
        <div class="total-score">
          <span class="label">总分：</span>
          <span class="value">{{ totalScore }}</span>
        </div>
        <el-button type="primary" size="small" @click="handleAddQuestion">
          <el-icon><Plus /></el-icon>
          添加题目
        </el-button>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-if="questions.length === 0" class="empty-state">
      <el-empty description="暂无题目">
        <el-button type="primary" @click="handleAddQuestion">
          <el-icon><Plus /></el-icon>
          添加第一道题目
        </el-button>
      </el-empty>
    </div>

    <!-- 题目列表 - 支持拖拽排序 -->
    <draggable
      v-else
      v-model="localQuestions"
      item-key="id"
      handle=".drag-handle"
      @end="handleDragEnd"
      class="questions-list"
    >
      <template #item="{ element: question, index }">
        <div class="question-item" :class="{ 'editing': editingQuestionId === question.id }">
          <!-- 题目显示模式 -->
          <div v-if="editingQuestionId !== question.id" class="question-display">
            <div class="question-header">
              <div class="header-left">
                <el-icon class="drag-handle"><Rank /></el-icon>
                <span class="question-number">{{ index + 1 }}</span>
                <el-tag :type="getQuestionTypeColor(question.question_type)" size="small">
                  {{ getQuestionTypeLabel(question.question_type) }}
                </el-tag>
                <el-tag v-if="question.difficulty" :type="getDifficultyColor(question.difficulty)" size="small" effect="plain">
                  {{ getDifficultyLabel(question.difficulty) }}
                </el-tag>
              </div>
              <div class="header-right">
                <span class="score-display">{{ question.score }} 分</span>
                <el-button type="primary" text size="small" @click="handleEditQuestion(question)">
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-button>
                <el-button type="danger" text size="small" @click="handleDeleteQuestion(index)">
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>
            
            <div class="question-content">
              <div class="content-text">
                {{ question.question_text || question.content || question.question || '(题目内容缺失)' }}
              </div>
              
              <!-- 选择题选项预览 -->
              <div v-if="question.question_type === 'choice' && question.options" class="options-preview">
                <div v-for="(option, optKey) in question.options" :key="optKey" class="option-item">
                  <span class="option-label">{{ optKey }}.</span>
                  <span class="option-text">{{ option }}</span>
                </div>
              </div>
              
              <!-- 答案预览 -->
              <div class="answer-preview">
                <span class="answer-label">答案：</span>
                <span class="answer-text">{{ formatAnswer(question) }}</span>
              </div>
            </div>
          </div>

          <!-- 题目编辑模式 -->
          <div v-else class="question-edit">
            <el-form
              :model="editingQuestion"
              :rules="questionRules"
              ref="questionFormRef"
              label-width="80px"
              size="default"
            >
              <el-form-item label="题型" prop="question_type">
                <el-select v-model="editingQuestion.question_type" placeholder="选择题型" @change="handleQuestionTypeChange">
                  <el-option label="选择题" value="choice" />
                  <el-option label="填空题" value="fill_blank" />
                  <el-option label="简答题" value="short_answer" />
                </el-select>
              </el-form-item>

              <el-form-item label="题目内容" prop="content">
                <el-input
                  v-model="editingQuestion.content"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入题目内容"
                  maxlength="500"
                  show-word-limit
                />
              </el-form-item>

              <!-- 选择题选项 -->
              <el-form-item v-if="editingQuestion.question_type === 'choice'" label="选项" prop="options">
                <div class="options-editor">
                  <div v-for="(option, key) in editingQuestion.options" :key="key" class="option-input">
                    <span class="option-label">{{ key }}.</span>
                    <el-input
                      v-model="editingQuestion.options[key]"
                      placeholder="请输入选项内容"
                      maxlength="200"
                    />
                    <el-button
                      v-if="Object.keys(editingQuestion.options).length > 2"
                      type="danger"
                      text
                      @click="removeOption(key)"
                    >
                      <el-icon><Close /></el-icon>
                    </el-button>
                  </div>
                  <el-button
                    v-if="Object.keys(editingQuestion.options).length < 6"
                    type="primary"
                    text
                    size="small"
                    @click="addOption"
                  >
                    <el-icon><Plus /></el-icon>
                    添加选项
                  </el-button>
                </div>
              </el-form-item>

              <el-form-item label="正确答案" prop="correct_answer">
                <el-select
                  v-if="editingQuestion.question_type === 'choice'"
                  v-model="editingQuestion.correct_answer"
                  placeholder="选择正确答案"
                >
                  <el-option
                    v-for="(option, key) in editingQuestion.options"
                    :key="key"
                    :label="`${key}. ${option}`"
                    :value="key"
                  />
                </el-select>
                <el-input
                  v-else
                  v-model="editingQuestion.correct_answer"
                  type="textarea"
                  :rows="2"
                  placeholder="请输入正确答案"
                  maxlength="500"
                  show-word-limit
                />
              </el-form-item>

              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="分值" prop="score">
                    <el-input-number
                      v-model="editingQuestion.score"
                      :min="1"
                      :max="100"
                      :step="1"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="难度" prop="difficulty">
                    <el-select v-model="editingQuestion.difficulty" placeholder="选择难度">
                      <el-option label="简单" value="easy" />
                      <el-option label="中等" value="medium" />
                      <el-option label="困难" value="hard" />
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>

              <el-form-item label="解析" prop="explanation">
                <el-input
                  v-model="editingQuestion.explanation"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入答案解析（可选）"
                  maxlength="500"
                  show-word-limit
                />
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="handleSaveQuestion">
                  <el-icon><Check /></el-icon>
                  保存
                </el-button>
                <el-button @click="handleCancelEdit">
                  取消
                </el-button>
              </el-form-item>
            </el-form>
          </div>
        </div>
      </template>
    </draggable>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus,
  Edit,
  Delete,
  Rank,
  Check,
  Close
} from '@element-plus/icons-vue'
import draggable from 'vuedraggable'
import { QUESTION_TYPES, QUESTION_TYPE_LABELS } from '@/utils/constants'

// Props
const props = defineProps({
  questions: {
    type: Array,
    default: () => []
  }
})

// Emits
const emit = defineEmits(['update:questions', 'questionsChanged'])

// 本地题目列表
const localQuestions = ref([...props.questions])

// 编辑状态
const editingQuestionId = ref(null)
const editingQuestion = ref(null)
const questionFormRef = ref(null)

// 表单验证规则
const questionRules = {
  question_type: [
    { required: true, message: '请选择题型', trigger: 'change' }
  ],
  content: [
    { required: true, message: '请输入题目内容', trigger: 'blur' },
    { min: 2, max: 500, message: '题目内容长度应在2-500个字符之间', trigger: 'blur' }
  ],
  correct_answer: [
    { required: true, message: '请输入正确答案', trigger: 'blur' }
  ],
  score: [
    { required: true, message: '请输入分值', trigger: 'blur' },
    { type: 'number', min: 1, max: 100, message: '分值应在1-100之间', trigger: 'blur' }
  ]
}

// 计算总分
const totalScore = computed(() => {
  return localQuestions.value.reduce((sum, q) => sum + (q.score || 0), 0)
})

// 监听 props 变化
watch(() => props.questions, (newQuestions) => {
  // 只有当数据真正不同时才更新，避免循环
  if (JSON.stringify(newQuestions) !== JSON.stringify(localQuestions.value)) {
    localQuestions.value = [...newQuestions]
  }
}, { deep: true })

// 监听本地题目变化，通知父组件
watch(localQuestions, (newQuestions) => {
  // 只有当数据真正不同时才 emit，避免循环
  if (JSON.stringify(newQuestions) !== JSON.stringify(props.questions)) {
    emit('update:questions', newQuestions)
    emit('questionsChanged', newQuestions)
  }
}, { deep: true })

// 拖拽结束处理
function handleDragEnd() {
  // 更新题目顺序
  localQuestions.value.forEach((q, index) => {
    q.order = index
  })
  ElMessage.success('题目顺序已更新')
}

// 添加题目
function handleAddQuestion() {
  const newQuestion = {
    id: `temp_${Date.now()}`,
    question_type: 'choice',
    content: '',
    question_text: '',  // 同时添加 question_text 字段
    options: { A: '', B: '', C: '', D: '' },
    correct_answer: '',
    score: 10,
    difficulty: 'medium',
    explanation: '',
    order: localQuestions.value.length
  }
  
  localQuestions.value.push(newQuestion)
  
  // 自动进入编辑模式
  nextTick(() => {
    handleEditQuestion(newQuestion)
  })
}

// 编辑题目
function handleEditQuestion(question) {
  editingQuestionId.value = question.id
  editingQuestion.value = JSON.parse(JSON.stringify(question))
  
  // 字段映射：将 question_text 映射到 content
  if (editingQuestion.value.question_text && !editingQuestion.value.content) {
    editingQuestion.value.content = editingQuestion.value.question_text
  }
  
  // 确保有分值
  if (!editingQuestion.value.score) {
    editingQuestion.value.score = 10
  }
  
  // 确保选择题有选项对象
  if (editingQuestion.value.question_type === 'choice' && !editingQuestion.value.options) {
    editingQuestion.value.options = { A: '', B: '', C: '', D: '' }
  }
}

// 题型变化处理
function handleQuestionTypeChange(newType) {
  if (newType === 'choice') {
    // 切换到选择题，初始化选项
    editingQuestion.value.options = { A: '', B: '', C: '', D: '' }
    editingQuestion.value.correct_answer = ''
  } else {
    // 切换到其他题型，清除选项
    editingQuestion.value.options = null
    editingQuestion.value.correct_answer = ''
  }
}

// 添加选项
function addOption() {
  const keys = Object.keys(editingQuestion.value.options)
  const lastKey = keys[keys.length - 1]
  const nextKey = String.fromCharCode(lastKey.charCodeAt(0) + 1)
  editingQuestion.value.options[nextKey] = ''
}

// 删除选项
function removeOption(key) {
  delete editingQuestion.value.options[key]
  
  // 如果删除的是正确答案，清空正确答案
  if (editingQuestion.value.correct_answer === key) {
    editingQuestion.value.correct_answer = ''
  }
}

// 保存题目
async function handleSaveQuestion() {
  if (!questionFormRef.value) return

  try {
    await questionFormRef.value.validate()
  } catch {
    ElMessage.warning('请完善题目信息')
    return
  }

  // 验证选择题选项
  if (editingQuestion.value.question_type === 'choice') {
    const hasEmptyOption = Object.values(editingQuestion.value.options).some(opt => !opt.trim())
    if (hasEmptyOption) {
      ElMessage.warning('请填写所有选项内容')
      return
    }
    
    if (!editingQuestion.value.correct_answer) {
      ElMessage.warning('请选择正确答案')
      return
    }
  }

  // 字段映射：将 content 映射回 question_text
  const updatedQuestion = { ...editingQuestion.value }
  if (updatedQuestion.content) {
    updatedQuestion.question_text = updatedQuestion.content
  }
  
  // 更新题目
  const index = localQuestions.value.findIndex(q => q.id === editingQuestionId.value)
  if (index !== -1) {
    localQuestions.value[index] = updatedQuestion
  }

  // 退出编辑模式
  editingQuestionId.value = null
  editingQuestion.value = null
  
  ElMessage.success('题目保存成功')
}

// 取消编辑
function handleCancelEdit() {
  // 如果是新添加的题目且未保存，则删除
  if (editingQuestion.value.id.toString().startsWith('temp_')) {
    const index = localQuestions.value.findIndex(q => q.id === editingQuestionId.value)
    if (index !== -1) {
      const originalQuestion = props.questions.find(q => q.id === editingQuestionId.value)
      if (!originalQuestion) {
        localQuestions.value.splice(index, 1)
      }
    }
  }
  
  editingQuestionId.value = null
  editingQuestion.value = null
}

// 删除题目
async function handleDeleteQuestion(index) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这道题目吗？',
      '确认删除',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消'
      }
    )
    
    localQuestions.value.splice(index, 1)
    ElMessage.success('题目已删除')
  } catch {
    // 用户取消删除
  }
}

// 获取题型标签
function getQuestionTypeLabel(type) {
  return QUESTION_TYPE_LABELS[type] || type
}

// 获取题型颜色
function getQuestionTypeColor(type) {
  const colorMap = {
    [QUESTION_TYPES.CHOICE]: 'primary',
    [QUESTION_TYPES.FILL_BLANK]: 'warning',
    [QUESTION_TYPES.SHORT_ANSWER]: 'success'
  }
  return colorMap[type] || 'info'
}

// 获取难度标签
function getDifficultyLabel(difficulty) {
  const labels = {
    easy: '简单',
    medium: '中等',
    hard: '困难'
  }
  return labels[difficulty] || difficulty
}

// 获取难度颜色
function getDifficultyColor(difficulty) {
  const colorMap = {
    easy: 'success',
    medium: 'warning',
    hard: 'danger'
  }
  return colorMap[difficulty] || 'info'
}

// 格式化答案显示
function formatAnswer(question) {
  if (question.question_type === 'choice' && question.options) {
    const answerKey = question.correct_answer
    const answerText = question.options[answerKey]
    return `${answerKey}. ${answerText}`
  }
  return question.correct_answer
}

// 暴露方法给父组件
defineExpose({
  validate: () => {
    // 验证所有题目是否完整
    if (localQuestions.value.length === 0) {
      ElMessage.warning('请至少添加一道题目')
      return false
    }
    
    const hasInvalidQuestion = localQuestions.value.some(q => {
      return !q.content || !q.correct_answer || !q.score
    })
    
    if (hasInvalidQuestion) {
      ElMessage.warning('存在未完善的题目，请检查')
      return false
    }
    
    return true
  },
  getQuestions: () => localQuestions.value
})
</script>

<style scoped>
.quiz-editor {
  width: 100%;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 15px 20px;
  background: #f8f9fa;
  border-radius: 8px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.header-left h3 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.question-count {
  font-size: 14px;
  color: #666;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.total-score {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 16px;
}

.total-score .label {
  color: #666;
}

.total-score .value {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
}

.empty-state {
  padding: 60px 0;
  text-align: center;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.question-item {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  background: #fff;
  transition: all 0.3s;
}

.question-item:hover {
  border-color: #c0c4cc;
}

.question-item.editing {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.15);
}

.question-display {
  padding: 20px;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.question-header .header-left,
.question-header .header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.drag-handle {
  cursor: move;
  font-size: 18px;
  color: #909399;
}

.drag-handle:hover {
  color: #409eff;
}

.question-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  background: #409eff;
  color: white;
  border-radius: 50%;
  font-size: 14px;
  font-weight: 600;
}

.score-display {
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
}

.question-content {
  padding-left: 38px;
}

.content-text {
  font-size: 15px;
  color: #333;
  line-height: 1.6;
  margin-bottom: 15px;
  font-weight: 500;
}

.options-preview {
  margin-bottom: 15px;
}

.option-item {
  display: flex;
  gap: 8px;
  padding: 8px 0;
  font-size: 14px;
  color: #666;
}

.option-label {
  font-weight: 600;
  color: #333;
  min-width: 20px;
}

.answer-preview {
  padding: 10px 15px;
  background: #f0f9ff;
  border-left: 3px solid #409eff;
  border-radius: 4px;
  font-size: 14px;
}

.answer-label {
  font-weight: 600;
  color: #333;
  margin-right: 8px;
}

.answer-text {
  color: #409eff;
  font-weight: 500;
}

.question-edit {
  padding: 20px;
}

.options-editor {
  width: 100%;
}

.option-input {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.option-input .option-label {
  font-weight: 600;
  color: #333;
  min-width: 25px;
}

.option-input .el-input {
  flex: 1;
}

@media (max-width: 768px) {
  .editor-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .header-right {
    width: 100%;
    justify-content: space-between;
  }

  .question-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .question-header .header-right {
    width: 100%;
    justify-content: flex-start;
  }

  .question-content {
    padding-left: 0;
  }
}
</style>
