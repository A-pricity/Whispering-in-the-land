<template>
  <div class="syllabus-list">
    <div class="header">
      <h1>教学大纲管理</h1>
      <el-button type="primary" @click="handleUploadClick">
        <el-icon><Upload /></el-icon>
        上传大纲
      </el-button>
    </div>

    <!-- 大纲列表 -->
    <el-card v-loading="loading">
      <el-table :data="syllabi" stripe>
        <el-table-column prop="title" label="文件名" min-width="200" />
        <el-table-column label="文件类型" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.file_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="文件大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column label="分析状态" width="120">
          <template #default="{ row }">
            <el-tag 
              :type="getStatusType(row.analysis_status)" 
              size="small"
            >
              {{ getStatusLabel(row.analysis_status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="诗词数量" width="100" align="center">
          <template #default="{ row }">
            <el-text type="primary">{{ row.poetry_count }}</el-text>
          </template>
        </el-table-column>
        <el-table-column label="上传时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button 
              type="primary" 
              size="small" 
              link
              @click="viewDetail(row.id)"
            >
              查看详情
            </el-button>
            <el-popconfirm
              title="确定要删除这个大纲吗？关联的诗词也会被删除。"
              @confirm="deleteSyllabus(row.id)"
            >
              <template #reference>
                <el-button type="danger" size="small" link>
                  删除
                </el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          :current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>

      <!-- 空状态 -->
      <el-empty 
        v-if="!loading && syllabi.length === 0" 
        description="还没有上传任何大纲"
      >
        <el-button type="primary" @click="handleUploadClick">
          立即上传
        </el-button>
      </el-empty>
    </el-card>

    <!-- 上传对话框 -->
    <el-dialog
      v-model="showUploadDialog"
      title="上传教学大纲"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-upload
        ref="uploadRef"
        class="upload-demo"
        drag
        :auto-upload="false"
        :limit="1"
        :accept="acceptedFileTypes"
        :on-change="handleFileChange"
        :on-exceed="handleExceed"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            <p>支持 .docx、.pdf、.md、.txt 格式，文件大小不超过 50MB</p>
            <p style="color: #E6A23C; margin-top: 8px;">
              <el-icon><Warning /></el-icon>
              请上传<strong>语文古诗词教学大纲</strong>，文档中应包含诗词的标题、作者和内容
            </p>
          </div>
        </template>
      </el-upload>

      <!-- 上传进度 -->
      <div v-if="uploading" class="upload-progress">
        <el-progress :percentage="uploadProgress" :status="uploadStatus" />
        <p class="progress-text">{{ uploadStatusText }}</p>
      </div>

      <template #footer>
        <el-button @click="showUploadDialog = false" :disabled="uploading">
          取消
        </el-button>
        <el-button 
          type="primary" 
          @click="submitUpload" 
          :loading="uploading"
          :disabled="!selectedFile"
        >
          {{ uploading ? '上传中...' : '开始上传' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Upload, UploadFilled, Warning } from '@element-plus/icons-vue'
import api from '@/utils/api'
import { wsClient } from '@/utils/websocket'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime, formatFileSize } from '@/utils/helpers'
import { TASK_STATUS } from '@/utils/constants'
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const router = useRouter()
const authStore = useAuthStore()
const { checkTextGenerationKey } = useApiKeyCheck()

// 列表数据
const syllabi = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 上传相关
const showUploadDialog = ref(false)
const uploadRef = ref(null)
const selectedFile = ref(null)
const uploading = ref(false)
const uploadProgress = ref(0)
const uploadStatus = ref('')
const uploadStatusText = ref('')
const acceptedFileTypes = '.docx,.pdf,.md,.txt'

// 处理上传按钮点击
async function handleUploadClick() {
  // 先检查是否配置了文本生成API密钥
  const hasKey = await checkTextGenerationKey()
  if (hasKey) {
    showUploadDialog.value = true
  }
}

// 获取大纲列表
async function fetchSyllabi() {
  loading.value = true
  try {
    const response = await api.get('/syllabi/', {
      params: {
        page: currentPage.value,
        page_size: pageSize.value
      }
    })
    
    syllabi.value = response.data.items
    total.value = response.data.total
  } catch (error) {
    console.error('获取大纲列表失败:', error)
    ElMessage.error('获取大纲列表失败')
  } finally {
    loading.value = false
  }
}

// 页码改变
function handlePageChange(page) {
  currentPage.value = page
  fetchSyllabi()
}

// 每页数量改变
function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchSyllabi()
}

// 文件选择处理
function handleFileChange(file) {
  selectedFile.value = file
}

// 文件超出限制处理
function handleExceed() {
  ElMessage.warning('一次只能上传一个文件')
}

// 提交上传
async function submitUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请选择要上传的文件')
    return
  }

  // 验证文件大小
  const maxSize = 50 * 1024 * 1024 // 50MB
  if (selectedFile.value.size > maxSize) {
    ElMessage.error('文件大小不能超过 50MB')
    return
  }

  // 验证文件类型
  const allowedTypes = ['.docx', '.pdf', '.md', '.txt']
  const fileExt = selectedFile.value.name.substring(selectedFile.value.name.lastIndexOf('.')).toLowerCase()
  if (!allowedTypes.includes(fileExt)) {
    ElMessage.error('不支持的文件格式')
    return
  }

  uploading.value = true
  uploadProgress.value = 0
  uploadStatus.value = ''
  uploadStatusText.value = '正在上传文件...'

  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value.raw)

    const response = await api.post('/syllabi/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      onUploadProgress: (progressEvent) => {
        uploadProgress.value = Math.round((progressEvent.loaded * 100) / progressEvent.total)
      }
    })

    uploadProgress.value = 100
    uploadStatus.value = 'success'
    uploadStatusText.value = '上传成功！正在分析大纲内容...'

    ElMessage.success('文件上传成功，正在分析中...')

    // 等待一会儿再关闭对话框
    setTimeout(() => {
      showUploadDialog.value = false
      resetUpload()
      fetchSyllabi()
    }, 1500)

  } catch (error) {
    console.error('上传失败:', error)
    uploadStatus.value = 'exception'
    uploadStatusText.value = '上传失败'
    ElMessage.error(error.response?.data?.detail || '上传失败')
  } finally {
    uploading.value = false
  }
}

// 重置上传状态
function resetUpload() {
  selectedFile.value = null
  uploadProgress.value = 0
  uploadStatus.value = ''
  uploadStatusText.value = ''
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

// 查看详情
function viewDetail(id) {
  router.push({ name: 'SyllabusDetail', params: { id } })
}

// 删除大纲
async function deleteSyllabus(id) {
  try {
    await api.delete(`/syllabi/${id}`)
    ElMessage.success('删除成功')
    fetchSyllabi()
  } catch (error) {
    console.error('删除失败:', error)
    ElMessage.error('删除失败')
  }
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

// WebSocket 消息处理
function handleSyllabusProgress(data) {
  console.log('Received syllabus progress:', data)
  const { syllabus_id, progress, message } = data
  
  // 更新列表中对应的大纲状态
  const index = syllabi.value.findIndex(s => s.id === syllabus_id)
  if (index !== -1) {
    syllabi.value[index].analysis_status = TASK_STATUS.PROGRESS
  }
}

function handleSyllabusCompleted(data) {
  console.log('Received syllabus completed:', data)
  const { syllabus_id, result } = data
  
  ElMessage.success(`大纲分析完成！提取到 ${result?.total_extracted || 0} 首诗词`)
  
  // 重新获取列表以更新状态和诗词数量
  fetchSyllabi()
}

function handleSyllabusFailed(data) {
  console.log('Received syllabus failed:', data)
  const { syllabus_id, error } = data
  
  ElMessage.error(`大纲分析失败: ${error || '未知错误'}`)
  
  // 重新获取列表以更新状态
  fetchSyllabi()
}

// 初始化
onMounted(() => {
  fetchSyllabi()
  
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
})
</script>

<style scoped>
.syllabus-list {
  padding: 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header h1 {
  margin: 0;
  font-size: 24px;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.upload-demo {
  width: 100%;
}

.upload-progress {
  margin-top: 20px;
}

.progress-text {
  text-align: center;
  margin-top: 10px;
  color: #606266;
}

:deep(.el-upload-dragger) {
  padding: 40px;
}

:deep(.el-icon--upload) {
  font-size: 67px;
  color: #409eff;
  margin-bottom: 16px;
}
</style>
