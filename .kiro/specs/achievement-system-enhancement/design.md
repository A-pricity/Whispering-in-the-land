# 成就系统增强 - 设计文档

## 概述

本文档描述了成就系统增强功能的技术设计。该设计旨在解决当前成就系统的三个主要问题：
1. 模块集成不完整
2. 缺少进度可视化
3. 缺少追溯解锁机制

设计遵循现有的成就系统架构，在 `achievement_service.py` 的基础上进行扩展和优化。

## 架构

### 系统组件

```
┌─────────────────────────────────────────────────────────────┐
│                        前端层                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ 成就列表页面  │  │ 成就详情页面  │  │ 成就通知组件  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                           │                                  │
│                  ┌────────▼────────┐                         │
│                  │ achievements.js │                         │
│                  │   (Pinia Store) │                         │
│                  └────────┬────────┘                         │
└───────────────────────────┼──────────────────────────────────┘
                            │
                   ┌────────▼────────┐
                   │   WebSocket     │
                   │   Connection    │
                   └────────┬────────┘
                            │
┌───────────────────────────┼──────────────────────────────────┐
│                        后端层                                 │
│                  ┌────────▼────────┐                         │
│                  │ achievements_   │                         │
│                  │    router.py    │                         │
│                  └────────┬────────┘                         │
│                           │                                  │
│         ┌─────────────────┼─────────────────┐               │
│         │                 │                 │               │
│  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐        │
│  │ Achievement │  │  WebSocket  │  │  Retroactive│        │
│  │   Service   │  │   Manager   │  │   Unlock    │        │
│  └──────┬──────┘  └─────────────┘  │   Service   │        │
│         │                           └──────┬──────┘        │
│         │                                  │               │
│  ┌──────▼──────────────────────────────────▼──────┐       │
│  │              数据库层                            │       │
│  │  ┌──────────┐  ┌──────────────┐  ┌──────────┐ │       │
│  │  │Achievement│  │UserAchievement│  │  User   │ │       │
│  │  └──────────┘  └──────────────┘  └──────────┘ │       │
│  └──────────────────────────────────────────────────┘       │
│                                                              │
│  ┌──────────────────────────────────────────────────┐       │
│  │           事件触发点（各业务模块）                 │       │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐       │       │
│  │  │ Quiz     │  │ Material │  │ Poetry   │  ...  │       │
│  │  │ Router   │  │ Tasks    │  │ Router   │       │       │
│  │  └──────────┘  └──────────┘  └──────────┘       │       │
│  └──────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### 数据流

1. **成就触发流程**:
   ```
   用户操作 → 业务模块 → trigger_achievement_check() 
   → AchievementService.check_and_unlock_achievements()
   → 检查条件 → 更新进度/解锁成就 → WebSocket通知前端
   ```

2. **进度查询流程**:
   ```
   前端请求 → achievements_router → AchievementService.get_user_achievements()
   → 查询数据库 → 返回成就列表（含进度）
   ```

3. **追溯解锁流程**:
   ```
   管理员触发 → RetroactiveUnlockService.unlock_all_users()
   → 遍历用户 → 检查所有成就条件 → 批量解锁 → WebSocket通知
   ```

## 组件和接口

### 1. 后端服务增强

#### 1.1 AchievementService 扩展

在现有 `achievement_service.py` 基础上添加以下方法：

```python
class AchievementService:
    # 现有方法保持不变...
    
    def get_achievement_progress_detail(self, user_id: UUID, achievement_id: UUID) -> Dict[str, Any]:
        """
        获取成就进度详情
        
        Returns:
            {
                'achievement_id': UUID,
                'achievement_name': str,
                'progress': int,  # 0-100
                'current_value': int,
                'target_value': int,
                'is_unlocked': bool
            }
        """
        pass
    
    def get_achievements_by_category(self, user_id: UUID) -> Dict[str, List[Dict]]:
        """
        按类别获取成就
        
        Returns:
            {
                'learning': [...],  # 学习类成就
                'teaching': [...],  # 教学类成就
                'poetry': [...]     # 诗词类成就
            }
        """
        pass
    
    async def check_single_achievement(self, user_id: UUID, achievement_id: UUID) -> bool:
        """
        检查单个成就是否应该解锁
        用于追溯解锁
        
        Returns:
            True if unlocked, False otherwise
        """
        pass
```

#### 1.2 RetroactiveUnlockService（新增）

创建新的服务类 `retroactive_unlock_service.py`：

```python
class RetroactiveUnlockService:
    """追溯解锁服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.achievement_service = AchievementService(db)
    
    async def unlock_for_user(self, user_id: UUID) -> Dict[str, Any]:
        """
        为单个用户追溯解锁成就
        
        Returns:
            {
                'user_id': UUID,
                'checked_count': int,
                'unlocked_count': int,
                'unlocked_achievements': List[str]
            }
        """
        pass
    
    async def unlock_all_users(self) -> Dict[str, Any]:
        """
        为所有用户追溯解锁成就
        
        Returns:
            {
                'total_users': int,
                'processed_users': int,
                'total_unlocked': int,
                'details': List[Dict]
            }
        """
        pass
    
    async def unlock_specific_achievement(self, achievement_id: UUID) -> Dict[str, Any]:
        """
        为所有符合条件的用户解锁特定成就
        用于新增成就后的批量解锁
        
        Returns:
            {
                'achievement_id': UUID,
                'achievement_name': str,
                'unlocked_count': int,
                'user_ids': List[UUID]
            }
        """
        pass
```

### 2. API 路由扩展

在 `achievements_router.py` 中添加新的端点：

```python
# 用户端点
@router.get("/progress/{achievement_id}")
async def get_achievement_progress(achievement_id: UUID, ...):
    """获取特定成就的进度详情"""
    pass

@router.get("/by-category")
async def get_achievements_by_category(...):
    """按类别获取成就"""
    pass

# 管理员端点
@router.post("/admin/retroactive-unlock")
@require_role(UserRole.ADMIN)
async def trigger_retroactive_unlock(...):
    """触发追溯解锁（所有用户）"""
    pass

@router.post("/admin/retroactive-unlock/{user_id}")
@require_role(UserRole.ADMIN)
async def trigger_user_retroactive_unlock(user_id: UUID, ...):
    """为特定用户触发追溯解锁"""
    pass

@router.post("/admin/unlock-achievement/{achievement_id}")
@require_role(UserRole.ADMIN)
async def unlock_achievement_for_all(achievement_id: UUID, ...):
    """为所有符合条件的用户解锁特定成就"""
    pass

@router.get("/admin/health-check")
@require_role(UserRole.ADMIN)
async def achievement_system_health_check(...):
    """成就系统健康检查"""
    pass
```

### 3. 模块集成点

需要在以下模块中添加成就触发：

#### 3.1 课程设计模块
文件: `backend/routers/course_design_router.py`

```python
from achievement_service import trigger_achievement_check, AchievementService

@router.post("/course-designs")
async def create_course_design(...):
    # 创建课程设计逻辑...
    
    # 触发成就检查
    await trigger_achievement_check(
        db,
        current_user.id,
        AchievementService.EVENT_MATERIAL_GENERATED
    )
```

#### 3.2 教学大纲模块
文件: `backend/routers/syllabi_router.py` 或相关任务文件

```python
# 在大纲分析完成后
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_MATERIAL_GENERATED
)
```

#### 3.3 诗词意境图像模块
文件: `backend/routers/poetry_images_router.py` 或 `backend/image_generation_tasks.py`

新增成就事件类型：
```python
# 在 AchievementService 中添加
EVENT_IMAGE_GENERATED = "image_generated"
```

在图像生成成功后触发：
```python
await trigger_achievement_check(
    db,
    user_id,
    AchievementService.EVENT_IMAGE_GENERATED
)
```

#### 3.4 测验创建模块
文件: `backend/routers/quizzes_router.py`

```python
@router.post("/quizzes")
async def create_quiz(...):
    # 创建测验逻辑...
    
    # 触发成就检查（教师创建测验）
    await trigger_achievement_check(
        db,
        current_user.id,
        AchievementService.EVENT_QUIZ_CREATED
    )
```

### 4. 前端组件设计

#### 4.1 成就列表组件增强

文件: `frontend/src/views/Achievements.vue`

新增功能：
- 进度条显示（使用 Element Plus Progress 组件）
- 类别筛选（全部/学习/教学/诗词）
- 状态筛选（全部/已解锁/未解锁/进行中）
- 成就卡片显示当前值/目标值

```vue
<template>
  <div class="achievements-page">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-value">{{ stats.unlocked_count }}</div>
            <div class="stat-label">已解锁</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-value">{{ stats.total_points }}</div>
            <div class="stat-label">总积分</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-value">{{ stats.completion_rate }}%</div>
            <div class="stat-label">完成率</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-value">{{ inProgressCount }}</div>
            <div class="stat-label">进行中</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选器 -->
    <el-card class="filter-card">
      <el-radio-group v-model="statusFilter">
        <el-radio-button label="all">全部</el-radio-button>
        <el-radio-button label="unlocked">已解锁</el-radio-button>
        <el-radio-button label="locked">未解锁</el-radio-button>
        <el-radio-button label="in-progress">进行中</el-radio-button>
      </el-radio-group>
      
      <el-radio-group v-model="categoryFilter" style="margin-left: 20px">
        <el-radio-button label="all">全部类别</el-radio-button>
        <el-radio-button label="learning">学习</el-radio-button>
        <el-radio-button label="teaching">教学</el-radio-button>
        <el-radio-button label="poetry">诗词</el-radio-button>
      </el-radio-group>
    </el-card>

    <!-- 成就列表 -->
    <el-row :gutter="20" class="achievements-grid">
      <el-col 
        v-for="achievement in filteredAchievements" 
        :key="achievement.id"
        :span="8"
      >
        <el-card 
          class="achievement-card"
          :class="{ 'unlocked': achievement.is_unlocked }"
        >
          <div class="achievement-icon">
            <img 
              v-if="achievement.icon_url" 
              :src="achievement.icon_url" 
              alt="icon"
            />
            <el-icon v-else :size="48">
              <Trophy />
            </el-icon>
          </div>
          
          <div class="achievement-info">
            <h3>{{ achievement.name }}</h3>
            <p>{{ achievement.description }}</p>
            
            <!-- 进度显示 -->
            <div v-if="!achievement.is_unlocked" class="progress-section">
              <el-progress 
                :percentage="achievement.progress" 
                :status="achievement.progress === 100 ? 'success' : ''"
              />
              <div class="progress-text">
                {{ achievement.current_value || 0 }} / {{ achievement.target_value || '?' }}
              </div>
            </div>
            
            <!-- 已解锁标记 -->
            <div v-else class="unlocked-badge">
              <el-tag type="success">已解锁</el-tag>
              <span class="unlock-time">
                {{ formatDate(achievement.unlocked_at) }}
              </span>
            </div>
            
            <div class="achievement-points">
              <el-icon><Star /></el-icon>
              {{ achievement.points }} 积分
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>
```

#### 4.2 成就解锁动画组件

文件: `frontend/src/components/AchievementUnlockAnimation.vue`

```vue
<template>
  <el-dialog
    v-model="visible"
    :show-close="false"
    :close-on-click-modal="false"
    width="500px"
    class="achievement-unlock-dialog"
    @closed="handleClosed"
  >
    <div class="unlock-animation">
      <div class="fireworks"></div>
      <div class="achievement-showcase">
        <div class="icon-container">
          <img 
            v-if="achievement?.icon_url" 
            :src="achievement.icon_url" 
            alt="achievement"
          />
          <el-icon v-else :size="80">
            <Trophy />
          </el-icon>
        </div>
        <h2>🎉 成就解锁！</h2>
        <h3>{{ achievement?.name }}</h3>
        <p>{{ achievement?.description }}</p>
        <div class="points">
          <el-icon><Star /></el-icon>
          +{{ achievement?.points }} 积分
        </div>
      </div>
      <el-button type="primary" @click="close">太棒了！</el-button>
    </div>
  </el-dialog>
</template>

<style scoped>
.unlock-animation {
  text-align: center;
  padding: 20px;
}

.fireworks {
  /* CSS 动画效果 */
  animation: fireworks 1s ease-out;
}

@keyframes fireworks {
  0% { opacity: 0; transform: scale(0.5); }
  50% { opacity: 1; transform: scale(1.2); }
  100% { opacity: 1; transform: scale(1); }
}

.achievement-showcase {
  animation: slideIn 0.5s ease-out;
}

@keyframes slideIn {
  from { transform: translateY(-50px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
</style>
```

#### 4.3 Pinia Store 增强

在现有 `achievements.js` 基础上添加：

```javascript
// 按类别获取成就
async function fetchAchievementsByCategory() {
  try {
    const response = await api.get('/achievements/by-category')
    return { success: true, data: response.data }
  } catch (error) {
    return {
      success: false,
      message: error.response?.data?.detail || '获取成就分类失败'
    }
  }
}

// 获取成就进度详情
async function fetchAchievementProgress(achievementId) {
  try {
    const response = await api.get(`/achievements/progress/${achievementId}`)
    return { success: true, data: response.data }
  } catch (error) {
    return {
      success: false,
      message: error.response?.data?.detail || '获取成就进度失败'
    }
  }
}

// 计算进行中的成就数量
const inProgressCount = computed(() => 
  achievements.value.filter(a => !a.is_unlocked && a.progress > 0).length
)
```

### 5. WebSocket 消息处理

在 `websocket_manager.py` 中确保支持成就相关消息：

```python
# 消息类型
MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED = "achievement_unlocked"
MESSAGE_TYPE_ACHIEVEMENT_PROGRESS = "achievement_progress"

# 在前端 WebSocket 连接中处理
# frontend/src/utils/websocket.js
function handleMessage(data) {
  if (data.type === 'achievement_unlocked') {
    achievementsStore.handleAchievementUnlocked(data)
  } else if (data.type === 'achievement_progress') {
    achievementsStore.handleProgressUpdate(data)
  }
}
```

## 数据模型

### 现有模型（保持不变）

- `Achievement`: 成就定义表
- `UserAchievement`: 用户成就表

### 扩展字段说明

`UserAchievement` 表中的 `progress` 字段：
- 类型: Integer (0-100)
- 含义: 成就完成进度百分比
- 0: 未开始
- 1-99: 进行中
- 100: 已完成/已解锁

### 成就类别映射

通过 `trigger_condition.event_type` 确定成就类别：

```python
ACHIEVEMENT_CATEGORIES = {
    'learning': [
        'quiz_completed',
        'high_score',
        'perfect_score',
        'consecutive_days'
    ],
    'teaching': [
        'material_generated',
        'exercise_generated',
        'quiz_created',
        'course_design_created'
    ],
    'poetry': [
        'poetry_added',
        'image_generated'
    ]
}
```

## 错误处理

### 1. 成就检查失败

```python
try:
    await trigger_achievement_check(db, user_id, event_type)
except Exception as e:
    logger.error(f"Achievement check failed for user {user_id}: {e}")
    # 不影响主业务流程，仅记录日志
```

### 2. WebSocket 推送失败

```python
try:
    await manager.send_personal_message(notification, str(user_id))
except Exception as e:
    logger.warning(f"Failed to send achievement notification to user {user_id}: {e}")
    # 用户仍可通过刷新页面看到成就
```

### 3. 追溯解锁失败

```python
try:
    result = await retroactive_service.unlock_for_user(user_id)
except Exception as e:
    logger.error(f"Retroactive unlock failed for user {user_id}: {e}")
    # 返回错误信息给管理员
    return {
        'success': False,
        'user_id': user_id,
        'error': str(e)
    }
```

## 测试策略

### 1. 单元测试

测试文件: `backend/test_achievement_enhancement.py`

测试用例：
- `test_achievement_progress_calculation`: 测试进度计算
- `test_retroactive_unlock_single_user`: 测试单用户追溯解锁
- `test_retroactive_unlock_all_users`: 测试批量追溯解锁
- `test_achievement_category_mapping`: 测试类别映射
- `test_module_integration`: 测试模块集成

### 2. 集成测试

测试场景：
1. 用户完成操作 → 成就自动解锁 → WebSocket 通知
2. 用户查看成就列表 → 显示正确的进度
3. 管理员触发追溯解锁 → 批量解锁成就
4. 新增成就 → 为符合条件的用户解锁

### 3. 前端测试

测试用例：
- 成就列表渲染
- 进度条显示
- 筛选功能
- 解锁动画
- WebSocket 消息处理

## 性能考虑

### 1. 批量操作优化

追溯解锁时使用批量查询和批量插入：

```python
# 批量查询用户数据
users = db.query(User).options(
    joinedload(User.quiz_records),
    joinedload(User.teaching_materials),
    # ...
).all()

# 批量插入成就记录
db.bulk_insert_mappings(UserAchievement, achievement_records)
db.commit()
```

### 2. 缓存策略

对于频繁查询的成就定义，使用缓存：

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_achievement_definitions():
    return db.query(Achievement).all()
```

### 3. 异步处理

成就检查不阻塞主业务流程：

```python
# 使用后台任务
from fastapi import BackgroundTasks

@router.post("/quizzes")
async def create_quiz(
    background_tasks: BackgroundTasks,
    ...
):
    # 主业务逻辑
    quiz = create_quiz_logic()
    
    # 后台检查成就
    background_tasks.add_task(
        trigger_achievement_check,
        db, user_id, event_type
    )
    
    return quiz
```

## 安全考虑

### 1. 权限控制

- 追溯解锁功能仅限管理员
- 用户只能查看自己的成就
- 成就定义的增删改仅限管理员

### 2. 数据验证

```python
# 验证触发条件格式
def validate_trigger_condition(condition: Dict[str, Any]):
    if 'event_type' not in condition:
        raise ValueError("Missing event_type in trigger_condition")
    
    if condition.get('threshold') and condition['threshold'] < 0:
        raise ValueError("Threshold must be non-negative")
```

### 3. 防止重复解锁

```python
# 检查是否已解锁
existing = db.query(UserAchievement).filter(
    UserAchievement.user_id == user_id,
    UserAchievement.achievement_id == achievement_id,
    UserAchievement.progress == 100
).first()

if existing:
    return  # 已解锁，跳过
```

## 部署注意事项

### 1. 数据库迁移

无需修改现有表结构，但需要：
- 为现有 `UserAchievement` 记录填充 `progress` 字段（默认 100）
- 添加新的成就定义（图像生成、课程设计等）

### 2. 配置更新

在 `.env` 中添加：
```
# 成就系统配置
ACHIEVEMENT_CACHE_TTL=3600
ACHIEVEMENT_BATCH_SIZE=100
```

### 3. 监控指标

- 成就检查失败率
- 追溯解锁执行时间
- WebSocket 推送成功率
- 成就解锁延迟

## 未来扩展

### 1. 成就徽章系统

为特殊成就添加徽章，显示在用户个人资料中。

### 2. 成就排行榜

按积分或解锁数量排名用户。

### 3. 成就分享

允许用户分享已解锁的成就到社交媒体。

### 4. 动态成就

根据用户行为动态生成个性化成就。
