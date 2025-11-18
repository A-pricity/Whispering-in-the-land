"""
任务状态推送模块
用于从Celery Worker推送任务更新到WebSocket
"""
import json
import logging
from redis_client import redis_client
from typing import Dict, Any

logger = logging.getLogger(__name__)


def publish_task_update(user_id: str, message: Dict[str, Any]):
    """
    发布任务更新消息到Redis
    
    Args:
        user_id: 用户ID
        message: 消息内容，包含task_id, status, progress等
    """
    try:
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(message))
        logger.info(f"Published task update to {channel}: {message}")
    except Exception as e:
        logger.error(f"Failed to publish task update: {e}")


def publish_task_progress(user_id: str, task_id: str, progress: int, message: str = None):
    """
    发布任务进度更新
    
    Args:
        user_id: 用户ID
        task_id: 任务ID
        progress: 进度百分比 (0-100)
        message: 可选的进度消息
    """
    update_message = {
        "type": "task_progress",
        "task_id": task_id,
        "progress": progress,
        "message": message
    }
    publish_task_update(user_id, update_message)


def publish_task_completed(user_id: str, task_id: str, result: Dict[str, Any] = None):
    """
    发布任务完成消息
    
    Args:
        user_id: 用户ID
        task_id: 任务ID
        result: 任务结果数据
    """
    update_message = {
        "type": "task_completed",
        "task_id": task_id,
        "status": "completed",
        "result": result
    }
    publish_task_update(user_id, update_message)


def publish_task_failed(user_id: str, task_id: str, error: str):
    """
    发布任务失败消息
    
    Args:
        user_id: 用户ID
        task_id: 任务ID
        error: 错误信息
    """
    update_message = {
        "type": "task_failed",
        "task_id": task_id,
        "status": "failed",
        "error": error
    }
    publish_task_update(user_id, update_message)


def publish_task_started(user_id: str, task_id: str, task_type: str):
    """
    发布任务开始消息
    
    Args:
        user_id: 用户ID
        task_id: 任务ID
        task_type: 任务类型
    """
    update_message = {
        "type": "task_started",
        "task_id": task_id,
        "status": "processing",
        "task_type": task_type
    }
    publish_task_update(user_id, update_message)
