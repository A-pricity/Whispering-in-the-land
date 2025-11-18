"""
成就系统性能优化测试脚本

测试缓存、批量操作和性能监控功能
"""
import asyncio
import time
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base
from models import Achievement, User, UserAchievement, UserRole
from achievement_service import (
    AchievementService,
    get_achievement_performance_metrics,
    reset_achievement_performance_metrics,
    clear_achievement_cache
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def setup_test_database():
    """设置测试数据库"""
    engine = create_engine("sqlite:///test_achievement_performance.db")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def create_test_data(db):
    """创建测试数据"""
    logger.info("Creating test data...")
    
    # 创建测试用户
    test_user = User(
        id=uuid4(),
        username="test_user",
        email="test@example.com",
        hashed_password="test",
        role=UserRole.TEACHER
    )
    db.add(test_user)
    
    # 创建测试成就
    achievements = []
    for i in range(10):
        achievement = Achievement(
            id=uuid4(),
            name=f"测试成就 {i+1}",
            description=f"这是测试成就 {i+1}",
            icon_url=None,
            trigger_condition={
                'event_type': 'quiz_completed',
                'threshold': (i + 1) * 5
            },
            points=(i + 1) * 10
        )
        achievements.append(achievement)
        db.add(achievement)
    
    db.commit()
    logger.info(f"Created 1 user and {len(achievements)} achievements")
    
    return test_user, achievements


async def test_cache_performance(db, user_id):
    """测试缓存性能"""
    logger.info("\n" + "="*60)
    logger.info("测试 1: 缓存性能")
    logger.info("="*60)
    
    service = AchievementService(db)
    
    # 第一次查询（缓存未命中）
    start_time = time.time()
    achievements1 = service._get_achievement_definitions_cached('quiz_completed')
    time1 = time.time() - start_time
    logger.info(f"第一次查询（缓存未命中）: {time1*1000:.2f}ms, 找到 {len(achievements1)} 个成就")
    
    # 第二次查询（缓存命中）
    start_time = time.time()
    achievements2 = service._get_achievement_definitions_cached('quiz_completed')
    time2 = time.time() - start_time
    logger.info(f"第二次查询（缓存命中）: {time2*1000:.2f}ms, 找到 {len(achievements2)} 个成就")
    
    # 计算性能提升
    if time1 > 0:
        improvement = ((time1 - time2) / time1) * 100
        logger.info(f"性能提升: {improvement:.1f}%")
    
    # 验证结果一致性
    assert len(achievements1) == len(achievements2), "缓存结果不一致"
    logger.info("✓ 缓存功能正常")


async def test_batch_operations(db, user_id, achievements):
    """测试批量操作性能"""
    logger.info("\n" + "="*60)
    logger.info("测试 2: 批量操作性能")
    logger.info("="*60)
    
    service = AchievementService(db)
    
    # 准备批量解锁数据
    achievements_to_unlock = [(a, None) for a in achievements[:5]]
    
    # 批量解锁
    start_time = time.time()
    await service._batch_unlock_achievements(user_id, achievements_to_unlock)
    batch_time = time.time() - start_time
    logger.info(f"批量解锁 {len(achievements_to_unlock)} 个成就: {batch_time*1000:.2f}ms")
    
    # 验证解锁结果
    unlocked_count = db.query(UserAchievement).filter(
        UserAchievement.user_id == user_id,
        UserAchievement.progress == 100
    ).count()
    logger.info(f"已解锁成就数量: {unlocked_count}")
    assert unlocked_count == 5, "批量解锁失败"
    logger.info("✓ 批量操作功能正常")


async def test_performance_metrics(db, user_id):
    """测试性能监控指标"""
    logger.info("\n" + "="*60)
    logger.info("测试 3: 性能监控指标")
    logger.info("="*60)
    
    # 重置指标
    reset_achievement_performance_metrics()
    logger.info("性能指标已重置")
    
    service = AchievementService(db)
    
    # 执行多次成就检查
    for i in range(10):
        await service.check_and_unlock_achievements(
            user_id,
            'quiz_completed',
            {'count': i + 1}
        )
    
    # 获取性能指标
    metrics = get_achievement_performance_metrics()
    
    logger.info("\n性能指标:")
    logger.info(f"  - 检查次数: {metrics['check_count']}")
    logger.info(f"  - 解锁次数: {metrics['unlock_count']}")
    logger.info(f"  - 进度更新次数: {metrics['progress_update_count']}")
    logger.info(f"  - 缓存命中次数: {metrics['cache_hits']}")
    logger.info(f"  - 缓存未命中次数: {metrics['cache_misses']}")
    logger.info(f"  - 缓存命中率: {metrics['cache_hit_rate']:.2f}%")
    logger.info(f"  - 平均检查时间: {metrics['avg_check_time']*1000:.2f}ms")
    logger.info(f"  - 批量操作次数: {metrics['batch_operations']}")
    
    assert metrics['check_count'] == 10, "检查次数不正确"
    logger.info("✓ 性能监控功能正常")


async def test_user_achievements_cache(db, user_id):
    """测试用户成就列表缓存"""
    logger.info("\n" + "="*60)
    logger.info("测试 4: 用户成就列表缓存")
    logger.info("="*60)
    
    service = AchievementService(db)
    
    # 第一次查询（缓存未命中）
    start_time = time.time()
    achievements1 = service.get_user_achievements(user_id, include_locked=True)
    time1 = time.time() - start_time
    logger.info(f"第一次查询: {time1*1000:.2f}ms, 返回 {len(achievements1)} 个成就")
    
    # 第二次查询（缓存命中）
    start_time = time.time()
    achievements2 = service.get_user_achievements(user_id, include_locked=True)
    time2 = time.time() - start_time
    logger.info(f"第二次查询: {time2*1000:.2f}ms, 返回 {len(achievements2)} 个成就")
    
    # 计算性能提升
    if time1 > 0:
        improvement = ((time1 - time2) / time1) * 100
        logger.info(f"性能提升: {improvement:.1f}%")
    
    assert len(achievements1) == len(achievements2), "缓存结果不一致"
    logger.info("✓ 用户成就列表缓存功能正常")


async def run_all_tests():
    """运行所有测试"""
    logger.info("="*60)
    logger.info("成就系统性能优化测试")
    logger.info("="*60)
    
    # 设置测试数据库
    db = setup_test_database()
    
    try:
        # 创建测试数据
        test_user, achievements = create_test_data(db)
        user_id = test_user.id
        
        # 运行测试
        await test_cache_performance(db, user_id)
        await test_batch_operations(db, user_id, achievements)
        await test_performance_metrics(db, user_id)
        await test_user_achievements_cache(db, user_id)
        
        logger.info("\n" + "="*60)
        logger.info("所有测试通过！✓")
        logger.info("="*60)
        
        # 显示最终性能指标
        final_metrics = get_achievement_performance_metrics()
        logger.info("\n最终性能指标:")
        for key, value in final_metrics.items():
            logger.info(f"  {key}: {value}")
    
    except Exception as e:
        logger.error(f"测试失败: {e}", exc_info=True)
        raise
    
    finally:
        db.close()


if __name__ == "__main__":
    # 运行测试
    asyncio.run(run_all_tests())
    
    # 清理测试数据库
    import os
    if os.path.exists("test_achievement_performance.db"):
        os.remove("test_achievement_performance.db")
        logger.info("\n测试数据库已清理")
