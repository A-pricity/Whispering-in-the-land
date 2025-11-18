# 成就系统增强部署快速参考
# Achievement System Enhancement Deployment Quick Reference

## 快速部署 / Quick Deployment

### Windows 用户 / Windows Users

```bash
cd backend
deploy_achievement_enhancement.bat
```

选择选项 / Select option:
- **1**: 完整部署（包含追溯解锁）/ Full deployment (with retroactive unlock)
- **2**: 跳过追溯解锁 / Skip retroactive unlock
- **3**: 仅检查（不执行）/ Dry run (check only)

### 命令行 / Command Line

```bash
cd backend

# 激活虚拟环境 / Activate virtual environment
.\venv\Scripts\Activate.ps1  # Windows PowerShell
# or
source venv/bin/activate  # Linux/Mac

# 仅检查 / Dry run
python deploy_achievement_enhancement.py --dry-run

# 跳过追溯解锁 / Skip retroactive unlock
python deploy_achievement_enhancement.py --skip-retroactive

# 完整部署 / Full deployment
python deploy_achievement_enhancement.py
```

## 追溯解锁 / Retroactive Unlock

### 为所有用户 / For All Users

```bash
python run_retroactive_unlock.py --all
```

### 为单个用户 / For Single User

```bash
# 列出用户 / List users
python run_retroactive_unlock.py --list-users

# 执行追溯解锁 / Execute retroactive unlock
python run_retroactive_unlock.py --user <user_id>
```

### 为特定成就 / For Specific Achievement

```bash
# 列出成就 / List achievements
python run_retroactive_unlock.py --list-achievements

# 通过名称 / By name
python run_retroactive_unlock.py --achievement-name "意境画师"

# 通过ID / By ID
python run_retroactive_unlock.py --achievement <achievement_id>
```

## 监控 / Monitoring

### 查看系统状态 / View System Status

```bash
# 最近7天 / Last 7 days
python monitor_achievement_system.py

# 最近1天（详细）/ Last 1 day (detailed)
python monitor_achievement_system.py --days 1 --detailed

# 保存报告 / Save report
python monitor_achievement_system.py --days 7 --detailed --save
```

## 验证 / Verification

### 检查成就数量 / Check Achievement Count

```bash
python -c "from database import SessionLocal; from models import Achievement; db = SessionLocal(); print(f'Total: {db.query(Achievement).count()}'); db.close()"
```

### 检查用户成就 / Check User Achievements

```bash
python -c "from database import SessionLocal; from models import UserAchievement; db = SessionLocal(); print(f'Total: {db.query(UserAchievement).count()}'); print(f'Unlocked: {db.query(UserAchievement).filter(UserAchievement.unlocked_at.isnot(None)).count()}'); db.close()"
```

## 常见问题 / Common Issues

### 问题 1: 数据库连接失败 / Database Connection Failed

检查 `.env` 文件中的数据库配置 / Check database configuration in `.env` file

### 问题 2: 成就未解锁 / Achievement Not Unlocked

```bash
# 手动执行追溯解锁 / Manually execute retroactive unlock
python run_retroactive_unlock.py --user <user_id>
```

### 问题 3: 进度显示不正确 / Progress Display Incorrect

```bash
# 运行部署脚本更新进度 / Run deployment script to update progress
python deploy_achievement_enhancement.py --skip-retroactive
```

## 文件说明 / File Description

| 文件 / File | 用途 / Purpose |
|------------|---------------|
| `deploy_achievement_enhancement.py` | 主部署脚本 / Main deployment script |
| `deploy_achievement_enhancement.bat` | Windows批处理文件 / Windows batch file |
| `run_retroactive_unlock.py` | 追溯解锁脚本 / Retroactive unlock script |
| `monitor_achievement_system.py` | 监控脚本 / Monitoring script |
| `init_achievements.py` | 成就初始化 / Achievement initialization |
| `retroactive_unlock_service.py` | 追溯解锁服务 / Retroactive unlock service |

## 部署检查清单 / Deployment Checklist

- [ ] 备份数据库 / Backup database
- [ ] 运行干运行模式 / Run dry-run mode
- [ ] 检查输出无错误 / Check output for errors
- [ ] 执行部署 / Execute deployment
- [ ] 验证成就定义 / Verify achievement definitions
- [ ] 执行追溯解锁 / Execute retroactive unlock
- [ ] 测试前端显示 / Test frontend display
- [ ] 运行监控脚本 / Run monitoring script
- [ ] 检查日志 / Check logs

## 支持 / Support

详细文档 / Detailed documentation:
- `ACHIEVEMENT_ENHANCEMENT_DEPLOYMENT_GUIDE.md`

---

**快速帮助 / Quick Help**: 如有问题，先运行 `--dry-run` 模式检查系统状态 / If you have issues, first run `--dry-run` mode to check system status
