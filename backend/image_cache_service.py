"""
图像生成缓存服务

专门为图像生成功能提供缓存策略，包括：
1. 提示词缓存 - 缓存相同参数的提示词构建结果
2. 图像URL缓存 - 缓存生成的图像URL
3. 任务状态缓存 - 缓存任务执行状态
4. 意境分析缓存 - 缓存AI分析结果
"""
import hashlib
import json
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
import logging

from cache_service import cache_service
from models import Poetry, ImageGenerationType, ImageStyle, ImageSize, ImageQuality

logger = logging.getLogger(__name__)


class ImageCacheService:
    """图像生成缓存服务"""
    
    def __init__(self):
        self.cache = cache_service
    
    # ========== 提示词缓存 ==========
    
    def get_cached_prompt(
        self,
        poetry_id: str,
        generation_type: ImageGenerationType,
        style: ImageStyle,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存的提示词构建结果
        
        Args:
            poetry_id: 诗词ID
            generation_type: 生成类型
            style: 艺术风格
            user_description: 用户描述
            knowledge_points: 知识点列表
            
        Returns:
            缓存的提示词数据，包含prompt、analysis等
        """
        prompt_hash = self._generate_prompt_hash(
            poetry_id, generation_type, style, user_description, knowledge_points
        )
        
        cached_data = self.cache.get_image_prompt(prompt_hash)
        if cached_data:
            logger.debug(f"Prompt cache hit for hash: {prompt_hash}")
            return cached_data
        
        logger.debug(f"Prompt cache miss for hash: {prompt_hash}")
        return None
    
    def cache_prompt_result(
        self,
        poetry_id: str,
        generation_type: ImageGenerationType,
        style: ImageStyle,
        prompt_data: Dict[str, Any],
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None,
        ttl: int = 86400  # 24小时
    ) -> bool:
        """
        缓存提示词构建结果
        
        Args:
            poetry_id: 诗词ID
            generation_type: 生成类型
            style: 艺术风格
            prompt_data: 提示词数据
            user_description: 用户描述
            knowledge_points: 知识点列表
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        prompt_hash = self._generate_prompt_hash(
            poetry_id, generation_type, style, user_description, knowledge_points
        )
        
        # 添加缓存时间戳
        cache_data = {
            **prompt_data,
            "cached_at": datetime.now().isoformat(),
            "cache_key": prompt_hash
        }
        
        success = self.cache.set_image_prompt(prompt_hash, cache_data, ttl)
        if success:
            logger.info(f"Cached prompt result for hash: {prompt_hash}")
        else:
            logger.error(f"Failed to cache prompt result for hash: {prompt_hash}")
        
        return success
    
    def _generate_prompt_hash(
        self,
        poetry_id: str,
        generation_type: ImageGenerationType,
        style: ImageStyle,
        user_description: Optional[str] = None,
        knowledge_points: Optional[List[str]] = None
    ) -> str:
        """
        生成提示词参数的哈希值
        
        Args:
            poetry_id: 诗词ID
            generation_type: 生成类型
            style: 艺术风格
            user_description: 用户描述
            knowledge_points: 知识点列表
            
        Returns:
            哈希值字符串
        """
        # 构建哈希输入
        hash_input = {
            "poetry_id": str(poetry_id),
            "generation_type": generation_type.value,
            "style": style.value,
            "user_description": user_description or "",
            "knowledge_points": sorted(knowledge_points or [])
        }
        
        # 生成JSON字符串并计算哈希
        json_str = json.dumps(hash_input, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(json_str.encode()).hexdigest()[:16]
    
    # ========== 图像URL缓存 ==========
    
    def get_cached_image_url(self, image_id: str) -> Optional[str]:
        """
        获取缓存的图像URL
        
        Args:
            image_id: 图像ID
            
        Returns:
            图像URL
        """
        url = self.cache.get_image_url_cache(image_id)
        if url:
            logger.debug(f"Image URL cache hit for ID: {image_id}")
        else:
            logger.debug(f"Image URL cache miss for ID: {image_id}")
        return url
    
    def cache_image_url(
        self,
        image_id: str,
        image_url: str,
        ttl: int = 604800  # 7天
    ) -> bool:
        """
        缓存图像URL
        
        Args:
            image_id: 图像ID
            image_url: 图像URL
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        success = self.cache.set_image_url_cache(image_id, image_url, ttl)
        if success:
            logger.info(f"Cached image URL for ID: {image_id}")
        else:
            logger.error(f"Failed to cache image URL for ID: {image_id}")
        return success
    
    def invalidate_image_url(self, image_id: str) -> bool:
        """
        使图像URL缓存失效
        
        Args:
            image_id: 图像ID
            
        Returns:
            是否成功
        """
        success = self.cache.delete_image_url_cache(image_id)
        if success:
            logger.info(f"Invalidated image URL cache for ID: {image_id}")
        return success
    
    # ========== 任务状态缓存 ==========
    
    def get_cached_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存的任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态数据
        """
        task_data = self.cache.get_image_task_status(task_id)
        if task_data:
            logger.debug(f"Task status cache hit for ID: {task_id}")
        else:
            logger.debug(f"Task status cache miss for ID: {task_id}")
        return task_data
    
    def cache_task_status(
        self,
        task_id: str,
        status: str,
        progress: int = 0,
        result_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        ttl: int = 300  # 5分钟
    ) -> bool:
        """
        缓存任务状态
        
        Args:
            task_id: 任务ID
            status: 任务状态
            progress: 进度百分比
            result_data: 结果数据
            error_message: 错误信息
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        task_data = {
            "task_id": task_id,
            "status": status,
            "progress": progress,
            "updated_at": datetime.now().isoformat()
        }
        
        if result_data:
            task_data["result"] = result_data
        
        if error_message:
            task_data["error"] = error_message
        
        success = self.cache.set_image_task_status(task_id, task_data, ttl)
        if success:
            logger.debug(f"Cached task status for ID: {task_id}, status: {status}")
        else:
            logger.error(f"Failed to cache task status for ID: {task_id}")
        return success
    
    def invalidate_task_status(self, task_id: str) -> bool:
        """
        使任务状态缓存失效
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功
        """
        success = self.cache.delete_image_task_status(task_id)
        if success:
            logger.info(f"Invalidated task status cache for ID: {task_id}")
        return success
    
    # ========== 意境分析缓存 ==========
    
    def get_cached_analysis(
        self,
        poetry_id: str,
        user_description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存的意境分析结果
        
        Args:
            poetry_id: 诗词ID
            user_description: 用户描述
            
        Returns:
            分析结果
        """
        analysis_hash = self._generate_analysis_hash(poetry_id, user_description)
        
        cached_data = self.cache.get_image_analysis_cache(analysis_hash)
        if cached_data:
            logger.debug(f"Analysis cache hit for hash: {analysis_hash}")
            return cached_data
        
        logger.debug(f"Analysis cache miss for hash: {analysis_hash}")
        return None
    
    def cache_analysis_result(
        self,
        poetry_id: str,
        analysis_data: Dict[str, Any],
        user_description: Optional[str] = None,
        ttl: int = 86400  # 24小时
    ) -> bool:
        """
        缓存意境分析结果
        
        Args:
            poetry_id: 诗词ID
            analysis_data: 分析结果
            user_description: 用户描述
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        analysis_hash = self._generate_analysis_hash(poetry_id, user_description)
        
        # 添加缓存时间戳
        cache_data = {
            **analysis_data,
            "cached_at": datetime.now().isoformat(),
            "cache_key": analysis_hash
        }
        
        success = self.cache.set_image_analysis_cache(analysis_hash, cache_data, ttl)
        if success:
            logger.info(f"Cached analysis result for hash: {analysis_hash}")
        else:
            logger.error(f"Failed to cache analysis result for hash: {analysis_hash}")
        
        return success
    
    def _generate_analysis_hash(
        self,
        poetry_id: str,
        user_description: Optional[str] = None
    ) -> str:
        """
        生成分析参数的哈希值
        
        Args:
            poetry_id: 诗词ID
            user_description: 用户描述
            
        Returns:
            哈希值字符串
        """
        hash_input = {
            "poetry_id": str(poetry_id),
            "user_description": user_description or ""
        }
        
        json_str = json.dumps(hash_input, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(json_str.encode()).hexdigest()[:16]
    
    # ========== 用户图像列表缓存 ==========
    
    def get_cached_user_image_list(
        self,
        user_id: str,
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存的用户图像列表
        
        Args:
            user_id: 用户ID
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            列表数据
        """
        filters_hash = self._generate_filters_hash(filters, page, page_size)
        
        cached_data = self.cache.get_user_image_list_cache(user_id, filters_hash)
        if cached_data:
            logger.debug(f"Image list cache hit for user: {user_id}")
            return cached_data
        
        logger.debug(f"Image list cache miss for user: {user_id}")
        return None
    
    def cache_user_image_list(
        self,
        user_id: str,
        list_data: Dict[str, Any],
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20,
        ttl: int = 300  # 5分钟
    ) -> bool:
        """
        缓存用户图像列表
        
        Args:
            user_id: 用户ID
            list_data: 列表数据
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        filters_hash = self._generate_filters_hash(filters, page, page_size)
        
        # 添加缓存时间戳
        cache_data = {
            **list_data,
            "cached_at": datetime.now().isoformat()
        }
        
        success = self.cache.set_user_image_list_cache(user_id, filters_hash, cache_data, ttl)
        if success:
            logger.debug(f"Cached image list for user: {user_id}")
        else:
            logger.error(f"Failed to cache image list for user: {user_id}")
        return success
    
    def invalidate_user_image_list(self, user_id: str) -> int:
        """
        使用户的所有图像列表缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除的缓存数量
        """
        count = self.cache.invalidate_user_image_list_cache(user_id)
        if count > 0:
            logger.info(f"Invalidated {count} image list caches for user: {user_id}")
        return count
    
    def _generate_filters_hash(
        self,
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> str:
        """
        生成筛选条件的哈希值
        
        Args:
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            哈希值字符串
        """
        hash_input = {
            "filters": filters or {},
            "page": page,
            "page_size": page_size
        }
        
        json_str = json.dumps(hash_input, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()[:12]
    
    # ========== 统计缓存 ==========
    
    def get_cached_generation_stats(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存的用户图像生成统计
        
        Args:
            user_id: 用户ID
            
        Returns:
            统计数据
        """
        stats_data = self.cache.get_image_generation_stats_cache(user_id)
        if stats_data:
            logger.debug(f"Generation stats cache hit for user: {user_id}")
        else:
            logger.debug(f"Generation stats cache miss for user: {user_id}")
        return stats_data
    
    def cache_generation_stats(
        self,
        user_id: str,
        stats_data: Dict[str, Any],
        ttl: int = 3600  # 1小时
    ) -> bool:
        """
        缓存用户图像生成统计
        
        Args:
            user_id: 用户ID
            stats_data: 统计数据
            ttl: 缓存时间（秒）
            
        Returns:
            是否成功
        """
        # 添加缓存时间戳
        cache_data = {
            **stats_data,
            "cached_at": datetime.now().isoformat()
        }
        
        success = self.cache.set_image_generation_stats_cache(user_id, cache_data, ttl)
        if success:
            logger.debug(f"Cached generation stats for user: {user_id}")
        else:
            logger.error(f"Failed to cache generation stats for user: {user_id}")
        return success
    
    def invalidate_generation_stats(self, user_id: str) -> bool:
        """
        使用户图像生成统计缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        success = self.cache.invalidate_image_generation_stats_cache(user_id)
        if success:
            logger.info(f"Invalidated generation stats cache for user: {user_id}")
        return success
    
    # ========== 批量操作 ==========
    
    def invalidate_all_user_caches(self, user_id: str) -> Dict[str, int]:
        """
        使用户的所有相关缓存失效
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除统计
        """
        result = {
            "image_lists": self.invalidate_user_image_list(user_id),
            "generation_stats": 1 if self.invalidate_generation_stats(user_id) else 0
        }
        
        total = sum(result.values())
        logger.info(f"Invalidated {total} caches for user: {user_id}")
        
        return result
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """
        获取图像缓存统计信息
        
        Returns:
            缓存统计
        """
        try:
            # 获取各类缓存的键数量
            prompt_keys = len(self.cache.redis.keys(f"{self.cache.PREFIX_IMAGE_PROMPT}*"))
            url_keys = len(self.cache.redis.keys(f"{self.cache.PREFIX_IMAGE_URL}*"))
            task_keys = len(self.cache.redis.keys(f"{self.cache.PREFIX_IMAGE_TASK}*"))
            analysis_keys = len(self.cache.redis.keys(f"{self.cache.PREFIX_IMAGE_ANALYSIS}*"))
            
            return {
                "prompt_cache_keys": prompt_keys,
                "url_cache_keys": url_keys,
                "task_cache_keys": task_keys,
                "analysis_cache_keys": analysis_keys,
                "total_image_cache_keys": prompt_keys + url_keys + task_keys + analysis_keys
            }
        except Exception as e:
            logger.error(f"Failed to get cache statistics: {e}")
            return {}
    
    def clear_expired_caches(self) -> Dict[str, int]:
        """
        清理过期的缓存（手动清理，Redis会自动过期）
        
        Returns:
            清理统计
        """
        # 这里可以实现一些自定义的清理逻辑
        # 比如清理超过一定时间的任务状态缓存
        
        try:
            # 清理超过1小时的任务状态缓存
            task_pattern = f"{self.cache.PREFIX_IMAGE_TASK}*"
            task_keys = self.cache.redis.keys(task_pattern)
            
            expired_tasks = 0
            for key in task_keys:
                try:
                    ttl = self.cache.redis.ttl(key)
                    if ttl == -1:  # 没有过期时间的键
                        self.cache.redis.delete(key)
                        expired_tasks += 1
                except:
                    continue
            
            return {
                "expired_task_caches": expired_tasks
            }
        except Exception as e:
            logger.error(f"Failed to clear expired caches: {e}")
            return {}


# 全局图像缓存服务实例
image_cache_service = ImageCacheService()