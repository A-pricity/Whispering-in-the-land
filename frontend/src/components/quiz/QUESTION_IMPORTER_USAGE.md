# QuestionImporter 组件使用指南

## 概述

`QuestionImporter.vue` 是一个用于批量导入测验题目的 Vue 组件。它支持通过 Excel 或 CSV 文件批量导入题目，提供模板下载、文件验证、导入预览和错误修正等功能。

## 功能特性

### 1. 模板下载
- 提供标准的 Excel 导入模板
- 包含格式说明和示例题目
- 支持选择题、填空题、简答题三种题型

### 2. 文件上传
- 支持拖拽上传和点击上传
- 支持 .xlsx 和 .csv 格式
- 文件大小限制：最大 10MB
- 自动验证文件格式和大小

### 3. 导入预览
- 显示导入统计（成功/失败/总计）
- 成功题目列表（绿色标记）
- 失败题目列表（红色标记，显示错误信息）
- 支持展开/收起成功题目列表

### 4. 错误修正
- 点击失败题目可以在线编辑
- 表单验证确保数据完整性
- 修正后自动重新验证
- 验证通过后自动移至成功列表

## 使用方法

### 基本用法

```vue
<template>
  <QuestionImporter
    :poetry-id="selectedPoetryId"
    @questions-imported="handleQuestionsImported"
  />
</template>

<script setup>
import QuestionImporter from '@/components/quiz/QuestionImporter.vue'

const selectedPoetryId = ref('some-poetry-id')

function handleQuestionsImported(questions) {
  console.log('导入的题目:', questions)
  // 处理导入的题目
}
</script>
```

### 在测验创建流程中使用

```vue
<template>
  <el-tabs v-model="activeTab">
    <el-tab-pane label="从题库选择" name="bank">
      <QuestionSelector :poetries="selectedPoetries" />
    </el-tab-pane>
    
    <el-tab-pane label="AI生成" name="generate">
      <QuestionGenerator :poetries="selectedPoetries" />
    </el-tab-pane>
    
    <el-tab-pane label="批量导入" name="import">
      <QuestionImporter
        :poetry-id="selectedPoetries[0]?.id"
        @questions-imported="handleImportedQuestions"
      />
    </el-tab-pane>
  </el-tabs>
</template>

<script setup>
import QuestionImporter from '@/components/quiz/QuestionImporter.vue'
import { ref } from 'vue'

const activeTab = ref('bank')
const selectedPoetries = ref([])
const questions = ref([])

function handleImportedQuestions(importedQuestions) {
  // 将导入的题目添加到题目列表
  questions.value.push(...importedQuestions)
  
  // 切换到题目编辑视图
  activeTab.value = 'edit'
}
</script>
```

## Props

| 属性 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| poetryId | String | null | 关联的诗词ID（可选） |

## Events

| 事件名 | 参数 | 说明 |
|--------|------|------|
| questions-imported | questions: Array | 题目导入成功时触发，返回导入的题目数组 |
| update:questions | questions: Array | 题目导入成功时触发（v-model支持） |

## 导入模板格式

### Excel 模板结构

| 列名 | 必填 | 说明 | 示例 |
|------|------|------|------|
| 题型 | 是 | 选择题/填空题/简答题 | 选择题 |
| 题目内容 | 是 | 题目的完整描述 | 《静夜思》的作者是谁？ |
| 选项A | 选择题必填 | 第一个选项 | 李白 |
| 选项B | 选择题必填 | 第二个选项 | 杜甫 |
| 选项C | 选择题可选 | 第三个选项 | 白居易 |
| 选项D | 选择题可选 | 第四个选项 | 王维 |
| 正确答案 | 是 | 选择题填A/B/C/D，其他填答案文本 | A |
| 分值 | 是 | 数字，建议1-20 | 5 |
| 难度 | 否 | 简单/中等/困难 | 简单 |
| 解析 | 否 | 答案解析 | 李白是唐代著名诗人 |

### 验证规则

1. **必填字段**：题型、题目内容、正确答案、分值
2. **题型限制**：只能是"选择题"、"填空题"或"简答题"
3. **选择题规则**：
   - 必须提供至少2个选项（选项A和选项B）
   - 正确答案必须是A/B/C/D之一
   - 正确答案对应的选项不能为空
4. **分值规则**：必须是正整数，范围1-100
5. **难度规则**：只能是"简单"、"中等"或"困难"（可选字段）

## 导入流程

1. **下载模板**
   - 点击"下载导入模板"按钮
   - 获取标准格式的 Excel 模板

2. **填写题目**
   - 按照模板格式填写题目信息
   - 参考示例题目了解格式要求

3. **上传文件**
   - 拖拽文件到上传区域或点击上传
   - 系统自动验证文件格式和大小

4. **查看结果**
   - 查看导入统计信息
   - 检查成功和失败的题目

5. **修正错误**（如有）
   - 点击失败题目的"修正"按钮
   - 在弹出的对话框中编辑题目信息
   - 保存后自动重新验证

6. **确认导入**
   - 点击"确认导入"按钮
   - 题目添加到测验中

## 错误处理

### 常见错误及解决方法

1. **文件格式错误**
   - 错误：只支持 .xlsx 和 .csv 格式的文件
   - 解决：确保文件格式正确，使用提供的模板

2. **文件过大**
   - 错误：文件大小不能超过 10MB
   - 解决：减少题目数量或分批导入

3. **题型错误**
   - 错误：题型必须是：选择题、填空题或简答题
   - 解决：检查题型列的值，确保拼写正确

4. **选项不足**
   - 错误：选择题至少需要2个选项
   - 解决：为选择题填写至少选项A和选项B

5. **答案错误**
   - 错误：正确答案对应的选项不存在
   - 解决：确保正确答案（A/B/C/D）对应的选项已填写

6. **分值错误**
   - 错误：分值必须在1-100之间
   - 解决：检查分值列，确保是1-100之间的数字

## 样式定制

组件使用 scoped 样式，可以通过以下方式定制：

```vue
<style>
/* 修改上传区域样式 */
.question-importer .upload-area :deep(.el-upload-dragger) {
  border-color: #your-color;
}

/* 修改成功题目背景色 */
.question-importer .success-item {
  background: #your-color;
}

/* 修改失败题目背景色 */
.question-importer .failed-item {
  background: #your-color;
}
</style>
```

## 注意事项

1. 确保后端 API 接口已正确实现：
   - `GET /api/v1/quizzes/template` - 模板下载
   - `POST /api/v1/quizzes/import` - 题目导入

2. 文件上传使用 `multipart/form-data` 格式

3. 导入结果包含以下字段：
   ```javascript
   {
     success: number,      // 成功数量
     failed: number,       // 失败数量
     questions: Array,     // 成功的题目列表
     errors: Array         // 错误列表
   }
   ```

4. 错误对象格式：
   ```javascript
   {
     row: number,          // 行号
     field: string,        // 字段名
     message: string       // 错误信息
   }
   ```

## 最佳实践

1. **提供清晰的使用说明**
   - 在界面上显示导入步骤
   - 提供模板下载链接
   - 说明文件格式要求

2. **友好的错误提示**
   - 明确指出错误位置（行号、字段）
   - 提供具体的错误原因
   - 给出修正建议

3. **支持批量修正**
   - 允许用户在线编辑失败的题目
   - 修正后自动重新验证
   - 避免重新上传文件

4. **数据验证**
   - 前端和后端都进行数据验证
   - 提供实时的表单验证反馈
   - 确保数据完整性和正确性

## 相关组件

- `QuestionGenerator.vue` - AI 生成题目组件
- `QuestionSelector.vue` - 题库选择组件
- `QuizEditor.vue` - 题目编辑器组件
