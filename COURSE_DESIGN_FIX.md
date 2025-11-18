# 课程设计生成错误修复

## 问题描述

课程设计生成API出现500错误：

```
AttributeError: 'CourseDesignCreateRequest' object has no attribute 'title'
```

## 错误原因

1. **请求模型不匹配**：`CourseDesignCreateRequest` 模型中没有 `title` 字段
2. **参数传递错误**：路由代码尝试访问不存在的 `request.title`
3. **任务参数要求**：Celery任务 `generate_course_design` 需要 `title` 参数

## 解决方案

### 修改内容

**文件：** `backend/routers/course_designs_router.py`

**修复逻辑：**
1. 从 `theme` 和 `grade_level` 自动生成 `title`
2. 合并多个可选参数到 `requirements` 字段
3. 正确传递参数给Celery任务

### 修复后的代码

```python
# 生成标题（从主题和学段组合）
grade_display = {
    GradeLevel.PRIMARY.value: "小学",
    GradeLevel.MIDDLE.value: "初中",
    GradeLevel.HIGH.value: "高中"
}.get(request.grade_level, request.grade_level)

title = f"{grade_display}《{request.theme}》课程设计"

# 组合要求
requirements_parts = []
if request.class_hours:
    requirements_parts.append(f"课时数：{request.class_hours}课时")
if request.objectives:
    requirements_parts.append(f"教学目标：{request.objectives}")
if request.key_points:
    requirements_parts.append(f"教学重点：{request.key_points}")
if request.custom_requirements:
    requirements_parts.append(f"其他要求：{request.custom_requirements}")

requirements = "\n".join(requirements_parts) if requirements_parts else None

# 创建AI任务记录
ai_task = AITask(
    task_type="course_design",
    user_id=current_user.id,
    status=TaskStatus.PENDING,
    input_data={
        "title": title,
        "grade_level": request.grade_level,
        "theme": request.theme,
        "class_hours": request.class_hours,
        "objectives": request.objectives,
        "key_points": request.key_points,
        "custom_requirements": request.custom_requirements,
        "requirements": requirements
    }
)
db.add(ai_task)
db.commit()
db.refresh(ai_task)

# 触发Celery异步任务
task = generate_course_design.delay(
    user_id=str(current_user.id),
    title=title,
    grade_level=request.grade_level,
    theme=request.theme,
    requirements=requirements,
    ai_task_id=str(ai_task.id)
)
```

## 请求模型

`CourseDesignCreateRequest` 包含以下字段：

```python
class CourseDesignCreateRequest(BaseModel):
    theme: str                          # 必填：课程主题
    grade_level: str                    # 必填：年级/学段
    class_hours: Optional[int] = 2      # 可选：课时数（默认2）
    objectives: Optional[str] = None    # 可选：教学目标
    key_points: Optional[str] = None    # 可选：教学重点
    custom_requirements: Optional[str] = None  # 可选：自定义要求
```

## 标题生成规则

标题格式：`{学段}《{主题}》课程设计`

**示例：**
- 输入：`grade_level="high"`, `theme="唐诗中的边塞诗赏析"`
- 输出：`高中《唐诗中的边塞诗赏析》课程设计`

## 要求合并规则

将多个可选字段合并为一个 `requirements` 字符串：

```
课时数：2课时
教学目标：理解边塞诗的艺术特色
教学重点：重点分析王昌龄、岑参等诗人的代表作品
其他要求：结合历史背景进行讲解
```

## 测试步骤

### 1. 测试基本生成

**请求：**
```bash
POST /api/v1/course-designs
Content-Type: application/json

{
  "theme": "唐诗中的边塞诗赏析",
  "grade_level": "high"
}
```

**预期响应：**
```json
{
  "message": "课程设计生成任务已启动",
  "task_id": "xxx-xxx-xxx",
  "ai_task_id": "xxx-xxx-xxx"
}
```

### 2. 测试完整参数

**请求：**
```bash
POST /api/v1/course-designs
Content-Type: application/json

{
  "theme": "唐诗中的边塞诗赏析",
  "grade_level": "high",
  "class_hours": 2,
  "objectives": "理解边塞诗的艺术特色",
  "key_points": "重点分析王昌龄、岑参等诗人的代表作品",
  "custom_requirements": "结合历史背景进行讲解"
}
```

**预期响应：**
```json
{
  "message": "课程设计生成任务已启动",
  "task_id": "xxx-xxx-xxx",
  "ai_task_id": "xxx-xxx-xxx"
}
```

### 3. 验证任务执行

**查看Celery日志：**
```
[INFO] Task course_design_tasks.generate_course_design[xxx] received
[INFO] Generating course design: 高中《唐诗中的边塞诗赏析》课程设计
[INFO] Task course_design_tasks.generate_course_design[xxx] succeeded
```

### 4. 验证数据库记录

**检查AI任务记录：**
```sql
SELECT * FROM ai_tasks WHERE task_type = 'course_design' ORDER BY created_at DESC LIMIT 1;
```

**应该包含：**
- `title`: "高中《唐诗中的边塞诗赏析》课程设计"
- `input_data`: 包含所有输入参数
- `status`: "completed"

## 前端调用示例

```javascript
// 生成课程设计
async function generateCourseDesign() {
  try {
    const response = await api.post('/course-designs', {
      theme: '唐诗中的边塞诗赏析',
      grade_level: 'high',
      class_hours: 2,
      objectives: '理解边塞诗的艺术特色',
      key_points: '重点分析王昌龄、岑参等诗人的代表作品',
      custom_requirements: '结合历史背景进行讲解'
    })
    
    console.log('任务已提交:', response.data.task_id)
    
    // 监听WebSocket获取进度
    wsClient.on('task_update', (data) => {
      if (data.task_id === response.data.task_id) {
        console.log('进度:', data.progress)
        if (data.status === 'completed') {
          console.log('生成完成!')
        }
      }
    })
  } catch (error) {
    console.error('生成失败:', error)
  }
}
```

## 常见问题

### Q1: 为什么不在请求模型中添加title字段？

**A:** 因为title可以从theme和grade_level自动生成，避免用户重复输入。这样更符合用户体验，用户只需要输入主题即可。

### Q2: requirements字段的作用是什么？

**A:** requirements字段用于传递给AI模型，包含所有的教学要求和约束条件，帮助AI生成更符合需求的课程设计。

### Q3: 如果不传递可选参数会怎样？

**A:** 系统会使用默认值或忽略该参数。例如：
- `class_hours` 默认为2
- 其他可选参数默认为None，不会影响生成

### Q4: 生成的标题可以修改吗？

**A:** 可以。生成完成后，用户可以通过更新API修改课程设计的标题和内容。

## 相关文件

- `backend/routers/course_designs_router.py` - 路由文件（已修复）
- `backend/course_design_tasks.py` - Celery任务
- `backend/models.py` - 数据模型
- `backend/schemas.py` - 请求/响应模式

## 修复的所有位置

1. ✅ AI任务记录创建 - 使用生成的 `title`
2. ✅ Celery任务调用 - 传递生成的 `title`
3. ✅ 日志记录 - 使用生成的 `title`
4. ✅ 响应返回 - 返回生成的 `title`

## 更新日志

### 2024-11-13 - 第二次修复
- ✅ 修复日志记录中的 `request.title` 引用
- ✅ 修复响应返回中的 `request.title` 引用
- ✅ 确保所有地方都使用生成的 `title` 变量

### 2024-11-13 - 第一次修复
- ✅ 修复title字段缺失错误
- ✅ 实现自动标题生成
- ✅ 实现要求字段合并
- ✅ 优化参数传递逻辑
- ✅ 添加详细的输入数据记录

## 总结

错误已修复，现在课程设计生成功能可以正常工作：
1. ✅ 自动生成标题
2. ✅ 合并多个要求字段
3. ✅ 正确传递参数给Celery任务
4. ✅ 完整记录输入数据

用户现在可以正常使用课程设计生成功能了！🎉
