# 测验管理后端实现总结

## 概述

本文档总结了测验管理后端的增强实现，包括新增的API端点和功能。

## 实现的功能

### 1. 从选定练习题创建测验 (POST /api/v1/quizzes/from-exercises)

**功能描述：**
- 允许教师从现有练习题库中选择特定题目创建测验
- 支持自定义测验标题、描述和时间限制
- 创建的测验默认为草稿状态

**请求参数：**
```json
{
  "title": "测验标题",
  "description": "测验描述（可选）",
  "poetry_id": "诗词UUID",
  "exercise_ids": ["练习题UUID数组"],
  "time_limit": 30
}
```

**验证逻辑：**
- 验证诗词存在
- 验证所有练习题存在且属于指定诗词
- 按照传入顺序创建题目关联

### 2. 从文件导入练习题创建测验 (POST /api/v1/quizzes/import)

**功能描述：**
- 支持从CSV或JSON文件导入练习题
- 自动创建不存在的练习题
- 使用导入的题目创建测验

**支持的文件格式：**

**CSV格式：**
```csv
question_type,question_text,options,correct_answer,explanation,difficulty
choice,"题目内容","{""A"":""选项A"",""B"":""选项B""}","A","解析",1
```

**JSON格式：**
```json
[
  {
    "question_type": "choice",
    "question_text": "题目内容",
    "options": {"A": "选项A", "B": "选项B"},
    "correct_answer": "A",
    "explanation": "解析",
    "difficulty": 1
  }
]
```

### 3. 增强的测验列表查询 (GET /api/v1/quizzes)

**新增功能：**
- 按状态筛选（draft, published, archived）
- 按标题搜索
- 返回练习题数量
- 返回状态和发布时间

**查询参数：**
- `page`: 页码
- `page_size`: 每页数量
- `poetry_id`: 按诗词筛选
- `status_filter`: 按状态筛选
- `search`: 按标题搜索

### 4. 完整的测验详情查询 (GET /api/v1/quizzes/{id})

**增强功能：**
- 返回完整的练习题详情（包含内容、选项、答案）
- 包含测验描述、状态、发布时间
- 智能显示答案（创建者或已完成者可见）

### 5. 更新测验 (PATCH /api/v1/quizzes/{id})

**功能描述：**
- 更新测验标题、描述、时间限制
- 更新练习题选择和顺序
- 仅允许编辑草稿状态的测验

**请求参数：**
```json
{
  "title": "新标题（可选）",
  "description": "新描述（可选）",
  "time_limit": 45,
  "exercise_ids": ["新的练习题UUID数组（可选）"]
}
```

**验证逻辑：**
- 只能编辑草稿状态的测验
- 如果更新练习题列表，验证所有题目存在且属于该诗词

### 6. 删除测验 (DELETE /api/v1/quizzes/{id})

**功能描述：**
- 删除测验及其关联的题目
- 仅允许删除草稿状态的测验
- 提供详细的确认提示

**错误消息：**
- 如果尝试删除已发布的测验，提示先取消发布
- 明确说明删除操作的不可逆性

### 7. 发布测验 (POST /api/v1/quizzes/{id}/publish)

**功能描述：**
- 将测验状态从 draft 更改为 published
- 设置发布时间戳
- 发布后不可直接编辑

**验证逻辑：**
- 测验必须至少包含一道题目
- 只能发布草稿状态的测验

### 8. 取消发布测验 (POST /api/v1/quizzes/{id}/unpublish)

**功能描述：**
- 将测验状态从 published 更改为 draft
- 清除发布时间戳
- 允许再次编辑

## 数据模型更新

### Quiz 模型新增字段：
- `description`: TEXT - 测验描述
- `status`: VARCHAR(20) - 测验状态（draft, published, archived）
- `published_at`: TIMESTAMP - 发布时间

### 新增 Pydantic 模式：
- `QuizFromExercisesCreate`: 从练习题创建测验请求
- `QuizImportCreate`: 从文件导入创建测验请求
- `QuizUpdate`: 更新测验请求
- `QuizListItemResponse`: 测验列表项响应

## 安全性考虑

1. **输入验证：**
   - 所有文本字段使用 InputValidator 进行清理
   - 文件格式验证（仅支持 CSV 和 JSON）
   - 练习题数量限制（1-50题）

2. **权限控制：**
   - 所有操作需要用户认证
   - 只能操作自己创建的测验
   - 状态转换验证（草稿→发布→草稿）

3. **数据完整性：**
   - 验证练习题属于指定诗词
   - 级联删除关联的 quiz_questions
   - 事务处理确保数据一致性

## 使用示例

### 1. 从练习题创建测验

```bash
curl -X POST "http://localhost:8000/api/v1/quizzes/from-exercises" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "《静夜思》测验",
    "description": "测试对《静夜思》的理解",
    "poetry_id": "uuid-here",
    "exercise_ids": ["ex-uuid-1", "ex-uuid-2", "ex-uuid-3"],
    "time_limit": 30
  }'
```

### 2. 从文件导入创建测验

```bash
curl -X POST "http://localhost:8000/api/v1/quizzes/import" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "title=导入的测验" \
  -F "poetry_id=uuid-here" \
  -F "time_limit=45" \
  -F "file=@exercises.json"
```

### 3. 查询测验列表（带筛选）

```bash
curl -X GET "http://localhost:8000/api/v1/quizzes?status_filter=draft&search=静夜思" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. 更新测验

```bash
curl -X PATCH "http://localhost:8000/api/v1/quizzes/{quiz_id}" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "更新后的标题",
    "description": "更新后的描述",
    "time_limit": 45
  }'
```

### 5. 发布测验

```bash
curl -X POST "http://localhost:8000/api/v1/quizzes/{quiz_id}/publish" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 6. 取消发布测验

```bash
curl -X POST "http://localhost:8000/api/v1/quizzes/{quiz_id}/unpublish" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 7. 删除测验

```bash
curl -X DELETE "http://localhost:8000/api/v1/quizzes/{quiz_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 测试建议

### 单元测试：
1. 测试从练习题创建测验的各种场景
2. 测试文件导入的CSV和JSON格式解析
3. 测试状态转换逻辑（draft ↔ published）
4. 测试权限验证
5. 测试删除限制

### 集成测试：
1. 完整的测验创建→编辑→发布→取消发布→删除流程
2. 文件导入的端到端测试
3. 并发操作测试
4. 错误处理测试

## 注意事项

1. **状态管理：**
   - 只有草稿状态的测验可以编辑和删除
   - 已发布的测验需要先取消发布才能编辑或删除

2. **文件导入：**
   - CSV文件必须包含表头
   - JSON文件必须是数组格式
   - 导入失败不会创建部分数据（事务回滚）

3. **练习题顺序：**
   - 从练习题创建时，按照 exercise_ids 数组的顺序
   - 更新时可以重新排序

4. **级联删除：**
   - 删除测验会自动删除 quiz_questions 关联
   - 不会删除练习题本身（Exercise 表）

## 后续优化建议

1. 添加测验模板功能
2. 支持批量操作（批量发布、批量删除）
3. 添加测验复制功能
4. 支持更多文件格式（Excel）
5. 添加测验预览功能
6. 实现测验版本控制

## 相关文件

- `backend/models.py` - 数据模型定义
- `backend/schemas.py` - Pydantic 模式定义
- `backend/routers/quizzes_router.py` - 测验路由实现
- `backend/main.py` - 主应用配置

## 更新日期

2025-01-13
