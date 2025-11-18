<template>
  <div class="poetry-selector">
    <!-- 筛选器 -->
    <div class="filter-section">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-select
            v-model="gradeFilter"
            placeholder="选择年级"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="全部年级" value="" />
            <el-option
              v-for="(label, value) in GRADE_LEVEL_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-col>
        <el-col :span="12">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索诗词标题或作者"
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

    <!-- 已选诗词 -->
    <div v-if="localSelectedPoetries.length > 0" class="selected-section">
      <div class="section-header">
        <span class="section-title">已选诗词 ({{ localSelectedPoetries.length }})</span>
        <el-button size="small" text @click="handleClearAll">清空</el-button>
      </div>
      <div class="selected-tags">
        <el-tag
          v-for="poetry in localSelectedPoetries"
          :key="poetry.id"
          closable
          @close="handleRemovePoetry(poetry)"
          size="large"
          type="primary"
        >
          {{ poetry.title }} - {{ poetry.author }}
        </el-tag>
      </div>
    </div>

    <!-- 诗词列表 -->
    <div v-loading="loading" class="poetry-list">
      <el-empty v-if="!loading && poetries.length === 0" description="暂无诗词" />

      <div v-else class="poetry-grid">
        <div
          v-for="poetry in poetries"
          :key="poetry.id"
          class="poetry-card"
          :class="{ 'selected': isSelected(poetry.id) }"
          @click="handleToggleSelection(poetry)"
        >
          <div class="poetry-header">
            <el-checkbox
              v-if="quizType === 'comprehensive'"
              :model-value="isSelected(poetry.id)"
              @change="() => handleToggleSelection(poetry)"
              @click.stop
            />
            <el-radio
              v-else
              :model-value="isSelected(poetry.id)"
              :value="true"
              @change="() => handleToggleSelection(poetry)"
              @click.stop
            />
            <el-tag v-if="poetry.grade_level" size="small" type="info">
              {{ GRADE_LEVEL_LABELS[poetry.grade_level] }}
            </el-tag>
          </div>

          <div class="poetry-content">
            <h4 class="poetry-title">{{ poetry.title }}</h4>
            <p class="poetry-author">{{ poetry.author }} · {{ poetry.dynasty }}</p>
            <div v-if="poetry.content" class="poetry-preview">
              {{ poetry.content.substring(0, 50) }}{{ poetry.content.length > 50 ? '...' : '' }}
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-container">
        <el-pagination
          :current-page="currentPage"
          :page-size="pageSize"
          :page-sizes="[12, 24, 48]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { debounce } from 'lodash-es'
import { GRADE_LEVEL_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const props = defineProps({
  quizType: {
    type: String,
    required: true,
    validator: (value) => ['single', 'comprehensive'].includes(value)
  },
  selectedPoetries: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:selectedPoetries'])

const loading = ref(false)
const poetries = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)
const gradeFilter = ref('')
const searchKeyword = ref('')

// 本地选中的诗词
const localSelectedPoetries = ref([...props.selectedPoetries])

// 监听 props 变化
watch(() => props.selectedPoetries, (newValue) => {
  // 只有当数据真正不同时才更新，避免循环
  if (JSON.stringify(newValue) !== JSON.stringify(localSelectedPoetries.value)) {
    localSelectedPoetries.value = [...newValue]
  }
}, { deep: true })

// 监听本地选中变化，通知父组件
watch(localSelectedPoetries, (newValue) => {
  // 只有当数据真正不同时才 emit，避免循环
  if (JSON.stringify(newValue) !== JSON.stringify(props.selectedPoetries)) {
    emit('update:selectedPoetries', newValue)
  }
}, { deep: true })

// 监听测验类型变化
watch(() => props.quizType, (newType) => {
  // 如果切换到单首诗词模式，只保留第一个
  if (newType === 'single' && localSelectedPoetries.value.length > 1) {
    localSelectedPoetries.value = [localSelectedPoetries.value[0]]
  }
})

// 获取诗词列表
async function fetchPoetries() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }

    if (gradeFilter.value) params.grade_level = gradeFilter.value
    if (searchKeyword.value) params.keyword = searchKeyword.value

    const response = await api.get('/poetry', { params })
    poetries.value = response.data.items || []
    total.value = response.data.total || 0
  } catch (error) {
    ElMessage.error('获取诗词列表失败')
  } finally {
    loading.value = false
  }
}

// 筛选变化处理
function handleFilterChange() {
  currentPage.value = 1
  fetchPoetries()
}

// 搜索输入处理（防抖）
const handleSearchInput = debounce(() => {
  handleFilterChange()
}, 500)

// 分页变化
function handlePageChange(page) {
  currentPage.value = page
  fetchPoetries()
}

function handleSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchPoetries()
}

// 选择相关方法
function isSelected(poetryId) {
  return localSelectedPoetries.value.some(p => p.id === poetryId)
}

function handleToggleSelection(poetry) {
  const index = localSelectedPoetries.value.findIndex(p => p.id === poetry.id)
  
  if (index > -1) {
    // 取消选择
    localSelectedPoetries.value.splice(index, 1)
  } else {
    // 添加选择
    if (props.quizType === 'single') {
      // 单首诗词模式，替换现有选择
      localSelectedPoetries.value = [poetry]
    } else {
      // 综合测验模式，添加到列表
      localSelectedPoetries.value.push(poetry)
    }
  }
}

function handleRemovePoetry(poetry) {
  const index = localSelectedPoetries.value.findIndex(p => p.id === poetry.id)
  if (index > -1) {
    localSelectedPoetries.value.splice(index, 1)
  }
}

function handleClearAll() {
  localSelectedPoetries.value = []
}

onMounted(() => {
  fetchPoetries()
})
</script>

<style scoped>
.poetry-selector {
  width: 100%;
}

.filter-section {
  margin-bottom: 20px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
}

.selected-section {
  margin-bottom: 20px;
  padding: 15px;
  background: #f0f8ff;
  border: 1px solid #b3d8ff;
  border-radius: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #333;
}

.selected-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.poetry-list {
  min-height: 400px;
}

.poetry-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.poetry-card {
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
  cursor: pointer;
  transition: all 0.3s;
  background: #fff;
}

.poetry-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.poetry-card.selected {
  border-color: #409eff;
  background: #f0f8ff;
}

.poetry-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
}

.poetry-content {
  padding-left: 30px;
}

.poetry-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 8px;
}

.poetry-author {
  font-size: 14px;
  color: #666;
  margin-bottom: 10px;
}

.poetry-preview {
  font-size: 13px;
  color: #999;
  line-height: 1.6;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

@media (max-width: 768px) {
  .filter-section .el-row {
    flex-direction: column;
    gap: 15px;
  }
  
  .poetry-grid {
    grid-template-columns: 1fr;
  }
}
</style>
