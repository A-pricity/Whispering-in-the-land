# 轮询超时修复总结

## 问题描述
在多个功能模块中出现轮询任务状态超时错误：
```
AxiosError {message: 'timeout of 10000ms exceeded', name: 'AxiosError', code: 'ECONNABORTED'}
```

主要影响：
- 图片生成功能（`useImageGeneration.js:344`）
- 练习题生成功能（`ExerciseGenerate.vue`）

## 根本原因
1. API 请求超时时间设置过短（10秒）
2. 轮询间隔过短（3秒），增加服务器压力
3. 缺少对超时错误的容错处理
4. 连续错误没有限制，可能导致无限轮询
5. 缺少任务总超时时间限制

## 修复方案

### 1. 增加 API 超时时间
- 从 10 秒增加到 30 秒
- 避免在网络慢或服务器响应慢时频繁超时

### 2. 优化轮询间隔
- 从 3 秒增加到 5 秒
- 减少服务器压力，提高稳定性

### 3. 增加错误容错机制
- **超时错误**（ECONNABORTED）：继续轮询，不中断
- **网络错误**（ERR_NETWORK）：继续轮询，不中断
- **404 错误**：停止轮询并提示任务不存在
- **其他错误**：继续轮询

### 4. 添加连续错误限制
- 最多允许 5 次连续错误
- 超过限制后停止轮询并提示用户检查网络
- 成功请求后重置错误计数

### 5. 延长任务总超时时间
- 从 10 分钟增加到 15 分钟
- 适应更长的 AI 生成时间
- 超时后停止轮询并提示用户

## 修改文件

### 1. frontend/src/composables/useImageGeneration.js
- ✅ 增加 API 超时到 30 秒
- ✅ 轮询间隔改为 5 秒
- ✅ 添加连续错误计数和限制
- ✅ 任务总超时时间 15 分钟
- ✅ 完善错误处理逻辑

### 2. frontend/src/views/ai/ExerciseGenerate.vue
- ✅ 增加 API 超时到 30 秒
- ✅ 轮询间隔改为 5 秒
- ✅ 添加连续错误计数和限制
- ✅ 任务总超时时间 15 分钟
- ✅ 完善错误处理逻辑

## 关键改进点

### 错误容错逻辑
```javascript
// 超时错误 - 继续轮询
if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
  console.warn(`Task polling timeout, will retry...`)
  return false // 继续轮询
}

// 网络错误 - 继续轮询
if (error.code === 'ERR_NETWORK' || !error.response) {
  console.warn(`Task network error, will retry...`)
  return false // 继续轮询
}

// 404错误 - 停止轮询
if (error.response?.status === 404) {
  console.error(`Task not found, stopping polling`)
  // 停止轮询并提示
  return true
}
```

### 连续错误限制
```javascript
let consecutiveErrors = 0
const maxConsecutiveErrors = 5

// 成功后重置
consecutiveErrors = 0

// 失败时累加
consecutiveErrors++

// 超过限制停止轮询
if (consecutiveErrors >= maxConsecutiveErrors) {
  // 停止轮询并提示
}
```

### 任务总超时
```javascript
const maxPollDuration = 15 * 60 * 1000 // 15分钟
const pollStartTime = Date.now()

// 每次轮询检查
const elapsed = Date.now() - pollStartTime
if (elapsed > maxPollDuration) {
  // 停止轮询并提示超时
}
```

## 测试建议
1. ✅ 在网络较慢的环境下测试图片生成
2. ✅ 在网络较慢的环境下测试练习题生成
3. ✅ 模拟服务器响应慢的情况
4. ✅ 验证连续错误后的停止机制
5. ✅ 确认超时后的用户提示正常显示
6. ✅ 测试网络中断后恢复的情况

## 其他检查项
- ✅ 全局 API 超时设置（120秒）- 已确认合理
- ✅ WebSocket 心跳机制（30秒）- 已确认正常
- ✅ 其他轮询场景 - 已确认无问题（计时器、进度条等非API轮询）
