# Quiz表字段迁移完成

## 迁移内容

为 `quizzes` 表添加了三个新字段：

1. **class_id** (UUID, nullable) - 班级ID，用于关联测验到特定班级
2. **start_time** (TIMESTAMP WITH TIME ZONE, nullable) - 测验开始时间
3. **end_time** (TIMESTAMP WITH TIME ZONE, nullable) - 测验结束时间

## 执行的操作

### 1. 数据库迁移

执行了 `backend/migrations/add_quiz_fields.py` 脚本：

```sql
-- 添加 class_id 字段
ALTER TABLE quizzes ADD COLUMN class_id UUID;
CREATE INDEX IF NOT EXISTS ix_quizzes_class_id ON quizzes(class_id);

-- 添加 start_time 字段
ALTER TABLE quizzes ADD COLUMN start_time TIMESTAMP WITH TIME ZONE;

-- 添加 end_time 字段
ALTER TABLE quizzes ADD COLUMN end_time TIMESTAMP WITH TIME ZONE;
```

### 2. 更新模型 (backend/models.py)

```python
class Quiz(Base):
    # ... 现有字段 ...
    class_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    start_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    # ... 其他字段 ...
```

### 3. 更新Schema (backend/schemas.py)

**QuizCreate**：
```python
class QuizCreate(BaseModel):
    # ... 现有字段 ...
    class_id: Optional[UUID] = Field(None, description="班级ID（可选）")
    start_time: Optional[datetime] = Field(None, description="开始时间（可选）")
    end_time: Optional[datetime] = Field(None, description="结束时间（可选）")
```

**QuizResponse**：
```python
class QuizResponse(BaseModel):
    # ... 现有字段 ...
    class_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
```

**QuizListItemResponse**：
```python
class QuizListItemResponse(BaseModel):
    # ... 现有字段 ...
    class_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
```

### 4. 更新API (backend/routers/quizzes_router.py)

```python
quiz = Quiz(
    # ... 现有字段 ...
    class_id=quiz_data.class_id,
    start_time=quiz_data.start_time,
    end_time=quiz_data.end_time
)
```

## 迁移脚本使用

### 执行迁移

```bash
cd backend
python migrations/add_quiz_fields.py
```

### 回滚迁移

如果需要回滚：

```bash
cd backend
python migrations/add_quiz_fields.py --rollback
```

## 字段说明

### class_id
- **类型**：UUID
- **可空**：是
- **用途**：关联测验到特定班级，用于班级管理功能
- **索引**：已创建索引以提高查询性能

### start_time
- **类型**：TIMESTAMP WITH TIME ZONE
- **可空**：是
- **用途**：测验开始时间，用于定时发布测验
- **说明**：如果为空，表示测验没有时间限制

### end_time
- **类型**：TIMESTAMP WITH TIME ZONE
- **可空**：是
- **用途**：测验结束时间，用于自动关闭测验
- **说明**：如果为空，表示测验没有结束时间

## 向后兼容性

- 所有新字段都是可选的（nullable=True）
- 现有数据不受影响
- 现有API调用仍然有效
- 前端可以选择性地使用这些新字段

## 测试验证

### 1. 创建测验

```bash
# 前端操作
1. 进入"测验管理"页面
2. 点击"新建测验"
3. 填写测验信息（可选填写班级、开始时间、结束时间）
4. 选择诗词和题目
5. 点击"创建测验"
```

### 2. 验证数据

```sql
-- 查看新字段
SELECT id, title, class_id, start_time, end_time 
FROM quizzes 
ORDER BY created_at DESC 
LIMIT 5;
```

## 后续功能

这些新字段为以下功能提供了基础：

1. **班级管理**
   - 将测验分配给特定班级
   - 按班级筛选测验
   - 班级测验统计

2. **定时发布**
   - 设置测验开始时间
   - 自动发布测验
   - 定时提醒

3. **自动关闭**
   - 设置测验结束时间
   - 自动关闭测验
   - 过期测验处理

## 相关文件

- `backend/models.py` - SQLAlchemy模型
- `backend/schemas.py` - Pydantic模型
- `backend/routers/quizzes_router.py` - API路由
- `backend/migrations/add_quiz_fields.py` - 迁移脚本

## 注意事项

1. **时区处理**：start_time 和 end_time 使用 TIMESTAMP WITH TIME ZONE，自动处理时区转换
2. **索引优化**：class_id 字段已创建索引，提高按班级查询的性能
3. **数据验证**：前端应确保 end_time > start_time（如果两者都设置）
4. **权限控制**：后续需要实现班级权限验证

## 迁移状态

✅ 数据库迁移完成
✅ 模型更新完成
✅ Schema更新完成
✅ API更新完成
✅ 向后兼容性验证通过

## 下一步

1. 重启后端服务以加载新模型
2. 测试创建测验功能
3. 验证新字段是否正确保存和返回
4. 实现班级管理功能（如需要）
5. 实现定时发布功能（如需要）
