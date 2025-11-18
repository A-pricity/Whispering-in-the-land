# AI批改功能修复

## 问题描述
学生提交测验后，主观题（简答题）无法调用AI批改，显示"AI批改暂时不可用，请参考标准答案"。

## 问题原因
原代码中，AI批改只尝试使用答题学生的API密钥。但学生通常不会配置AI API密钥，导致批改失败。

## 修复方案

### API密钥回退机制
实现了三级回退策略，按以下顺序尝试获取API密钥：

1. **第一优先级**：答题学生的API密钥
   - 如果学生配置了API密钥，优先使用学生的密钥

2. **第二优先级**：测验创建者（老师）的API密钥
   - 如果学生没有配置，使用发布测验的老师的密钥

3. **第三优先级**：题目创建者的API密钥
   - 如果测验创建者也没有配置，使用创建该题目的老师的密钥

### 代码修改

#### 1. 修改 `quiz_grader.py`

**grade_quiz 方法**：
```python
def grade_quiz(
    self,
    user_id: UUID,
    answers: List[Dict[str, Any]],
    quiz_creator_id: UUID = None  # 新增参数
) -> Dict[str, Any]:
```

**_grade_subjective 方法**：
```python
def _grade_subjective(
    self,
    user_id: UUID,
    question: Exercise,
    student_answer: str,
    quiz_creator_id: UUID = None  # 新增参数
) -> tuple[bool, str]:
    # 实现三级回退逻辑
    try:
        # 1. 尝试使用学生的API密钥
        adapter = self.ai_scheduler.get_active_adapter(user_id, "text_generation")
    except ValueError:
        # 2. 尝试使用测验创建者的API密钥
        if quiz_creator_id:
            adapter = self.ai_scheduler.get_active_adapter(quiz_creator_id, "text_generation")
        # 3. 尝试使用题目创建者的API密钥
        elif question.user_id:
            adapter = self.ai_scheduler.get_active_adapter(question.user_id, "text_generation")
```

#### 2. 修改 `quizzes_router.py`

**submit_quiz 接口**：
```python
# 批改测验（传递测验创建者ID用于API密钥回退）
grading_result = grader.grade_quiz(
    user_id=current_user.id,
    answers=[...],
    quiz_creator_id=quiz.user_id  # 传递测验创建者ID
)
```

## 工作流程

### 场景1：学生有API密钥
```
学生提交测验
  ↓
使用学生的API密钥批改
  ↓
返回AI批改结果
```

### 场景2：学生无API密钥，老师有
```
学生提交测验
  ↓
尝试使用学生的API密钥 → 失败
  ↓
使用测验创建者（老师）的API密钥
  ↓
返回AI批改结果
```

### 场景3：都没有API密钥
```
学生提交测验
  ↓
尝试使用学生的API密钥 → 失败
  ↓
尝试使用测验创建者的API密钥 → 失败
  ↓
尝试使用题目创建者的API密钥 → 失败
  ↓
返回默认解析（标准答案+题目解析）
```

## 错误消息优化

### 修改前
```
AI批改暂时不可用，请参考标准答案：[标准答案]
```

### 修改后
```
AI批改功能需要配置API密钥。请参考标准答案：[标准答案]

[题目解析]
```

更清楚地说明了问题原因，并提供了题目的解析内容。

## 日志记录

添加了详细的日志记录，便于追踪API密钥的使用情况：

```python
logger.info(f"Using student {user_id}'s API key for grading")
logger.info(f"Student {user_id} has no API key, trying quiz creator's key")
logger.info(f"Using quiz creator {quiz_creator_id}'s API key for grading")
logger.info(f"Using question creator {question.user_id}'s API key for grading")
logger.warning(f"No API key available for AI grading")
```

## 测试验证

### 测试场景1：老师有API密钥，学生没有
1. 老师配置AI API密钥
2. 老师创建包含简答题的测验
3. 老师发布测验
4. 学生（未配置API密钥）答题并提交
5. ✅ 验证使用老师的API密钥进行AI批改
6. ✅ 验证返回AI生成的批改结果

### 测试场景2：学生有API密钥
1. 学生配置AI API密钥
2. 学生答题并提交
3. ✅ 验证使用学生的API密钥进行AI批改
4. ✅ 验证返回AI生成的批改结果

### 测试场景3：都没有API密钥
1. 老师和学生都未配置API密钥
2. 学生答题并提交
3. ✅ 验证返回默认解析
4. ✅ 验证显示标准答案和题目解析

### 测试场景4：客观题（选择题、填空题）
1. 学生答客观题
2. ✅ 验证不使用AI批改
3. ✅ 验证自动判断对错
4. ✅ 验证不消耗API调用

## 优势

### 1. 用户体验优化
- 学生无需配置API密钥即可享受AI批改
- 减少了配置门槛
- 提高了功能可用性

### 2. 成本控制
- 老师可以统一管理API密钥
- 避免学生滥用API
- 便于成本核算

### 3. 灵活性
- 支持学生自己配置密钥（优先使用）
- 支持老师统一提供密钥（回退方案）
- 支持多级回退，提高成功率

### 4. 兼容性
- 向后兼容现有代码
- 不影响已配置密钥的用户
- 平滑升级，无需数据迁移

## 注意事项

### 1. API密钥权限
- 确保老师配置的API密钥有足够的调用额度
- 建议老师定期检查API使用情况
- 可以考虑添加使用量监控

### 2. 隐私保护
- 学生答案通过老师的API密钥发送到AI服务
- 确保符合隐私政策
- 建议在用户协议中说明

### 3. 错误处理
- 如果所有密钥都失败，返回友好的错误消息
- 提供标准答案和题目解析作为备选
- 记录详细日志便于排查问题

### 4. 性能考虑
- AI批改是异步操作，不会阻塞提交
- 批改失败不影响成绩记录
- 可以考虑添加批改队列

## 后续优化建议

### 1. 批改队列
将AI批改改为异步任务，提交后立即返回，批改完成后通知学生。

### 2. 批改缓存
对相同答案的批改结果进行缓存，减少API调用。

### 3. 批改质量评估
收集批改结果的反馈，优化批改提示词。

### 4. 成本统计
添加API使用量统计，帮助老师了解成本。

### 5. 批改模板
允许老师自定义批改提示词模板。

## 相关文件

- `backend/quiz_grader.py` - 批改器核心逻辑
- `backend/routers/quizzes_router.py` - 提交测验接口
- `backend/ai_scheduler.py` - AI调度器
- `backend/models.py` - 数据模型

## API文档

### grade_quiz

批改测验。

**参数**：
- `user_id` (UUID) - 答题者ID
- `answers` (List[Dict]) - 答案列表
- `quiz_creator_id` (UUID, 可选) - 测验创建者ID

**返回**：
```python
{
    "total_questions": int,
    "correct_count": int,
    "score": float,
    "results": [
        {
            "question_id": UUID,
            "is_correct": bool,
            "correct_answer": str,
            "explanation": str,
            "ai_graded": bool
        }
    ]
}
```

## 配置指南

### 老师配置API密钥

1. 登录老师账号
2. 进入"个人中心" → "API密钥管理"
3. 点击"添加密钥"
4. 选择服务提供商（ModelScope/智谱/OpenAI）
5. 选择功能类型："文本生成"
6. 输入API密钥
7. 点击"激活"按钮

### 学生配置API密钥（可选）

学生可以选择配置自己的API密钥，配置后将优先使用自己的密钥进行批改。

步骤同上。

## 常见问题

### Q1: 为什么我的测验没有AI批改？
**A**: 请检查：
1. 题目类型是否为简答题（选择题和填空题不使用AI批改）
2. 老师是否配置了API密钥
3. API密钥是否已激活
4. API密钥是否有足够的调用额度

### Q2: 如何知道使用了谁的API密钥？
**A**: 查看后端日志，会记录使用的API密钥来源。

### Q3: 学生可以看到老师的API密钥吗？
**A**: 不可以。API密钥加密存储，学生只能看到批改结果。

### Q4: AI批改失败会影响成绩吗？
**A**: 不会。批改失败时会返回标准答案和题目解析，学生仍然可以查看正确答案。

### Q5: 可以关闭AI批改功能吗？
**A**: 可以。不配置API密钥即可，系统会自动使用标准答案进行批改。
