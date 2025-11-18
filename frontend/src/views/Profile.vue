<template>
  <div class="profile-container">
    <div class="profile-header">
      <h1>个人中心</h1>
      <p class="subtitle">管理您的个人信息和账户设置</p>
    </div>

    <el-row :gutter="20">
      <!-- 左侧：头像和基本信息 -->
      <el-col :xs="24" :sm="24" :md="8" :lg="6">
        <el-card class="avatar-card">
          <div class="avatar-section">
            <AvatarUpload
              :current-avatar="user?.avatar_url"
              @upload="handleAvatarUpload"
              @remove="handleAvatarRemove"
            />
          </div>
          
          <div class="user-info">
            <h2>{{ user?.username }}</h2>
            <el-tag :type="roleTagType">{{ roleText }}</el-tag>
            <p class="email">{{ user?.email }}</p>
            <p class="join-date">加入时间：{{ formatDate(user?.created_at) }}</p>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：编辑表单 -->
      <el-col :xs="24" :sm="24" :md="16" :lg="18">
        <el-tabs v-model="activeTab" class="profile-tabs">
          <!-- 基本信息 -->
          <el-tab-pane label="基本信息" name="basic">
            <el-card>
              <el-form
                ref="profileFormRef"
                :model="profileForm"
                :rules="profileRules"
                label-width="100px"
              >
                <el-form-item label="用户名" prop="username">
                  <el-input 
                    v-model="profileForm.username" 
                    placeholder="请输入用户名"
                    disabled
                  />
                  <span class="form-tip">用户名不可修改</span>
                </el-form-item>

                <el-form-item label="邮箱" prop="email">
                  <el-input 
                    v-model="profileForm.email" 
                    placeholder="请输入邮箱"
                  />
                </el-form-item>

                <el-form-item label="真实姓名" prop="real_name">
                  <el-input 
                    v-model="profileForm.real_name" 
                    placeholder="请输入真实姓名（可选）"
                  />
                </el-form-item>

                <el-form-item label="个人简介" prop="bio">
                  <el-input 
                    v-model="profileForm.bio" 
                    type="textarea"
                    :rows="4"
                    placeholder="介绍一下自己吧..."
                    maxlength="200"
                    show-word-limit
                  />
                </el-form-item>

                <el-form-item>
                  <el-button 
                    type="primary" 
                    @click="handleUpdateProfile"
                    :loading="updatingProfile"
                  >
                    保存修改
                  </el-button>
                  <el-button @click="resetProfileForm">重置</el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>

          <!-- 修改密码 -->
          <el-tab-pane label="修改密码" name="password">
            <el-card>
              <el-form
                ref="passwordFormRef"
                :model="passwordForm"
                :rules="passwordRules"
                label-width="100px"
              >
                <el-form-item label="当前密码" prop="oldPassword">
                  <el-input 
                    v-model="passwordForm.oldPassword" 
                    type="password"
                    placeholder="请输入当前密码"
                    show-password
                  />
                </el-form-item>

                <el-form-item label="新密码" prop="newPassword">
                  <el-input 
                    v-model="passwordForm.newPassword" 
                    type="password"
                    placeholder="请输入新密码（至少6位）"
                    show-password
                  />
                </el-form-item>

                <el-form-item label="确认密码" prop="confirmPassword">
                  <el-input 
                    v-model="passwordForm.confirmPassword" 
                    type="password"
                    placeholder="请再次输入新密码"
                    show-password
                  />
                </el-form-item>

                <el-form-item>
                  <el-button 
                    type="primary" 
                    @click="handleChangePassword"
                    :loading="changingPassword"
                  >
                    修改密码
                  </el-button>
                  <el-button @click="resetPasswordForm">重置</el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>

          <!-- 账户信息 -->
          <el-tab-pane label="账户信息" name="account">
            <el-card>
              <el-descriptions :column="1" border>
                <el-descriptions-item label="用户ID">
                  {{ user?.id }}
                </el-descriptions-item>
                <el-descriptions-item label="用户名">
                  {{ user?.username }}
                </el-descriptions-item>
                <el-descriptions-item label="邮箱">
                  {{ user?.email }}
                </el-descriptions-item>
                <el-descriptions-item label="角色">
                  <el-tag :type="roleTagType">{{ roleText }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="注册时间">
                  {{ formatDate(user?.created_at) }}
                </el-descriptions-item>
                <el-descriptions-item label="最后登录">
                  {{ formatDate(user?.last_login) }}
                </el-descriptions-item>
              </el-descriptions>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UserFilled } from '@element-plus/icons-vue'
import AvatarUpload from '@/components/AvatarUpload.vue'

const authStore = useAuthStore()

const user = computed(() => authStore.user)
const activeTab = ref('basic')

// 个人资料表单
const profileFormRef = ref(null)
const profileForm = ref({
  username: '',
  email: '',
  real_name: '',
  bio: ''
})
const updatingProfile = ref(false)

// 密码修改表单
const passwordFormRef = ref(null)
const passwordForm = ref({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})
const changingPassword = ref(false)

// 角色显示
const roleText = computed(() => {
  const roleMap = {
    teacher: '教师',
    student: '学生',
    admin: '管理员'
  }
  return roleMap[user.value?.role] || '未知'
})

const roleTagType = computed(() => {
  const typeMap = {
    teacher: 'success',
    student: 'primary',
    admin: 'danger'
  }
  return typeMap[user.value?.role] || 'info'
})

// 验证邮箱
const validateEmail = (rule, value, callback) => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!value) {
    callback(new Error('请输入邮箱'))
  } else if (!emailRegex.test(value)) {
    callback(new Error('请输入有效的邮箱地址'))
  } else {
    callback()
  }
}

// 验证新密码
const validateNewPassword = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请输入新密码'))
  } else if (value.length < 6) {
    callback(new Error('密码长度至少6个字符'))
  } else if (value === passwordForm.value.oldPassword) {
    callback(new Error('新密码不能与当前密码相同'))
  } else {
    callback()
  }
}

// 验证确认密码
const validateConfirmPassword = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请确认新密码'))
  } else if (value !== passwordForm.value.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const profileRules = {
  email: [
    { required: true, validator: validateEmail, trigger: 'blur' }
  ],
  real_name: [
    { max: 50, message: '真实姓名不能超过50个字符', trigger: 'blur' }
  ],
  bio: [
    { max: 200, message: '个人简介不能超过200个字符', trigger: 'blur' }
  ]
}

const passwordRules = {
  oldPassword: [
    { required: true, message: '请输入当前密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, validator: validateNewPassword, trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

// 初始化表单数据
function initProfileForm() {
  profileForm.value = {
    username: user.value?.username || '',
    email: user.value?.email || '',
    real_name: user.value?.real_name || '',
    bio: user.value?.bio || ''
  }
}

// 重置个人资料表单
function resetProfileForm() {
  initProfileForm()
  profileFormRef.value?.clearValidate()
}

// 重置密码表单
function resetPasswordForm() {
  passwordForm.value = {
    oldPassword: '',
    newPassword: '',
    confirmPassword: ''
  }
  passwordFormRef.value?.clearValidate()
}

// 处理头像上传
async function handleAvatarUpload(file, progressCallback) {
  try {
    const result = await authStore.uploadAvatar(file)
    
    if (!result.success) {
      throw new Error(result.message)
    }
    
    // 上传成功后更新进度到100%
    if (progressCallback) {
      progressCallback(100)
    }
  } catch (error) {
    throw error
  }
}

// 处理头像删除
async function handleAvatarRemove() {
  try {
    await ElMessageBox.confirm(
      '确定要删除头像吗？',
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const result = await authStore.deleteAvatar()
    
    if (result.success) {
      ElMessage.success('头像已删除')
    } else {
      ElMessage.error(result.message)
    }
  } catch (error) {
    // 用户取消或删除失败
    if (error !== 'cancel') {
      ElMessage.error('删除头像失败')
    }
  }
}

// 更新个人资料
async function handleUpdateProfile() {
  if (!profileFormRef.value) return

  await profileFormRef.value.validate(async (valid) => {
    if (!valid) return

    updatingProfile.value = true
    const result = await authStore.updateProfile({
      email: profileForm.value.email,
      real_name: profileForm.value.real_name,
      bio: profileForm.value.bio
    })
    updatingProfile.value = false

    if (result.success) {
      ElMessage.success('个人资料更新成功')
    } else {
      ElMessage.error(result.message)
    }
  })
}

// 修改密码
async function handleChangePassword() {
  if (!passwordFormRef.value) return

  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return

    changingPassword.value = true
    const result = await authStore.changePassword(
      passwordForm.value.oldPassword,
      passwordForm.value.newPassword
    )
    changingPassword.value = false

    if (result.success) {
      ElMessage.success('密码修改成功，请重新登录')
      resetPasswordForm()
      
      // 3秒后自动登出
      setTimeout(() => {
        authStore.logout()
        window.location.href = '/login'
      }, 3000)
    } else {
      ElMessage.error(result.message)
    }
  })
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
  initProfileForm()
})
</script>

<style scoped>
.profile-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.profile-header {
  margin-bottom: 30px;
}

.profile-header h1 {
  font-size: 28px;
  color: #333;
  margin-bottom: 8px;
}

.subtitle {
  font-size: 14px;
  color: #666;
}

.avatar-card {
  margin-bottom: 20px;
}

.avatar-section {
  padding: 0;
  border-bottom: 1px solid #eee;
  margin-bottom: 20px;
}

.user-info {
  text-align: center;
}

.user-info h2 {
  font-size: 20px;
  margin-bottom: 10px;
  color: #333;
}

.user-info .email {
  color: #666;
  margin: 10px 0;
  font-size: 14px;
}

.user-info .join-date {
  color: #999;
  font-size: 12px;
  margin-top: 5px;
}

.profile-tabs {
  margin-top: 0;
}

.form-tip {
  font-size: 12px;
  color: #999;
  margin-left: 10px;
}

@media (max-width: 768px) {
  .profile-container {
    padding: 10px;
  }
  
  .avatar-card {
    margin-bottom: 15px;
  }
}
</style>
