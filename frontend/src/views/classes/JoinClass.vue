<template>
  <div class="join-class-container">
    <el-card class="join-card">
      <div class="join-header">
        <el-icon class="header-icon" :size="48" color="#409EFF">
          <School />
        </el-icon>
        <h2>加入班级</h2>
        <p class="subtitle">输入教师提供的邀请码加入班级</p>
      </div>

      <el-form
        ref="joinFormRef"
        :model="joinForm"
        :rules="joinRules"
        label-position="top"
        class="join-form"
      >
        <el-form-item label="班级邀请码" prop="invite_code">
          <el-input
            v-model="joinForm.invite_code"
            placeholder="请输入6位邀请码"
            size="large"
            maxlength="6"
            show-word-limit
            clearable
            @keyup.enter="handleJoin"
          >
            <template #prefix>
              <el-icon><Key /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-alert
          title="提示"
          type="info"
          :closable="false"
          show-icon
          class="info-alert"
        >
          请向您的教师索取班级邀请码。提交申请后，需要等待教师审核批准。
        </el-alert>

        <el-button
          type="primary"
          size="large"
          :loading="joining"
          @click="handleJoin"
          class="join-button"
        >
          <el-icon v-if="!joining"><Check /></el-icon>
          {{ joining ? '提交中...' : '提交申请' }}
        </el-button>

        <el-button
          size="large"
          @click="handleBack"
          class="back-button"
        >
          返回班级列表
        </el-button>
      </el-form>

      <!-- 最近加入的班级 -->
      <div v-if="recentClasses.length > 0" class="recent-classes">
        <el-divider />
        <h3>我的班级</h3>
        <div class="recent-list">
          <div
            v-for="cls in recentClasses"
            :key="cls.id"
            class="recent-item"
            @click="handleViewClass(cls.id)"
          >
            <div class="recent-info">
              <span class="recent-name">{{ cls.name }}</span>
              <span class="recent-teacher">教师: {{ cls.teacher_name || '未知' }}</span>
            </div>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  School,
  Key,
  Check,
  ArrowRight
} from '@element-plus/icons-vue'
import api from '@/utils/api'

const router = useRouter()

const joinFormRef = ref(null)
const joinForm = ref({
  invite_code: ''
})
const joining = ref(false)
const recentClasses = ref([])

// 表单验证规则
const joinRules = {
  invite_code: [
    { required: true, message: '请输入班级邀请码', trigger: 'blur' },
    { len: 6, message: '邀请码为6位字符', trigger: 'blur' },
    { pattern: /^[A-Z0-9]+$/, message: '邀请码只能包含大写字母和数字', trigger: 'blur' }
  ]
}

// 加入班级
async function handleJoin() {
  if (!joinFormRef.value) return

  try {
    // 验证表单
    const valid = await joinFormRef.value.validate()
    if (!valid) return

    joining.value = true
    
    await api.post('/classes/join', {
      invite_code: joinForm.value.invite_code.toUpperCase()
    })

    ElMessage.success('加入申请已提交，请等待教师审核')

    // 清空表单
    joinForm.value.invite_code = ''
    joinFormRef.value.clearValidate()

    // 刷新最近班级列表
    await fetchRecentClasses()
    
  } catch (error) {
    console.error('加入班级失败:', error)
    // 错误已在拦截器中处理
  } finally {
    joining.value = false
  }
}

// 获取最近加入的班级
async function fetchRecentClasses() {
  try {
    const response = await api.get('/classes/student/classes')
    recentClasses.value = (response.data || []).slice(0, 3)
  } catch (error) {
    console.error('获取班级列表失败:', error)
  }
}

// 查看班级详情
function handleViewClass(classId) {
  router.push({ name: 'ClassDetail', params: { id: classId } })
}

// 返回班级列表
function handleBack() {
  router.push({ name: 'Classes' })
}

onMounted(() => {
  fetchRecentClasses()
})
</script>

<style scoped>
.join-class-container {
  min-height: calc(100vh - 120px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.join-card {
  width: 100%;
  max-width: 500px;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.join-header {
  text-align: center;
  margin-bottom: 30px;
}

.header-icon {
  margin-bottom: 16px;
}

.join-header h2 {
  font-size: 28px;
  color: #333;
  margin: 0 0 8px 0;
}

.subtitle {
  font-size: 14px;
  color: #666;
  margin: 0;
}

.join-form {
  margin-top: 30px;
}

.info-alert {
  margin-bottom: 24px;
}

.join-button {
  width: 100%;
  margin-bottom: 12px;
  font-size: 16px;
  height: 48px;
}

.back-button {
  width: 100%;
  height: 48px;
}

.recent-classes {
  margin-top: 30px;
}

.recent-classes h3 {
  font-size: 16px;
  color: #333;
  margin: 20px 0 16px 0;
}

.recent-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.recent-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.recent-item:hover {
  background: #e8eaf0;
  transform: translateX(4px);
}

.recent-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.recent-name {
  font-size: 15px;
  font-weight: 600;
  color: #333;
}

.recent-teacher {
  font-size: 13px;
  color: #666;
}

@media (max-width: 768px) {
  .join-class-container {
    padding: 10px;
    align-items: flex-start;
    padding-top: 40px;
  }

  .join-card {
    max-width: 100%;
  }

  .join-header h2 {
    font-size: 24px;
  }
}
</style>
