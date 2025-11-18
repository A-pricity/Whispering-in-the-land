# 测验题目批量导入功能实现文档

## 概述

本文档描述了测验题目批量导入功能的实现，包括Excel模板生成、文件解析、数据验证和错误报告功能。

## 实现的功能

### 1. quiz_import_service.py - 导入服务

核心服务类 `QuizImportService` 提供以下功能：

#### 1.1 Excel模板生成
- **方法**: `generate_template()`
- **功能**: 生成包含示例的Excel导入模板
- **特性**:
  - 包含表头和格式说明行
  - 提供3个示例题目（选择题、填空题、简答题各1个）
  - 设置合适的列宽和样式
  - 冻结前两行便于查看

#### 1.2 文件解析
- **方法**: `parse_file(file_content, filename)`
- **支持格式**: .xlsx, .xls, .csv
- **功能**: 解析上传的文件并返回结构化数据
- **返回格式**:
```python
{
    'success': int,        # 成功解析的题目数量
    'failed': int,         # 失败的题目数量
    'questions': List[Dict],  # 成功解析的题目列表
    'errors': List[Dict]   # 错误列表
}
```

#### 1.3 数据验证
- **方法**: `validate_row(row_num, row)`
- **验证规则**:
  - 题型：必填，只能是"选择题"、"填空题"或"简答题"
  - 题目内容：必填
  - 选项：选择题至少需要2个选项（A和B）
  - 正确答案：必填，选择题必须是A/B/C/D之一
  - 分值：必填，必须是正整数，范围1-100
  - 难度：可选，只能是"简单"、"中等"或"困难"
  - 解析：可选

#### 1.4 错误报告
- 详细的错误信息，包括：
  - 行号：准确定位错误位置
  - 字段：指出哪个字段有问题
  - 消息：清晰的错误描述

### 2. API接口

#### 2.1 GET /api/v1/quizzes/template
下载题目导入模板

**请求**:
- 需要认证（Bearer Token）

**响应**:
- Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
- Content-Disposition: attachment; filename=quiz_import_template.xlsx
- 返回Excel文件流

#### 2.2 POST /api/v1/quizzes/import
导入题目（预览模式）

**请求**:
- Content-Type: multipart/form-data
- 参数:
  - file: UploadFile (必填) - Excel或CSV文件
  - poetry_id: UUID (可选) - 关联的诗词ID

**响应**:
```json
{
    "success": 3,
    "failed": 1,
    "errors": [
        {
            "row": 5,
            "field": "题型",
            "message": "题型不能为空"
        }
    ],
    "questions": [
        {
            "question_type": "choice",
            "content": "《静夜思》的作者是谁？",
            "options": {
                "A": "李白",
                "B": "杜甫",
                "C": "白居易",
                "D": "王维"
            },
            "correct_answer": "A",
            "score": 5,
            "difficulty": "easy",
            "explanation": "李白是唐代著名诗人"
        }
    ]
}
```

## Excel模板格式

### 列定义

| 列名 | 说明 | 必填 | 示例 |
|------|------|------|------|
| 题型 | 题目类型 | 是 | 选择题/填空题/简答题 |
| 题目内容 | 题目的完整描述 | 是 | 《静夜思》的作者是谁？ |
| 选项A | 第一个选项 | 选择题必填 | 李白 |
| 选项B | 第二个选项 | 选择题必填 | 杜甫 |
| 选项C | 第三个选项 | 选择题可选 | 白居易 |
| 选项D | 第四个选项 | 选择题可选 | 王维 |
| 正确答案 | 正确答案 | 是 | A（选择题）或文本（其他） |
| 分值 | 题目分值 | 是 | 5 |
| 难度 | 题目难度 | 否 | 简单/中等/困难 |
| 解析 | 答案解析 | 否 | 李白是唐代著名诗人 |

### 示例

参考生成的模板文件中的示例行。

## 安装依赖

在使用此功能前，需要安装以下Python包：

```bash
cd backend
pip install openpyxl==3.1.2 pandas==2.1.4
```

或者安装所有依赖：

```bash
cd backend
pip install -r requirements.txt
```

## 测试

运行测试脚本验证功能：

```bash
cd backend
python test_quiz_import.py
```

测试覆盖：
- ✓ 模板生成
- ✓ 有效选择题验证
- ✓ 有效填空题验证
- ✓ 缺少题型验证
- ✓ 选择题缺少选项验证
- ✓ 无效分值验证

## 使用流程

### 前端使用流程

1. **下载模板**
   ```javascript
   const response = await fetch('/api/v1/quizzes/template', {
       headers: {
           'Authorization': `Bearer ${token}`
       }
   });
   const blob = await response.blob();
   // 触发下载
   ```

2. **填写模板**
   - 用户在Excel中填写题目数据
   - 参考示例行的格式

3. **上传文件**
   ```javascript
   const formData = new FormData();
   formData.append('file', file);
   formData.append('poetry_id', poetryId);
   
   const response = await fetch('/api/v1/quizzes/import', {
       method: 'POST',
       headers: {
           'Authorization': `Bearer ${token}`
       },
       body: formData
   });
   
   const result = await response.json();
   ```

4. **处理结果**
   - 显示成功导入的题目数量
   - 显示错误列表（如果有）
   - 允许用户修正错误后重新上传
   - 或者使用成功导入的题目创建测验

## 错误处理

### 常见错误及解决方案

1. **文件格式错误**
   - 错误: "不支持的文件格式"
   - 解决: 确保上传.xlsx或.csv文件

2. **列名不匹配**
   - 错误: "Excel列名不匹配"
   - 解决: 使用提供的模板，不要修改列名

3. **题型错误**
   - 错误: "题型必须是：选择题、填空题或简答题"
   - 解决: 确保题型列只包含这三个值之一

4. **选择题选项不足**
   - 错误: "选择题至少需要2个选项"
   - 解决: 至少填写选项A和选项B

5. **正确答案不匹配**
   - 错误: "正确答案X对应的选项不存在"
   - 解决: 确保正确答案对应的选项已填写

6. **分值无效**
   - 错误: "分值必须是数字"
   - 解决: 分值列只能填写数字

## 技术细节

### 依赖库

- **openpyxl**: Excel文件生成和读取
- **pandas**: 数据解析和处理
- **FastAPI**: Web框架
- **SQLAlchemy**: 数据库ORM

### 性能考虑

- 文件大小限制：10MB
- 建议每次导入不超过100道题目
- 大文件会自动进行流式处理

### 安全性

- 文件类型验证
- 文件大小限制
- 数据验证和清理
- SQL注入防护
- XSS攻击防护

## 后续优化建议

1. **批量创建练习题**
   - 当前导入接口只返回解析结果
   - 可以添加直接创建练习题的选项

2. **异步处理**
   - 对于大文件，使用异步任务处理
   - 通过WebSocket推送进度

3. **模板定制**
   - 允许用户自定义模板
   - 支持更多字段

4. **导入历史**
   - 记录导入历史
   - 支持回滚

5. **批量编辑**
   - 支持在线批量编辑导入的题目
   - 提供更友好的编辑界面

## 相关文件

- `backend/quiz_import_service.py` - 导入服务实现
- `backend/routers/quizzes_router.py` - API路由
- `backend/test_quiz_import.py` - 测试文件
- `backend/requirements.txt` - 依赖列表
- `.kiro/specs/quiz-enhancement/requirements_zh.md` - 需求文档
- `.kiro/specs/quiz-enhancement/design_zh.md` - 设计文档
- `.kiro/specs/quiz-enhancement/tasks_zh.md` - 任务列表

## 更新日志

### 2024-11-14
- ✅ 实现 quiz_import_service.py 服务
- ✅ 添加模板下载接口 GET /api/v1/quizzes/template
- ✅ 添加导入接口 POST /api/v1/quizzes/import
- ✅ 添加单元测试
- ✅ 更新依赖列表
- ✅ 编写实现文档
