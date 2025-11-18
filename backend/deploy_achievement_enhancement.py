"""
成就系统增强部署脚本

此脚本执行以下操作：
1. 检查数据库连接
2. 执行数据库迁移（如需要）
3. 初始化新的成就定义
4. 执行追溯解锁
5. 验证系统功能
6. 生成部署报告

运行方式：
    python deploy_achievement_enhancement.py [--skip-retroactive] [--dry-run]
    
参数：
    --skip-retroactive: 跳过追溯解锁步骤
    --dry-run: 仅检查，不执行实际操作
"""
import asyncio
import argparse
import sys
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import SessionLocal, engine
from models import Achievement, UserAchievement, User
from init_achievements import init_default_achievements
from retroactive_unlock_service import RetroactiveUnlockService
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeploymentReport:
    """部署报告类"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.steps = []
        self.errors = []
        self.warnings = []
    
    def add_step(self, step_name: str, status: str, details: str = ""):
        """添加步骤记录"""
        self.steps.append({
            'name': step_name,
            'status': status,
            'details': details,
            'timestamp': datetime.now()
        })
    
    def add_error(self, error: str):
        """添加错误"""
        self.errors.append(error)
    
    def add_warning(self, warning: str):
        """添加警告"""
        self.warnings.append(warning)
    
    def generate_report(self) -> str:
        """生成报告"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        report = []
        report.append("=" * 80)
        report.append("成就系统增强部署报告")
        report.append("Achievement System Enhancement Deployment Report")
        report.append("=" * 80)
        report.append(f"开始时间 / Start Time: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"结束时间 / End Time: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"总耗时 / Duration: {duration:.2f} seconds")
        report.append("")
        
        # 步骤摘要
        report.append("步骤摘要 / Steps Summary:")
        report.append("-" * 80)
        for step in self.steps:
            status_icon = "✓" if step['status'] == 'success' else "✗" if step['status'] == 'failed' else "⚠"
            report.append(f"{status_icon} {step['name']}: {step['status']}")
            if step['details']:
                report.append(f"   {step['details']}")
        report.append("")
        
        # 警告
        if self.warnings:
            report.append("警告 / Warnings:")
            report.append("-" * 80)
            for warning in self.warnings:
                report.append(f"⚠ {warning}")
            report.append("")
        
        # 错误
        if self.errors:
            report.append("错误 / Errors:")
            report.append("-" * 80)
            for error in self.errors:
                report.append(f"✗ {error}")
            report.append("")
        
        # 总结
        report.append("=" * 80)
        success_count = sum(1 for s in self.steps if s['status'] == 'success')
        total_count = len(self.steps)
        
        if self.errors:
            report.append(f"部署状态 / Status: FAILED ({success_count}/{total_count} steps succeeded)")
        elif self.warnings:
            report.append(f"部署状态 / Status: COMPLETED WITH WARNINGS ({success_count}/{total_count} steps succeeded)")
        else:
            report.append(f"部署状态 / Status: SUCCESS ({success_count}/{total_count} steps succeeded)")
        
        report.append("=" * 80)
        
        return "\n".join(report)


async def check_database_connection(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """检查数据库连接"""
    step_name = "1. 检查数据库连接 / Check Database Connection"
    logger.info(step_name)
    
    try:
        # 执行简单查询测试连接
        result = db.execute(text("SELECT 1"))
        result.fetchone()
        
        report.add_step(step_name, 'success', 'Database connection is healthy')
        logger.info("✓ Database connection successful")
        return True
    
    except Exception as e:
        error_msg = f"Database connection failed: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def check_tables_exist(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """检查必要的表是否存在"""
    step_name = "2. 检查数据库表 / Check Database Tables"
    logger.info(step_name)
    
    try:
        required_tables = ['achievements', 'user_achievements', 'users']
        missing_tables = []
        
        for table_name in required_tables:
            try:
                result = db.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                count = result.scalar()
                logger.info(f"  Table '{table_name}' exists with {count} records")
            except Exception:
                missing_tables.append(table_name)
                logger.warning(f"  Table '{table_name}' not found")
        
        if missing_tables:
            error_msg = f"Missing required tables: {', '.join(missing_tables)}"
            report.add_step(step_name, 'failed', error_msg)
            report.add_error(error_msg)
            logger.error(f"✗ {error_msg}")
            return False
        
        report.add_step(step_name, 'success', 'All required tables exist')
        logger.info("✓ All required tables exist")
        return True
    
    except Exception as e:
        error_msg = f"Failed to check tables: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def initialize_achievements(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """初始化成就定义"""
    step_name = "3. 初始化成就定义 / Initialize Achievement Definitions"
    logger.info(step_name)
    
    try:
        if dry_run:
            # 仅检查现有成就数量
            existing_count = db.query(Achievement).count()
            report.add_step(step_name, 'skipped', f'Dry run mode - {existing_count} achievements exist')
            logger.info(f"⚠ Dry run mode - {existing_count} achievements exist")
            return True
        
        # 执行初始化
        created_count = init_default_achievements(db)
        
        total_count = db.query(Achievement).count()
        details = f'Created {created_count} new achievements, total: {total_count}'
        
        report.add_step(step_name, 'success', details)
        logger.info(f"✓ {details}")
        
        if created_count == 0:
            report.add_warning("No new achievements were created (all already exist)")
        
        return True
    
    except Exception as e:
        error_msg = f"Failed to initialize achievements: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def update_existing_progress(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """更新现有成就记录的进度字段"""
    step_name = "4. 更新现有成就进度 / Update Existing Achievement Progress"
    logger.info(step_name)
    
    try:
        # 查找进度为NULL或0的已解锁成就
        unlocked_without_progress = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None),
            (UserAchievement.progress == None) | (UserAchievement.progress == 0)
        ).all()
        
        if dry_run:
            details = f'Dry run mode - {len(unlocked_without_progress)} records need progress update'
            report.add_step(step_name, 'skipped', details)
            logger.info(f"⚠ {details}")
            return True
        
        # 更新进度为100
        update_count = 0
        for record in unlocked_without_progress:
            record.progress = 100
            update_count += 1
        
        if update_count > 0:
            db.commit()
        
        details = f'Updated progress for {update_count} unlocked achievements'
        report.add_step(step_name, 'success', details)
        logger.info(f"✓ {details}")
        
        return True
    
    except Exception as e:
        db.rollback()
        error_msg = f"Failed to update progress: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def execute_retroactive_unlock(db: Session, report: DeploymentReport, dry_run: bool = False, skip: bool = False) -> bool:
    """执行追溯解锁"""
    step_name = "5. 执行追溯解锁 / Execute Retroactive Unlock"
    logger.info(step_name)
    
    try:
        if skip:
            report.add_step(step_name, 'skipped', 'Skipped by user request')
            logger.info("⚠ Retroactive unlock skipped by user request")
            return True
        
        if dry_run:
            user_count = db.query(User).count()
            achievement_count = db.query(Achievement).count()
            details = f'Dry run mode - Would check {achievement_count} achievements for {user_count} users'
            report.add_step(step_name, 'skipped', details)
            logger.info(f"⚠ {details}")
            return True
        
        # 执行追溯解锁
        logger.info("Starting retroactive unlock for all users...")
        service = RetroactiveUnlockService(db)
        result = await service.unlock_all_users()
        
        details = (
            f"Processed {result['processed_users']}/{result['total_users']} users, "
            f"unlocked {result['total_unlocked']} achievements, "
            f"{result['failed_users']} failures"
        )
        
        if result['failed_users'] > 0:
            report.add_warning(f"{result['failed_users']} users failed during retroactive unlock")
        
        report.add_step(step_name, 'success', details)
        logger.info(f"✓ {details}")
        
        # 记录详细信息
        if result['details']:
            logger.info(f"  Users with unlocked achievements: {len(result['details'])}")
            for detail in result['details'][:5]:  # 只记录前5个
                logger.info(f"    - {detail['username']}: {detail['unlocked_count']} achievements")
        
        return True
    
    except Exception as e:
        error_msg = f"Retroactive unlock failed: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def verify_system_health(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """验证系统健康状态"""
    step_name = "6. 验证系统健康 / Verify System Health"
    logger.info(step_name)
    
    try:
        # 统计信息
        total_achievements = db.query(Achievement).count()
        total_users = db.query(User).count()
        total_user_achievements = db.query(UserAchievement).count()
        unlocked_achievements = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).count()
        
        # 检查是否有进度异常的记录
        invalid_progress = db.query(UserAchievement).filter(
            (UserAchievement.progress < 0) | (UserAchievement.progress > 100)
        ).count()
        
        # 检查已解锁但进度不是100的记录
        unlocked_without_full_progress = db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None),
            UserAchievement.progress != 100
        ).count()
        
        details = (
            f"Achievements: {total_achievements}, "
            f"Users: {total_users}, "
            f"User Achievements: {total_user_achievements}, "
            f"Unlocked: {unlocked_achievements}"
        )
        
        # 检查异常情况
        if invalid_progress > 0:
            warning = f"Found {invalid_progress} records with invalid progress values"
            report.add_warning(warning)
            logger.warning(f"⚠ {warning}")
        
        if unlocked_without_full_progress > 0:
            warning = f"Found {unlocked_without_full_progress} unlocked achievements without 100% progress"
            report.add_warning(warning)
            logger.warning(f"⚠ {warning}")
        
        report.add_step(step_name, 'success', details)
        logger.info(f"✓ System health check passed")
        logger.info(f"  {details}")
        
        return True
    
    except Exception as e:
        error_msg = f"Health check failed: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def verify_module_integrations(db: Session, report: DeploymentReport, dry_run: bool = False) -> bool:
    """验证模块集成"""
    step_name = "7. 验证模块集成 / Verify Module Integrations"
    logger.info(step_name)
    
    try:
        # 检查各类型成就是否存在
        required_event_types = [
            'material_generated',  # 课程设计、教学大纲
            'image_generated',     # 诗词意境图像
            'quiz_created',        # 测验创建
            'quiz_completed',      # 测验完成
            'exercise_generated',  # 练习题生成
            'poetry_added'         # 诗词添加
        ]
        
        missing_event_types = []
        for event_type in required_event_types:
            # Query achievements and check trigger_condition in Python
            achievements = db.query(Achievement).all()
            count = sum(1 for a in achievements if a.trigger_condition.get('event_type') == event_type)
            
            if count == 0:
                missing_event_types.append(event_type)
                logger.warning(f"  No achievements found for event type: {event_type}")
            else:
                logger.info(f"  Found {count} achievements for event type: {event_type}")
        
        if missing_event_types:
            warning = f"Missing achievements for event types: {', '.join(missing_event_types)}"
            report.add_warning(warning)
            logger.warning(f"⚠ {warning}")
        
        details = f"Verified {len(required_event_types) - len(missing_event_types)}/{len(required_event_types)} event types"
        report.add_step(step_name, 'success', details)
        logger.info(f"✓ {details}")
        
        return True
    
    except Exception as e:
        error_msg = f"Module integration verification failed: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def save_deployment_report(report: DeploymentReport, dry_run: bool = False) -> bool:
    """保存部署报告"""
    step_name = "8. 保存部署报告 / Save Deployment Report"
    logger.info(step_name)
    
    try:
        report_content = report.generate_report()
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"deployment_report_{timestamp}.txt"
        
        if not dry_run:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            details = f"Report saved to {filename}"
            report.add_step(step_name, 'success', details)
            logger.info(f"✓ {details}")
        else:
            details = "Dry run mode - report not saved"
            report.add_step(step_name, 'skipped', details)
            logger.info(f"⚠ {details}")
        
        # 打印报告到控制台
        print("\n" + report_content)
        
        return True
    
    except Exception as e:
        error_msg = f"Failed to save report: {str(e)}"
        report.add_step(step_name, 'failed', error_msg)
        report.add_error(error_msg)
        logger.error(f"✗ {error_msg}")
        return False


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Deploy Achievement System Enhancement',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--skip-retroactive', action='store_true',
                        help='Skip retroactive unlock step')
    parser.add_argument('--dry-run', action='store_true',
                        help='Dry run mode - check only, do not execute')
    
    args = parser.parse_args()
    
    print("\n" + "=" * 80)
    print("成就系统增强部署")
    print("Achievement System Enhancement Deployment")
    print("=" * 80)
    
    if args.dry_run:
        print("\n⚠ DRY RUN MODE - No changes will be made")
    
    if args.skip_retroactive:
        print("\n⚠ Retroactive unlock will be skipped")
    
    print()
    
    report = DeploymentReport()
    db = SessionLocal()
    
    try:
        # 执行部署步骤
        success = True
        
        # 1. 检查数据库连接
        if not await check_database_connection(db, report, args.dry_run):
            success = False
            # 数据库连接失败，无法继续
            await save_deployment_report(report, args.dry_run)
            sys.exit(1)
        
        # 2. 检查表是否存在
        if not await check_tables_exist(db, report, args.dry_run):
            success = False
            # 表不存在，无法继续
            await save_deployment_report(report, args.dry_run)
            sys.exit(1)
        
        # 3. 初始化成就定义
        if not await initialize_achievements(db, report, args.dry_run):
            success = False
            # 继续执行其他步骤
        
        # 4. 更新现有进度
        if not await update_existing_progress(db, report, args.dry_run):
            success = False
            # 继续执行其他步骤
        
        # 5. 执行追溯解锁
        if not await execute_retroactive_unlock(db, report, args.dry_run, args.skip_retroactive):
            success = False
            # 继续执行验证步骤
        
        # 6. 验证系统健康
        if not await verify_system_health(db, report, args.dry_run):
            success = False
        
        # 7. 验证模块集成
        if not await verify_module_integrations(db, report, args.dry_run):
            success = False
        
        # 8. 保存部署报告
        await save_deployment_report(report, args.dry_run)
        
        # 返回结果
        if success and not report.errors:
            print("\n✓ Deployment completed successfully!")
            sys.exit(0)
        elif report.errors:
            print("\n✗ Deployment failed with errors!")
            sys.exit(1)
        else:
            print("\n⚠ Deployment completed with warnings!")
            sys.exit(0)
    
    except Exception as e:
        logger.error(f"Deployment failed with exception: {e}", exc_info=True)
        print(f"\n✗ Deployment failed: {e}")
        sys.exit(1)
    
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
