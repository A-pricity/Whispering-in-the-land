<template>
  <div class="poetry-list-container">
    <div class="page-header">
      <div>
        <h1>诗词库</h1>
        <p class="subtitle">管理您的古诗词资源，支持搜索、筛选和分类</p>
      </div>
      <el-button 
        v-if="isTeacher || isAdmin" 
        type="primary" 
        @click="handleCreate"
      >
        <el-icon><Plus /></el-icon>
        添加诗词
      </el-button>
    </div>

    <!-- 搜索和筛选 -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="搜索">
          <el-input
            v-model="searchForm.search"
            placeholder="标题、作者或朝代"
            clearable
            style="width: 250px"
            @clear="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="学段">
          <el-select
            v-model="searchForm.grade_level"
            placeholder="全部学段"
            clearable
            style="width: 150px"
            @change="handleSearch"
          >
            <el-option
              v-for="(label, value) in GRADE_LEVEL_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="作者">
          <el-input
            v-model="searchForm.author"
            placeholder="作者名称"
            clearable
            style="width: 150px"
            @clear="handleSearch"
          />
        </el-form-item>

        <el-form-item label="朝代">
          <el-input
            v-model="searchForm.dynasty"
            placeholder="朝代"
            clearable
            style="width: 150px"
            @clear="handleSearch"
          />
        </el-form-item>

        <el-form-item label="教材版本">
          <el-input
            v-model="searchForm.textbook_version"
            placeholder="教材版本"
            clearable
            style="width: 150px"
            @clear="handleSearch"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>

      <div class="filter-options">
        <el-checkbox v-model="searchForm.my_poetry_only" @change="handleSearch">
          仅显示我的诗词
        </el-checkbox>
      </div>
    </el-card>

    <!-- 诗词列表 -->
    <el-card v-loading="loading" class="poetry-card">
      <el-empty v-if="!loading && poetryList.length === 0" description="暂无诗词">
        <el-button v-if="isTeacher || isAdmin" type="primary" @click="handleCreate">
          添加第一首诗词
        </el-button>
      </el-empty>

      <div v-else class="poetry-list">
        <div
          v-for="poetry in poetryList"
          :key="poetry.id"
          class="poetry-item"
          @click="handleViewDetail(poetry.id)"
        >
          <div class="poetry-header">
            <div class="poetry-title-section">
              <h3 class="poetry-title">{{ poetry.title }}</h3>
              <div class="poetry-meta">
                <el-tag size="small" type="info">{{ poetry.dynasty || '未知' }}</el-tag>
                <span class="poetry-author">{{ poetry.author }}</span>
                <el-tag v-if="poetry.grade_level" size="small">
                  {{ GRADE_LEVEL_LABELS[poetry.grade_level] }}
                </el-tag>
                <el-tag v-if="poetry.textbook_version" size="small" type="success">
                  {{ poetry.textbook_version }}
                </el-tag>
              </div>
            </div>
            <div class="poetry-actions" @click.stop>
              <el-button
                type="primary"
                text
                @click="handleViewDetail(poetry.id)"
              >
                查看详情
              </el-button>
              <el-button
                v-if="isTeacher || isAdmin"
                type="warning"
                text
                @click="handleEdit(poetry)"
              >
                编辑
              </el-button>
              <el-button
                v-if="isTeacher || isAdmin"
                type="danger"
                text
                @click="handleDelete(poetry)"
              >
                删除
              </el-button>
            </div>
          </div>
          <div class="poetry-content">
            {{ truncateContent(poetry.content) }}
          </div>
          <div class="poetry-footer">
            <span class="poetry-date">
              创建于 {{ formatDate(poetry.created_at) }}
            </span>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-container">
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
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, RefreshLeft } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { GRADE_LEVEL_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const poetryList = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

const isTeacher = computed(() => authStore.isTeacher)
const isAdmin = computed(() => authStore.isAdmin)

// 搜索表单
const searchForm = reactive({
  search: '',
  grade_level: null,
  author: '',
  dynasty: '',
  textbook_version: '',
  my_poetry_only: false
})

// 获取诗词列表
async function fetchPoetryList() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      my_poetry_only: searchForm.my_poetry_only
    }

    // 添加搜索条件
    if (searchForm.search) params.search = searchForm.search
    if (searchForm.grade_level) params.grade_level = searchForm.grade_level
    if (searchForm.author) params.author = searchForm.author
    if (searchForm.dynasty) params.dynasty = searchForm.dynasty
    if (searchForm.textbook_version) params.textbook_version = searchForm.textbook_version

    const response = await api.get('/poetry', { params })
    poetryList.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取诗词列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
function handleSearch() {
  currentPage.value = 1
  fetchPoetryList()
}

// 重置搜索
function handleReset() {
  searchForm.search = ''
  searchForm.grade_level = null
  searchForm.author = ''
  searchForm.dynasty = ''
  searchForm.textbook_version = ''
  searchForm.my_poetry_only = false
  handleSearch()
}

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  fetchPoetryList()
}

// 每页数量变化
function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchPoetryList()
}

// 创建诗词
function handleCreate() {
  router.push({ name: 'PoetryCreate' })
}

// 查看详情
function handleViewDetail(poetryId) {
  router.push({ name: 'PoetryDetail', params: { id: poetryId } })
}

// 编辑诗词
function handleEdit(poetry) {
  router.push({ name: 'PoetryEdit', params: { id: poetry.id } })
}

// 删除诗词
async function handleDelete(poetry) {
  try {
    await ElMessageBox.confirm(
      `确定要删除诗词《${poetry.title}》吗？删除后将同时删除关联的教学材料和练习题，此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    try {
      await api.delete(`/poetry/${poetry.id}`)
      ElMessage.success('诗词删除成功')
      fetchPoetryList()
    } catch (error) {
      // 错误已在拦截器中处理
    }
  } catch {
    // 用户取消
  }
}

// 截断内容
function truncateContent(content, maxLength = 100) {
  if (!content) return ''
  if (content.length <= maxLength) return content
  return content.substring(0, maxLength) + '...'
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

onMounted(() => {
  fetchPoetryList()
})
</script>

<style scoped>
.poetry-list-container {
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

.search-card {
  margin-bottom: 20px;
}

.search-form {
  margin-bottom: 10px;
}

.filter-options {
  padding-top: 10px;
  border-top: 1px solid #eee;
}

.poetry-card {
  min-height: 400px;
}

.poetry-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.poetry-item {
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.poetry-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
  transform: translateY(-2px);
}

.poetry-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.poetry-title-section {
  flex: 1;
}

.poetry-title {
  font-size: 20px;
  font-weight: 600;
  color: #333;
  margin: 0 0 8px 0;
}

.poetry-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.poetry-author {
  font-size: 14px;
  color: #666;
}

.poetry-actions {
  display: flex;
  gap: 8px;
}

.poetry-content {
  font-size: 15px;
  line-height: 1.8;
  color: #555;
  margin-bottom: 12px;
  white-space: pre-wrap;
}

.poetry-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #eee;
}

.poetry-date {
  font-size: 13px;
  color: #999;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

@media (max-width: 768px) {
  .poetry-list-container {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .search-form {
    display: flex;
    flex-direction: column;
  }

  .poetry-header {
    flex-direction: column;
    gap: 10px;
  }

  .poetry-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
