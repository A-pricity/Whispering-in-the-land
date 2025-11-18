# 成就类别统计功能

## 概述

成就类别统计功能为用户提供了按类别（学习、教学、诗词等）查看成就进度的能力，帮助用户更好地了解自己在不同领域的成就完成情况。

## 功能特性

### 1. 后端功能

#### 新增方法

在 `AchievementService` 类中添加了 `get_category_stats()` 方法：

```python
def get_category_stats(self, user_id: UUID) -> Dict[str, Any]:
    """
    获取各类别成就统计
    
    Returns:
        {
            'learning': {
                'total': int,              # 该类别总成就数
                'unlocked': int,           # 已解锁数量
                'in_progress': int,        # 进行中数量
                'completion_rate': float,  # 完成率（百分比）
                'total_points': int,       # 该类别总积分
                'earned_points': int       # 已获得积分
            },
            'teaching': {...},
            'poetry': {...},
            'other': {...}
        }
    """
```

#### 成就类别映射

系统根据成就的 `trigger_condition.event_type` 自动分类：

- **学习类 (learning)**:
  - `quiz_completed` - 完成测验
  - `high_score` - 高分成就
  - `perfect_score` - 满分成就
  - `consecutive_days` - 连续学习

- **教学类 (teaching)**:
  - `material_generated` - 生成教学材料
  - `exercise_generated` - 生成练习题
  - `quiz_created` - 创建测验

- **诗词类 (poetry)**:
  - `poetry_added` - 添加诗词
  - `image_generated` - 生成意境图

- **其他类 (other)**:
  - 不属于以上类别的成就

#### 新增API端点

```
GET /api/v1/achievements/category-stats
```

**响应示例**:
```json
{
  "learning": {
    "total": 4,
    "unlocked": 2,
    "in_progress": 1,
    "completion_rate": 50.0,
    "total_points": 310,
    "earned_points": 150
  },
  "teaching": {
    "total": 5,
    "unlocked": 3,
    "in_progress": 0,
    "completion_rate": 60.0,
    "total_points": 510,
    "earned_points": 300
  },
  "poetry": {
    "total": 4,
    "unlocked": 1,
    "in_progress": 2,
    "completion_rate": 25.0,
    "total_points": 760,
    "earned_points": 200
  },
  "other": {
    "total": 8,
    "unlocked": 0,
    "in_progress": 0,
    "completion_rate": 0.0,
    "total_points": 410,
    "earned_points": 0
  }
}
```

### 2. 前端功能

#### Store 增强

在 `achievements.js` store 中添加：

- `categoryStats` 状态：存储类别统计数据
- `fetchCategoryStats()` 方法：获取类别统计

#### UI 组件

在成就页面 (`Achievements.vue`) 中添加了类别统计卡片：

- **可视化展示**：每个类别显示为独立卡片
- **进度条**：直观显示完成率
- **详细统计**：显示已解锁、进行中、积分等信息
- **颜色区分**：不同类别使用不同的主题色
  - 学习类：蓝色 (#409eff)
  - 教学类：绿色 (#67c23a)
  - 诗词类：橙色 (#e6a23c)
  - 其他类：灰色 (#909399)

## 使用方法

### 后端调用

```python
from achievement_service import AchievementService
from database import SessionLocal

db = SessionLocal()
service = AchievementService(db)

# 获取用户的类别统计
category_stats = service.get_category_stats(user_id)

# 访问特定类别的统计
learning_stats = category_stats['learning']
print(f"学习类完成率: {learning_stats['completion_rate']}%")
```

### 前端调用

```javascript
import { useAchievementsStore } from '@/stores/achievements'

const achievementsStore = useAchievementsStore()

// 获取类别统计
const result = await achievementsStore.fetchCategoryStats()

if (result.success) {
  // 访问类别统计数据
  const categoryStats = achievementsStore.categoryStats
  console.log('学习类统计:', categoryStats.learning)
}
```

### API 调用

```bash
# 获取类别统计
curl -X GET "http://localhost:8000/api/v1/achievements/category-stats" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 验证测试

运行验证脚本：

```bash
cd backend
python verify_category_stats.py
```

该脚本会：
1. 连接到数据库
2. 获取第一个用户的类别统计
3. 显示各类别的详细统计信息
4. 验证数据结构的完整性

## 性能考虑

- **查询优化**：一次查询获取所有成就和用户成就记录，避免N+1查询问题
- **内存效率**：使用字典映射快速查找用户成就状态
- **计算效率**：在单次遍历中完成所有类别的统计计算

## 扩展性

如需添加新的成就类别：

1. 在 `AchievementService.get_category_stats()` 中更新 `CATEGORY_MAPPING`
2. 在前端 `Achievements.vue` 中添加对应的图标和颜色
3. 在 `categoryStats` 初始状态中添加新类别

示例：

```python
# 后端
CATEGORY_MAPPING = {
    'learning': [...],
    'teaching': [...],
    'poetry': [...],
    'social': ['friend_added', 'message_sent']  # 新增社交类
}
```

```javascript
// 前端
const getCategoryIcon = (category) => {
  const icons = {
    learning: '📚',
    teaching: '👨‍🏫',
    poetry: '🎨',
    social: '👥',  // 新增
    other: '🏆'
  }
  return icons[category] || '🏆'
}
```

## 相关文件

- `backend/achievement_service.py` - 核心服务实现
- `backend/routers/achievements_router.py` - API 路由
- `frontend/src/stores/achievements.js` - 前端状态管理
- `frontend/src/views/Achievements.vue` - UI 组件
- `backend/verify_category_stats.py` - 验证脚本

## 需求追溯

该功能实现了以下需求：

- **需求 4.1**: 显示总成就数量
- **需求 4.2**: 显示已解锁成就数量
- **需求 4.3**: 显示总获得积分
- **需求 4.4**: 显示成就完成率
- **需求 4.5**: 显示各类别成就的进度

## 更新日志

- **2024-11-16**: 初始实现
  - 添加后端类别统计方法
  - 添加 API 端点
  - 实现前端 UI 展示
  - 添加验证脚本
