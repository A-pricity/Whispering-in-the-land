"""
图像生成专用Celery Worker配置
"""
from tasks import celery_app
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 图像生成Worker配置
IMAGE_WORKER_CONFIG = {
    # Worker基础配置
    'worker_concurrency': 2,  # 并发数较低，因为图像生成比较耗资源
    'worker_prefetch_multiplier': 1,  # 预取数量设为1，避免任务堆积
    'worker_max_tasks_per_child': 50,  # 每个子进程最多处理50个任务后重启
    'worker_max_memory_per_child': 500000,  # 500MB内存限制
    
    # 队列配置
    'worker_queues': ['image_generation'],  # 只处理图像生成队列
    
    # 任务配置
    'task_acks_late': True,  # 任务完成后才确认
    'worker_disable_rate_limits': False,  # 启用速率限制
    
    # 监控配置
    'worker_send_task_events': True,  # 发送任务事件
    'task_send_sent_event': True,     # 发送任务发送事件
    
    # 日志配置
    'worker_log_level': 'INFO',
    'worker_hijack_root_logger': False,
}

def start_image_worker():
    """启动图像生成Worker"""
    logger.info("Starting image generation worker...")
    
    # 应用配置
    celery_app.conf.update(IMAGE_WORKER_CONFIG)
    
    # 启动Worker
    celery_app.worker_main([
        'worker',
        '--loglevel=info',
        '--queues=image_generation',
        '--concurrency=2',
        '--prefetch-multiplier=1',
        '--max-tasks-per-child=50',
        '--max-memory-per-child=500000',
        '--without-gossip',  # 禁用gossip协议减少网络开销
        '--without-mingle',  # 禁用mingle减少启动时间
        '--without-heartbeat',  # 禁用心跳减少网络开销
    ])

if __name__ == '__main__':
    start_image_worker()