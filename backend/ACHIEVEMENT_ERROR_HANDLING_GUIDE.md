# 成就系统错误处理和日志指南

## 概述

本文档描述了成就系统的错误处理策略和日志记录机制，确保成就系统的失败不会影响主业务流程。

## 错误处理原则

### 1. 非阻塞原则

成就系统的所有操作都采用非阻塞设计：
- 成就检查失败不影响主业务流程
- 成就解锁失败不影响主业务流程
- WebSocket 通知失败不影响成就解锁

### 2. 分层错误处理

```
业务模块 (try-catch)
    ↓
trigger_achievement_check() (try-catch, 不抛出异常)
    ↓
AchievementService.check_and_unlock_achievements() (try-catch)
    ↓
单个成就检查 (try-catch, 继续处理其他成就)
    ↓
解锁/更新进度 (try-catch, 记录日志)
```

### 3. 详细日志记录

所有操作都记录详细日志：
- **INFO**: 正常操作（成就解锁、进度更新）
- **WARNING**: 非关键失败（通知发送失败）
- **ERROR**: 关键失败（数据库操作失败）
- **DEBUG**: 调试信息（进度计算、条件检查）

## 核心组件

### 1. trigger_achievement_check()

辅助函数，在业务模块中触发成就检查。

**错误处理**:
```python
async def trigger_achievement_check(db: Session, user_id: UUID, event_type: str, event_data: Dict[str, Any] = None):
    try:
        logger.info(f"Triggering achievement check for user {user_id}, event: {event_type}")
        service = AchievementService(db)
        await service.check_and_unlock_achievements(user_id, event_type, event_data)
        logger.debug(f"Achievement check completed successfully")
    except Exception as e:
        # 记录错误但不抛出异常，确保不影响主业务流程
        logger.error(
            f"Achievement check failed for user {user_id}, event: {event_type}. "
            f"Error: {str(e)}. Main business flow continues.",
            exc_info=True
        )
        # 不重新抛出异常
```

**使用示例**:
```python
# 在业务模块中
try:
    await trigger_achievement_check(
        db,
        current_user.id,
        AchievementService.EVENT_QUIZ_CREATED
    )
    logger.info("Achievement check triggered")
except Exception as e:
    # 这个异常实际上不会被抛出，但保留 try-catch 作为防御性编程
    logger.warning(f"Achievement check failed: {e}")
```

### 2. AchievementService

核心服务类，处理成就检查和解锁。

**错误处理策略**:

#### check_and_unlock_achievements()
- 捕获所有异常
- 单个成就失败不影响其他成就
- 记录详细日志
- 使用 AchievementLoggingService 记录操作

```python
async def check_and_unlock_achievements(self, user_id: UUID, event_type: str, event_data: Dict[str, Any] = None):
    logging_service = get_achievement_logging_service(self.db)
    
    try:
        # 获取成就列表
        achievements = self.db.query(Achievement).filter(...).all()
        
        for achievement in achievements:
            try:
                # 检查单个成就
                # ...
            except Exception as e:
                # 单个成就失败，记录日志并继续
                logger.error(f"Error checking achievement {achievement.id}: {e}", exc_info=True)
                if logging_service:
                    logging_service.log_error(...)
                continue
        
        # 记录成功
        if logging_service:
            logging_service.log_achievement_check(user_id, event_type, success=True)
    
    except Exception as e:
        # 整体失败
        logger.error(f"Error checking achievements: {e}", exc_info=True)
        if logging_service:
            logging_service.log_achievement_check(user_id, event_type, success=False)
```

#### _unlock_achievement()
- 数据库操作失败时回滚
- WebSocket 通知失败不影响解锁
- 记录解锁日志

```python
async def _unlock_achievement(self, user_id: UUID, achievement: Achievement):
    logging_service = get_achievement_logging_service(self.db)
    notification_sent = False
    
    try:
        # 数据库操作
        # ...
        self.db.commit()
        
        # WebSocket 通知（带错误处理）
        try:
            notification_sent = await safe_send_achievement_notification(...)
        except Exception as e:
            logger.error(f"Notification failed: {e}", exc_info=True)
            # 不抛出异常
        
        # 记录成功
        if logging_service:
            logging_service.log_achievement_unlock(
                user_id, achievement.id, achievement.name,
                success=True, notification_sent=notification_sent
            )
    
    except Exception as e:
        logger.error(f"Unlock failed: {e}", exc_info=True)
        self.db.rollback()
        
        # 记录失败
        if logging_service:
            logging_service.log_achievement_unlock(
                user_id, achievement.id, achievement.name,
                success=False
            )
```

#### _update_progress()
- 类似 _unlock_achievement() 的错误处理
- 记录进度更新日志

### 3. RetroactiveUnlockService

追溯解锁服务，批量处理成就。

**错误处理策略**:

#### unlock_for_user()
- 单个成就失败不影响其他成就
- 收集所有错误信息
- 返回详细结果

```python
async def unlock_for_user(self, user_id: UUID) -> Dict[str, Any]:
    errors = []
    
    for achievement in achievements:
        try:
            # 检查成就
            # ...
        except Exception as e:
            logger.error(f"Error checking achievement: {e}", exc_info=True)
            errors.append(f"Achievement {achievement.name}: {str(e)}")
            continue
    
    return {
        'user_id': str(user_id),
        'checked_count': checked_count,
        'unlocked_count': unlocked_count,
        'errors': errors  # 返回所有错误
    }
```

#### unlock_all_users()
- 单个用户失败不影响其他用户
- 收集失败用户信息
- 返回详细统计

```python
async def unlock_all_users(self) -> Dict[str, Any]:
    errors = []
    
    for user in users:
        try:
            # 处理用户
            # ...
        except Exception as e:
            logger.error(f"Error processing user {user.id}: {e}", exc_info=True)
            errors.append({
                'user_id': str(user.id),
                'username': user.username,
                'error': str(e)
            })
            continue
    
    return {
        'total_users': total_users,
        'processed_users': processed_users,
        'failed_users': failed_users,
        'errors': errors  # 返回所有错误
    }
```

### 4. AchievementLoggingService

专门的日志服务，提供结构化日志记录。

**功能**:
- `log_achievement_check()`: 记录成就检查
- `log_achievement_unlock()`: 记录成就解锁
- `log_progress_update()`: 记录进度更新
- `log_retroactive_unlock()`: 记录追溯解锁
- `log_error()`: 记录错误
- `get_recent_logs()`: 查询日志
- `get_error_statistics()`: 错误统计
- `get_system_metrics()`: 系统指标

**使用示例**:
```python
from achievement_logging_service import AchievementLoggingService

logging_service = AchievementLoggingService(db)

# 记录成就解锁
logging_service.log_achievement_unlock(
    user_id=user_id,
    achievement_id=achievement.id,
    achievement_name=achievement.name,
    success=True,
    notification_sent=True,
    details={'points': achievement.points}
)

# 记录错误
logging_service.log_error(
    operation="check_achievement",
    error_message=str(e),
    user_id=user_id,
    achievement_id=achievement.id,
    details={'event_type': event_type}
)
```

## 管理员接口

### 1. 日志查询

**端点**: `GET /achievements/admin/logs`

**参数**:
- `limit`: 返回的日志条数 (1-1000)
- `level`: 日志级别过滤 (INFO, WARNING, ERROR)
- `user_id`: 用户ID过滤
- `hours`: 时间范围（小时，1-168）

**示例**:
```bash
# 获取最近100条错误日志
GET /achievements/admin/logs?limit=100&level=ERROR&hours=24

# 获取特定用户的日志
GET /achievements/admin/logs?user_id=xxx&hours=48
```

### 2. 错误统计

**端点**: `GET /achievements/admin/error-stats`

**参数**:
- `hours`: 时间范围（小时）

**返回**:
```json
{
  "success": true,
  "data": {
    "time_range_hours": 24,
    "total_errors": 5,
    "error_types": {
      "database_error": 2,
      "notification_error": 3
    },
    "affected_users": 3
  }
}
```

### 3. 系统指标

**端点**: `GET /achievements/admin/metrics`

**返回**:
```json
{
  "success": true,
  "data": {
    "timestamp": "2024-01-01T00:00:00",
    "total_achievements": 50,
    "total_users": 1000,
    "total_unlocked": 5000,
    "in_progress": 500,
    "recent_unlocked_24h": 100,
    "average_unlock_rate": 10.0,
    "status": "operational"
  }
}
```

### 4. 健康检查

**端点**: `GET /achievements/admin/health-check`

**返回**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00",
  "statistics": {
    "total_achievements": 50,
    "total_users": 1000,
    "total_unlocked": 5000,
    "in_progress": 500,
    "average_unlock_rate": 10.0
  },
  "issues": [],
  "message": "成就系统运行正常"
}
```

## 集成点错误处理

### 1. 路由集成

所有路由集成点都应该有 try-catch：

```python
# 在路由处理函数中
try:
    await trigger_achievement_check(
        db,
        current_user.id,
        AchievementService.EVENT_QUIZ_CREATED
    )
    logger.info("Achievement check triggered")
except Exception as e:
    # 成就检查失败不影响主流程
    logger.warning(f"Failed to trigger achievement check: {e}")
```

### 2. Celery 任务集成

Celery 任务中需要使用 asyncio.run()：

```python
# 在 Celery 任务中
try:
    asyncio.run(trigger_achievement_check(
        db,
        user_uuid,
        AchievementService.EVENT_MATERIAL_GENERATED
    ))
    logger.info("Achievement check triggered")
except Exception as e:
    # 成就系统失败不影响主业务流程
    logger.error(f"Failed to trigger achievement check: {e}")
```

### 3. 同步函数集成

在同步函数中需要创建事件循环：

```python
# 在同步函数中
try:
    import asyncio
    from achievement_service import trigger_achievement_check, AchievementService
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(
        trigger_achievement_check(
            db,
            user_id,
            AchievementService.EVENT_POETRY_ADDED
        )
    )
    logger.info("Achievement check triggered")
except Exception as e:
    logger.error(f"Failed to trigger achievement check: {e}")
finally:
    loop.close()
```

## 日志配置

### 推荐的日志配置

在 `main.py` 或配置文件中：

```python
import logging
from logging.handlers import RotatingFileHandler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        # 控制台输出
        logging.StreamHandler(),
        # 文件输出（自动轮转）
        RotatingFileHandler(
            'logs/achievement_system.log',
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
    ]
)

# 设置成就系统日志级别
achievement_logger = logging.getLogger('achievement_service')
achievement_logger.setLevel(logging.INFO)
```

### 生产环境日志

生产环境建议使用专业的日志管理系统：
- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Splunk**
- **Datadog**
- **CloudWatch** (AWS)

## 监控和告警

### 推荐的监控指标

1. **错误率**: 成就检查失败的比例
2. **解锁延迟**: 从触发到解锁的时间
3. **通知成功率**: WebSocket 通知的成功率
4. **数据库性能**: 成就查询的响应时间

### 告警规则

1. **高错误率**: 错误率 > 5% 时告警
2. **通知失败**: 通知失败率 > 10% 时告警
3. **数据库慢查询**: 查询时间 > 1s 时告警
4. **系统异常**: 连续失败 > 10 次时告警

## 故障排查

### 常见问题

#### 1. 成就未解锁

**检查步骤**:
1. 查看日志: `GET /achievements/admin/logs?user_id=xxx`
2. 检查触发条件是否满足
3. 检查数据库中的 UserAchievement 记录
4. 运行追溯解锁: `POST /achievements/admin/retroactive-unlock/{user_id}`

#### 2. 通知未收到

**检查步骤**:
1. 检查 WebSocket 连接状态
2. 查看日志中的通知发送记录
3. 刷新页面查看成就列表

#### 3. 性能问题

**检查步骤**:
1. 查看系统指标: `GET /achievements/admin/metrics`
2. 检查数据库查询性能
3. 检查成就定义数量
4. 考虑添加缓存

## 最佳实践

### 1. 防御性编程

- 所有外部调用都要有 try-catch
- 验证输入参数
- 使用类型提示
- 添加详细的日志

### 2. 优雅降级

- 成就系统失败不影响主业务
- 通知失败时用户仍可查看成就
- 数据库操作失败时回滚

### 3. 可观测性

- 记录详细的日志
- 提供查询接口
- 监控关键指标
- 设置告警规则

### 4. 测试

- 单元测试覆盖错误场景
- 集成测试验证错误处理
- 压力测试验证性能
- 混沌工程测试容错能力

## 总结

成就系统的错误处理遵循以下原则：

1. **非阻塞**: 失败不影响主业务
2. **分层处理**: 每层都有错误处理
3. **详细日志**: 记录所有操作和错误
4. **可观测**: 提供查询和监控接口
5. **优雅降级**: 部分失败不影响整体

通过这些机制，确保成就系统稳定可靠，即使出现问题也不会影响用户的核心体验。
