<template>
  <div class="poetry-detail-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">诗词详情</span>
      </template>
      <template #extra>
        <el-button
          v-if="isTeacher || isAdmin"
          type="warning"
          @click="handleEdit"
        >
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
        <el-button
          v-if="isTeacher || isAdmin"
          type="danger"
          @click="handleDelete"
        >
          <el-icon><Delete /></el-icon>
          删除
        </el-button>
      </template>
    </el-page-header>

    <el-card v-loading="loading" class="poetry-card">
      <div v-if="poetry" class="poetry-detail">
        <!-- 诗词基本信息 -->
        <div class="poetry-header">
          <h1 class="poetry-title">{{ poetry.title }}</h1>
          <div class="poetry-meta">
            <el-tag size="large" type="info">{{ poetry.dynasty || '未知' }}</el-tag>
            <span class="poetry-author">{{ poetry.author }}</span>
            <el-tag v-if="poetry.grade_level" size="large">
              {{ GRADE_LEVEL_LABELS[poetry.grade_level] }}
            </el-tag>
            <el-tag v-if="poetry.textbook_version" size="large" type="success">
              {{ poetry.textbook_version }}
            </el-tag>
          </div>
        </div>

        <!-- 诗词内容 -->
        <el-divider />
        <div class="poetry-section">
          <h3 class="section-title">诗词原文</h3>
          <div class="poetry-content">{{ poetry.content }}</div>
        </div>

        <!-- 翻译 -->
        <div v-if="poetry.translation" class="poetry-section">
          <el-divider />
          <h3 class="section-title">译文</h3>
          <div class="poetry-translation">{{ poetry.translation }}</div>
        </div>

        <!-- 注释 -->
        <div v-if="poetry.annotation" class="poetry-section">
          <el-divider />
          <h3 class="section-title">注释</h3>
          <div class="poetry-annotation">{{ poetry.annotation }}</div>
        </div>

        <!-- 创建信息 -->
        <el-divider />
        <div class="poetry-footer">
          <span class="footer-item">
            <el-icon><Clock /></el-icon>
            创建于 {{ formatDate(poetry.created_at) }}
          </span>
          <span v-if="poetry.updated_at" class="footer-item">
            <el-icon><Edit /></el-icon>
            更新于 {{ formatDate(poetry.updated_at) }}
          </span>
        </div>

        <!-- 意境图像生成 -->
        <el-divider />
        <div class="image-generation-section">
          <h3 class="section-title">意境图像</h3>
          <el-card shadow="hover" class="resource-card">
            <template #header>
              <div class="card-header">
                <span>AI图像生成</span>
                <el-tag type="success">智能生成</el-tag>
              </div>
            </template>
            <div class="image-generation-content">
              <div class="feature-description">
                <el-icon><Picture /></el-icon>
                <div class="description-text">
                  <h4>诗词意境可视化</h4>
                  <p>使用AI技术将诗词的意境、情感转化为精美的图像，帮助更好地理解和感受诗词之美。</p>
                </div>
              </div>
              <div class="generation-actions">
                <el-button type="primary" size="large" @click="goToImageGeneration">
                  <el-icon><Plus /></el-icon>
                  生成意境图像
                </el-button>
                <el-button v-if="hasGeneratedImages" @click="goToImageGallery">
                  <el-icon><View /></el-icon>
                  查看已生成图像
                </el-button>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 关联资源 -->
        <el-divider />
        <div class="resources-section">
          <h3 class="section-title">关联资源</h3>
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-card shadow="hover" class="resource-card">
                <template #header>
                  <div class="card-header">
                    <span>教学材料</span>
                    <el-tag type="info">{{ resources.teaching_materials?.length || 0 }}</el-tag>
                  </div>
                </template>
                <div v-if="resources.teaching_materials?.length > 0" class="resource-list">
                  <div
                    v-for="material in resources.teaching_materials"
                    :key="material.id"
                    class="resource-item clickable"
                    @click="viewMaterial(material)"
                  >
                    <el-icon><Document /></el-icon>
                    <span>{{ material.type_display_name || MATERIAL_TYPE_LABELS[material.material_type] || material.material_type }}</span>
                    <el-icon class="arrow-icon"><ArrowRight /></el-icon>
                  </div>
                </div>
                <el-empty v-else description="暂无教学材料" :image-size="60" />
              </el-card>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-card shadow="hover" class="resource-card">
                <template #header>
                  <div class="card-header">
                    <span>练习题</span>
                    <el-tag type="success">{{ resources.exercises?.length || 0 }}</el-tag>
                  </div>
                </template>
                <div v-if="resources.exercises?.length > 0" class="resource-list">
                  <div
                    v-for="exercise in resources.exercises.slice(0, 5)"
                    :key="exercise.id"
                    class="resource-item"
                    @click="viewExercise(exercise)"
                  >
                    <el-icon><Edit /></el-icon>
                    <span>{{ QUESTION_TYPE_LABELS[exercise.question_type] || exercise.question_type }}</span>
                    <span class="exercise-preview">{{ truncateText(exercise.question_text, 20) }}</span>
                    <el-icon class="arrow-icon"><ArrowRight /></el-icon>
                  </div>
                  <div v-if="resources.exercises.length > 5" class="view-all-btn">
                    <el-button type="primary" text @click="goToExerciseManagement">
                      查看全部 {{ resources.exercises.length }} 道题目
                      <el-icon><ArrowRight /></el-icon>
                    </el-button>
                  </div>
                </div>
                <div v-else class="empty-with-action">
                  <el-empty description="暂无练习题" :image-size="60">
                    <el-button v-if="isTeacher || isAdmin" type="primary" @click="goToGenerateExercise">
                      <el-icon><Plus /></el-icon>
                      生成练习题
                    </el-button>
                  </el-empty>
                </div>
                <div v-if="resources.exercises?.length > 0 && (isTeacher || isAdmin)" class="card-footer">
                  <el-button type="primary" size="small" @click="goToExerciseManagement">
                    <el-icon><Setting /></el-icon>
                    管理练习题
                  </el-button>
                  <el-button type="success" size="small" @click="goToGenerateExercise">
                    <el-icon><Plus /></el-icon>
                    生成更多
                  </el-button>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </div>
    </el-card>

    <!-- 教学材料查看对话框 -->
    <el-dialog
      v-model="materialDialog.visible"
      :title="materialDialog.material?.title"
      width="80%"
      top="5vh"
    >
      <div v-if="materialDialog.material" class="material-viewer">
        <div class="material-meta-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="材料类型">
              {{ materialDialog.material.type_display_name }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDate(materialDialog.material.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="字数统计">
              {{ materialDialog.material.content?.length || 0 }} 字
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="material-content-full">
          <h4>内容正文</h4>
          <MarkdownRenderer :content="materialDialog.material.content" />
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="materialDialog.visible = false">关闭</el-button>
          <el-button type="primary" @click="editMaterial(materialDialog.material)">
            编辑内容
          </el-button>
          <el-button @click="copyContent(materialDialog.material.content)">
            复制内容
          </el-button>
          <el-button @click="regenerateMaterial(materialDialog.material)">
            重新生成
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Edit, Delete, Clock, Document, ArrowRight, Setting, Plus, Picture, View } from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import { useAuthStore } from '@/stores/auth'
import { GRADE_LEVEL_LABELS, MATERIAL_TYPE_LABELS, QUESTION_TYPE_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const loading = ref(false)
const poetry = ref(null)
const resources = ref({
  teaching_materials: [],
  exercises: []
})

const hasGeneratedImages = ref(false)

// 材料查看对话框
const materialDialog = ref({
  visible: false,
  material: null
})

const isTeacher = computed(() => authStore.isTeacher)
const isAdmin = computed(() => authStore.isAdmin)

// 获取诗词详情
async function fetchPoetryDetail() {
  loading.value = true
  try {
    const poetryId = route.params.id
    const response = await api.get(`/poetry/${poetryId}`)
    poetry.value = response.data
    
    // 获取关联资源
    await fetchResources(poetryId)
  } catch (error) {
    ElMessage.error('获取诗词详情失败')
    handleBack()
  } finally {
    loading.value = false
  }
}

// 获取关联资源
async function fetchResources(poetryId) {
  try {
    const response = await api.get(`/poetry/${poetryId}/resources`)
    resources.value = {
      teaching_materials: response.data.teaching_materials || [],
      exercises: response.data.exercises || []
    }
    
    // 检查是否有生成的图像
    await checkGeneratedImages(poetryId)
  } catch (error) {
    console.error('获取关联资源失败:', error)
  }
}

// 检查是否有生成的图像
async function checkGeneratedImages(poetryId) {
  try {
    const response = await api.get('/poetry-images', {
      params: {
        poetry_id: poetryId,
        page: 1,
        page_size: 1,
        include_public: true  // 包含公开图像
      }
    })
    hasGeneratedImages.value = (response.data.total || 0) > 0
  } catch (error) {
    console.error('检查生成图像失败:', error)
  }
}

// 查看教学材料
function viewMaterial(material) {
  materialDialog.value.material = material
  materialDialog.value.visible = true
}

// 编辑教学材料
function editMaterial(material) {
  router.push({ 
    name: 'TeachingMaterialList',
    query: { material_id: material.id }
  })
}

// 重新生成教学材料
function regenerateMaterial(material) {
  router.push({
    name: 'TeachingMaterialGenerate',
    query: {
      poetry_id: material.poetry_id,
      material_type: material.material_type
    }
  })
}

// 复制内容
async function copyContent(content) {
  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('内容已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

// 查看练习题
function viewExercise(exercise) {
  // 可以打开一个对话框显示题目详情
  ElMessageBox.alert(
    `<div style="text-align: left;">
      <p><strong>题目：</strong>${exercise.question_text}</p>
      ${exercise.options ? `<p><strong>选项：</strong><br/>${exercise.options.map((opt, i) => `${String.fromCharCode(65 + i)}. ${opt}`).join('<br/>')}</p>` : ''}
      <p><strong>答案：</strong>${exercise.correct_answer}</p>
      ${exercise.explanation ? `<p><strong>解析：</strong>${exercise.explanation}</p>` : ''}
    </div>`,
    exercise.question_type_display || QUESTION_TYPE_LABELS[exercise.question_type],
    {
      dangerouslyUseHTMLString: true,
      confirmButtonText: '关闭'
    }
  )
}

// 跳转到练习题管理页面
function goToExerciseManagement() {
  router.push({
    name: 'ExerciseList',
    query: { poetry_id: poetry.value.id }
  })
}

// 跳转到生成练习题页面
function goToGenerateExercise() {
  router.push({
    name: 'ExerciseGenerate',
    query: { poetry_id: poetry.value.id }
  })
}

// 跳转到图像生成页面
function goToImageGeneration() {
  router.push({
    name: 'PoetryImageGeneration',
    params: { id: poetry.value.id }
  })
}

// 跳转到图像画廊
function goToImageGallery() {
  router.push({
    name: 'ImageGallery',
    query: { poetry_id: poetry.value.id }
  })
}

// 截断文本
function truncateText(text, maxLength) {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

// 返回
function handleBack() {
  router.push({ name: 'Poetry' })
}

// 编辑
function handleEdit() {
  router.push({ name: 'PoetryEdit', params: { id: poetry.value.id } })
}

// 删除
async function handleDelete() {
  try {
    await ElMessageBox.confirm(
      `确定要删除诗词《${poetry.value.title}》吗？删除后将同时删除关联的教学材料和练习题，此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    try {
      await api.delete(`/poetry/${poetry.value.id}`)
      ElMessage.success('诗词删除成功')
      handleBack()
    } catch (error) {
      // 错误已在拦截器中处理
    }
  } catch {
    // 用户取消
  }
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(() => {
  fetchPoetryDetail()
})
</script>

<style scoped>
.poetry-detail-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.poetry-card {
  margin-top: 20px;
}

.poetry-detail {
  padding: 20px;
}

.poetry-header {
  text-align: center;
  margin-bottom: 30px;
}

.poetry-title {
  font-size: 32px;
  font-weight: 700;
  color: #333;
  margin-bottom: 15px;
}

.poetry-meta {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
}

.poetry-author {
  font-size: 18px;
  color: #666;
  font-weight: 500;
}

.poetry-section {
  margin-bottom: 30px;
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
  padding-left: 10px;
  border-left: 4px solid #409eff;
}

.poetry-content {
  font-size: 18px;
  line-height: 2.2;
  color: #333;
  white-space: pre-wrap;
  padding: 20px;
  background-color: #f9f9f9;
  border-radius: 8px;
  text-align: center;
}

.poetry-translation,
.poetry-annotation {
  font-size: 16px;
  line-height: 1.8;
  color: #555;
  white-space: pre-wrap;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.poetry-footer {
  display: flex;
  justify-content: center;
  gap: 30px;
  flex-wrap: wrap;
}

.footer-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 14px;
  color: #999;
}

.image-generation-section,
.resources-section {
  margin-top: 30px;
}

.image-generation-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.feature-description {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 16px;
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border-radius: 8px;
  border-left: 4px solid #0ea5e9;
}

.feature-description .el-icon {
  font-size: 32px;
  color: #0ea5e9;
  margin-top: 4px;
}

.description-text h4 {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
  color: #0f172a;
}

.description-text p {
  margin: 0;
  color: #64748b;
  font-size: 14px;
  line-height: 1.6;
}

.generation-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
}

.resource-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.resource-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.resource-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  background-color: #f5f7fa;
  border-radius: 4px;
  font-size: 14px;
  color: #666;
  cursor: pointer;
  transition: all 0.3s ease;
}

.resource-item:hover {
  background-color: #e6f7ff;
  color: #1890ff;
  transform: translateX(5px);
}

.resource-item.clickable {
  cursor: pointer;
  transition: all 0.3s ease;
}

.resource-item.clickable:hover {
  background-color: #e6f7ff;
  color: #1890ff;
  transform: translateX(5px);
}

.exercise-preview {
  flex: 1;
  color: #999;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrow-icon {
  margin-left: auto;
  opacity: 0.6;
}

.view-all-btn {
  margin-top: 10px;
  text-align: center;
}

.empty-with-action {
  padding: 20px 0;
}

.card-footer {
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #eee;
  display: flex;
  gap: 10px;
  justify-content: center;
}

.material-viewer {
  max-height: 70vh;
  overflow-y: auto;
}

.material-meta-info {
  margin-bottom: 20px;
}

.material-content-full h4 {
  margin-bottom: 10px;
  color: #303133;
}

.content-text {
  white-space: pre-wrap;
  line-height: 1.8;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
}

.dialog-footer {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
}

@media (max-width: 768px) {
  .poetry-detail-container {
    padding: 10px;
  }

  .poetry-title {
    font-size: 24px;
  }

  .poetry-content {
    font-size: 16px;
  }

  .poetry-footer {
    flex-direction: column;
    gap: 10px;
  }

  .feature-description {
    flex-direction: column;
    text-align: center;
  }

  .generation-actions {
    flex-direction: column;
  }

  .generation-actions .el-button {
    width: 100%;
  }

  .card-footer {
    flex-direction: column;
  }

  .card-footer .el-button {
    width: 100%;
  }
}
</style>
