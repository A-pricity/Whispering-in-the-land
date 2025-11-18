# 批量生成题目进度显示修复

## 问题描述
后端AI生成任务已经完成（progress: 100, status: 'completed'），但前端显示进度仍然是0%，显示"正在生成题目..."。

## 根本原因
1. **WebSocket消息类型不匹配**：后端发送的是 `'type': 'task_update'`，但前端监听的是 `'task_completed'` 和 `'task_progress'`
2. **缺少题目数据**：后端完成消息中没有返回 `exercises` 数组，导致前端无法显示生成的题目

## 修复内容

### 1. 后端修复 (backend/exercise_tasks.py)

#### 修改1：统一WebSocket消息类型
- 将所有进度更新消息的 `type` 从 `'task_update'` 改为 `'task_progress'`
- 将完成消息的 `type` 从 `'task_update'` 改为 `'task_completed'`
- 将失败消息的 `type` 从 `'task_update'` 改为 `'task_failed'`

#### 修改2：返回生成的题目数据
在批量生成任务中：
- 添加 `all_exercises` 列表存储所有生成的题目
- 在保存题目到数据库时，同时添加到 `all_exercises` 列表
- 在完成消息中返回 `exercises` 数组，包含所有生成的题目详情

### 2. 前端增强 (frontend/src/components/quiz/QuestionGenerator.vue)

#### 修改1：增强任务ID匹配
- 同时检查 `data.task_id` 和 `data.ai_task_id`，提高匹配成功率
- 添加调试日志，帮助诊断问题

#### 修改2：改进进度更新
- 支持 `completed_count` 和 `poetry_count` 字段
- 更新 `totalCount` 以反映实际的诗词数量

## 测试步骤

1. 启动后端服务和Celery worker
2. 登录前端，进入测验管理
3. 选择一首或多首诗词
4. 点击"AI生成题目"
5. 观察进度条和状态消息
6. 确认任务完成后能看到生成的题目列表

## 预期结果

1. 进度条从0%逐步增加到100%
2. 状态消息实时更新（"正在为《xxx》生成题目..."）
3. 任务完成后，进度条显示100%，状态变为"生成完成"
4. 显示生成的题目列表，可以预览、编辑、删除
5. 控制台输出调试日志，显示接收到的WebSocket消息

## 调试信息

如果问题仍然存在，请检查浏览器控制台的日志：
- `Received task_progress:` - 进度更新消息
- `Received task_completed:` - 完成消息
- `Current taskId:` - 当前保存的任务ID
- `Task ID mismatch:` - 任务ID不匹配警告

## 相关文件

- `backend/exercise_tasks.py` - Celery任务实现
- `frontend/src/components/quiz/QuestionGenerator.vue` - 题目生成器组件
- `frontend/src/utils/websocket.js` - WebSocket客户端
