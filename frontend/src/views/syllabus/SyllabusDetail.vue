<template>
  <div class="syllabus-detail">
    <div class="header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>
        返回
      </el-button>
      <h1>大纲详情</h1>
    </div>

    <el-card v-loading="loading">
      <!-- 大纲基本信息 -->
      <div class="info-section">
        <h2>基本信息</h2>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="文件名">
            {{ syllabus.title }}
          </el-descriptions-item>
          <el-descriptions-item label="文件类型">
            <el-tag size="small">{{ syllabus.file_type }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="文件大小">
            {{ formatFileSize(syllabus.file_size) }}
          </el-descriptions-item>
          <el-descriptions-item label="分析状态">
            <el-tag :type="getStatusType(syllabus.analysis_status)" size="small">
              {{ getStatusLabel(syllabus.analysis_status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="上传时间" :span="2">
            {{ formatDateTime(syllabus.created_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 分析进度显示 -->
        <div v-if="syllabus.analysis_status === TASK_STATUS.PROGRESS" class="analysis-progress">
          <el-alert
            title="正在分析大纲内容"
            type="info"
            :closable="false"
            show-icon
          >
            <template #default>
              <p>AI 正在提取大纲中的诗词信息，请稍候...</p>
              <el-progress 
                :percentage="analysisProgress" 
                :indeterminate="true"
                :duration="3"
              />
            </template>
          </el-alert>
        </div>

        <!-- 分析失败提示 -->
        <div v-if="syllabus.analysis_status === TASK_STATUS.FAILED" class="analysis-error">
          <el-alert
            title="分析失败"
            type="error"
            :closable="false"
            show-icon
          >
            <template #default>
              <p>{{ syllabus.analysis_result || '大纲分析失败，请重新上传或联系管理员' }}</p>
            </template>
          </el-alert>
        </div>
      </div>

      <!-- 大纲内容编辑 -->
      <div v-if="syllabus.analysis_status === TASK_STATUS.COMPLETED" class="content-section">
        <div class="section-header">
          <h2>大纲内容</h2>
          <div class="content-actions">
            <el-tag v-if="saveStatus === 'saving'" type="warning" size="small">
              <el-icon class="is-loading"><Loading /></el-icon>
              保存中...
            </el-tag>
            <el-tag v-else-if="saveStatus === 'saved'" type="success" size="small">
              <el-icon><Check /></el-icon>
              已保存
            </el-tag>
            <el-tag v-else-if="saveStatus === 'error'" type="danger" size="small">
              <el-icon><Close /></el-icon>
              保存失败
            </el-tag>
            <el-button 
              type="primary" 
              size="small"
              :loading="saveStatus === 'saving'"
              :disabled="!contentChanged"
              @click="saveContent"
            >
              <el-icon><DocumentChecked /></el-icon>
              保存内容
            </el-button>
          </div>
        </div>
        
        <MarkdownEditor 
          v-model="editableContent" 
          :rows="15"
          placeholder="请输入大纲内容，支持 Markdown 格式..."
          @update:modelValue="handleContentChange"
        />
      </div>

      <!-- AI 聊天助手 -->
      <div v-if="syllabus.analysis_status === TASK_STATUS.COMPLETED" class="ai-chat-section">
        <div class="section-header">
          <h2>AI 聊天助手</h2>
          <el-tag type="info" size="small">
            <el-icon><InfoFilled /></el-icon>
            基于大纲内容提供智能建议
          </el-tag>
        </div>
        
        <div class="chat-container">
          <!-- 消息历史 -->
          <div class="chat-messages" ref="chatMessagesRef">
            <el-empty 
              v-if="chatMessages.length === 0" 
              description="开始与 AI 对话，获取基于大纲的智能建议"
              :image-size="100"
            />
            
            <div 
              v-for="(message, index) in chatMessages" 
              :key="index"
              :class="['chat-message', message.role]"
            >
              <div class="message-avatar">
                <el-avatar 
                  v-if="message.role === 'user'" 
                  :size="32"
                  :src="authStore.user?.avatar_url"
                >
                  <el-icon><User /></el-icon>
                </el-avatar>
                <el-avatar 
                  v-else 
                  :size="32"
                  style="background-color: #409eff"
                >
                  <el-icon><ChatDotRound /></el-icon>
                </el-avatar>
              </div>
              
              <div class="message-content">
                <div class="message-header">
                  <span class="message-role">
                    {{ message.role === 'user' ? '我' : 'AI 助手' }}
                  </span>
                  <span class="message-time">
                    {{ formatTime(message.timestamp) }}
                  </span>
                </div>
                <div class="message-text">
                  <MarkdownRenderer v-if="message.role === 'assistant'" :content="message.content" />
                  <span v-else>{{ message.content }}</span>
                </div>
              </div>
            </div>
            
            <!-- 加载中指示器 -->
            <div v-if="chatLoading" class="chat-message assistant">
              <div class="message-avatar">
                <el-avatar :size="32" style="background-color: #409eff">
                  <el-icon><ChatDotRound /></el-icon>
                </el-avatar>
              </div>
              <div class="message-content">
                <div class="message-header">
                  <span class="message-role">AI 助手</span>
                </div>
                <div class="message-text">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  正在思考...
                </div>
              </div>
            </div>
          </div>
          
          <!-- 输入框 -->
          <div class="chat-input-container">
            <el-input
              v-model="chatInput"
              type="textarea"
              :rows="3"
              placeholder="输入您的问题，AI 将基于大纲内容为您提供建议..."
              :disabled="chatLoading"
              @keydown.ctrl.enter="sendChatMessage"
              @keydown.meta.enter="sendChatMessage"
            />
            <div class="chat-input-actions">
              <el-button 
                size="small" 
                @click="clearChat"
                :disabled="chatMessages.length === 0 || chatLoading"
              >
                <el-icon><Delete /></el-icon>
                清空对话
              </el-button>
              <el-button 
                type="primary" 
                size="small"
                :loading="chatLoading"
                :disabled="!chatInput.trim()"
                @click="sendChatMessage"
              >
                <el-icon><Promotion /></el-icon>
                发送 (Ctrl+Enter)
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- 提取的诗词列表 -->
      <div class="poetry-section">
        <div class="section-header">
          <h2>提取的诗词 ({{ poetryList.length }})</h2>
          <el-button 
            v-if="poetryList.length > 0" 
            type="primary" 
            size="small"
            @click="exportPoetry"
          >
            <el-icon><Download /></el-icon>
            导出诗词
          </el-button>
        </div>

        <!-- 诗词表格 -->
        <el-table 
          v-if="poetryList.length > 0" 
          :data="poetryList" 
          stripe
          class="poetry-table"
        >
          <el-table-column prop="title" label="标题" min-width="150" />
          <el-table-column prop="author" label="作者" width="120" />
          <el-table-column prop="dynasty" label="朝代" width="100" />
          <el-table-column label="学段" width="100">
            <template #default="{ row }">
              <el-tag v-if="row.grade_level" size="small">
                {{ getGradeLevelLabel(row.grade_level) }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="添加时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{ row }">
              <el-button 
                type="primary" 
                size="small" 
                link
                @click="viewPoetry(row.id)"
              >
                查看详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 空状态 -->
        <el-empty 
          v-else-if="syllabus.analysis_status === TASK_STATUS.COMPLETED"
          description="未从大纲中提取到诗词"
        />
        <el-empty 
          v-else-if="syllabus.analysis_status === TASK_STATUS.PENDING"
          description="等待分析..."
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  ArrowLeft, Download, Loading, Check, Close, DocumentChecked,
  InfoFilled, User, ChatDotRound, Delete, Promotion
} from '@element-plus/icons-vue'
import api from '@/utils/api'
import { wsClient } from '@/utils/websocket'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime, formatFileSize } from '@/utils/helpers'
import { TASK_STATUS, GRADE_LEVEL_LABELS } from '@/utils/constants'
import MarkdownEditor from '@/components/MarkdownEditor.vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const syllabusId = route.params.id

// 数据
const loading = ref(false)
const syllabus = ref({})
const poetryList = ref([])
const analysisProgress = ref(0)

// 内容编辑相关
const editableContent = ref('')
const originalContent = ref('')
const contentChanged = ref(false)
const saveStatus = ref('') // '', 'saving', 'saved', 'error'
let autoSaveTimer = null

// AI 聊天相关
const chatMessages = ref([])
const chatInput = ref('')
const chatLoading = ref(false)
const chatMessagesRef = ref(null)

// 获取大纲详情
async function fetchSyllabusDetail() {
  loading.value = true
  try {
    const response = await api.get(`/syllabi/${syllabusId}`)
    syllabus.value = response.data
    poetryList.value = response.data.poetry_list || []
    
    // 初始化可编辑内容
    editableContent.value = response.data.original_content || ''
    originalContent.value = response.data.original_content || ''
    contentChanged.value = false
  } catch (error) {
    console.error('获取大纲详情失败:', error)
    ElMessage.error('获取大纲详情失败')
    goBack()
  } finally {
    loading.value = false
  }
}

// 处理内容变化
function handleContentChange() {
  contentChanged.value = editableContent.value !== originalContent.value
  
  // 清除之前的自动保存定时器
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
  
  // 设置新的自动保存定时器（3秒后自动保存）
  if (contentChanged.value) {
    saveStatus.value = ''
    autoSaveTimer = setTimeout(() => {
      saveContent(true)
    }, 3000)
  }
}

// 保存内容
async function saveContent(isAutoSave = false) {
  if (!contentChanged.value) {
    console.log('内容未改变，跳过保存')
    return
  }
  
  console.log('开始保存内容...')
  console.log('大纲ID:', syllabusId)
  console.log('内容长度:', editableContent.value.length)
  
  saveStatus.value = 'saving'
  
  try {
    console.log('发送 PATCH 请求...')
    const response = await api.patch(`/syllabi/${syllabusId}`, {
      original_content: editableContent.value
    })
    
    console.log('✅ 保存成功！')
    console.log('响应状态:', response.status)
    console.log('响应数据:', response.data)
    
    originalContent.value = editableContent.value
    contentChanged.value = false
    saveStatus.value = 'saved'
    
    if (!isAutoSave) {
      ElMessage.success('内容保存成功')
    }
    
    // 3秒后清除保存状态
    setTimeout(() => {
      if (saveStatus.value === 'saved') {
        saveStatus.value = ''
      }
    }, 3000)
  } catch (error) {
    console.error('❌ 保存内容失败!')
    console.error('错误对象:', error)
    console.error('错误详情:', error.response?.data)
    console.error('错误状态码:', error.response?.status)
    console.error('请求配置:', error.config)
    
    saveStatus.value = 'error'
    
    // 显示更详细的错误信息
    const errorMsg = error.response?.data?.detail || 
                     error.response?.data?.message || 
                     error.message || 
                     '保存内容失败'
    
    console.error('显示错误消息:', errorMsg)
    ElMessage.error(errorMsg)
    
    // 5秒后清除错误状态
    setTimeout(() => {
      if (saveStatus.value === 'error') {
        saveStatus.value = ''
      }
    }, 5000)
  }
}

// 返回列表
function goBack() {
  router.push({ name: 'Syllabi' })
}

// 查看诗词详情
function viewPoetry(id) {
  router.push({ name: 'PoetryDetail', params: { id } })
}

// 导出诗词
function exportPoetry() {
  // 创建CSV内容
  const headers = ['标题', '作者', '朝代', '学段', '内容']
  const rows = poetryList.value.map(p => [
    p.title,
    p.author,
    p.dynasty,
    getGradeLevelLabel(p.grade_level),
    p.content || ''
  ])
  
  const csvContent = [
    headers.join(','),
    ...rows.map(row => row.map(cell => `"${cell}"`).join(','))
  ].join('\n')
  
  // 创建下载链接
  const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `${syllabus.value.title}_诗词列表.csv`
  link.click()
  
  ElMessage.success('导出成功')
}

// 获取状态类型
function getStatusType(status) {
  const typeMap = {
    [TASK_STATUS.PENDING]: 'info',
    [TASK_STATUS.PROGRESS]: 'warning',
    [TASK_STATUS.COMPLETED]: 'success',
    [TASK_STATUS.FAILED]: 'danger'
  }
  return typeMap[status] || 'info'
}

// 获取状态标签
function getStatusLabel(status) {
  const labelMap = {
    [TASK_STATUS.PENDING]: '待分析',
    [TASK_STATUS.PROGRESS]: '分析中',
    [TASK_STATUS.COMPLETED]: '已完成',
    [TASK_STATUS.FAILED]: '失败'
  }
  return labelMap[status] || status
}

// 获取学段标签
function getGradeLevelLabel(level) {
  return GRADE_LEVEL_LABELS[level] || level
}

// 格式化时间（用于聊天消息）
function formatTime(timestamp) {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now - date
  
  // 小于1分钟
  if (diff < 60000) {
    return '刚刚'
  }
  
  // 小于1小时
  if (diff < 3600000) {
    return `${Math.floor(diff / 60000)} 分钟前`
  }
  
  // 小于24小时
  if (diff < 86400000) {
    return `${Math.floor(diff / 3600000)} 小时前`
  }
  
  // 显示完整时间
  return formatDateTime(timestamp)
}

// 发送聊天消息
async function sendChatMessage() {
  if (!chatInput.value.trim() || chatLoading.value) return
  
  const userMessage = {
    role: 'user',
    content: chatInput.value.trim(),
    timestamp: new Date().toISOString()
  }
  
  chatMessages.value.push(userMessage)
  chatInput.value = ''
  chatLoading.value = true
  
  // 滚动到底部
  await nextTick()
  scrollToBottom()
  
  try {
    const response = await api.post(`/syllabi/${syllabusId}/ai-chat`, {
      message: userMessage.content,
      context: 'syllabus'
    })
    
    const assistantMessage = {
      role: 'assistant',
      content: response.data.response || response.data.message || '抱歉，我无法回答这个问题。',
      timestamp: new Date().toISOString()
    }
    
    chatMessages.value.push(assistantMessage)
    
    // 滚动到底部
    await nextTick()
    scrollToBottom()
  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败，请稍后重试')
    
    // 移除用户消息（因为发送失败）
    chatMessages.value.pop()
  } finally {
    chatLoading.value = false
  }
}

// 清空对话
async function clearChat() {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有对话记录吗？此操作不可恢复。',
      '确认清空',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    chatMessages.value = []
    chatInput.value = ''
    ElMessage.success('对话已清空')
  } catch {
    // 用户取消
  }
}

// 滚动到聊天底部
function scrollToBottom() {
  if (chatMessagesRef.value) {
    chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
  }
}

// WebSocket 消息处理
function handleSyllabusProgress(data) {
  console.log('Received syllabus progress:', data)
  const { syllabus_id, progress, message } = data
  
  // 如果是当前大纲
  if (syllabus.value.id === syllabus_id) {
    syllabus.value.analysis_status = TASK_STATUS.PROGRESS
    
    if (progress !== undefined) {
      analysisProgress.value = progress
    }
  }
}

function handleSyllabusCompleted(data) {
  console.log('Received syllabus completed:', data)
  const { syllabus_id, result } = data
  
  // 如果是当前大纲
  if (syllabus.value.id === syllabus_id) {
    syllabus.value.analysis_status = TASK_STATUS.COMPLETED
    analysisProgress.value = 100
    
    ElMessage.success(`大纲分析完成！提取到 ${result?.total_extracted || 0} 首诗词`)
    
    // 重新获取详情以更新诗词列表
    fetchSyllabusDetail()
  }
}

function handleSyllabusFailed(data) {
  console.log('Received syllabus failed:', data)
  const { syllabus_id, error } = data
  
  // 如果是当前大纲
  if (syllabus.value.id === syllabus_id) {
    syllabus.value.analysis_status = TASK_STATUS.FAILED
    syllabus.value.analysis_result = error
    
    ElMessage.error(`大纲分析失败: ${error || '未知错误'}`)
  }
}

// 初始化
onMounted(() => {
  fetchSyllabusDetail()
  
  // 连接 WebSocket
  if (authStore.user?.id) {
    wsClient.connect(authStore.user.id, authStore.token)
    
    // 监听大纲分析相关的消息
    wsClient.on('syllabus_analysis_progress', handleSyllabusProgress)
    wsClient.on('syllabus_analysis_completed', handleSyllabusCompleted)
    wsClient.on('syllabus_analysis_failed', handleSyllabusFailed)
  }
})

// 清理
onUnmounted(() => {
  wsClient.off('syllabus_analysis_progress', handleSyllabusProgress)
  wsClient.off('syllabus_analysis_completed', handleSyllabusCompleted)
  wsClient.off('syllabus_analysis_failed', handleSyllabusFailed)
  
  // 清除自动保存定时器
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
})
</script>

<style scoped>
.syllabus-detail {
  padding: 20px;
}

.header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
}

.header h1 {
  margin: 0;
  font-size: 24px;
}

.info-section {
  margin-bottom: 30px;
}

.info-section h2 {
  margin: 0 0 20px 0;
  font-size: 18px;
  color: #303133;
}

.analysis-progress,
.analysis-error {
  margin-top: 20px;
}

.analysis-progress :deep(.el-progress) {
  margin-top: 10px;
}

.content-section {
  margin-top: 30px;
  margin-bottom: 30px;
}

.content-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.content-actions .el-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.ai-chat-section {
  margin-top: 30px;
  margin-bottom: 30px;
}

.chat-container {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
  background-color: #fff;
}

.chat-messages {
  height: 500px;
  overflow-y: auto;
  padding: 20px;
  background-color: #f5f7fa;
}

.chat-message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.chat-message:last-child {
  margin-bottom: 0;
}

.chat-message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.chat-message.user .message-content {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
  color: #909399;
}

.message-role {
  font-weight: 500;
}

.message-text {
  padding: 12px 16px;
  border-radius: 8px;
  background-color: #fff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  word-wrap: break-word;
  line-height: 1.6;
}

.chat-message.user .message-text {
  background-color: #409eff;
  color: #fff;
  max-width: 70%;
}

.chat-message.assistant .message-text {
  background-color: #fff;
  border: 1px solid #e4e7ed;
  max-width: 85%;
}

.chat-input-container {
  padding: 16px;
  background-color: #fff;
  border-top: 1px solid #dcdfe6;
}

.chat-input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.poetry-section {
  margin-top: 30px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h2 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.section-header .el-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.poetry-table {
  margin-top: 10px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .chat-messages {
    height: 400px;
    padding: 12px;
  }
  
  .chat-message.user .message-text,
  .chat-message.assistant .message-text {
    max-width: 90%;
  }
  
  .chat-input-actions {
    flex-direction: column;
    gap: 8px;
  }
  
  .chat-input-actions .el-button {
    width: 100%;
  }
}
</style>
