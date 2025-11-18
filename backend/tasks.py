"""
Celery异步任务配置
"""
from celery import Celery
from config import settings

# 创建Celery应用
celery_app = Celery(
    'poetry_platform',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# 配置Celery
import sys
import platform

# Windows平台特殊配置
is_windows = platform.system() == 'Windows'

celery_config = {
    'task_serializer': 'json',
    'accept_content': ['json'],
    'result_serializer': 'json',
    'timezone': 'Asia/Shanghai',
    'enable_utc': True,
    'task_track_started': True,
    'task_time_limit': settings.CELERY_TASK_TIME_LIMIT,
    'worker_prefetch_multiplier': 4,
    'worker_max_tasks_per_child': 1000,
    'broker_connection_retry_on_startup': True,
    
    # 队列配置
    'task_routes': {
        # 图像生成任务使用专用队列
        'generate_poetry_image': {'queue': 'image_generation'},
        'regenerate_poetry_image': {'queue': 'image_generation'},
        
        # 其他任务使用默认队列
        'syllabus_tasks.*': {'queue': 'default'},
        'teaching_material_tasks.*': {'queue': 'default'},
        'exercise_tasks.*': {'queue': 'default'},
        'course_design_tasks.*': {'queue': 'default'},
        'encouragement_tasks.*': {'queue': 'default'},
    },
    
    # 队列定义
    'task_queues': {
        'default': {
            'exchange': 'default',
            'exchange_type': 'direct',
            'routing_key': 'default',
        },
        'image_generation': {
            'exchange': 'image_generation',
            'exchange_type': 'direct',
            'routing_key': 'image_generation',
            # 图像生成队列特殊配置
            'queue_arguments': {
                'x-max-priority': 10,  # 支持优先级
                'x-message-ttl': 3600000,  # 消息TTL 1小时
            }
        },
    },
    
    # 任务优先级配置
    'task_default_priority': 5,
    'worker_disable_rate_limits': False,
    
    # 图像生成任务特殊配置
    'task_annotations': {
        'generate_poetry_image': {
            'rate_limit': '10/m',  # 每分钟最多10个任务
            'time_limit': 600,     # 10分钟超时
            'soft_time_limit': 540, # 9分钟软超时
            'priority': 8,         # 高优先级
        },
        'regenerate_poetry_image': {
            'rate_limit': '15/m',  # 再生成可以稍微频繁一些
            'time_limit': 600,
            'soft_time_limit': 540,
            'priority': 7,
        },
    },
}

# Windows不支持软超时，只在非Windows平台设置
if not is_windows:
    celery_config['task_soft_time_limit'] = settings.CELERY_TASK_SOFT_TIME_LIMIT

# Windows需要使用solo池
if is_windows:
    celery_config['worker_pool'] = 'solo'

celery_app.conf.update(**celery_config)

# 手动导入任务模块以注册任务
try:
    import syllabus_tasks
    import teaching_material_tasks
    import exercise_tasks
    import course_design_tasks
    import encouragement_tasks
    import image_generation_tasks  # 导入图像生成任务
except ImportError as e:
    import logging
    logging.warning(f"Failed to import task module: {e}")


# 示例任务
@celery_app.task(bind=True)
def test_task(self):
    """测试任务"""
    return {"status": "success", "message": "Celery is working!"}


if __name__ == '__main__':
    celery_app.start()

# 图像生成队列监控函数
def get_image_generation_queue_status():
    """获取图像生成队列状态"""
    try:
        from celery import current_app
        
        # 获取队列信息
        inspect = current_app.control.inspect()
        
        # 获取活跃任务
        active_tasks = inspect.active()
        image_active = 0
        if active_tasks:
            for worker, tasks in active_tasks.items():
                for task in tasks:
                    if task.get('name') in ['generate_poetry_image', 'regenerate_poetry_image']:
                        image_active += 1
        
        # 获取等待任务
        reserved_tasks = inspect.reserved()
        image_reserved = 0
        if reserved_tasks:
            for worker, tasks in reserved_tasks.items():
                for task in tasks:
                    if task.get('name') in ['generate_poetry_image', 'regenerate_poetry_image']:
                        image_reserved += 1
        
        return {
            'active_tasks': image_active,
            'reserved_tasks': image_reserved,
            'total_pending': image_active + image_reserved
        }
        
    except Exception as e:
        logger.error(f"Failed to get queue status: {e}")
        return {
            'active_tasks': 0,
            'reserved_tasks': 0,
            'total_pending': 0,
            'error': str(e)
        }


# 清理失败任务的工具函数
def cleanup_failed_image_tasks():
    """清理失败的图像生成任务"""
    try:
        from database import get_db
        from models import ImageGenerationTask, TaskStatus
        from datetime import datetime, timedelta
        
        db = next(get_db())
        
        # 清理24小时前的失败任务
        cutoff_time = datetime.utcnow() - timedelta(hours=24)
        
        failed_tasks = db.query(ImageGenerationTask).filter(
            ImageGenerationTask.status == TaskStatus.FAILED,
            ImageGenerationTask.created_at < cutoff_time
        ).all()
        
        for task in failed_tasks:
            db.delete(task)
        
        db.commit()
        db.close()
        
        logger.info(f"Cleaned up {len(failed_tasks)} failed image generation tasks")
        return len(failed_tasks)
        
    except Exception as e:
        logger.error(f"Failed to cleanup failed tasks: {e}")
        return 0


# 定期清理任务（可以通过cron调用）
@celery_app.task(name='cleanup_failed_image_tasks')
def cleanup_failed_image_tasks_periodic():
    """定期清理失败的图像生成任务"""
    return cleanup_failed_image_tasks()