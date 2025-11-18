"""
性能优化工具模块
提供数据库查询优化、缓存管理等性能优化功能
"""
from functools import wraps
from typing import Callable, Any, Optional
import time
import logging
from sqlalchemy.orm import Session, Query
from sqlalchemy import event
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


class QueryPerformanceMonitor:
    """查询性能监控器"""
    
    def __init__(self, slow_query_threshold: float = 1.0):
        """
        初始化性能监控器
        
        Args:
            slow_query_threshold: 慢查询阈值（秒），超过此时间的查询会被记录
        """
        self.slow_query_threshold = slow_query_threshold
        self.enabled = False
    
    def enable(self):
        """启用查询性能监控"""
        if not self.enabled:
            event.listen(Engine, "before_cursor_execute", self._before_cursor_execute)
            event.listen(Engine, "after_cursor_execute", self._after_cursor_execute)
            self.enabled = True
            logger.info("Query performance monitoring enabled")
    
    def disable(self):
        """禁用查询性能监控"""
        if self.enabled:
            event.remove(Engine, "before_cursor_execute", self._before_cursor_execute)
            event.remove(Engine, "after_cursor_execute", self._after_cursor_execute)
            self.enabled = False
            logger.info("Query performance monitoring disabled")
    
    def _before_cursor_execute(self, conn, cursor, statement, parameters, context, executemany):
        """查询执行前的钩子"""
        context._query_start_time = time.time()
    
    def _after_cursor_execute(self, conn, cursor, statement, parameters, context, executemany):
        """查询执行后的钩子"""
        total_time = time.time() - context._query_start_time
        
        if total_time > self.slow_query_threshold:
            logger.warning(
                f"Slow query detected ({total_time:.3f}s):\n"
                f"Statement: {statement}\n"
                f"Parameters: {parameters}"
            )


class QueryOptimizer:
    """查询优化器"""
    
    @staticmethod
    def optimize_pagination(query: Query, page: int, page_size: int, max_page_size: int = 100):
        """
        优化分页查询
        
        Args:
            query: SQLAlchemy查询对象
            page: 页码（从1开始）
            page_size: 每页数量
            max_page_size: 最大每页数量
            
        Returns:
            tuple: (优化后的查询, 总数, 实际页码, 实际每页数量)
        """
        # 限制每页数量
        page_size = min(page_size, max_page_size)
        page = max(1, page)
        
        # 先获取总数（使用优化的count查询）
        count_query = query.with_entities(query.column_descriptions[0]['entity'].id)
        total = count_query.count()
        
        # 计算偏移量
        offset = (page - 1) * page_size
        
        # 应用分页
        paginated_query = query.offset(offset).limit(page_size)
        
        return paginated_query, total, page, page_size
    
    @staticmethod
    def add_eager_loading(query: Query, *relationships):
        """
        添加预加载关系，避免N+1查询问题
        
        Args:
            query: SQLAlchemy查询对象
            *relationships: 要预加载的关系
            
        Returns:
            Query: 添加了预加载的查询对象
        """
        from sqlalchemy.orm import joinedload
        
        for relationship in relationships:
            query = query.options(joinedload(relationship))
        
        return query
    
    @staticmethod
    def batch_load_related(db: Session, items: list, relationship_attr: str, related_model, related_id_attr: str = 'id'):
        """
        批量加载关联数据，避免N+1查询
        
        Args:
            db: 数据库会话
            items: 主对象列表
            relationship_attr: 关联属性名
            related_model: 关联模型类
            related_id_attr: 关联ID属性名
            
        Returns:
            dict: 关联对象字典 {id: object}
        """
        # 收集所有关联ID
        related_ids = list(set([
            getattr(item, relationship_attr) 
            for item in items 
            if getattr(item, relationship_attr, None) is not None
        ]))
        
        if not related_ids:
            return {}
        
        # 批量查询关联对象
        related_objects = db.query(related_model).filter(
            getattr(related_model, related_id_attr).in_(related_ids)
        ).all()
        
        # 构建字典
        return {getattr(obj, related_id_attr): obj for obj in related_objects}


def measure_time(func: Callable) -> Callable:
    """
    装饰器：测量函数执行时间
    
    Args:
        func: 要测量的函数
        
    Returns:
        Callable: 包装后的函数
    """
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            elapsed_time = time.time() - start_time
            logger.info(f"{func.__name__} executed in {elapsed_time:.3f}s")
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            elapsed_time = time.time() - start_time
            logger.info(f"{func.__name__} executed in {elapsed_time:.3f}s")
    
    # 判断是否为异步函数
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper


class BatchProcessor:
    """批处理器"""
    
    @staticmethod
    def process_in_batches(items: list, batch_size: int, processor: Callable):
        """
        分批处理数据
        
        Args:
            items: 要处理的数据列表
            batch_size: 每批数量
            processor: 处理函数，接收一批数据作为参数
            
        Returns:
            list: 所有批次的处理结果
        """
        results = []
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            batch_result = processor(batch)
            results.extend(batch_result if isinstance(batch_result, list) else [batch_result])
        
        return results
    
    @staticmethod
    def chunk_list(items: list, chunk_size: int):
        """
        将列表分块
        
        Args:
            items: 要分块的列表
            chunk_size: 每块大小
            
        Yields:
            list: 每个块
        """
        for i in range(0, len(items), chunk_size):
            yield items[i:i + chunk_size]


class CacheHelper:
    """缓存辅助工具"""
    
    @staticmethod
    def generate_cache_key(prefix: str, *args, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            prefix: 键前缀
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            str: 缓存键
        """
        import hashlib
        import json
        
        # 构建键的组成部分
        key_parts = [prefix]
        
        # 添加位置参数
        for arg in args:
            key_parts.append(str(arg))
        
        # 添加关键字参数（排序以保证一致性）
        if kwargs:
            sorted_kwargs = sorted(kwargs.items())
            kwargs_str = json.dumps(sorted_kwargs, sort_keys=True)
            key_parts.append(kwargs_str)
        
        # 生成最终键
        key_string = ':'.join(key_parts)
        
        # 如果键太长，使用哈希
        if len(key_string) > 200:
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}:{key_hash}"
        
        return key_string


# 全局性能监控器实例
performance_monitor = QueryPerformanceMonitor(slow_query_threshold=1.0)


def enable_performance_monitoring():
    """启用性能监控"""
    performance_monitor.enable()


def disable_performance_monitoring():
    """禁用性能监控"""
    performance_monitor.disable()
