import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || null)
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))
  const tokenExpiry = ref(localStorage.getItem('tokenExpiry') || null)

  const isAuthenticated = computed(() => !!token.value)
  const userRole = computed(() => user.value?.role || null)
  const isTeacher = computed(() => user.value?.role === 'teacher')
  const isStudent = computed(() => user.value?.role === 'student')
  const isAdmin = computed(() => user.value?.role === 'admin')

  // 登录
  async function login(credentials) {
    try {
      const response = await api.post('/auth/login', credentials)
      const { access_token, user: userData } = response.data
      
      setAuthData(access_token, userData)
      
      return { success: true }
    } catch (error) {
      return { 
        success: false, 
        message: error.response?.data?.detail || '登录失败' 
      }
    }
  }

  // 注册
  async function register(userData) {
    try {
      const response = await api.post('/auth/register', userData)
      return { success: true, data: response.data }
    } catch (error) {
      return { 
        success: false, 
        message: error.response?.data?.detail || '注册失败' 
      }
    }
  }

  // 登出
  function logout() {
    token.value = null
    user.value = null
    tokenExpiry.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    localStorage.removeItem('tokenExpiry')
  }

  // 设置认证数据
  function setAuthData(accessToken, userData) {
    token.value = accessToken
    user.value = userData
    
    // JWT令牌有效期24小时
    const expiry = Date.now() + 24 * 60 * 60 * 1000
    tokenExpiry.value = expiry
    
    localStorage.setItem('token', accessToken)
    localStorage.setItem('user', JSON.stringify(userData))
    localStorage.setItem('tokenExpiry', expiry)
  }

  // 检查令牌是否即将过期（提前30分钟刷新）
  function shouldRefreshToken() {
    if (!tokenExpiry.value) return false
    const timeUntilExpiry = tokenExpiry.value - Date.now()
    return timeUntilExpiry < 30 * 60 * 1000 && timeUntilExpiry > 0
  }

  // 刷新令牌
  async function refreshToken() {
    try {
      const response = await api.post('/auth/refresh')
      const { access_token } = response.data
      
      token.value = access_token
      const expiry = Date.now() + 24 * 60 * 60 * 1000
      tokenExpiry.value = expiry
      
      localStorage.setItem('token', access_token)
      localStorage.setItem('tokenExpiry', expiry)
      
      return { success: true }
    } catch (error) {
      // 刷新失败，清除认证信息
      logout()
      return { success: false }
    }
  }

  // 更新用户信息
  function updateUser(userData) {
    user.value = { ...user.value, ...userData }
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  // 获取当前用户信息
  async function fetchCurrentUser() {
    try {
      console.log('Fetching current user from server...')
      const response = await api.get('/auth/me')
      console.log('Server response:', response.data)
      console.log('Avatar URL from server:', response.data.avatar_url)
      updateUser(response.data)
      console.log('User updated, current state:', user.value)
      return { success: true, data: response.data }
    } catch (error) {
      console.error('Failed to fetch current user:', error)
      return { 
        success: false, 
        message: error.response?.data?.detail || '获取用户信息失败' 
      }
    }
  }

  // 修改密码
  async function changePassword(oldPassword, newPassword) {
    try {
      await api.post('/auth/change-password', {
        old_password: oldPassword,
        new_password: newPassword
      })
      return { success: true }
    } catch (error) {
      return { 
        success: false, 
        message: error.response?.data?.detail || '修改密码失败' 
      }
    }
  }

  // 更新个人资料
  async function updateProfile(profileData) {
    try {
      const response = await api.put('/auth/me', profileData)
      updateUser(response.data)
      return { success: true, data: response.data }
    } catch (error) {
      return { 
        success: false, 
        message: error.response?.data?.detail || '更新资料失败' 
      }
    }
  }

  // 上传头像
  async function uploadAvatar(file) {
    try {
      const formData = new FormData()
      formData.append('file', file)
      
      const response = await api.post('/auth/avatar', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })
      
      console.log('Avatar upload response:', response.data)
      
      // 更新用户头像URL
      const avatarUrl = response.data.avatar_url
      updateUser({ avatar_url: avatarUrl })
      
      console.log('User updated with avatar_url:', avatarUrl)
      console.log('Current user state:', user.value)
      
      // 强制刷新用户信息以确保同步
      await fetchCurrentUser()
      
      return { success: true, data: response.data }
    } catch (error) {
      console.error('Avatar upload error:', error)
      return { 
        success: false, 
        message: error.response?.data?.detail || '头像上传失败' 
      }
    }
  }

  // 删除头像
  async function deleteAvatar() {
    try {
      await api.delete('/auth/avatar')
      
      // 清除用户头像URL
      updateUser({ avatar_url: null })
      
      return { success: true }
    } catch (error) {
      return { 
        success: false, 
        message: error.response?.data?.detail || '删除头像失败' 
      }
    }
  }

  return {
    token,
    user,
    tokenExpiry,
    isAuthenticated,
    userRole,
    isTeacher,
    isStudent,
    isAdmin,
    login,
    register,
    logout,
    setAuthData,
    shouldRefreshToken,
    refreshToken,
    updateUser,
    fetchCurrentUser,
    changePassword,
    updateProfile,
    uploadAvatar,
    deleteAvatar
  }
})
