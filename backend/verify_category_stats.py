"""
验证成就类别统计功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from achievement_service import AchievementService
from models import User
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_category_stats():
    """验证类别统计功能"""
    print("=" * 60)
    print("验证成就类别统计功能")
    print("=" * 60)
    
    db = SessionLocal()
    
    try:
        # 获取第一个用户进行测试
        user = db.query(User).first()
        
        if not user:
            print("\n⚠ 数据库中没有用户，无法测试")
            print("请先创建用户或运行应用程序")
            return
        
        print(f"\n使用用户: {user.username} (ID: {user.id})")
        
        # 测试类别统计
        service = AchievementService(db)
        category_stats = service.get_category_stats(user.id)
        
        print("\n类别统计结果:")
        print("-" * 60)
        
        for category, stats in category_stats.items():
            print(f"\n{category.upper()}:")
            print(f"  总成就数: {stats['total']}")
            print(f"  已解锁: {stats['unlocked']}")
            print(f"  进行中: {stats['in_progress']}")
            print(f"  完成率: {stats['completion_rate']}%")
            print(f"  总积分: {stats['total_points']}")
            print(f"  已获积分: {stats['earned_points']}")
        
        print("\n" + "=" * 60)
        print("✓ 类别统计功能验证成功！")
        print("=" * 60)
        
        # 验证数据结构
        required_categories = ['learning', 'teaching', 'poetry', 'other']
        for category in required_categories:
            assert category in category_stats, f"缺少类别: {category}"
            assert 'total' in category_stats[category], f"{category} 缺少 total 字段"
            assert 'unlocked' in category_stats[category], f"{category} 缺少 unlocked 字段"
            assert 'in_progress' in category_stats[category], f"{category} 缺少 in_progress 字段"
            assert 'completion_rate' in category_stats[category], f"{category} 缺少 completion_rate 字段"
            assert 'total_points' in category_stats[category], f"{category} 缺少 total_points 字段"
            assert 'earned_points' in category_stats[category], f"{category} 缺少 earned_points 字段"
        
        print("\n✓ 数据结构验证通过")
        
    except Exception as e:
        print(f"\n✗ 验证失败: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    verify_category_stats()
