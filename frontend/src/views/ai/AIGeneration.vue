<template>
  <div class="ai-generation-container">
    <div class="page-header">
      <h1>AI内容生成</h1>
      <p class="subtitle">使用AI技术快速生成教学材料、练习题和课程设计</p>
    </div>

    <el-row :gutter="20">
      <!-- 教学材料生成 -->
      <el-col :xs="24" :sm="12" :lg="8">
        <el-card shadow="hover" class="feature-card" @click="navigateTo('TeachingMaterialGenerate')">
          <div class="card-icon teaching-material">
            <el-icon :size="48"><Document /></el-icon>
          </div>
          <h3>教学材料生成</h3>
          <p class="description">
            为诗词生成多种类型的教学材料，包括诗歌鉴赏、意象分析、写作背景、艺术手法和主题思想等。
          </p>
          <div class="features">
            <el-tag size="small">诗歌鉴赏</el-tag>
            <el-tag size="small">意象分析</el-tag>
            <el-tag size="small">写作背景</el-tag>
            <el-tag size="small">艺术手法</el-tag>
          </div>
          <el-button type="primary" class="action-button">
            开始生成
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-card>
      </el-col>

      <!-- 练习题生成 -->
      <el-col :xs="24" :sm="12" :lg="8">
        <el-card shadow="hover" class="feature-card" @click="navigateTo('ExerciseGenerate')">
          <div class="card-icon exercise">
            <el-icon :size="48"><Edit /></el-icon>
          </div>
          <h3>练习题生成</h3>
          <p class="description">
            智能生成多种题型的练习题，包括选择题、填空题和简答题，支持自定义题目数量和难度。
          </p>
          <div class="features">
            <el-tag size="small" type="success">选择题</el-tag>
            <el-tag size="small" type="success">填空题</el-tag>
            <el-tag size="small" type="success">简答题</el-tag>
          </div>
          <el-button type="primary" class="action-button">
            开始生成
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-card>
      </el-col>

      <!-- 课程设计生成 -->
      <el-col :xs="24" :sm="12" :lg="8">
        <el-card shadow="hover" class="feature-card" @click="navigateTo('CourseDesignGenerate')">
          <div class="card-icon course-design">
            <el-icon :size="48"><Notebook /></el-icon>
          </div>
          <h3>课程设计生成</h3>
          <p class="description">
            根据教学主题和要求，自动生成完整的课程设计方案，包括教学目标、教学内容和教学方法等。
          </p>
          <div class="features">
            <el-tag size="small" type="warning">教学目标</el-tag>
            <el-tag size="small" type="warning">教学内容</el-tag>
            <el-tag size="small" type="warning">教学方法</el-tag>
          </div>
          <el-button type="primary" class="action-button">
            开始生成
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-card>
      </el-col>
    </el-row>

    <!-- 使用说明 -->
    <el-card class="info-card">
      <template #header>
        <div class="card-header">
          <el-icon><InfoFilled /></el-icon>
          <span>使用说明</span>
        </div>
      </template>
      
      <el-steps :active="3" align-center>
        <el-step title="配置API密钥" description="在API密钥管理页面添加AI服务商密钥" />
        <el-step title="选择生成类型" description="根据需求选择教学材料、练习题或课程设计" />
        <el-step title="填写生成参数" description="选择诗词、题型、难度等参数" />
        <el-step title="等待生成完成" description="系统将实时推送生成进度" />
      </el-steps>

      <el-divider />

      <div class="tips">
        <h4>温馨提示：</h4>
        <ul>
          <li>首次使用前，请先在 <router-link to="/api-keys">API密钥管理</router-link> 页面配置AI服务商密钥</li>
          <li>生成过程中请保持页面打开，系统会通过WebSocket实时推送进度</li>
          <li>生成的内容支持编辑、复制和导出，方便您进行二次加工</li>
          <li>建议根据实际教学需求调整生成参数，以获得最佳效果</li>
        </ul>
      </div>
    </el-card>

    <!-- 最近生成记录 -->
    <el-card v-if="recentTasks.length > 0" class="recent-card">
      <template #header>
        <div class="card-header">
          <span>最近生成记录</span>
          <el-button size="small" text @click="refreshRecentTasks">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-timeline>
        <el-timeline-item
          v-for="task in recentTasks"
          :key="task.id"
          :timestamp="formatDate(task.created_at)"
          :type="getTaskType(task.status)"
        >
          <div class="task-item">
            <div class="task-info">
              <span class="task-type">{{ getTaskTypeLabel(task.type) }}</span>
              <el-tag :type="getTaskStatusType(task.status)" size="small">
                {{ getTaskStatusLabel(task.status) }}
              </el-tag>
            </div>
            <div v-if="task.poetry_title" class="task-detail">
              诗词：{{ task.poetry_title }}
            </div>
          </div>
        </el-timeline-item>
      </el-timeline>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Document, Edit, Notebook, ArrowRight, InfoFilled, Refresh } from '@element-plus/icons-vue'
import api from '@/utils/api'

const router = useRouter()
const recentTasks = ref([])

function navigateTo(routeName) {
  router.push({ name: routeName })
}

async function refreshRecentTasks() {
  try {
    const response = await api.get('/tasks/recent', {
      params: { limit: 10 }
    })
    recentTasks.value = response.data.items || []
  } catch (error) {
    console.error('获取最近任务失败:', error)
  }
}

function getTaskType(status) {
  const typeMap = {
    completed: 'success',
    failed: 'danger',
    progress: 'warning',
    pending: 'info'
  }
  return typeMap[status] || 'info'
}

function getTaskStatusType(status) {
  const typeMap = {
    completed: 'success',
    failed: 'danger',
    progress: 'warning',
    pending: 'info'
  }
  return typeMap[status] || 'info'
}

function getTaskStatusLabel(status) {
  const labels = {
    pending: '待处理',
    progress: '执行中',
    completed: '已完成',
    failed: '失败'
  }
  return labels[status] || '未知'
}

function getTaskTypeLabel(type) {
  const labels = {
    teaching_material: '教学材料',
    exercise: '练习题',
    course_design: '课程设计'
  }
  return labels[type] || '未知'
}

function formatDate(dateString) {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(() => {
  refreshRecentTasks()
})
</script>

<style scoped>
.ai-generation-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  text-align: center;
  margin-bottom: 40px;
}

.page-header h1 {
  font-size: 32px;
  font-weight: 700;
  color: #333;
  margin-bottom: 10px;
}

.subtitle {
  font-size: 16px;
  color: #666;
}

.feature-card {
  margin-bottom: 20px;
  cursor: pointer;
  transition: all 0.3s;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.feature-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

.card-icon {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
}

.card-icon.teaching-material {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.card-icon.exercise {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.card-icon.course-design {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.feature-card h3 {
  text-align: center;
  font-size: 20px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
}

.description {
  text-align: center;
  color: #666;
  line-height: 1.6;
  margin-bottom: 20px;
  min-height: 60px;
}

.features {
  display: flex;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.action-button {
  width: 100%;
  margin-top: auto;
}

.info-card,
.recent-card {
  margin-top: 30px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
}

.tips {
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.tips h4 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
}

.tips ul {
  margin: 0;
  padding-left: 20px;
}

.tips li {
  margin-bottom: 10px;
  color: #666;
  line-height: 1.6;
}

.tips a {
  color: #409eff;
  text-decoration: none;
}

.tips a:hover {
  text-decoration: underline;
}

.task-item {
  padding: 10px;
}

.task-info {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 5px;
}

.task-type {
  font-weight: 600;
  color: #333;
}

.task-detail {
  font-size: 14px;
  color: #666;
}

@media (max-width: 768px) {
  .ai-generation-container {
    padding: 10px;
  }

  .page-header h1 {
    font-size: 24px;
  }

  .feature-card {
    margin-bottom: 15px;
  }
}
</style>
