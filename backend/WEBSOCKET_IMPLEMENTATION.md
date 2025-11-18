# WebSocket实时通信实现文档

## 概述

本文档描述WebSocket实时通信模块的实现细节，该模块用于从后端Celery Worker实时推送AI任务状态更新到前端客户端。

## 架构组件

### 1. WebSocket连接管理器 (`websocket_manager.py`)

**职责**: 管理所有活跃的WebSocket连接

**核心功能**:
- 接受和管理WebSocket连接
- 按用户ID组织连接（支持同一用户多个连接）
- 向指定用户发送消息
- 广播消息到所有连接
- 自动清理断开的连接

**关键方法**:
```python
class ConnectionManager:
    async def connect(websocket, user_id)      # 建立连接
    def disconnect(websocket, user_id)         # 断开连接
    async def send_personal_message(message, user_id)  # 发送个人消息
    async def broadcast(message)               # 广播消息
    def get_active_users()                     # 获取活跃用户列表
    def get_connection_count(user_id=None)     # 获取连接数
```

### 2. 任务推送模块 (`task_publisher.py`)

**职责**: 从Celery Worker发布任务更新到Redis

**核心功能**:
- 发布任务状态更新到Redis Pub/Sub
- 提供便捷的任务状态推送函数
- 统一的消息格式

**关键函数**:
```python
publish_task_update(user_id, message)           # 通用消息推送
publish_task_started(user_id, task_id, task_type)  # 任务开始
publish_task_progress(user_id, task_id, progress, message)  # 进度更新
publish_task_completed(user_id, task_id, result)  # 任务完成
publish_task_failed(user_id, task_id, error)    # 任务失败
```

### 3. Redis订阅器 (`redis_subscriber.py`)

**职责**: 监听Redis Pub/Sub消息并转发到WebSocket

**核心功能**:
- 订阅Redis频道模式 `task_updates:*`
- 异步监听消息
- 解析消息并转发到对应用户的WebSocket连接
- 优雅启动和关闭

**关键方法**:
```python
class RedisSubscriber:
    async def start()          # 启动订阅器
    async def stop()           # 停止订阅器
    async def _listen()        # 监听消息循环
    async def _handle_message(message)  # 处理接收到的消息
```

### 4. WebSocket路由 (`routers/websocket_router.py`)

**职责**: 提供WebSocket端点和连接管理

**端点**:
- `WS /api/v1/ws/{user_id}?token={jwt}` - WebSocket连接端点
- `GET /api/v1/ws/stats` - 获取连接统计信息

**功能**:
- JWT令牌认证
- 用户ID验证
- 心跳机制（ping/pong）
- 任务订阅管理

### 5. AI任务路由 (`routers/ai_tasks_router.py`)

**职责**: 提供AI任务查询和管理API

**端点**:
- `GET /api/v1/ai-tasks` - 获取任务列表（支持筛选和分页）
- `GET /api/v1/ai-tasks/{task_id}` - 查询任务状态
- `DELETE /api/v1/ai-tasks/{task_id}` - 删除任务记录
- `GET /api/v1/ai-tasks/stats/summary` - 获取任务统计

## 数据流

```
┌─────────────────┐
│  Celery Worker  │
└────────┬────────┘
         │ 1. publish_task_update()
         ▼
┌─────────────────┐
│  Redis Pub/Sub  │
│  task_updates:* │
└────────┬────────┘
         │ 2. 订阅消息
         ▼
┌─────────────────┐
│ Redis Subscriber│
└────────┬────────┘
         │ 3. 转发消息
         ▼
┌─────────────────┐
│ WebSocket Mgr   │
└────────┬────────┘
         │ 4. send_personal_message()
         ▼
┌─────────────────┐
│  前端客户端      │
└─────────────────┘
```

## 消息格式

### 任务开始
```json
{
    "type": "task_started",
    "task_id": "celery-task-id",
    "status": "processing",
    "task_type": "teaching_material"
}
```

### 任务进度
```json
{
    "type": "task_progress",
    "task_id": "celery-task-id",
    "progress": 50,
    "message": "正在处理..."
}
```

### 任务完成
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

### 任务失败
```json
{
    "type": "task_failed",
    "task_id": "celery-task-id",
    "status": "failed",
    "error": "错误信息"
}
```

## 集成到Celery任务

### 步骤1: 导入推送函数

```python
from task_publisher import (
    publish_task_started,
    publish_task_progress,
    publish_task_completed,
    publish_task_failed
)
```

### 步骤2: 在任务中推送更新

```python
@celery_app.task(bind=True)
def my_task(self, user_id: str, data: dict):
    try:
        # 任务开始
        publish_task_started(user_id, self.request.id, 'my_task_type')
        
        # 进度更新
        publish_task_progress(user_id, self.request.id, 25, '步骤1完成')
        do_step_1()
        
        publish_task_progress(user_id, self.request.id, 50, '步骤2完成')
        do_step_2()
        
        publish_task_progress(user_id, self.request.id, 75, '步骤3完成')
        do_step_3()
        
        # 任务完成
        result = {'status': 'success'}
        publish_task_completed(user_id, self.request.id, result)
        
        return result
        
    except Exception as e:
        # 任务失败
        publish_task_failed(user_id, self.request.id, str(e))
        raise
```

## 前端集成

### 建立连接

```javascript
const token = localStorage.getItem('access_token');
const userId = getUserId();
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}?token=${token}`);

ws.onopen = () => {
    console.log('连接成功');
    startHeartbeat();
};

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    handleMessage(message);
};
```

### 处理消息

```javascript
function handleMessage(message) {
    switch(message.type) {
        case 'task_progress':
            updateProgressBar(message.task_id, message.progress);
            break;
        case 'task_completed':
            showSuccess(message.result);
            break;
        case 'task_failed':
            showError(message.error);
            break;
    }
}
```

### 心跳机制

```javascript
function startHeartbeat() {
    setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
        }
    }, 30000);
}
```

## 配置

### 应用启动配置 (`main.py`)

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    from redis_subscriber import start_redis_subscriber
    subscriber_task = asyncio.create_task(start_redis_subscriber())
    
    yield
    
    # 关闭时
    from redis_subscriber import stop_redis_subscriber
    await stop_redis_subscriber()
```

### Redis配置 (`config.py`)

```python
REDIS_URL: str = "redis://localhost:6379/0"
REDIS_MAX_CONNECTIONS: int = 50
```

## 测试

### 运行单元测试

```bash
python backend/test_websocket.py
```

### 使用HTML客户端测试

1. 启动FastAPI服务器
2. 在浏览器中打开 `backend/websocket_client_example.html`
3. 输入用户ID和JWT令牌
4. 点击"连接"按钮
5. 在另一个终端触发Celery任务，观察实时更新

### 使用wscat测试

```bash
npm install -g wscat
wscat -c "ws://localhost:8000/api/v1/ws/user-id?token=your-jwt-token"
```

## 性能考虑

### 连接管理
- 每个用户可以有多个WebSocket连接（多标签页支持）
- 连接自动清理，避免内存泄漏
- 使用字典和集合实现O(1)查找

### 消息传递
- Redis Pub/Sub提供高性能消息分发
- 异步I/O避免阻塞
- 消息批处理（如需要）

### 扩展性
- 支持水平扩展（多个FastAPI实例）
- Redis作为消息中间件，支持分布式部署
- WebSocket连接分散到多个服务器

## 安全性

### 认证
- 所有WebSocket连接必须提供有效的JWT令牌
- 令牌在查询参数中传递（WebSocket不支持自定义头）
- 用户ID验证，防止越权访问

### 授权
- 用户只能接收自己的任务更新
- 频道命名包含用户ID: `task_updates:{user_id}`
- 消息路由基于用户ID

### 数据验证
- 验证所有客户端发送的消息
- 限制消息大小和频率
- 防止恶意消息注入

## 故障处理

### 连接断开
- 客户端实现自动重连
- 指数退避策略
- 最大重连次数限制

### Redis故障
- 记录错误日志
- 优雅降级（任务仍可通过API查询）
- 健康检查和告警

### 消息丢失
- 重要状态存储在数据库（AITask表）
- 客户端可通过API查询最新状态
- 幂等性设计

## 监控和日志

### 日志记录
- 连接建立和断开
- 消息发送和接收
- 错误和异常

### 监控指标
- 活跃连接数
- 消息吞吐量
- 错误率
- 延迟

### 健康检查
```bash
curl http://localhost:8000/api/v1/ws/stats
```

## 部署

### Nginx配置

```nginx
location /api/v1/ws/ {
    proxy_pass http://backend;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;
}
```

### Docker Compose

```yaml
services:
  backend:
    # FastAPI服务
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
  
  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"
```

## 相关文件

- `backend/websocket_manager.py` - 连接管理器
- `backend/task_publisher.py` - 任务推送
- `backend/redis_subscriber.py` - Redis订阅器
- `backend/routers/websocket_router.py` - WebSocket路由
- `backend/routers/ai_tasks_router.py` - 任务API路由
- `backend/test_websocket.py` - 单元测试
- `backend/websocket_client_example.html` - 客户端示例
- `backend/WEBSOCKET_USAGE.md` - 使用指南

## 未来改进

1. **消息持久化**: 将消息存储到数据库，支持离线消息
2. **消息确认**: 实现消息确认机制，确保消息送达
3. **房间/频道**: 支持多人协作场景
4. **压缩**: 对大消息进行压缩
5. **加密**: 端到端加密敏感消息
6. **限流**: 实现更细粒度的速率限制
7. **指标收集**: 集成Prometheus监控
