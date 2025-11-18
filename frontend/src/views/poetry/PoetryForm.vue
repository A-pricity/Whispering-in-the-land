<template>
  <div class="poetry-form-container">
    <el-page-header @back="handleBack" title="返回">
      <template #content>
        <span class="page-title">{{ isEdit ? '编辑诗词' : '添加诗词' }}</span>
      </template>
    </el-page-header>

    <!-- 公共诗词提示 -->
    <el-alert
      v-if="isEdit && isPublicPoetry && !canEditPublicPoetry"
      type="warning"
      :closable="false"
      show-icon
      class="permission-alert"
    >
      <template #title>
        <strong>权限提示</strong>
      </template>
      <p>这是一首公共诗词，您没有权限编辑。只有管理员可以编辑公共诗词。</p>
      <p>如需修改，请联系管理员或创建一份副本到您的个人诗词库。</p>
    </el-alert>

    <el-card v-loading="loading" class="form-card">
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
        label-position="top"
        :disabled="isEdit && isPublicPoetry && !canEditPublicPoetry"
      >
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12">
            <el-form-item label="诗词标题" prop="title">
              <el-input
                v-model="form.title"
                placeholder="请输入诗词标题"
                maxlength="200"
                show-word-limit
              />
            </el-form-item>
          </el-col>

          <el-col :xs="24" :sm="12">
            <el-form-item label="作者" prop="author">
              <el-input
                v-model="form.author"
                placeholder="请输入作者名称"
                maxlength="100"
                show-word-limit
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :xs="24" :sm="8">
            <el-form-item label="朝代" prop="dynasty">
              <el-input
                v-model="form.dynasty"
                placeholder="请输入朝代"
                maxlength="50"
                show-word-limit
              />
            </el-form-item>
          </el-col>

          <el-col :xs="24" :sm="8">
            <el-form-item label="学段" prop="grade_level">
              <el-select
                v-model="form.grade_level"
                placeholder="请选择学段"
                clearable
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
          </el-col>

          <el-col :xs="24" :sm="8">
            <el-form-item label="教材版本" prop="textbook_version">
              <el-input
                v-model="form.textbook_version"
                placeholder="如：人教版"
                maxlength="50"
                show-word-limit
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="诗词内容" prop="content">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="10"
            placeholder="请输入诗词原文内容"
            maxlength="10000"
            show-word-limit
          />
          <div class="form-tip">
            <el-icon><InfoFilled /></el-icon>
            <span>请输入完整的诗词原文，支持换行</span>
          </div>
        </el-form-item>

        <el-form-item label="译文" prop="translation">
          <el-input
            v-model="form.translation"
            type="textarea"
            :rows="6"
            placeholder="请输入诗词译文（可选）"
            maxlength="10000"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="注释" prop="annotation">
          <el-input
            v-model="form.annotation"
            type="textarea"
            :rows="6"
            placeholder="请输入诗词注释（可选）"
            maxlength="10000"
            show-word-limit
          />
        </el-form-item>

        <el-form-item>
          <el-button 
            type="primary" 
            @click="handleSubmit" 
            :loading="submitting"
            :disabled="isEdit && isPublicPoetry && !canEditPublicPoetry"
          >
            {{ isEdit ? '保存修改' : '创建诗词' }}
          </el-button>
          <el-button @click="handleBack">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { InfoFilled } from '@element-plus/icons-vue'
import { GRADE_LEVEL_LABELS } from '@/utils/constants'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const loading = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const poetryData = ref(null)

const isEdit = computed(() => !!route.params.id)
const isPublicPoetry = computed(() => poetryData.value?.is_public === true)
const isOwnPoetry = computed(() => poetryData.value?.user_id === authStore.user?.id)
const canEditPublicPoetry = computed(() => {
  // 管理员可以编辑任何诗词
  if (authStore.user?.role === 'admin') return true
  // 如果是自己的诗词，可以编辑
  if (isOwnPoetry.value) return true
  // 其他情况不能编辑公共诗词
  return false
})

// 表单数据
const form = ref({
  title: '',
  author: '',
  dynasty: '',
  content: '',
  translation: '',
  annotation: '',
  grade_level: null,
  textbook_version: ''
})

// 表单验证规则
const rules = {
  title: [
    { required: true, message: '请输入诗词标题', trigger: 'blur' },
    { min: 1, max: 200, message: '标题长度在1-200个字符', trigger: 'blur' }
  ],
  author: [
    { required: true, message: '请输入作者名称', trigger: 'blur' },
    { min: 1, max: 100, message: '作者名称长度在1-100个字符', trigger: 'blur' }
  ],
  content: [
    { required: true, message: '请输入诗词内容', trigger: 'blur' },
    { min: 1, max: 10000, message: '内容长度在1-10000个字符', trigger: 'blur' }
  ]
}

// 获取诗词详情（编辑模式）
async function fetchPoetryDetail() {
  if (!isEdit.value) return

  loading.value = true
  try {
    const response = await api.get(`/poetry/${route.params.id}`)
    const poetry = response.data
    
    // 保存完整的诗词数据
    poetryData.value = poetry
    
    // 填充表单
    form.value = {
      title: poetry.title || '',
      author: poetry.author || '',
      dynasty: poetry.dynasty || '',
      content: poetry.content || '',
      translation: poetry.translation || '',
      annotation: poetry.annotation || '',
      grade_level: poetry.grade_level || null,
      textbook_version: poetry.textbook_version || ''
    }
    
    // 如果是公共诗词且用户没有编辑权限，显示提示
    if (isPublicPoetry.value && !canEditPublicPoetry.value) {
      ElMessage.warning('这是一首公共诗词，您没有编辑权限')
    }
  } catch (error) {
    ElMessage.error('获取诗词详情失败')
    handleBack()
  } finally {
    loading.value = false
  }
}

// 提交表单
async function handleSubmit() {
  if (!formRef.value) return
  
  // 检查是否有编辑权限
  if (isEdit.value && isPublicPoetry.value && !canEditPublicPoetry.value) {
    ElMessage.error('您没有权限编辑此公共诗词')
    return
  }

  await formRef.value.validate(async (valid) => {
    if (!valid) return

    submitting.value = true
    try {
      // 准备提交数据（移除空字符串）
      const submitData = {}
      Object.keys(form.value).forEach(key => {
        const value = form.value[key]
        if (value !== '' && value !== null) {
          submitData[key] = value
        }
      })

      if (isEdit.value) {
        // 更新诗词
        await api.put(`/poetry/${route.params.id}`, submitData)
        ElMessage.success('诗词更新成功')
      } else {
        // 创建诗词
        await api.post('/poetry', submitData)
        ElMessage.success('诗词创建成功')
      }

      handleBack()
    } catch (error) {
      // 如果是404错误，可能是权限问题
      if (error.response?.status === 404) {
        ElMessage.error('您没有权限编辑此诗词，或诗词不存在')
      }
      // 其他错误已在拦截器中处理
    } finally {
      submitting.value = false
    }
  })
}

// 返回
function handleBack() {
  router.push({ name: 'Poetry' })
}

onMounted(() => {
  fetchPoetryDetail()
})
</script>

<style scoped>
.poetry-form-container {
  padding: 20px;
  max-width: 1000px;
  margin: 0 auto;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.form-card {
  margin-top: 20px;
}

.form-tip {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 5px;
  font-size: 13px;
  color: #909399;
}

.permission-alert {
  margin-top: 20px;
  margin-bottom: 20px;
}

.permission-alert p {
  margin: 5px 0;
  line-height: 1.6;
}

@media (max-width: 768px) {
  .poetry-form-container {
    padding: 10px;
  }
}
</style>
