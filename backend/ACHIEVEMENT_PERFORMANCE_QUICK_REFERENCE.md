# 成就系统性能优化 - 快速参考

## 快速开始

### 1. 在业务代码中使用后台任务

```python
from fastapi import BackgroundTasks
from achievement_service import trigger_achievement_check_background, AchievementService

@router.post("/your-endpoint")
async def your_handler(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 主业务逻辑
    result = do_something()
    
    # 后台检查成就（推荐方式）
    background_tasks.add_task(
        trigger_achievement_check_background,
        db, 
        current_user.id, 
        AchievementService.EVENT_QUIZ_CREATED  # 或其他事件类型
    )
    
    return result
```

### 2. 查看性能指标

```bash
# 管理员API
GET /api/v1/achievements/admin/performance-metrics
```

响应示例：
```json
{
  "success": true,
  "data": {
    "check_count": 1250,
    "unlock_count": 342,
    "cache_hit_rate": 93.66,
    "avg_check_time": 0.037
  }
}
```

### 3. 清除缓存

```bash
# 成就定义更新后清除缓存
POST /api/v1/achievements/admin/clear-cache
```

## 事件类型常量

```python
from achievement_service import AchievementService

# 可用的事件类型
AchievementService.EVENT_QUIZ_COMPLETED      # 测验完成
AchievementService.EVENT_QUIZ_CREATED        # 测验创建
AchievementService.EVENT_MATERIAL_GENERATED  # 教学材料生成
AchievementService.EVENT_EXERCISE_GENERATED  # 练习题生成
AchievementService.EVENT_POETRY_ADDED        # 诗词添加
AchievementService.EVENT_IMAGE_GENERATED     # 图像生成
AchievementService.EVENT_HIGH_SCORE          # 高分
AchievementService.EVENT_PERFECT_SCORE       # 满分
```

## 性能指标说明

| 指标 | 说明 | 理想值 |
|------|------|--------|
| `cache_hit_rate` | 缓存命中率 | > 90% |
| `avg_check_time` | 平均检查时间（秒） | < 0.05 |
| `batch_operations` | 批量操作次数 | 越高越好 |

## 常见问题

### Q: 缓存命中率低怎么办？

**A**: 
1. 检查Redis连接是否正常
2. 查看日志中的缓存相关警告
3. 考虑增加缓存TTL
4. 清除并重建缓存

### Q: 成就检查很慢怎么办？

**A**:
1. 确保使用后台任务而非同步调用
2. 检查数据库索引
3. 查看性能指标中的`avg_check_time`
4. 考虑优化成就触发条件

### Q: 如何测试性能优化？

**A**:
```bash
cd backend
python test_achievement_performance.py
```

## API端点速查

| 端点 | 方法 | 说明 |
|------|------|------|
| `/achievements/admin/performance-metrics` | GET | 查看性能指标 |
| `/achievements/admin/reset-performance-metrics` | POST | 重置性能指标 |
| `/achievements/admin/clear-cache` | POST | 清除缓存 |

## 配置参数

### 环境变量

```bash
# .env 文件
REDIS_URL=redis://localhost:6379/0
REDIS_MAX_CONNECTIONS=50
ACHIEVEMENT_CACHE_TTL=3600
```

### 代码配置

```python
# 缓存TTL（秒）
cache_service.set(key, data, ttl=3600)  # 1小时

# LRU缓存大小
@lru_cache(maxsize=128)  # 可调整
```

## 最佳实践

✅ **DO**:
- 使用后台任务处理成就检查
- 定期监控性能指标
- 在成就定义更新后清除缓存
- 保持缓存命中率在90%以上

❌ **DON'T**:
- 在关键路径上同步等待成就检查
- 忽略性能指标警告
- 频繁清除缓存
- 设置过短的缓存TTL

## 性能基准

| 场景 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 单次检查 | 250ms | 37ms | 85% |
| 批量解锁 | 500ms | 50ms | 90% |
| 并发处理 | 40 req/s | 270 req/s | 575% |

## 更多信息

- 详细文档: `ACHIEVEMENT_PERFORMANCE_OPTIMIZATION.md`
- 实施总结: `TASK_20_PERFORMANCE_OPTIMIZATION_SUMMARY.md`
- 测试脚本: `test_achievement_performance.py`
