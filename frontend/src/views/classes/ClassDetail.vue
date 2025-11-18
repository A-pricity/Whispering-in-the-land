<template>
  <div class="class-detail-container">
    <!-- 返回按钮 -->
    <el-page-header @back="handleBack" class="page-header">
      <template #content>
        <span class="page-title">班级详情</span>
      </template>
    </el-page-header>

    <el-card v-loading="loading" class="class-info-card">
      <template v-if="classInfo">
        <div class="class-header">
          <div class="class-main-info">
            <h2>{{ classInfo.name }}</h2>
            <p class="class-description">{{ classInfo.description || '暂无描述' }}</p>
            <div v-if="!isTeacher && classInfo.teacher_name" class="teacher-info">
              <el-icon><User /></el-icon>
              <span>教师：{{ classInfo.teacher_name }}</span>
            </div>
          </div>
          <el-tag v-if="isTeacher" type="success" size="large">
            教师
          </el-tag>
          <el-tag v-else type="info" size="large">
            学生
          </el-tag>
        </div>

        <el-divider />

        <div class="class-meta">
          <div class="meta-item">
            <span class="meta-label">创建时间：</span>
            <span>{{ formatDateTime(classInfo.created_at) }}</span>
          </div>
          <div v-if="isTeacher" class="meta-item">
            <span class="meta-label">邀请码：</span>
            <el-tag type="primary" size="large">{{ classInfo.invite_code }}</el-tag>
            <el-button 
              :icon="CopyDocument" 
              size="small"
              @click="handleCopyInviteCode"
            >
              复制
            </el-button>
          </div>
          <div class="meta-item">
            <span class="meta-label">学生人数：</span>
            <span>{{ students.length }} 人</span>
          </div>
          <div v-if="isTeacher && pendingApplications.length > 0" class="meta-item">
            <span class="meta-label">待审核：</span>
            <el-tag type="warning">{{ pendingApplications.length }} 个申请</el-tag>
          </div>
        </div>
      </template>
    </el-card>

    <!-- 待审核申请（仅教师可见） -->
    <el-card 
      v-if="isTeacher && pendingApplications.length > 0" 
      class="pending-card"
    >
      <template #header>
        <div class="card-header">
          <span>待审核申请</span>
          <el-badge :value="pendingApplications.length" type="warning" />
        </div>
      </template>

      <el-table :data="pendingApplications" stripe>
        <el-table-column prop="student_username" label="学生" width="150" />
        <el-table-column prop="student_email" label="邮箱" />
        <el-table-column prop="created_at" label="申请时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button 
              type="success" 
              size="small"
              @click="handleApprove(row.id)"
              :loading="row.approving"
            >
              批准
            </el-button>
            <el-button 
              type="danger" 
              size="small"
              @click="handleReject(row.id)"
              :loading="row.rejecting"
            >
              拒绝
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 学生列表 -->
    <el-card class="students-card">
      <template #header>
        <div class="card-header">
          <span>班级学生</span>
          <el-input
            v-model="searchKeyword"
            placeholder="搜索学生姓名或邮箱"
            style="width: 250px"
            clearable
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
      </template>

      <el-empty v-if="filteredStudents.length === 0" description="暂无学生" />

      <el-table v-else :data="filteredStudents" stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="username" label="姓名" width="150">
          <template #default="{ row }">
            <div class="student-info">
              <el-avatar :size="32" :src="row.avatar_url" :icon="UserFilled" />
              <span>{{ row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="joined_at" label="加入时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.joined_at) }}
          </template>
        </el-table-column>
        <el-table-column v-if="isTeacher" label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button 
              type="danger" 
              size="small"
              text
              @click="handleRemoveStudent(row.id)"
            >
              移除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  CopyDocument, 
  Search, 
  UserFilled,
  User
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const loading = ref(false)
const classInfo = ref(null)
const students = ref([])
const pendingApplications = ref([])
const searchKeyword = ref('')

const isTeacher = computed(() => authStore.isTeacher)
const classId = computed(() => route.params.id)

// 过滤后的学生列表
const filteredStudents = computed(() => {
  if (!searchKeyword.value) return students.value
  
  const keyword = searchKeyword.value.toLowerCase()
  return students.value.filter(student => 
    student.username.toLowerCase().includes(keyword) ||
    student.email.toLowerCase().includes(keyword)
  )
})

// 获取班级详情
async function fetchClassDetail() {
  loading.value = true
  try {
    // 获取班级基本信息
    const classResponse = await api.get(`/classes/${classId.value}`)
    classInfo.value = classResponse.data
    
    // 获取班级学生列表（教师和学生都可以查看）
    try {
      const studentsResponse = await api.get(`/classes/${classId.value}/students`)
      console.log('学生列表响应:', studentsResponse)
      console.log('学生数据:', studentsResponse.data)
      students.value = studentsResponse.data || []
      console.log('students.value:', students.value)
    } catch (studentsError) {
      console.error('获取学生列表失败:', studentsError)
      console.error('错误详情:', studentsError.response)
      students.value = []
    }
    
    // 如果是教师，获取待审核申请
    if (isTeacher.value) {
      fetchPendingApplications()
    }
  } catch (error) {
    ElMessage.error('获取班级详情失败')
    // 如果获取失败，返回班级列表
    router.push({ name: 'Classes' })
  } finally {
    loading.value = false
  }
}

// 获取待审核申请
async function fetchPendingApplications() {
  try {
    const response = await api.get(`/classes/${classId.value}/applications`)
    pendingApplications.value = response.data.applications || []
  } catch (error) {
    console.error('获取待审核申请失败:', error)
  }
}

// 批准申请
async function handleApprove(applicationId) {
  const application = pendingApplications.value.find(app => app.id === applicationId)
  if (!application) return
  
  application.approving = true
  try {
    await api.put(`/classes/${classId.value}/applications/${applicationId}/approve`)
    ElMessage.success('已批准学生加入')
    fetchClassDetail()
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    application.approving = false
  }
}

// 拒绝申请
async function handleReject(applicationId) {
  const application = pendingApplications.value.find(app => app.id === applicationId)
  if (!application) return
  
  try {
    await ElMessageBox.confirm(
      '确定要拒绝这个加入申请吗？',
      '确认拒绝',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    application.rejecting = true
    try {
      await api.put(`/classes/${classId.value}/applications/${applicationId}/reject`)
      ElMessage.success('已拒绝申请')
      fetchClassDetail()
    } catch (error) {
      // 错误已在拦截器中处理
    } finally {
      application.rejecting = false
    }
  } catch {
    // 用户取消
  }
}

// 移除学生
async function handleRemoveStudent(studentId) {
  try {
    await ElMessageBox.confirm(
      '确定要将该学生移出班级吗？',
      '确认移除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    try {
      await api.delete(`/classes/${classId.value}/students/${studentId}`)
      ElMessage.success('学生已移除')
      fetchClassDetail()
    } catch (error) {
      // 错误已在拦截器中处理
    }
  } catch {
    // 用户取消
  }
}

// 复制邀请码
function handleCopyInviteCode() {
  if (!classInfo.value) return
  
  navigator.clipboard.writeText(classInfo.value.invite_code).then(() => {
    ElMessage.success('邀请码已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

// 返回
function handleBack() {
  router.push({ name: 'Classes' })
}

// 格式化日期时间
function formatDateTime(dateString) {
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
  fetchClassDetail()
})
</script>

<style scoped>
.class-detail-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
}

.class-info-card {
  margin-bottom: 20px;
}

.class-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.class-main-info h2 {
  font-size: 24px;
  color: #333;
  margin: 0 0 10px 0;
}

.class-description {
  font-size: 14px;
  color: #666;
  margin: 0 0 8px 0;
  line-height: 1.6;
}

.teacher-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #409EFF;
  margin-top: 8px;
}

.class-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.meta-label {
  color: #666;
  font-weight: 600;
}

.pending-card {
  margin-bottom: 20px;
}

.students-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.student-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

@media (max-width: 768px) {
  .class-detail-container {
    padding: 10px;
  }

  .class-meta {
    flex-direction: column;
    gap: 10px;
  }
}
</style>
