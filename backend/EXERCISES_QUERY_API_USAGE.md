# 练习题查询接口使用指南

## 概述

练习题查询接口已增强，支持更灵活的查询和筛选功能。

## API 端点

```
GET /api/v1/exercises
```

## 查询参数

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|------|------|------|
| `poetry_ids` | string | 否 | 多个诗词ID，用逗号分隔 | `123e4567-e89b-12d3-a456-426614174000,123e4567-e89b-12d3-a456-426614174001` |
| `question_type` | string | 否 | 题型筛选：`choice`, `fill_blank`, `short_answer` | `choice` |
| `difficulty` | integer | 否 | 难度筛选（1-5） | `2` |
| `page` | integer | 否 | 页码（默认1） | `1` |
| `page_size` | integer | 否 | 每页数量（默认20，最大100） | `20` |

## 响应格式

```json
{
  "items": [
    {
      "id": "uuid",
      "poetry_id": "uuid",
      "poetry_title": "静夜思",
      "poetry_author": "李白",
      "question_type": "choice",
      "question_type_display": "选择题",
      "question_text": "《静夜思》的作者是谁？",
      "options": {
        "A": "李白",
        "B": "杜甫",
        "C": "白居易",
        "D": "王维"
      },
      "correct_answer": "A",
      "explanation": "李白是唐代著名诗人",
      "difficulty": 1,
      "user_id": "uuid",
      "created_at": "2024-01-01T00:00:00"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20
}
```

## 使用示例

### 1. 查询单首诗词的所有练习题

```bash
GET /api/v1/exercises?poetry_ids=123e4567-e89b-12d3-a456-426614174000
```

### 2. 查询多首诗词的练习题

```bash
GET /api/v1/exercises?poetry_ids=123e4567-e89b-12d3-a456-426614174000,123e4567-e89b-12d3-a456-426614174001
```

### 3. 按题型筛选

```bash
GET /api/v1/exercises?question_type=choice
```

### 4. 按难度筛选

```bash
GET /api/v1/exercises?difficulty=2
```

### 5. 组合筛选

```bash
GET /api/v1/exercises?poetry_ids=123e4567-e89b-12d3-a456-426614174000&question_type=choice&difficulty=1
```

### 6. 分页查询

```bash
GET /api/v1/exercises?page=2&page_size=10
```

### 7. 完整示例（组合所有参数）

```bash
GET /api/v1/exercises?poetry_ids=123e4567-e89b-12d3-a456-426614174000,123e4567-e89b-12d3-a456-426614174001&question_type=choice&difficulty=2&page=1&page_size=20
```

## 前端调用示例

### JavaScript/TypeScript

```javascript
// 使用 axios
async function getExercises(params) {
  const response = await axios.get('/api/v1/exercises', {
    params: {
      poetry_ids: params.poetryIds.join(','),
      question_type: params.questionType,
      difficulty: params.difficulty,
      page: params.page,
      page_size: params.pageSize
    },
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  return response.data;
}

// 调用示例
const result = await getExercises({
  poetryIds: ['123e4567-e89b-12d3-a456-426614174000', '123e4567-e89b-12d3-a456-426614174001'],
  questionType: 'choice',
  difficulty: 2,
  page: 1,
  pageSize: 20
});

console.log(`总共 ${result.total} 道题目`);
console.log(`当前第 ${result.page} 页`);
result.items.forEach(item => {
  console.log(`${item.poetry_title} - ${item.poetry_author}: ${item.question_text}`);
});
```

### Vue 3 Composition API

```vue
<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'

const exercises = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

const selectedPoetries = ref([])
const selectedQuestionType = ref('')
const selectedDifficulty = ref(null)

async function fetchExercises() {
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (selectedPoetries.value.length > 0) {
      params.poetry_ids = selectedPoetries.value.join(',')
    }
    
    if (selectedQuestionType.value) {
      params.question_type = selectedQuestionType.value
    }
    
    if (selectedDifficulty.value) {
      params.difficulty = selectedDifficulty.value
    }
    
    const response = await axios.get('/api/v1/exercises', { params })
    
    exercises.value = response.data.items
    total.value = response.data.total
  } catch (error) {
    console.error('获取练习题失败:', error)
  }
}

// 按诗词分组
const exercisesByPoetry = computed(() => {
  const grouped = {}
  exercises.value.forEach(ex => {
    const key = ex.poetry_id
    if (!grouped[key]) {
      grouped[key] = {
        poetry_id: ex.poetry_id,
        poetry_title: ex.poetry_title,
        poetry_author: ex.poetry_author,
        exercises: []
      }
    }
    grouped[key].exercises.push(ex)
  })
  return Object.values(grouped)
})
</script>

<template>
  <div>
    <!-- 筛选器 -->
    <div class="filters">
      <el-select v-model="selectedQuestionType" placeholder="选择题型">
        <el-option label="选择题" value="choice" />
        <el-option label="填空题" value="fill_blank" />
        <el-option label="简答题" value="short_answer" />
      </el-select>
      
      <el-select v-model="selectedDifficulty" placeholder="选择难度">
        <el-option label="简单" :value="1" />
        <el-option label="中等" :value="2" />
        <el-option label="困难" :value="3" />
      </el-select>
      
      <el-button @click="fetchExercises">查询</el-button>
    </div>
    
    <!-- 按诗词分组显示 -->
    <div v-for="group in exercisesByPoetry" :key="group.poetry_id">
      <h3>{{ group.poetry_title }} - {{ group.poetry_author }}</h3>
      <div v-for="exercise in group.exercises" :key="exercise.id">
        <p>{{ exercise.question_text }}</p>
      </div>
    </div>
    
    <!-- 分页 -->
    <el-pagination
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      :total="total"
      @current-change="fetchExercises"
      @size-change="fetchExercises"
    />
  </div>
</template>
```

## 性能优化

1. **批量查询诗词信息**：接口内部使用批量查询优化性能，避免N+1查询问题
2. **分页支持**：默认每页20条，最大100条，避免一次性加载过多数据
3. **索引优化**：数据库已在 `poetry_id`, `question_type`, `difficulty` 字段上建立索引

## 错误处理

### 400 Bad Request

- 无效的诗词ID格式
- 无效的题型
- 无效的难度值

```json
{
  "detail": "无效的诗词ID格式"
}
```

### 401 Unauthorized

- 未提供认证令牌
- 令牌已过期

### 404 Not Found

- 诗词不存在或无权访问

## 注意事项

1. 所有查询参数都是可选的，不提供参数时返回所有练习题
2. `poetry_ids` 参数支持多个ID，用逗号分隔，不要有空格
3. 分页从第1页开始，不是第0页
4. 返回的练习题按创建时间倒序排列（最新的在前）
5. 只能查询当前用户创建的练习题

## 相关需求

本接口实现了以下需求：

- **需求 2.1**: 支持按多个诗词ID查询
- **需求 2.2**: 支持题型筛选
- **需求 2.3**: 支持难度筛选
- **需求 2.4**: 返回诗词信息（标题、作者）
- **需求 2.5**: 支持分页
