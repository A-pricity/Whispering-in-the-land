import { ref } from 'vue'
import { ElMessage } from 'element-plus'

class WebSocketClient {
  constructor() {
    this.ws = null
    this.reconnectTimer = null
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.reconnectDelay = 3000
    this.listeners = new Map()
    this.isConnected = ref(false)
  }

  connect(userId, token) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      return
    }

    if (!token) {
      console.warn('WebSocket连接需要认证token')
      return
    }

    const wsUrl = `${import.meta.env.VITE_WS_BASE_URL}/${userId}?token=${token}`
    
    try {
      this.ws = new WebSocket(wsUrl)
      
      this.ws.onopen = () => {
        console.log('WebSocket连接已建立')
        this.isConnected.value = true
        this.reconnectAttempts = 0
        
        // 启动心跳
        this.startHeartbeat()
      }
      
      this.ws.onmessage = (event) => {
        try {
          // 处理心跳响应
          if (event.data === 'pong') {
            return
          }
          
          const data = JSON.parse(event.data)
          this.handleMessage(data)
        } catch (error) {
          console.error('解析WebSocket消息失败:', error)
        }
      }
      
      this.ws.onerror = (error) => {
        console.error('WebSocket错误:', error)
        this.isConnected.value = false
      }
      
      this.ws.onclose = () => {
        console.log('WebSocket连接已关闭')
        this.isConnected.value = false
        this.stopHeartbeat()
        // 保存 token 用于重连
        this.attemptReconnect(userId, token)
      }
    } catch (error) {
      console.error('WebSocket连接失败:', error)
      this.attemptReconnect(userId, token)
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.stopHeartbeat()
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
  }

  attemptReconnect(userId, token) {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.warn('WebSocket连接失败次数过多，已停止重连')
      return
    }

    this.reconnectAttempts++
    console.log(`尝试重新连接 (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`)
    
    this.reconnectTimer = setTimeout(() => {
      this.connect(userId, token)
    }, this.reconnectDelay)
  }

  startHeartbeat() {
    this.heartbeatTimer = setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send('ping')
      }
    }, 30000) // 每30秒发送一次心跳
  }

  stopHeartbeat() {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }

  handleMessage(data) {
    try {
      const { type, ...payload } = data
      
      // 验证消息类型
      if (!type) {
        console.warn('Received WebSocket message without type:', data)
        return
      }
      
      // 特殊处理成就消息
      if (type === 'achievement_unlocked' || type === 'achievement_progress') {
        this.handleAchievementMessage(type, data)
      }
      
      // 触发对应类型的监听器
      if (this.listeners.has(type)) {
        const callbacks = this.listeners.get(type)
        callbacks.forEach(callback => {
          try {
            callback(payload)
          } catch (error) {
            console.error(`Error in ${type} listener:`, error)
          }
        })
      }
      
      // 触发通用监听器
      if (this.listeners.has('*')) {
        const callbacks = this.listeners.get('*')
        callbacks.forEach(callback => {
          try {
            callback(data)
          } catch (error) {
            console.error('Error in wildcard listener:', error)
          }
        })
      }
    } catch (error) {
      console.error('Error handling WebSocket message:', error, data)
    }
  }
  
  handleAchievementMessage(type, data) {
    try {
      // 验证成就消息的必需字段
      if (type === 'achievement_unlocked') {
        if (!data.achievement_id || !data.achievement_name) {
          console.error('Invalid achievement unlock message:', data)
          return
        }
        console.log('Achievement unlocked:', data.achievement_name)
      } else if (type === 'achievement_progress') {
        if (!data.achievement_id || data.progress === undefined) {
          console.error('Invalid achievement progress message:', data)
          return
        }
        console.log('Achievement progress update:', data.achievement_name, `${data.progress}%`)
      }
    } catch (error) {
      console.error('Error handling achievement message:', error)
    }
  }

  on(type, callback) {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, [])
    }
    this.listeners.get(type).push(callback)
  }

  off(type, callback) {
    if (this.listeners.has(type)) {
      const callbacks = this.listeners.get(type)
      const index = callbacks.indexOf(callback)
      if (index > -1) {
        callbacks.splice(index, 1)
      }
    }
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.warn('WebSocket未连接，无法发送消息')
    }
  }
}

// 导出单例
export const wsClient = new WebSocketClient()
