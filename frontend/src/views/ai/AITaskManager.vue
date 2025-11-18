<template>
  <div class="ai-task-manager">
    <el-card class="header-card">
      <div class="header-content">
        <h2>AI任务中心</h2>
        <p class="subtitle">管理和跟踪所有AI生成任务</p>
      </div>
    </el-card>

    <!-- 筛选器 -->
    <el-card class="filter-card">
      <el-radio-group v-model="statusFilter" @change="handleFilterChange">
        <el-radio-button label="all">全部</el-radio-button>
        <el-radio-button label="pending">排队中</el-radio-button>
        <el-radio-button label="processing">处理中</el-radio-button>
        <el-radio-button label="completed">已完成</el-radio-button>
        <el-radio-button label="failed">失败</el-radio-button>
      </el-radio-group>
    </el-card>

    <!-- 任务列表 -->
    <div v-loading="loading" class="task-list">
      <el-empty v-if="!loading && tasks.length === 0" description="暂无任务" />
      
      <div v-else class="task-grid">
        <el-card
          v-for="task in tasks"
          :key="task.id"
          class="task-card"
          shadow="hover"
        >
          <div class="task-header">
            <div class="task-icon-wrapper">
              <el-icon :size="32" class="task-icon">
                <component :is="getTaskIcon(task.task_type)" />
              </el-icon>
            </div>
            <el-tag :type="getStatusType(task.status)" size="default" class="task-status">
              {{ getStatusText(task.status) }}
            </el-tag>
          </div>

          <h3 class="task-title">{{ getTaskTypeName(task.task_type) }}</h3>
          
          <div class="task-meta">
            <el-icon><Clock /></el-icon>
            <span>{{ formatDateTime(task.created_at) }}</span>
          </div>

          <!-- 进度条 -->
          <div v-if="task.status === 'processing'" class="task-progress">
            <el-progress
              :percentage="task.progress || 0"
              :status="task.progress === 100 ? 'success' : undefined"
              :stroke-width="8"
            />
          </div>

          <!-- 任务输入信息 -->
          <div class="task-input">
            <div 
              v-for="(value, key) in getDisplayInputData(task.input_data)"
              :key="key"
              class="input-item"
            >
              <span class="input-label">{{ key }}:</span>
              <span class="input-value">{{ value }}</span>
            </div>
          </div>

          <!-- 完成时间 -->
          <div v-if="task.completed_at" class="task-completed">
            <el-icon><Clock /></el-icon>
            <span>{{ formatDateTime(task.completed_at) }}</span>
          </div>

          <!-- 错误信息 -->
          <div v-if="task.status === 'failed' && task.error_message" class="task-error">
            <el-alert
              :title="task.error_message"
              type="error"
              :closable="false"
              show-icon
            />
          </div>

          <!-- 操作按钮 -->
          <div class="task-actions">
            <el-button
              v-if="task.status === 'completed'"
              type="primary"
              size="small"
              @click="viewResult(task)"
            >
              <el-icon><View /></el-icon>
              查看
            </el-button>
            
            <el-button
              v-if="task.status === 'failed'"
              type="warning"
              size="small"
              @click="retryTask(task)"
            >
              <el-icon><RefreshRight /></el-icon>
              重试
            </el-button>
            
            <el-button
              v-if="task.status === 'completed' || task.status === 'failed'"
              type="danger"
              size="small"
              plain
              @click="deleteTask(task.id)"
            >
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="total > 0" class="pagination">
      <el-pagination
        :current-page="currentPage"
        :page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Document,
  Edit,
  Notebook,
  Clock,
  View,
  RefreshRight,
  Delete
} from '@element-plus/icons-vue'
import api from '@/utils/api'
import { wsClient } from '@/utils/websocket'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

// 状态
const loading = ref(false)
const tasks = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const statusFilter = ref('all')

// 获取任务列表
async function fetchTasks() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (statusFilter.value !== 'all') {
      params.status = statusFilter.value
    }
    
    const response = await api.get('/ai-tasks', { params })
    tasks.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    console.error('获取任务列表失败:', error)
    ElMessage.error('获取任务列表失败')
  } finally {
    loading.value = false
  }
}

// 筛选变化
function handleFilterChange() {
  currentPage.value = 1
  fetchTasks()
}

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  fetchTasks()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchTasks()
}

// 获取任务类型图标
function getTaskIcon(taskType) {
  const iconMap = {
    material: Document,
    exercise: Edit,
    course_design: Notebook,
    teaching_material: Document
  }
  return iconMap[taskType] || Document
}

// 获取任务类型名称
function getTaskTypeName(taskType) {
  const nameMap = {
    material: '教学材料生成',
    exercise: '练习题生成',
    course_design: '课程设计生成',
    teaching_material: '教学材料生成'
  }
  return nameMap[taskType] || taskType
}

// 获取状态类型
function getStatusType(status) {
  const typeMap = {
    pending: 'info',
    processing: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return typeMap[status] || 'info'
}

// 获取状态文本
function getStatusText(status) {
  const textMap = {
    pending: '排队中',
    processing: '处理中',
    completed: '已完成',
    failed: '失败'
  }
  return textMap[status] || status
}

// 格式化日期时间
function formatDateTime(dateString) {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 获取显示的输入数据
function getDisplayInputData(inputData) {
  if (!inputData) return {}
  
  const displayData = {}
  
  if (inputData.poetry_title) {
    displayData['诗词'] = inputData.poetry_title
  }
  if (inputData.material_type) {
    displayData['材料类型'] = inputData.material_type
  }
  if (inputData.question_type) {
    displayData['题目类型'] = inputData.question_type
  }
  if (inputData.difficulty) {
    displayData['难度'] = inputData.difficulty
  }
  if (inputData.count) {
    displayData['数量'] = inputData.count
  }
  
  return displayData
}

// 查看结果
function viewResult(task) {
  console.log('查看任务结果:', task)
  
  // 根据任务类型导航到相应的结果页面
  if (task.task_type === 'material' || task.task_type === 'teaching_material') {
    // 教学材料：跳转到教学材料列表
    router.push('/teaching-materials')
  } else if (task.task_type === 'exercise') {
    // 练习题：跳转到练习题列表
    router.push('/exercises')
  } else if (task.task_type === 'course_design') {
    // 课程设计：跳转到生成页面并传递课程设计ID
    const courseDesignId = task.result_data?.course_design_id || task.result?.course_design_id
    
    if (courseDesignId) {
      console.log('跳转到课程设计，ID:', courseDesignId)
      router.push({
        name: 'CourseDesignGenerate',
        query: { id: courseDesignId }
      })
    } else {
      console.warn('未找到课程设计ID，跳转到生成页面')
      router.push('/ai/course-designs')
    }
  }
}

// 重试任务
async function retryTask(task) {
  try {
    await ElMessageBox.confirm(
      '确定要重试此任务吗？',
      '确认重试',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // TODO: 实现重试逻辑
    ElMessage.info('重试功能开发中')
  } catch {
    // 用户取消
  }
}

// 删除任务
async function deleteTask(taskId) {
  try {
    await ElMessageBox.confirm(
      '确定要删除此任务吗？删除后无法恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/ai-tasks/${taskId}`)
    ElMessage.success('删除成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除任务失败:', error)
      ElMessage.error('删除任务失败')
    }
  }
}

// WebSocket消息处理
function handleTaskUpdate(data) {
  const { task_id, status, progress, error_message } = data
  
  // 更新任务列表中的任务
  const taskIndex = tasks.value.findIndex(t => t.id === task_id)
  if (taskIndex !== -1) {
    tasks.value[taskIndex].status = status
    if (progress !== undefined) {
      tasks.value[taskIndex].progress = progress
    }
    if (error_message) {
      tasks.value[taskIndex].error_message = error_message
    }
    if (status === 'completed' || status === 'failed') {
      tasks.value[taskIndex].completed_at = new Date().toISOString()
    }
  } else {
    // 如果任务不在当前列表中，刷新列表
    fetchTasks()
  }
  
  // 显示通知
  if (status === 'completed') {
    ElMessage.success('任务已完成')
  } else if (status === 'failed') {
    ElMessage.error('任务失败')
  }
}

// 生命周期
onMounted(() => {
  fetchTasks()
  
  // 监听WebSocket任务更新
  wsClient.on('task_update', handleTaskUpdate)
})

onUnmounted(() => {
  // 移除WebSocket监听
  wsClient.off('task_update', handleTaskUpdate)
})
</script>

<style scoped>
.ai-task-manager {
  max-width: 1200px;
  margin: 0 auto;
  padding: 16px 20px;
}

.header-card {
  margin-bottom: 16px;
}

.header-content h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: #303133;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.filter-card {
  margin-bottom: 16px;
}

.task-list {
  min-height: 400px;
}

.task-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 16px;
}

.task-card {
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.task-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.task-icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.task-icon {
  color: white;
}

.task-status {
  font-weight: 600;
}

.task-title {
  margin: 0 0 12px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  line-height: 1.4;
}

.task-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 16px;
  font-size: 13px;
  color: #909399;
}

.task-progress {
  margin-bottom: 16px;
}

.task-input {
  margin-bottom: 16px;
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.input-item {
  display: flex;
  justify-content: space-between;
  padding: 6px 0;
  font-size: 13px;
}

.input-item:not(:last-child) {
  border-bottom: 1px solid #ebeef5;
}

.input-label {
  color: #909399;
  font-weight: 500;
}

.input-value {
  color: #303133;
  font-weight: 600;
}

.task-completed {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 16px;
  font-size: 13px;
  color: #67c23a;
  padding: 8px 12px;
  background: #f0f9ff;
  border-radius: 6px;
  border: 1px solid #67c23a30;
}

.task-error {
  margin-bottom: 16px;
}

.task-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: auto;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.pagination {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}

@media (max-width: 1200px) {
  .task-grid {
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  }
}

@media (max-width: 768px) {
  .ai-task-manager {
    padding: 12px;
  }
  
  .task-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  
  .task-icon-wrapper {
    width: 48px;
    height: 48px;
  }
  
  .task-icon {
    font-size: 24px !important;
  }
  
  .task-title {
    font-size: 16px;
  }
  
  .task-actions {
    flex-wrap: wrap;
  }
  
  .task-actions .el-button {
    flex: 1;
    min-width: 80px;
  }
}
</style>
