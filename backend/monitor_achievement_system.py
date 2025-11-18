"""
成就系统监控脚本

此脚本用于监控成就系统的性能和健康状态：
1. 检查成就解锁统计
2. 检查系统性能指标
3. 分析错误日志
4. 生成监控报告

运行方式：
    python monitor_achievement_system.py [--days 7] [--detailed]
    
参数：
    --days: 监控最近N天的数据（默认7天）
    --detailed: 显示详细信息
"""
import argparse
import sys
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from database import SessionLocal
from models import Achievement, UserAchievement, User
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AchievementMonitor:
    """成就系统监控类"""
    
    def __init__(self, db: Session, days: int = 7):
        self.db = db
        self.days = days
        self.start_date = datetime.now() - timedelta(days=days)
    
    def get_overall_statistics(self) -> dict:
        """获取总体统计信息"""
        logger.info("Collecting overall statistics...")
        
        total_achievements = self.db.query(Achievement).count()
        total_users = self.db.query(User).count()
        total_user_achievements = self.db.query(UserAchievement).count()
        
        unlocked_achievements = self.db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None)
        ).count()
        
        in_progress_achievements = self.db.query(UserAchievement).filter(
            UserAchievement.progress > 0,
            UserAchievement.progress < 100
        ).count()
        
        total_points_awarded = self.db.query(
            func.sum(Achievement.points)
        ).join(
            UserAchievement,
            and_(
                UserAchievement.achievement_id == Achievement.id,
                UserAchievement.unlocked_at.isnot(None)
            )
        ).scalar() or 0
        
        return {
            'total_achievements': total_achievements,
            'total_users': total_users,
            'total_user_achievements': total_user_achievements,
            'unlocked_achievements': unlocked_achievements,
            'in_progress_achievements': in_progress_achievements,
            'total_points_awarded': total_points_awarded,
            'unlock_rate': (unlocked_achievements / total_user_achievements * 100) if total_user_achievements > 0 else 0
        }
    
    def get_recent_unlocks(self) -> dict:
        """获取最近解锁统计"""
        logger.info(f"Collecting recent unlocks (last {self.days} days)...")
        
        recent_unlocks = self.db.query(UserAchievement).filter(
            UserAchievement.unlocked_at >= self.start_date
        ).count()
        
        # 按天统计
        daily_unlocks = self.db.query(
            func.date(UserAchievement.unlocked_at).label('date'),
            func.count(UserAchievement.id).label('count')
        ).filter(
            UserAchievement.unlocked_at >= self.start_date
        ).group_by(
            func.date(UserAchievement.unlocked_at)
        ).all()
        
        # 最活跃的成就
        top_achievements = self.db.query(
            Achievement.name,
            func.count(UserAchievement.id).label('unlock_count')
        ).join(
            UserAchievement,
            and_(
                UserAchievement.achievement_id == Achievement.id,
                UserAchievement.unlocked_at >= self.start_date
            )
        ).group_by(
            Achievement.id,
            Achievement.name
        ).order_by(
            func.count(UserAchievement.id).desc()
        ).limit(10).all()
        
        return {
            'recent_unlocks': recent_unlocks,
            'daily_unlocks': [{'date': str(d.date), 'count': d.count} for d in daily_unlocks],
            'top_achievements': [{'name': a.name, 'count': a.unlock_count} for a in top_achievements]
        }
    
    def get_user_engagement(self) -> dict:
        """获取用户参与度统计"""
        logger.info("Collecting user engagement statistics...")
        
        # 活跃用户（最近有解锁成就的用户）
        active_users = self.db.query(User.id).join(
            UserAchievement,
            and_(
                UserAchievement.user_id == User.id,
                UserAchievement.unlocked_at >= self.start_date
            )
        ).distinct().count()
        
        # 用户成就分布
        user_achievement_distribution = self.db.query(
            func.count(UserAchievement.id).label('achievement_count'),
            func.count(User.id).label('user_count')
        ).select_from(User).outerjoin(
            UserAchievement,
            and_(
                UserAchievement.user_id == User.id,
                UserAchievement.unlocked_at.isnot(None)
            )
        ).group_by(
            User.id
        ).all()
        
        # 计算平均值
        total_users = len(user_achievement_distribution)
        avg_achievements_per_user = sum(d.achievement_count for d in user_achievement_distribution) / total_users if total_users > 0 else 0
        
        # 顶级用户
        top_users = self.db.query(
            User.username,
            func.count(UserAchievement.id).label('achievement_count'),
            func.sum(Achievement.points).label('total_points')
        ).join(
            UserAchievement,
            and_(
                UserAchievement.user_id == User.id,
                UserAchievement.unlocked_at.isnot(None)
            )
        ).join(
            Achievement,
            Achievement.id == UserAchievement.achievement_id
        ).group_by(
            User.id,
            User.username
        ).order_by(
            func.sum(Achievement.points).desc()
        ).limit(10).all()
        
        return {
            'active_users': active_users,
            'avg_achievements_per_user': avg_achievements_per_user,
            'top_users': [
                {
                    'username': u.username,
                    'achievement_count': u.achievement_count,
                    'total_points': u.total_points or 0
                }
                for u in top_users
            ]
        }
    
    def get_achievement_categories(self) -> dict:
        """获取成就类别统计"""
        logger.info("Collecting achievement category statistics...")
        
        # 按事件类型分组
        category_stats = {}
        
        event_types = [
            ('quiz_completed', '测验完成'),
            ('material_generated', '教学材料'),
            ('image_generated', '意境图像'),
            ('quiz_created', '测验创建'),
            ('exercise_generated', '练习题'),
            ('poetry_added', '诗词添加')
        ]
        
        for event_type, category_name in event_types:
            # Query all achievements and filter in Python
            all_achievements = self.db.query(Achievement).all()
            category_achievement_ids = [
                a.id for a in all_achievements 
                if a.trigger_condition.get('event_type') == event_type
            ]
            
            # 该类别的成就数量
            achievement_count = len(category_achievement_ids)
            
            # 该类别的解锁数量
            unlock_count = 0
            in_progress_count = 0
            
            if category_achievement_ids:
                unlock_count = self.db.query(UserAchievement).filter(
                    UserAchievement.achievement_id.in_(category_achievement_ids),
                    UserAchievement.unlocked_at.isnot(None)
                ).count()
                
                # 该类别的进行中数量
                in_progress_count = self.db.query(UserAchievement).filter(
                    UserAchievement.achievement_id.in_(category_achievement_ids),
                    UserAchievement.progress > 0,
                    UserAchievement.progress < 100
                ).count()
            
            category_stats[event_type] = {
                'name': category_name,
                'achievement_count': achievement_count,
                'unlock_count': unlock_count,
                'in_progress_count': in_progress_count
            }
        
        return category_stats
    
    def check_data_integrity(self) -> dict:
        """检查数据完整性"""
        logger.info("Checking data integrity...")
        
        issues = []
        
        # 检查进度异常
        invalid_progress = self.db.query(UserAchievement).filter(
            or_(
                UserAchievement.progress < 0,
                UserAchievement.progress > 100
            )
        ).count()
        
        if invalid_progress > 0:
            issues.append(f"Found {invalid_progress} records with invalid progress values (< 0 or > 100)")
        
        # 检查已解锁但进度不是100
        unlocked_without_full_progress = self.db.query(UserAchievement).filter(
            UserAchievement.unlocked_at.isnot(None),
            UserAchievement.progress != 100
        ).count()
        
        if unlocked_without_full_progress > 0:
            issues.append(f"Found {unlocked_without_full_progress} unlocked achievements without 100% progress")
        
        # 检查孤立的用户成就记录（用户或成就不存在）
        orphaned_records = self.db.query(UserAchievement).outerjoin(
            User,
            User.id == UserAchievement.user_id
        ).outerjoin(
            Achievement,
            Achievement.id == UserAchievement.achievement_id
        ).filter(
            or_(
                User.id == None,
                Achievement.id == None
            )
        ).count()
        
        if orphaned_records > 0:
            issues.append(f"Found {orphaned_records} orphaned user achievement records")
        
        return {
            'has_issues': len(issues) > 0,
            'issue_count': len(issues),
            'issues': issues
        }
    
    def generate_report(self, detailed: bool = False) -> str:
        """生成监控报告"""
        logger.info("Generating monitoring report...")
        
        report = []
        report.append("=" * 80)
        report.append("成就系统监控报告")
        report.append("Achievement System Monitoring Report")
        report.append("=" * 80)
        report.append(f"报告时间 / Report Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"监控周期 / Monitoring Period: Last {self.days} days")
        report.append("")
        
        # 总体统计
        overall = self.get_overall_statistics()
        report.append("总体统计 / Overall Statistics:")
        report.append("-" * 80)
        report.append(f"  成就总数 / Total Achievements: {overall['total_achievements']}")
        report.append(f"  用户总数 / Total Users: {overall['total_users']}")
        report.append(f"  用户成就记录 / User Achievement Records: {overall['total_user_achievements']}")
        report.append(f"  已解锁成就 / Unlocked Achievements: {overall['unlocked_achievements']}")
        report.append(f"  进行中成就 / In Progress: {overall['in_progress_achievements']}")
        report.append(f"  总积分 / Total Points Awarded: {overall['total_points_awarded']}")
        report.append(f"  解锁率 / Unlock Rate: {overall['unlock_rate']:.2f}%")
        report.append("")
        
        # 最近解锁
        recent = self.get_recent_unlocks()
        report.append(f"最近解锁 / Recent Unlocks (Last {self.days} days):")
        report.append("-" * 80)
        report.append(f"  总解锁数 / Total Unlocks: {recent['recent_unlocks']}")
        
        if detailed and recent['daily_unlocks']:
            report.append("  每日解锁 / Daily Unlocks:")
            for daily in recent['daily_unlocks']:
                report.append(f"    {daily['date']}: {daily['count']}")
        
        if recent['top_achievements']:
            report.append("  热门成就 / Top Achievements:")
            for i, ach in enumerate(recent['top_achievements'][:5], 1):
                report.append(f"    {i}. {ach['name']}: {ach['count']} unlocks")
        report.append("")
        
        # 用户参与度
        engagement = self.get_user_engagement()
        report.append("用户参与度 / User Engagement:")
        report.append("-" * 80)
        report.append(f"  活跃用户 / Active Users: {engagement['active_users']}")
        report.append(f"  人均成就数 / Avg Achievements per User: {engagement['avg_achievements_per_user']:.2f}")
        
        if detailed and engagement['top_users']:
            report.append("  顶级用户 / Top Users:")
            for i, user in enumerate(engagement['top_users'][:5], 1):
                report.append(
                    f"    {i}. {user['username']}: "
                    f"{user['achievement_count']} achievements, "
                    f"{user['total_points']} points"
                )
        report.append("")
        
        # 成就类别
        categories = self.get_achievement_categories()
        report.append("成就类别统计 / Achievement Categories:")
        report.append("-" * 80)
        for event_type, stats in categories.items():
            report.append(f"  {stats['name']} ({event_type}):")
            report.append(f"    成就数 / Achievements: {stats['achievement_count']}")
            report.append(f"    解锁数 / Unlocked: {stats['unlock_count']}")
            report.append(f"    进行中 / In Progress: {stats['in_progress_count']}")
        report.append("")
        
        # 数据完整性
        integrity = self.check_data_integrity()
        report.append("数据完整性检查 / Data Integrity Check:")
        report.append("-" * 80)
        if integrity['has_issues']:
            report.append(f"  ⚠ 发现 {integrity['issue_count']} 个问题 / Found {integrity['issue_count']} issues:")
            for issue in integrity['issues']:
                report.append(f"    - {issue}")
        else:
            report.append("  ✓ 未发现问题 / No issues found")
        report.append("")
        
        report.append("=" * 80)
        report.append("报告结束 / End of Report")
        report.append("=" * 80)
        
        return "\n".join(report)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Monitor Achievement System Performance and Health',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--days', type=int, default=7,
                        help='Monitor data from last N days (default: 7)')
    parser.add_argument('--detailed', action='store_true',
                        help='Show detailed information')
    parser.add_argument('--save', action='store_true',
                        help='Save report to file')
    
    args = parser.parse_args()
    
    print("\n" + "=" * 80)
    print("成就系统监控")
    print("Achievement System Monitoring")
    print("=" * 80)
    print()
    
    db = SessionLocal()
    
    try:
        monitor = AchievementMonitor(db, days=args.days)
        report_content = monitor.generate_report(detailed=args.detailed)
        
        # 打印报告
        print(report_content)
        
        # 保存报告
        if args.save:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"monitoring_report_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"\n✓ Report saved to {filename}")
        
        print("\n✓ Monitoring completed successfully!")
    
    except Exception as e:
        logger.error(f"Monitoring failed: {e}", exc_info=True)
        print(f"\n✗ Monitoring failed: {e}")
        sys.exit(1)
    
    finally:
        db.close()


if __name__ == "__main__":
    main()
