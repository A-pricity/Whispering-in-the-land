## 4. 技术实现方案详解（续）

### 4.6 异步任务处理

**Celery 配置：**
```python
# tasks.py
from celery import Celery

celery_app = Celery(
    'tasks',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0'
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000
)
```

**任务类型：**
1. **AI 生成任务** - 教学材料、练习题、课程设计
2. **文档解析任务** - 大纲文档分析
3. **批量处理任务** - 批量生成、批量导入
4. **定时任务** - 数据清理、统计计算

**任务监控：**
- Flower - Celery 监控工具
- 任务状态：PENDING, STARTED, SUCCESS, FAILURE
- 进度追踪：WebSocket 实时推送

---

### 4.7 WebSocket 实时通信

**连接管理：**
```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket
    
    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
    
    async def send_message(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            await self.active_connections[user_id].send_json(message)
```

**消息格式：**
```json
{
  "type": "task_progress",
  "task_id": "uuid",
  "status": "processing",
  "progress": 50,
  "message": "正在生成教学材料..."
}
```

**Redis 发布订阅：**
```python
# 发布消息
redis_client.publish(
    f"task_updates:{user_id}",
    json.dumps(message)
)

# 订阅消息
pubsub = redis_client.pubsub()
pubsub.subscribe(f"task_updates:{user_id}")
for message in pubsub.listen():
    await websocket.send_json(message)
```

---

### 4.8 安全机制

**认证流程：**
1. 用户登录 → 验证用户名密码
2. 生成 JWT Token → Access Token + Refresh Token
3. 返回 Token → 前端存储
4. 请求携带 Token → Authorization: Bearer {token}
5. 验证 Token → 解析用户信息
6. 执行业务逻辑

**权限控制：**
```python
def require_role(role: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = get_current_user()
            if current_user.role != role:
                raise HTTPException(403, "权限不足")
            return await func(*args, **kwargs)
        return wrapper
    return decorator

@router.get("/admin/users")
@require_role("teacher")
async def get_users():
    pass
```

**数据加密：**
- 密码：bcrypt 哈希
- API 密钥：Fernet 对称加密
- 敏感数据：AES 加密

**SQL 注入防护：**
- ORM 参数化查询
- 输入验证和清理
- 预编译语句

**XSS 防护：**
- 输出转义
- Content-Security-Policy
- HttpOnly Cookie

**CSRF 防护：**
- CSRF Token
- SameSite Cookie
- Referer 检查

---

### 4.9 性能优化

**数据库优化：**
1. **索引优化** - 常用查询字段建索引
2. **查询优化** - 避免 N+1 查询
3. **连接池** - 复用数据库连接
4. **分页查询** - 限制返回数据量

**缓存策略：**
1. **API 响应缓存** - Redis 缓存热点数据
2. **查询结果缓存** - 缓存复杂查询结果
3. **静态资源缓存** - CDN + 浏览器缓存
4. **AI 结果缓存** - 避免重复生成

**前端优化：**
1. **代码分割** - 路由懒加载
2. **组件懒加载** - 按需加载
3. **图片优化** - 压缩、懒加载、WebP
4. **虚拟滚动** - 大列表优化

**API 优化：**
1. **批量接口** - 减少请求次数
2. **字段过滤** - 只返回需要的字段
3. **压缩响应** - Gzip 压缩
4. **并发控制** - 限流、熔断

---

### 4.10 部署方案

**开发环境：**
```bash
# 前端
cd frontend
npm install
npm run dev

# 后端
cd backend
poetry install
poetry run uvicorn main:app --reload

# Celery
poetry run celery -A tasks worker --loglevel=info --pool=solo

# Redis
redis-server
```

**生产环境：**
```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: poetry_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7
    volumes:
      - redis_data:/data
  
  backend:
    build: ./backend
    command: uvicorn main:app --host 0.0.0.0 --port 8000
    environment:
      DATABASE_URL: postgresql://postgres:password@postgres/poetry_db
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
  
  celery:
    build: ./backend
    command: celery -A tasks worker --loglevel=info
    depends_on:
      - postgres
      - redis
  
  frontend:
    build: ./frontend
    command: nginx -g 'daemon off;'
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

**Nginx 配置：**
```nginx
server {
    listen 80;
    server_name example.com;
    
    # 前端静态文件
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }
    
    # API 代理
    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # WebSocket 代理
    location /ws {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 5. 项目特色和创新点

### 5.1 AI 多服务商支持

**创新点：**
- 不绑定单一 AI 服务商
- 用户可自由选择和切换
- 自动降级和负载均衡
- 成本优化

**优势：**
- 避免服务商锁定
- 提高系统可用性
- 降低使用成本
- 灵活应对政策变化

---

### 5.2 教学全流程覆盖

**创新点：**
- 从大纲解析到学生测验的完整闭环
- 教师工作流程自动化
- 数据驱动的教学改进

**覆盖环节：**
1. 大纲导入 → 自动提取诗词
2. 材料生成 → AI 生成教学材料
3. 练习创建 → AI 生成练习题
4. 学生测验 → 在线答题评分
5. 数据分析 → 学习情况统计

---

### 5.3 智能文档解析

**创新点：**
- 支持多种文档格式
- AI 智能识别诗词信息
- 自动去重和分类
- 错误文档智能提示

**技术亮点：**
- 文档解析器工厂模式
- AI 提示词工程
- 结构化数据提取
- 容错处理

---

### 5.4 游戏化学习激励

**创新点：**
- 成就系统激励学习
- 进度可视化
- 社交化学习

**设计理念：**
- 即时反馈
- 目标明确
- 挑战适度
- 社交互动

---

### 5.5 实时任务反馈

**创新点：**
- WebSocket 实时推送
- 任务进度可视化
- 用户体验优化

**技术实现：**
- Redis 发布订阅
- 连接管理
- 自动重连

---

## 6. 项目亮点总结

### 6.1 技术亮点

1. **现代化技术栈** - Vue 3 + FastAPI + PostgreSQL
2. **微服务架构** - 前后端分离、任务队列
3. **AI 服务集成** - 多服务商支持、智能调度
4. **实时通信** - WebSocket 推送
5. **异步处理** - Celery 任务队列
6. **安全机制** - JWT 认证、数据加密
7. **性能优化** - 缓存、索引、懒加载

### 6.2 业务亮点

1. **教学全流程** - 覆盖教学各环节
2. **智能化** - AI 辅助教学
3. **个性化** - 因材施教
4. **游戏化** - 激励学习
5. **数据驱动** - 教学分析

### 6.3 用户价值

**对教师：**
- 减少重复劳动
- 提高教学质量
- 数据化管理
- 个性化教学

**对学生：**
- 趣味性学习
- 即时反馈
- 个性化练习
- 进步可视化

---

## 7. 未来规划

### 7.1 短期目标（3个月）

1. ✅ 完成诗词配图生成功能
2. ✅ 完成 UI/UX 增强
3. ✅ 完成成就系统增强
4. ✅ 移动端适配
5. ✅ 性能优化

### 7.2 中期目标（6个月）

1. 智能推荐系统
2. 语音朗读功能
3. 协作学习功能
4. 数据分析增强
5. 多语言支持

### 7.3 长期目标（1年）

1. 知识图谱构建
2. 自适应学习系统
3. 虚拟教师助手
4. 跨学科整合
5. 开放平台 API
