"""
图像生成监控指标服务

提供图像生成功能的各种监控指标：
1. 生成成功率统计
2. 平均生成时间统计
3. 错误率监控
4. API使用量统计
5. 系统性能指标
"""
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, text, desc
from datetime import datetime, timedelta
from uuid import UUID
import logging
import json

from models import (
    PoetryImage, ImageGenerationTask, User, APIKey,
    TaskStatus, ServiceProvider, ImageGenerationType, ImageStyle
)
from cache_service import cache_service
from redis_client import redis_client

logger = logging.getLogger(__name__)


class ImageMonitoringService:
    """图像生成监控服务"""
    
    def __init__(self, db: Session):
        self.db = db
        self.cache = cache_service
        self.redis = redis_client
    
    # ========== 生成成功率统计 ==========
    
    def get_generation_success_rate(
        self,
        hours: int = 24,
        provider: Optional[ServiceProvider] = None,
        user_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        获取图像生成成功率统计
        
        Args:
            hours: 统计时间范围（小时）
            provider: 服务提供商过滤
            user_id: 用户过滤
            
        Returns:
            成功率统计数据
        """
        cache_key = f"generation_success_rate:{hours}:{provider}:{user_id}"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            logger.debug(f"Cache hit for success rate: {cache_key}")
            return cached_result
        
        # 时间范围
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        # 构建查询
        query = self.db.query(
            ImageGenerationTask.status,
            func.count(ImageGenerationTask.id).label('count')
        ).filter(ImageGenerationTask.created_at >= start_time)
        
        # 应用过滤条件
        if provider:
            query = query.filter(ImageGenerationTask.provider == provider)
        if user_id:
            query = query.filter(ImageGenerationTask.user_id == user_id)
        
        # 按状态分组
        status_counts = query.group_by(ImageGenerationTask.status).all()
        
        # 计算统计数据
        total_tasks = sum(count.count for count in status_counts)
        completed_tasks = sum(
            count.count for count in status_counts 
            if count.status == TaskStatus.COMPLETED
        )
        failed_tasks = sum(
            count.count for count in status_counts 
            if count.status == TaskStatus.FAILED
        )
        processing_tasks = sum(
            count.count for count in status_counts 
            if count.status in [TaskStatus.PENDING, TaskStatus.PROCESSING]
        )
        
        success_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        failure_rate = (failed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        result = {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'failed_tasks': failed_tasks,
            'processing_tasks': processing_tasks,
            'success_rate': round(success_rate, 2),
            'failure_rate': round(failure_rate, 2),
            'status_distribution': {
                status.status.value: status.count for status in status_counts
            },
            'time_range_hours': hours,
            'provider': provider.value if provider else 'all',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 缓存结果（5分钟）
        self.cache.set(cache_key, result, ttl=300)
        
        logger.info(f"Generated success rate stats: {success_rate}% success rate")
        return result
    
    def get_success_rate_trend(
        self,
        days: int = 7,
        interval_hours: int = 1
    ) -> List[Dict[str, Any]]:
        """
        获取成功率趋势数据
        
        Args:
            days: 统计天数
            interval_hours: 时间间隔（小时）
            
        Returns:
            趋势数据列表
        """
        cache_key = f"success_rate_trend:{days}:{interval_hours}"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            return cached_result
        
        # 使用SQL查询按时间间隔统计
        sql = text("""
            SELECT 
                date_trunc('hour', created_at) as hour,
                status,
                COUNT(*) as count
            FROM image_generation_tasks 
            WHERE created_at >= :start_time
            GROUP BY date_trunc('hour', created_at), status
            ORDER BY hour
        """)
        
        start_time = datetime.utcnow() - timedelta(days=days)
        result = self.db.execute(sql, {"start_time": start_time})
        
        # 组织数据
        trend_data = {}
        for row in result:
            hour_key = row.hour.isoformat()
            if hour_key not in trend_data:
                trend_data[hour_key] = {
                    'timestamp': hour_key,
                    'total': 0,
                    'completed': 0,
                    'failed': 0,
                    'success_rate': 0
                }
            
            trend_data[hour_key]['total'] += row.count
            if row.status == TaskStatus.COMPLETED:
                trend_data[hour_key]['completed'] += row.count
            elif row.status == TaskStatus.FAILED:
                trend_data[hour_key]['failed'] += row.count
        
        # 计算成功率
        for data in trend_data.values():
            if data['total'] > 0:
                data['success_rate'] = round(data['completed'] / data['total'] * 100, 2)
        
        trend_list = list(trend_data.values())
        
        # 缓存结果（10分钟）
        self.cache.set(cache_key, trend_list, ttl=600)
        
        return trend_list
    
    # ========== 平均生成时间统计 ==========
    
    def get_generation_time_stats(
        self,
        hours: int = 24,
        provider: Optional[ServiceProvider] = None
    ) -> Dict[str, Any]:
        """
        获取图像生成时间统计
        
        Args:
            hours: 统计时间范围（小时）
            provider: 服务提供商过滤
            
        Returns:
            生成时间统计数据
        """
        cache_key = f"generation_time_stats:{hours}:{provider}"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            return cached_result
        
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        # 查询已完成的图像生成时间
        query = self.db.query(
            func.avg(PoetryImage.generation_time).label('avg_time'),
            func.min(PoetryImage.generation_time).label('min_time'),
            func.max(PoetryImage.generation_time).label('max_time'),
            func.count(PoetryImage.id).label('count'),
            func.percentile_cont(0.5).within_group(PoetryImage.generation_time).label('median_time'),
            func.percentile_cont(0.95).within_group(PoetryImage.generation_time).label('p95_time')
        ).filter(
            and_(
                PoetryImage.created_at >= start_time,
                PoetryImage.generation_time.isnot(None)
            )
        )
        
        if provider:
            query = query.filter(PoetryImage.provider == provider)
        
        stats = query.first()
        
        # 按服务商分组统计
        provider_stats = self.db.query(
            PoetryImage.provider,
            func.avg(PoetryImage.generation_time).label('avg_time'),
            func.count(PoetryImage.id).label('count')
        ).filter(
            and_(
                PoetryImage.created_at >= start_time,
                PoetryImage.generation_time.isnot(None)
            )
        ).group_by(PoetryImage.provider).all()
        
        result = {
            'avg_generation_time': float(stats.avg_time or 0),
            'min_generation_time': float(stats.min_time or 0),
            'max_generation_time': float(stats.max_time or 0),
            'median_generation_time': float(stats.median_time or 0),
            'p95_generation_time': float(stats.p95_time or 0),
            'total_images': stats.count or 0,
            'provider_breakdown': {
                stat.provider.value: {
                    'avg_time': float(stat.avg_time),
                    'count': stat.count
                } for stat in provider_stats
            },
            'time_range_hours': hours,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 缓存结果（5分钟）
        self.cache.set(cache_key, result, ttl=300)
        
        logger.info(f"Generated time stats: {result['avg_generation_time']:.2f}s avg")
        return result
    
    # ========== 错误率监控 ==========
    
    def get_error_rate_analysis(
        self,
        hours: int = 24
    ) -> Dict[str, Any]:
        """
        获取错误率分析
        
        Args:
            hours: 统计时间范围（小时）
            
        Returns:
            错误分析数据
        """
        cache_key = f"error_rate_analysis:{hours}"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            return cached_result
        
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        # 查询失败任务
        failed_tasks = self.db.query(ImageGenerationTask).filter(
            and_(
                ImageGenerationTask.created_at >= start_time,
                ImageGenerationTask.status == TaskStatus.FAILED
            )
        ).all()
        
        # 分析错误类型
        error_types = {}
        provider_errors = {}
        
        for task in failed_tasks:
            # 错误类型分析
            error_msg = task.error_message or "Unknown error"
            error_key = self._categorize_error(error_msg)
            error_types[error_key] = error_types.get(error_key, 0) + 1
            
            # 按服务商分析
            provider = task.provider.value
            if provider not in provider_errors:
                provider_errors[provider] = {'count': 0, 'errors': {}}
            provider_errors[provider]['count'] += 1
            provider_errors[provider]['errors'][error_key] = \
                provider_errors[provider]['errors'].get(error_key, 0) + 1
        
        # 计算总体错误率
        total_tasks = self.db.query(func.count(ImageGenerationTask.id)).filter(
            ImageGenerationTask.created_at >= start_time
        ).scalar()
        
        error_rate = (len(failed_tasks) / total_tasks * 100) if total_tasks > 0 else 0
        
        result = {
            'total_tasks': total_tasks,
            'failed_tasks': len(failed_tasks),
            'error_rate': round(error_rate, 2),
            'error_types': error_types,
            'provider_errors': provider_errors,
            'time_range_hours': hours,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 缓存结果（5分钟）
        self.cache.set(cache_key, result, ttl=300)
        
        logger.info(f"Generated error analysis: {error_rate}% error rate")
        return result
    
    def _categorize_error(self, error_message: str) -> str:
        """将错误消息分类"""
        error_msg_lower = error_message.lower()
        
        if 'api key' in error_msg_lower or 'authentication' in error_msg_lower:
            return 'authentication_error'
        elif 'quota' in error_msg_lower or 'limit' in error_msg_lower:
            return 'quota_exceeded'
        elif 'timeout' in error_msg_lower:
            return 'timeout_error'
        elif 'network' in error_msg_lower or 'connection' in error_msg_lower:
            return 'network_error'
        elif 'content' in error_msg_lower or 'policy' in error_msg_lower:
            return 'content_policy_violation'
        elif 'server' in error_msg_lower or '500' in error_msg_lower:
            return 'server_error'
        else:
            return 'unknown_error'
    
    # ========== API使用量统计 ==========
    
    def get_api_usage_stats(
        self,
        days: int = 30,
        user_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        获取API使用量统计
        
        Args:
            days: 统计天数
            user_id: 用户过滤
            
        Returns:
            API使用统计数据
        """
        cache_key = f"api_usage_stats:{days}:{user_id}"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            return cached_result
        
        start_time = datetime.utcnow() - timedelta(days=days)
        
        # 基础查询
        base_query = self.db.query(PoetryImage).filter(
            PoetryImage.created_at >= start_time
        )
        
        if user_id:
            base_query = base_query.filter(PoetryImage.user_id == user_id)
        
        # 按服务商统计
        provider_stats = base_query.with_entities(
            PoetryImage.provider,
            func.count(PoetryImage.id).label('count'),
            func.sum(PoetryImage.generation_time).label('total_time')
        ).group_by(PoetryImage.provider).all()
        
        # 按生成类型统计
        type_stats = base_query.with_entities(
            PoetryImage.generation_type,
            func.count(PoetryImage.id).label('count')
        ).group_by(PoetryImage.generation_type).all()
        
        # 按图像尺寸统计
        size_stats = base_query.with_entities(
            PoetryImage.size,
            func.count(PoetryImage.id).label('count')
        ).group_by(PoetryImage.size).all()
        
        # 按用户统计（如果不是单用户查询）
        user_stats = []
        if not user_id:
            user_stats = base_query.join(User).with_entities(
                User.username,
                func.count(PoetryImage.id).label('count'),
                func.avg(PoetryImage.generation_time).label('avg_time')
            ).group_by(User.username).order_by(desc('count')).limit(10).all()
        
        # 每日使用量趋势
        daily_usage = self.db.execute(text("""
            SELECT 
                DATE(created_at) as date,
                provider,
                COUNT(*) as count
            FROM poetry_images 
            WHERE created_at >= :start_time
            GROUP BY DATE(created_at), provider
            ORDER BY date
        """), {"start_time": start_time}).fetchall()
        
        # 组织每日数据
        daily_data = {}
        for row in daily_usage:
            date_str = row.date.isoformat()
            if date_str not in daily_data:
                daily_data[date_str] = {'date': date_str, 'total': 0}
            daily_data[date_str][row.provider] = row.count
            daily_data[date_str]['total'] += row.count
        
        result = {
            'total_generations': sum(stat.count for stat in provider_stats),
            'total_generation_time': sum(float(stat.total_time or 0) for stat in provider_stats),
            'provider_distribution': {
                stat.provider.value: {
                    'count': stat.count,
                    'total_time': float(stat.total_time or 0)
                } for stat in provider_stats
            },
            'type_distribution': {
                stat.generation_type.value: stat.count for stat in type_stats
            },
            'size_distribution': {
                stat.size.value: stat.count for stat in size_stats
            },
            'top_users': [
                {
                    'username': stat.username,
                    'count': stat.count,
                    'avg_time': float(stat.avg_time or 0)
                } for stat in user_stats
            ] if not user_id else [],
            'daily_usage': list(daily_data.values()),
            'time_range_days': days,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 缓存结果（30分钟）
        self.cache.set(cache_key, result, ttl=1800)
        
        logger.info(f"Generated API usage stats: {result['total_generations']} total generations")
        return result
    
    # ========== 系统性能指标 ==========
    
    def get_system_performance_metrics(self) -> Dict[str, Any]:
        """
        获取系统性能指标
        
        Returns:
            系统性能数据
        """
        cache_key = "system_performance_metrics"
        cached_result = self.cache.get(cache_key)
        
        if cached_result:
            return cached_result
        
        # 数据库连接池状态
        db_pool_stats = self._get_db_pool_stats()
        
        # Redis状态
        redis_stats = self._get_redis_stats()
        
        # Celery队列状态
        celery_stats = self._get_celery_queue_stats()
        
        # 最近的任务处理时间
        recent_task_times = self.db.query(
            func.avg(
                func.extract('epoch', ImageGenerationTask.completed_at - ImageGenerationTask.started_at)
            ).label('avg_processing_time')
        ).filter(
            and_(
                ImageGenerationTask.completed_at.isnot(None),
                ImageGenerationTask.started_at.isnot(None),
                ImageGenerationTask.created_at >= datetime.utcnow() - timedelta(hours=1)
            )
        ).scalar()
        
        result = {
            'database': db_pool_stats,
            'redis': redis_stats,
            'celery': celery_stats,
            'avg_task_processing_time': float(recent_task_times or 0),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # 缓存结果（1分钟）
        self.cache.set(cache_key, result, ttl=60)
        
        return result
    
    def _get_db_pool_stats(self) -> Dict[str, Any]:
        """获取数据库连接池统计"""
        try:
            from database import engine
            pool = engine.pool
            
            return {
                'pool_size': pool.size(),
                'checked_in': pool.checkedin(),
                'checked_out': pool.checkedout(),
                'overflow': pool.overflow(),
                'invalid': pool.invalid()
            }
        except Exception as e:
            logger.error(f"Failed to get DB pool stats: {e}")
            return {}
    
    def _get_redis_stats(self) -> Dict[str, Any]:
        """获取Redis统计"""
        try:
            info = self.redis.info()
            return {
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory', 0),
                'used_memory_human': info.get('used_memory_human', '0B'),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'total_commands_processed': info.get('total_commands_processed', 0)
            }
        except Exception as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {}
    
    def _get_celery_queue_stats(self) -> Dict[str, Any]:
        """获取Celery队列统计"""
        try:
            from tasks import celery_app
            
            # 获取队列长度
            inspect = celery_app.control.inspect()
            
            # 活跃任务
            active_tasks = inspect.active()
            
            # 预定任务
            scheduled_tasks = inspect.scheduled()
            
            # 保留任务
            reserved_tasks = inspect.reserved()
            
            return {
                'active_tasks': len(active_tasks or {}),
                'scheduled_tasks': len(scheduled_tasks or {}),
                'reserved_tasks': len(reserved_tasks or {}),
                'workers': list((active_tasks or {}).keys())
            }
        except Exception as e:
            logger.error(f"Failed to get Celery stats: {e}")
            return {}
    
    # ========== 综合监控报告 ==========
    
    def generate_monitoring_report(
        self,
        hours: int = 24
    ) -> Dict[str, Any]:
        """
        生成综合监控报告
        
        Args:
            hours: 报告时间范围（小时）
            
        Returns:
            综合监控报告
        """
        logger.info(f"Generating monitoring report for last {hours} hours")
        
        # 收集各项指标
        success_rate = self.get_generation_success_rate(hours)
        time_stats = self.get_generation_time_stats(hours)
        error_analysis = self.get_error_rate_analysis(hours)
        api_usage = self.get_api_usage_stats(days=hours//24 or 1)
        system_metrics = self.get_system_performance_metrics()
        
        # 生成报告摘要
        summary = {
            'report_period': f"Last {hours} hours",
            'total_tasks': success_rate['total_tasks'],
            'success_rate': success_rate['success_rate'],
            'avg_generation_time': time_stats['avg_generation_time'],
            'error_rate': error_analysis['error_rate'],
            'total_api_calls': api_usage['total_generations'],
            'system_health': self._assess_system_health(system_metrics)
        }
        
        report = {
            'summary': summary,
            'success_rate_stats': success_rate,
            'generation_time_stats': time_stats,
            'error_analysis': error_analysis,
            'api_usage_stats': api_usage,
            'system_performance': system_metrics,
            'generated_at': datetime.utcnow().isoformat(),
            'report_id': f"report_{int(datetime.utcnow().timestamp())}"
        }
        
        # 缓存报告（15分钟）
        cache_key = f"monitoring_report:{hours}"
        self.cache.set(cache_key, report, ttl=900)
        
        logger.info(f"Generated monitoring report: {summary}")
        return report
    
    def _assess_system_health(self, system_metrics: Dict[str, Any]) -> str:
        """评估系统健康状态"""
        try:
            redis_stats = system_metrics.get('redis', {})
            celery_stats = system_metrics.get('celery', {})
            
            # 检查Redis连接
            if not redis_stats:
                return 'unhealthy'
            
            # 检查Celery工作者
            if not celery_stats.get('workers'):
                return 'degraded'
            
            # 检查任务积压
            active_tasks = celery_stats.get('active_tasks', 0)
            if active_tasks > 100:  # 任务积压过多
                return 'degraded'
            
            return 'healthy'
            
        except Exception as e:
            logger.error(f"Failed to assess system health: {e}")
            return 'unknown'