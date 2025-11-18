# 测验学生端查看功能修复

## 问题描述
老师端发布测验后，学生端看不到可用的测验列表。

## 问题原因
1. 后端 `/api/v1/quizzes` 接口只返回当前用户创建的测验
2. 前端学生端只显示已完成的测验历史记录，没有显示可用测验列表

## 修复方案

### 后端修改
**文件**: `backend/routers/quizzes_router.py`

1. **获取测验列表接口** (`get_user_quizzes`)：
   - 添加 `view_mode` 参数：
     - `view_mode='my'`: 查询用户创建的测验（老师端）
     - `view_mode='available'`: 查询所有已发布的测验（学生端）
   - 在返回数据中添加 `quiz_record_id` 字段

2. **获取测验详情接口** (`get_quiz_detail`)：
   - 移除 `Quiz.user_id == current_user.id` 的限制
   - 添加权限检查：创建者可以访问任何状态，其他用户只能访问已发布的测验
   - 学生答题时不显示答案和解析

3. **提交测验接口** (`submit_quiz`)：
   - 移除 `Quiz.user_id == current_user.id` 的限制
   - 添加权限检查：只能提交已发布的测验

4. **获取测验结果接口** (`get_quiz_result`)：
   - 修改路径从 `/{quiz_id}/result` 到 `/results/{quiz_record_id}`
   - 使用 `quiz_record_id` 而不是 `quiz_id`

5. **获取鼓励语接口** (`get_quiz_encouragement`)：
   - 修改路径从 `/{quiz_id}/encouragement` 到 `/results/{quiz_record_id}/encouragement`
   - 使用 `quiz_record_id` 而不是 `quiz_id`

```python
# 关键代码示例
if view_mode == "available":
    # 学生端：查看所有已发布的测验
    query = db.query(Quiz).filter(Quiz.status == 'published')
else:
    # 老师端：查看自己创建的测验
    query = db.query(Quiz).filter(Quiz.user_id == current_user.id)

# 权限检查
if quiz.user_id != current_user.id and quiz.status != 'published':
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="无权访问此测验"
    )
```

### 前端修改
**文件**: `frontend/src/views/quiz/QuizList.vue`

1. 添加标签切换功能（仅学生端）：
   - "可用测验"标签：显示老师发布的测验
   - "测验历史"标签：显示已完成的测验记录

2. 添加 `fetchAvailableQuizzes()` 函数获取可用测验列表

3. 使用 Pinia 的 `useAuthStore` 判断用户角色

4. 优化筛选表单：
   - 可用测验：显示搜索框和诗词筛选
   - 测验历史：显示诗词筛选和时间范围

5. 添加"开始测验"和"查看成绩"按钮

## 功能特性

### 学生端
- ✅ 查看所有已发布的测验
- ✅ 按标题搜索测验
- ✅ 按诗词筛选测验
- ✅ 显示测验题目数量和时间限制
- ✅ 显示是否已完成及成绩
- ✅ 直接开始测验或查看成绩
- ✅ 查看测验历史记录

### 老师端
- ✅ 查看自己创建的测验
- ✅ 管理测验状态（草稿/已发布/已归档）
- ✅ 发布/取消发布测验

## 测试建议

1. **老师端测试**：
   - 创建测验
   - 发布测验
   - 验证测验状态变为"已发布"

2. **学生端测试**：
   - 登录学生账号
   - 访问"测验"页面
   - 验证能看到老师发布的测验
   - 点击"开始测验"进入答题
   - 完成测验后查看成绩
   - 切换到"测验历史"查看记录

3. **权限测试**：
   - 验证学生只能看到已发布的测验
   - 验证学生不能看到草稿状态的测验
   - 验证学生不能看到其他老师的未发布测验

## API 接口

### 获取测验列表
```
GET /api/v1/quizzes?view_mode=available&page=1&page_size=20
```

**参数**：
- `view_mode`: 查看模式（my/available）
- `page`: 页码
- `page_size`: 每页数量
- `poetry_id`: 诗词ID（可选）
- `search`: 搜索关键词（可选）
- `status_filter`: 状态筛选（可选）

**响应**：
```json
{
  "items": [
    {
      "id": "uuid",
      "title": "测验标题",
      "description": "测验描述",
      "status": "published",
      "question_count": 10,
      "time_limit": 30,
      "published_at": "2025-11-14T10:00:00",
      "is_completed": false,
      "quiz_record_id": null,
      "score": null
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "pages": 1
}
```

## 注意事项

1. 确保测验状态为 `published` 才能被学生看到
2. 学生可以多次参加同一个测验（如果需要限制，需要额外开发）
3. 已完成的测验会显示成绩和"查看成绩"按钮
4. 未完成的测验显示"开始测验"按钮

## 后续优化建议

1. 添加测验截止时间功能
2. 添加测验次数限制
3. 添加班级范围限制（只对特定班级发布）
4. 添加测验排行榜功能
5. 添加测验统计分析（老师端）


## 重要修复说明

### 权限问题修复
原代码中多个接口都限制了只有测验创建者才能访问，导致学生无法：
1. 查看测验详情（答题）
2. 提交测验答案
3. 查看测验结果

已修复的接口：
- `GET /api/v1/quizzes/{quiz_id}` - 学生可以访问已发布的测验
- `POST /api/v1/quizzes/{quiz_id}/submit` - 学生可以提交已发布的测验
- `GET /api/v1/quizzes/results/{quiz_record_id}` - 修改为使用 quiz_record_id
- `GET /api/v1/quizzes/results/{quiz_record_id}/encouragement` - 修改为使用 quiz_record_id

### API 路径变更
**重要**：以下接口路径已更改，前端需要相应更新：

旧路径：
```
GET /api/v1/quizzes/{quiz_id}/result
GET /api/v1/quizzes/{quiz_id}/encouragement
```

新路径：
```
GET /api/v1/quizzes/results/{quiz_record_id}
GET /api/v1/quizzes/results/{quiz_record_id}/encouragement
```

原因：测验结果应该通过 `quiz_record_id` 查询，而不是 `quiz_id`，因为同一个测验可能被多次完成。
