# 测验增强模型使用指南

## 快速参考

### 创建单首诗词测验

```python
from models import Quiz, QuizQuestion, QuizPoetry
from uuid import uuid4

# 创建测验
quiz = Quiz(
    id=uuid4(),
    user_id=user_id,
    title="《静夜思》测验",
    description="测试对《静夜思》的理解",
    quiz_type="single",  # 单首诗词
    poetry_id=poetry_id,  # 可选，保持向后兼容
    time_limit=30,
    total_score=100,
    pass_score=60,
    status="draft"
)

# 添加诗词关联（可选，如果使用 poetry_id 则不需要）
quiz_poetry = QuizPoetry(
    id=uuid4(),
    quiz_id=quiz.id,
    poetry_id=poetry_id
)

# 添加题目
question = QuizQuestion(
    id=uuid4(),
    quiz_id=quiz.id,
    exercise_id=exercise_id,
    poetry_id=poetry_id,
    source_exercise_id=source_exercise_id,  # 如果来自练习题库
    order=0
)

db.add(quiz)
db.add(quiz_poetry)
db.add(question)
db.commit()
```

### 创建综合测验

```python
# 创建综合测验
quiz = Quiz(
    id=uuid4(),
    user_id=user_id,
    title="唐诗综合测验",
    description="包含多首唐诗的综合测验",
    quiz_type="comprehensive",  # 综合测验
    poetry_id=None,  # 综合测验不设置单一诗词
    time_limit=60,
    total_score=100,
    pass_score=60,
    status="draft"
)

# 添加多首诗词关联
poetry_ids = [poetry_id_1, poetry_id_2, poetry_id_3]
for poetry_id in poetry_ids:
    quiz_poetry = QuizPoetry(
        id=uuid4(),
        quiz_id=quiz.id,
        poetry_id=poetry_id
    )
    db.add(quiz_poetry)

# 添加题目（来自不同诗词）
for i, (exercise_id, poetry_id) in enumerate(exercise_list):
    question = QuizQuestion(
        id=uuid4(),
        quiz_id=quiz.id,
        exercise_id=exercise_id,
        poetry_id=poetry_id,
        order=i
    )
    db.add(question)

db.add(quiz)
db.commit()
```

### 查询测验及其关联诗词

```python
from sqlalchemy.orm import joinedload

# 查询测验，预加载诗词
quiz = db.query(Quiz)\
    .options(joinedload(Quiz.poetries))\
    .filter(Quiz.id == quiz_id)\
    .first()

# 访问关联的诗词
for poetry in quiz.poetries:
    print(f"{poetry.title} - {poetry.author}")

# 查询测验的题目
questions = db.query(QuizQuestion)\
    .filter(QuizQuestion.quiz_id == quiz_id)\
    .order_by(QuizQuestion.order)\
    .all()
```

### 使用 Pydantic Schema

```python
from schemas import QuizCreate, QuizResponse

# 创建测验请求
quiz_data = QuizCreate(
    title="唐诗测验",
    description="测试唐诗知识",
    quiz_type="comprehensive",
    poetry_ids=[poetry_id_1, poetry_id_2],
    time_limit=45,
    total_score=100,
    pass_score=60,
    questions=[
        QuizQuestionCreate(
            exercise_id=exercise_id_1,
            poetry_id=poetry_id_1,
            order=0
        ),
        QuizQuestionCreate(
            exercise_id=exercise_id_2,
            poetry_id=poetry_id_2,
            order=1
        )
    ]
)

# 验证会自动进行
# - quiz_type 必须是 'single' 或 'comprehensive'
# - single 类型只能有1首诗词
# - comprehensive 类型至少需要2首诗词
# - pass_score 不能超过 total_score
```

### 查询按诗词分组的题目

```python
from sqlalchemy import func

# 查询测验中每首诗词的题目数量
question_counts = db.query(
    QuizQuestion.poetry_id,
    func.count(QuizQuestion.id).label('count')
)\
    .filter(QuizQuestion.quiz_id == quiz_id)\
    .group_by(QuizQuestion.poetry_id)\
    .all()

for poetry_id, count in question_counts:
    print(f"诗词 {poetry_id}: {count} 道题")
```

### 更新测验

```python
from schemas import QuizUpdate

# 更新测验信息
update_data = QuizUpdate(
    title="新标题",
    total_score=120,
    pass_score=72
)

# 应用更新
for field, value in update_data.dict(exclude_unset=True).items():
    setattr(quiz, field, value)

db.commit()
```

## 字段说明

### Quiz 模型

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | UUID | 是 | uuid4() | 主键 |
| user_id | UUID | 是 | - | 创建者ID |
| title | String(200) | 是 | - | 测验标题 |
| description | Text | 否 | None | 测验描述 |
| quiz_type | String(20) | 是 | 'single' | 测验类型：single/comprehensive |
| poetry_id | UUID | 否 | None | 单一诗词ID（向后兼容） |
| time_limit | Integer | 否 | None | 时间限制（分钟） |
| total_score | Integer | 是 | 100 | 总分 |
| pass_score | Integer | 否 | None | 及格分 |
| status | String(20) | 是 | 'draft' | 状态：draft/published/archived |
| published_at | DateTime | 否 | None | 发布时间 |
| created_at | DateTime | 是 | now() | 创建时间 |

### QuizPoetry 模型

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | UUID | 是 | uuid4() | 主键 |
| quiz_id | UUID | 是 | - | 测验ID |
| poetry_id | UUID | 是 | - | 诗词ID |
| created_at | DateTime | 是 | now() | 创建时间 |

### QuizQuestion 模型

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | UUID | 是 | uuid4() | 主键 |
| quiz_id | UUID | 是 | - | 测验ID |
| exercise_id | UUID | 是 | - | 练习题ID |
| poetry_id | UUID | 否 | None | 关联诗词ID |
| source_exercise_id | UUID | 否 | None | 来源练习题ID |
| order | Integer | 是 | 0 | 题目顺序 |

## 关系说明

### Quiz 关系

- `user`: 多对一，关联到 User（创建者）
- `poetry`: 多对一，关联到 Poetry（单一诗词，向后兼容）
- `poetries`: 多对多，通过 quiz_poetry 关联到多个 Poetry
- `questions`: 一对多，关联到 QuizQuestion
- `records`: 一对多，关联到 QuizRecord

### QuizQuestion 关系

- `quiz`: 多对一，关联到 Quiz
- `exercise`: 多对一，关联到 Exercise（题目内容）
- `poetry`: 多对一，关联到 Poetry（题目所属诗词）
- `source_exercise`: 多对一，关联到 Exercise（来源练习题）

## 最佳实践

### 1. 选择测验类型

- **单首诗词测验**：适合针对性练习，使用 `quiz_type="single"`
- **综合测验**：适合阶段性考核，使用 `quiz_type="comprehensive"`

### 2. 诗词关联

- 单首诗词测验：可以使用 `poetry_id` 或 `quiz_poetry` 表
- 综合测验：必须使用 `quiz_poetry` 表，`poetry_id` 设为 None

### 3. 题目顺序

- 使用 `order` 字段控制题目显示顺序
- 建议从 0 开始递增
- 查询时使用 `order_by(QuizQuestion.order)`

### 4. 来源追踪

- 使用 `source_exercise_id` 记录题目来源
- 便于后续分析和题目复用
- 可以为空（如 AI 生成的新题目）

### 5. 分数设置

- `total_score` 应该等于所有题目分数之和
- `pass_score` 通常设置为 total_score 的 60%
- 验证器会确保 pass_score ≤ total_score

## 常见问题

### Q: 单首诗词测验是否必须使用 poetry_id？

A: 不是必须的。可以只使用 quiz_poetry 表。poetry_id 主要是为了向后兼容。

### Q: 如何区分单首和综合测验？

A: 通过 `quiz_type` 字段。'single' 表示单首，'comprehensive' 表示综合。

### Q: QuizQuestion 的 poetry_id 和 Quiz 的 poetry_id 有什么区别？

A: Quiz.poetry_id 是向后兼容字段，QuizQuestion.poetry_id 用于标识每道题目属于哪首诗词（在综合测验中很有用）。

### Q: source_exercise_id 什么时候使用？

A: 当题目来自练习题库时使用。如果是 AI 生成的新题目，可以为空。

### Q: 如何确保 quiz_poetry 不重复？

A: 数据库有唯一约束 `uq_quiz_poetry` 在 (quiz_id, poetry_id) 上，防止重复关联。

## 迁移说明

运行迁移：
```bash
cd backend
alembic upgrade head
```

回滚迁移：
```bash
alembic downgrade -1
```

检查迁移状态：
```bash
alembic current
```

查看迁移历史：
```bash
alembic history
```
