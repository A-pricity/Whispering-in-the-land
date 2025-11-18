# 成就系统数据库迁移指南

本指南说明如何使用迁移脚本完成成就系统增强的数据库迁移工作。

## 概述

成就系统增强需要以下数据库迁移操作：

1. **填充 progress 字段**：为现有 `UserAchievement` 记录填充 `progress` 字段
2. **添加新成就定义**：向数据库添加新的成就定义（课程设计、诗词意境图像、测验创建相关）
3. **追溯解锁**：为已满足条件但未解锁的成就进行补发

## 迁移脚本

### 1. 完整迁移脚本（推荐）

**文件**: `migrate_achievement_system.py`

这是一站式迁移脚本，按顺序执行所有三个步骤。

#### 使用方式

```bash
# Windows
cd backend
migrate_achievements.bat

# 或直接使用 Python
python migrate_achievement_system.py
```

#### 选项

```bash
# 跳过追溯解锁（仅迁移数据）
python migrate_achievement_system.py --skip-unlock

# 仅执行追溯解锁（假设已完成前两步）
python migrate_achievement_system.py --unlock-only
```

### 2. 单独迁移脚本

如果需要单独执行某个步骤，可以使用以下脚本：

#### 2.1 填充 progress 字段

**文件**: `migrate_user_achievement_progress.py`

```bash
python migrate_user_achievement_progress.py
```

**功能**：
- 为已解锁的成就（有 `unlocked_at` 时间戳）设置 `progress = 100`
- 为未解锁的成就设置 `progress = 0`（如果为 NULL）
- 验证迁移结果

#### 2.2 添加新成就定义

**文件**: `add_new_achievement_definitions.py`

```bash
python add_new_achievement_definitions.py
```

**功能**：
- 添加课程设计相关成就（3个）
- 添加诗词意境图像相关成就（4个）
- 添加测验创建相关成就（4个）
- 验证成就是否成功添加

#### 2.3 追溯解锁

**文件**: `run_retroactive_unlock.py`

```bash
# 为所有用户追溯解锁所有成就
python run_retroactive_unlock.py --all

# 为特定用户追溯解锁
python run_retroactive_unlock.py --user <user_id>

# 为所有用户解锁特定成就（按ID）
python run_retroactive_unlock.py --achievement <achievement_id>

# 为所有用户解锁特定成就（按名称）
python run_retroactive_unlock.py --achievement-name "意境画师"

# 列出所有成就
python run_retroactive_unlock.py --list-achievements

# 列出所有用户
python run_retroactive_unlock.py --list-users
```

**功能**：
- 检查用户是否满足成就条件
- 为满足条件但未解锁的成就进行补发
- 通过 WebSocket 通知用户新解锁的成就

## 迁移流程

### 推荐流程

1. **备份数据库**（重要！）
   ```bash
   # 使用 pg_dump 或其他备份工具
   pg_dump -U postgres -d poetry_platform > backup_before_migration.sql
   ```

2. **执行完整迁移**
   ```bash
   cd backend
   python migrate_achievement_system.py
   ```

3. **验证结果**
   - 检查输出日志，确认所有步骤成功
   - 检查是否有错误或警告
   - 登录应用，查看成就是否正确显示

4. **测试功能**
   - 创建课程设计，验证成就触发
   - 生成诗词意境图像，验证成就触发
   - 创建测验，验证成就触发
   - 查看成就列表，验证进度显示

### 分步流程（可选）

如果需要更细粒度的控制，可以分步执行：

```bash
# Step 1: 填充 progress 字段
python migrate_user_achievement_progress.py

# Step 2: 添加新成就定义
python add_new_achievement_definitions.py

# Step 3: 追溯解锁
python run_retroactive_unlock.py --all
```

## 输出示例

### 成功输出

```
================================================================================
Achievement System Migration
================================================================================
Start time: 2025-11-16 10:30:00
================================================================================

--------------------------------------------------------------------------------
STEP 1: Migrating UserAchievement progress field
--------------------------------------------------------------------------------

✓ Step 1 completed:
  - Total records: 150
  - Updated: 120
  - Already correct: 30
  ✓ Verification passed

--------------------------------------------------------------------------------
STEP 2: Adding new achievement definitions
--------------------------------------------------------------------------------

✓ Step 2 completed:
  - Total to add: 11
  - Added: 11
  - Already existed: 0

  New achievements added:
    - 课程设计新手
    - 课程设计师
    - 课程设计大师
    - 意境画师
    - 艺术创作者
    - 意境大师
    - 艺术宗师
    - 出题新手
    - 出题达人
    - 出题专家
    - 出题大师
  ✓ Verification passed

--------------------------------------------------------------------------------
STEP 3: Executing retroactive unlock for all users
--------------------------------------------------------------------------------

This may take a while depending on the number of users...

✓ Step 3 completed:
  - Total users: 50
  - Processed: 50
  - Failed: 0
  - Total achievements unlocked: 85

  Users with newly unlocked achievements: 25
    - teacher1: 5 achievements
    - teacher2: 3 achievements
    - student1: 2 achievements
    ...

================================================================================
Migration Summary
================================================================================
End time: 2025-11-16 10:32:15

✓ All migration steps completed successfully!

Step 1 (Progress field):
  - Updated: 120 records
Step 2 (New achievements):
  - Added: 11 achievements
Step 3 (Retroactive unlock):
  - Unlocked: 85 achievements
  - For: 25 users

================================================================================
```

## 故障排除

### 问题 1: 数据库连接失败

**错误**: `sqlalchemy.exc.OperationalError: could not connect to server`

**解决方案**:
- 检查数据库是否运行
- 检查 `.env` 文件中的数据库连接配置
- 确认数据库用户名和密码正确

### 问题 2: 虚拟环境未激活

**错误**: `ModuleNotFoundError: No module named 'sqlalchemy'`

**解决方案**:
```bash
# Windows
cd backend
venv\Scripts\activate

# Linux/Mac
cd backend
source venv/bin/activate
```

### 问题 3: 追溯解锁失败

**错误**: 部分用户追溯解锁失败

**解决方案**:
- 查看详细错误日志
- 检查用户数据是否完整
- 可以使用 `--user` 参数单独处理失败的用户
- 如果是非关键错误，可以忽略并继续

### 问题 4: 成就已存在

**警告**: `Achievement already exists: 意境画师`

**说明**: 这不是错误，表示成就已经在数据库中。脚本会跳过已存在的成就。

## 回滚

如果迁移失败或需要回滚：

1. **恢复数据库备份**
   ```bash
   psql -U postgres -d poetry_platform < backup_before_migration.sql
   ```

2. **手动清理**（如果只需要部分回滚）
   ```sql
   -- 删除新添加的成就
   DELETE FROM achievements WHERE name IN (
       '课程设计新手', '课程设计师', '课程设计大师',
       '意境画师', '艺术创作者', '意境大师', '艺术宗师',
       '出题新手', '出题达人', '出题专家', '出题大师'
   );
   
   -- 重置 progress 字段（如果需要）
   UPDATE user_achievements SET progress = NULL;
   ```

## 注意事项

1. **备份**: 在执行迁移前务必备份数据库
2. **时间**: 追溯解锁可能需要较长时间，取决于用户数量
3. **并发**: 迁移期间建议停止应用服务，避免并发问题
4. **日志**: 所有操作都会记录详细日志，便于排查问题
5. **幂等性**: 脚本可以安全地多次运行，不会重复添加数据

## 验证清单

迁移完成后，请验证以下内容：

- [ ] 所有已解锁的 `UserAchievement` 记录的 `progress = 100`
- [ ] 数据库中存在 11 个新成就定义
- [ ] 用户可以看到新解锁的成就
- [ ] 成就列表显示正确的进度
- [ ] 创建课程设计时触发成就检查
- [ ] 生成诗词意境图像时触发成就检查
- [ ] 创建测验时触发成就检查
- [ ] WebSocket 通知正常工作

## 支持

如果遇到问题，请：

1. 查看日志文件（`backend/logs/`）
2. 检查数据库状态
3. 参考本指南的故障排除部分
4. 联系开发团队

## 相关文件

- `migrate_achievement_system.py` - 完整迁移脚本
- `migrate_user_achievement_progress.py` - Progress 字段迁移
- `add_new_achievement_definitions.py` - 新成就定义添加
- `run_retroactive_unlock.py` - 追溯解锁执行
- `migrate_achievements.bat` - Windows 批处理文件
- `retroactive_unlock_service.py` - 追溯解锁服务
- `achievement_service.py` - 成就服务
- `init_achievements.py` - 成就初始化脚本
