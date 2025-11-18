# 成就系统和首页数据修复

## 问题描述

1. **成就系统不更新** - 上传大纲并解析后，成就中心没有显示进度
2. **首页最近活动不更新** - 首页的"最近活动"显示的是模拟数据，没有实时获取

## 已修复的问题

### 1. 成就触发事件类型错误 ✅

**问题：**
大纲分析完成后触发的事件类型是 `EVENT_MATERIAL_GENERATED`（教学材料生成），但应该是 `EVENT_POETRY_ADDED`（添加诗词）。

**修复文件：**
- `backend/syllabus_tasks.py`

**修复内容：**
```python
# 修复前
event_type=AchievementService.EVENT_MATERIAL_GENERATED

# 修复后
event_type=AchievementService.EVENT_POETRY_ADDED
```

### 2. 首页最近活动使用模拟数据 ✅

**问题：**
首页的"最近活动"使用硬编码的模拟数据，没有从 API 获取真实数据。

**修复文件：**
- `frontend/src/views/Dashboard.vue`
- `frontend/src/stores/achievements.js`

**修复内容：**
1. 添加 `userAchievements` 状态存储用户成就记录
2. 添加 `fetchUserAchievements()` 方法获取用户成就
3. 添加 `formatRelativeTime()` 函数格式化时间
4. 从成就 store 获取最近解锁的成就显示在首页

## 需要完成的工作

### 1. 重启 Celery Worker ⚠️

**原因：**
- 成就系统的 SQLAlchemy 修复需要重启
- 大纲分析事件类型修复需要重启

**操作：**
```bash
restart_celery.bat
```

### 2. 添加后端 API 端点 ⚠️

**需要添加的端点：**
```python
@app.get("/api/v1/achievements/user-achievements")
async def get_user_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户成就记录（包含解锁时间等详细信息）
    """
    user_achievements = db.query(UserAchievement).filter(
        UserAchievement.user_id == current_user.id
    ).options(
        joinedload(UserAchievement.achievement)
    ).order_by(
        UserAchievement.unlocked_at.desc()
    ).all()
    
    return [
        {
            "id": ua.id,
            "achievement_id": ua.achievement_id,
            "achievement": {
                "id": ua.achievement.id,
                "name": ua.achievement.name,
                "description": ua.achievement.description,
                "icon_url": ua.achievement.icon_url,
                "points": ua.achievement.points
            },
            "progress": ua.progress,
            "unlocked_at": ua.unlocked_at.isoformat() if ua.unlocked_at else None,
            "created_at": ua.created_at.isoformat()
        }
        for ua in user_achievements
    ]
```

**添加位置：**
- 在 `backend/main.py` 中添加，或
- 创建 `backend/routes/achievements.py` 并在 main.py 中引入

### 3. 测试验证 ⚠️

**测试步骤：**

1. **重启服务**
   ```bash
   restart_celery.bat
   ```

2. **上传大纲测试**
   - 上传一个古诗词教学大纲
   - 等待分析完成
   - 检查成就中心是否有进度更新

3. **检查首页**
   - 刷新首页
   - 查看"最近活动"是否显示真实的成就解锁记录

4. **检查日志**
   - Celery Worker 日志应该显示：
     ```
     Triggering achievement check for syllabus analysis completion
     Achievement check completed for user XXX
     ```
   - 不应该有 SQLAlchemy 错误

## 预期效果

### 成就系统
- ✅ 上传大纲后自动触发成就检查
- ✅ 成就进度正确更新
- ✅ 达到阈值时自动解锁成就
- ✅ 显示解锁通知

### 首页
- ✅ 显示真实的最近解锁成就
- ✅ 显示相对时间（如"2小时前"）
- ✅ 实时更新，不是模拟数据

## 相关成就

**诗词相关成就：**
- 诗词入门 - 添加第一首诗词（阈值：1）
- 诗词爱好者 - 添加10首诗词（阈值：10）
- 诗词达人 - 添加50首诗词（阈值：50）
- 诗词大师 - 添加200首诗词（阈值：200）

**触发条件：**
```json
{
  "event_type": "poetry_added",
  "threshold": 1  // 或 10, 50, 200
}
```

## 注意事项

1. **事件类型对应关系：**
   - `poetry_added` - 添加诗词（大纲解析、手动添加）
   - `material_generated` - 生成教学材料
   - `exercise_generated` - 生成练习题
   - `quiz_completed` - 完成测验
   - `quiz_created` - 创建测验

2. **成就检查是异步的：**
   - 不会阻塞主业务流程
   - 失败不影响大纲分析
   - 有重试机制

3. **缓存失效：**
   - 成就解锁后会自动失效用户成就缓存
   - 前端需要重新获取数据

## 文件清单

### 已修改的文件
1. `backend/syllabus_tasks.py` - 修复事件类型
2. `backend/achievement_service.py` - 修复 SQLAlchemy 查询
3. `frontend/src/views/Dashboard.vue` - 修复最近活动
4. `frontend/src/stores/achievements.js` - 添加用户成就获取

### 需要修改的文件
1. `backend/main.py` - 添加 API 端点（或创建新的路由文件）

---

**最后更新**: 2025-11-16
