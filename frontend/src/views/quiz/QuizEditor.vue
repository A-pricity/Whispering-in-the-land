<template>
  <div class="quiz-editor-container">
    <div class="page-header">
      <div>
        <h1>{{ isEditing ? '编辑测验' : '查看测验' }}</h1>
        <p class="subtitle">{{ quiz?.title || '加载中...' }}</p>
      </div>
      <div class="header-actions">
        <el-button @click="handleBack">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <el-button
          v-if="quiz?.status === 'draft'"
          type="success"
          @click="handlePublish"
          :loading="publishing"
        >
          <el-icon><Check /></el-icon>
          发布测验
        </el-button>
        <el-button
          v-if="quiz?.status === 'published'"
          type="warning"
          @click="handleUnpublish"
          :loading="publishing"
        >
          <el-icon><Close /></el-icon>
          取消发布
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="editor-content">
      <el-row :gutter="20">
        <!-- 左侧：测验信息编辑 -->
        <el-col :span="16">
          <el-card class="quiz-info-card">
            <template #header>
              <div class="card-header">
                <span>测验信息</span>
                <el-tag :type="getStatusTagType(quiz?.status)">
                  {{ getStatusLabel(quiz?.status) }}
                </el-tag>
              </div>
            </template>

            <el-form
              ref="quizFormRef"
              :model="quizForm"
              :rules="quizRules"
              label-width="100px"
              :disabled="!isEditing"
            >
              <el-form-item label="测验标题" prop="title">
                <el-input
                  v-model="quizForm.title"
                  placeholder="请输入测验标题"
                  maxlength="100"
                  show-word-limit
                />
              </el-form-item>

              <el-form-item label="测验描述" prop="description">
                <el-input
                  v-model="quizForm.description"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入测验描述（可选）"
                  maxlength="500"
                  show-word-limit
                />
              </el-form-item>

              <el-form-item label="关联诗词">
                <div class="poetry-info">
                  <span class="poetry-title">{{ quiz?.poetry_title }}</span>
                  <span class="poetry-author">{{ quiz?.poetry_author }}</span>
                </div>
              </el-form-item>

              <el-form-item label="测验时长" prop="time_limit">
                <el-input-number
                  v-model="quizForm.time_limit"
                  :min="0"
                  :max="120"
                  :step="5"
                />
                <span class="hint-text">分钟（0表示不限时）</span>
              </el-form-item>

              <el-form-item v-if="isEditing">
                <el-button type="primary" @click="handleSave" :loading="saving">
                  保存更改
                </el-button>
                <el-button @click="handleCancel">
                  取消
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 练习题列表 -->
          <el-card class="exercises-card">
            <template #header>
              <div class="card-header">
                <span>练习题列表 ({{ exercises.length }})</span>
                <div v-if="isEditing" class="header-actions">
                  <el-button
                    type="primary"
                    size="small"
                    @click="handleAddExercises"
                  >
                    <el-icon><Plus /></el-icon>
                    添加练习题
                  </el-button>
                </div>
              </div>
            </template>

            <div v-if="exercises.length === 0" class="empty-exercises">
              <el-empty description="暂无练习题">
                <el-button v-if="isEditing" type="primary" @click="handleAddExercises">
                  添加练习题
                </el-button>
              </el-empty>
            </div>

            <div v-else class="exercises-list">
              <draggable
                v-model="exercises"
                :disabled="!isEditing"
                item-key="id"
                @end="handleDragEnd"
              >
                <template #item="{ element: exercise, index }">
                  <div class="exercise-item" :class="{ 'draggable': isEditing }">
                    <div class="exercise-header">
                      <div class="exercise-number">{{ index + 1 }}</div>
                      <el-tag :type="getTypeTagType(exercise.question_type)" size="small">
                        {{ getExerciseTypeLabel(exercise.question_type) }}
                      </el-tag>
                      <el-tag :type="getDifficultyTagType(exercise.difficulty)" size="small" effect="plain">
                        {{ getDifficultyLabel(exercise.difficulty) }}
                      </el-tag>
                      <div class="exercise-actions">
                        <el-button
                          type="primary"
                          text
                          size="small"
                          @click="handlePreviewExercise(exercise)"
                        >
                          预览
                        </el-button>
                        <el-button
                          v-if="isEditing"
                          type="danger"
                          text
                          size="small"
                          @click="handleRemoveExercise(index)"
                        >
                          移除
                        </el-button>
                      </div>
                    </div>

                    <div class="exercise-content">
                      <div class="exercise-question">{{ exercise.question_text || exercise.question || exercise.content }}</div>
                      
                      <!-- 选择题选项预览 -->
                      <div
                        v-if="exercise.question_type === 'choice' && exercise.options"
                        class="exercise-options"
                      >
                        <div
                          v-for="(option, optKey) in (Array.isArray(exercise.options) ? exercise.options.slice(0, 2) : Object.entries(exercise.options).slice(0, 2))"
                          :key="Array.isArray(exercise.options) ? optKey : option[0]"
                          class="option-preview"
                        >
                          {{ Array.isArray(exercise.options) ? String.fromCharCode(65 + optKey) : option[0] }}. {{ Array.isArray(exercise.options) ? option : option[1] }}
                        </div>
                        <div v-if="(Array.isArray(exercise.options) ? exercise.options.length : Object.keys(exercise.options).length) > 2" class="more-options">
                          还有 {{ (Array.isArray(exercise.options) ? exercise.options.length : Object.keys(exercise.options).length) - 2 }} 个选项...
                        </div>
                      </div>

                      <!-- 答案预览 -->
                      <div class="exercise-answer">
                        <span class="answer-label">答案：</span>
                        <span class="answer-text">{{ exercise.correct_answer || exercise.answer || '(无答案)' }}</span>
                      </div>
                    </div>
                  </div>
                </template>
              </draggable>
            </div>
          </el-card>
        </el-col>

        <!-- 右侧：测验预览和统计 -->
        <el-col :span="8">
          <el-card class="quiz-stats-card">
            <template #header>
              <span>测验统计</span>
            </template>

            <div class="stats-grid">
              <div class="stat-item">
                <div class="stat-value">{{ exercises.length }}</div>
                <div class="stat-label">题目总数</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ quizForm.time_limit || '不限时' }}</div>
                <div class="stat-label">测验时长</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ getTypeDistribution().single_choice || 0 }}</div>
                <div class="stat-label">单选题</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ getTypeDistribution().multiple_choice || 0 }}</div>
                <div class="stat-label">多选题</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ getTypeDistribution().fill_blank || 0 }}</div>
                <div class="stat-label">填空题</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ getTypeDistribution().true_false || 0 }}</div>
                <div class="stat-label">判断题</div>
              </div>
            </div>
          </el-card>

          <el-card class="quiz-actions-card">
            <template #header>
              <span>测验操作</span>
            </template>

            <div class="action-buttons">
              <el-button
                type="primary"
                @click="handlePreviewQuiz"
                :disabled="exercises.length === 0"
              >
                <el-icon><View /></el-icon>
                预览测验
              </el-button>
              
              <el-button
                v-if="quiz?.status === 'published'"
                type="success"
                @click="handleTakeQuiz"
              >
                <el-icon><CaretRight /></el-icon>
                参加测验
              </el-button>
              
              <el-button
                type="info"
                @click="handleDuplicateQuiz"
                disabled
                title="功能开发中"
              >
                <el-icon><CopyDocument /></el-icon>
                复制测验
              </el-button>
              
              <el-button
                v-if="quiz?.status === 'draft'"
                type="danger"
                @click="handleDeleteQuiz"
              >
                <el-icon><Delete /></el-icon>
                删除测验
              </el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 练习题预览对话框 -->
    <el-dialog
      v-model="previewDialogVisible"
      title="练习题预览"
      width="600px"
      :before-close="handleClosePreview"
    >
      <div v-if="previewExercise" class="exercise-preview">
        <div class="preview-header">
          <el-tag :type="getTypeTagType(previewExercise.question_type)">
            {{ getExerciseTypeLabel(previewExercise.question_type) }}
          </el-tag>
          <el-tag :type="getDifficultyTagType(previewExercise.difficulty)" effect="plain">
            {{ getDifficultyLabel(previewExercise.difficulty) }}
          </el-tag>
        </div>

        <div class="preview-question">
          <h4>题目：</h4>
          <p>{{ previewExercise.question_text || previewExercise.question || previewExercise.content }}</p>
        </div>

        <div
          v-if="previewExercise.question_type === 'single_choice' || previewExercise.question_type === 'multiple_choice'"
          class="preview-options"
        >
          <h4>选项：</h4>
          <div
            v-for="(option, index) in previewExercise.options"
            :key="index"
            class="preview-option"
          >
            {{ String.fromCharCode(65 + index) }}. {{ option }}
          </div>
        </div>

        <div class="preview-answer">
          <h4>答案：</h4>
          <div>
            {{ previewExercise.correct_answer || previewExercise.answer || '(无答案)' }}
          </div>
        </div>

        <div v-if="previewExercise.explanation" class="preview-explanation">
          <h4>解析：</h4>
          <p>{{ previewExercise.explanation }}</p>
        </div>
      </div>

      <template #footer>
        <el-button @click="handleClosePreview">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 添加练习题对话框 -->
    <el-dialog
      v-model="addExerciseDialogVisible"
      title="添加练习题"
      width="80%"
      :before-close="handleCloseAddExercise"
    >
      <ExerciseSelector
        v-if="quiz?.poetry_id"
        :poetry-id="quiz.poetry_id"
        :selected-exercises="[]"
        @update:selected-exercises="handleExerciseSelection"
      />
      <template #footer>
        <el-button @click="handleCloseAddExercise">取消</el-button>
        <el-button
          type="primary"
          @click="handleConfirmAddExercises"
          :disabled="selectedNewExercises.length === 0"
        >
          添加选中的练习题 ({{ selectedNewExercises.length }})
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  Check,
  Close,
  Plus,
  View,
  CaretRight,
  CopyDocument,
  Delete
} from '@element-plus/icons-vue'
import draggable from 'vuedraggable'
import ExerciseSelector from '@/components/quiz/ExerciseSelector.vue'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const saving = ref(false)
const publishing = ref(false)
const quiz = ref(null)
const exercises = ref([])
const originalQuizForm = ref({})
const quizFormRef = ref(null)

// 对话框状态
const previewDialogVisible = ref(false)
const previewExercise = ref(null)
const addExerciseDialogVisible = ref(false)
const selectedNewExercises = ref([])

const quizForm = reactive({
  title: '',
  description: '',
  time_limit: 30
})

const quizRules = {
  title: [
    { required: true, message: '请输入测验标题', trigger: 'blur' },
    { min: 2, max: 100, message: '标题长度应在2-100个字符之间', trigger: 'blur' }
  ],
  time_limit: [
    { type: 'number', min: 0, message: '时长不能为负数', trigger: 'blur' }
  ]
}

// 计算属性
const isEditing = computed(() => {
  return quiz.value?.status === 'draft'
})

// 获取测验详情
async function fetchQuizDetail() {
  const quizId = route.params.id
  if (!quizId) return

  loading.value = true
  try {
    const response = await api.get(`/quizzes/${quizId}`)
    quiz.value = response.data
    // 后端返回的字段是 questions，不是 exercises
    exercises.value = response.data.questions || response.data.exercises || []
    
    console.log('加载的测验数据:', response.data)
    console.log('题目列表:', exercises.value)
    
    // 检查每个题目的字段
    if (exercises.value.length > 0) {
      console.log('第一个题目的详细信息:', exercises.value[0])
      console.log('第一个题目的所有字段:', Object.keys(exercises.value[0]))
    }
    
    // 填充表单
    quizForm.title = response.data.title
    quizForm.description = response.data.description || ''
    quizForm.time_limit = response.data.time_limit || 30
    
    // 保存原始数据用于取消操作
    originalQuizForm.value = { ...quizForm }
  } catch (error) {
    console.error('获取测验详情失败:', error)
    ElMessage.error('获取测验详情失败')
    router.back()
  } finally {
    loading.value = false
  }
}

// 保存���改
async function handleSave() {
  if (!quizFormRef.value) return

  try {
    await quizFormRef.value.validate()
  } catch {
    return
  }

  saving.value = true
  try {
    await api.patch(`/quizzes/${quiz.value.id}`, {
      title: quizForm.title,
      description: quizForm.description,
      time_limit: quizForm.time_limit,
      exercise_ids: exercises.value.map(ex => ex.id)
    })

    ElMessage.success('测验保存成功')
    originalQuizForm.value = { ...quizForm }
    
    // 刷新数据
    await fetchQuizDetail()
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    saving.value = false
  }
}

// 取消编辑
function handleCancel() {
  Object.assign(quizForm, originalQuizForm.value)
  // 重新获取练习题列表
  fetchQuizDetail()
}

// 发布/取消发布
async function handlePublish() {
  try {
    await ElMessageBox.confirm('确定要发布此测验吗？发布后学生可以参加测验。', '确认发布', {
      type: 'warning'
    })
    
    publishing.value = true
    await api.post(`/quizzes/${quiz.value.id}/publish`)
    ElMessage.success('测验发布成功')
    await fetchQuizDetail()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  } finally {
    publishing.value = false
  }
}

async function handleUnpublish() {
  try {
    await ElMessageBox.confirm('确定要取消发布此测验吗？取消发布后学生将无法参加测验。', '确认取消发布', {
      type: 'warning'
    })
    
    publishing.value = true
    await api.post(`/quizzes/${quiz.value.id}/unpublish`)
    ElMessage.success('测验取消发布成功')
    await fetchQuizDetail()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  } finally {
    publishing.value = false
  }
}

// 练习题相关操作
function handleDragEnd() {
  // 拖拽结束后自动保存顺序
  if (isEditing.value) {
    handleSave()
  }
}

function handleRemoveExercise(index) {
  exercises.value.splice(index, 1)
}

function handleAddExercises() {
  selectedNewExercises.value = []
  addExerciseDialogVisible.value = true
}

function handleCloseAddExercise() {
  addExerciseDialogVisible.value = false
  selectedNewExercises.value = []
}

function handleExerciseSelection(newExercises) {
  selectedNewExercises.value = newExercises
}

function handleConfirmAddExercises() {
  // 过滤掉已存在的练习题
  const existingIds = new Set(exercises.value.map(ex => ex.id))
  const newExercises = selectedNewExercises.value.filter(ex => !existingIds.has(ex.id))
  
  exercises.value.push(...newExercises)
  handleCloseAddExercise()
  
  ElMessage.success(`成功添加 ${newExercises.length} 道练习题`)
}

// 预览相关
function handlePreviewExercise(exercise) {
  previewExercise.value = exercise
  previewDialogVisible.value = true
}

function handleClosePreview() {
  previewDialogVisible.value = false
  previewExercise.value = null
}

function handlePreviewQuiz() {
  // 实现测验预览功能
  ElMessage.info('测验预览功能开发中')
}

// 其他操作
function handleTakeQuiz() {
  router.push({ name: 'QuizTaking', params: { id: quiz.value.id } })
}

async function handleDuplicateQuiz() {
  try {
    await api.post(`/quizzes/${quiz.value.id}/duplicate`)
    ElMessage.success('测验复制成功')
    router.push({ name: 'QuizManagement' })
  } catch (error) {
    ElMessage.error('测验复制失败')
  }
}

async function handleDeleteQuiz() {
  try {
    await ElMessageBox.confirm(
      `确定要删除测验"${quiz.value.title}"吗？此操作不可撤销。`,
      '确认删除',
      { type: 'warning' }
    )
    
    await api.delete(`/quizzes/${quiz.value.id}`)
    ElMessage.success('测验删除成功')
    router.push({ name: 'QuizManagement' })
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  }
}

function handleBack() {
  router.back()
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

function getTypeDistribution() {
  const distribution = {}
  exercises.value.forEach(exercise => {
    distribution[exercise.question_type] = (distribution[exercise.question_type] || 0) + 1
  })
  return distribution
}

onMounted(() => {
  fetchQuizDetail()
})
</script>

<style scoped>
.quiz-editor-container {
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

.header-actions {
  display: flex;
  gap: 10px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.poetry-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.poetry-title {
  font-weight: 600;
  color: #333;
}

.poetry-author {
  color: #666;
  font-size: 14px;
}

.hint-text {
  margin-left: 10px;
  font-size: 13px;
  color: #999;
}

.exercises-card {
  margin-top: 20px;
}

.empty-exercises {
  text-align: center;
  padding: 40px 0;
}

.exercises-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.exercise-item {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
  background: #fff;
  transition: all 0.3s;
}

.exercise-item.draggable {
  cursor: move;
}

.exercise-item.draggable:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.exercise-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
}

.exercise-number {
  width: 24px;
  height: 24px;
  background: #409eff;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.exercise-actions {
  margin-left: auto;
  display: flex;
  gap: 8px;
}

.exercise-content {
  padding-left: 34px;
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
}

.more-options {
  color: #999;
  font-style: italic;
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

.quiz-stats-card {
  margin-bottom: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 15px;
}

.stat-item {
  text-align: center;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 12px;
  color: #666;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.action-buttons .el-button {
  justify-content: flex-start;
}

/* 预览对话框样式 */
.exercise-preview {
  padding: 10px 0;
}

.preview-header {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}

.preview-question,
.preview-options,
.preview-answer,
.preview-explanation {
  margin-bottom: 20px;
}

.preview-question h4,
.preview-options h4,
.preview-answer h4,
.preview-explanation h4 {
  font-size: 14px;
  color: #333;
  margin-bottom: 10px;
}

.preview-question p,
.preview-explanation p {
  color: #666;
  line-height: 1.6;
}

.preview-option {
  padding: 5px 0;
  color: #666;
}

@media (max-width: 768px) {
  .quiz-editor-container {
    padding: 15px;
  }
  
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .header-actions {
    width: 100%;
    justify-content: flex-start;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .exercise-header {
    flex-wrap: wrap;
  }
  
  .exercise-actions {
    margin-left: 0;
    margin-top: 10px;
    width: 100%;
  }
}
</style>