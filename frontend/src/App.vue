<script setup>
import { onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useAchievementsStore } from '@/stores/achievements'
import { wsClient } from '@/utils/websocket'

const authStore = useAuthStore()
const achievementsStore = useAchievementsStore()

// WebSocket消息处理
const handleAchievementUnlocked = (data) => {
  achievementsStore.handleAchievementUnlocked(data)
}

const handleProgressUpdate = (data) => {
  achievementsStore.handleProgressUpdate(data)
}

onMounted(async () => {
  console.log('App mounted, checking auth status...')
  console.log('isAuthenticated:', authStore.isAuthenticated)
  console.log('user:', authStore.user)
  console.log('token:', authStore.token)
  
  // 如果用户已登录，刷新用户信息并建立WebSocket连接
  if (authStore.isAuthenticated && authStore.user?.id && authStore.token) {
    console.log('User is authenticated, fetching current user...')
    // 从服务器获取最新的用户信息（包括头像）
    await authStore.fetchCurrentUser()
    
    wsClient.connect(authStore.user.id, authStore.token)
    
    // 监听成就相关消息
    wsClient.on('achievement_unlocked', handleAchievementUnlocked)
    wsClient.on('achievement_progress', handleProgressUpdate)
  }
})

onUnmounted(() => {
  // 移除监听器
  wsClient.off('achievement_unlocked', handleAchievementUnlocked)
  wsClient.off('achievement_progress', handleProgressUpdate)
  
  wsClient.disconnect()
})
</script>

<template>
  <div id="app">
    <router-view />
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
    'Noto Sans', sans-serif, 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol',
    'Noto Color Emoji';
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: 100vh;
}

a {
  text-decoration: none;
  color: inherit;
}
</style>
