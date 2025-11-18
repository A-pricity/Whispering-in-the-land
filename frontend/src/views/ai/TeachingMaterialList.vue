<template>
  <div class="material-list-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">教学材料管理</span>
      </template>
    </el-page-header>

    <!-- 筛选和操作栏 -->
    <el-card class="filter-card">
      <el-row :gutter="20" align="middle">
        <el-col :xs="24" :sm="8">
          <el-select
            v-model="filters.poetry_id"
            placeholder="选择诗词"
            filterable
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="poetry in poetryList"
              :key="poetry.id"
              :label="`${poetry.title} - ${poetry.author}`"
              :value="poetry.id"
            />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="8">
          <el-select
            v-model="filters.material_type"
            placeholder="选择材料类型"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="(label, type) in MATERIAL_TYPE_LABELS"
              :key="type"
              :label="label"
              :value="type"
            />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="8">
          <el-button type="primary" @click="navigateToGenerate">
            <el-icon><Plus /></el-icon>
            生成新材料
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 材料列表 -->
    <el-card class="list-card">
      <div v-if="loading" class="loading-container">
        <el-skeleton :rows="5" animated />
      </div>
      
      <div v-else-if="materials.length === 0" class="empty-container">
        <el-empty description="暂无教学材料">
          <el-button type="primary" @click="navigateToGenerate">
            立即生成
          </el-button>
        </el-empty>
      </div>
      
      <div v-else class="materials-grid card-grid">
        <el-card
          v-for="material in materials"
          :key="material.id"
          shadow="hover"
          class="material-card"
        >
          <template #header>
            <div class="material-header">
              <div class="material-info">
                <h3 class="material-title">{{ material.title }}</h3>
                <div class="material-meta">
                  <el-tag size="small" type="primary">
                    {{ material.type_display_name }}
                  </el-tag>
                  <span class="material-date">
                    {{ formatDate(material.created_at) }}
                  </span>
                </div>
              </div>
              <el-dropdown @command="handleCommand">
                <el-button type="text" :icon="MoreFilled" />
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item :command="`view:${material.id}`">
                      <el-icon><View /></el-icon>
                      查看详情
                    </el-dropdown-item>
                    <el-dropdown-item :command="`edit:${material.id}`">
                      <el-icon><Edit /></el-icon>
                      编辑内容
                    </el-dropdown-item>
                    <el-dropdown-item :command="`regenerate:${material.id}`">
                      <el-icon><Refresh /></el-icon>
                      重新生成
                    </el-dropdown-item>
                    <el-dropdown-item :command="`delete:${material.id}`" divided>
                      <el-icon><Delete /></el-icon>
                      删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>
          
          <div class="material-content">
            <div class="content-preview">
              {{ getContentPreview(material.content) }}
            </div>
            <div class="material-actions">
              <el-button size="small" @click="viewMaterial(material)">
                查看全文
              </el-button>
              <el-button size="small" type="primary" @click="editMaterial(material)">
                编辑
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </el-card>

    <!-- 分页 -->
    <div v-if="total > 0" class="pagination-container">
      <el-pagination
        :current-page="pagination.page"
        :page-size="pagination.size"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 查看材料对话框 -->
    <el-dialog
      v-model="viewDialog.visible"
      :title="viewDialog.material?.title"
      width="80%"
      top="5vh"
    >
      <div v-if="viewDialog.material" class="material-viewer">
        <div class="material-meta-info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="材料类型">
              {{ viewDialog.material.type_display_name }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDate(viewDialog.material.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="诗词标题">
              {{ viewDialog.material.poetry_title }}
            </el-descriptions-item>
            <el-descriptions-item label="字数统计">
              {{ viewDialog.material.content?.length || 0 }} 字
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="material-content-full">
          <h4>内容正文</h4>
          <MarkdownRenderer :content="viewDialog.material.content" />
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="viewDialog.visible = false">关闭</el-button>
          <el-button type="primary" @click="editMaterial(viewDialog.material)">
            编辑内容
          </el-button>
          <el-button @click="copyContent(viewDialog.material.content)">
            复制内容
          </el-button>
          <el-button @click="exportMaterial(viewDialog.material)">
            导出文档
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 编辑材料对话框 -->
    <el-dialog
      v-model="editDialog.visible"
      title="编辑教学材料"
      width="80%"
      top="5vh"
    >
      <el-form
        v-if="editDialog.material"
        ref="editFormRef"
        :model="editDialog.form"
        label-width="100px"
      >
        <el-form-item label="材料标题">
          <el-input v-model="editDialog.form.title" />
        </el-form-item>
        <el-form-item label="材料内容">
          <MarkdownEditor v-model="editDialog.form.content" :rows="20" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="editDialog.visible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="saveMaterial">
            保存
          </el-button>
          <el-button @click="regenerateMaterial(editDialog.material)">
            重新生成
          </el-button>
          <el-button @click="optimizeMaterial(editDialog.material)">
            AI优化
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, ElLoading } from 'element-plus'
import { 
  Plus, 
  MoreFilled, 
  View, 
  Edit, 
  Refresh, 
  Delete 
} from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'
import { MATERIAL_TYPE_LABELS } from '@/utils/constants'
import api from '@/utils/api'

const router = useRouter()

// 数据状态
const materials = ref([])
const poetryList = ref([])
const loading = ref(false)
const saving = ref(false)
const total = ref(0)

// 筛选条件
const filters = ref({
  poetry_id: '',
  material_type: ''
})

// 分页
const pagination = ref({
  page: 1,
  size: 20
})

// 查看对话框
const viewDialog = ref({
  visible: false,
  material: null
})

// 编辑对话框
const editDialog = ref({
  visible: false,
  material: null,
  form: {
    title: '',
    content: ''
  }
})

// 获取教学材料列表
async function fetchMaterials() {
  loading.value = true
  try {
    const params = {
      limit: pagination.value.size,
      offset: (pagination.value.page - 1) * pagination.value.size
    }
    
    if (filters.value.poetry_id) {
      params.poetry_id = filters.value.poetry_id
    }
    
    if (filters.value.material_type) {
      params.material_type = filters.value.material_type
    }
    
    const response = await api.get('/teaching-materials', { params })
    
    // 处理响应数据
    if (Array.isArray(response.data)) {
      materials.value = response.data
      total.value = response.data.length
    } else {
      materials.value = response.data.items || []
      total.value = response.data.total || materials.value.length
    }
  } catch (error) {
    console.error('获取教学材料失败:', error)
    ElMessage.error('获取教学材料失败')
  } finally {
    loading.value = false
  }
}

// 获取诗词列表
async function fetchPoetryList() {
  try {
    const response = await api.get('/poetry', {
      params: { limit: 100 }
    })
    poetryList.value = response.data.items || []
  } catch (error) {
    console.error('获取诗词列表失败:', error)
  }
}

// 筛选变化
function handleFilterChange() {
  pagination.value.page = 1
  fetchMaterials()
}

// 分页变化
function handlePageChange(page) {
  pagination.value.page = page
  fetchMaterials()
}

function handleSizeChange(size) {
  pagination.value.size = size
  pagination.value.page = 1
  fetchMaterials()
}

// 格式化日期
function formatDate(dateString) {
  return new Date(dateString).toLocaleString('zh-CN')
}

// 获取内容预览
function getContentPreview(content) {
  if (!content) return '暂无内容'
  return content.length > 100 ? content.substring(0, 100) + '...' : content
}

// 查看材料
function viewMaterial(material) {
  viewDialog.value.material = material
  viewDialog.value.visible = true
}

// 编辑材料
function editMaterial(material) {
  editDialog.value.material = material
  editDialog.value.form = {
    title: material.title,
    content: material.content
  }
  editDialog.value.visible = true
  viewDialog.value.visible = false
}

// 保存材料
async function saveMaterial() {
  if (!editDialog.value.material) return
  
  saving.value = true
  try {
    await api.put(`/teaching-materials/${editDialog.value.material.id}`, {
      title: editDialog.value.form.title,
      content: editDialog.value.form.content
    })
    
    ElMessage.success('保存成功')
    editDialog.value.visible = false
    fetchMaterials()
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 重新生成材料
async function regenerateMaterial(material) {
  try {
    await ElMessageBox.confirm(
      '确定要重新生成这个教学材料吗？原内容将被覆盖。',
      '确认重新生成',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 跳转到生成页面，预填充信息
    router.push({
      name: 'TeachingMaterialGenerate',
      query: {
        poetry_id: material.poetry_id,
        material_type: material.material_type
      }
    })
  } catch {
    // 用户取消
  }
}

// AI优化材料
async function optimizeMaterial(material) {
  try {
    const { value: requirements } = await ElMessageBox.prompt(
      '请输入优化要求，AI将基于当前内容进行改进：',
      'AI内容优化',
      {
        confirmButtonText: '开始优化',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputPlaceholder: '例如：语言更加生动、增加具体例子、适合低年级学生、增强互动性等...'
      }
    )
    
    if (!requirements) {
      ElMessage.warning('请输入优化要求')
      return
    }
    
    const loadingInstance = ElLoading.service({
      lock: true,
      text: '正在优化内容...',
      background: 'rgba(0, 0, 0, 0.7)'
    })
    
    try {
      const response = await api.post('/teaching-materials/optimize', {
        material_id: material.id,
        optimization_requirements: requirements
      })
      
      ElMessage.success('内容优化完成')
      
      // 更新本地数据
      const optimizedMaterial = response.data
      const index = materials.value.findIndex(m => m.id === material.id)
      if (index !== -1) {
        materials.value[index] = optimizedMaterial
      }
      
      // 如果编辑对话框打开，更新表单数据
      if (editDialog.value.visible && editDialog.value.material?.id === material.id) {
        editDialog.value.form.content = optimizedMaterial.content
        editDialog.value.material = optimizedMaterial
      }
      
      // 如果查看对话框打开，更新显示数据
      if (viewDialog.value.visible && viewDialog.value.material?.id === material.id) {
        viewDialog.value.material = optimizedMaterial
      }
      
    } catch (error) {
      console.error('优化失败:', error)
      ElMessage.error('优化失败，请稍后重试')
    } finally {
      loadingInstance.close()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('优化失败:', error)
    }
  }
}

// 删除材料
async function deleteMaterial(material) {
  try {
    await ElMessageBox.confirm(
      `确定要删除教学材料《${material.title}》吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/teaching-materials/${material.id}`)
    ElMessage.success('删除成功')
    fetchMaterials()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

// 处理下拉菜单命令
function handleCommand(command) {
  const [action, materialId] = command.split(':')
  const material = materials.value.find(m => m.id === materialId)
  
  if (!material) return
  
  switch (action) {
    case 'view':
      viewMaterial(material)
      break
    case 'edit':
      editMaterial(material)
      break
    case 'regenerate':
      regenerateMaterial(material)
      break
    case 'delete':
      deleteMaterial(material)
      break
  }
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

// 导出材料
function exportMaterial(material) {
  const content = `${material.title}\n\n${material.content}`
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${material.title}.txt`
  link.click()
  URL.revokeObjectURL(url)
}

// 导航到生成页面
function navigateToGenerate() {
  router.push({ name: 'TeachingMaterialGenerate' })
}

// 返回
function handleBack() {
  router.back()
}

onMounted(() => {
  fetchMaterials()
  fetchPoetryList()
})
</script>

<style scoped>
.material-list-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.filter-card,
.list-card {
  margin-top: 20px;
}

.loading-container,
.empty-container {
  padding: 40px;
  text-align: center;
}

.materials-grid {
  margin-top: var(--spacing-lg);
}

.material-card {
  height: fit-content;
}

.material-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.material-info {
  flex: 1;
}

.material-title {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 8px 0;
  color: #303133;
}

.material-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.material-date {
  font-size: 12px;
  color: #909399;
}

.material-content {
  padding-top: 10px;
}

.content-preview {
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
  margin-bottom: 15px;
  white-space: pre-wrap;
}

.material-actions {
  display: flex;
  gap: 10px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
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



.dialog-footer {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
}

@media (max-width: 768px) {
  .material-list-container {
    padding: 10px;
  }
  
  .materials-grid {
    grid-template-columns: 1fr;
  }
}
</style>