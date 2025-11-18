# 测验创建422错误修复

## 问题描述

创建测验时返回 422 错误（Unprocessable Entity）：
```
POST http://localhost:8000/api/v1/quizzes 422 (Unprocessable Entity)
```

## 问题分析

前端发送的数据包含了后端模型不支持的字段，导致Pydantic验证失败。

### 前端发送的数据

```javascript
{
  quiz_type: "single",
  poetry_ids: ["uuid"],
  title: "测验标题",
  description: "测验描述",
  time_limit: 0,  // ❌ 后端要求 ge=1
  total_score: 100,
  pass_score: 60,
  class_id: "uuid",  // ❌ 后端模型不支持
  start_time: null,  // ❌ 后端模型不支持
  end_time: null,    // ❌ 后端模型不支持
  questions: [...]
}
```

### 后端模型问题

1. **time_limit 验证过严**：要求 `ge=1`，但前端可能发送 0 表示不限时
2. **缺少字段**：`class_id`、`start_time`、`end_time` 字段在模型中不存在

## 修复方案

### 1. 更新 QuizCreate 模型 (backend/schemas.py)

```python
class QuizCreate(BaseModel):
    """创建测验请求（增强版）"""
    title: str = Field(..., min_length=1, max_length=200, description="测验标题")
    description: Optional[str] = Field(None, max_length=1000, description="测验描述")
    quiz_type: str = Field(default="single", description="测验类型：single或comprehensive")
    poetry_ids: List[UUID] = Field(..., min_items=1, description="诗词ID列表")
    time_limit: Optional[int] = Field(None, ge=0, description="时间限制（分钟），0表示不限时")  # ✓ 改为 ge=0
    total_score: int = Field(default=100, ge=1, description="总分")
    pass_score: Optional[int] = Field(None, ge=0, description="及格分")
    questions: Optional[List[QuizQuestionCreate]] = Field(None, description="题目列表")
    class_id: Optional[UUID] = Field(None, description="班级ID（可选）")  # ✓ 新增
    start_time: Optional[datetime] = Field(None, description="开始时间（可选）")  # ✓ 新增
    end_time: Optional[datetime] = Field(None, description="结束时间（可选）")  # ✓ 新增
```

### 2. 更新创建测验API (backend/routers/quizzes_router.py)

```python
# 创建测验
# 注意：class_id, start_time, end_time 暂时不保存到数据库（需要数据库迁移）
quiz = Quiz(
    user_id=current_user.id,
    title=quiz_data.title,
    description=quiz_data.description,
    quiz_type=quiz_data.quiz_type,
    status='draft',
    time_limit=quiz_data.time_limit,
    total_score=quiz_data.total_score,
    pass_score=quiz_data.pass_score,
    poetry_id=quiz_data.poetry_ids[0] if quiz_data.quiz_type == 'single' else None
)
```

## 修改说明

### 1. time_limit 验证放宽

- **修改前**：`ge=1`（必须大于等于1）
- **修改后**：`ge=0`（允许0，表示不限时）

### 2. 添加可选字段

添加了三个可选字段，允许前端发送但暂时不保存到数据库：
- `class_id`：班级ID
- `start_time`：开始时间
- `end_time`：结束时间

这些字段需要数据库迁移才能真正保存，目前只是接受但不使用。

## 测试步骤

1. 重启后端服务（如果需要）
2. 在前端创建测验
3. 填写测验信息
4. 选择诗词和题目
5. 点击"创建测验"

## 预期结果

✅ 测验创建成功
✅ 返回 201 Created
✅ 跳转到测验管理页面
✅ 可以看到新创建的测验

## 后续工作

如果需要真正使用 `class_id`、`start_time`、`end_time` 字段，需要：

1. **数据库迁移**：添加这些字段到 Quiz 表
2. **更新模型**：在 `models.py` 中添加字段定义
3. **更新API**：在创建测验时保存这些字段
4. **更新响应**：在 QuizResponse 中包含这些字段

### 数据库迁移示例

```python
# 在 Quiz 模型中添加
class Quiz(Base):
    # ... 现有字段 ...
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id"), nullable=True, index=True)
    start_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    
    # 关系
    class_ = relationship("Class", back_populates="quizzes")
```

## 相关文件

- `backend/schemas.py` - Pydantic 模型定义
- `backend/routers/quizzes_router.py` - 测验API路由
- `backend/models.py` - SQLAlchemy 模型定义
- `frontend/src/views/quiz/QuizCreate.vue` - 前端创建测验页面

## 注意事项

1. **向后兼容**：新增的字段都是可选的，不影响现有功能
2. **数据验证**：time_limit 允许 0 值，表示不限时
3. **暂不保存**：class_id、start_time、end_time 暂时不保存到数据库
