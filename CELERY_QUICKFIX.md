# Celery Windows 错误快速修复

## 问题
```
ValueError: not enough values to unpack (expected 3, got 0)
UserWarning: Soft timeouts are not supported
```

## 快速解决步骤

### 1. 停止当前的Celery进程

按 `Ctrl+C` 或在任务管理器中结束 `celery.exe` 进程

### 2. 确认代码已更新

`backend/tasks.py` 文件已自动更新，包含Windows平台检测和配置。

### 3. 重新启动Celery

**在项目根目录运行：**

```bash
start_celery.bat
```

或者手动启动：

```bash
cd backend
venv\Scripts\activate
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```

### 4. 验证修复

启动后应该看到：

```
✅ Connected to redis://localhost:6379/0
✅ celery@YOUR-PC ready.
```

**不应该再看到：**
```
❌ UserWarning: Soft timeouts are not supported
❌ ValueError: not enough values to unpack
```

## 测试

1. 登录系统（教师账号）
2. 进入"AI生成" -> "生成练习题"
3. 选择诗词并生成
4. 任务应该正常执行

## 如果问题仍然存在

1. 确认Redis正在运行：
   ```bash
   redis-cli ping
   ```
   应该返回 `PONG`

2. 检查Python环境：
   ```bash
   python --version
   ```
   应该是Python 3.8+

3. 重新安装依赖：
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

## 关键修改

已在 `backend/tasks.py` 中添加：

```python
# Windows平台特殊配置
is_windows = platform.system() == 'Windows'

# Windows不支持软超时
if not is_windows:
    celery_config['task_soft_time_limit'] = settings.CELERY_TASK_SOFT_TIME_LIMIT

# Windows使用solo池
if is_windows:
    celery_config['worker_pool'] = 'solo'
```

这样Celery会自动检测Windows平台并使用正确的配置。

## 完成！

现在Celery应该可以在Windows上正常运行了。🎉
