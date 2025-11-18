# 成就系统错误处理快速参考

## 快速开始

### 在业务模块中触发成就检查

```python
from achievement_service import trigger_achievement_check, AchievementService

# 在路由中（异步）
try:
    await trigger_achievement_check(
        db,
        current_user.id,
        AchievementService.EVENT_QUIZ_CREATED
    )
except Exception as e:
    logger.warning(f"Achievement check failed: {e}")

# 在 Celery 任务中（同步）
try:
    import asyncio
    asyncio.run(trigger_achievement_check(
        db,
        user_id,
        AchievementService.EVENT_MATERIAL_GENERATED
    ))
except Exception as e:
    logger.error(f"Achievement check failed: {e}")
```

### 管理员查询日志

```bash
# 获取最近的错误日志
curl -X GET "http://localhost:8000/achievements/admin/logs?level=ERROR&hours=24" \
  -H "Authorization: Bearer {admin_token}"

# 获取系统指标
curl -X GET "http://localhost:8000/achievements/admin/metrics" \
  -H "Authorization: Bearer {admin_token}"

# 健康检查
curl -X GET "http://localhost:8000/achievements/admin/health-check" \
  -H "Authorization: Bearer {admin_token}"
```

## 事件类型常量

```python
# 学习类
AchievementService.EVENT_QUIZ_COMPLETED      # 完成测验
AchievementService.EVENT_HIGH_SCORE          # 高分
AchievementService.EVENT_PERFECT_SCORE       # 满分
AchievementService.EVENT_CONSECUTIVE_DAYS    # 连续天数

# 教学类
AchievementService.EVENT_MATERIAL_GENERATED  # 生成教学材料
AchievementService.EVENT_EXERCISE_GENERATED  # 生成练习
AchievementService.EVENT_QUIZ_CREATED        # 创建测验

# 诗词类
AchievementService.EVENT_POETRY_ADDED        # 添加诗词
AchievementService.EVENT_IMAGE_GENERATED     # 生成图像
```

## 日志级别

- **INFO**: 正常操作（成就解锁、进度更新）
- **WARNING**: 非关键失败（通知发送失败）
- **ERROR**: 关键失败（数据库操作失败）
- **DEBUG**: 调试信息（进度计算、条件检查）

## 错误处理原则

1. ✅ **成就检查失败不影响主业务**
2. ✅ **单个成就失败不影响其他成就**
3. ✅ **通知失败不影响成就解锁**
4. ✅ **所有错误都记录详细日志**
5. ✅ **提供管理员查询接口**

## 常见问题

### Q: 成就未解锁怎么办？

```bash
# 1. 查看用户日志
GET /achievements/admin/logs?user_id={user_id}&hours=24

# 2. 运行追溯解锁
POST /achievements/admin/retroactive-unlock/{user_id}
```

### Q: 如何查看系统错误？

```bash
# 查看错误统计
GET /achievements/admin/error-stats?hours=24

# 查看错误日志
GET /achievements/admin/logs?level=ERROR&hours=24
```

### Q: 如何监控系统健康？

```bash
# 健康检查
GET /achievements/admin/health-check

# 系统指标
GET /achievements/admin/metrics
```

## 集成检查清单

在新模块中集成成就系统时，确保：

- [ ] 导入 `trigger_achievement_check` 和 `AchievementService`
- [ ] 在适当的位置调用 `trigger_achievement_check()`
- [ ] 使用 try-catch 包裹调用
- [ ] 记录日志（成功和失败）
- [ ] 确保异步/同步调用正确
- [ ] 测试成就触发是否正常

## 示例代码

### 完整的路由集成示例

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from models import User
from achievement_service import trigger_achievement_check, AchievementService
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/my-resource")
async def create_resource(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 主业务逻辑
    resource = create_my_resource(...)
    db.add(resource)
    db.commit()
    
    # 触发成就检查（不影响主业务）
    try:
        await trigger_achievement_check(
            db,
            current_user.id,
            AchievementService.EVENT_MATERIAL_GENERATED
        )
        logger.info(f"Achievement check triggered for user {current_user.id}")
    except Exception as e:
        logger.warning(f"Achievement check failed: {e}")
    
    return {"id": resource.id, "status": "created"}
```

### 完整的 Celery 任务集成示例

```python
from celery import shared_task
from database import SessionLocal
from achievement_service import trigger_achievement_check, AchievementService
import asyncio
import logging

logger = logging.getLogger(__name__)

@shared_task
def process_task(user_id: str):
    db = SessionLocal()
    
    try:
        # 主业务逻辑
        result = do_something(db, user_id)
        
        # 触发成就检查
        try:
            asyncio.run(trigger_achievement_check(
                db,
                UUID(user_id),
                AchievementService.EVENT_MATERIAL_GENERATED
            ))
            logger.info(f"Achievement check triggered for user {user_id}")
        except Exception as e:
            logger.error(f"Achievement check failed: {e}")
        
        return result
    
    finally:
        db.close()
```

## 日志查询示例

### Python 代码

```python
from achievement_logging_service import AchievementLoggingService

# 创建日志服务
logging_service = AchievementLoggingService(db)

# 获取最近的日志
logs = logging_service.get_recent_logs(
    limit=100,
    level="ERROR",
    hours=24
)

# 获取错误统计
stats = logging_service.get_error_statistics(hours=24)

# 获取系统指标
metrics = logging_service.get_system_metrics()
```

### API 调用

```python
import requests

# 管理员 token
headers = {"Authorization": f"Bearer {admin_token}"}

# 获取日志
response = requests.get(
    "http://localhost:8000/achievements/admin/logs",
    params={"limit": 100, "level": "ERROR", "hours": 24},
    headers=headers
)
logs = response.json()

# 获取指标
response = requests.get(
    "http://localhost:8000/achievements/admin/metrics",
    headers=headers
)
metrics = response.json()
```

## 测试错误处理

```python
import pytest
from unittest.mock import patch, MagicMock

@pytest.mark.asyncio
async def test_achievement_check_failure_does_not_affect_main_flow():
    """测试成就检查失败不影响主业务流程"""
    
    # Mock 成就服务抛出异常
    with patch('achievement_service.AchievementService.check_and_unlock_achievements') as mock_check:
        mock_check.side_effect = Exception("Database error")
        
        # 调用业务逻辑
        result = await create_quiz(...)
        
        # 主业务应该成功
        assert result.status == "created"
        
        # 成就检查应该被调用（即使失败）
        mock_check.assert_called_once()

@pytest.mark.asyncio
async def test_notification_failure_does_not_prevent_unlock():
    """测试通知失败不影响成就解锁"""
    
    # Mock WebSocket 通知失败
    with patch('websocket_manager.safe_send_achievement_notification') as mock_send:
        mock_send.return_value = False
        
        # 触发成就解锁
        await trigger_achievement_check(...)
        
        # 检查成就是否已解锁（即使通知失败）
        user_achievement = db.query(UserAchievement).filter(...).first()
        assert user_achievement.progress == 100
```

## 性能优化建议

1. **使用后台任务**: 对于非实时成就，使用 Celery 后台处理
2. **批量操作**: 追溯解锁时使用批量查询和插入
3. **缓存成就定义**: 使用 Redis 缓存成就定义
4. **异步处理**: 使用 FastAPI 的 BackgroundTasks

```python
from fastapi import BackgroundTasks

@router.post("/resource")
async def create_resource(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 主业务逻辑
    resource = create_my_resource(...)
    
    # 后台处理成就检查
    background_tasks.add_task(
        trigger_achievement_check,
        db, current_user.id, AchievementService.EVENT_MATERIAL_GENERATED
    )
    
    return {"id": resource.id}
```

## 更多信息

详细文档请参考: `ACHIEVEMENT_ERROR_HANDLING_GUIDE.md`
