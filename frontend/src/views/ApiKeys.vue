<template>
  <div class="api-keys-container">
    <div class="page-header">
      <div>
        <h1>API密钥管理</h1>
        <p class="subtitle">管理您的AI服务API密钥，支持多服务商配置</p>
      </div>
      <el-button type="primary" @click="showAddDialog">
        <el-icon><Plus /></el-icon>
        添加密钥
      </el-button>
    </div>

    <!-- 密钥列表 -->
    <el-card v-loading="loading">
      <el-empty v-if="!loading && apiKeys.length === 0" description="暂无API密钥">
        <el-button type="primary" @click="showAddDialog">添加第一个密钥</el-button>
      </el-empty>

      <div v-else class="keys-grid">
        <el-card 
          v-for="key in apiKeys" 
          :key="key.id" 
          class="key-card"
          :class="{ 'active-key': key.is_active }"
        >
          <div class="key-header">
            <div class="key-info">
              <div class="provider-badge" :class="`provider-${key.provider}`">
                {{ providerNames[key.provider] }}
              </div>
              <el-tag :type="functionTypeColors[key.function_type]" size="small">
                {{ functionTypeNames[key.function_type] }}
              </el-tag>
            </div>
            <el-switch
              v-model="key.is_active"
              @change="handleToggleActive(key)"
              :loading="key.toggling"
            />
          </div>

          <div class="key-content">
            <div class="key-name">{{ key.name || '未命名密钥' }}</div>
            <div class="key-value">
              <el-input 
                :value="key.masked_key" 
                readonly
                size="small"
              >
                <template #append>
                  <el-button 
                    :icon="View" 
                    @click="handleCopyKey(key.masked_key)"
                    title="复制"
                  />
                </template>
              </el-input>
            </div>
            <div class="key-meta">
              <span>创建时间：{{ formatDate(key.created_at) }}</span>
            </div>
          </div>

          <div class="key-actions">
            <el-button 
              type="danger" 
              size="small" 
              text
              @click="handleDelete(key)"
              :loading="key.deleting"
            >
              删除
            </el-button>
          </div>
        </el-card>
      </div>
    </el-card>

    <!-- 添加密钥对话框 -->
    <el-dialog
      v-model="addDialogVisible"
      title="添加API密钥"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="addFormRef"
        :model="addForm"
        :rules="addRules"
        label-width="100px"
      >
        <el-form-item label="服务商" prop="provider">
          <el-select 
            v-model="addForm.provider" 
            placeholder="选择AI服务商"
            style="width: 100%"
          >
            <el-option
              v-for="(name, value) in providerNames"
              :key="value"
              :label="name"
              :value="value"
            >
              <div class="provider-option">
                <span class="provider-name">{{ name }}</span>
                <span class="provider-desc">{{ providerDescriptions[value] }}</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="功能类型" prop="function_type">
          <el-select 
            v-model="addForm.function_type" 
            placeholder="选择功能类型"
            style="width: 100%"
          >
            <el-option
              v-for="(name, value) in functionTypeNames"
              :key="value"
              :label="name"
              :value="value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="密钥名称" prop="name">
          <el-input 
            v-model="addForm.name" 
            placeholder="为密钥起个名字（可选）"
          />
        </el-form-item>

        <el-form-item label="API密钥" prop="api_key">
          <el-input 
            v-model="addForm.api_key" 
            type="textarea"
            :rows="3"
            placeholder="请输入API密钥"
            show-password
          />
        </el-form-item>

        <el-alert
          title="提示"
          type="info"
          :closable="false"
          show-icon
        >
          <template #default>
            <ul class="tips-list">
              <li>API密钥将被加密存储，确保安全</li>
              <li>每个功能类型只能激活一个密钥</li>
              <li>激活新密钥会自动停用该功能类型的其他密钥</li>
            </ul>
          </template>
        </el-alert>
      </el-form>

      <template #footer>
        <el-button @click="addDialogVisible = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="handleAdd"
          :loading="adding"
        >
          添加
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, View } from '@element-plus/icons-vue'
import api from '@/utils/api'

const loading = ref(false)
const apiKeys = ref([])

// 添加对话框
const addDialogVisible = ref(false)
const addFormRef = ref(null)
const addForm = ref({
  provider: '',
  function_type: '',
  name: '',
  api_key: ''
})
const adding = ref(false)

// 服务商配置
const providerNames = {
  modelscope: '魔搭 ModelScope',
  zhipu: '智谱 Zhipu',
  openai: 'OpenAI'
}

const providerDescriptions = {
  modelscope: '阿里云魔搭社区',
  zhipu: '智谱AI GLM系列',
  openai: 'OpenAI GPT系列'
}

// 功能类型配置
const functionTypeNames = {
  TEXT_GENERATION: '文本生成',
  IMAGE_GENERATION: '图像生成',
  SPEECH_SYNTHESIS: '语音合成',
  SPEECH_RECOGNITION: '语音识别'
}

const functionTypeColors = {
  TEXT_GENERATION: 'primary',
  IMAGE_GENERATION: 'success',
  SPEECH_SYNTHESIS: 'warning',
  SPEECH_RECOGNITION: 'info'
}

// 表单验证规则
const addRules = {
  provider: [
    { required: true, message: '请选择服务商', trigger: 'change' }
  ],
  function_type: [
    { required: true, message: '请选择功能类型', trigger: 'change' }
  ],
  api_key: [
    { required: true, message: '请输入API密钥', trigger: 'blur' },
    { min: 10, message: 'API密钥长度至少10个字符', trigger: 'blur' }
  ]
}

// 获取密钥列表
async function fetchApiKeys() {
  loading.value = true
  try {
    const response = await api.get('/api-keys')
    apiKeys.value = response.data.keys || []
  } catch (error) {
    ElMessage.error('获取密钥列表失败')
  } finally {
    loading.value = false
  }
}

// 显示添加对话框
function showAddDialog() {
  addForm.value = {
    provider: '',
    function_type: '',
    name: '',
    api_key: ''
  }
  addFormRef.value?.clearValidate()
  addDialogVisible.value = true
}

// 添加密钥
async function handleAdd() {
  if (!addFormRef.value) return

  await addFormRef.value.validate(async (valid) => {
    if (!valid) return

    adding.value = true
    try {
      await api.post('/api-keys', addForm.value)
      ElMessage.success('密钥添加成功')
      addDialogVisible.value = false
      fetchApiKeys()
    } catch (error) {
      // 错误已在拦截器中处理
    } finally {
      adding.value = false
    }
  })
}

// 切换激活状态
async function handleToggleActive(key) {
  key.toggling = true
  try {
    if (key.is_active) {
      await api.put(`/api-keys/${key.id}/activate`)
      ElMessage.success('密钥已激活')
    } else {
      await api.put(`/api-keys/${key.id}/deactivate`)
      ElMessage.success('密钥已停用')
    }
    fetchApiKeys()
  } catch (error) {
    // 恢复开关状态
    key.is_active = !key.is_active
  } finally {
    key.toggling = false
  }
}

// 复制密钥
function handleCopyKey(maskedKey) {
  navigator.clipboard.writeText(maskedKey).then(() => {
    ElMessage.success('已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

// 删除密钥
async function handleDelete(key) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个API密钥吗？此操作不可恢复。',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    key.deleting = true
    try {
      await api.delete(`/api-keys/${key.id}`)
      ElMessage.success('密钥已删除')
      fetchApiKeys()
    } catch (error) {
      // 错误已在拦截器中处理
    } finally {
      key.deleting = false
    }
  } catch {
    // 用户取消删除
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
  fetchApiKeys()
})
</script>

<style scoped>
.api-keys-container {
  padding: 20px;
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
  box-sizing: border-box;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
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

.keys-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
  width: 100%;
}

.key-card {
  transition: all 0.3s;
  border: 2px solid transparent;
  width: 100%;
  box-sizing: border-box;
}

.key-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.key-card.active-key {
  border-color: #409eff;
  background: #f0f9ff;
}

.key-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.key-info {
  display: flex;
  gap: 10px;
  align-items: center;
}

.provider-badge {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  font-weight: 600;
  color: white;
  white-space: nowrap;
}

.provider-badge.provider-MODELSCOPE {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.provider-badge.provider-ZHIPU {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.provider-badge.provider-OPENAI {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.key-content {
  margin-bottom: 15px;
}

.key-name {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 10px;
}

.key-value {
  margin-bottom: 10px;
}

.key-meta {
  font-size: 12px;
  color: #999;
}

.key-actions {
  display: flex;
  justify-content: flex-end;
  padding-top: 10px;
  border-top: 1px solid #eee;
}

.provider-option {
  display: flex;
  flex-direction: column;
}

.provider-name {
  font-weight: 600;
  font-size: 14px;
}

.provider-desc {
  font-size: 12px;
  color: #999;
  margin-top: 2px;
}

.tips-list {
  margin: 0;
  padding-left: 20px;
  font-size: 13px;
  line-height: 1.8;
}

.tips-list li {
  margin: 5px 0;
}

@media (max-width: 768px) {
  .api-keys-container {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .keys-grid {
    grid-template-columns: 1fr;
  }
}
</style>
