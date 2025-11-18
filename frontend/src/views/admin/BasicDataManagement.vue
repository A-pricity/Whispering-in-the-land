<template>
  <div class="basic-data-management">
    <el-row :gutter="20">
      <!-- 学段管理 -->
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <h3>学段管理</h3>
              <el-button type="primary" size="small" @click="handleCreateGradeLevel">
                添加学段
              </el-button>
            </div>
          </template>

          <el-table :data="gradeLevels" v-loading="gradeLevelsLoading" stripe>
            <el-table-column prop="display_name" label="学段名称" width="120" />
            <el-table-column prop="name" label="标识" width="100" />
            <el-table-column prop="order" label="排序" width="80" align="center" />
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button type="primary" size="small" @click="handleEditGradeLevel(row)">
                  编辑
                </el-button>
                <el-button type="danger" size="small" @click="handleDeleteGradeLevel(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <!-- 教材版本管理 -->
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <h3>教材版本管理</h3>
              <el-button type="primary" size="small" @click="handleCreateTextbook">
                添加教材版本
              </el-button>
            </div>
          </template>

          <el-table :data="textbookVersions" v-loading="textbooksLoading" stripe>
            <el-table-column prop="display_name" label="版本名称" width="120" />
            <el-table-column prop="name" label="标识" width="100" />
            <el-table-column prop="publisher" label="出版社" width="120" />
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button type="primary" size="small" @click="handleEditTextbook(row)">
                  编辑
                </el-button>
                <el-button type="danger" size="small" @click="handleDeleteTextbook(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 学段编辑对话框 -->
    <el-dialog
      v-model="gradeLevelDialogVisible"
      :title="isEditingGradeLevel ? '编辑学段' : '添加学段'"
      width="500px"
    >
      <el-form :model="gradeLevelForm" :rules="gradeLevelRules" ref="gradeLevelFormRef" label-width="100px">
        <el-form-item label="学段名称" prop="display_name">
          <el-input v-model="gradeLevelForm.display_name" placeholder="如：小学、初中、高中" />
        </el-form-item>
        <el-form-item label="英文标识" prop="name">
          <el-input
            v-model="gradeLevelForm.name"
            placeholder="如：primary、middle、high"
            :disabled="isEditingGradeLevel"
          />
        </el-form-item>
        <el-form-item label="排序" prop="order">
          <el-input-number v-model="gradeLevelForm.order" :min="1" :max="100" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="gradeLevelDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitGradeLevel" :loading="submitting">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- 教材版本编辑对话框 -->
    <el-dialog
      v-model="textbookDialogVisible"
      :title="isEditingTextbook ? '编辑教材版本' : '添加教材版本'"
      width="500px"
    >
      <el-form :model="textbookForm" :rules="textbookRules" ref="textbookFormRef" label-width="100px">
        <el-form-item label="版本名称" prop="display_name">
          <el-input v-model="textbookForm.display_name" placeholder="如：人教版、北师大版" />
        </el-form-item>
        <el-form-item label="英文标识" prop="name">
          <el-input
            v-model="textbookForm.name"
            placeholder="如：renjiao、beishida"
            :disabled="isEditingTextbook"
          />
        </el-form-item>
        <el-form-item label="出版社" prop="publisher">
          <el-input v-model="textbookForm.publisher" placeholder="如：人民教育出版社（可选）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="textbookDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitTextbook" :loading="submitting">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/api'

// 学段相关
const gradeLevels = ref([])
const gradeLevelsLoading = ref(false)
const gradeLevelDialogVisible = ref(false)
const isEditingGradeLevel = ref(false)
const gradeLevelFormRef = ref(null)
const gradeLevelForm = ref({
  id: '',
  name: '',
  display_name: '',
  order: 1
})

const gradeLevelRules = {
  display_name: [{ required: true, message: '请输入学段名称', trigger: 'blur' }],
  name: [{ required: true, message: '请输入英文标识', trigger: 'blur' }],
  order: [{ required: true, message: '请输入排序', trigger: 'blur' }]
}

// 教材版本相关
const textbookVersions = ref([])
const textbooksLoading = ref(false)
const textbookDialogVisible = ref(false)
const isEditingTextbook = ref(false)
const textbookFormRef = ref(null)
const textbookForm = ref({
  id: '',
  name: '',
  display_name: '',
  publisher: ''
})

const textbookRules = {
  display_name: [{ required: true, message: '请输入版本名称', trigger: 'blur' }],
  name: [{ required: true, message: '请输入英文标识', trigger: 'blur' }]
}

const submitting = ref(false)

// 学段管理方法
const fetchGradeLevels = async () => {
  gradeLevelsLoading.value = true
  try {
    const response = await api.get('/admin/grade-levels')
    gradeLevels.value = response.data
  } catch (error) {
    console.error('获取学段列表失败:', error)
    ElMessage.error('获取学段列表失败')
  } finally {
    gradeLevelsLoading.value = false
  }
}

const handleCreateGradeLevel = () => {
  isEditingGradeLevel.value = false
  gradeLevelForm.value = {
    id: '',
    name: '',
    display_name: '',
    order: gradeLevels.value.length + 1
  }
  gradeLevelDialogVisible.value = true
}

const handleEditGradeLevel = (gradeLevel) => {
  isEditingGradeLevel.value = true
  gradeLevelForm.value = {
    id: gradeLevel.id,
    name: gradeLevel.name,
    display_name: gradeLevel.display_name,
    order: gradeLevel.order
  }
  gradeLevelDialogVisible.value = true
}

const handleSubmitGradeLevel = async () => {
  if (!gradeLevelFormRef.value) return
  
  await gradeLevelFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      const data = {
        name: gradeLevelForm.value.name,
        display_name: gradeLevelForm.value.display_name,
        order: gradeLevelForm.value.order
      }
      
      if (isEditingGradeLevel.value) {
        await api.put(`/admin/grade-levels/${gradeLevelForm.value.id}`, data)
        ElMessage.success('学段更新成功')
      } else {
        await api.post('/admin/grade-levels', data)
        ElMessage.success('学段创建成功')
      }
      
      gradeLevelDialogVisible.value = false
      fetchGradeLevels()
    } catch (error) {
      console.error('保存学段失败:', error)
      ElMessage.error(error.response?.data?.detail || '保存学段失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleDeleteGradeLevel = async (gradeLevel) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除学段 "${gradeLevel.display_name}" 吗？如果有诗词关联此学段，将无法删除。`,
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/admin/grade-levels/${gradeLevel.id}`)
    ElMessage.success('学段删除成功')
    fetchGradeLevels()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除学段失败:', error)
      ElMessage.error(error.response?.data?.detail || '删除学段失败')
    }
  }
}

// 教材版本管理方法
const fetchTextbookVersions = async () => {
  textbooksLoading.value = true
  try {
    const response = await api.get('/admin/textbook-versions')
    textbookVersions.value = response.data
  } catch (error) {
    console.error('获取教材版本列表失败:', error)
    ElMessage.error('获取教材版本列表失败')
  } finally {
    textbooksLoading.value = false
  }
}

const handleCreateTextbook = () => {
  isEditingTextbook.value = false
  textbookForm.value = {
    id: '',
    name: '',
    display_name: '',
    publisher: ''
  }
  textbookDialogVisible.value = true
}

const handleEditTextbook = (textbook) => {
  isEditingTextbook.value = true
  textbookForm.value = {
    id: textbook.id,
    name: textbook.name,
    display_name: textbook.display_name,
    publisher: textbook.publisher || ''
  }
  textbookDialogVisible.value = true
}

const handleSubmitTextbook = async () => {
  if (!textbookFormRef.value) return
  
  await textbookFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      const data = {
        name: textbookForm.value.name,
        display_name: textbookForm.value.display_name,
        publisher: textbookForm.value.publisher || null
      }
      
      if (isEditingTextbook.value) {
        await api.put(`/admin/textbook-versions/${textbookForm.value.id}`, data)
        ElMessage.success('教材版本更新成功')
      } else {
        await api.post('/admin/textbook-versions', data)
        ElMessage.success('教材版本创建成功')
      }
      
      textbookDialogVisible.value = false
      fetchTextbookVersions()
    } catch (error) {
      console.error('保存教材版本失败:', error)
      ElMessage.error(error.response?.data?.detail || '保存教材版本失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleDeleteTextbook = async (textbook) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除教材版本 "${textbook.display_name}" 吗？如果有诗词关联此版本，将无法删除。`,
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/admin/textbook-versions/${textbook.id}`)
    ElMessage.success('教材版本删除成功')
    fetchTextbookVersions()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除教材版本失败:', error)
      ElMessage.error(error.response?.data?.detail || '删除教材版本失败')
    }
  }
}

onMounted(() => {
  fetchGradeLevels()
  fetchTextbookVersions()
})
</script>

<style scoped>
.basic-data-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 18px;
}
</style>
