<template>
  <div class="course-design-list-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">课程设计管理</span>
      </template>
    </el-page-header>

    <!-- 筛选和操作栏 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="filters">
        <el-form-item label="搜索">
          <el-input
            v-model="filters.search"
            placeholder="按主题搜索"
            clearable
            style="width: 200px"
            @input="handleSearchInput"
            @keyup.enter="handleFilter"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="年级">
          <el-select
            v-model="filters.grade"
            placeholder="全部年级"
            clearable
            style="width: 150px"
            @change="handleFilter"
          >
            <el-option
              v-for="(label, value) in GRADE_LEVEL_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="排序">
          <el-select
            v-model="filters.sort"
            style="width: 150px"
            @change="handleFilter"
          >
            <el-option label="最新创建" value="created_at_desc" />
            <el-option label="最早创建" value="created_at_asc" />
            <el-option label="主题 A-Z" value="theme_asc" />
            <el-option label="主题 Z-A" value="theme_desc" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>

      <div class="action-bar">
        <el-button type="primary" @click="goToGenerate">
          <el-icon><Plus /></el-icon>
          生成课程设计
        </el-button>
        <el-button @click="createManual">
          <el-icon><Edit /></el-icon>
          手动创建
        </el-button>
      </div>
    </el-card>

    <!-- 课程设计列表 -->
    <el-card class="list-card">
      <!-- 骨架屏 -->
      <div v-if="loading" class="course-design-grid">
        <SkeletonCard v-for="i in pageSize" :key="i" />
      </div>

      <!-- 空状态 -->
      <div v-else-if="courseDesigns.length === 0" class="empty-state">
        <el-empty :description="filters.search || filters.grade ? '未找到匹配的课程设计' : '暂无课程设计'">
          <template #image>
            <el-icon :size="100" color="#909399">
              <Document />
            </el-icon>
          </template>
          <div class="empty-actions">
            <el-button type="primary" @click="goToGenerate">
              <el-icon><Plus /></el-icon>
              立即生成
            </el-button>
            <el-button v-if="filters.search || filters.grade" @click="handleReset">
              <el-icon><Refresh /></el-icon>
              清除筛选
            </el-button>
          </div>
        </el-empty>
      </div>

      <!-- 课程设计列表 -->
      <div v-else class="course-design-grid">
        <el-card
          v-for="design in courseDesigns"
          :key="design.id"
          shadow="hover"
          class="design-card"
        >
          <template #header>
            <div class="card-header">
              <div class="header-info">
                <h3 class="design-title">{{ design.title }}</h3>
                <div class="design-meta">
                  <el-tag size="small" type="primary">
                    {{ design.grade_level_display || GRADE_LEVEL_LABELS[design.grade_level] || design.grade_level }}
                  </el-tag>
                  <el-tag size="small" type="success">
                    {{ design.theme }}
                  </el-tag>
                </div>
              </div>
            </div>
          </template>

          <div class="card-content">
            <div class="design-preview">
              <div class="label">内容预览：</div>
              <div class="content">{{ design.content_preview || truncateText(design.content, 150) }}</div>
            </div>

            <div class="design-date">
              <el-icon><Clock /></el-icon>
              <span>{{ formatDate(design.created_at) }}</span>
            </div>
          </div>

          <div class="card-actions">
            <el-button size="small" @click="viewDesign(design.id)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button size="small" type="primary" @click="editDesign(design.id)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button size="small" type="danger" @click="deleteDesign(design.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 分页 -->
      <el-pagination
        v-if="total > 0"
        :current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        :page-sizes="[12, 24, 48]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
        class="pagination"
      />
    </el-card>

    <!-- 手动创建对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建课程设计"
      width="800px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        :rules="createRules"
        label-width="100px"
      >
        <el-form-item label="课程主题" prop="theme">
          <el-input
            v-model="createForm.theme"
            placeholder="请输入课程主题"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="适用年级" prop="grade_level">
          <el-select
            v-model="createForm.grade_level"
            placeholder="请选择年级"
            style="width: 100%"
          >
            <el-option
              v-for="(label, value) in GRADE_LEVEL_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="课时数" prop="class_hours">
          <el-input-number
            v-model="createForm.class_hours"
            :min="1"
            :max="10"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="教学目标">
          <el-input
            v-model="createForm.objectives"
            type="textarea"
            :rows="3"
            placeholder="请输入教学目标（可选）"
          />
        </el-form-item>

        <el-form-item label="重点难点">
          <el-input
            v-model="createForm.key_points"
            type="textarea"
            :rows="3"
            placeholder="请输入重点难点（可选）"
          />
        </el-form-item>

        <el-form-item label="课程内容" prop="content">
          <el-input
            v-model="createForm.content"
            type="textarea"
            :rows="10"
            placeholder="请输入课程内容（支持Markdown格式）"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Edit,
  Delete,
  View,
  Clock,
  Document
} from '@element-plus/icons-vue'
import { GRADE_LEVEL_LABELS } from '@/utils/constants'
import SkeletonCard from '@/components/SkeletonCard.vue'
import api from '@/utils/api'
import cacheManager from '@/utils/cache'
import { debounce } from '@/utils/debounce'

const router = useRouter()

// 筛选条件
const filters = ref({
  search: '',
  grade: '',
  sort: 'created_at_desc'
})

// 列表数据
const courseDesigns = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(12)
const total = ref(0)

// 创建对话框
const createDialogVisible = ref(false)
const creating = ref(false)
const createFormRef = ref(null)
const createForm = ref({
  theme: '',
  grade_level: '',
  class_hours: 2,
  objectives: '',
  key_points: '',
  content: ''
})

// 表单验证规则
const createRules = {
  theme: [
    { required: true, message: '请输入课程主题', trigger: 'blur' }
  ],
  grade_level: [
    { required: true, message: '请选择适用年级', trigger: 'change' }
  ],
  content: [
    { required: true, message: '请输入课程内容', trigger: 'blur' }
  ]
}

// 生成缓存键
function getCacheKey() {
  const params = {
    page: currentPage.value,
    pageSize: pageSize.value,
    search: filters.value.search,
    grade: filters.value.grade,
    sort: filters.value.sort
  }
  return `course-designs:${JSON.stringify(params)}`
}

// 获取课程设计列表
async function fetchCourseDesigns(useCache = true) {
  loading.value = true
  
  try {
    // 尝试从缓存获取
    const cacheKey = getCacheKey()
    if (useCache) {
      const cachedData = cacheManager.get(cacheKey)
      if (cachedData) {
        courseDesigns.value = cachedData.items
        total.value = cachedData.total
        loading.value = false
        return
      }
    }

    const params = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }

    // 添加搜索参数
    if (filters.value.search) {
      params.search = filters.value.search
    }

    // 添加年级筛选
    if (filters.value.grade) {
      params.grade = filters.value.grade
    }

    // 添加排序参数
    // 格式: created_at_desc, created_at_asc, theme_asc, theme_desc
    const sortParts = filters.value.sort.split('_')
    if (sortParts.length === 3 && sortParts[0] === 'created' && sortParts[1] === 'at') {
      // created_at_desc 或 created_at_asc
      params.sort = 'created_at'
      params.order = sortParts[2] // desc 或 asc
    } else if (sortParts.length === 2) {
      // theme_asc 或 theme_desc
      params.sort = sortParts[0]
      params.order = sortParts[1]
    } else {
      // 默认值
      params.sort = 'created_at'
      params.order = 'desc'
    }

    const response = await api.get('/course-designs', { params })
    
    // 处理响应数据
    let items, totalCount
    if (Array.isArray(response.data)) {
      items = response.data
      totalCount = response.data.length
    } else {
      items = response.data.items || []
      totalCount = response.data.total || items.length
    }
    
    courseDesigns.value = items
    total.value = totalCount
    
    // 缓存结果（5分钟）
    cacheManager.set(cacheKey, { items, total: totalCount }, 5 * 60 * 1000)
  } catch (error) {
    console.error('获取课程设计列表失败:', error)
    ElMessage({
      message: error.response?.data?.detail || '获取课程设计列表失败，请稍后重试',
      type: 'error',
      duration: 3000,
      showClose: true
    })
    courseDesigns.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// 创建防抖的搜索函数
const debouncedFetch = debounce(() => {
  fetchCourseDesigns(false) // 搜索时不使用缓存
}, 500)

// 处理搜索输入 - 使用防抖
function handleSearchInput() {
  currentPage.value = 1
  debouncedFetch()
}

// 筛选
function handleFilter() {
  currentPage.value = 1
  fetchCourseDesigns(false)
}

// 重置
function handleReset() {
  filters.value = {
    search: '',
    grade: '',
    sort: 'created_at_desc'
  }
  currentPage.value = 1
  fetchCourseDesigns()
}

// 分页
function handlePageChange(page) {
  currentPage.value = page
  fetchCourseDesigns()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchCourseDesigns()
}

// 查看课程设计
function viewDesign(id) {
  router.push({ name: 'CourseDesignDetail', params: { id } })
}

// 编辑课程设计
function editDesign(id) {
  router.push({ name: 'CourseDesignDetail', params: { id }, query: { mode: 'edit' } })
}

// 删除课程设计
async function deleteDesign(id) {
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

    await api.delete(`/course-designs/${id}`)
    
    // 清除相关缓存
    cacheManager.clear()
    
    ElMessage({
      message: '删除成功',
      type: 'success',
      duration: 2000,
      showClose: true
    })
    fetchCourseDesigns(false)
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

// 跳转到生成页面
function goToGenerate() {
  router.push({ name: 'CourseDesignGenerate' })
}

// 打开手动创建对话框
function createManual() {
  createForm.value = {
    theme: '',
    grade_level: '',
    class_hours: 2,
    objectives: '',
    key_points: '',
    content: ''
  }
  createDialogVisible.value = true
}

// 创建课程设计
async function handleCreate() {
  if (!createFormRef.value) return

  await createFormRef.value.validate(async (valid) => {
    if (!valid) return

    creating.value = true
    try {
      const response = await api.post('/course-designs/manual', createForm.value)
      
      ElMessage({
        message: '创建成功',
        type: 'success',
        duration: 2000,
        showClose: true
      })
      createDialogVisible.value = false
      
      // 跳转到详情页面
      router.push({ name: 'CourseDesignDetail', params: { id: response.data.id } })
    } catch (error) {
      console.error('创建失败:', error)
      ElMessage({
        message: error.response?.data?.detail || '创建失败，请检查输入并重试',
        type: 'error',
        duration: 3000,
        showClose: true
      })
    } finally {
      creating.value = false
    }
  })
}

// 返回
function handleBack() {
  router.back()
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

// 截断文本
function truncateText(text, maxLength) {
  if (!text) return ''
  return text.length > maxLength ? text.substring(0, maxLength) + '...' : text
}

onMounted(() => {
  fetchCourseDesigns()
})
</script>

<style scoped>
.course-design-list-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.filter-card {
  margin-top: 20px;
  transition: all 0.3s ease;
}

.action-bar {
  margin-top: 15px;
  display: flex;
  gap: 10px;
}

.list-card {
  margin-top: 20px;
  transition: all 0.3s ease;
}

.empty-state {
  padding: 60px 20px;
  text-align: center;
}

.empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 16px;
}

.course-design-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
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

.design-card {
  height: 100%;
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
  cursor: pointer;
}

.design-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
}

.design-card:active {
  transform: translateY(-2px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.header-info {
  flex: 1;
}

.design-title {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 10px 0;
  color: #303133;
  line-height: 1.4;
}

.design-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.card-content {
  flex: 1;
  padding: 10px 0;
}

.design-preview {
  margin-bottom: 12px;
}

.label {
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 4px;
}

.content {
  font-size: 14px;
  color: #909399;
  line-height: 1.6;
}

.design-date {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #909399;
  margin-top: 12px;
}

.card-actions {
  display: flex;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .course-design-grid {
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  }
}

@media (max-width: 768px) {
  .course-design-list-container {
    padding: 10px;
  }

  .page-title {
    font-size: 16px;
  }

  .filter-card {
    margin-top: 10px;
  }

  .filter-card :deep(.el-form) {
    display: flex;
    flex-direction: column;
  }

  .filter-card :deep(.el-form-item) {
    margin-right: 0;
    margin-bottom: 12px;
  }

  .filter-card :deep(.el-input),
  .filter-card :deep(.el-select) {
    width: 100% !important;
  }

  .action-bar {
    flex-direction: column;
  }

  .action-bar .el-button {
    width: 100%;
  }

  .course-design-grid {
    grid-template-columns: 1fr;
    gap: 15px;
  }

  .design-card {
    margin-bottom: 0;
  }

  .card-actions {
    flex-wrap: wrap;
  }

  .card-actions .el-button {
    flex: 1;
    min-width: 80px;
  }

  .pagination {
    margin-top: 15px;
  }

  .pagination :deep(.el-pagination) {
    justify-content: center;
  }

  .pagination :deep(.el-pagination__sizes),
  .pagination :deep(.el-pagination__jump) {
    display: none;
  }
}

@media (max-width: 480px) {
  .course-design-list-container {
    padding: 8px;
  }

  .design-title {
    font-size: 15px;
  }

  .card-actions {
    flex-direction: column;
  }

  .card-actions .el-button {
    width: 100%;
  }
}
</style>
