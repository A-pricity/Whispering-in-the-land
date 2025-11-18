# 测验功能增强 - 任务1：数据库模型扩展

## 完成日期
2025-11-14

## 任务概述
扩展数据库模型以支持测验功能增强，包括单首诗词测验和综合测验两种模式。

## 实现的更改

### 1. Quiz 模型扩展 (backend/models.py)

#### 新增字段：
- `quiz_type`: String(20) - 测验类型（single/comprehensive），默认值 'single'
- `total_score`: Integer - 总分，默认值 100
- `pass_score`: Integer - 及格分（可选）

#### 修改字段：
- `poetry_id`: 改为可选（nullable=True），支持综合测验不需要单一诗词

#### 新增关系：
- `poetries`: 通过 quiz_poetry 中间表建立与 Poetry 的多对多关系

### 2. QuizPoetry 中间表（新建）

创建了 `quiz_poetry` 表来支持测验和诗词的多对多关系：

#### 字段：
- `id`: UUID - 主键
- `quiz_id`: UUID - 外键关联 quizzes.id（级联删除）
- `poetry_id`: UUID - 外键关联 poetry.id（级联删除）
- `created_at`: DateTime - 创建时间

#### 索引：
- `ix_quiz_poetry_quiz_id`: quiz_id 索引
- `ix_quiz_poetry_poetry_id`: poetry_id 索引
- `uq_quiz_poetry`: (quiz_id, poetry_id) 唯一约束

### 3. QuizQuestion 模型扩展

#### 新增字段：
- `poetry_id`: UUID - 关联诗词ID（可选）
- `source_exercise_id`: UUID - 来源练习题ID（可选）
- `order`: Integer - 题目顺序，默认值 0

#### 新增关系：
- `poetry`: 关联到 Poetry 模型
- `source_exercise`: 关联到 Exercise 模型（来源练习题）

#### 关系修正：
- 明确指定 `exercise` 和 `source_exercise` 的 foreign_keys，解决多外键歧义

### 4. Pydantic Schemas 更新 (backend/schemas.py)

#### 新增 Schema：
- `QuizQuestionCreate`: 测验题目创建请求
- `PoetrySimpleResponse`: 诗词简单响应（用于测验中）

#### 更新 Schema：
- `QuizCreate`: 增强版创建请求
  - 支持 `quiz_type` 字段
  - 支持 `poetry_ids` 数组（多首诗词）
  - 支持 `total_score` 和 `pass_score`
  - 支持 `questions` 列表
  - 添加验证器：quiz_type、poetry_ids 数量、pass_score 不超过 total_score

- `QuizUpdate`: 更新请求
  - 支持所有新字段的更新
  - 添加相应的验证器

- `QuizResponse`: 响应模型
  - 添加 `quiz_type`、`total_score`、`pass_score` 字段
  - 添加 `poetries` 列表（关联的诗词）
  - `poetry_id` 改为可选

- `QuizListItemResponse`: 列表项响应
  - 添加 `quiz_type`、`total_score`、`pass_score` 字段
  - `poetry_id` 改为可选

#### 保留兼容性：
- `QuizFromExercisesCreate`: 保留原有的从练习题创建测验的接口
- `QuizImportCreate`: 保留原有的导入接口

### 5. 数据库迁移脚本

创建了 Alembic 迁移脚本：`backend/alembic/versions/20251114_quiz_enhancement_models.py`

#### 迁移内容：
1. 创建 `quiz_poetry` 表及其索引和约束
2. 向 `quizzes` 表添加新字段（quiz_type, total_score, pass_score）
3. 修改 `quizzes.poetry_id` 为可选
4. 向 `quiz_questions` 表添加新字段（poetry_id, source_exercise_id）
5. 创建相应的索引和外键约束

#### 迁移特性：
- 包含 upgrade() 和 downgrade() 函数
- 为现有数据设置默认值
- 支持回滚操作

### 6. 验证脚本

创建了 `backend/verify_quiz_enhancement_models.py` 用于验证模型定义：

#### 验证内容：
- Quiz 模型的新字段
- poetry_id 可空性
- QuizPoetry 模型的所有字段
- QuizQuestion 模型的新字段
- 所有模型关系的正确性

## 验证结果

✅ 所有模型验证通过：
- Quiz 模型：quiz_type, total_score, pass_score 字段存在
- poetry_id 字段可为空（支持综合测验）
- QuizPoetry 模型：所有字段正确
- QuizQuestion 模型：poetry_id, source_exercise_id, order 字段存在
- 所有关系正确配置

## 技术要点

### 1. 多对多关系
使用 SQLAlchemy 的 `secondary` 参数建立 Quiz 和 Poetry 的多对多关系，通过 quiz_poetry 中间表。

### 2. 外键歧义解决
QuizQuestion 有两个指向 Exercise 的外键（exercise_id 和 source_exercise_id），通过明确指定 `foreign_keys` 参数解决关系歧义。

### 3. 向后兼容
- 保留了原有的 poetry_id 字段（改为可选）
- 保留了原有的 Schema 定义
- 新字段都有默认值，不影响现有数据

### 4. 数据验证
在 Pydantic Schema 中添加了多个验证器：
- quiz_type 只能是 'single' 或 'comprehensive'
- 单首诗词测验只能选择一首诗词
- 综合测验至少需要两首诗词
- 及格分不能超过总分

## 下一步

任务1已完成，可以继续执行任务2：后端 API - 练习题查询接口。

## 相关文件

- `backend/models.py` - 数据库模型定义
- `backend/schemas.py` - Pydantic 数据模型
- `backend/alembic/versions/20251114_quiz_enhancement_models.py` - 数据库迁移脚本
- `backend/verify_quiz_enhancement_models.py` - 模型验证脚本
- `backend/QUIZ_ENHANCEMENT_TASK_01_SUMMARY.md` - 本文档

## 注意事项

1. **运行迁移前备份数据库**：虽然迁移脚本包含回滚功能，但建议在生产环境运行前先备份数据库。

2. **迁移执行命令**：
   ```bash
   cd backend
   alembic upgrade head
   ```

3. **回滚命令**（如需要）：
   ```bash
   alembic downgrade -1
   ```

4. **现有数据处理**：
   - 现有的测验会自动设置为 'single' 类型
   - total_score 会设置为 100
   - poetry_id 保持原值

5. **API 兼容性**：
   - 现有的 API 端点仍然可以正常工作
   - 新功能需要使用新的 Schema 和端点
