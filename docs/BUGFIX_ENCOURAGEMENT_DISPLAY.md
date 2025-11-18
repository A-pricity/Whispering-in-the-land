# 鼓励内容显示修复

## 问题描述
测验完成后，后端生成了鼓励内容（文字、图片、音频），但前端没有显示。

## 问题原因
1. **字段名不匹配**：后端返回 `encouragement_text`，前端期望 `content`
2. **数据未返回**：测验结果API没有包含鼓励数据，前端需要单独调用鼓励API
3. **音频未播放**：前端缺少音频播放功能

## 修复方案

### 后端修复
1. **统一字段名**：将 `encouragement_text` 改为 `content`，与前端保持一致
2. **测验结果包含鼓励**：在 `get_quiz_result` API中自动包含鼓励数据
3. **添加音频字段**：返回 `audio_url` 字段

修改文件：`backend/routers/quizzes_router.py`

### 前端修复
1. **添加音频播放**：在鼓励区域添加音频播放按钮
2. **显示音频控件**：使用HTML5 audio元素
3. **播放控制**：添加播放/暂停功能

修改文件：`frontend/src/views/quiz/QuizResult.vue`

## 数据结构

### 后端返回格式
```json
{
  "quiz_record_id": "uuid",
  "score": 60.0,
  "total_questions": 10,
  "correct_count": 6,
  "completed_at": "2025-11-17T10:48:28",
  "results": [...],
  "encouragement": {
    "content": "不错的表现！继续努力...",
    "image_url": "http://...",
    "audio_url": "http://...",
    "generated_at": "2025-11-17T10:48:28"
  }
}
```

### 前端使用
```vue
<div v-if="encouragement" class="encouragement-section">
  <p>{{ encouragement.content }}</p>
  <img v-if="encouragement.image_url" :src="encouragement.image_url" />
  <audio v-if="encouragement.audio_url" :src="encouragement.audio_url" />
</div>
```

## 测试方法
1. 学生完成一个测验
2. 查看测验结果页面
3. 验证鼓励文字是否显示
4. 验证鼓励图片是否显示（如果有）
5. 验证音频播放按钮是否显示（如果有）
6. 点击播放按钮，验证音频是否播放

## 注意事项
- 鼓励内容是异步生成的，可能需要几秒钟
- 如果生成失败，不影响测验结果的显示
- 音频文件需要浏览器支持的格式（MP3、WAV等）
