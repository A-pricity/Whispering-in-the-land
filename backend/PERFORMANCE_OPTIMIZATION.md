# 性能优化文档

本文档描述了诗词里的山河古诗文AI教辅备课平台的性能优化实施方案。

## 概述

性能优化包含两个主要方面：
1. **数据库优化** - 索引验证、查询优化、避免N+1问题
2. **缓存策略** - Redis缓存、热点数据缓存、缓存失效策略

## 1. 数据库优化

### 1.1 索引管理

#### 已创建的索引

系统为以下表创建了索引以提高查询性能：

**用户表 (users)**
- `idx_user_username` - 用户名索引
- `idx_user_email` - 邮箱索引
- `idx_user_role` - 角色索引

**班级表 (classes)**
- `idx_class_teacher` - 教师ID索引
- `idx_class_invite_code` - 邀请码索引

**班级成员表 (class_memberships)**
- `idx_membership_class` - 班级ID索引
- `idx_membership_student` - 学生ID索引
- `idx_membership_status` - 状态索引

**API密钥表 (api_keys)**
- `idx_apikey_user` - 用户ID索引
- `idx_apikey_provider` - 服务商索引
- `idx_apikey_function` - 功能类型索引
- `idx_apikey_active` - 激活状态索引

**诗词表 (poetry)**
- `idx_poetry_user` - 用户ID索引
- `idx_poetry_grade` - 学段索引
- `idx_poetry_title` - 标题索引

**教学材料表 (teaching_materials)**
- `idx_material_poetry` - 诗词ID索引
- `idx_material_user` - 用户ID索引

**练习题表 (exercises)**
- `idx_exercise_poetry` - 诗词ID索引
- `idx_exercise_type` - 题型索引
- `idx_exercise_user` - 用户ID索引

**测验表 (quizzes)**
- `idx_quiz_user` - 用户ID索引
- `idx_quiz_poetry` - 诗词ID索引

**测验记录表 (quiz_records)**
- `idx_quiz_record_user` - 用户ID索引
- `idx_quiz_record_quiz` - 测验ID索引
- `idx_quiz_record_completed` - 完成时间索引

**错题表 (wrong_questions)**
- `idx_wrong_question_user` - 用户ID索引
- `idx_wrong_question_question` - 题目ID索引
- `idx_wrong_question_mastered` - 掌握状态索引

#### 索引验证和创建

使用 `db_optimization.py` 脚本验证和创建索引：

```bash
cd backend
python db_optimization.py
```

该脚本会：
1. 验证所有期望的索引是否存在
2. 创建缺失的索引
3. 分析表统计信息
4. 显示表大小和行数

### 1.2 查询优化

#### 避免N+1问题

使用 `query_optimizer.py` 模块提供的优化查询函数：

**诗词查询优化**
```python
from query_optimizer import QueryOptimizer

# 获取诗词及其关联资源（避免N+1）
optimizer = QueryOptimizer()
poetry = optimizer.get_poetry_with_resources(db, poetry_id, user_id)

# 获取诗词列表及资源统计
poetry_list, total = optimizer.get_poetry_list_with_counts(
    db, user_id, filters={'search': '李白'}, page=1, page_size=20
)
```

**班级学生查询优化**
```python
# 获取班级学生及学习统计（单次查询）
students = optimizer.get_students_with_stats(db, class_id)
```

**测验记录查询优化**
```python
# 获取测验记录及详情（预加载关联数据）
records, total = optimizer.get_quiz_records_with_details(
    db, user_id, filters={'poetry_id': poetry_id}, page=1, page_size=20
)
```

**错题查询优化**
```python
# 获取错题及详情（预加载题目和诗词）
wrong_questions, total = optimizer.get_wrong_questions_with_details(
    db, user_id, filters={'is_mastered': False}, page=1, page_size=20
)
```

#### 使用joinedload和selectinload

```python
from sqlalchemy.orm import joinedload, selectinload

# joinedload - 使用JOIN预加载（适合一对一、多对一）
quiz = db.query(Quiz).options(
    joinedload(Quiz.poetry),
    joinedload(Quiz.questions).joinedload(QuizQuestion.exercise)
).filter(Quiz.id == quiz_id).first()

# selectinload - 使用单独查询预加载（适合一对多）
class_obj = db.query(Class).options(
    selectinload(Class.memberships).selectinload(ClassMembership.student)
).filter(Class.id == class_id).first()
```

### 1.3 数据库连接池

已配置的连接池参数（`database.py`）：

```python
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,              # 连接池大小
    max_overflow=40,           # 最大溢出连接数
    pool_pre_ping=True,        # 连接前测试
    pool_recycle=3600,         # 连接回收时间（1小时）
    echo=DEBUG                 # 调试模式下打印SQL
)
```

### 1.4 表维护

定期执行表维护以保持性能：

```python
from db_optimization import DatabaseOptimizer

optimizer = DatabaseOptimizer()

# 分析表统计信息
optimizer.analyze_tables()

# 清理表（VACUUM）
optimizer.vacuum_tables()

# 获取表统计
stats = optimizer.get_table_stats()
```

## 2. 缓存策略

### 2.1 Redis缓存配置

已配置的Redis连接池（`redis_client.py`）：

```python
redis_pool = ConnectionPool.from_url(
    REDIS_URL,
    max_connections=50,        # 最大连接数
    decode_responses=True      # 自动解码响应
)
```

### 2.2 缓存服务

使用 `cache_service.py` 提供的缓存服务：

#### 基本缓存操作

```python
from cache_service import cache_service

# 设置缓存
cache_service.set("key", value, ttl=3600)

# 获取缓存
value = cache_service.get("key")

# 删除缓存
cache_service.delete("key")

# 按模式删除
cache_service.delete_pattern("poetry:*")
```

#### 诗词缓存

```python
# 缓存单个诗词
cache_service.set_poetry(poetry_id, poetry_data)

# 获取诗词缓存
poetry = cache_service.get_poetry(poetry_id)

# 删除诗词缓存
cache_service.delete_poetry(poetry_id)

# 缓存诗词列表
cache_service.set_poetry_list(user_id, filters_hash, data, ttl=300)

# 使诗词列表缓存失效
cache_service.invalidate_poetry_list(user_id)
```

#### 用户缓存

```python
# 缓存用户信息
cache_service.set_user(user_id, user_data, ttl=86400)

# 获取用户缓存
user = cache_service.get_user(user_id)

# 删除用户缓存
cache_service.delete_user(user_id)
```

#### 班级缓存

```python
# 缓存班级信息
cache_service.set_class(class_id, class_data)

# 缓存班级学生列表
cache_service.set_class_students(class_id, students_data, ttl=300)

# 使班级学生缓存失效
cache_service.invalidate_class_students(class_id)
```

### 2.3 缓存装饰器

使用装饰器简化缓存操作：

```python
from cache_service import cached, cache_invalidate

# 缓存函数结果
@cached(prefix="user:", ttl=3600)
def get_user_by_id(user_id: str):
    # 查询数据库
    return user_data

# 缓存失效
@cache_invalidate(prefix="user:")
def update_user(user_id: str, data: dict):
    # 更新数据库
    return updated_user
```

### 2.4 缓存预热

使用 `cache_warmer.py` 预热热点数据：

```bash
cd backend
python cache_warmer.py
```

或在代码中调用：

```python
from cache_warmer import CacheWarmer

warmer = CacheWarmer(db)

# 预热热门诗词
warmer.warm_popular_poetry(limit=100)

# 预热活跃用户
warmer.warm_active_users(limit=100)

# 预热所有成就
warmer.warm_all_achievements()

# 预热活跃班级
warmer.warm_active_classes(limit=50)

# 预热所有热点数据
results = warmer.warm_all()
```

### 2.5 缓存失效策略

#### 自动失效

缓存设置了TTL（Time To Live），到期自动失效：

- **短期缓存** (5分钟) - 列表数据、统计数据
- **中期缓存** (1小时) - 诗词、班级、测验
- **长期缓存** (24小时) - 用户信息、成就

#### 手动失效

在数据更新时手动使缓存失效：

```python
# 更新诗词后使相关缓存失效
def update_poetry(poetry_id, data):
    # 更新数据库
    poetry = update_poetry_in_db(poetry_id, data)
    
    # 使缓存失效
    cache_service.delete_poetry(poetry_id)
    cache_service.invalidate_poetry_list(poetry.user_id)
    cache_service.invalidate_exercises_by_poetry(poetry_id)
    cache_service.invalidate_materials_by_poetry(poetry_id)
    
    return poetry
```

### 2.6 缓存管理API

管理员可以通过API管理缓存：

**获取缓存统计**
```
GET /api/v1/cache/stats
```

**预热缓存**
```
POST /api/v1/cache/warm
POST /api/v1/cache/warm/poetry?limit=100
POST /api/v1/cache/warm/users?limit=100
```

**清除缓存**
```
DELETE /api/v1/cache/clear/poetry/{poetry_id}
DELETE /api/v1/cache/clear/user/{user_id}
DELETE /api/v1/cache/clear/pattern?pattern=poetry:*
DELETE /api/v1/cache/clear/all?confirm=true
```

**健康检查**
```
GET /api/v1/cache/health
```

## 3. 性能监控

### 3.1 缓存统计

```python
from cache_service import get_cache_stats

stats = get_cache_stats()
# {
#     "total_keys": 1234,
#     "hits": 5678,
#     "misses": 234,
#     "hit_rate": 96.04
# }
```

### 3.2 数据库统计

```python
from db_optimization import DatabaseOptimizer

optimizer = DatabaseOptimizer()
stats = optimizer.get_table_stats()
# {
#     "poetry": {"size": "1024 kB", "row_count": 500},
#     "users": {"size": "512 kB", "row_count": 100},
#     ...
# }
```

## 4. 最佳实践

### 4.1 查询优化

1. **使用索引** - 确保查询条件字段有索引
2. **避免N+1** - 使用joinedload/selectinload预加载关联数据
3. **分页查询** - 大数据集使用分页，避免一次加载过多数据
4. **选择性查询** - 只查询需要的字段，避免SELECT *
5. **批量操作** - 使用批量插入/更新代替循环单条操作

### 4.2 缓存使用

1. **热点数据** - 缓存频繁访问的数据（诗词、用户信息）
2. **合理TTL** - 根据数据更新频率设置合适的过期时间
3. **及时失效** - 数据更新时及时使相关缓存失效
4. **缓存预热** - 系统启动时预热热点数据
5. **监控命中率** - 定期检查缓存命中率，优化缓存策略

### 4.3 数据库维护

1. **定期分析** - 每周执行ANALYZE更新统计信息
2. **定期清理** - 每月执行VACUUM清理死元组
3. **监控慢查询** - 记录和优化慢查询
4. **索引维护** - 定期检查索引使用情况，删除无用索引

## 5. 性能指标

### 5.1 目标指标

- **API响应时间**: P95 < 200ms
- **数据库查询**: P95 < 50ms
- **缓存命中率**: > 80%
- **并发用户数**: 支持1000+

### 5.2 监控方法

1. **应用日志** - 记录请求耗时
2. **数据库日志** - 记录慢查询
3. **Redis监控** - 监控缓存命中率
4. **系统监控** - 监控CPU、内存、磁盘使用

## 6. 故障排查

### 6.1 性能问题

**症状**: API响应慢

**排查步骤**:
1. 检查应用日志，找出慢请求
2. 检查数据库慢查询日志
3. 检查缓存命中率
4. 使用EXPLAIN分析慢查询
5. 检查是否有N+1问题

**解决方案**:
- 添加缺失的索引
- 优化查询，使用预加载
- 增加缓存
- 优化业务逻辑

### 6.2 缓存问题

**症状**: 缓存命中率低

**排查步骤**:
1. 检查缓存统计
2. 检查TTL设置是否合理
3. 检查缓存失效逻辑
4. 检查Redis连接

**解决方案**:
- 调整TTL
- 优化缓存键设计
- 执行缓存预热
- 检查缓存失效策略

### 6.3 数据库问题

**症状**: 数据库连接耗尽

**排查步骤**:
1. 检查连接池配置
2. 检查是否有连接泄漏
3. 检查慢查询

**解决方案**:
- 增加连接池大小
- 修复连接泄漏
- 优化慢查询
- 使用连接池监控

## 7. 维护脚本

### 7.1 数据库优化脚本

```bash
# 验证和创建索引
python backend/db_optimization.py

# 分析表
python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().analyze_tables()"

# 清理表
python -c "from db_optimization import DatabaseOptimizer; DatabaseOptimizer().vacuum_tables()"
```

### 7.2 缓存管理脚本

```bash
# 预热缓存
python backend/cache_warmer.py

# 清空缓存（慎用）
python -c "from cache_service import cache_service; cache_service.clear_all_cache()"
```

## 8. 总结

通过实施数据库优化和缓存策略，系统性能得到显著提升：

1. **数据库优化**
   - 创建了全面的索引体系
   - 提供了查询优化工具避免N+1问题
   - 配置了高效的连接池

2. **缓存策略**
   - 实现了多层次的缓存机制
   - 提供了灵活的缓存失效策略
   - 支持缓存预热和管理

3. **监控和维护**
   - 提供了完善的监控工具
   - 支持定期维护任务
   - 提供了故障排查指南

这些优化措施确保了系统能够高效处理大量并发请求，为用户提供流畅的使用体验。
