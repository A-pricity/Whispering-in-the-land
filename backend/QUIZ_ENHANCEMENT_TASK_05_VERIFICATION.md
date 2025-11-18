# 测验功能增强 - 任务5实现验证

## 任务概述
扩展测验创建和更新接口，支持：
- quiz_type 字段（single/comprehensive）
- poetry_ids 数组，创建测验-诗词关联
- 批量创建题目（包含 poetry_id 和 source_exercise_id）
- GET 接口返回关联的诗词列表

## 实现的功能

### 1. POST /api/v1/quizzes - 创建测验（增强版）

**新增功能：**
- ✅ 支持 `quiz_type` 字段（single 或 comprehensive）
- ✅ 支持 `poetry_ids` 数组，可以关联多首诗词
- ✅ 自动创建 QuizPoetry 关联记录
- ✅ 支持批量创建题目，包含 `poetry_id` 和 `source_exercise_id`
- ✅ 返回关联的诗词列表

**请求示例：**
```json
{
  "title": "唐诗综合测验",
  "description": "测试综合测验",
  "quiz_type": "comprehensive",
  "poetry_ids": ["uuid1", "uuid2"],
  "time_limit": 60,
  "total_score": 100,
  "pass_score": 60,
  "questions": [
    {
      "exercise_id": "exercise_uuid1",
      "poetry_id": "poetry_uuid1",
      "source_exercise_id": "source_uuid1",
      "order": 1
    },
    {
      "exercise_id": "exercise_uuid2",
      "poetry_id": "poetry_uuid2",
      "source_exercise_id": "source_uuid2",
      "order": 2
    }
  ]
}
```

**响应示例：**
```json
{
  "id": "quiz_uuid",
  "title": "唐诗综合测验",
  "description": "测试综合测验",
  "quiz_type": "comprehensive",
  "status": "draft",
  "time_limit": 60,
  "total_score": 100,
  "pass_score": 60,
  "poetries": [
    {
      "id": "uuid1",
      "title": "静夜思",
      "author": "李白",
      "dynasty": "唐"
    },
    {
      "id": "uuid2",
      "title": "春晓",
      "author": "孟浩然",
      "dynasty": "唐"
    }
  ],
  "questions": [...],
  "created_at": "2024-01-01T00:00:00"
}
```

### 2. GET /api/v1/quizzes/{quiz_id} - 获取测验详情（增强版）

**新增功能：**
- ✅ 返回 `quiz_type` 字段
- ✅ 返回 `total_score` 和 `pass_score` 字段
- ✅ 返回关联的诗词列表 `poetries`
- ✅ 加载 Quiz.poetries 关系

**响应示例：**
```json
{
  "id": "quiz_uuid",
  "title": "测验标题",
  "quiz_type": "comprehensive",
  "total_score": 100,
  "pass_score": 60,
  "poetries": [
    {
      "id": "uuid1",
      "title": "静夜思",
      "author": "李白",
      "dynasty": "唐"
    }
  ],
  "questions": [...],
  ...
}
```

### 3. PATCH /api/v1/quizzes/{quiz_id} - 更新测验（增强版）

**新增功能：**
- ✅ 支持更新 `quiz_type`
- ✅ 支持更新 `total_score` 和 `pass_score`
- ✅ 支持更新 `poetry_ids`，自动更新 QuizPoetry 关联
- ✅ 更新练习题时自动设置 `poetry_id`
- ✅ 返回更新后的诗词列表

**请求示例：**
```json
{
  "quiz_type": "comprehensive",
  "poetry_ids": ["uuid1", "uuid2"],
  "total_score": 120,
  "pass_score": 72
}
```

### 4. 其他端点更新

**已更新的端点：**
- ✅ POST /api/v1/quizzes/from-exercises - 创建测验-诗词关联
- ✅ POST /api/v1/quizzes/{quiz_id}/publish - 返回诗词列表
- ✅ POST /api/v1/quizzes/{quiz_id}/unpublish - 返回诗词列表

## 数据库模型支持

### QuizPoetry 模型
已存在于 models.py，用于测验和诗词的多对多关系：
```python
class QuizPoetry(Base):
    __tablename__ = "quiz_poetry"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id", ondelete="CASCADE"))
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id", ondelete="CASCADE"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### Quiz 模型
已包含所需字段：
- `quiz_type` - 测验类型
- `total_score` - 总分
- `pass_score` - 及格分
- `poetries` - 关联的诗词列表（通过 quiz_poetry 表）

### QuizQuestion 模型
已包含所需字段：
- `poetry_id` - 关联诗词ID
- `source_exercise_id` - 来源练习题ID
- `order` - 题目顺序

## Schema 支持

### QuizCreate Schema
已更新支持：
- `quiz_type` - 测验类型（single/comprehensive）
- `poetry_ids` - 诗词ID列表
- `total_score` - 总分
- `pass_score` - 及格分
- `questions` - 题目列表（包含 poetry_id 和 source_exercise_id）

### QuizUpdate Schema
已更新支持：
- `quiz_type` - 测验类型
- `poetry_ids` - 诗词ID列表
- `total_score` - 总分
- `pass_score` - 及格分

### QuizResponse Schema
已更新支持：
- `quiz_type` - 测验类型
- `total_score` - 总分
- `pass_score` - 及格分
- `poetries` - 诗词列表（PoetrySimpleResponse）

## 验证方法

### 手动测试步骤

1. **创建单首诗词测验：**
```bash
curl -X POST "http://localhost:8000/api/v1/quizzes" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "静夜思测验",
    "quiz_type": "single",
    "poetry_ids": ["POETRY_UUID"],
    "time_limit": 30,
    "total_score": 100,
    "pass_score": 60,
    "questions": [
      {
        "exercise_id": "EXERCISE_UUID",
        "poetry_id": "POETRY_UUID",
        "order": 1
      }
    ]
  }'
```

2. **创建综合测验：**
```bash
curl -X POST "http://localhost:8000/api/v1/quizzes" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "唐诗综合测验",
    "quiz_type": "comprehensive",
    "poetry_ids": ["POETRY_UUID1", "POETRY_UUID2"],
    "time_limit": 60,
    "total_score": 100,
    "pass_score": 60
  }'
```

3. **获取测验详情（验证诗词列表）：**
```bash
curl -X GET "http://localhost:8000/api/v1/quizzes/QUIZ_UUID" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

4. **更新测验诗词关联：**
```bash
curl -X PATCH "http://localhost:8000/api/v1/quizzes/QUIZ_UUID" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "poetry_ids": ["NEW_POETRY_UUID1", "NEW_POETRY_UUID2"]
  }'
```

## 代码质量检查

### 语法检查
```bash
cd backend
python -m py_compile routers/quizzes_router.py
```

### 类型检查（如果使用 mypy）
```bash
mypy routers/quizzes_router.py
```

## 实现细节

### 关键代码片段

1. **创建测验-诗词关联：**
```python
from models import QuizPoetry
for poetry_id in quiz_data.poetry_ids:
    quiz_poetry = QuizPoetry(
        quiz_id=quiz.id,
        poetry_id=poetry_id
    )
    db.add(quiz_poetry)
```

2. **加载诗词列表：**
```python
quiz_with_details = db.query(Quiz).options(
    joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
    joinedload(Quiz.poetries)
).filter(Quiz.id == quiz.id).first()
```

3. **构建诗词响应：**
```python
from schemas import PoetrySimpleResponse
poetries_response = [
    PoetrySimpleResponse(
        id=p.id,
        title=p.title,
        author=p.author,
        dynasty=p.dynasty
    )
    for p in quiz_with_details.poetries
]
```

## 兼容性说明

### 向后兼容
- ✅ 保留了原有的 `POST /api/v1/quizzes/from-exercises` 端点
- ✅ 原有的单首诗词测验功能仍然可用
- ✅ 所有现有的测验记录仍然有效

### 数据迁移
如果需要迁移现有数据：
1. 为现有测验设置 `quiz_type = 'single'`
2. 为现有测验创建 QuizPoetry 关联（基于 poetry_id）
3. 为现有 QuizQuestion 设置 poetry_id 和 source_exercise_id

## 下一步

任务5已完成，可以继续实现：
- 任务6：前端诗词选择器组件
- 任务7：前端题库选择器组件
- 任务8：前端AI生成配置器组件

## 总结

✅ 所有任务要求已实现：
1. ✅ 扩展 POST /api/v1/quizzes 接口
2. ✅ 支持 quiz_type 字段
3. ✅ 支持 poetry_ids 数组，创建测验-诗词关联
4. ✅ 支持批量创建题目（包含 poetry_id 和 source_exercise_id）
5. ✅ 扩展 GET /api/v1/quizzes/{id} 接口，返回关联的诗词列表

代码已通过语法检查，无诊断错误。
