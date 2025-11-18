<template>
  <div class="image-gallery">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">图像画廊</span>
      </template>
      <template #extra>
        <el-button-group>
          <el-button 
            v-if="selectedImages.length > 0" 
            type="danger" 
            @click="handleBatchDelete"
          >
            <el-icon><Delete /></el-icon>
            删除选中 ({{ selectedImages.length }})
          </el-button>
          <el-button type="primary" @click="goToGeneration">
            <el-icon><Plus /></el-icon>
            生成新图像
          </el-button>
        </el-button-group>
      </template>
    </el-page-header>

    <el-card v-loading="loading" class="gallery-card">
      <template #header>
        <div class="card-header">
          <h3>已生成的图像</h3>
          <div class="header-actions">
            <el-tag v-if="poetryTitle">{{ poetryTitle }}</el-tag>
            <el-checkbox 
              v-if="images.length > 0"
              v-model="selectAll" 
              @change="handleSelectAll"
            >
              全选
            </el-checkbox>
          </div>
        </div>
      </template>

      <el-empty v-if="!loading && images.length === 0" description="还没有生成过图像">
        <el-button type="primary" @click="goToGeneration">
          开始生成
        </el-button>
      </el-empty>

      <div v-else class="images-grid">
        <el-card
          v-for="image in images"
          :key="image.id"
          class="image-card"
          :class="{ selected: selectedImages.includes(image.id) }"
          shadow="hover"
        >
          <el-checkbox
            v-model="selectedImages"
            :label="image.id"
            class="image-checkbox"
            @click.stop
          />
          
          <div class="image-wrapper" @click="handleViewImage(image)">
            <img :src="image.image_url" :alt="image.title" />
            <div class="image-overlay">
              <el-button-group class="image-actions">
                <el-button size="small" @click.stop="handleViewImage(image)">
                  <el-icon><View /></el-icon>
                </el-button>
                <el-button size="small" @click.stop="handleDownloadImage(image)">
                  <el-icon><Download /></el-icon>
                </el-button>
                <el-button size="small" @click.stop="handleEditImage(image)">
                  <el-icon><Edit /></el-icon>
                </el-button>
                <el-button size="small" type="danger" @click.stop="handleDeleteImage(image)">
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-button-group>
            </div>
          </div>
          
          <div class="image-info">
            <div class="image-title">{{ image.poetry?.title || '未命名' }}</div>
            <div class="image-meta">
              <el-tag size="small">{{ image.style }}</el-tag>
              <span class="image-date">{{ formatDate(image.created_at) }}</span>
            </div>
            <div class="image-operations">
              <el-button 
                size="small" 
                text 
                @click.stop="handleRefineImage(image)"
              >
                <el-icon><MagicStick /></el-icon>
                微调
              </el-button>
              <el-button 
                size="small" 
                text 
                @click.stop="handleRegenerateImage(image)"
              >
                <el-icon><Refresh /></el-icon>
                再生成
              </el-button>
            </div>
          </div>
        </el-card>
      </div>

      <el-pagination
        v-if="total > pageSize"
        :current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="handlePageChange"
      />
    </el-card>

    <!-- 图像详情对话框 -->
    <el-dialog
      v-model="imageDetailDialog.visible"
      title="图像详情"
      width="80%"
      top="5vh"
    >
      <div v-if="imageDetailDialog.image" class="image-detail">
        <div class="detail-image">
          <img :src="imageDetailDialog.image.image_url" :alt="imageDetailDialog.image.title" />
        </div>
        <div class="detail-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="诗词">
              {{ imageDetailDialog.image.poetry?.title || '未知' }}
            </el-descriptions-item>
            <el-descriptions-item label="风格">
              {{ imageDetailDialog.image.style }}
            </el-descriptions-item>
            <el-descriptions-item label="尺寸">
              {{ imageDetailDialog.image.size }}
            </el-descriptions-item>
            <el-descriptions-item label="质量">
              {{ imageDetailDialog.image.quality }}
            </el-descriptions-item>
            <el-descriptions-item label="生成时间">
              {{ imageDetailDialog.image.generation_time ? `${imageDetailDialog.image.generation_time.toFixed(2)}秒` : '未知' }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDate(imageDetailDialog.image.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="提示词" :span="2">
              <div class="prompt-text">{{ imageDetailDialog.image.prompt }}</div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="imageDetailDialog.visible = false">关闭</el-button>
          <el-button type="primary" @click="handleDownloadImage(imageDetailDialog.image)">
            <el-icon><Download /></el-icon>
            下载
          </el-button>
          <el-button type="warning" @click="handleRefineImage(imageDetailDialog.image)">
            <el-icon><MagicStick /></el-icon>
            微调
          </el-button>
          <el-button type="success" @click="handleRegenerateImage(imageDetailDialog.image)">
            <el-icon><Refresh /></el-icon>
            再生成
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 编辑图像对话框 -->
    <el-dialog
      v-model="editDialog.visible"
      title="编辑图像信息"
      width="600px"
    >
      <el-form v-if="editDialog.image" :model="editDialog.form" label-width="100px">
        <el-form-item label="用户描述">
          <el-input
            v-model="editDialog.form.user_description"
            type="textarea"
            :rows="3"
            placeholder="添加对图像的描述"
          />
        </el-form-item>
        <el-form-item label="知识点">
          <el-select
            v-model="editDialog.form.knowledge_points"
            multiple
            filterable
            allow-create
            placeholder="添加知识点标签"
            style="width: 100%"
          >
            <el-option
              v-for="point in commonKnowledgePoints"
              :key="point"
              :label="point"
              :value="point"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="分享到班级">
          <el-switch v-model="editDialog.form.is_shared_to_class" />
        </el-form-item>
        <el-form-item label="公开">
          <el-switch v-model="editDialog.form.is_public" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveEdit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 微调对话框 -->
    <el-dialog
      v-model="refineDialog.visible"
      title="微调图像"
      width="600px"
    >
      <el-form :model="refineDialog.form" label-width="100px">
        <el-form-item label="微调类型">
          <el-select v-model="refineDialog.form.refinement_type" placeholder="选择微调类型">
            <el-option label="色彩调整" value="adjust_color" />
            <el-option label="细节增强" value="adjust_detail" />
            <el-option label="构图优化" value="adjust_composition" />
            <el-option label="光影调整" value="adjust_lighting" />
            <el-option label="氛围调整" value="adjust_atmosphere" />
          </el-select>
        </el-form-item>
        <el-form-item label="微调指令">
          <el-input
            v-model="refineDialog.form.refinement_instruction"
            type="textarea"
            :rows="4"
            placeholder="描述你想要的调整，例如：增强画面的明暗对比"
          />
        </el-form-item>
        <el-form-item label="调整强度">
          <el-slider v-model="refineDialog.form.strength" :min="0" :max="1" :step="0.1" show-stops />
          <span class="strength-label">{{ refineDialog.form.strength }}</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="refineDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitRefine">开始微调</el-button>
      </template>
    </el-dialog>

    <!-- 再生成对话框 -->
    <el-dialog
      v-model="regenerateDialog.visible"
      title="再生成图像"
      width="600px"
    >
      <el-form :model="regenerateDialog.form" label-width="100px">
        <el-form-item label="再生成模式">
          <el-select v-model="regenerateDialog.form.regeneration_mode" placeholder="选择模式">
            <el-option label="完全重新生成" value="full" />
            <el-option label="微调（保持整体风格）" value="refine" />
            <el-option label="局部重绘" value="inpaint" />
          </el-select>
        </el-form-item>
        <el-form-item label="调整指令">
          <el-input
            v-model="regenerateDialog.form.adjustment_instruction"
            type="textarea"
            :rows="4"
            placeholder="描述你想要的改变，例如：改为夕阳时分的场景"
          />
        </el-form-item>
        <el-form-item label="新风格">
          <el-select v-model="regenerateDialog.form.style" placeholder="可选：更换风格" clearable>
            <el-option label="水墨画" value="ink_wash" />
            <el-option label="工笔画" value="gongbi" />
            <el-option label="写意画" value="xieyi" />
            <el-option label="油画" value="oil_painting" />
            <el-option label="水彩画" value="watercolor" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="regenerateDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitRegenerate">开始生成</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Delete,
  Plus,
  View,
  Download,
  Edit,
  MagicStick,
  Refresh
} from '@element-plus/icons-vue'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const images = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const poetryTitle = ref('')
const selectedImages = ref([])
const selectAll = ref(false)

// 对话框状态
const imageDetailDialog = ref({
  visible: false,
  image: null
})

const editDialog = ref({
  visible: false,
  image: null,
  form: {
    user_description: '',
    knowledge_points: [],
    is_shared_to_class: false,
    is_public: false
  }
})

const refineDialog = ref({
  visible: false,
  image: null,
  form: {
    refinement_type: 'adjust_detail',
    refinement_instruction: '',
    strength: 0.7
  }
})

const regenerateDialog = ref({
  visible: false,
  image: null,
  form: {
    regeneration_mode: 'full',
    adjustment_instruction: '',
    style: null
  }
})

// 常用知识点
const commonKnowledgePoints = [
  '意境理解',
  '诗词鉴赏',
  '艺术表现',
  '文化内涵',
  '情感表达',
  '修辞手法',
  '画面构图',
  '色彩运用'
]

// 获取图像列表
async function fetchImages() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      include_public: true
    }
    
    if (route.query.poetry_id) {
      params.poetry_id = route.query.poetry_id
    }
    
    const response = await api.get('/poetry-images', { params })
    images.value = response.data.images || []
    total.value = response.data.total || 0
    
    // 如果有诗词ID，获取诗词标题
    if (route.query.poetry_id && images.value.length > 0) {
      poetryTitle.value = images.value[0].poetry?.title || ''
    }
  } catch (error) {
    ElMessage.error('获取图像列表失败')
    console.error('获取图像列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 查看图像详情
function handleViewImage(image) {
  imageDetailDialog.value = {
    visible: true,
    image: image
  }
}

// 下载图像
function handleDownloadImage(image) {
  if (!image?.image_url) {
    ElMessage.warning('图像URL不存在')
    return
  }
  
  const link = document.createElement('a')
  link.href = image.image_url
  link.download = `${image.poetry?.title || '诗词意境图'}_${Date.now()}.png`
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  
  ElMessage.success('开始下载图像')
}

// 编辑图像
function handleEditImage(image) {
  editDialog.value = {
    visible: true,
    image: image,
    form: {
      user_description: image.user_description || '',
      knowledge_points: image.knowledge_points || [],
      is_shared_to_class: image.is_shared_to_class || false,
      is_public: image.is_public || false
    }
  }
}

// 保存编辑
async function handleSaveEdit() {
  try {
    await api.patch(`/poetry-images/${editDialog.value.image.id}`, editDialog.value.form)
    ElMessage.success('保存成功')
    editDialog.value.visible = false
    fetchImages()
  } catch (error) {
    ElMessage.error('保存失败')
    console.error('保存失败:', error)
  }
}

// 删除图像
async function handleDeleteImage(image) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这张图像吗？此操作不可恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/poetry-images/${image.id}`)
    ElMessage.success('删除成功')
    fetchImages()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error('删除失败:', error)
    }
  }
}

// 批量删除
async function handleBatchDelete() {
  if (selectedImages.value.length === 0) {
    ElMessage.warning('请先选择要删除的图像')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedImages.value.length} 张图像吗？此操作不可恢复。`,
      '确认批量删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.post('/poetry-images/batch-delete', {
      image_ids: selectedImages.value,
      delete_versions: false
    })
    
    ElMessage.success('批量删除成功')
    selectedImages.value = []
    selectAll.value = false
    fetchImages()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
      console.error('批量删除失败:', error)
    }
  }
}

// 全选/取消全选
function handleSelectAll(value) {
  if (value) {
    selectedImages.value = images.value.map(img => img.id)
  } else {
    selectedImages.value = []
  }
}

// 微调图像
function handleRefineImage(image) {
  refineDialog.value = {
    visible: true,
    image: image,
    form: {
      refinement_type: 'adjust_detail',
      refinement_instruction: '',
      strength: 0.7
    }
  }
  imageDetailDialog.value.visible = false
}

// 提交微调
async function handleSubmitRefine() {
  if (!refineDialog.value.form.refinement_instruction) {
    ElMessage.warning('请输入微调指令')
    return
  }
  
  try {
    const response = await api.post(
      `/poetry-images/${refineDialog.value.image.id}/refine`,
      refineDialog.value.form
    )
    
    ElMessage.success('微调任务已创建')
    refineDialog.value.visible = false
    
    // 跳转到生成页面查看进度
    router.push({
      name: 'PoetryImageGeneration',
      params: { id: refineDialog.value.image.poetry_id }
    })
  } catch (error) {
    ElMessage.error('创建微调任务失败')
    console.error('创建微调任务失败:', error)
  }
}

// 再生成图像
function handleRegenerateImage(image) {
  regenerateDialog.value = {
    visible: true,
    image: image,
    form: {
      regeneration_mode: 'full',
      adjustment_instruction: '',
      style: null
    }
  }
  imageDetailDialog.value.visible = false
}

// 提交再生成
async function handleSubmitRegenerate() {
  if (!regenerateDialog.value.form.adjustment_instruction) {
    ElMessage.warning('请输入调整指令')
    return
  }
  
  try {
    const payload = {
      ...regenerateDialog.value.form
    }
    
    // 如果没有选择新风格，删除该字段
    if (!payload.style) {
      delete payload.style
    }
    
    const response = await api.post(
      `/poetry-images/${regenerateDialog.value.image.id}/regenerate`,
      payload
    )
    
    ElMessage.success('再生成任务已创建')
    regenerateDialog.value.visible = false
    
    // 跳转到生成页面查看进度
    router.push({
      name: 'PoetryImageGeneration',
      params: { id: regenerateDialog.value.image.poetry_id }
    })
  } catch (error) {
    ElMessage.error('创建再生成任务失败')
    console.error('创建再生成任务失败:', error)
  }
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 返回
function handleBack() {
  if (route.query.poetry_id) {
    router.push({
      name: 'PoetryDetail',
      params: { id: route.query.poetry_id }
    })
  } else {
    router.push({ name: 'Poetry' })
  }
}

// 跳转到生成页面
function goToGeneration() {
  if (route.query.poetry_id) {
    router.push({
      name: 'PoetryImageGeneration',
      params: { id: route.query.poetry_id }
    })
  } else {
    router.push({ name: 'Poetry' })
  }
}

// 分页
function handlePageChange(newPage) {
  page.value = newPage
  fetchImages()
}

onMounted(() => {
  fetchImages()
})
</script>

<style scoped>
.image-gallery {
  padding: 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.gallery-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 16px;
  align-items: center;
}

.images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.image-card {
  position: relative;
  cursor: pointer;
  transition: all 0.3s;
}

.image-card.selected {
  border: 2px solid #409eff;
  box-shadow: 0 0 10px rgba(64, 158, 255, 0.3);
}

.image-checkbox {
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 10;
  background: white;
  padding: 4px;
  border-radius: 4px;
}

.image-wrapper {
  position: relative;
  width: 100%;
  padding-top: 75%; /* 4:3 aspect ratio */
  overflow: hidden;
  border-radius: 8px;
}

.image-wrapper img {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.image-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s;
}

.image-wrapper:hover .image-overlay {
  opacity: 1;
}

.image-actions {
  display: flex;
  gap: 8px;
}

.image-info {
  padding: 12px 0 0;
}

.image-title {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.image-operations {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #eee;
}

/* 图像详情对话框 */
.image-detail {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-image {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #f5f5f5;
  border-radius: 8px;
  padding: 20px;
}

.detail-image img {
  max-width: 100%;
  max-height: 600px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.prompt-text {
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background: #f9f9f9;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
  color: #666;
}

.strength-label {
  margin-left: 12px;
  font-weight: 600;
  color: #409eff;
}

@media (max-width: 768px) {
  .images-grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
  }
  
  .image-operations {
    flex-direction: column;
  }
}
</style>
