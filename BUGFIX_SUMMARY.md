# Bug修复总结 - FunctionType枚举类型错误

## 问题描述
数据库中的 `FunctionType` 枚举使用大写值（如 `TEXT_GENERATION`），但代码中多处使用了小写值（如 `text_generation`），导致SQL查询失败：

```
invalid input value for enum functiontype: "text_generation"
```

## 修复内容

### 1. 已修复的文件
所有使用 `get_active_adapter` 的地方都已改为使用大写枚举值：

- ✅ `backend/syllabus_tasks.py` - 大纲分析
- ✅ `backend/teaching_material_tasks.py` - 教学材料生成（2处）
- ✅ `backend/exercise_tasks.py` - 练习题生成（2处）
- ✅ `backend/course_design_tasks.py` - 课程设计生成
- ✅ `backend/quiz_grader.py` - 测验评分（4处）
- ✅ `backend/encouragement_tasks.py` - 鼓励消息生成
- ✅ `backend/ai_scheduler.py` - 添加了自动枚举转换

### 2. 代码改进
在 `ai_scheduler.py` 的 `get_active_adapter` 方法中添加了自动枚举转换：

```python
# 确保function_type是FunctionType枚举
from models import FunctionType
if isinstance(function_type, str):
    try:
        function_type = FunctionType(function_type)
    except ValueError:
        logger.error(f"Invalid function_type: {function_type}")
        raise ValueError(f"无效的功能类型: {function_type}")
```

这样即使传入字符串，也会自动转换为正确的枚举类型。

## 需要执行的操作

### ⚠️ 重要：重启Celery Worker
由于SQLAlchemy使用了查询缓存，需要重启Celery worker才能生效：

```bash
# Windows
# 1. 停止当前的Celery worker (Ctrl+C)
# 2. 重新启动
celery -A tasks worker --loglevel=info --pool=solo
```

### 验证修复
重启后，尝试以下操作验证修复：
1. 上传教学大纲并分析
2. 生成教学材料
3. 生成练习题
4. 生成课程设计

所有AI生成任务应该能正常工作，不再出现枚举类型错误。

## 相关枚举值
正确的枚举值（定义在 `backend/models.py`）：
- `TEXT_GENERATION` - 文本生成
- `IMAGE_GENERATION` - 图像生成
- `SPEECH_SYNTHESIS` - 语音合成
- `SPEECH_RECOGNITION` - 语音识别

## 其他改进
同时改进了错误处理，提供更详细的错误信息，便于调试。
