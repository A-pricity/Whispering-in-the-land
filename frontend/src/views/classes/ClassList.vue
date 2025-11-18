<template>
  <div class="class-list-container">
    <div class="page-header">
      <div>
        <h1>{{ isTeacher ? '班级管理' : '我的班级' }}</h1>
        <p class="subtitle">
          {{ isTeacher ? '管理您的教学班级，组织学生开展教学活动' : '查看您已加入的班级和学习进度' }}
        </p>
      </div>
      <div class="header-actions">
        <el-button 
          v-if="isTeacher" 
          type="primary" 
          @click="showCreateDialog"
        >
          <el-icon><Plus /></el-icon>
          创建班级
        </el-button>
        <el-button 
          v-if="isStudent" 
          type="primary" 
          @click="handleJoinClass"
        >
          <el-icon><Plus /></el-icon>
          加入班级
        </el-button>
      </div>
    </div>

    <!-- 班级列表 -->
    <el-card v-loading="loading">
      <el-empty v-if="!loading && classes.length === 0" description="暂无班级">
        <el-button v-if="isTeacher" type="primary" @click="showCreateDialog">
          创建第一个班级
        </el-button>
        <el-button v-else type="primary" @click="handleJoinClass">
          加入班级
        </el-button>
      </el-empty>

      <div v-else class="classes-grid card-grid">
        <el-card 
          v-for="cls in classes" 
          :key="cls.id" 
          class="class-card"
          shadow="hover"
        >
          <div class="class-header">
            <div class="class-info">
              <h3 class="class-name">{{ cls.name }}</h3>
              <p class="class-desc">{{ cls.description || '暂无描述' }}</p>
            </div>
            <el-tag v-if="isTeacher" type="success" size="large">
              教师
            </el-tag>
            <el-tag v-else type="info" size="large">
              学生
            </el-tag>
          </div>

          <div class="class-stats">
            <div class="stat-item">
              <el-icon><User /></el-icon>
              <span>{{ cls.student_count || 0 }} 名学生</span>
            </div>
            <div v-if="isTeacher && cls.pending_count > 0" class="stat-item pending">
              <el-icon><Warning /></el-icon>
              <span>{{ cls.pending_count }} 个待审核</span>
            </div>
            <div class="stat-item">
              <el-icon><Calendar /></el-icon>
              <span>{{ formatDate(cls.created_at) }}</span>
            </div>
          </div>

          <div v-if="isTeacher" class="class-invite">
            <el-input 
              :value="cls.invite_code" 
              readonly
              size="small"
            >
              <template #prepend>邀请码</template>
              <template #append>
                <el-button 
                  :icon="CopyDocument" 
                  @click="handleCopyInviteCode(cls.invite_code)"
                />
              </template>
            </el-input>
          </div>

          <div class="class-actions">
            <el-button 
              type="primary" 
              text
              @click="handleViewDetail(cls.id)"
            >
              查看详情
            </el-button>
            <el-button 
              v-if="isTeacher" 
              type="success" 
              text
              @click="handleViewPerformance(cls.id)"
            >
              学情监控
            </el-button>
            <el-button 
              v-if="isStudent" 
              type="danger" 
              text
              @click="handleLeaveClass(cls.id)"
            >
              退出班级
            </el-button>
          </div>
        </el-card>
      </div>
    </el-card>

    <!-- 创建班级对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建班级"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        :rules="createRules"
        label-width="80px"
      >
        <el-form-item label="班级名称" prop="name">
          <el-input 
            v-model="createForm.name" 
            placeholder="请输入班级名称"
            maxlength="50"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="班级描述" prop="description">
          <el-input 
            v-model="createForm.description" 
            type="textarea"
            :rows="4"
            placeholder="请输入班级描述（可选）"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>

        <el-alert
          title="提示"
          type="info"
          :closable="false"
          show-icon
        >
          创建成功后将自动生成唯一的班级邀请码，学生可通过邀请码申请加入班级。
        </el-alert>
      </el-form>

      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="handleCreate"
          :loading="creating"
        >
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Plus, 
  User, 
  Warning, 
  Calendar, 
  CopyDocument 
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/api'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const classes = ref([])

const isTeacher = computed(() => authStore.isTeacher)
const isStudent = computed(() => authStore.isStudent)

// 创建班级对话框
const createDialogVisible = ref(false)
const createFormRef = ref(null)
const createForm = ref({
  name: '',
  description: ''
})
const creating = ref(false)

// 表单验证规则
const createRules = {
  name: [
    { required: true, message: '请输入班级名称', trigger: 'blur' },
    { min: 2, max: 50, message: '班级名称长度在2-50个字符', trigger: 'blur' }
  ]
}

// 获取班级列表
async function fetchClasses() {
  loading.value = true
  try {
    const endpoint = isTeacher.value ? '/classes' : '/classes/student/classes'
    const response = await api.get(endpoint)
    classes.value = response.data.classes || response.data || []
  } catch (error) {
    ElMessage.error('获取班级列表失败')
  } finally {
    loading.value = false
  }
}

// 跳转到加入班级页面
function handleJoinClass() {
  router.push({ name: 'JoinClass' })
}

// 显示创建对话框
function showCreateDialog() {
  createForm.value = {
    name: '',
    description: ''
  }
  createFormRef.value?.clearValidate()
  createDialogVisible.value = true
}

// 创建班级
async function handleCreate() {
  if (!createFormRef.value) return

  await createFormRef.value.validate(async (valid) => {
    if (!valid) return

    creating.value = true
    try {
      const response = await api.post('/classes', createForm.value)
      ElMessage.success('班级创建成功')
      createDialogVisible.value = false
      
      // 显示邀请码
      ElMessageBox.alert(
        `班级邀请码：${response.data.invite_code}`,
        '创建成功',
        {
          confirmButtonText: '确定',
          type: 'success'
        }
      )
      
      fetchClasses()
    } catch (error) {
      // 错误已在拦截器中处理
    } finally {
      creating.value = false
    }
  })
}

// 复制邀请码
function handleCopyInviteCode(inviteCode) {
  navigator.clipboard.writeText(inviteCode).then(() => {
    ElMessage.success('邀请码已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

// 查看班级详情
function handleViewDetail(classId) {
  router.push({ name: 'ClassDetail', params: { id: classId } })
}

// 查看学情监控
function handleViewPerformance(classId) {
  router.push({ name: 'StudentPerformance', params: { classId } })
}

// 退出班级
async function handleLeaveClass(classId) {
  try {
    await ElMessageBox.confirm(
      '确定要退出这个班级吗？退出后将无法查看班级内容。',
      '确认退出',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    try {
      await api.delete(`/classes/student/classes/${classId}`)
      ElMessage.success('已退出班级')
      fetchClasses()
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
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

onMounted(() => {
  fetchClasses()
})
</script>

<style scoped>
.class-list-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.header-actions {
  display: flex;
  gap: 12px;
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

.classes-grid {
  margin-top: var(--spacing-lg);
}

.class-card {
  transition: all 0.3s;
}

.class-card:hover {
  transform: translateY(-4px);
}

.class-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid #eee;
}

.class-info {
  flex: 1;
}

.class-name {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin: 0 0 8px 0;
}

.class-desc {
  font-size: 14px;
  color: #666;
  margin: 0;
  line-height: 1.5;
}

.class-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 15px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #666;
}

.stat-item.pending {
  color: #e6a23c;
  font-weight: 600;
}

.class-invite {
  margin-bottom: 15px;
}

.class-actions {
  display: flex;
  justify-content: flex-start;
  gap: 10px;
  padding-top: 15px;
  border-top: 1px solid #eee;
}

@media (max-width: 768px) {
  .class-list-container {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .classes-grid {
    grid-template-columns: 1fr;
  }
}
</style>
