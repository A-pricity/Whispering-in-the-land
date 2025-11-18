"""
图像生成速率限制服务
实现用户级生成频率限制、全局并发限制、配额管理和统计
"""
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from fastapi import HTTPException, status, Depends
import redis
import json
import logging
from uuid import UUID

from models import User, UserRole
from database import get_db
from auth import get_current_user
from config import settings

logger = logging.getLogger(__name__)


class ImageGenerationRateLimiter:
    """图像生成速率限制器"""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        # Redis客户端用于存储限制状态
        if redis_client:
            self.redis = redis_client
        else:
            try:
                from redis_client import redis_client
                self.redis = redis_client
            except ImportError:
                logger.warning("Redis not available, using in-memory rate limiting")
                self.redis = None
        
        # 内存存储（Redis不可用时的后备方案）
        self._memory_store = {}
        
        # 速率限制配置
        self.limits = self._get_rate_limits()
    
    def _get_rate_limits(self) -> Dict[str, Dict[str, Any]]:
        """获取速率限制配置"""
        return {
            # 用户级别限制
            UserRole.STUDENT.value: {
                "hourly_limit": 10,      # 每小时10次
                "daily_limit": 50,       # 每天50次
                "monthly_limit": 500,    # 每月500次
                "concurrent_limit": 2,   # 同时最多2个任务
                "cooldown_seconds": 30   # 生成间隔30秒
            },
            UserRole.TEACHER.value: {
                "hourly_limit": 30,      # 每小时30次
                "daily_limit": 200,      # 每天200次
                "monthly_limit": 2000,   # 每月2000次
                "concurrent_limit": 5,   # 同时最多5个任务
                "cooldown_seconds": 10   # 生成间隔10秒
            },
            UserRole.ADMIN.value: {
                "hourly_limit": 100,     # 每小时100次
                "daily_limit": 1000,     # 每天1000次
                "monthly_limit": 10000,  # 每月10000次
                "concurrent_limit": 10,  # 同时最多10个任务
                "cooldown_seconds": 5    # 生成间隔5秒
            },
            # 全局限制
            "global": {
                "concurrent_limit": 50,  # 全局同时最多50个任务
                "hourly_limit": 1000,    # 全局每小时1000次
                "daily_limit": 10000     # 全局每天10000次
            }
        }
    
    def check_user_rate_limit(self, user: User) -> Tuple[bool, Dict[str, Any]]:
        """
        检查用户速率限制
        
        Args:
            user: 用户对象
            
        Returns:
            (是否允许, 限制信息)
        """
        user_limits = self.limits.get(user.role.value, self.limits[UserRole.STUDENT.value])
        user_id = str(user.id)
        
        # 检查各种限制
        checks = {
            "cooldown": self._check_cooldown(user_id, user_limits["cooldown_seconds"]),
            "hourly": self._check_time_limit(user_id, "hour", user_limits["hourly_limit"]),
            "daily": self._check_time_limit(user_id, "day", user_limits["daily_limit"]),
            "monthly": self._check_time_limit(user_id, "month", user_limits["monthly_limit"]),
            "concurrent": self._check_concurrent_limit(user_id, user_limits["concurrent_limit"])
        }
        
        # 检查全局限制
        global_checks = {
            "global_concurrent": self._check_global_concurrent_limit(),
            "global_hourly": self._check_global_time_limit("hour", self.limits["global"]["hourly_limit"]),
            "global_daily": self._check_global_time_limit("day", self.limits["global"]["daily_limit"])
        }
        
        # 合并检查结果
        all_checks = {**checks, **global_checks}
        
        # 找出失败的检查
        failed_checks = {k: v for k, v in all_checks.items() if not v["allowed"]}
        
        if failed_checks:
            # 找出最严格的限制
            most_restrictive = min(failed_checks.values(), key=lambda x: x.get("retry_after", float('inf')))
            
            return False, {
                "error": "rate_limit_exceeded",
                "message": most_restrictive["message"],
                "retry_after": most_restrictive.get("retry_after"),
                "limits": user_limits,
                "current_usage": self._get_user_usage_stats(user_id),
                "failed_checks": list(failed_checks.keys())
            }
        
        return True, {
            "allowed": True,
            "limits": user_limits,
            "current_usage": self._get_user_usage_stats(user_id)
        }
    
    def record_generation_attempt(self, user: User) -> bool:
        """
        记录生成尝试
        
        Args:
            user: 用户对象
            
        Returns:
            是否成功记录
        """
        try:
            user_id = str(user.id)
            now = datetime.utcnow()
            
            # 记录到各个时间窗口
            self._increment_counter(f"user:{user_id}:hour", 3600, now)
            self._increment_counter(f"user:{user_id}:day", 86400, now)
            self._increment_counter(f"user:{user_id}:month", 2592000, now)  # 30天
            
            # 记录全局计数
            self._increment_counter("global:hour", 3600, now)
            self._increment_counter("global:day", 86400, now)
            
            # 记录最后生成时间（用于冷却检查）
            self._set_value(f"user:{user_id}:last_generation", now.timestamp(), 3600)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to record generation attempt: {e}")
            return False
    
    def start_generation_task(self, user: User, task_id: str) -> bool:
        """
        开始生成任务（记录并发任务）
        
        Args:
            user: 用户对象
            task_id: 任务ID
            
        Returns:
            是否成功开始
        """
        try:
            user_id = str(user.id)
            
            # 添加到用户并发任务集合
            self._add_to_set(f"user:{user_id}:active_tasks", task_id, 3600)
            
            # 添加到全局并发任务集合
            self._add_to_set("global:active_tasks", task_id, 3600)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to start generation task: {e}")
            return False
    
    def complete_generation_task(self, user: User, task_id: str) -> bool:
        """
        完成生成任务（移除并发任务记录）
        
        Args:
            user: 用户对象
            task_id: 任务ID
            
        Returns:
            是否成功完成
        """
        try:
            user_id = str(user.id)
            
            # 从用户并发任务集合中移除
            self._remove_from_set(f"user:{user_id}:active_tasks", task_id)
            
            # 从全局并发任务集合中移除
            self._remove_from_set("global:active_tasks", task_id)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to complete generation task: {e}")
            return False
    
    def _check_cooldown(self, user_id: str, cooldown_seconds: int) -> Dict[str, Any]:
        """检查冷却时间"""
        try:
            last_generation = self._get_value(f"user:{user_id}:last_generation")
            
            if last_generation:
                last_time = datetime.fromtimestamp(float(last_generation))
                time_passed = (datetime.utcnow() - last_time).total_seconds()
                
                if time_passed < cooldown_seconds:
                    return {
                        "allowed": False,
                        "message": f"请等待{cooldown_seconds - int(time_passed)}秒后再次生成",
                        "retry_after": cooldown_seconds - int(time_passed)
                    }
            
            return {"allowed": True}
            
        except Exception as e:
            logger.error(f"Failed to check cooldown: {e}")
            return {"allowed": True}  # 检查失败时允许通过
    
    def _check_time_limit(self, user_id: str, period: str, limit: int) -> Dict[str, Any]:
        """检查时间窗口限制"""
        try:
            current_count = self._get_counter(f"user:{user_id}:{period}")
            
            if current_count >= limit:
                period_names = {"hour": "小时", "day": "天", "month": "月"}
                return {
                    "allowed": False,
                    "message": f"已达到每{period_names[period]}{limit}次的生成限制",
                    "current_count": current_count,
                    "limit": limit
                }
            
            return {
                "allowed": True,
                "current_count": current_count,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to check time limit: {e}")
            return {"allowed": True}
    
    def _check_concurrent_limit(self, user_id: str, limit: int) -> Dict[str, Any]:
        """检查用户并发限制"""
        try:
            active_count = self._get_set_size(f"user:{user_id}:active_tasks")
            
            if active_count >= limit:
                return {
                    "allowed": False,
                    "message": f"同时进行的生成任务已达到上限（{limit}个）",
                    "current_count": active_count,
                    "limit": limit
                }
            
            return {
                "allowed": True,
                "current_count": active_count,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to check concurrent limit: {e}")
            return {"allowed": True}
    
    def _check_global_concurrent_limit(self) -> Dict[str, Any]:
        """检查全局并发限制"""
        try:
            active_count = self._get_set_size("global:active_tasks")
            limit = self.limits["global"]["concurrent_limit"]
            
            if active_count >= limit:
                return {
                    "allowed": False,
                    "message": "系统繁忙，请稍后重试",
                    "current_count": active_count,
                    "limit": limit
                }
            
            return {
                "allowed": True,
                "current_count": active_count,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to check global concurrent limit: {e}")
            return {"allowed": True}
    
    def _check_global_time_limit(self, period: str, limit: int) -> Dict[str, Any]:
        """检查全局时间窗口限制"""
        try:
            current_count = self._get_counter(f"global:{period}")
            
            if current_count >= limit:
                period_names = {"hour": "小时", "day": "天"}
                return {
                    "allowed": False,
                    "message": f"系统每{period_names[period]}生成量已达上限，请稍后重试",
                    "current_count": current_count,
                    "limit": limit
                }
            
            return {
                "allowed": True,
                "current_count": current_count,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"Failed to check global time limit: {e}")
            return {"allowed": True}
    
    def _get_user_usage_stats(self, user_id: str) -> Dict[str, Any]:
        """获取用户使用统计"""
        try:
            return {
                "hourly_count": self._get_counter(f"user:{user_id}:hour"),
                "daily_count": self._get_counter(f"user:{user_id}:day"),
                "monthly_count": self._get_counter(f"user:{user_id}:month"),
                "active_tasks": self._get_set_size(f"user:{user_id}:active_tasks")
            }
        except Exception as e:
            logger.error(f"Failed to get user usage stats: {e}")
            return {}
    
    def get_quota_info(self, user: User) -> Dict[str, Any]:
        """
        获取用户配额信息
        
        Args:
            user: 用户对象
            
        Returns:
            配额信息
        """
        user_limits = self.limits.get(user.role.value, self.limits[UserRole.STUDENT.value])
        usage_stats = self._get_user_usage_stats(str(user.id))
        
        return {
            "limits": user_limits,
            "usage": usage_stats,
            "remaining": {
                "hourly": max(0, user_limits["hourly_limit"] - usage_stats.get("hourly_count", 0)),
                "daily": max(0, user_limits["daily_limit"] - usage_stats.get("daily_count", 0)),
                "monthly": max(0, user_limits["monthly_limit"] - usage_stats.get("monthly_count", 0)),
                "concurrent": max(0, user_limits["concurrent_limit"] - usage_stats.get("active_tasks", 0))
            }
        }
    
    # Redis/内存存储抽象方法
    
    def _increment_counter(self, key: str, ttl: int, timestamp: datetime):
        """增加计数器"""
        if self.redis:
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, ttl)
            pipe.execute()
        else:
            # 内存存储
            if key not in self._memory_store:
                self._memory_store[key] = {"count": 0, "expires": timestamp + timedelta(seconds=ttl)}
            
            if datetime.utcnow() > self._memory_store[key]["expires"]:
                self._memory_store[key] = {"count": 1, "expires": timestamp + timedelta(seconds=ttl)}
            else:
                self._memory_store[key]["count"] += 1
    
    def _get_counter(self, key: str) -> int:
        """获取计数器值"""
        if self.redis:
            value = self.redis.get(key)
            return int(value) if value else 0
        else:
            # 内存存储
            if key in self._memory_store:
                if datetime.utcnow() <= self._memory_store[key]["expires"]:
                    return self._memory_store[key]["count"]
                else:
                    del self._memory_store[key]
            return 0
    
    def _set_value(self, key: str, value: Any, ttl: int):
        """设置值"""
        if self.redis:
            self.redis.setex(key, ttl, str(value))
        else:
            # 内存存储
            self._memory_store[key] = {
                "value": value,
                "expires": datetime.utcnow() + timedelta(seconds=ttl)
            }
    
    def _get_value(self, key: str) -> Optional[str]:
        """获取值"""
        if self.redis:
            value = self.redis.get(key)
            return value.decode() if value else None
        else:
            # 内存存储
            if key in self._memory_store:
                if datetime.utcnow() <= self._memory_store[key]["expires"]:
                    return str(self._memory_store[key]["value"])
                else:
                    del self._memory_store[key]
            return None
    
    def _add_to_set(self, key: str, value: str, ttl: int):
        """添加到集合"""
        if self.redis:
            pipe = self.redis.pipeline()
            pipe.sadd(key, value)
            pipe.expire(key, ttl)
            pipe.execute()
        else:
            # 内存存储
            if key not in self._memory_store:
                self._memory_store[key] = {
                    "set": set(),
                    "expires": datetime.utcnow() + timedelta(seconds=ttl)
                }
            
            if datetime.utcnow() > self._memory_store[key]["expires"]:
                self._memory_store[key] = {
                    "set": {value},
                    "expires": datetime.utcnow() + timedelta(seconds=ttl)
                }
            else:
                self._memory_store[key]["set"].add(value)
    
    def _remove_from_set(self, key: str, value: str):
        """从集合中移除"""
        if self.redis:
            self.redis.srem(key, value)
        else:
            # 内存存储
            if key in self._memory_store and datetime.utcnow() <= self._memory_store[key]["expires"]:
                self._memory_store[key]["set"].discard(value)
    
    def _get_set_size(self, key: str) -> int:
        """获取集合大小"""
        if self.redis:
            return self.redis.scard(key)
        else:
            # 内存存储
            if key in self._memory_store:
                if datetime.utcnow() <= self._memory_store[key]["expires"]:
                    return len(self._memory_store[key]["set"])
                else:
                    del self._memory_store[key]
            return 0


# 全局速率限制器实例
_rate_limiter = None


def get_rate_limiter() -> ImageGenerationRateLimiter:
    """获取速率限制器实例"""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = ImageGenerationRateLimiter()
    return _rate_limiter


def check_generation_rate_limit(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    依赖注入：检查图像生成速率限制
    
    Args:
        current_user: 当前用户
        
    Returns:
        用户对象（如果通过限制检查）
        
    Raises:
        HTTPException: 如果超出速率限制
    """
    rate_limiter = get_rate_limiter()
    allowed, info = rate_limiter.check_user_rate_limit(current_user)
    
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=info,
            headers={"Retry-After": str(info.get("retry_after", 60))}
        )
    
    return current_user


def record_generation_start(user: User, task_id: str) -> bool:
    """
    记录生成开始
    
    Args:
        user: 用户对象
        task_id: 任务ID
        
    Returns:
        是否成功记录
    """
    rate_limiter = get_rate_limiter()
    
    # 记录生成尝试
    rate_limiter.record_generation_attempt(user)
    
    # 开始任务跟踪
    return rate_limiter.start_generation_task(user, task_id)


def record_generation_complete(user: User, task_id: str) -> bool:
    """
    记录生成完成
    
    Args:
        user: 用户对象
        task_id: 任务ID
        
    Returns:
        是否成功记录
    """
    rate_limiter = get_rate_limiter()
    return rate_limiter.complete_generation_task(user, task_id)


def get_user_quota_info(user: User) -> Dict[str, Any]:
    """
    获取用户配额信息
    
    Args:
        user: 用户对象
        
    Returns:
        配额信息
    """
    rate_limiter = get_rate_limiter()
    return rate_limiter.get_quota_info(user)