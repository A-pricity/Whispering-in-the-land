# 测验权限问题修复总结

## 问题描述
学生端无法查看老师发布的测验，点击"开始测验"时出现 404 错误。

## 根本原因
后端多个接口存在权限限制问题，只允许测验创建者访问：
```python
Quiz.user_id == current_user.id  # 这个条件导致学生无法访问
```

## 修复的接口

### 1. 获取测验详情 (`get_quiz_detail`)
**问题**：学生无法查看测验内容进行答题
**修复**：
- 移除创建者限制
- 添加状态检查：非创建者只能访问已发布的测验
- 学生答题时不显示答案和解析

```python
# 修复前
quiz = db.query(Quiz).filter(
    Quiz.id == quiz_id,
    Quiz.user_id == current_user.id  # ❌ 只有创建者能访问
).first()

# 修复后
quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
if quiz.user_id != current_user.id and quiz.status != 'published':
    raise HTTPException(status_code=403, detail="无权访问此测验")  # ✅ 学生可以访问已发布的测验
```

### 2. 提交测验 (`submit_quiz`)
**问题**：学生无法提交测验答案
**修复**：
- 移除创建者限制
- 添加状态检查：只能提交已发布的测验

```python
# 修复前
quiz = db.query(Quiz).filter(
    Quiz.id == quiz_id,
    Quiz.user_id == current_user.id  # ❌ 只有创建者能提交
).first()

# 修复后
quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
if quiz.user_id != current_user.id and quiz.status != 'published':
    raise HTTPException(status_code=403, detail="该测验未发布，无法提交")  # ✅ 学生可以提交已发布的测验
```

### 3. 获取测验结果 (`get_quiz_result`)
**问题**：API 路径设计不合理，使用 quiz_id 而不是 quiz_record_id
**修复**：
- 修改路径从 `/{quiz_id}/result` 到 `/results/{quiz_record_id}`
- 使用 quiz_record_id 查询，因为同一测验可能被多次完成

```python
# 修复前
@router.get("/{quiz_id}/result")
async def get_quiz_result(quiz_id: UUID, ...):
    quiz_record = db.query(QuizRecord).filter(
        QuizRecord.quiz_id == quiz_id,  # ❌ 如果多次完成，会有歧义
        QuizRecord.user_id == current_user.id
    ).first()

# 修复后
@router.get("/results/{quiz_record_id}")
async def get_quiz_result(quiz_record_id: UUID, ...):
    quiz_record = db.query(QuizRecord).filter(
        QuizRecord.id == quiz_record_id,  # ✅ 直接通过记录ID查询
        QuizRecord.user_id == current_user.id
    ).first()
```

### 4. 获取鼓励语 (`get_quiz_encouragement`)
**问题**：同上，API 路径设计不合理
**修复**：
- 修改路径从 `/{quiz_id}/encouragement` 到 `/results/{quiz_record_id}/encouragement`

### 5. 获取测验列表 (`get_user_quizzes`)
**问题**：学生无法看到可用的测验列表
**修复**：
- 添加 `view_mode` 参数
- `view_mode='available'`: 返回所有已发布的测验（学生端）
- `view_mode='my'`: 返回用户创建的测验（老师端）

## 前端修改

### 1. QuizList.vue
- 添加标签切换：可用测验 / 测验历史
- 添加 `fetchAvailableQuizzes()` 函数
- 使用 Pinia 的 `useAuthStore` 判断用户角色
- 优化筛选表单

### 2. QuizResult.vue
- 修改 API 路径：`/quizzes/${id}/result` → `/quizzes/results/${id}`

## API 路径变更对照表

| 功能 | 旧路径 | 新路径 | 说明 |
|------|--------|--------|------|
| 获取测验结果 | `GET /quizzes/{quiz_id}/result` | `GET /quizzes/results/{quiz_record_id}` | 使用记录ID |
| 获取鼓励语 | `GET /quizzes/{quiz_id}/encouragement` | `GET /quizzes/results/{quiz_record_id}/encouragement` | 使用记录ID |

## 权限矩阵

| 操作 | 老师（创建者） | 老师（非创建者） | 学生 |
|------|---------------|-----------------|------|
| 查看草稿测验 | ✅ | ❌ | ❌ |
| 查看已发布测验 | ✅ | ✅ | ✅ |
| 答题时看到答案 | ✅ | ❌ | ❌ |
| 提交测验 | ✅ | ✅ | ✅ |
| 查看自己的成绩 | ✅ | ✅ | ✅ |
| 编辑测验 | ✅ | ❌ | ❌ |
| 发布/取消发布 | ✅ | ❌ | ❌ |

## 测试验证

### 测试场景 1：学生查看可用测验
1. 老师创建并发布测验
2. 学生登录，访问"测验"页面
3. ✅ 应该能看到"可用测验"列表
4. ✅ 列表中显示老师发布的测验

### 测试场景 2：学生开始测验
1. 学生点击"开始测验"
2. ✅ 成功进入答题页面
3. ✅ 题目正常显示
4. ✅ 不显示答案和解析

### 测试场景 3：学生提交测验
1. 学生完成答题
2. 点击"提交测验"
3. ✅ 提交成功
4. ✅ 自动跳转到成绩页面

### 测试场景 4：学生查看成绩
1. 在成绩页面查看详细结果
2. ✅ 显示分数和正确率
3. ✅ 显示每道题的对错
4. ✅ 显示正确答案和解析

### 测试场景 5：权限控制
1. 学生尝试访问草稿状态的测验
2. ✅ 返回 403 错误
3. 学生尝试访问已归档的测验
4. ✅ 不在可用列表中显示

## 部署注意事项

1. **后端**：需要重启服务以加载新的路由
2. **前端**：需要重新构建以使用新的 API 路径
3. **数据库**：无需迁移，现有数据兼容
4. **缓存**：建议清除 API 缓存

## 回归测试清单

- [ ] 老师创建测验
- [ ] 老师发布测验
- [ ] 学生查看可用测验列表
- [ ] 学生开始测验（不显示答案）
- [ ] 学生提交测验
- [ ] 学生查看成绩（显示答案）
- [ ] 学生查看测验历史
- [ ] 筛选和搜索功能
- [ ] 权限控制（草稿不可见）
- [ ] 多次完成同一测验

## 相关文件

- `backend/routers/quizzes_router.py` - 后端路由修改
- `frontend/src/views/quiz/QuizList.vue` - 学生端测验列表
- `frontend/src/views/quiz/QuizResult.vue` - 测验结果页面
- `backend/QUIZ_STUDENT_VIEW_FIX.md` - 详细修复文档
- `QUIZ_FIX_TEST_GUIDE.md` - 测试指南

## 后续优化建议

1. 添加测验截止时间
2. 限制测验次数
3. 按班级发布测验
4. 测验排行榜
5. 老师查看学生答题统计
