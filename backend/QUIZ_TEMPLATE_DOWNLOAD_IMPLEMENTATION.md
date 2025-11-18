# 测验模板下载功能实现文档

## 概述

实现了测验题目批量导入的Excel模板下载功能，教师可以下载标准模板，填写题目后批量导入。

## 实现的功能

### 1. 模板下载接口

**端点**: `GET /api/v1/quizzes/template`

**功能**:
- 生成包含示例的Excel模板
- 设置正确的响应头（Content-Type, Content-Disposition）
- 返回可下载的Excel文件

**实现位置**: `backend/routers/quizzes_router.py`

```python
@router.get("/template")
async def download_import_template(
    current_user: User = Depends(get_current_user)
):
    """
    下载题目导入模板
    
    - 生成包含示例的Excel模板
    - 设置正确的响应头（Content-Type, Content-Disposition）
    - 返回Excel文件供下载
    """
```

### 2. 模板生成服务

**服务类**: `QuizImportService.generate_template()`

**实现位置**: `backend/quiz_import_service.py`

**模板特性**:

1. **表头行**（第1行）
   - 题型、题目内容、选项A、选项B、选项C、选项D、正确答案、分值、难度、解析
   - 蓝色背景、白色粗体字
   - 居中对齐

2. **格式说明行**（第2行）
   - 每列的填写说明
   - 灰色背景、斜体字
   - 帮助用户理解如何填写

3. **示例数据**（第3-5行）
   - 选择题示例：《静夜思》的作者是谁？
   - 填空题示例：床前明月光，疑是____。
   - 简答题示例：请简述《静夜思》表达的思想感情。

4. **样式设置**
   - 列宽自动调整（题目内容列40字符宽）
   - 冻结前两行（表头和格式说明）
   - 所有单元格添加边框
   - 自动换行

## 技术实现

### 依赖库

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from io import BytesIO
```

### 响应格式

```python
return StreamingResponse(
    template_file,
    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    headers={
        "Content-Disposition": f"attachment; filename={filename}",
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    }
)
```

## 验证测试

### 验证脚本

运行 `backend/verify_quiz_template.py` 进行完整验证：

```bash
cd backend
python verify_quiz_template.py
```

### 验证项目

✓ 模板生成成功（约6KB）
✓ 模板可以被正确读取
✓ 工作表名称正确
✓ 表头包含10列
✓ 格式说明行存在
✓ 包含3个示例题目
✓ 列宽设置正确
✓ 冻结窗格设置正确
✓ 表头样式正确

## 使用方法

### 1. 教师下载模板

```bash
GET /api/v1/quizzes/template
Authorization: Bearer <token>
```

### 2. 填写题目

教师在Excel中按照格式说明填写题目：
- 题型：选择题、填空题、简答题
- 题目内容：完整的题目描述
- 选项A-D：选择题必填前两个选项
- 正确答案：选择题填A/B/C/D，其他填答案文本
- 分值：数字，如5
- 难度：简单/中等/困难（可选）
- 解析：答案解析（可选）

### 3. 上传导入

使用 `POST /api/v1/quizzes/import` 接口上传填写好的文件。

## 需求映射

本实现满足以下需求：

- **需求 4.2**: 提供"下载模板"按钮，下载标准的题目导入模板（Excel格式）✓
- **需求 4.3**: 在模板中包含示例题目和格式说明 ✓
- **需求 4.4**: 支持上传 Excel（.xlsx）格式的文件 ✓
- **需求 4.5**: 验证文件格式和内容 ✓

## 文件清单

1. `backend/routers/quizzes_router.py` - 模板下载接口
2. `backend/quiz_import_service.py` - 模板生成服务
3. `backend/verify_quiz_template.py` - 验证脚本
4. `backend/quiz_import_template_sample.xlsx` - 示例模板文件

## 注意事项

1. **权限控制**: 需要登录用户才能下载模板
2. **文件大小**: 生成的模板约6KB，非常小
3. **浏览器兼容**: 所有现代浏览器都支持下载
4. **编码问题**: Excel文件使用UTF-8编码，支持中文

## 后续工作

本任务（3.2）已完成。相关任务：
- ✓ 任务 3.1: 创建 quiz_import_service.py 服务
- ✓ 任务 3.2: 添加模板下载接口（当前任务）
- ✓ 任务 3.3: 添加导入接口

## 测试结果

```
============================================================
测验模板生成功能验证
============================================================

1. 生成Excel模板...
   ✓ 模板生成成功，大小: 6044 字节

2. 验证模板格式...
   ✓ 模板可以被正确读取

3. 验证工作表...
   ✓ 工作表 '题目导入模板' 存在

4. 验证表头...
   ✓ 表头正确: 题型, 题目内容, 选项A, 选项B, 选项C, 选项D, 正确答案, 分值, 难度, 解析

5. 验证格式说明行...
   ✓ 格式说明行存在

6. 验证示例数据...
   ✓ 示例1（选择题）: 《静夜思》的作者是谁？...
   ✓ 示例2（填空题）: 床前明月光，疑是____。...
   ✓ 示例3（简答题）: 请简述《静夜思》表达的思想感情。...

7. 验证列宽设置...
   ✓ 列宽设置正确

8. 验证冻结窗格...
   ✓ 冻结窗格设置正确（前两行）

9. 验证样式...
   ✓ 表头样式正确（加粗、蓝色背景）

============================================================
✓ 所有验证通过！模板生成功能正常
============================================================
```
