# 新增成就定义指南

本文档说明了成就系统增强中新增的成就定义。

## 概述

为了完善成就系统，我们添加了以下三类新成就：
1. **课程设计相关成就** - 奖励创建课程设计的教师
2. **诗词意境图像相关成就** - 奖励生成诗词意境图像的用户
3. **测验创建相关成就** - 奖励创建测验的教师

## 新增成就列表

### 1. 课程设计相关成就

这些成就使用 `material_generated` 事件类型触发。

| 成就名称 | 描述 | 触发条件 | 积分 |
|---------|------|---------|------|
| 课程设计新手 | 创建第一个课程设计 | 创建 1 个课程设计 | 10 |
| 课程设计师 | 创建10个课程设计 | 创建 10 个课程设计 | 50 |
| 课程设计大师 | 创建50个课程设计 | 创建 50 个课程设计 | 150 |

**注意**: 这些成就与现有的"教学新手"、"备课达人"、"资深教师"成就共享同一个事件类型 (`material_generated`)，因为课程设计也属于教学材料的一种。

### 2. 诗词意境图像相关成就

这些成就使用 `image_generated` 事件类型触发。

| 成就名称 | 描述 | 触发条件 | 积分 |
|---------|------|---------|------|
| 意境画师 | 生成第一张诗词意境图像 | 生成 1 张图像 | 10 |
| 艺术创作者 | 生成10张诗词意境图像 | 生成 10 张图像 | 50 |
| 意境大师 | 生成50张诗词意境图像 | 生成 50 张图像 | 150 |
| 艺术宗师 | 生成200张诗词意境图像 | 生成 200 张图像 | 500 |

### 3. 测验创建相关成就

这些成就使用 `quiz_created` 事件类型触发。

| 成就名称 | 描述 | 触发条件 | 积分 |
|---------|------|---------|------|
| 出题新手 | 创建第一个测验 | 创建 1 个测验 | 10 |
| 出题达人 | 创建10个测验 | 创建 10 个测验 | 50 |
| 出题专家 | 创建50个测验 | 创建 50 个测验 | 150 |
| 出题大师 | 创建100个测验 | 创建 100 个测验 | 300 |

## 安装新成就

### 方法 1: 使用更新脚本（推荐）

运行专门的更新脚本来添加新成就：

**Windows:**
```bash
cd backend
update_achievements.bat
```

**Linux/Mac:**
```bash
cd backend
chmod +x update_achievements.sh
./update_achievements.sh
```

**或直接使用 Python:**
```bash
cd backend
python update_achievements.py
```

### 方法 2: 使用初始化脚本

如果是全新安装，可以直接运行初始化脚本：

**Windows:**
```bash
cd backend
python init_achievements.py
```

**Linux/Mac:**
```bash
cd backend
python init_achievements.py
```

## 触发机制

### 课程设计成就触发

在 `backend/routers/course_design_router.py` 中，课程设计创建成功后会触发：

```python
await trigger_achievement_check(
    db,
    current_user.id,
    AchievementService.EVENT_MATERIAL_GENERATED
)
```

### 诗词意境图像成就触发

在 `backend/image_generation_tasks.py` 或相关路由中，图像生成成功后会触发：

```python
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_IMAGE_GENERATED
)
```

### 测验创建成就触发

在 `backend/routers/quizzes_router.py` 中，测验创建成功后会触发：

```python
await trigger_achievement_check(
    db,
    current_user.id,
    AchievementService.EVENT_QUIZ_CREATED
)
```

## 追溯解锁

对于已经创建了课程设计、图像或测验的用户，需要执行追溯解锁来补发成就。

### 使用管理员 API

管理员可以通过以下 API 端点触发追溯解锁：

1. **为所有用户追溯解锁所有成就:**
   ```
   POST /api/achievements/admin/retroactive-unlock
   ```

2. **为特定用户追溯解锁:**
   ```
   POST /api/achievements/admin/retroactive-unlock/{user_id}
   ```

3. **为所有符合条件的用户解锁特定成就:**
   ```
   POST /api/achievements/admin/unlock-achievement/{achievement_id}
   ```

### 使用追溯解锁服务

也可以直接使用 Python 脚本：

```python
from database import SessionLocal
from retroactive_unlock_service import RetroactiveUnlockService

db = SessionLocal()
try:
    service = RetroactiveUnlockService(db)
    result = await service.unlock_all_users()
    print(f"Unlocked {result['total_unlocked']} achievements for {result['processed_users']} users")
finally:
    db.close()
```

## 验证

### 检查成就是否已添加

```python
from database import SessionLocal
from models import Achievement

db = SessionLocal()
try:
    # 检查新成就
    new_achievement_names = [
        "课程设计新手", "课程设计师", "课程设计大师",
        "意境画师", "艺术创作者", "意境大师", "艺术宗师",
        "出题新手", "出题达人", "出题专家", "出题大师"
    ]
    
    for name in new_achievement_names:
        achievement = db.query(Achievement).filter(Achievement.name == name).first()
        if achievement:
            print(f"✓ {name} - {achievement.points} 积分")
        else:
            print(f"✗ {name} - 未找到")
finally:
    db.close()
```

### 测试成就触发

1. **测试课程设计成就:**
   - 创建一个课程设计
   - 检查是否解锁"课程设计新手"成就

2. **测试图像生成成就:**
   - 生成一张诗词意境图像
   - 检查是否解锁"意境画师"成就

3. **测试测验创建成就:**
   - 创建一个测验
   - 检查是否解锁"出题新手"成就

## 注意事项

1. **事件类型重叠**: "课程设计新手"等成就与"教学新手"等成就使用相同的 `material_generated` 事件类型。这意味着创建任何教学材料（包括课程设计）都会同时检查这两组成就。

2. **进度追踪**: 所有新成就都支持进度追踪。用户可以在成就列表中看到当前进度（例如：已创建 5/10 个测验）。

3. **WebSocket 通知**: 当成就解锁或进度更新时，系统会通过 WebSocket 实时通知用户。

4. **错误处理**: 成就检查失败不会影响主业务流程。所有错误都会被记录到日志中。

## 相关文件

- `backend/init_achievements.py` - 成就初始化脚本（包含所有成就定义）
- `backend/update_achievements.py` - 成就更新脚本（仅包含新增成就）
- `backend/achievement_service.py` - 成就服务（处理成就检查和解锁）
- `backend/retroactive_unlock_service.py` - 追溯解锁服务
- `backend/routers/achievements_router.py` - 成就 API 路由

## 下一步

1. 运行更新脚本添加新成就到数据库
2. 确保相关模块已集成成就触发机制（任务 4-7）
3. 执行追溯解锁为现有用户补发成就
4. 在前端实现成就展示和通知功能（任务 9-13）
