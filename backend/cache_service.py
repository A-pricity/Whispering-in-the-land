"""
缓存服务模块

提供Redis缓存策略，支持热点数据缓存和缓存失效
"""
import json
import pickle
from typing import Any, Optional, Callable
from functools import wraps
from datetime import timedelta
import logging

from redis_client import redis_client

logger = logging.getLogger(__name__)


class CacheService:
    """缓存服务"""
    
    # 缓存键前缀
    PREFIX_POETRY = "poetry:"
    PREFIX_POETRY_LIST = "poetry_list:"
    PREFIX_USER = "user:"
    PREFIX_CLASS = "class:"
    PREFIX_EXERCISE = "exercise:"
    PREFIX_TEACHING_MATERIAL = "material:"
    PREFIX_QUIZ = "quiz:"
    PREFIX_ACHIEVEMENT = "achievement:"
    PREFIX_IMAGE_PROMPT = "image_prompt:"
    PREFIX_IMAGE_URL = "image_url:"
    PREFIX_IMAGE_TASK = "image_task:"
    PREFIX_IMAGE_ANALYSIS = "image_analysis:"
    
    # 默认过期时间（秒）
    DEFAULT_TTL = 3600  # 1小时
    SHORT_TTL = 300  # 5分钟
    LONG_TTL = 86400  # 24小时
    VERY_LONG_TTL = 604800  # 7天
    
    def __init__(self, redis_client=redis_client):
        self.redis = redis_client
    
    def _make_key(self, prefix: str, identifier: str) -> str:
        """
        生成缓存键
        
        Args:
            prefix: 键前缀
            identifier: 标识符
            
        Returns:
            完整的缓存键
        """
        return f"{prefix}{identifier}"
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，不存在返回None
        """
        try:
            value = self.redis.get(key)
            if value:
                # 尝试JSON解析
                try:
                    return json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    # 如果不是JSON，尝试pickle反序列化
                    try:
                        return pickle.loads(value)
                    except:
                        return value
            return None
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒）
            
        Returns:
            是否成功
        """
        try:
            # 尝试JSON序列化
            try:
                serialized = json.dumps(value, default=str)
            except (TypeError, ValueError):
                # 如果JSON序列化失败，使用pickle
                serialized = pickle.dumps(value)
            
            self.redis.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功
        """
        try:
            self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        删除匹配模式的所有缓存
        
        Args:
            pattern: 键模式（支持通配符*）
            
        Returns:
            删除的键数量
        """
        try:
            keys = self.redis.keys(pattern)
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error deleting cache pattern {pattern}: {e}")
            return 0
    
    def exists(self, key: str) -> bool:
        """
        检查缓存是否存在
        
        Args:
            key: 缓存键
            
        Returns:
            是否存在
        """
        try:
            return self.redis.exists(key) > 0
        except Exception as e:
            logger.error(f"Error checking cache key {key}: {e}")
            return False
    
    # ========== 诗词缓存 ==========
    
    def get_poetry(self, poetry_id: str) -> Optional[dict]:
        """获取诗词缓存"""
        key = self._make_key(self.PREFIX_POETRY, poetry_id)
        return self.get(key)
    
    def set_poetry(self, poetry_id: str, poetry_data: dict, ttl: int = DEFAULT_TTL) -> bool:
        """设置诗词缓存"""
        key = self._make_key(self.PREFIX_POETRY, poetry_id)
        return self.set(key, poetry_data, ttl)
    
    def delete_poetry(self, poetry_id: str) -> bool:
        """删除诗词缓存"""
        key = self._make_key(self.PREFIX_POETRY, poetry_id)
        return self.delete(key)
    
    def get_poetry_list(self, user_id: str, filters_hash: str) -> Optional[dict]:
        """
        获取诗词列表缓存
        
        Args:
            user_id: 用户ID
            filters_hash: 筛选条件的哈希值
        """
        key = self._make_key(self.PREFIX_POETRY_LIST, f"{user_id}:{filters_hash}")
        return self.get(key)
    
    def set_poetry_list(self, user_id: str, filters_hash: str, data: dict, ttl: int = SHORT_TTL) -> bool:
        """
        设置诗词列表缓存
        
        Args:
            user_id: 用户ID
            filters_hash: 筛选条件的哈希值
            data: 列表数据
            ttl: 过期时间（默认5分钟）
        """
        key = self._make_key(self.PREFIX_POETRY_LIST, f"{user_id}:{filters_hash}")
        return self.set(key, data, ttl)
    
    def invalidate_poetry_list(self, user_id: str) -> int:
        """
        使用户的所有诗词列表缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除的缓存数量
        """
        pattern = self._make_key(self.PREFIX_POETRY_LIST, f"{user_id}:*")
        return self.delete_pattern(pattern)
    
    # ========== 用户缓存 ==========
    
    def get_user(self, user_id: str) -> Optional[dict]:
        """获取用户信息缓存"""
        key = self._make_key(self.PREFIX_USER, user_id)
        return self.get(key)
    
    def set_user(self, user_id: str, user_data: dict, ttl: int = LONG_TTL) -> bool:
        """设置用户信息缓存"""
        key = self._make_key(self.PREFIX_USER, user_id)
        return self.set(key, user_data, ttl)
    
    def delete_user(self, user_id: str) -> bool:
        """删除用户信息缓存"""
        key = self._make_key(self.PREFIX_USER, user_id)
        return self.delete(key)
    
    # ========== 班级缓存 ==========
    
    def get_class(self, class_id: str) -> Optional[dict]:
        """获取班级信息缓存"""
        key = self._make_key(self.PREFIX_CLASS, class_id)
        return self.get(key)
    
    def set_class(self, class_id: str, class_data: dict, ttl: int = DEFAULT_TTL) -> bool:
        """设置班级信息缓存"""
        key = self._make_key(self.PREFIX_CLASS, class_id)
        return self.set(key, class_data, ttl)
    
    def delete_class(self, class_id: str) -> bool:
        """删除班级信息缓存"""
        key = self._make_key(self.PREFIX_CLASS, class_id)
        return self.delete(key)
    
    def get_class_students(self, class_id: str) -> Optional[list]:
        """获取班级学生列表缓存"""
        key = self._make_key(self.PREFIX_CLASS, f"{class_id}:students")
        return self.get(key)
    
    def set_class_students(self, class_id: str, students_data: list, ttl: int = SHORT_TTL) -> bool:
        """设置班级学生列表缓存"""
        key = self._make_key(self.PREFIX_CLASS, f"{class_id}:students")
        return self.set(key, students_data, ttl)
    
    def invalidate_class_students(self, class_id: str) -> bool:
        """使班级学生列表缓存失效"""
        key = self._make_key(self.PREFIX_CLASS, f"{class_id}:students")
        return self.delete(key)
    
    # ========== 练习题缓存 ==========
    
    def get_exercises_by_poetry(self, poetry_id: str) -> Optional[list]:
        """获取诗词的练习题列表缓存"""
        key = self._make_key(self.PREFIX_EXERCISE, f"poetry:{poetry_id}")
        return self.get(key)
    
    def set_exercises_by_poetry(self, poetry_id: str, exercises_data: list, ttl: int = DEFAULT_TTL) -> bool:
        """设置诗词的练习题列表缓存"""
        key = self._make_key(self.PREFIX_EXERCISE, f"poetry:{poetry_id}")
        return self.set(key, exercises_data, ttl)
    
    def invalidate_exercises_by_poetry(self, poetry_id: str) -> bool:
        """使诗词的练习题列表缓存失效"""
        key = self._make_key(self.PREFIX_EXERCISE, f"poetry:{poetry_id}")
        return self.delete(key)
    
    # ========== 教学材料缓存 ==========
    
    def get_materials_by_poetry(self, poetry_id: str) -> Optional[list]:
        """获取诗词的教学材料列表缓存"""
        key = self._make_key(self.PREFIX_TEACHING_MATERIAL, f"poetry:{poetry_id}")
        return self.get(key)
    
    def set_materials_by_poetry(self, poetry_id: str, materials_data: list, ttl: int = DEFAULT_TTL) -> bool:
        """设置诗词的教学材料列表缓存"""
        key = self._make_key(self.PREFIX_TEACHING_MATERIAL, f"poetry:{poetry_id}")
        return self.set(key, materials_data, ttl)
    
    def invalidate_materials_by_poetry(self, poetry_id: str) -> bool:
        """使诗词的教学材料列表缓存失效"""
        key = self._make_key(self.PREFIX_TEACHING_MATERIAL, f"poetry:{poetry_id}")
        return self.delete(key)
    
    # ========== 测验缓存 ==========
    
    def get_quiz(self, quiz_id: str) -> Optional[dict]:
        """获取测验缓存"""
        key = self._make_key(self.PREFIX_QUIZ, quiz_id)
        return self.get(key)
    
    def set_quiz(self, quiz_id: str, quiz_data: dict, ttl: int = DEFAULT_TTL) -> bool:
        """设置测验缓存"""
        key = self._make_key(self.PREFIX_QUIZ, quiz_id)
        return self.set(key, quiz_data, ttl)
    
    def delete_quiz(self, quiz_id: str) -> bool:
        """删除测验缓存"""
        key = self._make_key(self.PREFIX_QUIZ, quiz_id)
        return self.delete(key)
    
    # ========== 成就缓存 ==========
    
    def get_user_achievements(self, user_id: str) -> Optional[dict]:
        """获取用户成就缓存"""
        key = self._make_key(self.PREFIX_ACHIEVEMENT, f"user:{user_id}")
        return self.get(key)
    
    def set_user_achievements(self, user_id: str, achievements_data: dict, ttl: int = DEFAULT_TTL) -> bool:
        """设置用户成就缓存"""
        key = self._make_key(self.PREFIX_ACHIEVEMENT, f"user:{user_id}")
        return self.set(key, achievements_data, ttl)
    
    def invalidate_user_achievements(self, user_id: str) -> bool:
        """使用户成就缓存失效"""
        key = self._make_key(self.PREFIX_ACHIEVEMENT, f"user:{user_id}")
        return self.delete(key)
    
    # ========== 图像生成缓存 ==========
    
    def get_image_prompt(self, prompt_hash: str) -> Optional[dict]:
        """
        获取提示词缓存
        
        Args:
            prompt_hash: 提示词参数的哈希值
            
        Returns:
            缓存的提示词数据
        """
        key = self._make_key(self.PREFIX_IMAGE_PROMPT, prompt_hash)
        return self.get(key)
    
    def set_image_prompt(
        self,
        prompt_hash: str,
        prompt_data: dict,
        ttl: int = LONG_TTL
    ) -> bool:
        """
        设置提示词缓存
        
        Args:
            prompt_hash: 提示词参数的哈希值
            prompt_data: 提示词数据（包含prompt、analysis等）
            ttl: 过期时间（默认24小时）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_PROMPT, prompt_hash)
        return self.set(key, prompt_data, ttl)
    
    def get_image_url_cache(self, image_id: str) -> Optional[str]:
        """
        获取图像URL缓存
        
        Args:
            image_id: 图像ID
            
        Returns:
            缓存的图像URL
        """
        key = self._make_key(self.PREFIX_IMAGE_URL, image_id)
        return self.get(key)
    
    def set_image_url_cache(
        self,
        image_id: str,
        image_url: str,
        ttl: int = VERY_LONG_TTL
    ) -> bool:
        """
        设置图像URL缓存
        
        Args:
            image_id: 图像ID
            image_url: 图像URL
            ttl: 过期时间（默认7天）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_URL, image_id)
        return self.set(key, image_url, ttl)
    
    def delete_image_url_cache(self, image_id: str) -> bool:
        """
        删除图像URL缓存
        
        Args:
            image_id: 图像ID
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_URL, image_id)
        return self.delete(key)
    
    def get_image_task_status(self, task_id: str) -> Optional[dict]:
        """
        获取图像生成任务状态缓存
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态数据
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, task_id)
        return self.get(key)
    
    def set_image_task_status(
        self,
        task_id: str,
        task_data: dict,
        ttl: int = SHORT_TTL
    ) -> bool:
        """
        设置图像生成任务状态缓存
        
        Args:
            task_id: 任务ID
            task_data: 任务状态数据
            ttl: 过期时间（默认5分钟）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, task_id)
        return self.set(key, task_data, ttl)
    
    def delete_image_task_status(self, task_id: str) -> bool:
        """
        删除图像生成任务状态缓存
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, task_id)
        return self.delete(key)
    
    def get_image_analysis_cache(self, analysis_hash: str) -> Optional[dict]:
        """
        获取图像意境分析缓存
        
        Args:
            analysis_hash: 分析参数的哈希值
            
        Returns:
            缓存的分析结果
        """
        key = self._make_key(self.PREFIX_IMAGE_ANALYSIS, analysis_hash)
        return self.get(key)
    
    def set_image_analysis_cache(
        self,
        analysis_hash: str,
        analysis_data: dict,
        ttl: int = LONG_TTL
    ) -> bool:
        """
        设置图像意境分析缓存
        
        Args:
            analysis_hash: 分析参数的哈希值
            analysis_data: 分析结果数据
            ttl: 过期时间（默认24小时）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_ANALYSIS, analysis_hash)
        return self.set(key, analysis_data, ttl)
    
    def get_user_image_list_cache(
        self,
        user_id: str,
        filters_hash: str
    ) -> Optional[dict]:
        """
        获取用户图像列表缓存
        
        Args:
            user_id: 用户ID
            filters_hash: 筛选条件的哈希值
            
        Returns:
            缓存的图像列表数据
        """
        key = self._make_key(self.PREFIX_IMAGE_URL, f"list:{user_id}:{filters_hash}")
        return self.get(key)
    
    def set_user_image_list_cache(
        self,
        user_id: str,
        filters_hash: str,
        list_data: dict,
        ttl: int = SHORT_TTL
    ) -> bool:
        """
        设置用户图像列表缓存
        
        Args:
            user_id: 用户ID
            filters_hash: 筛选条件的哈希值
            list_data: 列表数据
            ttl: 过期时间（默认5分钟）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_URL, f"list:{user_id}:{filters_hash}")
        return self.set(key, list_data, ttl)
    
    def invalidate_user_image_list_cache(self, user_id: str) -> int:
        """
        使用户的所有图像列表缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除的缓存数量
        """
        pattern = self._make_key(self.PREFIX_IMAGE_URL, f"list:{user_id}:*")
        return self.delete_pattern(pattern)
    
    def get_image_generation_stats_cache(self, user_id: str) -> Optional[dict]:
        """
        获取用户图像生成统计缓存
        
        Args:
            user_id: 用户ID
            
        Returns:
            统计数据
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, f"stats:{user_id}")
        return self.get(key)
    
    def set_image_generation_stats_cache(
        self,
        user_id: str,
        stats_data: dict,
        ttl: int = DEFAULT_TTL
    ) -> bool:
        """
        设置用户图像生成统计缓存
        
        Args:
            user_id: 用户ID
            stats_data: 统计数据
            ttl: 过期时间（默认1小时）
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, f"stats:{user_id}")
        return self.set(key, stats_data, ttl)
    
    def invalidate_image_generation_stats_cache(self, user_id: str) -> bool:
        """
        使用户图像生成统计缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        key = self._make_key(self.PREFIX_IMAGE_TASK, f"stats:{user_id}")
        return self.delete(key)
    
    # ========== 缓存统计 ==========
    
    def get_cache_stats(self) -> dict:
        """
        获取缓存统计信息
        
        Returns:
            缓存统计字典
        """
        try:
            info = self.redis.info('stats')
            return {
                "total_keys": self.redis.dbsize(),
                "hits": info.get('keyspace_hits', 0),
                "misses": info.get('keyspace_misses', 0),
                "hit_rate": self._calculate_hit_rate(
                    info.get('keyspace_hits', 0),
                    info.get('keyspace_misses', 0)
                )
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    def _calculate_hit_rate(self, hits: int, misses: int) -> float:
        """计算缓存命中率"""
        total = hits + misses
        if total == 0:
            return 0.0
        return round((hits / total) * 100, 2)
    
    def clear_all_cache(self) -> bool:
        """
        清空所有缓存（慎用！）
        
        Returns:
            是否成功
        """
        try:
            self.redis.flushdb()
            logger.warning("All cache cleared!")
            return True
        except Exception as e:
            logger.error(f"Error clearing all cache: {e}")
            return False


# 全局缓存服务实例
cache_service = CacheService()


# ========== 缓存装饰器 ==========

def cached(prefix: str, ttl: int = CacheService.DEFAULT_TTL, key_func: Optional[Callable] = None):
    """
    缓存装饰器
    
    Args:
        prefix: 缓存键前缀
        ttl: 过期时间（秒）
        key_func: 自定义键生成函数
        
    Example:
        @cached(prefix="user:", ttl=3600)
        def get_user_by_id(user_id: str):
            # 查询数据库
            return user_data
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            if key_func:
                cache_key = f"{prefix}{key_func(*args, **kwargs)}"
            else:
                # 默认使用第一个参数作为键
                cache_key = f"{prefix}{args[0] if args else 'default'}"
            
            # 尝试从缓存获取
            cached_value = cache_service.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit: {cache_key}")
                return cached_value
            
            # 缓存未命中，执行函数
            logger.debug(f"Cache miss: {cache_key}")
            result = func(*args, **kwargs)
            
            # 存入缓存
            if result is not None:
                cache_service.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


def cache_invalidate(prefix: str, key_func: Optional[Callable] = None):
    """
    缓存失效装饰器
    
    在函数执行后使相关缓存失效
    
    Args:
        prefix: 缓存键前缀
        key_func: 自定义键生成函数
        
    Example:
        @cache_invalidate(prefix="user:")
        def update_user(user_id: str, data: dict):
            # 更新数据库
            return updated_user
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 执行函数
            result = func(*args, **kwargs)
            
            # 使缓存失效
            if key_func:
                cache_key = f"{prefix}{key_func(*args, **kwargs)}"
            else:
                cache_key = f"{prefix}{args[0] if args else 'default'}"
            
            cache_service.delete(cache_key)
            logger.debug(f"Cache invalidated: {cache_key}")
            
            return result
        
        return wrapper
    return decorator


# ========== 便捷函数 ==========

def get_cached_poetry(poetry_id: str) -> Optional[dict]:
    """获取缓存的诗词"""
    return cache_service.get_poetry(poetry_id)


def cache_poetry(poetry_id: str, poetry_data: dict):
    """缓存诗词"""
    cache_service.set_poetry(poetry_id, poetry_data)


def invalidate_poetry_cache(poetry_id: str):
    """使诗词缓存失效"""
    cache_service.delete_poetry(poetry_id)


def get_cached_user(user_id: str) -> Optional[dict]:
    """获取缓存的用户信息"""
    return cache_service.get_user(user_id)


def cache_user(user_id: str, user_data: dict):
    """缓存用户信息"""
    cache_service.set_user(user_id, user_data)


def invalidate_user_cache(user_id: str):
    """使用户缓存失效"""
    cache_service.delete_user(user_id)


def get_cache_stats() -> dict:
    """获取缓存统计"""
    return cache_service.get_cache_stats()
