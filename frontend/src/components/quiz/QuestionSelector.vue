<template>
  <div class="question-selector">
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
            <el-option label="选择题" value="choice" />
            <el-option label="填空题" value="fill_blank" />
            <el-option label="简答题" value="short_answer" />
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

    <!-- 选择统计 -->
    <div class="selection-stats">
      <div class="stats-info">
        <span>已选择 <strong>{{ localSelectedQuestions.length }}</strong> 道题目</span>
        <span class="total-score">总分：<strong>{{ totalScore }}</strong> 分</span>
      </div>
      <div class="selection-actions">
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
          :disabled="localSelectedQuestions.length === 0"
        >
          清空选择
        </el-button>
      </div>
    </div>

    <!-- 按诗词分组显示 - 使用虚拟滚动优化 -->
    <div v-loading="loading" class="exercises-by-poetry">
      <el-empty v-if="!loading && Object.keys(exercisesByPoetry).length === 0" description="暂无练习题" />

      <div v-else class="poetry-groups">
        <div
          v-for="(exercises, poetryId) in exercisesByPoetry"
          :key="poetryId"
          class="poetry-group"
        >
          <div class="group-header">
            <h3>{{ getPoetryTitle(poetryId) }}</h3>
            <span class="group-count">{{ exercises.length }} 道题目</span>
          </div>

          <!-- 当题目数量较多时使用虚拟滚动 -->
          <div v-if="exercises.length > 20" class="exercise-virtual-container">
            <VirtualQuestionList
              :items="exercises"
              :item-height="180"
              :buffer="2"
            >
              <template #default="{ item: exercise }">
                <div
                  class="exercise-card"
                  :class="{ 'selected': isSelected(exercise.id) }"
                  @click="handleToggleSelection(exercise)"
                >
                  <div class="exercise-header">
                    <el-checkbox
                      :model-value="isSelected(exercise.id)"
                      @change="() => handleToggleSelection(exercise)"
                      @click.stop
                    />
                    <el-tag :type="getTypeTagType(exercise.question_type)" size="small">
                      {{ getQuestionTypeLabel(exercise.question_type) }}
                    </el-tag>
                    <el-tag
                      :type="getDifficultyTagType(exercise.difficulty)"
                      size="small"
                      effect="plain"
                    >
                      {{ getDifficultyLabel(exercise.difficulty) }}
                    </el-tag>
                    <span class="exercise-score">{{ exercise.score || 10 }}分</span>
                  </div>

                  <div class="exercise-content">
                    <div class="exercise-question">
                      {{ exercise.question || exercise.question_text || exercise.content || '题目内容加载中...' }}
                    </div>
                    
                    <!-- 选择题选项预览 -->
                    <div
                      v-if="exercise.question_type === 'choice' && exercise.options"
                      class="exercise-options"
                    >
                      <div
                        v-for="(option, key) in getOptionsPreview(exercise.options)"
                        :key="key"
                        class="option-preview"
                      >
                        {{ key }}. {{ option }}
                      </div>
                      <div v-if="getOptionsCount(exercise.options) > 2" class="more-options">
                        还有 {{ getOptionsCount(exercise.options) - 2 }} 个选项...
                      </div>
                    </div>
                  </div>

                  <div class="exercise-footer">
                    <div class="score-adjuster" v-if="isSelected(exercise.id)" @click.stop>
                      <span class="score-label">分值：</span>
                      <el-input-number
                        :model-value="getQuestionScore(exercise.id)"
                        @update:model-value="(val) => updateQuestionScore(exercise.id, val)"
                        :min="1"
                        :max="100"
                        :step="1"
                        size="small"
                        controls-position="right"
                      />
                    </div>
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
              </template>
            </VirtualQuestionList>
          </div>

          <!-- 题目数量较少时使用普通渲染 -->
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
                  @change="() => handleToggleSelection(exercise)"
                  @click.stop
                />
                <el-tag :type="getTypeTagType(exercise.question_type)" size="small">
                  {{ getQuestionTypeLabel(exercise.question_type) }}
                </el-tag>
                <el-tag
                  :type="getDifficultyTagType(exercise.difficulty)"
                  size="small"
                  effect="plain"
                >
                  {{ getDifficultyLabel(exercise.difficulty) }}
                </el-tag>
                <span class="exercise-score">{{ exercise.score || 10 }}分</span>
              </div>

              <div class="exercise-content">
                <div class="exercise-question">
                  {{ exercise.question || exercise.question_text || exercise.content || '题目内容加载中...' }}
                </div>
                
                <!-- 选择题选项预览 -->
                <div
                  v-if="exercise.question_type === 'choice' && exercise.options"
                  class="exercise-options"
                >
                  <div
                    v-for="(option, key) in getOptionsPreview(exercise.options)"
                    :key="key"
                    class="option-preview"
                  >
                    {{ key }}. {{ option }}
                  </div>
                  <div v-if="getOptionsCount(exercise.options) > 2" class="more-options">
                    还有 {{ getOptionsCount(exercise.options) - 2 }} 个选项...
                  </div>
                </div>
              </div>

              <div class="exercise-footer">
                <div class="score-adjuster" v-if="isSelected(exercise.id)" @click.stop>
                  <span class="score-label">分值：</span>
                  <el-input-number
                    :model-value="getQuestionScore(exercise.id)"
                    @update:model-value="(val) => updateQuestionScore(exercise.id, val)"
                    :min="1"
                    :max="100"
                    :step="1"
                    size="small"
                    controls-position="right"
                  />
                </div>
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
        </div>
      </div>
    </div>

    <!-- 题目预览对话框 -->
    <el-dialog
      v-model="previewDialogVisible"
      title="题目详情预览"
      width="650px"
    >
      <div v-if="previewExercise" class="exercise-preview">
        <div class="preview-header">
          <el-tag :type="getTypeTagType(previewExercise.question_type)" size="large">
            {{ getQuestionTypeLabel(previewExercise.question_type) }}
          </el-tag>
          <el-tag :type="getDifficultyTagType(previewExercise.difficulty)" effect="plain" size="large">
            {{ getDifficultyLabel(previewExercise.difficulty) }}
          </el-tag>
          <el-tag type="info" effect="plain" size="large">
            {{ previewExercise.score || 10 }} 分
          </el-tag>
        </div>

        <div class="preview-question">
          <h4>题目内容：</h4>
          <p class="question-text">{{ previewExercise.question || previewExercise.question_text || previewExercise.content || '暂无题目内容' }}</p>
        </div>

        <!-- 选择题选项 -->
        <div
          v-if="previewExercise.question_type === 'choice' && previewExercise.options"
          class="preview-options"
        >
          <h4>选项：</h4>
          <div
            v-for="(option, key) in previewExercise.options"
            :key="key"
            class="preview-option"
            :class="{ 'correct-option': key === previewExercise.correct_answer }"
          >
            <span class="option-label">{{ key }}.</span>
            <span class="option-text">{{ option }}</span>
          </div>
        </div>

        <!-- 答案部分 -->
        <div class="preview-answer">
          <h4>正确答案：</h4>
          <div class="answer-content">
            <el-tag type="success" size="large">
              {{ formatAnswer(previewExercise) }}
            </el-tag>
          </div>
        </div>

        <!-- 解析部分 -->
        <div v-if="previewExercise.explanation" class="preview-explanation">
          <h4>答案解析：</h4>
          <p class="explanation-text">{{ previewExercise.explanation }}</p>
        </div>
      </div>

      <template #footer>
        <el-button @click="previewDialogVisible = false">关闭</el-button>
        <el-button
          type="primary"
          @click="handleToggleSelectionFromPreview"
        >
          {{ isSelected(previewExercise?.id) ? '取消选择' : '选择此题' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { debounce } from 'lodash-es'
import api from '@/utils/api'
import VirtualQuestionList from './VirtualQuestionList.vue'

const props = defineProps({
  poetries: {
    type: Array,
    required: true,
    default: () => []
  },
  selectedQuestions: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:selectedQuestions'])

const loading = ref(false)
const exercises = ref([])
const exercisesByPoetry = ref({})
const previewDialogVisible = ref(false)
const previewExercise = ref(null)

const filters = reactive({
  question_type: '',
  difficulty: '',
  keyword: ''
})

// 本地选中的题目
const localSelectedQuestions = ref([...props.selectedQuestions])

// 监听 props 变化
watch(() => props.selectedQuestions, (newValue) => {
  // 只有当数据真正不同时才更新，避免循环
  if (JSON.stringify(newValue) !== JSON.stringify(localSelectedQuestions.value)) {
    localSelectedQuestions.value = [...newValue]
  }
}, { deep: true })

// 监听本地选中变化，通知父组件
watch(localSelectedQuestions, (newValue) => {
  // 只有当数据真正不同时才 emit，避免循环
  if (JSON.stringify(newValue) !== JSON.stringify(props.selectedQuestions)) {
    emit('update:selectedQuestions', newValue)
  }
}, { deep: true })

// 监听诗词变化
watch(() => props.poetries, (newPoetries) => {
  if (newPoetries && newPoetries.length > 0) {
    fetchExercises()
  }
}, { immediate: true, deep: true })

// 计算总分
const totalScore = computed(() => {
  return localSelectedQuestions.value.reduce((sum, q) => sum + (q.score || 10), 0)
})

// 获取练习题列表
async function fetchExercises() {
  if (!props.poetries || props.poetries.length === 0) return

  loading.value = true
  try {
    const poetryIds = props.poetries.map(p => p.id).join(',')
    const params = {
      poetry_ids: poetryIds
    }

    if (filters.question_type) params.question_type = filters.question_type
    if (filters.difficulty) params.difficulty = filters.difficulty
    if (filters.keyword) params.keyword = filters.keyword

    const response = await api.get('/exercises', { params })
    exercises.value = response.data.items || []
    
    // 按诗词分组
    groupExercisesByPoetry()
  } catch (error) {
    ElMessage.error('获取练习题失败')
  } finally {
    loading.value = false
  }
}

// 按诗词分组
function groupExercisesByPoetry() {
  const grouped = {}
  exercises.value.forEach(exercise => {
    const poetryId = exercise.poetry_id
    if (!grouped[poetryId]) {
      grouped[poetryId] = []
    }
    grouped[poetryId].push(exercise)
  })
  exercisesByPoetry.value = grouped
}

// 获取诗词标题
function getPoetryTitle(poetryId) {
  const poetry = props.poetries.find(p => p.id === poetryId)
  return poetry ? `${poetry.title} - ${poetry.author}` : '未知诗词'
}

// 筛选变化处理
function handleFilterChange() {
  fetchExercises()
}

// 搜索输入处理（防抖）
const handleSearchInput = debounce(() => {
  handleFilterChange()
}, 500)

// 选择相关方法
function isSelected(exerciseId) {
  return localSelectedQuestions.value.some(q => q.id === exerciseId)
}

function handleToggleSelection(exercise) {
  const index = localSelectedQuestions.value.findIndex(q => q.id === exercise.id)
  
  if (index > -1) {
    localSelectedQuestions.value.splice(index, 1)
  } else {
    // 确保所有必要的字段都存在
    const question = {
      ...exercise,
      source_exercise_id: exercise.id,
      // 确保有 question_text 字段
      question_text: exercise.question_text || exercise.content || exercise.question || '',
      // 确保有 content 字段（用于编辑器）
      content: exercise.question_text || exercise.content || exercise.question || '',
      // 确保有 score 字段
      score: exercise.score || 10,
      // 确保有 difficulty 字段
      difficulty: exercise.difficulty || 3
    }
    localSelectedQuestions.value.push(question)
  }
}

function handleSelectAll() {
  exercises.value.forEach(exercise => {
    if (!isSelected(exercise.id)) {
      // 确保所有必要的字段都存在
      const question = {
        ...exercise,
        source_exercise_id: exercise.id,
        // 确保有 question_text 字段
        question_text: exercise.question_text || exercise.content || exercise.question || '',
        // 确保有 content 字段（用于编辑器）
        content: exercise.question_text || exercise.content || exercise.question || '',
        // 确保有 score 字段
        score: exercise.score || 10,
        // 确保有 difficulty 字段
        difficulty: exercise.difficulty || 3
      }
      localSelectedQuestions.value.push(question)
    }
  })
}

function handleClearSelection() {
  localSelectedQuestions.value = []
}

// 分值调整方法
function getQuestionScore(exerciseId) {
  const question = localSelectedQuestions.value.find(q => q.id === exerciseId)
  return question ? (question.score || 10) : 10
}

function updateQuestionScore(exerciseId, newScore) {
  const question = localSelectedQuestions.value.find(q => q.id === exerciseId)
  if (question) {
    question.score = newScore
  }
}

// 预览相关方法
function handlePreviewExercise(exercise) {
  previewExercise.value = exercise
  previewDialogVisible.value = true
}

function handleToggleSelectionFromPreview() {
  if (previewExercise.value) {
    handleToggleSelection(previewExercise.value)
  }
}

// 工具方法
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

function getOptionsPreview(options) {
  if (!options) return {}
  if (Array.isArray(options)) {
    return Object.fromEntries(options.slice(0, 2).map((opt, i) => [String.fromCharCode(65 + i), opt]))
  }
  const keys = Object.keys(options).slice(0, 2)
  return Object.fromEntries(keys.map(key => [key, options[key]]))
}

function getOptionsCount(options) {
  if (!options) return 0
  return Array.isArray(options) ? options.length : Object.keys(options).length
}

function formatAnswer(exercise) {
  if (exercise.question_type === 'choice') {
    return exercise.correct_answer
  }
  return exercise.correct_answer || exercise.answer || ''
}

onMounted(() => {
  if (props.poetries && props.poetries.length > 0) {
    fetchExercises()
  }
})
</script>

<style scoped>
.question-selector {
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

.total-score {
  color: #409eff;
  font-size: 15px;
}

.selection-actions {
  display: flex;
  gap: 10px;
}

.exercises-by-poetry {
  min-height: 400px;
}

.poetry-groups {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.poetry-group {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 20px;
  background: #fafafa;
}

.group-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 2px solid #e4e7ed;
}

.group-header h3 {
  font-size: 18px;
  color: #333;
  margin: 0;
}

.group-count {
  color: #666;
  font-size: 14px;
}

.exercise-virtual-container {
  height: 600px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #fff;
}

.exercise-virtual-container .exercise-card {
  margin: 10px;
  height: 160px;
}

.exercise-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 15px;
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

.exercise-score {
  margin-left: auto;
  color: #409eff;
  font-weight: 600;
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

.exercise-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 10px;
  border-top: 1px solid #eee;
}

.score-adjuster {
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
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
  border: 1px solid transparent;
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

.explanation-text {
  color: #606266;
  line-height: 1.8;
  font-size: 14px;
  padding: 12px;
  background: #fffbf0;
  border-radius: 6px;
  border-left: 3px solid #e6a23c;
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
}
</style>
