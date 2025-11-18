# 测验功能增强设计文档

## 概述

本设计文档描述了测验功能增强的技术实现方案，包括测验类型选择、多种题目来源（题库选择、AI生成、批量导入）、题目管理和测验发布等功能的详细设计。

## 架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                      前端应用层                              │
├─────────────────────────────────────────────────────────────┤
│  QuizCreate.vue (重构)  │  QuizEditor.vue (新建)            │
│  (测验创建向导)          │  (题目编辑器)                     │
│                         │                                    │
│  QuestionSelector.vue   │  QuestionImporter.vue             │
│  (题库选择器)           │  (批量导入)                        │
├─────────────────────────────────────────────────────────────┤
│              组件层                                          │
├─────────────────────────────────────────────────────────────┤
│  PoetrySelector.vue     │  QuestionList.vue                 │
│  (诗词选择器)           │  (题目列表)                        │
│                         │                                    │
│  QuestionPreview.vue    │  TemplateDownloader.vue           │
│  (题目预览)             │  (模板下载)                        │
├─────────────────────────────────────────────────────────────┤
│              API 层                                          │
├─────────────────────────────────────────────────────────────┤
│  /api/quizzes (POST, PUT)                                   │
│  /api/exercises (GET - 按诗词查询)                          │
│  /api/exercises/generate (POST - AI生成)                    │
│  /api/quizzes/import (POST - 批量导入)                      │
│  /api/quizzes/template (GET - 下载模板)                     │
├─────────────────────────────────────────────────────────────┤
│              后端服务层                                       │
├─────────────────────────────────────────────────────────────┤
│  quizzes_router.py (扩展)                                   │
│  exercises_router.py (扩展)                                 │
│  quiz_import_service.py (新建)                              │
├─────────────────────────────────────────────────────────────┤
│              数据层                                          │
├─────────────────────────────────────────────────────────────┤
│  Quiz Model (扩展)                                          │
│  Question Model (已存在)                                     │
│  QuizPoetry Model (新建 - 多对多关系)                       │
│  PostgreSQL 数据库                                           │
└─────────────────────────────────────────────────────────────┘
```

## 数据模型

### Quiz Model (扩展)

```python
class Quiz(Base):
    __tablename__ = "quizzes"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    # 新增字段
    quiz_type = Column(String(20), nullable=False, default="single")  # single, comprehensive
    time_limit = Column(Integer)  # 时长（分钟）
    total_score = Column(Integer, default=100)  # 总分
    pass_score = Column(Integer)  # 及格分
    
    # 原有字段
    class_id = Column(Integer, ForeignKey("classes.id"))
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration = Column(Integer)
    is_published = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="quizzes")
    class_ = relationship("Class", back_populates="quizzes")
    questions = relationship("Question", back_populates="quiz", cascade="all, delete-orphan")
    poetries = relationship("Poetry", secondary="quiz_poetry", back_populates="quizzes")
    results = relationship("QuizResult", back_populates="quiz", cascade="all, delete-orphan")
```

### QuizPoetry Model (新建)

```python
class QuizPoetry(Base):
    __tablename__ = "quiz_poetry"
    
    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 索引
    __table_args__ = (
        Index('idx_quiz_poetry_quiz', 'quiz_id'),
        Index('idx_quiz_poetry_poetry', 'poetry_id'),
        UniqueConstraint('quiz_id', 'poetry_id', name='uq_quiz_poetry')
    )
```

### Question Model (扩展)

```python
class Question(Base):
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    
    # 新增字段
    poetry_id = Column(UUID(as_uuid=True), ForeignKey("poetry.id"))  # 关联诗词
    source_exercise_id = Column(Integer, ForeignKey("exercises.id"))  # 来源练习题ID
    order = Column(Integer, default=0)  # 题目顺序
    
    # 原有字段
    question_type = Column(String(20), nullable=False)  # choice, fill_blank, short_answer
    content = Column(Text, nullable=False)
    options = Column(JSON)  # 选择题选项
    correct_answer = Column(Text, nullable=False)
    score = Column(Integer, default=10)
    difficulty = Column(String(20))  # easy, medium, hard
    explanation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    quiz = relationship("Quiz", back_populates="questions")
    poetry = relationship("Poetry")
    source_exercise = relationship("Exercise")
```

## 组件和接口

### 1. 前端页面组件

#### 1.1 QuizCreate.vue (重构)

**功能：** 测验创建向导，分步骤引导教师创建测验

**步骤流程：**
1. **步骤1：选择测验类型**
   - 单首诗词测验
   - 综合测验

2. **步骤2：选择诗词**
   - 单首：诗词选择器（搜索、筛选）
   - 综合：年级筛选 + 多选诗词列表

3. **步骤3：选择题目来源**
   - 从题库选择
   - AI生成
   - 批量导入

4. **步骤4：配置题目**
   - 根据选择的来源显示不同界面

5. **步骤5：编辑和预览**
   - 题目列表编辑
   - 测验预览

6. **步骤6：发布设置**
   - 基本信息（标题、描述、时长）
   - 发布选项（班级、时间）

**状态管理：**
```javascript
{
  currentStep: 1,
  quizType: 'single',  // single, comprehensive
  selectedPoetries: [],
  questionSource: '',  // bank, generate, import
  questions: [],
  quizConfig: {
    title: '',
    description: '',
    timeLimit: 60,
    totalScore: 100,
    passScore: 60,
    classId: null,
    startTime: null,
    endTime: null
  }
}
```

#### 1.2 QuestionSelector.vue (新建)

**功能：** 从练习题库选择题目

**主要功能：**
- 按诗词分组显示练习题
- 题型筛选（选择题、填空题、简答题）
- 难度筛选（简单、中等、困难）
- 多选题目
- 题目预览
- 分值调整

**Props：**
```javascript
{
  poetries: Array,  // 选中的诗词列表
  selectedQuestions: Array  // 已选题目
}
```

**Events：**
```javascript
{
  'update:selectedQuestions': (questions) => {},
  'questionsChanged': (questions) => {}
}
```

#### 1.3 QuestionGenerator.vue (新建)

**功能：** AI生成题目配置界面

**主要功能：**
- 题型数量配置
- 难度选择
- 自定义要求输入
- 生成进度显示
- 生成结果预览和编辑

**配置项：**
```javascript
{
  choiceCount: 5,
  fillBlankCount: 3,
  shortAnswerCount: 2,
  difficulty: 'medium',
  customRequirements: ''
}
```

#### 1.4 QuestionImporter.vue (新建)

**功能：** 批量导入题目

**主要功能：**
- 模板下载
- 文件上传（Excel/CSV）
- 导入预览
- 错误提示和修正
- 导入确认

**导入流程：**
1. 下载模板
2. 上传文件
3. 解析和验证
4. 显示预览（成功/失败）
5. 修正错误
6. 确认导入

#### 1.5 QuizEditor.vue (新建)

**功能：** 题目编辑器

**主要功能：**
- 题目列表显示
- 拖拽排序
- 在线编辑题目
- 删除题目
- 添加新题目
- 分值调整
- 总分计算

**题目编辑表单：**
```javascript
{
  questionType: 'choice',
  content: '',
  options: ['', '', '', ''],
  correctAnswer: '',
  score: 10,
  difficulty: 'medium',
  explanation: ''
}
```

### 2. 后端 API 接口

#### 2.1 测验相关接口

**创建测验（扩展）**
```
POST /api/v1/quizzes
Body: {
  quiz_type: "single" | "comprehensive",
  poetry_ids: [uuid],
  title: string,
  description: string,
  time_limit: number,
  total_score: number,
  pass_score: number,
  questions: [
    {
      question_type: string,
      content: string,
      options: object,
      correct_answer: string,
      score: number,
      difficulty: string,
      explanation: string,
      poetry_id: uuid,
      source_exercise_id: number
    }
  ]
}
Response: { id, ... }
```

**获取测验详情（扩展）**
```
GET /api/v1/quizzes/{quiz_id}
Response: {
  id,
  quiz_type,
  poetries: [...],
  questions: [...],
  ...
}
```

#### 2.2 练习题查询接口

**按诗词查询练习题**
```
GET /api/v1/exercises?poetry_ids={uuid1,uuid2}&question_type={type}&difficulty={level}
Response: {
  items: [
    {
      id,
      poetry_id,
      poetry_title,
      question_type,
      content,
      options,
      correct_answer,
      score,
      difficulty,
      created_at
    }
  ],
  total
}
```

#### 2.3 AI 生成接口

**生成题目**
```
POST /api/v1/exercises/generate-batch
Body: {
  poetry_ids: [uuid],
  question_config: {
    choice_count: number,
    fill_blank_count: number,
    short_answer_count: number,
    difficulty: string,
    custom_requirements: string
  }
}
Response: {
  task_id: string
}
```

#### 2.4 批量导入接口

**下载模板**
```
GET /api/v1/quizzes/template
Response: Excel file download
```

**导入题目**
```
POST /api/v1/quizzes/import
Body: FormData {
  file: File,
  poetry_id: uuid (optional)
}
Response: {
  success: number,
  failed: number,
  errors: [
    {
      row: number,
      field: string,
      message: string
    }
  ],
  questions: [...]
}
```

## 核心功能实现

### 1. 测验类型选择

**前端实现：**
```vue
<template>
  <el-radio-group v-model="quizType" size="large">
    <el-radio-button value="single">
      <el-icon><Document /></el-icon>
      单首诗词测验
    </el-radio-button>
    <el-radio-button value="comprehensive">
      <el-icon><Collection /></el-icon>
      综合测验
    </el-radio-button>
  </el-radio-group>
</template>
```

### 2. 诗词选择器

**单首诗词选择：**
```vue
<el-select
  v-model="selectedPoetry"
  filterable
  remote
  :remote-method="searchPoetry"
  placeholder="搜索诗词"
>
  <el-option
    v-for="poetry in poetryList"
    :key="poetry.id"
    :label="`${poetry.title} - ${poetry.author}`"
    :value="poetry.id"
  />
</el-select>
```

**综合测验诗词选择：**
```vue
<div class="comprehensive-selector">
  <el-select v-model="gradeFilter" placeholder="选择年级">
    <el-option
      v-for="(label, value) in GRADE_LEVEL_LABELS"
      :key="value"
      :label="label"
      :value="value"
    />
  </el-select>
  
  <el-checkbox-group v-model="selectedPoetries">
    <el-checkbox
      v-for="poetry in filteredPoetries"
      :key="poetry.id"
      :label="poetry.id"
    >
      {{ poetry.title }} - {{ poetry.author }}
    </el-checkbox>
  </el-checkbox-group>
</div>
```

### 3. 从题库选择题目

**实现逻辑：**
```javascript
async function fetchExercises() {
  const poetryIds = selectedPoetries.map(p => p.id).join(',')
  const response = await api.get('/exercises', {
    params: {
      poetry_ids: poetryIds,
      question_type: filters.questionType,
      difficulty: filters.difficulty
    }
  })
  
  // 按诗词分组
  const grouped = groupBy(response.data.items, 'poetry_id')
  exercisesByPoetry.value = grouped
}

function toggleQuestion(exercise) {
  const index = selectedQuestions.value.findIndex(q => q.id === exercise.id)
  if (index > -1) {
    selectedQuestions.value.splice(index, 1)
  } else {
    selectedQuestions.value.push({
      ...exercise,
      source_exercise_id: exercise.id
    })
  }
}
```

### 4. AI 生成题目

**实现逻辑：**
```javascript
async function generateQuestions() {
  generating.value = true
  
  try {
    const response = await api.post('/exercises/generate-batch', {
      poetry_ids: selectedPoetries.map(p => p.id),
      question_config: {
        choice_count: config.choiceCount,
        fill_blank_count: config.fillBlankCount,
        short_answer_count: config.shortAnswerCount,
        difficulty: config.difficulty,
        custom_requirements: config.customRequirements
      }
    })
    
    taskId.value = response.data.task_id
    
    // 监听 WebSocket 获取生成进度
    wsClient.on('task_completed', handleGenerationComplete)
  } catch (error) {
    ElMessage.error('生成失败')
  }
}

function handleGenerationComplete(data) {
  if (data.task_id === taskId.value) {
    generatedQuestions.value = data.result.questions
    generating.value = false
    ElMessage.success('生成完成')
  }
}
```

### 5. 批量导入

**Excel 模板生成（后端）：**
```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

def generate_template():
    wb = Workbook()
    ws = wb.active
    ws.title = "题目导入模板"
    
    # 表头
    headers = ["题型", "题目内容", "选项A", "选项B", "选项C", "选项D", 
               "正确答案", "分值", "难度", "解析"]
    ws.append(headers)
    
    # 设置表头样式
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # 格式说明行
    format_row = [
        "填写：选择题、填空题、简答题",
        "题目的完整描述",
        "第一个选项",
        "第二个选项",
        "第三个选项",
        "第四个选项",
        "选择题填A/B/C/D，其他填答案文本",
        "数字，如5",
        "简单/中等/困难",
        "答案解析（可选）"
    ]
    ws.append(format_row)
    
    # 示例题目
    examples = [
        ["选择题", "《静夜思》的作者是谁？", "李白", "杜甫", "白居易", "王维", "A", "5", "简单", "李白是唐代著名诗人"],
        ["填空题", "床前明月光，疑是____。", "", "", "", "", "地上霜", "5", "简单", "这是《静夜思》的第二句"],
        ["简答题", "请简述《静夜思》表达的思想感情。", "", "", "", "", "表达了诗人思念家乡的情感", "10", "中等", ""]
    ]
    
    for example in examples:
        ws.append(example)
    
    # 调整列宽
    ws.column_dimensions['A'].width = 12
    ws.column_dimensions['B'].width = 40
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 15
    ws.column_dimensions['G'].width = 20
    ws.column_dimensions['H'].width = 8
    ws.column_dimensions['I'].width = 12
    ws.column_dimensions['J'].width = 30
    
    return wb
```

**导入解析和验证（后端）：**
```python
import pandas as pd
from typing import List, Dict

class QuestionImporter:
    QUESTION_TYPES = {"选择题": "choice", "填空题": "fill_blank", "简答题": "short_answer"}
    DIFFICULTIES = {"简单": "easy", "中等": "medium", "困难": "hard"}
    
    def parse_file(self, file_path: str) -> Dict:
        """解析上传的文件"""
        try:
            df = pd.read_excel(file_path, skiprows=1)  # 跳过格式说明行
            
            questions = []
            errors = []
            
            for index, row in df.iterrows():
                result = self.validate_row(index + 3, row)  # +3 因为跳过了表头和说明行
                
                if result['valid']:
                    questions.append(result['question'])
                else:
                    errors.extend(result['errors'])
            
            return {
                'success': len(questions),
                'failed': len(errors),
                'questions': questions,
                'errors': errors
            }
        except Exception as e:
            return {
                'success': 0,
                'failed': 0,
                'questions': [],
                'errors': [{'row': 0, 'field': 'file', 'message': f'文件解析失败: {str(e)}'}]
            }
    
    def validate_row(self, row_num: int, row: pd.Series) -> Dict:
        """验证单行数据"""
        errors = []
        
        # 验证题型
        question_type_cn = str(row.get('题型', '')).strip()
        if not question_type_cn:
            errors.append({'row': row_num, 'field': '题型', 'message': '题型不能为空'})
        elif question_type_cn not in self.QUESTION_TYPES:
            errors.append({'row': row_num, 'field': '题型', 'message': f'题型必须是：选择题、填空题或简答题'})
        
        question_type = self.QUESTION_TYPES.get(question_type_cn, '')
        
        # 验证题目内容
        content = str(row.get('题目内容', '')).strip()
        if not content or content == 'nan':
            errors.append({'row': row_num, 'field': '题目内容', 'message': '题目内容不能为空'})
        
        # 验证选择题选项
        options = {}
        if question_type == 'choice':
            for opt in ['A', 'B', 'C', 'D']:
                opt_value = str(row.get(f'选项{opt}', '')).strip()
                if opt_value and opt_value != 'nan':
                    options[opt] = opt_value
            
            if len(options) < 2:
                errors.append({'row': row_num, 'field': '选项', 'message': '选择题至少需要2个选项'})
        
        # 验证正确答案
        correct_answer = str(row.get('正确答案', '')).strip()
        if not correct_answer or correct_answer == 'nan':
            errors.append({'row': row_num, 'field': '正确答案', 'message': '正确答案不能为空'})
        elif question_type == 'choice':
            if correct_answer not in options:
                errors.append({'row': row_num, 'field': '正确答案', 'message': f'正确答案{correct_answer}对应的选项不存在'})
        
        # 验证分值
        try:
            score = int(row.get('分值', 0))
            if score <= 0:
                errors.append({'row': row_num, 'field': '分值', 'message': '分值必须大于0'})
        except:
            errors.append({'row': row_num, 'field': '分值', 'message': '分值必须是数字'})
            score = 0
        
        # 验证难度（可选）
        difficulty_cn = str(row.get('难度', '')).strip()
        difficulty = self.DIFFICULTIES.get(difficulty_cn, 'medium')
        
        # 解析（可选）
        explanation = str(row.get('解析', '')).strip()
        if explanation == 'nan':
            explanation = ''
        
        if errors:
            return {'valid': False, 'errors': errors}
        
        # 构建题目对象
        question = {
            'question_type': question_type,
            'content': content,
            'options': options if question_type == 'choice' else None,
            'correct_answer': correct_answer,
            'score': score,
            'difficulty': difficulty,
            'explanation': explanation if explanation else None
        }
        
        return {'valid': True, 'question': question}
```

### 6. 题目编辑器

**拖拽排序实现：**
```vue
<template>
  <draggable
    v-model="questions"
    item-key="id"
    handle=".drag-handle"
    @end="handleDragEnd"
  >
    <template #item="{ element, index }">
      <el-card class="question-item">
        <div class="question-header">
          <el-icon class="drag-handle"><Rank /></el-icon>
          <span class="question-number">第 {{ index + 1 }} 题</span>
          <el-tag>{{ QUESTION_TYPE_LABELS[element.question_type] }}</el-tag>
          <el-input-number
            v-model="element.score"
            :min="1"
            :max="100"
            size="small"
          />
          <span>分</span>
          <el-button size="small" @click="editQuestion(element)">编辑</el-button>
          <el-button size="small" type="danger" @click="deleteQuestion(index)">删除</el-button>
        </div>
        <div class="question-content">
          {{ element.content }}
        </div>
      </el-card>
    </template>
  </draggable>
</template>

<script setup>
import draggable from 'vuedraggable'

function handleDragEnd() {
  // 更新题目顺序
  questions.value.forEach((q, index) => {
    q.order = index
  })
}
</script>
```

## 错误处理

### 前端错误处理

1. **文件上传错误**
   - 文件格式不支持
   - 文件大小超限
   - 文件解析失败

2. **数据验证错误**
   - 必填字段缺失
   - 数据格式错误
   - 业务规则违反

3. **网络错误**
   - 请求超时
   - 服务器错误
   - 网络断开

### 后端错误处理

1. **400 Bad Request**
   - 参数验证失败
   - 数据格式错误
   - 业务规则违反

2. **404 Not Found**
   - 诗词不存在
   - 练习题不存在
   - 测验不存在

3. **500 Internal Server Error**
   - 数据库错误
   - 文件处理错误
   - AI 服务错误

## 性能优化

### 前端优化

1. **虚拟滚动**
   - 题目列表使用虚拟滚动
   - 诗词列表使用虚拟滚动

2. **懒加载**
   - 分步加载题目
   - 按需加载诗词详情

3. **防抖和节流**
   - 搜索输入防抖
   - 拖拽排序节流

### 后端优化

1. **数据库查询优化**
   - 添加索引（poetry_id, quiz_id）
   - 使用连接查询减少请求次数
   - 分页查询

2. **缓存策略**
   - 缓存诗词列表
   - 缓存练习题列表

3. **异步处理**
   - AI 生成使用异步任务
   - 批量导入使用后台任务

## 安全考虑

1. **权限控制**
   - 用户只能访问自己的测验
   - 教师和管理员可以创建测验

2. **文件上传安全**
   - 限制文件类型（仅 Excel/CSV）
   - 限制文件大小（最大 10MB）
   - 文件内容验证和清理

3. **数据验证**
   - 前端和后端双重验证
   - SQL 注入防护
   - XSS 攻击防护

## 测试策略

### 单元测试

1. **前端组件测试**
   - 诗词选择器
   - 题目选择器
   - 导入器

2. **后端服务测试**
   - 导入解析服务
   - 题目验证服务
   - 测验创建服务

### 集成测试

1. **端到端流程**
   - 创建单首诗词测验
   - 创建综合测验
   - 从题库选择题目
   - AI 生成题目
   - 批量导入题目

2. **文件导入测试**
   - 正确格式文件
   - 错误格式文件
   - 部分错误数据

## 技术栈

**前端：**
- Vue 3 + Composition API
- Element Plus
- vue-draggable-next（拖拽排序）
- xlsx（Excel 文件处理）

**后端：**
- FastAPI
- SQLAlchemy
- pandas（Excel 解析）
- openpyxl（Excel 生成）

**其他：**
- WebSocket（实时进度推送）
- Redis（任务队列）
