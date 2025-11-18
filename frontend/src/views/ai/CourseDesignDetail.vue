<template>
  <div class="course-design-detail-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">{{ editMode ? '编辑课程设计' : '课程设计详情' }}</span>
      </template>
    </el-page-header>

    <el-card class="detail-card">
      <!-- 骨架屏 -->
      <div v-if="loading" class="skeleton-container">
        <el-skeleton :rows="2" animated style="margin-bottom: 20px;" />
        <el-skeleton :rows="1" animated style="margin-bottom: 30px;" />
        <el-skeleton :rows="8" animated />
      </div>

      <!-- 错误状态 -->
      <div v-else-if="loadError" class="error-state">
        <el-result icon="error" title="加载失败" :sub-title="loadError">
          <template #extra>
            <el-button type="primary" @click="fetchCourseDesign">
              <el-icon><Refresh /></el-icon>
              重新加载
            </el-button>
            <el-button @click="handleBack">返回列表</el-button>
          </template>
        </el-result>
      </div>

      <!-- 查看模式 -->
      <template v-else-if="!editMode && courseDesign">
        <!-- 基本信息 -->
        <div class="info-section">
          <h2 class="section-title">{{ courseDesign.title }}</h2>
          
          <div class="meta-info">
            <el-tag type="primary" size="large">
              {{ courseDesign.grade_level_display || GRADE_LEVEL_LABELS[courseDesign.grade_level] || courseDesign.grade_level }}
            </el-tag>
            <el-tag type="success" size="large">
              主题：{{ courseDesign.theme }}
            </el-tag>
            <span class="date-info">
              <el-icon><Clock /></el-icon>
              创建于 {{ formatDate(courseDesign.created_at) }}
            </span>
            <span v-if="courseDesign.updated_at && courseDesign.updated_at !== courseDesign.created_at" class="date-info">
              <el-icon><Edit /></el-icon>
              更新于 {{ formatDate(courseDesign.updated_at) }}
            </span>
          </div>

          <div v-if="courseDesign.requirements" class="info-item">
            <div class="info-label">课程要求</div>
            <div class="info-content">{{ courseDesign.requirements }}</div>
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="action-bar">
          <el-button type="primary" @click="enterEditMode">
            <el-icon><Edit /></el-icon>
            编辑
          </el-button>
          <el-dropdown @command="handleExport">
            <el-button>
              <el-icon><Download /></el-icon>
              导出
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="markdown">导出为 Markdown (.md)</el-dropdown-item>
                <el-dropdown-item command="txt">导出为文本 (.txt)</el-dropdown-item>
                <el-dropdown-item command="pdf">导出为 PDF (.pdf)</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-button @click="handlePrint">
            <el-icon><Printer /></el-icon>
            打印
          </el-button>
          <el-button type="danger" @click="handleDelete">
            <el-icon><Delete /></el-icon>
            删除
          </el-button>
        </div>

        <!-- 课程内容 -->
        <el-divider />
        <div class="content-section">
          <h3 class="content-title">课程内容</h3>
          <MarkdownRenderer :content="courseDesign.content" />
        </div>
      </template>

      <!-- 编辑模式 -->
      <template v-if="editMode">
        <el-form
          ref="formRef"
          :model="editForm"
          :rules="formRules"
          label-width="100px"
        >
          <el-form-item label="课程标题" prop="title">
            <el-input
              v-model="editForm.title"
              placeholder="请输入课程标题"
              maxlength="200"
              show-word-limit
            />
          </el-form-item>

          <el-form-item label="课程要求">
            <el-input
              v-model="editForm.requirements"
              type="textarea"
              :rows="4"
              placeholder="请输入课程要求（可选）"
            />
          </el-form-item>

          <el-form-item label="课程内容" prop="content">
            <MarkdownEditor
              v-model="editForm.content"
              :rows="25"
              placeholder="请输入课程内容，支持 Markdown 格式..."
            />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleSave">
              <el-icon><Check /></el-icon>
              保存
            </el-button>
            <el-button @click="handleCancel">
              <el-icon><Close /></el-icon>
              取消
            </el-button>
          </el-form-item>
        </el-form>
      </template>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Clock,
  Edit,
  Download,
  ArrowDown,
  Printer,
  Delete,
  Check,
  Close,
  Refresh
} from '@element-plus/icons-vue'
import { GRADE_LEVEL_LABELS } from '@/utils/constants'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'
import api from '@/utils/api'
import cacheManager from '@/utils/cache'

const route = useRoute()
const router = useRouter()

// 状态
const courseDesign = ref(null)
const loading = ref(false)
const saving = ref(false)
const editMode = ref(false)
const loadError = ref('')

// 编辑表单
const formRef = ref(null)
const editForm = ref({
  title: '',
  requirements: '',
  content: ''
})

// 表单验证规则
const formRules = {
  title: [
    { required: true, message: '请输入课程标题', trigger: 'blur' }
  ],
  content: [
    { required: true, message: '请输入课程内容', trigger: 'blur' }
  ]
}

// 获取课程设计详情
async function fetchCourseDesign(useCache = true) {
  loading.value = true
  loadError.value = ''
  
  try {
    // 尝试从缓存获取
    const cacheKey = `course-design:${route.params.id}`
    if (useCache) {
      const cachedData = cacheManager.get(cacheKey)
      if (cachedData) {
        courseDesign.value = cachedData
        editForm.value = {
          title: cachedData.title,
          requirements: cachedData.requirements || '',
          content: cachedData.content
        }
        loading.value = false
        return
      }
    }
    
    const response = await api.get(`/course-designs/${route.params.id}`)
    courseDesign.value = response.data
    
    // 缓存结果（10分钟）
    cacheManager.set(cacheKey, response.data, 10 * 60 * 1000)
    
    // 初始化编辑表单
    editForm.value = {
      title: response.data.title,
      requirements: response.data.requirements || '',
      content: response.data.content
    }
  } catch (error) {
    console.error('获取课程设计详情失败:', error)
    const errorMsg = error.response?.data?.detail || '获取课程设计详情失败，请稍后重试'
    loadError.value = errorMsg
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 3000,
      showClose: true
    })
  } finally {
    loading.value = false
  }
}

// 进入编辑模式
function enterEditMode() {
  editMode.value = true
}

// 保存修改
async function handleSave() {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (!valid) {
      ElMessage({
        message: '请检查表单输入',
        type: 'warning',
        duration: 2000,
        showClose: true
      })
      return
    }

    saving.value = true
    try {
      const response = await api.put(
        `/course-designs/${route.params.id}`,
        editForm.value
      )
      
      courseDesign.value = response.data
      editMode.value = false
      
      // 更新缓存
      const cacheKey = `course-design:${route.params.id}`
      cacheManager.set(cacheKey, response.data, 10 * 60 * 1000)
      
      // 清除列表缓存
      cacheManager.clear()
      
      ElMessage({
        message: '保存成功',
        type: 'success',
        duration: 2000,
        showClose: true
      })
    } catch (error) {
      console.error('保存失败:', error)
      ElMessage({
        message: error.response?.data?.detail || '保存失败，请稍后重试',
        type: 'error',
        duration: 3000,
        showClose: true
      })
    } finally {
      saving.value = false
    }
  })
}

// 取消编辑
function handleCancel() {
  ElMessageBox.confirm(
    '确定要取消编辑吗？未保存的更改将丢失。',
    '确认取消',
    {
      confirmButtonText: '确定',
      cancelButtonText: '继续编辑',
      type: 'warning'
    }
  ).then(() => {
    // 恢复原始数据
    editForm.value = {
      title: courseDesign.value.title,
      requirements: courseDesign.value.requirements || '',
      content: courseDesign.value.content
    }
    editMode.value = false
  }).catch(() => {
    // 用户选择继续编辑
  })
}

// 删除课程设计
async function handleDelete() {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个课程设计吗？此操作不可恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await api.delete(`/course-designs/${route.params.id}`)
    ElMessage({
      message: '删除成功',
      type: 'success',
      duration: 2000,
      showClose: true
    })
    router.push({ name: 'CourseDesignList' })
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage({
        message: error.response?.data?.detail || '删除失败，请稍后重试',
        type: 'error',
        duration: 3000,
        showClose: true
      })
    }
  }
}

// 导出功能
function handleExport(format) {
  if (!courseDesign.value) return

  const filename = `${courseDesign.value.theme}_${courseDesign.value.grade_level}`.replace(/[/\\?%*:|"<>]/g, '-')
  
  switch (format) {
    case 'markdown':
      exportAsMarkdown(filename)
      break
    case 'txt':
      exportAsText(filename)
      break
    case 'pdf':
      exportAsPDF(filename)
      break
  }
}

// 导出为 Markdown
function exportAsMarkdown(filename) {
  const content = generateMarkdownContent()
  downloadFile(content, `${filename}.md`, 'text/markdown')
}

// 导出为文本
function exportAsText(filename) {
  const content = generateTextContent()
  downloadFile(content, `${filename}.txt`, 'text/plain')
}

// 导出为 PDF
async function exportAsPDF(filename) {
  const loadingMessage = ElMessage({
    message: '正在生成 PDF，请稍候...',
    type: 'info',
    duration: 0
  })

  try {
    // 动态导入 jspdf 和 html2canvas
    const [{ default: jsPDF }, { default: html2canvas }] = await Promise.all([
      import('jspdf'),
      import('html2canvas')
    ])

    // 获取渲染后的内容
    const contentElement = document.querySelector('.content-section .markdown-content')
    if (!contentElement) {
      throw new Error('无法找到课程内容元素')
    }

    // 创建临时容器用于 PDF 渲染
    const container = document.createElement('div')
    container.style.cssText = `
      position: absolute;
      left: -9999px;
      width: 800px;
      padding: 40px;
      background: white;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Helvetica, Arial, sans-serif;
      color: #333;
    `
    
    // 构建 PDF 内容
    container.innerHTML = `
      <div style="margin-bottom: 30px;">
        <h1 style="font-size: 28px; font-weight: 600; margin: 0 0 20px 0; color: #303133; line-height: 1.4;">
          ${escapeHtml(courseDesign.value.title)}
        </h1>
        <div style="display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px;">
          <span style="display: inline-block; padding: 6px 12px; background: #409eff; color: white; border-radius: 4px; font-size: 14px;">
            ${escapeHtml(courseDesign.value.grade_level_display || GRADE_LEVEL_LABELS[courseDesign.value.grade_level] || courseDesign.value.grade_level)}
          </span>
          <span style="display: inline-block; padding: 6px 12px; background: #67c23a; color: white; border-radius: 4px; font-size: 14px;">
            主题：${escapeHtml(courseDesign.value.theme)}
          </span>
        </div>
        <div style="font-size: 13px; color: #909399; margin-bottom: 10px;">
          创建时间：${formatDate(courseDesign.value.created_at)}
        </div>
        ${courseDesign.value.updated_at && courseDesign.value.updated_at !== courseDesign.value.created_at ? `
          <div style="font-size: 13px; color: #909399;">
            更新时间：${formatDate(courseDesign.value.updated_at)}
          </div>
        ` : ''}
      </div>
      ${courseDesign.value.requirements ? `
        <div style="margin-bottom: 25px; padding: 15px; background: #f5f7fa; border-left: 4px solid #409eff; border-radius: 4px;">
          <div style="font-size: 16px; font-weight: 600; margin-bottom: 10px; color: #606266;">课程要求</div>
          <div style="font-size: 14px; line-height: 1.8; white-space: pre-wrap; color: #303133;">
            ${escapeHtml(courseDesign.value.requirements)}
          </div>
        </div>
      ` : ''}
      <div style="border-top: 2px solid #dcdfe6; margin: 25px 0;"></div>
      <div style="margin-bottom: 15px;">
        <h2 style="font-size: 20px; font-weight: 600; margin: 0; color: #303133;">课程内容</h2>
      </div>
      <div style="font-size: 14px; line-height: 1.8; color: #303133;">
        ${contentElement.innerHTML}
      </div>
    `
    
    document.body.appendChild(container)

    // 转换为 canvas
    const canvas = await html2canvas(container, {
      scale: 2,
      useCORS: true,
      logging: false,
      backgroundColor: '#ffffff',
      windowWidth: 880,
      windowHeight: container.scrollHeight
    })

    // 移除临时容器
    document.body.removeChild(container)

    // 创建 PDF
    const pdf = new jsPDF('p', 'mm', 'a4')
    const imgData = canvas.toDataURL('image/png')
    
    // A4 尺寸
    const pdfWidth = 210
    const pdfHeight = 297
    const imgWidth = pdfWidth
    const imgHeight = (canvas.height * pdfWidth) / canvas.width
    
    // 处理分页
    let heightLeft = imgHeight
    let position = 0
    
    // 添加第一页
    pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
    heightLeft -= pdfHeight
    
    // 如果内容超过一页，添加更多页面
    while (heightLeft > 0) {
      position = heightLeft - imgHeight
      pdf.addPage()
      pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
      heightLeft -= pdfHeight
    }
    
    // 保存 PDF
    pdf.save(`${filename}.pdf`)
    
    loadingMessage.close()
    ElMessage({
      message: 'PDF 导出成功',
      type: 'success',
      duration: 2000,
      showClose: true
    })
  } catch (error) {
    console.error('PDF 导出失败:', error)
    loadingMessage.close()
    ElMessage({
      message: `PDF 导出失败：${error.message || '未知错误'}`,
      type: 'error',
      duration: 3000,
      showClose: true
    })
  }
}

// HTML 转义函数，防止 XSS
function escapeHtml(text) {
  const div = document.createElement('div')
  div.textContent = text
  return div.innerHTML
}

// 生成 Markdown 内容
function generateMarkdownContent() {
  const parts = []
  
  parts.push(`# ${courseDesign.value.title}\n\n`)
  parts.push(`**主题：** ${courseDesign.value.theme}\n`)
  parts.push(`**年级：** ${courseDesign.value.grade_level_display || GRADE_LEVEL_LABELS[courseDesign.value.grade_level]}\n`)
  parts.push(`**创建时间：** ${formatDate(courseDesign.value.created_at)}\n\n`)
  
  if (courseDesign.value.requirements) {
    parts.push(`## 课程要求\n\n${courseDesign.value.requirements}\n\n`)
  }
  
  parts.push(`## 课程内容\n\n${courseDesign.value.content}\n`)
  
  return parts.join('')
}

// 生成文本内容
function generateTextContent() {
  const parts = []
  
  parts.push(`${courseDesign.value.title}\n`)
  parts.push(`${'='.repeat(courseDesign.value.title.length)}\n\n`)
  parts.push(`主题：${courseDesign.value.theme}\n`)
  parts.push(`年级：${courseDesign.value.grade_level_display || GRADE_LEVEL_LABELS[courseDesign.value.grade_level]}\n`)
  parts.push(`创建时间：${formatDate(courseDesign.value.created_at)}\n\n`)
  
  if (courseDesign.value.requirements) {
    parts.push(`课程要求\n--------\n${courseDesign.value.requirements}\n\n`)
  }
  
  parts.push(`课程内容\n--------\n${courseDesign.value.content}\n`)
  
  return parts.join('')
}

// 下载文件
function downloadFile(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  
  ElMessage({
    message: '导出成功',
    type: 'success',
    duration: 2000,
    showClose: true
  })
}

// 打印
function handlePrint() {
  window.print()
}

// 返回
function handleBack() {
  if (editMode.value) {
    handleCancel()
  } else {
    router.push({ name: 'CourseDesignList' })
  }
}

// 格式化日期
function formatDate(dateString) {
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 监听路由查询参数，判断是否进入编辑模式
watch(() => route.query.mode, (mode) => {
  if (mode === 'edit' && courseDesign.value) {
    editMode.value = true
  }
}, { immediate: true })

onMounted(() => {
  fetchCourseDesign()
})
</script>

<style scoped>
.course-design-detail-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.detail-card {
  margin-top: 20px;
  animation: fadeIn 0.4s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.info-section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 20px 0;
  line-height: 1.4;
}

.meta-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 24px;
}

.date-info {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  color: #909399;
}

.info-item {
  margin-bottom: 20px;
}

.info-label {
  font-size: 16px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.info-content {
  font-size: 15px;
  color: #303133;
  line-height: 1.8;
  white-space: pre-wrap;
}

.action-bar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.action-bar .el-button {
  transition: all 0.3s ease;
}

.action-bar .el-button:hover {
  transform: translateY(-2px);
}

.content-section {
  margin-top: 20px;
}

.content-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 16px 0;
}

.skeleton-container {
  padding: 20px;
}

.error-state {
  padding: 40px 20px;
  text-align: center;
}

/* 打印样式 */
@media print {
  .course-design-detail-container {
    padding: 0;
  }

  .el-page-header,
  .action-bar,
  .el-divider {
    display: none !important;
  }

  .detail-card {
    border: none;
    box-shadow: none;
  }

  .section-title {
    page-break-after: avoid;
  }

  .content-section {
    page-break-inside: avoid;
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .course-design-detail-container {
    padding: 10px;
  }

  .page-title {
    font-size: 16px;
  }

  .detail-card {
    margin-top: 10px;
  }

  .section-title {
    font-size: 22px;
    margin-bottom: 16px;
  }

  .meta-info {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .info-label {
    font-size: 15px;
  }

  .info-content {
    font-size: 14px;
  }

  .action-bar {
    flex-direction: column;
    gap: 8px;
  }

  .action-bar .el-button,
  .action-bar .el-dropdown {
    width: 100%;
  }

  .action-bar .el-button {
    justify-content: center;
  }

  .content-title {
    font-size: 18px;
  }

  .skeleton-container {
    padding: 15px;
  }

  .error-state {
    padding: 30px 15px;
  }
}

@media (max-width: 480px) {
  .course-design-detail-container {
    padding: 8px;
  }

  .section-title {
    font-size: 20px;
  }

  .meta-info .el-tag {
    font-size: 12px;
  }

  .date-info {
    font-size: 12px;
  }
}
</style>
