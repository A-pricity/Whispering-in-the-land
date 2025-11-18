# 成就系统配置指南

## 目录

1. [概述](#概述)
2. [系统架构](#系统架构)
3. [配置文件](#配置文件)
4. [成就定义配置](#成就定义配置)
5. [触发条件配置](#触发条件配置)
6. [模块集成配置](#模块集成配置)
7. [性能优化配置](#性能优化配置)
8. [监控和日志配置](#监控和日志配置)

---

## 概述

本文档面向系统开发者和运维人员，详细说明成就系统的配置方法和最佳实践。

### 系统要求

- Python 3.8+
- PostgreSQL 12+
- Redis 6+
- FastAPI 0.68+
- SQLAlchemy 1.4+

### 核心组件

- **AchievementService**: 成就业务逻辑服务
- **RetroactiveUnlockService**: 追溯解锁服务
- **WebSocketManager**: 实时通知管理器
- **Achievement Model**: 成就定义数据模型
- **UserAchievement Model**: 用户成就记录模型

---

## 系统架构

### 数据流图

```
用户操作 → 业务模块 → trigger_achievement_check()
    ↓
AchievementService.check_and_unlock_achievements()
    ↓
检查触发条件 → 计算进度 → 更新数据库
    ↓
WebSocket通知 → 前端显示
```

### 数据库表结构

**achievements 表**:
```sql
CREATE TABLE achievements (
    id UUID PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    icon_url VARCHAR(500),
    trigger_condition JSONB NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**user_achievements 表**:
```sql
CREATE TABLE user_achievements (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    achievement_id UUID NOT NULL REFERENCES achievements(id),
    progress INTEGER DEFAULT 0,
    unlocked_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, achievement_id)
);
```

### 索引配置

```sql
-- 提高查询性能的索引
CREATE INDEX idx_user_achievements_user_id ON user_achievements(user_id);
CREATE INDEX idx_user_achievements_achievement_id ON user_achievements(achievement_id);
CREATE INDEX idx_user_achievements_progress ON user_achievements(progress);
CREATE INDEX idx_achievements_trigger_condition ON achievements USING GIN(trigger_condition);
```

---

## 配置文件

### 环境变量配置

在 `.env` 文件中添加成就系统相关配置：

```bash
# 成就系统配置
ACHIEVEMENT_CACHE_TTL=3600                    # 成就定义缓存时间（秒）
ACHIEVEMENT_BATCH_SIZE=100                    # 批量处理大小
ACHIEVEMENT_ENABLE_WEBSOCKET=true             # 是否启用WebSocket通知
ACHIEVEMENT_LOG_LEVEL=INFO                    # 日志级别
ACHIEVEMENT_RETROACTIVE_TIMEOUT=300           # 追溯解锁超时时间（秒）

# Redis配置（用于WebSocket）
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# 数据库配置
DATABASE_URL=postgresql://user:password@localhost:5432/poetry_db
```

### 应用配置

在 `backend/config.py` 中添加：

```python
from pydantic import BaseSettings

class Settings(BaseSettings):
    # 成就系统配置
    achievement_cache_ttl: int = 3600
    achievement_batch_size: int = 100
    achievement_enable_websocket: bool = True
    achievement_log_level: str = "INFO"
    achievement_retroactive_timeout: int = 300
    
    # Redis配置
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    
    class Config:
        env_file = ".env"

settings = Settings()
```

---

## 成就定义配置

### 初始化默认成就

运行初始化脚本：

```bash
cd backend
python init_achievements.py
```

### 自定义成就定义

编辑 `backend/init_achievements.py` 添加新成就：

```python
achievements = [
    {
        "name": "自定义成就",
        "description": "完成特定任务",
        "icon_url": None,
        "trigger_condition": {
            "event_type": "custom_event",
            "threshold": 10
        },
        "points": 50
    },
    # 更多成就定义...
]
```

### 成就分类

通过 `trigger_condition.event_type` 确定成就类别：

```python
ACHIEVEMENT_CATEGORIES = {
    'learning': [
        'quiz_completed',
        'high_score',
        'perfect_score',
        'consecutive_days'
    ],
    'teaching': [
        'material_generated',
        'exercise_generated',
        'quiz_created',
        'course_design_created'
    ],
    'poetry': [
        'poetry_added',
        'image_generated'
    ]
}
```

---

## 触发条件配置

### 基本格式

```json
{
  "event_type": "事件类型",
  "threshold": 阈值,
  "target_value": 目标值
}
```

### 支持的事件类型

#### 学习类事件

**quiz_completed** - 完成测验
```json
{
  "event_type": "quiz_completed",
  "threshold": 10
}
```

**high_score** - 获得高分
```json
{
  "event_type": "high_score",
  "target_value": 90
}
```

**perfect_score** - 获得满分
```json
{
  "event_type": "perfect_score",
  "threshold": 5
}
```

**consecutive_days** - 连续登录天数
```json
{
  "event_type": "consecutive_days",
  "threshold": 7
}
```

#### 教学类事件

**material_generated** - 生成教学材料
```json
{
  "event_type": "material_generated",
  "threshold": 50
}
```

**exercise_generated** - 生成练习题
```json
{
  "event_type": "exercise_generated",
  "threshold": 100
}
```

**quiz_created** - 创建测验
```json
{
  "event_type": "quiz_created",
  "threshold": 10
}
```

**course_design_created** - 创建课程设计
```json
{
  "event_type": "course_design_created",
  "threshold": 20
}
```

#### 诗词类事件

**poetry_added** - 添加诗词
```json
{
  "event_type": "poetry_added",
  "threshold": 10
}
```

**image_generated** - 生成诗词意境图像
```json
{
  "event_type": "image_generated",
  "threshold": 50
}
```

### 添加新的事件类型

1. 在 `AchievementService` 中添加事件常量：

```python
class AchievementService:
    # 现有事件类型
    EVENT_QUIZ_COMPLETED = "quiz_completed"
    EVENT_MATERIAL_GENERATED = "material_generated"
    
    # 新增事件类型
    EVENT_CUSTOM_ACTION = "custom_action"
```

2. 在 `_check_condition` 方法中添加处理逻辑：

```python
async def _check_condition(self, user_id: UUID, condition: Dict[str, Any], event_data: Dict[str, Any]) -> Tuple[bool, int]:
    event_type = condition.get("event_type")
    
    # 现有逻辑...
    
    # 新增事件类型处理
    elif event_type == self.EVENT_CUSTOM_ACTION:
        count = self.db.query(CustomAction).filter(
            CustomAction.user_id == user_id
        ).count()
        
        threshold = condition.get("threshold", 1)
        progress = min(int((count / threshold) * 100), 100)
        return count >= threshold, progress
```

3. 在业务模块中触发：

```python
from achievement_service import trigger_achievement_check, AchievementService

await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_CUSTOM_ACTION,
    {"action_type": "custom"}
)
```

---

## 模块集成配置

### 课程设计模块

在 `backend/routers/course_design_router.py` 中：

```python
from achievement_service import trigger_achievement_check, AchievementService

@router.post("/course-designs")
async def create_course_design(
    background_tasks: BackgroundTasks,
    ...
):
    # 创建课程设计逻辑
    course_design = create_course_design_logic()
    
    # 后台触发成就检查
    background_tasks.add_task(
        trigger_achievement_check,
        db,
        current_user.id,
        AchievementService.EVENT_COURSE_DESIGN_CREATED
    )
    
    return course_design
```

### 测验模块

在 `backend/routers/quizzes_router.py` 中：

```python
@router.post("/quizzes")
async def create_quiz(
    background_tasks: BackgroundTasks,
    ...
):
    # 创建测验逻辑
    quiz = create_quiz_logic()
    
    # 触发成就检查
    background_tasks.add_task(
        trigger_achievement_check,
        db,
        current_user.id,
        AchievementService.EVENT_QUIZ_CREATED
    )
    
    return quiz
```

### 诗词意境图像模块

在 `backend/image_generation_tasks.py` 中：

```python
@celery_app.task
def generate_poetry_image_task(user_id: str, poetry_id: str):
    # 生成图像逻辑
    image = generate_image_logic()
    
    # 触发成就检查
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(
        trigger_achievement_check(
            db,
            UUID(user_id),
            AchievementService.EVENT_IMAGE_GENERATED
        )
    )
    loop.close()
    
    return image
```

### 教学大纲模块

在 `backend/syllabus_tasks.py` 中：

```python
@celery_app.task
def analyze_syllabus_task(user_id: str, syllabus_id: str):
    # 分析大纲逻辑
    result = analyze_syllabus_logic()
    
    # 触发成就检查
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(
        trigger_achievement_check(
            db,
            UUID(user_id),
            AchievementService.EVENT_MATERIAL_GENERATED
        )
    )
    loop.close()
    
    return result
```

### 错误处理配置

所有集成点都应包含错误处理：

```python
try:
    await trigger_achievement_check(
        db,
        user_id,
        event_type,
        event_data
    )
except Exception as e:
    logger.error(f"Achievement check failed: {e}")
    # 不影响主业务流程，仅记录日志
```

---

## 性能优化配置

### 缓存配置

使用 `functools.lru_cache` 缓存成就定义：

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_achievement_definitions(db: Session):
    return db.query(Achievement).all()
```

清除缓存：

```python
get_achievement_definitions.cache_clear()
```

### 批量操作配置

在追溯解锁时使用批量操作：

```python
# 批量查询
users = db.query(User).options(
    joinedload(User.quiz_records),
    joinedload(User.teaching_materials)
).all()

# 批量插入
achievement_records = [...]
db.bulk_insert_mappings(UserAchievement, achievement_records)
db.commit()
```

### 异步处理配置

使用 FastAPI 的 BackgroundTasks：

```python
from fastapi import BackgroundTasks

@router.post("/action")
async def perform_action(
    background_tasks: BackgroundTasks,
    ...
):
    # 主业务逻辑
    result = perform_main_logic()
    
    # 后台处理成就检查
    background_tasks.add_task(
        trigger_achievement_check,
        db, user_id, event_type
    )
    
    return result
```

### 数据库连接池配置

在 `backend/database.py` 中：

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,           # 连接池大小
    max_overflow=10,        # 最大溢出连接数
    pool_timeout=30,        # 连接超时时间
    pool_recycle=3600       # 连接回收时间
)
```

---

## 监控和日志配置

### 日志配置

在 `backend/achievement_logging_service.py` 中：

```python
import logging
from logging.handlers import RotatingFileHandler

# 配置日志
logger = logging.getLogger("achievement_service")
logger.setLevel(logging.INFO)

# 文件处理器
file_handler = RotatingFileHandler(
    "logs/achievement_service.log",
    maxBytes=10485760,  # 10MB
    backupCount=5
)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(file_handler)

# 控制台处理器
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(
    '%(levelname)s - %(message)s'
))
logger.addHandler(console_handler)
```

### 日志级别

```python
# 在不同环境使用不同日志级别
if settings.environment == "production":
    logger.setLevel(logging.WARNING)
elif settings.environment == "development":
    logger.setLevel(logging.DEBUG)
else:
    logger.setLevel(logging.INFO)
```

### 关键日志点

```python
# 成就检查开始
logger.info(f"Checking achievements for user {user_id}, event: {event_type}")

# 成就解锁
logger.info(f"Achievement unlocked: {achievement.name} for user {user_id}")

# 进度更新
logger.debug(f"Achievement progress updated: {achievement.name}, progress: {progress}%")

# 错误处理
logger.error(f"Failed to check achievement: {e}", exc_info=True)

# 追溯解锁
logger.info(f"Retroactive unlock completed: {result['total_unlocked']} achievements unlocked")
```

### 性能监控

使用装饰器监控函数执行时间：

```python
import time
from functools import wraps

def monitor_performance(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        result = await func(*args, **kwargs)
        elapsed_time = time.time() - start_time
        
        logger.info(f"{func.__name__} executed in {elapsed_time:.2f}s")
        
        if elapsed_time > 5:
            logger.warning(f"{func.__name__} took too long: {elapsed_time:.2f}s")
        
        return result
    return wrapper

@monitor_performance
async def check_and_unlock_achievements(self, user_id, event_type, event_data):
    # 实现逻辑
    pass
```

### 监控指标

收集以下指标用于监控：

```python
class AchievementMetrics:
    total_checks = 0           # 总检查次数
    total_unlocks = 0          # 总解锁次数
    failed_checks = 0          # 失败检查次数
    average_check_time = 0.0   # 平均检查时间
    
    @classmethod
    def record_check(cls, success: bool, elapsed_time: float):
        cls.total_checks += 1
        if success:
            cls.total_unlocks += 1
        else:
            cls.failed_checks += 1
        
        # 更新平均时间
        cls.average_check_time = (
            (cls.average_check_time * (cls.total_checks - 1) + elapsed_time)
            / cls.total_checks
        )
```

### 健康检查端点

```python
@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "metrics": {
            "total_checks": AchievementMetrics.total_checks,
            "total_unlocks": AchievementMetrics.total_unlocks,
            "failed_checks": AchievementMetrics.failed_checks,
            "average_check_time": AchievementMetrics.average_check_time,
            "success_rate": (
                (AchievementMetrics.total_checks - AchievementMetrics.failed_checks)
                / AchievementMetrics.total_checks * 100
                if AchievementMetrics.total_checks > 0 else 0
            )
        }
    }
```

---

## 部署配置

### 数据库迁移

执行数据库迁移脚本：

```bash
cd backend
alembic upgrade head
```

### 初始化数据

```bash
# 初始化成就定义
python init_achievements.py

# 执行追溯解锁（可选）
python run_retroactive_unlock.py
```

### 服务启动

```bash
# 启动主应用
uvicorn main:app --host 0.0.0.0 --port 8000

# 启动Celery worker（如果使用）
celery -A tasks worker --loglevel=info

# 启动Redis（如果使用WebSocket）
redis-server
```

### Docker配置

在 `docker-compose.yml` 中添加：

```yaml
services:
  backend:
    environment:
      - ACHIEVEMENT_CACHE_TTL=3600
      - ACHIEVEMENT_BATCH_SIZE=100
      - ACHIEVEMENT_ENABLE_WEBSOCKET=true
      - REDIS_HOST=redis
      - REDIS_PORT=6379
    depends_on:
      - postgres
      - redis
  
  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"
```

---

## 故障排查

### 常见问题

**问题1: 成就未触发**
- 检查事件触发代码是否正确调用
- 查看日志确认是否有错误
- 验证触发条件配置

**问题2: WebSocket通知未收到**
- 检查Redis连接
- 确认WebSocket连接已建立
- 查看WebSocket日志

**问题3: 性能问题**
- 检查数据库索引
- 优化批量操作
- 使用缓存减少查询

**问题4: 追溯解锁失败**
- 检查数据库连接
- 验证用户数据完整性
- 查看错误日志

### 调试模式

启用调试模式：

```python
# 在 .env 中设置
ACHIEVEMENT_LOG_LEVEL=DEBUG

# 或在代码中设置
logger.setLevel(logging.DEBUG)
```

---

## 附录

### 配置检查清单

- [ ] 环境变量配置完成
- [ ] 数据库表和索引创建完成
- [ ] 默认成就初始化完成
- [ ] 模块集成配置完成
- [ ] 日志配置完成
- [ ] Redis连接配置完成（如使用WebSocket）
- [ ] 性能优化配置完成
- [ ] 监控指标配置完成

### 相关文件清单

- `backend/config.py`: 应用配置
- `backend/achievement_service.py`: 成就服务
- `backend/retroactive_unlock_service.py`: 追溯解锁服务
- `backend/achievement_logging_service.py`: 日志服务
- `backend/init_achievements.py`: 初始化脚本
- `backend/models.py`: 数据模型
- `backend/routers/achievements_router.py`: API路由

### 参考资源

- [FastAPI文档](https://fastapi.tiangolo.com/)
- [SQLAlchemy文档](https://docs.sqlalchemy.org/)
- [Redis文档](https://redis.io/documentation)
- [Celery文档](https://docs.celeryproject.org/)

---

**最后更新**: 2024-01-15
