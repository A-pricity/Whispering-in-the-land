<template>
  <div class="image-gallery">
    <!-- 筛选器和工具栏 -->
    <div class="gallery-toolbar">
      <div class="filters-section">
        <!-- 生成类型筛选 -->
        <el-select
          v-model="filters.generation_type"
          placeholder="生成类型"
          clearable
          size="default"
          style="width: 140px"
          @change="handleFilterChange"
        >
          <el-option label="全部类型" value="" />
          <el-option label="教学用图" value="teacher_teaching" />
          <el-option label="学生创作" value="student_creative" />
          <el-option label="知识融合" value="knowledge_fusion" />
        </el-select>

        <!-- 艺术风格筛选 -->
        <el-select
          v-model="filters.style"
          placeholder="艺术风格"
          clearable
          size="default"
          style="width: 140px"
          @change="handleFilterChange"
        >
          <el-option label="全部风格" value="" />
          <el-option label="水墨画" value="ink_wash" />
          <el-option label="工笔画" value="gongbi" />
          <el-option label="油画" value="oil_painting" />
          <el-option label="现代插画" value="modern_illustration" />
          <el-option label="水彩画" value="watercolor" />
        </el-select>

        <!-- 日期范围筛选 -->
        <el-date-picker
          v-model="filters.date_range"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          size="default"
          style="width: 240px"
          @change="handleFilterChange"
        />

        <!-- 诗词筛选 -->
        <el-select
          v-model="filters.poetry_id"
          placeholder="选择诗词"
          clearable
          filterable
          size="default"
          style="width: 180px"
          @change="handleFilterChange"
        >
          <el-option label="全部诗词" value="" />
          <el-option
            v-for="poetry in poetryList"
            :key="poetry.id"
            :label="`${poetry.title} - ${poetry.author}`"
            :value="poetry.id"
          />
        </el-select>
      </div>

      <div class="toolbar-actions">
        <!-- 视图切换 -->
        <el-radio-group v-model="viewMode" size="default" @change="handleViewModeChange">
          <el-radio-button label="grid">
            <el-icon><Grid /></el-icon>
          </el-radio-button>
          <el-radio-button label="list">
            <el-icon><List /></el-icon>
          </el-radio-button>
        </el-radio-group>

        <!-- 排序 -->
        <el-select
          v-model="sortBy"
          size="default"
          style="width: 140px"
          @change="handleSortChange"
        >
          <el-option label="创建时间" value="created_at" />
          <el-option label="浏览次数" value="view_count" />
          <el-option label="诗词标题" value="poetry_title" />
        </el-select>

        <el-button
          :type="sortOrder === 'desc' ? 'primary' : 'default'"
          size="default"
          @click="toggleSortOrder"
        >
          <el-icon>
            <component :is="sortOrder === 'desc' ? 'SortDown' : 'SortUp'" />
          </el-icon>
        </el-button>

        <!-- 刷新按钮 -->
        <el-button size="default" @click="handleRefresh" :loading="loading">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 统计信息 -->
    <div v-if="!loading && images.length > 0" class="gallery-stats">
      <span class="stats-text">
        共找到 {{ total }} 张图像
        <span v-if="hasActiveFilters" class="filter-indicator">
          （已筛选）
          <el-button type="text" size="small" @click="clearFilters">
            清除筛选
          </el-button>
        </span>
      </span>
    </div>

    <!-- 图像网格/列表 -->
    <div class="gallery-content">
      <!-- 加载状态 -->
      <div v-if="loading" class="loading-container">
        <div class="skeleton-grid" :class="{ 'skeleton-list': viewMode === 'list' }">
          <el-skeleton
            v-for="i in 12"
            :key="i"
            animated
            :loading="true"
          >
            <template #template>
              <div class="skeleton-item" :class="{ 'skeleton-item-list': viewMode === 'list' }">
                <el-skeleton-item variant="image" class="skeleton-image" />
                <div class="skeleton-content">
                  <el-skeleton-item variant="h3" style="width: 80%" />
                  <el-skeleton-item variant="text" style="width: 60%" />
                  <el-skeleton-item variant="text" style="width: 40%" />
                </div>
              </div>
            </template>
          </el-skeleton>
        </div>
      </div>

      <!-- 图像网格视图 -->
      <div
        v-else-if="viewMode === 'grid' && images.length > 0"
        class="images-grid"
        :class="{ 'grid-dense': gridSize === 'small' }"
      >
        <div
          v-for="image in images"
          :key="image.id"
          class="grid-item"
          @click="handleImageClick(image)"
        >
          <div class="grid-image-container">
            <img
              :src="image.image_url"
              :alt="image.title || '诗词意境图像'"
              class="grid-image"
              @error="handleImageError"
            />
            
            <!-- 图像信息遮罩 -->
            <div class="grid-overlay">
              <div class="overlay-content">
                <h4 class="image-title">
                  {{ image.title || image.poetry?.title || '未命名' }}
                </h4>
                <div class="image-tags">
                  <el-tag size="small" :type="getGenerationTypeColor(image.generation_type)">
                    {{ getGenerationTypeLabel(image.generation_type) }}
                  </el-tag>
                  <el-tag size="small" effect="plain">
                    {{ getStyleLabel(image.style) }}
                  </el-tag>
                </div>
                <div class="image-stats">
                  <span><el-icon><View /></el-icon> {{ image.view_count || 0 }}</span>
                  <span>{{ formatTime(image.created_at) }}</span>
                </div>
              </div>
              
              <!-- 快速操作按钮 -->
              <div class="quick-actions">
                <el-button
                  type="primary"
                  circle
                  size="small"
                  @click.stop="handlePreview(image)"
                >
                  <el-icon><ZoomIn /></el-icon>
                </el-button>
                <el-button
                  circle
                  size="small"
                  @click.stop="handleDownload(image)"
                >
                  <el-icon><Download /></el-icon>
                </el-button>
                <el-button
                  v-if="canEdit(image)"
                  circle
                  size="small"
                  @click.stop="handleEdit(image)"
                >
                  <el-icon><Edit /></el-icon>
                </el-button>
              </div>
            </div>

            <!-- 版本标识 -->
            <div v-if="image.version > 1" class="version-indicator">
              v{{ image.version }}
            </div>

            <!-- 分享标识 -->
            <div v-if="image.is_shared_to_class" class="shared-indicator">
              <el-icon><Share /></el-icon>
            </div>
          </div>
        </div>
      </div>

      <!-- 图像列表视图 -->
      <div
        v-else-if="viewMode === 'list' && images.length > 0"
        class="images-list"
      >
        <div
          v-for="image in images"
          :key="image.id"
          class="list-item"
          @click="handleImageClick(image)"
        >
          <div class="list-image-container">
            <img
              :src="image.image_url"
              :alt="image.title || '诗词意境图像'"
              class="list-image"
              @error="handleImageError"
            />
          </div>
          
          <div class="list-content">
            <div class="list-header">
              <h4 class="list-title">
                {{ image.title || image.poetry?.title || '未命名图像' }}
              </h4>
              <div class="list-meta">
                <el-tag size="small" :type="getGenerationTypeColor(image.generation_type)">
                  {{ getGenerationTypeLabel(image.generation_type) }}
                </el-tag>
                <el-tag size="small" effect="plain">
                  {{ getStyleLabel(image.style) }}
                </el-tag>
                <span v-if="image.version > 1" class="version-text">v{{ image.version }}</span>
              </div>
            </div>
            
            <div v-if="image.user_description" class="list-description">
              {{ image.user_description }}
            </div>
            
            <div v-if="image.knowledge_points && image.knowledge_points.length > 0" class="list-knowledge">
              <span class="knowledge-label">知识点：</span>
              <el-tag
                v-for="point in image.knowledge_points.slice(0, 3)"
                :key="point"
                size="small"
                type="success"
                effect="light"
              >
                {{ point }}
              </el-tag>
              <span v-if="image.knowledge_points.length > 3" class="more-tags">
                +{{ image.knowledge_points.length - 3 }}
              </span>
            </div>
            
            <div class="list-footer">
              <div class="list-stats">
                <span><el-icon><View /></el-icon> {{ image.view_count || 0 }}</span>
                <span><el-icon><Clock /></el-icon> {{ formatTime(image.created_at) }}</span>
                <span v-if="image.is_shared_to_class">
                  <el-icon><Share /></el-icon> 已分享
                </span>
              </div>
              
              <div class="list-actions">
                <el-button size="small" @click.stop="handlePreview(image)">
                  预览
                </el-button>
                <el-button size="small" @click.stop="handleDownload(image)">
                  下载
                </el-button>
                <el-dropdown
                  v-if="canEdit(image)"
                  @command="(cmd) => handleListAction(cmd, image)"
                  @click.stop
                >
                  <el-button size="small">
                    更多<el-icon class="el-icon--right"><ArrowDown /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="edit">编辑</el-dropdown-item>
                      <el-dropdown-item command="regenerate">重新生成</el-dropdown-item>
                      <el-dropdown-item command="versions">版本历史</el-dropdown-item>
                      <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else-if="!loading" class="empty-state">
        <el-empty :description="emptyDescription">
          <template #image>
            <el-icon size="80" color="#c0c4cc">
              <component :is="hasActiveFilters ? 'Search' : 'Picture'" />
            </el-icon>
          </template>
          <div class="empty-actions">
            <el-button v-if="hasActiveFilters" type="primary" @click="clearFilters">
              清除筛选条件
            </el-button>
            <el-button v-else type="primary" @click="goToGeneration">
              开始生成图像
            </el-button>
          </div>
        </el-empty>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="!loading && images.length > 0" class="gallery-pagination">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[12, 24, 48, 96]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handlePageSizeChange"
        @current-change="handlePageChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Grid,
  List,
  SortDown,
  SortUp,
  Refresh,
  View,
  ZoomIn,
  Download,
  Edit,
  Share,
  Clock,
  ArrowDown,
  Search,
  Picture
} from '@element-plus/icons-vue'
import api from '@/utils/api'

const props = defineProps({
  poetryId: {
    type: String,
    default: ''
  },
  currentUser: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits([
  'image-click',
  'preview',
  'download',
  'edit',
  'regenerate',
  'view-versions',
  'delete'
])

const router = useRouter()

// 组件状态
const loading = ref(false)
const images = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(24)
const poetryList = ref([])

// 视图和筛选状态
const viewMode = ref('grid')
const gridSize = ref('medium')
const sortBy = ref('created_at')
const sortOrder = ref('desc')

const filters = ref({
  generation_type: '',
  style: '',
  date_range: null,
  poetry_id: props.poetryId || ''
})

// 计算属性
const hasActiveFilters = computed(() => {
  return filters.value.generation_type ||
         filters.value.style ||
         filters.value.date_range ||
         (filters.value.poetry_id && filters.value.poetry_id !== props.poetryId)
})

const emptyDescription = computed(() => {
  if (hasActiveFilters.value) {
    return '没有找到符合条件的图像'
  }
  return '还没有生成任何图像'
})

// 方法
async function fetchImages() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      sort_by: sortBy.value,
      sort_order: sortOrder.value
    }

    // 添加筛选条件
    if (filters.value.generation_type) {
      params.generation_type = filters.value.generation_type
    }
    if (filters.value.style) {
      params.style = filters.value.style
    }
    if (filters.value.poetry_id) {
      params.poetry_id = filters.value.poetry_id
    }
    if (filters.value.date_range && filters.value.date_range.length === 2) {
      params.start_date = filters.value.date_range[0].toISOString().split('T')[0]
      params.end_date = filters.value.date_range[1].toISOString().split('T')[0]
    }

    const response = await api.get('/poetry-images', { params })
    images.value = response.data.images || []
    total.value = response.data.total || 0
  } catch (error) {
    console.error('获取图像列表失败:', error)
    ElMessage.error('获取图像列表失败')
    images.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

async function fetchPoetryList() {
  try {
    const response = await api.get('/poetry', {
      params: { page: 1, page_size: 100 }
    })
    poetryList.value = response.data.poetry || []
  } catch (error) {
    console.error('获取诗词列表失败:', error)
  }
}

function handleFilterChange() {
  currentPage.value = 1
  fetchImages()
}

function handleViewModeChange() {
  // 保存视图模式到本地存储
  localStorage.setItem('image-gallery-view-mode', viewMode.value)
}

function handleSortChange() {
  fetchImages()
}

function toggleSortOrder() {
  sortOrder.value = sortOrder.value === 'desc' ? 'asc' : 'desc'
  fetchImages()
}

function handleRefresh() {
  fetchImages()
}

function clearFilters() {
  filters.value = {
    generation_type: '',
    style: '',
    date_range: null,
    poetry_id: props.poetryId || ''
  }
  currentPage.value = 1
  fetchImages()
}

function handlePageChange(page) {
  currentPage.value = page
  fetchImages()
}

function handlePageSizeChange(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchImages()
}

function handleImageClick(image) {
  emit('image-click', image)
}

function handlePreview(image) {
  emit('preview', image)
}

function handleDownload(image) {
  const link = document.createElement('a')
  link.href = image.image_url
  link.download = `poetry-image-${image.id}.jpg`
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  
  emit('download', image)
  ElMessage.success('图像下载已开始')
}

function handleEdit(image) {
  emit('edit', image)
}

function handleListAction(command, image) {
  switch (command) {
    case 'edit':
      emit('edit', image)
      break
    case 'regenerate':
      emit('regenerate', image)
      break
    case 'versions':
      emit('view-versions', image)
      break
    case 'delete':
      emit('delete', image)
      break
  }
}

function handleImageError(event) {
  event.target.src = '/placeholder-image.jpg'
}

function canEdit(image) {
  return image.user_id === props.currentUser.id
}

function goToGeneration() {
  router.push({ name: 'PoetryImageGeneration' })
}

// 工具函数
function getGenerationTypeLabel(type) {
  const labels = {
    teacher_teaching: '教学用图',
    student_creative: '学生创作',
    knowledge_fusion: '知识融合'
  }
  return labels[type] || type
}

function getGenerationTypeColor(type) {
  const colors = {
    teacher_teaching: 'primary',
    student_creative: 'success',
    knowledge_fusion: 'warning'
  }
  return colors[type] || 'info'
}

function getStyleLabel(style) {
  const labels = {
    ink_wash: '水墨画',
    gongbi: '工笔画',
    oil_painting: '油画',
    modern_illustration: '现代插画',
    watercolor: '水彩画'
  }
  return labels[style] || style
}

function formatTime(timeString) {
  if (!timeString) return ''
  const date = new Date(timeString)
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) { // 1分钟内
    return '刚刚'
  } else if (diff < 3600000) { // 1小时内
    return `${Math.floor(diff / 60000)}分钟前`
  } else if (diff < 86400000) { // 1天内
    return `${Math.floor(diff / 3600000)}小时前`
  } else if (diff < 604800000) { // 1周内
    return `${Math.floor(diff / 86400000)}天前`
  } else {
    return date.toLocaleDateString('zh-CN')
  }
}

// 监听器
watch(() => props.poetryId, (newId) => {
  filters.value.poetry_id = newId || ''
  currentPage.value = 1
  fetchImages()
})

// 生命周期
onMounted(() => {
  // 恢复视图模式
  const savedViewMode = localStorage.getItem('image-gallery-view-mode')
  if (savedViewMode) {
    viewMode.value = savedViewMode
  }
  
  fetchPoetryList()
  fetchImages()
})
</script>

<style scoped>
.image-gallery {
  width: 100%;
}

/* 工具栏 */
.gallery-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 16px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.filters-section {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 统计信息 */
.gallery-stats {
  margin-bottom: 16px;
  padding: 0 4px;
}

.stats-text {
  color: #606266;
  font-size: 14px;
}

.filter-indicator {
  color: #409eff;
}

/* 加载状态 */
.loading-container {
  margin-bottom: 20px;
}

.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.skeleton-grid.skeleton-list {
  grid-template-columns: 1fr;
}

.skeleton-item {
  border-radius: 8px;
  overflow: hidden;
}

.skeleton-item-list {
  display: flex;
  gap: 16px;
}

.skeleton-image {
  width: 100%;
  aspect-ratio: 1;
}

.skeleton-item-list .skeleton-image {
  width: 120px;
  height: 120px;
  flex-shrink: 0;
}

.skeleton-content {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

/* 网格视图 */
.images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.images-grid.grid-dense {
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.grid-item {
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.grid-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.grid-image-container {
  position: relative;
  aspect-ratio: 1;
  overflow: hidden;
}

.grid-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.grid-item:hover .grid-image {
  transform: scale(1.05);
}

.grid-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(
    to bottom,
    transparent 0%,
    transparent 50%,
    rgba(0, 0, 0, 0.7) 100%
  );
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 16px;
  opacity: 0;
  transition: opacity 0.3s ease;
  color: white;
}

.grid-item:hover .grid-overlay {
  opacity: 1;
}

.overlay-content {
  margin-top: auto;
}

.image-title {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-tags {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.image-stats {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  opacity: 0.9;
}

.image-stats span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.quick-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.version-indicator {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.7);
  color: white;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 500;
}

.shared-indicator {
  position: absolute;
  top: 8px;
  left: 8px;
  background: #67c23a;
  color: white;
  padding: 4px;
  border-radius: 50%;
  font-size: 12px;
}

/* 列表视图 */
.images-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 20px;
}

.list-item {
  display: flex;
  gap: 16px;
  padding: 16px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  cursor: pointer;
  transition: box-shadow 0.3s ease;
}

.list-item:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.list-image-container {
  flex-shrink: 0;
  width: 120px;
  height: 120px;
  border-radius: 6px;
  overflow: hidden;
}

.list-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.list-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.list-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  line-height: 1.4;
}

.list-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.version-text {
  color: #909399;
  font-size: 12px;
}

.list-description {
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.list-knowledge {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.knowledge-label {
  color: #909399;
  font-size: 12px;
}

.more-tags {
  color: #909399;
  font-size: 12px;
}

.list-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
}

.list-stats {
  display: flex;
  align-items: center;
  gap: 16px;
  color: #909399;
  font-size: 12px;
}

.list-stats span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.list-actions {
  display: flex;
  gap: 8px;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.empty-actions {
  margin-top: 16px;
}

/* 分页 */
.gallery-pagination {
  display: flex;
  justify-content: center;
  margin-top: 32px;
  padding: 20px;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .images-grid {
    grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  }
}

@media (max-width: 768px) {
  .gallery-toolbar {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;
  }
  
  .filters-section {
    justify-content: center;
  }
  
  .toolbar-actions {
    justify-content: center;
  }
  
  .images-grid {
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 16px;
  }
  
  .list-item {
    flex-direction: column;
    gap: 12px;
  }
  
  .list-image-container {
    width: 100%;
    height: 200px;
  }
  
  .list-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .list-footer {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
}

@media (max-width: 480px) {
  .filters-section {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  
  .filters-section .el-select,
  .filters-section .el-date-picker {
    width: 100% !important;
  }
  
  .images-grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
  }
  
  .grid-overlay {
    padding: 12px;
  }
  
  .image-title {
    font-size: 14px;
  }
  
  .quick-actions {
    gap: 6px;
  }
}
</style>