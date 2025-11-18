<!--
  Quiz Creation Store 使用示例
  这是一个完整的测验创建向导示例，展示如何使用 quizCreation store
-->
<template>
  <div class="quiz-creation-example">
    <el-card class="header-card">
      <h2>测验创建向导</h2>
      <p v-if="quizStore.isDraft" class="draft-info">
        <el-icon><Document /></el-icon>
        草稿已保存于 {{ formatTime(quizStore.lastSaved) }}
      </p>
    </el-card>

    <!-- 步骤指示器 -->
    <el-steps :active="quizStore.currentStep - 1" align-center class="steps">
      <el-step title="选择类型" :icon="Edit" />
      <el-step title="选择诗词" :icon="Reading" />
      <el-step title="选择来源" :icon="FolderOpened" />
      <el-step title="配置题目" :icon="Setting" />
      <el-step title="编辑预览" :icon="View" />
      <el-step title="发布设置" :icon="Upload" />
    </el-steps>

    <!-- 步骤内容 -->
    <el-card class="content-card">
      <!-- 步骤 1: 选择测验类型 -->
      <div v-if="quizStore.currentStep === 1" class="step-content">
        <h3>选择测验类型</h3>
        <el-radio-group v-model="quizStore.quizType" size="large" class="type-selector">
          <el-radio-button value="single">
            <el-icon><Document /></el-icon>
            <span>单首诗词测验</span>
            <p class="description">针对一首诗词的专项测验</p>
          </el-radio-button>
          <el-radio-button value="comprehensive">
            <el-icon><Collection /></el-icon>
            <span>综合测验</span>
            <p class="description">包含多首诗词的综合性测验</p>
          </el-radio-button>
        </el-radio-group>
      </div>

      <!-- 步骤 2: 选择诗词 -->
      <div v-if="quizStore.currentStep === 2" class="step-content">
        <h3>选择诗词</h3>
        <div v-if="quizStore.isSinglePoetry">
          <p>请选择一首诗词：</p>
          <el-select
            v-model="selectedPoetryId"
            filterable
            placeholder="搜索诗词"
            @change="handleSinglePoetrySelect"
          >
            <el-option
              v-for="poetry in mockPoetries"
              :key="poetry.id"
              :label="`${poetry.title} - ${poetry.author}`"
              :value="poetry.id"
            />
          </el-select>
        </div>
        <div v-else>
          <p>请选择至少两首诗词：</p>
          <el-checkbox-group v-model="selectedPoetryIds" @change="handleMultiplePoetrySelect">
            <el-checkbox
              v-for="poetry in mockPoetries"
              :key="poetry.id"
              :label="poetry.id"
            >
              {{ poetry.title }} - {{ poetry.author }}
            </el-checkbox>
          </el-checkbox-group>
        </div>
        <div v-if="quizStore.selectedPoetries.length > 0" class="selected-poetries">
          <h4>已选诗词 ({{ quizStore.selectedPoetryCount }})</h4>
          <el-tag
            v-for="poetry in quizStore.selectedPoetries"
            :key="poetry.id"
            closable
            @close="quizStore.removePoetry(poetry.id)"
          >
            {{ poetry.title }}
          </el-tag>
        </div>
      </div>

      <!-- 步骤 3: 选择题目来源 -->
      <div v-if="quizStore.currentStep === 3" class="step-content">
        <h3>选择题目来源</h3>
        <el-radio-group v-model="quizStore.questionSource" size="large" class="source-selector">
          <el-radio-button value="bank">
            <el-icon><FolderOpened /></el-icon>
            <span>从题库选择</span>
            <p class="description">从已有练习题中选择</p>
          </el-radio-button>
          <el-radio-button value="generate">
            <el-icon><MagicStick /></el-icon>
            <span>AI生成</span>
            <p class="description">使用AI生成新题目</p>
          </el-radio-button>
          <el-radio-button value="import">
            <el-icon><Upload /></el-icon>
            <span>批量导入</span>
            <p class="description">从文件导入题目</p>
          </el-radio-button>
        </el-radio-group>
      </div>

      <!-- 步骤 4: 配置题目 -->
      <div v-if="quizStore.currentStep === 4" class="step-content">
        <h3>配置题目</h3>
        
        <!-- 题库选择 -->
        <div v-if="quizStore.questionSource === 'bank'">
          <p>从题库选择题目（示例）</p>
          <el-button @click="addMockQuestionsFromBank">添加示例题目</el-button>
        </div>

        <!-- AI生成 -->
        <div v-if="quizStore.questionSource === 'generate'" class="generation-config">
          <el-form :model="quizStore.generationConfig" label-width="120px">
            <el-form-item label="选择题数量">
              <el-input-number v-model="quizStore.generationConfig.choiceCount" :min="0" :max="20" />
            </el-form-item>
            <el-form-item label="填空题数量">
              <el-input-number v-model="quizStore.generationConfig.fillBlankCount" :min="0" :max="20" />
            </el-form-item>
            <el-form-item label="简答题数量">
              <el-input-number v-model="quizStore.generationConfig.shortAnswerCount" :min="0" :max="20" />
            </el-form-item>
            <el-form-item label="难度">
              <el-select v-model="quizStore.generationConfig.difficulty">
                <el-option label="简单" value="easy" />
                <el-option label="中等" value="medium" />
                <el-option label="困难" value="hard" />
              </el-select>
            </el-form-item>
            <el-form-item label="自定义要求">
              <el-input
                v-model="quizStore.generationConfig.customRequirements"
                type="textarea"
                :rows="3"
                placeholder="例如：重点考察诗词理解和情感表达"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="generateMockQuestions">生成题目（示例）</el-button>
            </el-form-item>
          </el-form>
        </div>

        <!-- 批量导入 -->
        <div v-if="quizStore.questionSource === 'import'">
          <p>批量导入题目（示例）</p>
          <el-button @click="importMockQuestions">导入示例题目</el-button>
        </div>

        <!-- 已添加的题目 -->
        <div v-if="quizStore.questions.length > 0" class="questions-preview">
          <h4>已添加题目 ({{ quizStore.questionCount }})</h4>
          <el-table :data="quizStore.questions" border>
            <el-table-column prop="order" label="序号" width="60" />
            <el-table-column prop="question_type" label="题型" width="100">
              <template #default="{ row }">
                {{ getQuestionTypeLabel(row.question_type) }}
              </template>
            </el-table-column>
            <el-table-column prop="content" label="题目内容" />
            <el-table-column prop="score" label="分值" width="80" />
          </el-table>
        </div>
      </div>

      <!-- 步骤 5: 编辑和预览 -->
      <div v-if="quizStore.currentStep === 5" class="step-content">
        <h3>编辑和预览</h3>
        <div class="editor-info">
          <el-statistic title="题目总数" :value="quizStore.questionCount" />
          <el-statistic title="总分" :value="quizStore.calculatedTotalScore" />
        </div>
        
        <el-table :data="quizStore.questions" border class="questions-table">
          <el-table-column prop="order" label="序号" width="60">
            <template #default="{ row }">
              {{ row.order + 1 }}
            </template>
          </el-table-column>
          <el-table-column prop="question_type" label="题型" width="100">
            <template #default="{ row }">
              {{ getQuestionTypeLabel(row.question_type) }}
            </template>
          </el-table-column>
          <el-table-column prop="content" label="题目内容" />
          <el-table-column prop="score" label="分值" width="120">
            <template #default="{ row, $index }">
              <el-input-number
                :model-value="row.score"
                :min="1"
                :max="100"
                size="small"
                @change="(val) => quizStore.updateQuestionScore($index, val)"
              />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ $index }">
              <el-button
                type="danger"
                size="small"
                @click="quizStore.removeQuestion($index)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 步骤 6: 发布设置 -->
      <div v-if="quizStore.currentStep === 6" class="step-content">
        <h3>发布设置</h3>
        <el-form :model="quizStore.quizConfig" label-width="120px">
          <el-form-item label="测验标题" required>
            <el-input v-model="quizStore.quizConfig.title" placeholder="请输入测验标题" />
          </el-form-item>
          <el-form-item label="测验描述">
            <el-input
              v-model="quizStore.quizConfig.description"
              type="textarea"
              :rows="3"
              placeholder="请输入测验描述"
            />
          </el-form-item>
          <el-form-item label="时长(分钟)">
            <el-input-number v-model="quizStore.quizConfig.timeLimit" :min="1" :max="300" />
          </el-form-item>
          <el-form-item label="总分">
            <el-input-number v-model="quizStore.quizConfig.totalScore" :min="1" disabled />
            <span class="tip">（自动计算）</span>
          </el-form-item>
          <el-form-item label="及格分">
            <el-input-number
              v-model="quizStore.quizConfig.passScore"
              :min="0"
              :max="quizStore.quizConfig.totalScore"
            />
          </el-form-item>
          <el-form-item label="选择班级" required>
            <el-select v-model="quizStore.quizConfig.classId" placeholder="请选择班级">
              <el-option label="一年级1班" :value="1" />
              <el-option label="一年级2班" :value="2" />
              <el-option label="二年级1班" :value="3" />
            </el-select>
          </el-form-item>
          <el-form-item label="开始时间">
            <el-date-picker
              v-model="quizStore.quizConfig.startTime"
              type="datetime"
              placeholder="选择开始时间"
            />
          </el-form-item>
          <el-form-item label="结束时间">
            <el-date-picker
              v-model="quizStore.quizConfig.endTime"
              type="datetime"
              placeholder="选择结束时间"
            />
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 导航按钮 -->
    <el-card class="navigation-card">
      <div class="navigation-buttons">
        <el-button
          v-if="quizStore.currentStep > 1"
          @click="quizStore.previousStep"
        >
          <el-icon><ArrowLeft /></el-icon>
          上一步
        </el-button>
        <div class="spacer"></div>
        <el-button @click="handleReset" type="info">重置</el-button>
        <el-button
          v-if="quizStore.currentStep < 6"
          type="primary"
          :disabled="!quizStore.canProceedToNextStep"
          @click="quizStore.nextStep"
        >
          下一步
          <el-icon><ArrowRight /></el-icon>
        </el-button>
        <el-button
          v-if="quizStore.currentStep === 6"
          type="success"
          :disabled="!quizStore.canProceedToNextStep"
          @click="handlePublish"
        >
          <el-icon><Check /></el-icon>
          发布测验
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useQuizCreationStore } from '../quizCreation'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Document,
  Collection,
  Edit,
  Reading,
  FolderOpened,
  Setting,
  View,
  Upload,
  MagicStick,
  ArrowLeft,
  ArrowRight,
  Check
} from '@element-plus/icons-vue'

const quizStore = useQuizCreationStore()

// 模拟数据
const mockPoetries = [
  { id: '1', title: '静夜思', author: '李白', dynasty: '唐', grade_level: 'grade_1' },
  { id: '2', title: '春晓', author: '孟浩然', dynasty: '唐', grade_level: 'grade_1' },
  { id: '3', title: '登鹳雀楼', author: '王之涣', dynasty: '唐', grade_level: 'grade_2' },
  { id: '4', title: '望庐山瀑布', author: '李白', dynasty: '唐', grade_level: 'grade_2' }
]

const selectedPoetryId = ref('')
const selectedPoetryIds = ref([])

// 组件挂载时检查草稿
onMounted(async () => {
  if (quizStore.hasDraft()) {
    try {
      await ElMessageBox.confirm(
        '检测到未完成的测验草稿，是否继续编辑？',
        '提示',
        {
          confirmButtonText: '继续编辑',
          cancelButtonText: '重新开始',
          type: 'info'
        }
      )
      quizStore.loadDraft()
      ElMessage.success('草稿已恢复')
    } catch {
      quizStore.deleteDraft()
      quizStore.reset()
      ElMessage.info('已开始新的测验创建')
    }
  }
})

// 处理单首诗词选择
const handleSinglePoetrySelect = (poetryId) => {
  const poetry = mockPoetries.find(p => p.id === poetryId)
  if (poetry) {
    quizStore.addPoetry(poetry)
  }
}

// 处理多首诗词选择
const handleMultiplePoetrySelect = (poetryIds) => {
  const poetries = mockPoetries.filter(p => poetryIds.includes(p.id))
  quizStore.setSelectedPoetries(poetries)
}

// 从题库添加示例题目
const addMockQuestionsFromBank = () => {
  const mockQuestions = [
    {
      question_type: 'choice',
      content: '《静夜思》的作者是谁？',
      options: { A: '李白', B: '杜甫', C: '白居易', D: '王维' },
      correct_answer: 'A',
      score: 5,
      difficulty: 'easy',
      poetry_id: quizStore.selectedPoetries[0]?.id
    },
    {
      question_type: 'fill_blank',
      content: '床前明月光，疑是____。',
      correct_answer: '地上霜',
      score: 5,
      difficulty: 'easy',
      poetry_id: quizStore.selectedPoetries[0]?.id
    }
  ]
  quizStore.addQuestions(mockQuestions)
  ElMessage.success('已添加示例题目')
}

// 生成示例题目
const generateMockQuestions = () => {
  const { choiceCount, fillBlankCount, shortAnswerCount } = quizStore.generationConfig
  const questions = []
  
  for (let i = 0; i < choiceCount; i++) {
    questions.push({
      question_type: 'choice',
      content: `选择题 ${i + 1}`,
      options: { A: '选项A', B: '选项B', C: '选项C', D: '选项D' },
      correct_answer: 'A',
      score: 5,
      difficulty: quizStore.generationConfig.difficulty,
      poetry_id: quizStore.selectedPoetries[0]?.id
    })
  }
  
  for (let i = 0; i < fillBlankCount; i++) {
    questions.push({
      question_type: 'fill_blank',
      content: `填空题 ${i + 1}`,
      correct_answer: '答案',
      score: 5,
      difficulty: quizStore.generationConfig.difficulty,
      poetry_id: quizStore.selectedPoetries[0]?.id
    })
  }
  
  for (let i = 0; i < shortAnswerCount; i++) {
    questions.push({
      question_type: 'short_answer',
      content: `简答题 ${i + 1}`,
      correct_answer: '参考答案',
      score: 10,
      difficulty: quizStore.generationConfig.difficulty,
      poetry_id: quizStore.selectedPoetries[0]?.id
    })
  }
  
  quizStore.setQuestions(questions)
  ElMessage.success(`已生成 ${questions.length} 道题目`)
}

// 导入示例题目
const importMockQuestions = () => {
  const mockQuestions = [
    {
      question_type: 'choice',
      content: '导入的选择题',
      options: { A: '选项A', B: '选项B' },
      correct_answer: 'A',
      score: 5,
      difficulty: 'medium',
      poetry_id: quizStore.selectedPoetries[0]?.id
    }
  ]
  quizStore.addQuestions(mockQuestions)
  ElMessage.success('已导入示例题目')
}

// 获取题型标签
const getQuestionTypeLabel = (type) => {
  const labels = {
    choice: '选择题',
    fill_blank: '填空题',
    short_answer: '简答题'
  }
  return labels[type] || type
}

// 格式化时间
const formatTime = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleString('zh-CN')
}

// 重置
const handleReset = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要重置吗？所有数据将被清空。',
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    quizStore.reset()
    selectedPoetryId.value = ''
    selectedPoetryIds.value = []
    ElMessage.success('已重置')
  } catch {
    // 取消
  }
}

// 发布测验
const handlePublish = () => {
  const quizData = quizStore.getQuizData()
  console.log('发布测验数据:', quizData)
  
  ElMessage.success('测验发布成功（示例）')
  quizStore.completeCreation()
  
  // 实际应用中应该调用 API
  // await api.post('/quizzes', quizData)
}
</script>

<style scoped>
.quiz-creation-example {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.header-card {
  margin-bottom: 20px;
}

.draft-info {
  color: #909399;
  font-size: 14px;
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 5px;
}

.steps {
  margin-bottom: 30px;
}

.content-card {
  min-height: 400px;
  margin-bottom: 20px;
}

.step-content {
  padding: 20px;
}

.type-selector,
.source-selector {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
}

.type-selector :deep(.el-radio-button__inner),
.source-selector :deep(.el-radio-button__inner) {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 30px;
  min-width: 200px;
  height: auto;
}

.type-selector :deep(.el-radio-button__inner) .el-icon,
.source-selector :deep(.el-radio-button__inner) .el-icon {
  font-size: 32px;
  margin-bottom: 10px;
}

.description {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.selected-poetries {
  margin-top: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
}

.selected-poetries h4 {
  margin-bottom: 10px;
}

.selected-poetries .el-tag {
  margin-right: 10px;
  margin-bottom: 10px;
}

.generation-config {
  max-width: 600px;
}

.questions-preview,
.questions-table {
  margin-top: 20px;
}

.editor-info {
  display: flex;
  gap: 40px;
  margin-bottom: 20px;
}

.navigation-card {
  position: sticky;
  bottom: 20px;
  z-index: 100;
}

.navigation-buttons {
  display: flex;
  align-items: center;
  gap: 10px;
}

.spacer {
  flex: 1;
}

.tip {
  margin-left: 10px;
  color: #909399;
  font-size: 12px;
}
</style>
