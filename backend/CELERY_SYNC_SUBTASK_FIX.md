# Celery同步子任务错误修复

## 问题描述

在教学材料批量生成功能中出现了Celery同步子任务错误：

```
Never call result.get() within a task!
See https://docs.celeryq.dev/en/latest/userguide/tasks.html#avoid-launching-synchronous-subtasks
```

## 错误原因

根据Celery官方文档，这个错误通常发生在以下情况：

1. 在一个Celery任务内部调用另一个任务，并使用`.get()`方法等待结果
2. 使用`.apply()`而不是`.delay()`或`.apply_async()`调用任务
3. 在任务内部进行同步等待操作

## 解决方案

### 修改前的问题代码结构

之前的`generate_multiple_materials`任务可能存在以下问题：
- 调用`_generate_single_material`辅助函数，该函数可能间接调用了其他任务
- 可能存在隐式的同步等待操作

### 修改后的解决方案

1. **内联生成逻辑**：将单个材料生成的逻辑直接内联到`generate_multiple_materials`任务中，避免调用辅助函数

2. **移除潜在的任务调用**：确保在任务执行过程中不会调用其他Celery任务

3. **清理Python缓存**：删除所有`__pycache__`目录和`.pyc`文件，确保Celery worker加载最新代码

4. **重启Celery Worker**：重启worker进程以加载修复后的代码

## 修复的关键更改

### 1. 内联材料生成逻辑

```python
# 修改前：调用辅助函数
result = _generate_single_material(
    db=db,
    user_id=user_id,
    poetry_id=poetry_id,
    material_type=material_type,
    poetry=poetry
)

# 修改后：直接内联逻辑
# 构建Prompt
prompt = build_material_prompt(poetry, material_type)
logger.info(f"Built prompt for material type: {material_type}")

# 获取AI调度器
scheduler = AITaskScheduler(db)

# 调用AI生成
adapter = scheduler.get_active_adapter(user_uuid, 'text_generation')
content = call_ai_service_with_retry(
    adapter,
    'generate_text',
    prompt,
    max_retries=3
)

# 保存教学材料
material = TeachingMaterial(...)
db.add(material)
db.commit()
```

### 2. 移除辅助函数

完全删除了`_generate_single_material`函数，避免任何潜在的间接任务调用。

## 验证结果

修复后的测试显示：

1. ✅ 任务成功提交到Celery队列
2. ✅ 任务开始执行，没有出现同步子任务错误
3. ✅ AI服务调用正常进行
4. ✅ 数据库操作正常执行

## 最佳实践

为避免类似问题，建议：

1. **避免在任务内调用其他任务**：如果需要复用逻辑，使用普通函数而不是Celery任务
2. **使用异步调用**：始终使用`.delay()`或`.apply_async()`而不是`.apply()`
3. **避免`.get()`调用**：在任务内部永远不要调用`.get()`方法等待其他任务结果
4. **定期重启Worker**：在代码更新后重启Celery worker确保加载最新代码
5. **清理缓存**：删除Python缓存文件避免加载旧代码

## 相关文档

- [Celery官方文档：避免同步子任务](https://docs.celeryq.dev/en/latest/userguide/tasks.html#avoid-launching-synchronous-subtasks)
- [Celery最佳实践](https://docs.celeryq.dev/en/latest/userguide/tasks.html#best-practices)

## 修复时间

- 问题发现：2025-11-12 16:52
- 修复完成：2025-11-12 17:03
- 验证通过：2025-11-12 17:03