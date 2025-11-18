# 成就系统增强部署指南
# Achievement System Enhancement Deployment Guide

## 概述 / Overview

本指南提供成就系统增强功能的完整部署流程，包括数据库迁移、追溯解锁、验证和监控。

This guide provides the complete deployment process for the achievement system enhancement, including database migration, retroactive unlock, verification, and monitoring.

## 部署前准备 / Pre-Deployment Checklist

### 1. 环境检查 / Environment Check

- [ ] 确认数据库连接正常 / Confirm database connection is working
- [ ] 确认后端服务可以正常启动 / Confirm backend service can start normally
- [ ] 确认前端服务可以正常启动 / Confirm frontend service can start normally
- [ ] 备份当前数据库 / Backup current database
- [ ] 确认有足够的磁盘空间 / Confirm sufficient disk space

### 2. 代码检查 / Code Check

- [ ] 所有代码已提交到版本控制 / All code committed to version control
- [ ] 通过代码审查 / Passed code review
- [ ] 所有测试通过 / All tests passed
- [ ] 依赖包已更新 / Dependencies updated

### 3. 备份 / Backup

```bash
# 备份数据库
# Backup database
python backup_database.py

# 备份文件
# Backup files
python backup_files.py
```

## 部署步骤 / Deployment Steps

### 步骤 1: 检查部署脚本 / Step 1: Check Deployment Script

首先，运行干运行模式检查系统状态：

First, run in dry-run mode to check system status:

```bash
cd backend
python deploy_achievement_enhancement.py --dry-run
```

或使用批处理文件（Windows）：

Or use batch file (Windows):

```bash
cd backend
deploy_achievement_enhancement.bat
# 选择选项 3 (仅检查)
# Select option 3 (Dry run)
```

检查输出，确认：
- 数据库连接正常
- 所有必要的表存在
- 现有成就数量
- 需要更新的记录数量

Check the output to confirm:
- Database connection is healthy
- All required tables exist
- Number of existing achievements
- Number of records that need updating

### 步骤 2: 执行部署（跳过追溯解锁）/ Step 2: Execute Deployment (Skip Retroactive Unlock)

建议先执行部署但跳过追溯解锁，以便快速验证基本功能：

It's recommended to first execute deployment but skip retroactive unlock to quickly verify basic functionality:

```bash
python deploy_achievement_enhancement.py --skip-retroactive
```

或使用批处理文件：

Or use batch file:

```bash
deploy_achievement_enhancement.bat
# 选择选项 2 (跳过追溯解锁)
# Select option 2 (Skip retroactive unlock)
```

这将执行：
1. 检查数据库连接
2. 检查数据库表
3. 初始化新的成就定义
4. 更新现有成就记录的进度字段
5. 验证系统健康
6. 验证模块集成
7. 生成部署报告

This will execute:
1. Check database connection
2. Check database tables
3. Initialize new achievement definitions
4. Update progress field for existing achievement records
5. Verify system health
6. Verify module integrations
7. Generate deployment report

### 步骤 3: 验证基本功能 / Step 3: Verify Basic Functionality

部署后，验证以下功能：

After deployment, verify the following functionality:

#### 3.1 检查成就定义 / Check Achievement Definitions

```bash
python -c "from database import SessionLocal; from models import Achievement; db = SessionLocal(); print(f'Total achievements: {db.query(Achievement).count()}'); db.close()"
```

#### 3.2 检查新增成就 / Check New Achievements

验证以下新增成就是否存在：
- 课程设计相关：课程设计新手、课程设计师、课程设计大师
- 诗词意境图像相关：意境画师、艺术创作者、意境大师、艺术宗师
- 测验创建相关：出题新手、出题达人、出题专家、出题大师

Verify the following new achievements exist:
- Course design related: Course Design Beginner, Course Designer, Course Design Master
- Poetry image related: Mood Painter, Art Creator, Mood Master, Art Grandmaster
- Quiz creation related: Quiz Beginner, Quiz Expert, Quiz Specialist, Quiz Master

```bash
python run_retroactive_unlock.py --list-achievements
```

#### 3.3 测试前端显示 / Test Frontend Display

1. 启动前端服务
2. 登录系统
3. 访问成就页面
4. 检查成就列表是否正常显示
5. 检查进度条是否正常显示

1. Start frontend service
2. Login to system
3. Visit achievements page
4. Check if achievement list displays correctly
5. Check if progress bars display correctly

### 步骤 4: 执行追溯解锁 / Step 4: Execute Retroactive Unlock

在验证基本功能正常后，执行追溯解锁：

After verifying basic functionality works, execute retroactive unlock:

#### 4.1 为单个用户测试 / Test with Single User

首先为单个用户测试追溯解锁：

First test retroactive unlock with a single user:

```bash
# 列出所有用户
# List all users
python run_retroactive_unlock.py --list-users

# 为特定用户执行追溯解锁
# Execute retroactive unlock for specific user
python run_retroactive_unlock.py --user <user_id>
```

#### 4.2 为所有用户执行 / Execute for All Users

确认单用户测试成功后，为所有用户执行：

After confirming single user test is successful, execute for all users:

```bash
python run_retroactive_unlock.py --all
```

或使用完整部署脚本：

Or use full deployment script:

```bash
python deploy_achievement_enhancement.py
```

或使用批处理文件：

Or use batch file:

```bash
deploy_achievement_enhancement.bat
# 选择选项 1 (完整部署)
# Select option 1 (Full deployment)
```

**注意 / Note**: 追溯解锁可能需要较长时间，取决于用户数量和成就数量。

Retroactive unlock may take a long time, depending on the number of users and achievements.

#### 4.3 为特定成就执行 / Execute for Specific Achievement

如果只需要为特定成就执行追溯解锁：

If you only need to execute retroactive unlock for a specific achievement:

```bash
# 通过成就名称
# By achievement name
python run_retroactive_unlock.py --achievement-name "意境画师"

# 通过成就ID
# By achievement ID
python run_retroactive_unlock.py --achievement <achievement_id>
```

### 步骤 5: 验证追溯解锁结果 / Step 5: Verify Retroactive Unlock Results

检查追溯解锁的结果：

Check the results of retroactive unlock:

1. 查看控制台输出，确认解锁数量
2. 检查部署报告文件
3. 在前端查看用户成就列表
4. 检查 WebSocket 通知是否发送

1. Check console output to confirm unlock count
2. Check deployment report file
3. View user achievement list in frontend
4. Check if WebSocket notifications were sent

### 步骤 6: 部署前端更新 / Step 6: Deploy Frontend Updates

前端更新包括：
- 成就列表页面增强（进度条、筛选器）
- 成就解锁动画组件
- Pinia Store 增强
- WebSocket 消息处理

Frontend updates include:
- Enhanced achievement list page (progress bars, filters)
- Achievement unlock animation component
- Enhanced Pinia Store
- WebSocket message handling

```bash
cd frontend
npm run build
```

部署构建后的文件到生产环境。

Deploy the built files to production environment.

### 步骤 7: 重启服务 / Step 7: Restart Services

```bash
# 重启后端服务
# Restart backend service
# (根据你的部署方式，可能是 systemd, docker, 或其他)
# (Depending on your deployment method, could be systemd, docker, or others)

# 重启前端服务
# Restart frontend service
```

### 步骤 8: 监控系统 / Step 8: Monitor System

部署后，持续监控系统：

After deployment, continuously monitor the system:

```bash
# 运行监控脚本
# Run monitoring script
python monitor_achievement_system.py --days 1 --detailed

# 保存监控报告
# Save monitoring report
python monitor_achievement_system.py --days 7 --detailed --save
```

## 验证清单 / Verification Checklist

### 功能验证 / Functionality Verification

- [ ] 新成就定义已创建 / New achievement definitions created
- [ ] 现有成就进度已更新 / Existing achievement progress updated
- [ ] 追溯解锁成功执行 / Retroactive unlock executed successfully
- [ ] 成就列表页面正常显示 / Achievement list page displays correctly
- [ ] 进度条正常显示 / Progress bars display correctly
- [ ] 筛选功能正常工作 / Filter functionality works correctly
- [ ] 成就解锁动画正常显示 / Achievement unlock animation displays correctly
- [ ] WebSocket 通知正常发送 / WebSocket notifications sent correctly

### 模块集成验证 / Module Integration Verification

测试以下模块是否正确触发成就检查：

Test if the following modules correctly trigger achievement checks:

- [ ] 课程设计创建 / Course design creation
- [ ] 教学大纲生成 / Syllabus generation
- [ ] 诗词意境图像生成 / Poetry image generation
- [ ] 测验创建 / Quiz creation
- [ ] 测验完成 / Quiz completion
- [ ] 练习题生成 / Exercise generation
- [ ] 诗词添加 / Poetry addition

### 性能验证 / Performance Verification

- [ ] 成就检查不影响主业务流程 / Achievement checks don't affect main business flow
- [ ] 页面加载速度正常 / Page load speed is normal
- [ ] WebSocket 连接稳定 / WebSocket connection is stable
- [ ] 数据库查询性能正常 / Database query performance is normal

### 错误处理验证 / Error Handling Verification

- [ ] 成就检查失败不影响主业务 / Achievement check failure doesn't affect main business
- [ ] WebSocket 推送失败有降级方案 / WebSocket push failure has fallback
- [ ] 错误日志正确记录 / Error logs are correctly recorded

## 监控和维护 / Monitoring and Maintenance

### 日常监控 / Daily Monitoring

```bash
# 每日运行监控脚本
# Run monitoring script daily
python monitor_achievement_system.py --days 1 --save
```

监控指标：
- 成就解锁数量
- 用户参与度
- 系统性能
- 错误日志

Monitoring metrics:
- Achievement unlock count
- User engagement
- System performance
- Error logs

### 定期检查 / Regular Checks

每周检查：
- 数据完整性
- 系统健康状态
- 性能指标
- 用户反馈

Weekly checks:
- Data integrity
- System health status
- Performance metrics
- User feedback

### 问题排查 / Troubleshooting

#### 问题 1: 成就未解锁 / Issue 1: Achievement Not Unlocked

检查步骤：
1. 确认用户是否满足成就条件
2. 检查成就触发事件是否正确
3. 查看错误日志
4. 手动执行追溯解锁

Check steps:
1. Confirm if user meets achievement conditions
2. Check if achievement trigger event is correct
3. View error logs
4. Manually execute retroactive unlock

```bash
python run_retroactive_unlock.py --user <user_id>
```

#### 问题 2: 进度显示不正确 / Issue 2: Progress Display Incorrect

检查步骤：
1. 检查数据库中的进度值
2. 检查前端计算逻辑
3. 清除浏览器缓存
4. 重新加载页面

Check steps:
1. Check progress value in database
2. Check frontend calculation logic
3. Clear browser cache
4. Reload page

#### 问题 3: WebSocket 通知未收到 / Issue 3: WebSocket Notification Not Received

检查步骤：
1. 确认 WebSocket 连接状态
2. 检查后端推送日志
3. 检查前端消息处理
4. 测试 WebSocket 连接

Check steps:
1. Confirm WebSocket connection status
2. Check backend push logs
3. Check frontend message handling
4. Test WebSocket connection

## 回滚计划 / Rollback Plan

如果部署出现严重问题，执行回滚：

If deployment has serious issues, execute rollback:

### 1. 停止服务 / Stop Services

```bash
# 停止后端和前端服务
# Stop backend and frontend services
```

### 2. 恢复数据库 / Restore Database

```bash
# 从备份恢复数据库
# Restore database from backup
python restore_database.py --backup-file <backup_file>
```

### 3. 恢复代码 / Restore Code

```bash
# 切换到之前的版本
# Switch to previous version
git checkout <previous_commit>
```

### 4. 重启服务 / Restart Services

```bash
# 重启服务
# Restart services
```

## 部署报告示例 / Deployment Report Example

部署完成后会生成报告文件 `deployment_report_YYYYMMDD_HHMMSS.txt`，包含：

After deployment, a report file `deployment_report_YYYYMMDD_HHMMSS.txt` will be generated, containing:

- 部署时间和耗时
- 各步骤执行状态
- 统计信息
- 警告和错误信息
- 部署结果

- Deployment time and duration
- Execution status of each step
- Statistics
- Warnings and errors
- Deployment result

## 联系支持 / Contact Support

如果遇到问题，请：
1. 查看错误日志
2. 运行监控脚本
3. 查看部署报告
4. 联系技术支持

If you encounter issues, please:
1. Check error logs
2. Run monitoring script
3. Check deployment report
4. Contact technical support

## 附录 / Appendix

### A. 相关文件 / Related Files

- `deploy_achievement_enhancement.py`: 部署脚本
- `deploy_achievement_enhancement.bat`: Windows 批处理文件
- `run_retroactive_unlock.py`: 追溯解锁脚本
- `monitor_achievement_system.py`: 监控脚本
- `init_achievements.py`: 成就初始化脚本
- `retroactive_unlock_service.py`: 追溯解锁服务

### B. 数据库表 / Database Tables

- `achievements`: 成就定义表
- `user_achievements`: 用户成就表
- `users`: 用户表

### C. API 端点 / API Endpoints

新增的 API 端点：
- `GET /achievements/progress/{achievement_id}`: 获取成就进度
- `GET /achievements/by-category`: 按类别获取成就
- `POST /achievements/admin/retroactive-unlock`: 追溯解锁（所有用户）
- `POST /achievements/admin/retroactive-unlock/{user_id}`: 追溯解锁（特定用户）
- `POST /achievements/admin/unlock-achievement/{achievement_id}`: 解锁特定成就
- `GET /achievements/admin/health-check`: 健康检查

New API endpoints:
- `GET /achievements/progress/{achievement_id}`: Get achievement progress
- `GET /achievements/by-category`: Get achievements by category
- `POST /achievements/admin/retroactive-unlock`: Retroactive unlock (all users)
- `POST /achievements/admin/retroactive-unlock/{user_id}`: Retroactive unlock (specific user)
- `POST /achievements/admin/unlock-achievement/{achievement_id}`: Unlock specific achievement
- `GET /achievements/admin/health-check`: Health check

### D. 环境变量 / Environment Variables

可选的环境变量配置：

Optional environment variable configuration:

```
# 成就系统配置
ACHIEVEMENT_CACHE_TTL=3600
ACHIEVEMENT_BATCH_SIZE=100
```

---

**版本 / Version**: 1.0  
**最后更新 / Last Updated**: 2024-11-16  
**作者 / Author**: Achievement System Enhancement Team
