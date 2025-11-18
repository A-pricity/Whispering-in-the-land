# WebSocket实时通信使用指南

本文档介绍如何使用WebSocket实时通信模块进行任务状态推送。

## 概述

WebSocket模块提供了实时的双向通信能力，主要用于：
- 从Celery Worker推送AI任务进度更新到前端
- 实时通知用户任务完成或失败
- 支持心跳机制保持连接活跃

## 架构

```
Celery Worker → Redis Pub/Sub → Redis Subscriber → WebSocket Manager → 前端客户端
```

## 前端使用

### 1. 建立WebSocket连接

```javascript
// 获取JWT令牌
const token = localStorage.getItem('access_token');
const userId = getUserIdFromToken(token);

// 建立WebSocket连接
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}?token=${token}`);

// 连接成功
ws.onopen = () => {
    console.log('WebSocket连接已建立');
    
    // 启动心跳
    setInterval(() => {
        ws.send('ping');
    }, 30000); // 每30秒发送一次心跳
};

// 接收消息
ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    console.log('收到消息:', message);
    
    switch(message.type) {
        case 'connection_established':
            console.log('连接确认:', message.message);
            break;
            
        case 'task_started':
            handleTaskStarted(message);
            break;
            
        case 'task_progress':
            handleTaskProgress(message);
            break;
            
        case 'task_completed':
            handleTaskCompleted(message);
            break;
            
        case 'task_failed':
            handleTaskFailed(message);
            break;
    }
};

// 连接关闭
ws.onclose = () => {
    console.log('WebSocket连接已关闭');
    // 可以实现重连逻辑
};

// 连接错误
ws.onerror = (error) => {
    console.error('WebSocket错误:', error);
};
```

### 2. 处理任务更新

```javascript
// 任务开始
function handleTaskStarted(message) {
    const { task_id, task_type } = message;
    showNotification(`任务已开始: ${task_type}`);
    updateTaskUI(task_id, { status: 'processing', progress: 0 });
}

// 任务进度更新
function handleTaskProgress(message) {
    const { task_id, progress, message: progressMessage } = message;
    updateProgressBar(task_id, progress);
    updateStatusText(task_id, progressMessage);
}

// 任务完成
function handleTaskCompleted(message) {
    const { task_id, result } = message;
    showNotification('任务已完成!', 'success');
    updateTaskUI(task_id, { status: 'completed', result });
    // 刷新数据或跳转到结果页面
    loadTaskResult(task_id);
}

// 任务失败
function handleTaskFailed(message) {
    const { task_id, error } = message;
    showNotification(`任务失败: ${error}`, 'error');
    updateTaskUI(task_id, { status: 'failed', error });
}
```

### 3. 订阅特定任务

```javascript
// 订阅任务更新
function subscribeToTask(taskId) {
    ws.send(JSON.stringify({
        type: 'subscribe_task',
        task_id: taskId
    }));
}

// 取消订阅
function unsubscribeFromTask(taskId) {
    ws.send(JSON.stringify({
        type: 'unsubscribe_task',
        task_id: taskId
    }));
}
```

## 后端使用（Celery任务中）

### 1. 导入推送函数

```python
from task_publisher import (
    publish_task_started,
    publish_task_progress,
    publish_task_completed,
    publish_task_failed
)
```

### 2. 在Celery任务中推送更新

```python
@celery_app.task(bind=True)
def my_ai_task(self, user_id: str, task_data: dict):
    """示例AI任务"""
    
    try:
        # 1. 任务开始
        publish_task_started(user_id, self.request.id, 'my_task_type')
        
        # 2. 推送进度更新
        publish_task_progress(user_id, self.request.id, 10, '正在准备数据...')
        
        # 执行一些工作
        prepare_data()
        
        publish_task_progress(user_id, self.request.id, 30, '正在调用AI服务...')
        
        # 调用AI服务
        result = call_ai_service()
        
        publish_task_progress(user_id, self.request.id, 80, '正在保存结果...')
        
        # 保存结果
        save_result(result)
        
        # 3. 任务完成
        publish_task_completed(user_id, self.request.id, {
            'result_id': result.id,
            'message': '任务完成'
        })
        
        return {'status': 'success', 'result_id': str(result.id)}
        
    except Exception as e:
        # 4. 任务失败
        publish_task_failed(user_id, self.request.id, str(e))
        raise
```

### 3. 使用自定义消息

```python
from task_publisher import publish_task_update

# 发送自定义消息
publish_task_update(user_id, {
    'type': 'custom_event',
    'task_id': task_id,
    'data': {
        'key': 'value'
    }
})
```

## API端点

### 1. 查询任务状态

```http
GET /api/v1/ai-tasks/{task_id}
Authorization: Bearer {token}
```

响应：
```json
{
    "id": "uuid",
    "task_type": "teaching_material",
    "status": "processing",
    "progress": 50,
    "input_data": {...},
    "result_data": null,
    "error_message": null,
    "created_at": "2024-01-01T00:00:00Z",
    "started_at": "2024-01-01T00:00:10Z",
    "completed_at": null
}
```

### 2. 获取任务列表

```http
GET /api/v1/ai-tasks?task_type=teaching_material&status=completed&page=1&limit=20
Authorization: Bearer {token}
```

响应：
```json
{
    "items": [...],
    "total": 100,
    "page": 1,
    "pages": 5
}
```

### 3. 获取任务统计

```http
GET /api/v1/ai-tasks/stats/summary
Authorization: Bearer {token}
```

响应：
```json
{
    "total": 150,
    "pending": 5,
    "processing": 3,
    "completed": 140,
    "failed": 2,
    "by_type": {
        "teaching_material": 50,
        "exercise": 60,
        "course_design": 40
    }
}
```

### 4. 获取WebSocket连接统计

```http
GET /api/v1/ws/stats
```

响应：
```json
{
    "active_users": 10,
    "total_connections": 12,
    "users": ["user-id-1", "user-id-2", ...]
}
```

## 消息格式

### 任务开始消息
```json
{
    "type": "task_started",
    "task_id": "celery-task-id",
    "status": "processing",
    "task_type": "teaching_material"
}
```

### 任务进度消息
```json
{
    "type": "task_progress",
    "task_id": "celery-task-id",
    "progress": 50,
    "message": "正在处理..."
}
```

### 任务完成消息
```json
{
    "type": "task_completed",
    "task_id": "celery-task-id",
    "status": "completed",
    "result": {
        "result_id": "uuid",
        "message": "任务完成"
    }
}
```

### 任务失败消息
```json
{
    "type": "task_failed",
    "task_id": "celery-task-id",
    "status": "failed",
    "error": "错误信息"
}
```

## 最佳实践

### 1. 错误处理

```javascript
// 实现自动重连
let reconnectAttempts = 0;
const maxReconnectAttempts = 5;

function connectWebSocket() {
    const ws = new WebSocket(wsUrl);
    
    ws.onclose = () => {
        if (reconnectAttempts < maxReconnectAttempts) {
            reconnectAttempts++;
            setTimeout(() => {
                console.log(`尝试重连 (${reconnectAttempts}/${maxReconnectAttempts})`);
                connectWebSocket();
            }, 3000 * reconnectAttempts);
        }
    };
    
    ws.onopen = () => {
        reconnectAttempts = 0;
    };
}
```

### 2. 心跳机制

```javascript
let heartbeatInterval;

ws.onopen = () => {
    // 启动心跳
    heartbeatInterval = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
        }
    }, 30000);
};

ws.onclose = () => {
    // 清理心跳
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
    }
};

ws.onmessage = (event) => {
    if (event.data === 'pong') {
        console.log('心跳响应');
        return;
    }
    // 处理其他消息...
};
```

### 3. 任务进度UI

```javascript
// 创建进度条组件
function createProgressBar(taskId) {
    return `
        <div class="task-progress" data-task-id="${taskId}">
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-text">准备中...</div>
        </div>
    `;
}

// 更新进度
function updateProgressBar(taskId, progress) {
    const progressBar = document.querySelector(`[data-task-id="${taskId}"] .progress-fill`);
    if (progressBar) {
        progressBar.style.width = `${progress}%`;
    }
}

function updateStatusText(taskId, message) {
    const statusText = document.querySelector(`[data-task-id="${taskId}"] .progress-text`);
    if (statusText) {
        statusText.textContent = message;
    }
}
```

## 测试

### 测试WebSocket连接

```bash
# 使用wscat测试
npm install -g wscat
wscat -c "ws://localhost:8000/api/v1/ws/user-id?token=your-jwt-token"

# 发送心跳
> ping
< pong
```

### 测试任务推送

```python
# 在Python中测试推送
from task_publisher import publish_task_progress

publish_task_progress(
    user_id="test-user-id",
    task_id="test-task-id",
    progress=50,
    message="测试消息"
)
```

## 故障排查

### 1. WebSocket连接失败

- 检查JWT令牌是否有效
- 检查用户ID是否正确
- 检查CORS配置
- 检查Nginx WebSocket代理配置

### 2. 收不到消息

- 检查Redis连接是否正常
- 检查Redis订阅器是否启动
- 检查Celery任务是否正确调用推送函数
- 查看后端日志

### 3. 连接频繁断开

- 检查心跳机制是否正常
- 检查网络稳定性
- 调整WebSocket超时配置

## 性能优化

1. **连接池管理**: 限制每个用户的最大连接数
2. **消息批处理**: 对于高频更新，考虑批量发送
3. **Redis优化**: 使用Redis集群提高吞吐量
4. **负载均衡**: 使用Nginx进行WebSocket负载均衡

## 安全考虑

1. **认证**: 所有WebSocket连接必须通过JWT认证
2. **授权**: 用户只能接收自己的任务更新
3. **速率限制**: 限制消息发送频率
4. **输入验证**: 验证所有客户端发送的消息

## 相关文件

- `backend/websocket_manager.py` - WebSocket连接管理器
- `backend/task_publisher.py` - 任务状态推送模块
- `backend/redis_subscriber.py` - Redis订阅器
- `backend/routers/websocket_router.py` - WebSocket路由
- `backend/routers/ai_tasks_router.py` - AI任务API路由
