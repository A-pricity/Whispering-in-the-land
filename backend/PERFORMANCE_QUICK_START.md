# 性能优化快速开始指南

本指南帮助您快速开始使用性能优化功能。

## 1. 数据库优化

### 验证和创建索引

在首次部署或数据库迁移后，运行索引优化脚本：

```bash
cd backend
python db_optimization.py
```

这将：
- ✅ 验证所有必需的索引
- ✅ 创建缺失的索引
- ✅ 分析表统计信息
- ✅ 显示表大小和行数

### 在代码中使用优化查询

#### 示例1: 获取诗词及关联资源（避免N+1）

**之前（有N+1问题）:**
```python
# 查询诗词
poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()

# 查询教学材料（N+1问题）
materials = db.query(TeachingMaterial).filter(
    TeachingMaterial.poetry_id == poetry_id
).all()

# 查询练习题（N+1问题）
exercises = db.query(Exercise).filter(
    Exercise.poetry_id == poetry_id
).all()
```

**之后（优化版）:**
```python
from query_optimizer import QueryOptimizer

optimizer = QueryOptimizer()
poetry = optimizer.get_poetry_with_resources(db, poetry_id, user_id)
# 一次查询获取诗词及所有关联资源
```

#### 示例2: 获取班级学生及统计

**之前（有N+1问题）:**
```python
# 查询学生
memberships = db.query(ClassMembership).filter(
    ClassMembership.class_id == class_id
).all()

students_data = []
for membership in memberships:
    student = membership.student  # N+1
    
    # 统计测验数量（N+1）
    quiz_count = db.query(QuizRecord).filter(
        QuizRecord.user_id == student.id
    ).count()
    
    # 计算平均分（N+1）
    avg_score = db.query(func.avg(QuizRecord.score)).filter(
        QuizRecord.user_id == student.id
    ).scalar()
    
    students_data.append({...})
```

**之后（优化版）:**
```python
from query_optimizer import QueryOptimizer

optimizer = QueryOptimizer()
students_data = optimizer.get_students_with_stats(db, class_id)
# 使用批量查询，避免N+1问题
```

## 2. 缓存使用

### 基本缓存操作

```python
from cache_service import cache_service

# 设置缓存（默认1小时过期）
cache_service.set_poetry(poetry_id, poetry_data)

# 获取缓存
poetry = cache_service.get_poetry(poetry_id)

# 删除缓存
cache_service.delete_poetry(poetry_id)
```

### 使用缓存装饰器

```python
from cache_service import cached, cache_invalidate

# 自动缓存函数结果
@cached(prefix="user:", ttl=3600)
def get_user_info(user_id: str):
    # 第一次调用查询数据库
    # 后续调用从缓存返回
    user = db.query(User).filter(User.id == user_id).first()
    return user

# 自动使缓存失效
@cache_invalidate(prefix="user:")
def update_user_info(user_id: str, data: dict):
    # 更新数据库
    user = db.query(User).filter(User.id == user_id).first()
    user.username = data['username']
    db.commit()
    # 函数执行后自动删除缓存
    return user
```

### 在路由中使用缓存

```python
from fastapi import APIRouter, Depends
from cache_service import cache_service
import hashlib
import json

@router.get("/poetry")
def get_poetry_list(
    search: str = None,
    grade_level: str = None,
    page: int = 1,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 生成缓存键
    filters = {"search": search, "grade_level": grade_level, "page": page}
    filters_hash = hashlib.md5(json.dumps(filters, sort_keys=True).encode()).hexdigest()
    
    # 尝试从缓存获取
    cached_data = cache_service.get_poetry_list(str(current_user.id), filters_hash)
    if cached_data:
        return cached_data
    
    # 缓存未命中，查询数据库
    poetry_list = db.query(Poetry).filter(...).all()
    
    # 存入缓存
    result = {"items": poetry_list, "total": len(poetry_list)}
    cache_service.set_poetry_list(str(current_user.id), filters_hash, result, ttl=300)
    
    return result
```

### 缓存失效策略

在数据更新时使相关缓存失效：

```python
@router.put("/poetry/{poetry_id}")
def update_poetry(
    poetry_id: str,
    poetry_data: PoetryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 更新数据库
    poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
    poetry.title = poetry_data.title
    db.commit()
    
    # 使相关缓存失效
    cache_service.delete_poetry(poetry_id)
    cache_service.invalidate_poetry_list(str(current_user.id))
    cache_service.invalidate_exercises_by_poetry(poetry_id)
    cache_service.invalidate_materials_by_poetry(poetry_id)
    
    return poetry
```

## 3. 缓存预热

### 系统启动时预热

在应用启动时预热热点数据：

```python
# main.py
from cache_warmer import warm_cache

@app.on_event("startup")
async def startup_event():
    # 预热缓存
    warm_cache()
```

### 手动预热

```bash
cd backend
python cache_warmer.py
```

或通过API（管理员）：

```bash
# 预热所有热点数据
curl -X POST http://localhost:8000/api/v1/cache/warm \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# 预热诗词缓存
curl -X POST "http://localhost:8000/api/v1/cache/warm/poetry?limit=100" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

## 4. 监控和管理

### 查看缓存统计

```bash
curl http://localhost:8000/api/v1/cache/stats \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

响应示例：
```json
{
  "status": "success",
  "data": {
    "total_keys": 1234,
    "hits": 5678,
    "misses": 234,
    "hit_rate": 96.04
  }
}
```

### 清除缓存

```bash
# 清除特定诗词缓存
curl -X DELETE http://localhost:8000/api/v1/cache/clear/poetry/{poetry_id} \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# 清除特定用户缓存
curl -X DELETE http://localhost:8000/api/v1/cache/clear/user/{user_id} \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# 按模式清除缓存
curl -X DELETE "http://localhost:8000/api/v1/cache/clear/pattern?pattern=poetry:*" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

## 5. 定期维护

### 每周任务

```bash
# 分析表统计信息
cd backend
python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().analyze_tables()"
```

### 每月任务

```bash
# 清理表（VACUUM）
cd backend
python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().vacuum_tables()"
```

### 定时任务配置（Cron）

```bash
# 编辑crontab
crontab -e

# 添加以下任务

# 每天凌晨2点预热缓存
0 2 * * * cd /path/to/backend && python cache_warmer.py

# 每周日凌晨3点分析表
0 3 * * 0 cd /path/to/backend && python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().analyze_tables()"

# 每月1号凌晨4点清理表
0 4 1 * * cd /path/to/backend && python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().vacuum_tables()"
```

## 6. 性能检查清单

在部署新版本或遇到性能问题时，使用此清单：

### 数据库检查

- [ ] 所有必需的索引已创建
- [ ] 表统计信息已更新（ANALYZE）
- [ ] 慢查询已优化
- [ ] 连接池配置合理
- [ ] 没有N+1查询问题

### 缓存检查

- [ ] Redis服务正常运行
- [ ] 缓存命中率 > 80%
- [ ] 热点数据已预热
- [ ] 缓存失效策略正确
- [ ] TTL设置合理

### 代码检查

- [ ] 使用了查询优化工具
- [ ] 使用了joinedload/selectinload
- [ ] 实现了分页查询
- [ ] 避免了SELECT *
- [ ] 使用了批量操作

## 7. 常见问题

### Q: 缓存命中率低怎么办？

A: 
1. 检查TTL是否过短
2. 执行缓存预热
3. 检查缓存失效逻辑是否过于频繁
4. 优化缓存键设计

### Q: 数据库查询慢怎么办？

A:
1. 检查是否有必需的索引
2. 使用EXPLAIN分析查询计划
3. 检查是否有N+1问题
4. 使用查询优化工具

### Q: 如何验证优化效果？

A:
1. 查看API响应时间日志
2. 检查缓存命中率
3. 监控数据库查询时间
4. 使用性能测试工具

## 8. 下一步

- 阅读完整的 [性能优化文档](PERFORMANCE_OPTIMIZATION.md)
- 配置监控和告警
- 定期检查性能指标
- 根据实际情况调整优化策略

## 9. 获取帮助

如果遇到问题：

1. 查看日志文件 `logs/app.log`
2. 检查Redis连接 `GET /api/v1/cache/health`
3. 查看缓存统计 `GET /api/v1/cache/stats`
4. 查看数据库统计 `python db_optimization.py`

---

**提示**: 性能优化是一个持续的过程，需要根据实际使用情况不断调整和优化。
