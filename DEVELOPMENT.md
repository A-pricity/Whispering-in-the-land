# 开发指南

本文档为开发者提供项目开发的详细指导。

## 项目架构

```
backend/
├── alembic/              # 数据库迁移
│   ├── env.py           # Alembic环境配置
│   ├── script.py.mako   # 迁移脚本模板
│   └── versions/        # 迁移版本文件
├── models.py            # SQLAlchemy数据模型（26个表）
├── config.py            # 应用配置管理
├── database.py          # 数据库连接和会话
├── redis_client.py      # Redis连接池
├── main.py              # FastAPI应用入口
├── tasks.py             # Celery任务配置
├── requirements.txt     # Python依赖
├── Dockerfile           # Docker镜像
├── alembic.ini          # Alembic配置
├── .env.example         # 环境变量示例
├── uploads/             # 文件上传目录
└── logs/                # 日志目录
```

## 数据模型

项目包含26个数据表，主要分为以下几类：

### 用户与权限
- `User`: 用户表（支持admin/teacher/student三种角色）
- `Class`: 班级表
- `ClassMembership`: 班级成员关系表

### AI服务
- `APIKey`: API密钥表（支持多服务商和功能类型）
- `AITask`: AI任务表

### 教学资源
- `Syllabus`: 教学大纲表
- `Poetry`: 诗词表
- `TeachingMaterial`: 教学材料表
- `Exercise`: 练习题表
- `CourseDesign`: 课程设计表

### 测验与学习
- `Quiz`: 测验表
- `QuizQuestion`: 测验题目关联表
- `QuizRecord`: 测验记录表
- `QuizAnswer`: 测验答案表
- `WrongQuestion`: 错题本表

### 成就系统
- `Achievement`: 成就定义表
- `UserAchievement`: 用户成就表

### 基础数据
- `GradeLevelData`: 学段数据表
- `TextbookVersion`: 教材版本表

## 数据库迁移工作流

### 1. 修改模型

在`models.py`中添加或修改模型：

```python
class NewModel(Base):
    __tablename__ = "new_models"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### 2. 生成迁移

```bash
cd backend
alembic revision --autogenerate -m "Add new_model table"
```

### 3. 检查迁移文件

查看生成的迁移文件（在`alembic/versions/`目录下），确保迁移内容正确。

### 4. 应用迁移

```bash
alembic upgrade head
```

### 5. 回滚（如需要）

```bash
# 回滚一个版本
alembic downgrade -1

# 回滚到特定版本
alembic downgrade <revision_id>
```

## 配置管理

### 环境变量

所有配置通过环境变量管理，定义在`config.py`中：

```python
class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str
    JWT_SECRET: str
    # ...
    
    class Config:
        env_file = ".env"
```

### 添加新配置

1. 在`Settings`类中添加字段
2. 在`.env.example`中添加示例值
3. 更新文档

## API开发

### 创建新的路由模块

```python
# routers/example.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db

router = APIRouter()

@router.get("/items")
async def get_items(db: Session = Depends(get_db)):
    # 实现逻辑
    return {"items": []}
```

### 注册路由

在`main.py`中：

```python
from routers import example

app.include_router(
    example.router,
    prefix="/api/v1/example",
    tags=["Example"]
)
```

## Celery任务开发

### 创建异步任务

```python
# tasks.py
@celery_app.task(bind=True)
def my_async_task(self, param1, param2):
    """异步任务"""
    try:
        # 更新任务进度
        self.update_state(state='PROGRESS', meta={'progress': 50})
        
        # 执行任务逻辑
        result = do_something(param1, param2)
        
        return {'status': 'success', 'result': result}
    except Exception as e:
        logger.error(f"Task failed: {e}")
        raise
```

### 调用任务

```python
# 异步调用
task = my_async_task.delay(arg1, arg2)

# 获取任务ID
task_id = task.id

# 检查任务状态
result = celery_app.AsyncResult(task_id)
print(result.state)  # PENDING, PROGRESS, SUCCESS, FAILURE
```

## 错误处理

### 自定义异常

```python
class CustomException(Exception):
    def __init__(self, message: str, code: str):
        self.message = message
        self.code = code
        super().__init__(self.message)

@app.exception_handler(CustomException)
async def custom_exception_handler(request: Request, exc: CustomException):
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message
            }
        }
    )
```

### 使用错误码

```python
from main import ErrorCode

raise HTTPException(
    status_code=404,
    detail={
        "code": ErrorCode.RESOURCE_NOT_FOUND,
        "message": "资源不存在"
    }
)
```

## 测试

### 单元测试

```python
# tests/test_models.py
import pytest
from models import User
from database import SessionLocal

def test_create_user():
    db = SessionLocal()
    user = User(
        username="test",
        email="test@example.com",
        password_hash="hashed",
        role="student"
    )
    db.add(user)
    db.commit()
    
    assert user.id is not None
    db.close()
```

### API测试

```python
# tests/test_api.py
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
```

### 运行测试

```bash
cd backend
pytest
pytest -v  # 详细输出
pytest tests/test_models.py  # 运行特定文件
```

## 日志

### 使用日志

```python
import logging

logger = logging.getLogger(__name__)

logger.info("信息日志")
logger.warning("警告日志")
logger.error("错误日志", exc_info=True)
```

### 查看日志

```bash
# 应用日志
tail -f backend/logs/app.log

# Docker日志
docker-compose logs -f backend
```

## 代码规范

### Python风格

- 遵循PEP 8
- 使用类型注解
- 函数和类添加文档字符串
- 变量命名使用snake_case
- 类名使用PascalCase

### 示例

```python
from typing import List, Optional
from uuid import UUID

def get_user_by_id(db: Session, user_id: UUID) -> Optional[User]:
    """
    根据ID获取用户
    
    Args:
        db: 数据库会话
        user_id: 用户ID
        
    Returns:
        User对象或None
    """
    return db.query(User).filter(User.id == user_id).first()
```

## Git工作流

### 分支策略

- `main`: 生产分支
- `develop`: 开发分支
- `feature/*`: 功能分支
- `bugfix/*`: 修复分支

### 提交规范

```bash
# 功能
git commit -m "feat: 添加用户认证功能"

# 修复
git commit -m "fix: 修复登录token过期问题"

# 文档
git commit -m "docs: 更新API文档"

# 重构
git commit -m "refactor: 重构数据库查询逻辑"
```

## 性能优化

### 数据库查询优化

```python
# 使用索引
# 在models.py中添加index=True

# 避免N+1查询
users = db.query(User).options(
    joinedload(User.classes_taught)
).all()

# 分页查询
from sqlalchemy import func

total = db.query(func.count(User.id)).scalar()
users = db.query(User).offset(skip).limit(limit).all()
```

### Redis缓存

```python
from redis_client import redis_client
import json

# 设置缓存
redis_client.setex(
    f"user:{user_id}",
    3600,  # 1小时
    json.dumps(user_data)
)

# 获取缓存
cached = redis_client.get(f"user:{user_id}")
if cached:
    return json.loads(cached)
```

## 调试技巧

### 使用pdb

```python
import pdb; pdb.set_trace()
```

### 使用日志调试

```python
logger.debug(f"Variable value: {variable}")
```

### Docker调试

```bash
# 进入容器
docker-compose exec backend bash

# 查看环境变量
docker-compose exec backend env

# 执行Python命令
docker-compose exec backend python -c "from database import engine; print(engine)"
```

## 部署检查清单

- [ ] 更新所有密钥和密码
- [ ] 设置DEBUG=False
- [ ] 配置CORS_ORIGINS为生产域名
- [ ] 配置HTTPS证书
- [ ] 设置数据库备份
- [ ] 配置日志轮转
- [ ] 设置监控和告警
- [ ] 进行负载测试
- [ ] 准备回滚方案

## 常用命令

```bash
# 查看数据库表
docker-compose exec postgres psql -U postgres -d poetry_platform -c "\dt"

# 查看Redis键
docker-compose exec redis redis-cli KEYS "*"

# 清空Redis
docker-compose exec redis redis-cli FLUSHALL

# 重建数据库
docker-compose down -v
docker-compose up -d postgres
docker-compose exec backend alembic upgrade head

# 查看Celery任务
docker-compose exec celery_worker celery -A tasks.celery_app inspect active
```

## 获取帮助

- 查看API文档: http://localhost:8000/docs
- 阅读README.md
- 查看日志文件
- 提交Issue

祝开发顺利！
