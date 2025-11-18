# 成就系统使用指南

## 概述

成就系统为平台用户提供游戏化的激励机制，通过完成特定行为解锁成就，增加用户参与度和平台趣味性。

## 功能特性

### 1. 成就定义与管理
- 管理员可以创建、编辑和删除成就
- 每个成就包含名称、描述、图标、触发条件和积分
- 触发条件以JSON格式存储，支持灵活配置

### 2. 自动解锁机制
- 系统自动检测用户行为并触发成就检查
- 支持的事件类型：
  - `quiz_completed`: 完成测验
  - `high_score`: 获得高分（90分以上）
  - `perfect_score`: 获得满分
  - `material_generated`: 生成教学材料
  - `exercise_generated`: 生成练习题
  - `poetry_added`: 添加诗词

### 3. 进度跟踪
- 实时跟踪用户完成成就的进度
- 支持百分比进度显示
- 通过WebSocket实时推送进度更新

### 4. 实时通知
- 成就解锁时通过WebSocket推送通知
- 包含成就详情和获得的积分
- 前端可展示动画效果

## API接口

### 用户接口

#### 1. 获取成就列表
```http
GET /api/v1/achievements?include_locked=true
Authorization: Bearer {token}
```

**响应示例：**
```json
[
  {
    "id": "uuid",
    "name": "初出茅庐",
    "description": "完成第一次测验",
    "icon_url": null,
    "points": 10,
    "is_unlocked": true,
    "unlocked_at": "2024-01-01T12:00:00Z",
    "progress": 100,
    "current_value": 1,
    "target_value": 1
  },
  {
    "id": "uuid",
    "name": "勤学苦练",
    "description": "完成10次测验",
    "icon_url": null,
    "points": 50,
    "is_unlocked": false,
    "unlocked_at": null,
    "progress": 50,
    "current_value": 5,
    "target_value": 10
  }
]
```

#### 2. 获取成就统计
```http
GET /api/v1/achievements/stats
Authorization: Bearer {token}
```

**响应示例：**
```json
{
  "total_achievements": 14,
  "unlocked_count": 5,
  "locked_count": 9,
  "total_points": 150,
  "completion_rate": 35.71,
  "in_progress_count": 3
}
```

#### 3. 获取成就进度详情（新增）
```http
GET /api/v1/achievements/progress/{achievement_id}
Authorization: Bearer {token}
```

**响应示例：**
```json
{
  "achievement_id": "uuid",
  "achievement_name": "勤学苦练",
  "progress": 50,
  "current_value": 5,
  "target_value": 10,
  "is_unlocked": false
}
```

#### 4. 按类别获取成就（新增）
```http
GET /api/v1/achievements/by-category
Authorization: Bearer {token}
```

**响应示例：**
```json
{
  "learning": [
    {
      "id": "uuid",
      "name": "初出茅庐",
      "description": "完成第一次测验",
      "icon_url": null,
      "points": 10,
      "is_unlocked": true,
      "progress": 100
    }
  ],
  "teaching": [
    {
      "id": "uuid",
      "name": "教学新手",
      "description": "生成第一份教学材料",
      "icon_url": null,
      "points": 10,
      "is_unlocked": false,
      "progress": 0
    }
  ],
  "poetry": [
    {
      "id": "uuid",
      "name": "诗词收藏家",
      "description": "添加10首诗词",
      "icon_url": null,
      "points": 50,
      "is_unlocked": false,
      "progress": 30
    }
  ]
}
```

#### 5. 获取已解锁成就
```http
GET /api/v1/achievements/unlocked
Authorization: Bearer {token}
```

#### 6. 获取成就详情
```http
GET /api/v1/achievements/{achievement_id}
Authorization: Bearer {token}
```

### 管理员接口

#### 1. 创建成就
```http
POST /api/v1/achievements
Authorization: Bearer {admin_token}
Content-Type: application/json

{
  "name": "新成就",
  "description": "完成特定任务",
  "icon_url": "https://example.com/icon.png",
  "trigger_condition": {
    "event_type": "quiz_completed",
    "threshold": 5
  },
  "points": 25
}
```

#### 2. 更新成就
```http
PUT /api/v1/achievements/{achievement_id}
Authorization: Bearer {admin_token}
Content-Type: application/json

{
  "name": "更新后的名称",
  "points": 30
}
```

#### 3. 删除成就
```http
DELETE /api/v1/achievements/{achievement_id}
Authorization: Bearer {admin_token}
```

#### 4. 获取所有成就定义
```http
GET /api/v1/achievements/admin/all
Authorization: Bearer {admin_token}
```

#### 5. 追溯解锁所有用户（新增）
```http
POST /api/v1/achievements/admin/retroactive-unlock
Authorization: Bearer {admin_token}
```

**响应示例：**
```json
{
  "total_users": 50,
  "processed_users": 50,
  "total_unlocked": 125,
  "details": [
    {
      "user_id": "uuid",
      "username": "teacher1",
      "unlocked_count": 3,
      "unlocked_achievements": ["课程设计新手", "意境画师", "出题达人"]
    }
  ]
}
```

#### 6. 追溯解锁特定用户（新增）
```http
POST /api/v1/achievements/admin/retroactive-unlock/{user_id}
Authorization: Bearer {admin_token}
```

**响应示例：**
```json
{
  "user_id": "uuid",
  "checked_count": 14,
  "unlocked_count": 3,
  "unlocked_achievements": ["初出茅庐", "教学新手", "诗词收藏家"]
}
```

#### 7. 解锁特定成就（新增）
```http
POST /api/v1/achievements/admin/unlock-achievement/{achievement_id}
Authorization: Bearer {admin_token}
```

**响应示例：**
```json
{
  "achievement_id": "uuid",
  "achievement_name": "课程设计新手",
  "unlocked_count": 15,
  "user_ids": ["uuid1", "uuid2", "uuid3"]
}
```

#### 8. 系统健康检查（新增）
```http
GET /api/v1/achievements/admin/health-check
Authorization: Bearer {admin_token}
```

**响应示例：**
```json
{
  "status": "healthy",
  "total_achievements": 14,
  "total_users": 50,
  "total_unlocked": 250,
  "average_completion_rate": 42.5,
  "recent_unlocks": 15
}
```

## WebSocket通知

### 连接WebSocket
```javascript
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}?token=${jwtToken}`);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'achievement_unlocked') {
    // 显示成就解锁动画
    showAchievementNotification(data);
  } else if (data.type === 'achievement_progress') {
    // 更新成就进度
    updateAchievementProgress(data);
  }
};
```

### 成就解锁通知
```json
{
  "type": "achievement_unlocked",
  "achievement_id": "uuid",
  "achievement_name": "初出茅庐",
  "achievement_description": "完成第一次测验",
  "achievement_icon_url": null,
  "points": 10,
  "unlocked_at": "2024-01-01T12:00:00Z"
}
```

### 进度更新通知（新增）
```json
{
  "type": "achievement_progress",
  "achievement_id": "uuid",
  "achievement_name": "勤学苦练",
  "progress": 50,
  "current_value": 5,
  "target_value": 10
}
```

**说明**: 当用户完成相关操作但未完全解锁成就时，系统会推送进度更新通知，前端可以实时更新进度条显示。

## 触发条件配置

### 基本格式
```json
{
  "event_type": "事件类型",
  "threshold": 阈值（可选）,
  "target_value": 目标值（可选）
}
```

### 示例配置

#### 1. 完成N次测验
```json
{
  "event_type": "quiz_completed",
  "threshold": 10
}
```

#### 2. 获得高分
```json
{
  "event_type": "high_score",
  "target_value": 90
}
```

#### 3. 获得N次满分
```json
{
  "event_type": "perfect_score",
  "threshold": 5
}
```

#### 4. 生成N份教学材料
```json
{
  "event_type": "material_generated",
  "threshold": 50
}
```

#### 5. 生成N道练习题
```json
{
  "event_type": "exercise_generated",
  "threshold": 100
}
```

#### 6. 添加N首诗词
```json
{
  "event_type": "poetry_added",
  "threshold": 10
}
```

#### 7. 创建N个课程设计（新增）
```json
{
  "event_type": "course_design_created",
  "threshold": 20
}
```

#### 8. 创建N个测验（新增）
```json
{
  "event_type": "quiz_created",
  "threshold": 10
}
```

#### 9. 生成N张诗词意境图像（新增）
```json
{
  "event_type": "image_generated",
  "threshold": 50
}
```

## 集成到业务流程

### 在代码中触发成就检查

```python
from achievement_service import trigger_achievement_check, AchievementService

# 在测验提交后
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_QUIZ_COMPLETED,
    {"score": quiz_record.score}
)

# 在教学材料生成后
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_MATERIAL_GENERATED,
    {"material_type": material_type}
)

# 在诗词添加后
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_POETRY_ADDED,
    {"poetry_title": poetry.title}
)
```

### 在Celery任务中触发

```python
import asyncio
from achievement_service import trigger_achievement_check, AchievementService

# 在同步任务中运行异步函数
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
loop.run_until_complete(
    trigger_achievement_check(
        db,
        user_uuid,
        AchievementService.EVENT_MATERIAL_GENERATED,
        {"material_type": material_type}
    )
)
loop.close()
```

## 初始化默认成就

运行初始化脚本创建默认成就：

```bash
cd backend
python init_achievements.py
```

默认成就包括：

### 学习类成就
- **初出茅庐**: 完成第一次测验（10积分）
- **勤学苦练**: 完成10次测验（50积分）
- **百炼成钢**: 完成100次测验（200积分）
- **优秀学子**: 获得一次90分以上的成绩（30积分）
- **满分达人**: 获得一次满分（50积分）
- **完美主义者**: 获得10次满分（200积分）

### 教学类成就
- **教学新手**: 生成第一份教学材料（10积分）
- **备课达人**: 生成50份教学材料（100积分）
- **资深教师**: 生成200份教学材料（300积分）
- **课程设计新手**: 创建第一个课程设计（10积分）
- **课程设计大师**: 创建20个课程设计（100积分）
- **出题达人**: 创建10个测验（50积分）
- **题库建设者**: 生成100道练习题（100积分）
- **题库大师**: 生成500道练习题（300积分）

### 诗词类成就
- **诗词收藏家**: 添加10首诗词（50积分）
- **诗词博学者**: 添加50首诗词（150积分）
- **诗词大师**: 添加200首诗词（500积分）
- **意境画师**: 生成第一张诗词意境图像（10积分）
- **艺术创作者**: 生成50张诗词意境图像（100积分）

## 前端集成建议

### 1. 成就中心页面
- 展示所有成就（已解锁和未解锁）
- 显示解锁进度条
- 展示总积分和完成率

### 2. 成就解锁动画
- 监听WebSocket的`achievement_unlocked`消息
- 显示弹窗或Toast通知
- 播放动画效果和音效

### 3. 进度提示
- 在相关操作页面显示接近解锁的成就
- 鼓励用户完成更多任务

### 4. 用户资料页
- 展示用户的成就徽章
- 显示总积分排名（如果实现排行榜）

## 新增功能说明

### 1. 成就进度追踪
系统现在支持实时追踪成就完成进度：
- 显示当前值和目标值（如：5/10）
- 显示进度百分比（0-100%）
- 通过WebSocket实时推送进度更新

### 2. 按类别获取成就
成就按以下类别分组：
- **learning**: 学习类成就（测验、成绩相关）
- **teaching**: 教学类成就（教学材料、课程设计、测验创建）
- **poetry**: 诗词类成就（诗词收藏、意境图像）

### 3. 追溯解锁机制
管理员可以为已满足条件但未解锁的用户补发成就：
- 批量为所有用户追溯解锁
- 为特定用户追溯解锁
- 为特定成就批量解锁

### 4. 模块集成增强
新增以下模块的成就触发：
- 课程设计创建
- 测验创建
- 诗词意境图像生成

## 扩展建议

### 1. 添加新的事件类型
在`AchievementService`类中添加新的事件常量和检查逻辑：

```python
class AchievementService:
    EVENT_NEW_TYPE = "new_event_type"
    
    async def _check_condition(self, user_id, condition, event_data):
        # 添加新的事件类型处理逻辑
        elif event_type == self.EVENT_NEW_TYPE:
            # 实现检查逻辑
            pass
```

### 2. 实现成就排行榜
- 统计用户总积分
- 按积分排序展示排行榜
- 添加时间范围筛选（本周、本月等）

### 3. 成就奖励
- 解锁成就后给予虚拟奖励
- 特殊成就解锁特殊功能或权限

### 4. 成就徽章系统
- 为特殊成就添加徽章
- 在用户个人资料中显示徽章

## 注意事项

1. **性能考虑**: 成就检查是异步执行的，不会阻塞主业务流程
2. **错误处理**: 成就检查失败不会影响主业务逻辑
3. **数据一致性**: 使用数据库事务确保成就解锁的原子性
4. **WebSocket连接**: 确保用户建立WebSocket连接才能接收实时通知
5. **权限控制**: 只有管理员可以管理成就定义

## 故障排查

### 成就未解锁
1. 检查触发条件配置是否正确
2. 查看日志确认成就检查是否被触发
3. 验证用户行为是否满足触发条件

### WebSocket通知未收到
1. 确认用户已建立WebSocket连接
2. 检查Redis连接是否正常
3. 查看WebSocket连接日志

### 进度不更新
1. 检查数据库中的UserAchievement记录
2. 确认事件触发时传递了正确的event_data
3. 查看achievement_service日志

## 相关文件

- `backend/models.py`: Achievement和UserAchievement模型定义
- `backend/schemas_achievements.py`: 成就相关的Pydantic模式
- `backend/achievement_service.py`: 成就业务逻辑服务
- `backend/retroactive_unlock_service.py`: 追溯解锁服务（新增）
- `backend/routers/achievements_router.py`: 成就API路由
- `backend/init_achievements.py`: 默认成就初始化脚本
- `backend/websocket_manager.py`: WebSocket连接管理

## 相关文档

- [成就系统管理员操作指南](../docs/ACHIEVEMENT_ADMIN_GUIDE.md): 管理员功能详细说明
- [成就系统配置指南](../docs/ACHIEVEMENT_CONFIGURATION_GUIDE.md): 系统配置和部署说明
- [API文档](../docs/API_DOCUMENTATION.md): 完整的API接口文档
- [教师端使用手册](../docs/USER_MANUAL_TEACHER.md): 教师用户使用说明
