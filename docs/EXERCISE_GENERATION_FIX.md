# 练习题生成问题修复总结

## 问题描述

1. **前端页面不更新**：生成练习题后端成功后，前端还是显示最开始的页面
2. **题目格式错误**：生成的题目文本混乱，例如 `《江南《江南》一诗的作者属于哪个朝代？.唐.宋.汉.明》`
3. **选项显示问题**：选择题的 ABCD 选项没有正确显示

## 根本原因

### 1. WebSocket 消息监听问题

前端只监听了 `task_update` 类型的消息，但后端发送的是 `task_progress`、`task_completed`、`task_failed` 等不同类型的消息。

### 2. 题目格式问题

- AI 生成的题目文本中包含了选项内容
- 题目文本中有重复的诗词标题
- 选项内容格式不规范

### 3. 前端显示逻辑问题

前端将 `options` 对象当作数组来遍历，导致显示错误。

## 修复方案

### 1. 修复 WebSocket 监听（frontend/src/views/ai/ExerciseGenerate.vue）

**修改前：**
```javascript
wsClient.on('task_update', handleTaskUpdate)
```

**修改后：**
```javascript
// 监听所有类型的任务更新消息
wsClient.on('task_progress', handleTaskUpdate)
wsClient.on('task_completed', handleTaskUpdate)
wsClient.on('task_failed', handleTaskUpdate)
wsClient.on('task_started', handleTaskUpdate)
wsClient.on('task_update', handleTaskUpdate)
```

### 2. 优化任务更新处理

添加了更详细的日志和状态判断：

```javascript
if (data.status === 'completed' || data.status === TASK_STATUS.COMPLETED) {
  console.log('任务完成，准备跳转')
  generating.value = false
  progress.value = 100
  generatedCount.value = data.result?.total_generated || data.result?.count || data.total_generated || 0
  ElMessage.success(`练习题生成成功！共生成 ${generatedCount.value} 道题目`)
  
  setTimeout(() => {
    router.push({
      name: 'ExerciseList',
      query: { poetry_id: form.value.poetry_id }
    })
  }, 2000)
}
```

### 3. 修复选项显示（frontend/src/views/ai/ExerciseList.vue）

**修改前：**
```vue
<div
  v-for="(option, optIndex) in exercise.options"
  :key="optIndex"
  class="option-item"
>
  <span class="option-label">{{ String.fromCharCode(65 + optIndex) }}.</span>
  <span>{{ option }}</span>
</div>
```

**修改后：**
```vue
<div
  v-for="(value, key) in exercise.options"
  :key="key"
  class="option-item"
  :class="{ correct: key === exercise.correct_answer }"
>
  <span class="option-label">{{ key }}.</span>
  <span>{{ value }}</span>
</div>
```

### 4. 优化 AI Prompt（backend/exercise_tasks.py）

改进了选择题生成的 Prompt，明确要求：

```python
**重要格式要求：**
1. question_text 只包含题目问题本身，不要包含选项内容
2. 选项内容单独放在 options 对象中
3. 每个选项只包含选项内容，不要包含 A/B/C/D 标记

**输出格式示例：**
{
  "questions": [
    {
      "question_text": "《江南》一诗的作者属于哪个朝代？",
      "options": {
        "A": "唐",
        "B": "宋",
        "C": "汉",
        "D": "明"
      },
      "correct_answer": "C",
      "explanation": "《江南》是汉乐府民歌，创作于汉代。",
      "difficulty": 1
    }
  ]
}
```

### 5. 创建数据修复脚本（backend/fix_exercise_format.py）

创建了一个脚本来修复数据库中已有的格式错误的题目：

```bash
cd backend
python fix_exercise_format.py
```

脚本功能：
- 移除题目中重复的诗词标题
- 移除题目文本中混入的选项内容
- 清理选项值中的多余标记
- 统一选项键为大写字母

## 测试步骤

### 1. 测试 WebSocket 连接

1. 打开浏览器开发者工具（F12）
2. 进入练习题生成页面
3. 点击"开始生成"
4. 查看 Console 标签页，应该看到：
   ```
   连接WebSocket...
   用户ID: xxx
   Token: 已设置
   WebSocket连接状态: true
   WebSocket监听器已设置
   ```

### 2. 测试题目生成

1. 选择一首诗词
2. 选择题型和数量
3. 点击"开始生成"
4. 观察进度条更新
5. 生成完成后应该：
   - 显示成功消息
   - 2秒后自动跳转到练习题列表
   - 列表中显示新生成的题目

### 3. 验证题目格式

在练习题列表中检查：
- ✅ 题目文本只包含问题，不包含选项
- ✅ 选项以 A/B/C/D 标记清晰显示
- ✅ 每个选项内容独立显示
- ✅ 正确答案标记清晰

### 4. 修复已有数据

如果数据库中已有格式错误的题目：

```bash
cd backend
python fix_exercise_format.py
```

查看输出，确认修复的题目数量。

## 相关文件

### 前端文件
- `frontend/src/views/ai/ExerciseGenerate.vue` - 练习题生成页面
- `frontend/src/views/ai/ExerciseList.vue` - 练习题列表页面
- `frontend/src/utils/websocket.js` - WebSocket 客户端
- `frontend/src/utils/constants.js` - 常量定义

### 后端文件
- `backend/exercise_tasks.py` - 练习题生成任务
- `backend/models.py` - Exercise 模型定义
- `backend/schemas.py` - ExerciseResponse Schema
- `backend/fix_exercise_format.py` - 数据修复脚本

## 预防措施

### 1. 前端验证

在显示题目前添加格式验证：

```javascript
function validateExercise(exercise) {
  if (exercise.question_type === 'choice') {
    // 验证 options 是对象且包含 A/B/C/D
    if (!exercise.options || typeof exercise.options !== 'object') {
      console.warn('Invalid options format:', exercise.options)
      return false
    }
    
    const requiredKeys = ['A', 'B', 'C', 'D']
    if (!requiredKeys.every(key => key in exercise.options)) {
      console.warn('Missing required option keys:', exercise.options)
      return false
    }
  }
  
  return true
}
```

### 2. 后端验证

在保存题目前添加格式验证（已在 `parse_exercise_response` 中实现）：

```python
# 验证选项包含A/B/C/D
required_options = ['A', 'B', 'C', 'D']
if not all(opt in q['options'] for opt in required_options):
    logger.warning(f"Choice question {idx} missing required options, skipping")
    continue
```

### 3. AI Prompt 优化

持续优化 Prompt，确保 AI 理解格式要求：
- 使用明确的示例
- 强调格式要求
- 添加注意事项

## 后续改进建议

1. **添加题目预览功能**：在生成完成后显示题目预览，让用户确认格式正确
2. **实现题目编辑功能**：允许用户手动修正格式错误的题目
3. **添加格式检查工具**：在管理后台添加批量检查和修复工具
4. **优化 AI 模型选择**：测试不同 AI 模型的生成质量，选择格式最稳定的模型
5. **添加单元测试**：为题目解析和验证逻辑添加单元测试

## 常见问题

### Q1: 生成后页面没有跳转？

**A:** 检查浏览器控制台：
- 是否收到 WebSocket 消息？
- 任务状态是否为 'completed'？
- 是否有 JavaScript 错误？

### Q2: 题目格式还是有问题？

**A:** 运行修复脚本：
```bash
cd backend
python fix_exercise_format.py
```

### Q3: WebSocket 连接失败？

**A:** 检查：
- 后端服务是否正常运行？
- Redis 服务是否正常运行？
- Token 是否有效？
- 网络连接是否正常？

### Q4: AI 生成的题目质量不好？

**A:** 可以：
- 调整 Prompt 模板
- 更换 AI 服务提供商
- 增加自定义要求
- 手动编辑生成的题目

## 总结

通过以上修复：
1. ✅ 解决了 WebSocket 消息监听问题，页面能正确更新
2. ✅ 修复了题目格式显示问题，选项正确显示
3. ✅ 优化了 AI Prompt，提高生成质量
4. ✅ 提供了数据修复工具，可以修复已有数据
5. ✅ 添加了详细的日志，便于调试

系统现在能够正确生成和显示练习题了！
