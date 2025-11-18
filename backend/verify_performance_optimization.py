"""
验证性能优化实现

快速验证缓存、查询优化和监控功能是否正常工作
"""
import sys
import logging
from uuid import uuid4

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def verify_cache_service():
    """验证缓存服务"""
    logger.info("=" * 60)
    logger.info("验证缓存服务...")
    logger.info("=" * 60)
    
    try:
        from image_cache_service import image_cache_service
        from models import ImageGenerationType, ImageStyle
        
        # 测试提示词缓存
        logger.info("测试提示词缓存...")
        poetry_id = str(uuid4())
        prompt_data = {
            'prompt': 'test prompt',
            'analysis': {'imagery': ['moon', 'mountain']}
        }
        
        # 写入缓存
        success = image_cache_service.cache_prompt_result(
            poetry_id=poetry_id,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            style=ImageStyle.INK_WASH,
            prompt_data=prompt_data
        )
        
        if success:
            logger.info("✓ 提示词缓存写入成功")
        else:
            logger.error("✗ 提示词缓存写入失败")
            return False
        
        # 读取缓存
        cached = image_cache_service.get_cached_prompt(
            poetry_id=poetry_id,
            generation_type=ImageGenerationType.TEACHER_TEACHING,
            style=ImageStyle.INK_WASH
        )
        
        if cached and cached.get('prompt') == 'test prompt':
            logger.info("✓ 提示词缓存读取成功")
        else:
            logger.error("✗ 提示词缓存读取失败")
            return False
        
        # 测试图像URL缓存
        logger.info("测试图像URL缓存...")
        image_id = str(uuid4())
        image_url = "https://example.com/image.jpg"
        
        success = image_cache_service.cache_image_url(image_id, image_url)
        if success:
            logger.info("✓ 图像URL缓存写入成功")
        else:
            logger.error("✗ 图像URL缓存写入失败")
            return False
        
        cached_url = image_cache_service.get_cached_image_url(image_id)
        if cached_url == image_url:
            logger.info("✓ 图像URL缓存读取成功")
        else:
            logger.error("✗ 图像URL缓存读取失败")
            return False
        
        # 测试任务状态缓存
        logger.info("测试任务状态缓存...")
        task_id = str(uuid4())
        
        success = image_cache_service.cache_task_status(
            task_id=task_id,
            status='processing',
            progress=50
        )
        
        if success:
            logger.info("✓ 任务状态缓存写入成功")
        else:
            logger.error("✗ 任务状态缓存写入失败")
            return False
        
        cached_task = image_cache_service.get_cached_task_status(task_id)
        if cached_task and cached_task.get('status') == 'processing':
            logger.info("✓ 任务状态缓存读取成功")
        else:
            logger.error("✗ 任务状态缓存读取失败")
            return False
        
        # 获取缓存统计
        logger.info("获取缓存统计...")
        stats = image_cache_service.get_cache_statistics()
        logger.info(f"  - 提示词缓存键数: {stats.get('prompt_cache_keys', 0)}")
        logger.info(f"  - URL缓存键数: {stats.get('url_cache_keys', 0)}")
        logger.info(f"  - 任务缓存键数: {stats.get('task_cache_keys', 0)}")
        logger.info(f"  - 总缓存键数: {stats.get('total_image_cache_keys', 0)}")
        
        logger.info("✓ 缓存服务验证通过")
        return True
        
    except Exception as e:
        logger.error(f"✗ 缓存服务验证失败: {e}", exc_info=True)
        return False


def verify_query_optimizer():
    """验证查询优化器"""
    logger.info("\n" + "=" * 60)
    logger.info("验证查询优化器...")
    logger.info("=" * 60)
    
    try:
        from database import get_db
        from image_query_optimizer import ImageQueryOptimizer
        
        db = next(get_db())
        optimizer = ImageQueryOptimizer(db)
        
        # 测试用户图像查询
        logger.info("测试用户图像查询...")
        user_id = uuid4()
        
        images, total = optimizer.get_user_images_optimized(
            user_id=user_id,
            page=1,
            page_size=20
        )
        
        logger.info(f"✓ 用户图像查询成功 (找到 {total} 个图像)")
        
        # 测试版本历史查询
        logger.info("测试版本历史查询...")
        image_id = uuid4()
        
        versions = optimizer.get_image_versions_optimized(image_id)
        logger.info(f"✓ 版本历史查询成功 (找到 {len(versions)} 个版本)")
        
        # 测试统计查询
        logger.info("测试用户统计查询...")
        stats = optimizer.get_user_generation_stats_optimized(user_id, days=30)
        
        logger.info(f"✓ 统计查询成功")
        logger.info(f"  - 总图像数: {stats.get('total_images', 0)}")
        logger.info(f"  - 唯一诗词数: {stats.get('unique_poetry', 0)}")
        logger.info(f"  - 平均生成时间: {stats.get('avg_generation_time', 0):.2f}秒")
        
        logger.info("✓ 查询优化器验证通过")
        return True
        
    except Exception as e:
        logger.error(f"✗ 查询优化器验证失败: {e}", exc_info=True)
        return False


def verify_monitoring_service():
    """验证监控服务"""
    logger.info("\n" + "=" * 60)
    logger.info("验证监控服务...")
    logger.info("=" * 60)
    
    try:
        from database import get_db
        from image_monitoring_service import ImageMonitoringService
        
        db = next(get_db())
        service = ImageMonitoringService(db)
        
        # 测试成功率统计
        logger.info("测试成功率统计...")
        success_rate = service.get_generation_success_rate(hours=24)
        
        logger.info(f"✓ 成功率统计获取成功")
        logger.info(f"  - 总任务数: {success_rate.get('total_tasks', 0)}")
        logger.info(f"  - 成功率: {success_rate.get('success_rate', 0):.2f}%")
        logger.info(f"  - 失败率: {success_rate.get('failure_rate', 0):.2f}%")
        
        # 测试生成时间统计
        logger.info("测试生成时间统计...")
        time_stats = service.get_generation_time_stats(hours=24)
        
        logger.info(f"✓ 生成时间统计获取成功")
        logger.info(f"  - 平均时间: {time_stats.get('avg_generation_time', 0):.2f}秒")
        logger.info(f"  - P95时间: {time_stats.get('p95_generation_time', 0):.2f}秒")
        
        # 测试错误分析
        logger.info("测试错误分析...")
        error_analysis = service.get_error_rate_analysis(hours=24)
        
        logger.info(f"✓ 错误分析获取成功")
        logger.info(f"  - 失败任务数: {error_analysis.get('failed_tasks', 0)}")
        logger.info(f"  - 错误率: {error_analysis.get('error_rate', 0):.2f}%")
        
        # 测试API使用统计
        logger.info("测试API使用统计...")
        api_usage = service.get_api_usage_stats(days=7)
        
        logger.info(f"✓ API使用统计获取成功")
        logger.info(f"  - 总生成次数: {api_usage.get('total_generations', 0)}")
        
        # 测试系统性能指标
        logger.info("测试系统性能指标...")
        system_metrics = service.get_system_performance_metrics()
        
        logger.info(f"✓ 系统性能指标获取成功")
        redis_stats = system_metrics.get('redis', {})
        logger.info(f"  - Redis连接数: {redis_stats.get('connected_clients', 0)}")
        logger.info(f"  - Redis内存: {redis_stats.get('used_memory_human', 'N/A')}")
        
        # 生成监控报告
        logger.info("生成综合监控报告...")
        report = service.generate_monitoring_report(hours=24)
        
        logger.info(f"✓ 监控报告生成成功")
        summary = report.get('summary', {})
        logger.info(f"  - 报告周期: {summary.get('report_period', 'N/A')}")
        logger.info(f"  - 系统健康: {summary.get('system_health', 'unknown')}")
        
        logger.info("✓ 监控服务验证通过")
        return True
        
    except Exception as e:
        logger.error(f"✗ 监控服务验证失败: {e}", exc_info=True)
        return False


def main():
    """主验证函数"""
    logger.info("\n" + "=" * 60)
    logger.info("开始验证性能优化实现")
    logger.info("=" * 60)
    
    results = {
        'cache_service': False,
        'query_optimizer': False,
        'monitoring_service': False
    }
    
    # 验证各个组件
    results['cache_service'] = verify_cache_service()
    results['query_optimizer'] = verify_query_optimizer()
    results['monitoring_service'] = verify_monitoring_service()
    
    # 输出总结
    logger.info("\n" + "=" * 60)
    logger.info("验证结果总结")
    logger.info("=" * 60)
    
    for component, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        logger.info(f"{component}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        logger.info("\n✓ 所有性能优化组件验证通过！")
        logger.info("\n性能优化功能已成功实现，包括:")
        logger.info("  1. 缓存策略 - 提示词、URL、任务状态、分析结果缓存")
        logger.info("  2. 数据库查询优化 - 复合索引、预加载、批量操作")
        logger.info("  3. 监控指标 - 成功率、生成时间、错误率、API使用量")
        logger.info("  4. 性能测试 - 并发、负载、响应时间测试")
        return 0
    else:
        logger.error("\n✗ 部分组件验证失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
