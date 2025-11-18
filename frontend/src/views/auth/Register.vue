<template>
  <div class="register-container">
    <el-card class="register-card">
      <div class="logo-section">
        <h1>创建账号</h1>
        <p class="subtitle">加入诗词里的山河</p>
      </div>
      
      <el-form 
        ref="formRef"
        :model="form" 
        :rules="rules"
        @submit.prevent="handleRegister"
      >
        <el-form-item prop="username">
          <el-input 
            v-model="form.username" 
            placeholder="请输入用户名"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        
        <el-form-item prop="email">
          <el-input 
            v-model="form.email" 
            placeholder="请输入邮箱"
            prefix-icon="Message"
            size="large"
          />
        </el-form-item>
        
        <el-form-item prop="password">
          <el-input 
            v-model="form.password" 
            type="password" 
            placeholder="请输入密码（至少6位）"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        
        <el-form-item prop="confirmPassword">
          <el-input 
            v-model="form.confirmPassword" 
            type="password" 
            placeholder="请确认密码"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        
        <el-form-item prop="role">
          <el-select 
            v-model="form.role" 
            placeholder="选择角色" 
            size="large"
            style="width: 100%"
          >
            <el-option label="教师 - 创建班级、生成教学资源" value="teacher">
              <div class="role-option">
                <span class="role-name">教师</span>
                <span class="role-desc">创建班级、生成教学资源</span>
              </div>
            </el-option>
            <el-option label="学生 - 加入班级、完成练习" value="student">
              <div class="role-option">
                <span class="role-name">学生</span>
                <span class="role-desc">加入班级、完成练习</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button 
            type="primary" 
            native-type="submit" 
            :loading="loading" 
            size="large"
            style="width: 100%"
          >
            注册
          </el-button>
        </el-form-item>
      </el-form>
      
      <div class="links">
        <router-link to="/login">已有账号？立即登录</router-link>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'

const router = useRouter()
const authStore = useAuthStore()

const formRef = ref(null)
const form = ref({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  role: 'teacher'
})
const loading = ref(false)

// 验证邮箱格式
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

// 验证确认密码
const validateConfirmPassword = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请确认密码'))
  } else if (value !== form.value.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度在 3 到 50 个字符', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_\u4e00-\u9fa5]+$/, message: '用户名只能包含字母、数字、下划线和中文', trigger: 'blur' }
  ],
  email: [
    { required: true, validator: validateEmail, trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 128, message: '密码长度在 6 到 128 个字符', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择角色', trigger: 'change' }
  ]
}

async function handleRegister() {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    loading.value = true
    
    // 提交注册数据（不包含confirmPassword）
    const { confirmPassword, ...registerData } = form.value
    const result = await authStore.register(registerData)
    
    loading.value = false
    
    if (result.success) {
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    } else {
      ElMessage.error(result.message)
    }
  })
}
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
}

.register-card {
  width: 100%;
  max-width: 500px;
  padding: 48px 40px;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
}

.logo-section {
  text-align: center;
  margin-bottom: 48px;
}

.logo-section h1 {
  font-size: 32px;
  color: #333;
  margin-bottom: 12px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

@supports not (-webkit-background-clip: text) {
  .logo-section h1 {
    color: #667eea;
    background: none;
  }
}

.subtitle {
  font-size: 16px;
  color: #666;
}

.role-option {
  display: flex;
  flex-direction: column;
}

.role-name {
  font-weight: 600;
  font-size: 14px;
}

.role-desc {
  font-size: 12px;
  color: #999;
  margin-top: 2px;
}

.links {
  text-align: center;
  margin-top: 24px;
}

.links a {
  color: #667eea;
  font-size: 15px;
  transition: color 0.3s;
  text-decoration: none;
}

.links a:hover {
  color: #764ba2;
  text-decoration: underline;
}

/* 响应式设计 */
@media (max-width: 767px) {
  .register-container {
    padding: 20px;
  }

  .register-card {
    padding: 32px 24px;
  }

  .logo-section h1 {
    font-size: 26px;
  }

  .subtitle {
    font-size: 14px;
  }

  .role-option {
    padding: 8px 0;
  }

  .role-name {
    font-size: 14px;
  }

  .role-desc {
    font-size: 12px;
  }
}
</style>
