# WebSocket成就通知系统文档

## 概述

本文档描述了成就系统的WebSocket实时通知功能，包括消息类型、错误处理和降级策略。

## 消息类型

### 1. 成就解锁通知 (achievement_unlocked)

当用户解锁新成就时发送。

**消息格式:**
```json
{
  "type": "achievement_unlocked",
  "achievement_id": "uuid",
  "achievement_name": "成就名称",
  "achievement_description": "成就描述",
  "achievement_icon_url": "图标URL或null",
  "points": 10,
  "unlocked_at": "2024-01-01T12:00:00Z"
}
```

**前端处理:**
- 更新成就列表状态
- 显示解锁动画
- 显示通知提示
- 更新统计数据

### 2. 成就进度更新 (achievement_progress)

当用户的成就进度发生变化时发送。

**消息格式:**
```json
{
  "type": "achievement_progress",
  "achievement_id": "uuid",
  "achievement_name": "成就名称",
  "progress": 50,
  "current_value": 5,
  "target_value": 10
}
```

**前端处理:**
- 更新进度条显示
- 在关键里程碑（25%, 50%, 75%）显示通知
- 更新当前值/目标值显示

### 3. 错误通知 (error)

当发生错误时发送。

**消息格式:**
```json
{
  "type": "error",
  "message": "错误消息",
  "code": "ERR_001",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

## 后端实现

### WebSocket管理器增强

#### 新增功能

1. **消息类型常量**
   ```python
   MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED = "achievement_unlocked"
   MESSAGE_TYPE_ACHIEVEMENT_PROGRESS = "achievement_progress"
   MESSAGE_TYPE_ERROR = "error"
   ```

2. **send_achievement_notification()**
   - 验证消息类型
   - 确保消息包含必需字段
   - 提供详细的日志记录
   - 返回发送状态

3. **safe_send_achievement_notification()**
   - 全局辅助函数
   - 完整的异常处理
   - 静默失败，不影响主业务

4. **改进的send_personal_message()**
   - 返回布尔值表示成功/失败
   - 自动清理断开的连接
   - 详细的日志记录

### 成就服务集成

#### 解锁成就时的通知

```python
async def _unlock_achievement(self, user_id: UUID, achievement: Achievement):
    # ... 解锁逻辑 ...
    
    try:
        notification = AchievementUnlockNotification(...)
        notification_sent = await safe_send_achievement_notification(
            str(user_id),
            notification.model_dump(mode='json')
        )
        
        if notification_sent:
            logger.info(f"Achievement unlocked, notification sent")
        else:
            logger.warning(f"Achievement unlocked, but notification failed")
    except Exception as e:
        logger.error(f"Error sending notification: {e}")
        # 不抛出异常，因为成就已经解锁
```

#### 更新进度时的通知

```python
async def _update_progress(self, user_id: UUID, achievement: Achievement, progress: int):
    # ... 更新进度逻辑 ...
    
    try:
        progress_update = AchievementProgressUpdate(...)
        notification_sent = await safe_send_achievement_notification(
            str(user_id),
            progress_update.model_dump(mode='json')
        )
        
        if not notification_sent:
            logger.debug("Progress saved, notification failed")
    except Exception as e:
        logger.error(f"Error sending progress update: {e}")
```

## 前端实现

### WebSocket客户端增强

#### 消息处理

```javascript
handleMessage(data) {
  try {
    const { type, ...payload } = data
    
    // 验证消息类型
    if (!type) {
      console.warn('Received message without type')
      return
    }
    
    // 特殊处理成就消息
    if (type === 'achievement_unlocked' || type === 'achievement_progress') {
      this.handleAchievementMessage(type, data)
    }
    
    // 触发监听器（带错误处理）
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
  } catch (error) {
    console.error('Error handling message:', error)
  }
}
```

#### 成就消息验证

```javascript
handleAchievementMessage(type, data) {
  try {
    if (type === 'achievement_unlocked') {
      if (!data.achievement_id || !data.achievement_name) {
        console.error('Invalid achievement unlock message')
        return
      }
    } else if (type === 'achievement_progress') {
      if (!data.achievement_id || data.progress === undefined) {
        console.error('Invalid achievement progress message')
        return
      }
    }
  } catch (error) {
    console.error('Error handling achievement message:', error)
  }
}
```

### Achievements Store增强

#### 解锁通知处理

```javascript
function handleAchievementUnlocked(data) {
  try {
    // 验证数据
    if (!data || !data.achievement_id) {
      console.error('Invalid achievement unlock data')
      return
    }

    // 更新成就列表
    const index = achievements.value.findIndex(a => a.id === data.achievement_id)
    if (index !== -1) {
      achievements.value[index] = {
        ...achievements.value[index],
        is_unlocked: true,
        unlocked_at: data.unlocked_at,
        progress: 100
      }
      achievements.value = [...achievements.value]
    } else {
      // 降级：重新获取成就列表
      fetchAchievements()
    }

    // 更新统计数据
    stats.value = {
      ...stats.value,
      unlocked_count: stats.value.unlocked_count + 1,
      total_points: stats.value.total_points + (data.points || 0)
    }

    // 显示动画和通知
    showUnlockAnimation.value = true
    ElNotification.success(...)
    
    // 异步刷新统计数据
    fetchStats()
  } catch (error) {
    console.error('Error handling achievement unlock:', error)
    // 降级：重新加载数据
    fetchAchievements()
    fetchStats()
  }
}
```

#### 进度更新处理

```javascript
function handleProgressUpdate(data) {
  try {
    if (!data || !data.achievement_id) {
      console.error('Invalid progress update data')
      return
    }

    const index = achievements.value.findIndex(a => a.id === data.achievement_id)
    if (index !== -1) {
      const currentProgress = achievements.value[index].progress || 0
      if (data.progress !== currentProgress) {
        achievements.value[index] = {
          ...achievements.value[index],
          progress: data.progress,
          current_value: data.current_value,
          target_value: data.target_value
        }
        achievements.value = [...achievements.value]

        // 仅在关键里程碑显示通知
        const milestones = [25, 50, 75]
        if (milestones.includes(data.progress)) {
          ElNotification.info(...)
        }
      }
    }
  } catch (error) {
    console.error('Error handling progress update:', error)
  }
}
```

### Achievements.vue组件

#### WebSocket监听器设置

```javascript
onMounted(async () => {
  await loadData()
  
  if (authStore.user?.id && authStore.token) {
    try {
      wsClient.connect(authStore.user.id, authStore.token)
      
      // 注册监听器（带错误处理）
      wsClient.on('achievement_unlocked', handleAchievementUnlocked)
      wsClient.on('achievement_progress', handleProgressUpdate)
      
      console.log('Achievement WebSocket listeners registered')
    } catch (error) {
      console.error('Failed to setup WebSocket:', error)
      ElMessage.warning('实时通知连接失败，成就更新可能会有延迟')
    }
  }
})

onUnmounted(() => {
  try {
    wsClient.off('achievement_unlocked', handleAchievementUnlocked)
    wsClient.off('achievement_progress', handleProgressUpdate)
  } catch (error) {
    console.error('Error removing listeners:', error)
  }
})
```

## 错误处理策略

### 后端错误处理

1. **WebSocket连接失败**
   - 记录警告日志
   - 不影响成就解锁/进度更新
   - 用户下次刷新页面时会看到更新

2. **消息发送失败**
   - 自动清理断开的连接
   - 记录详细错误信息
   - 返回false表示失败

3. **无效消息格式**
   - 拒绝发送
   - 记录警告日志
   - 返回false

### 前端错误处理

1. **WebSocket连接失败**
   - 显示警告提示
   - 继续正常运行
   - 依赖页面刷新获取最新数据

2. **消息处理失败**
   - 捕获异常
   - 记录错误日志
   - 降级：重新加载数据

3. **数据验证失败**
   - 记录错误日志
   - 忽略无效消息
   - 不影响其他功能

## 降级方案

### 场景1: WebSocket不可用

**后端行为:**
- 成就正常解锁并保存到数据库
- 记录通知发送失败的日志
- 不抛出异常

**前端行为:**
- 用户刷新页面时看到最新成就
- 显示警告提示（可选）
- 所有功能正常工作

### 场景2: 消息丢失

**检测方法:**
- 前端定期轮询成就状态（可选）
- 用户手动刷新页面

**恢复方法:**
- 调用 `fetchAchievements()` 重新加载
- 调用 `fetchStats()` 更新统计

### 场景3: 部分用户无法接收通知

**原因:**
- 用户未登录
- 用户在多个设备上
- 网络问题

**处理:**
- 成就数据已保存到数据库
- 用户下次访问时会看到
- 不影响成就系统功能

## 测试

### 运行验证脚本

```bash
cd backend
python verify_websocket_achievements.py
```

### 运行单元测试

```bash
cd backend
pytest test_websocket_achievements.py -v
```

### 测试覆盖

- ✓ 成就解锁通知发送
- ✓ 进度更新通知发送
- ✓ 无效消息类型拒绝
- ✓ 缺少字段的消息拒绝
- ✓ 不存在用户的处理
- ✓ 广播功能
- ✓ 错误通知
- ✓ 连接断开处理

## 性能考虑

### 后端

1. **异步发送**
   - 使用 `async/await`
   - 不阻塞主业务流程

2. **批量通知**
   - 支持广播到多个用户
   - 自动清理断开的连接

3. **日志级别**
   - INFO: 成功的操作
   - WARNING: 可恢复的错误
   - ERROR: 严重错误

### 前端

1. **节流通知**
   - 仅在关键里程碑显示进度通知
   - 避免通知过于频繁

2. **响应式更新**
   - 使用Vue的响应式系统
   - 创建新对象触发更新

3. **异步刷新**
   - 后台刷新统计数据
   - 不阻塞UI

## 监控和调试

### 日志记录

**后端日志:**
```
INFO: Achievement 初出茅庐 unlocked for user xxx, notification sent
WARNING: Achievement unlocked, but notification failed. User will see it on next refresh.
ERROR: Error sending achievement notification: Connection error
```

**前端日志:**
```
console.log('Achievement unlocked:', data.achievement_name)
console.log('Achievement progress update:', data.achievement_name, '50%')
console.error('Invalid achievement unlock message:', data)
```

### 调试技巧

1. **检查WebSocket连接状态**
   ```javascript
   console.log('WebSocket connected:', wsClient.isConnected.value)
   ```

2. **监听所有消息**
   ```javascript
   wsClient.on('*', (data) => console.log('WebSocket message:', data))
   ```

3. **检查活跃连接**
   ```python
   print(f"Active connections: {manager.get_connection_count()}")
   ```

## 最佳实践

1. **始终验证消息格式**
   - 检查必需字段
   - 验证数据类型

2. **提供降级方案**
   - WebSocket失败时依赖数据库
   - 允许用户手动刷新

3. **详细的日志记录**
   - 记录所有错误
   - 包含上下文信息

4. **不影响主业务**
   - 通知失败不抛出异常
   - 成就数据优先保存到数据库

5. **用户体验优先**
   - 静默处理非关键错误
   - 仅在必要时显示警告

## 故障排除

### 问题: 通知未收到

**检查清单:**
1. WebSocket连接是否建立？
2. 用户是否已登录？
3. 监听器是否正确注册？
4. 后端是否成功发送？

**解决方法:**
- 检查浏览器控制台日志
- 检查后端日志
- 手动刷新页面

### 问题: 通知重复

**可能原因:**
- 多个监听器注册
- 多个WebSocket连接

**解决方法:**
- 在 `onUnmounted` 中移除监听器
- 检查连接状态再连接

### 问题: 进度不更新

**可能原因:**
- 响应式更新未触发
- 数据格式错误

**解决方法:**
- 创建新对象而不是修改现有对象
- 验证消息格式
- 强制触发数组更新: `achievements.value = [...achievements.value]`

## 总结

WebSocket成就通知系统提供了实时的用户体验，同时通过完善的错误处理和降级策略确保系统的可靠性。即使在WebSocket不可用的情况下，成就系统仍能正常工作，用户只需刷新页面即可看到最新状态。
