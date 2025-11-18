"""
Redis Pub/Sub订阅器
用于监听任务更新并通过WebSocket推送给客户端
"""
import asyncio
import json
import logging
from redis_client import redis_client
from websocket_manager import manager

logger = logging.getLogger(__name__)


class RedisSubscriber:
    """Redis消息订阅器"""
    
    def __init__(self):
        self.pubsub = None
        self.running = False
    
    async def start(self):
        """启动订阅器"""
        if self.running:
            logger.warning("Redis subscriber is already running")
            return
        
        self.running = True
        logger.info("Starting Redis subscriber...")
        
        try:
            # 创建订阅对象
            self.pubsub = redis_client.pubsub()
            
            # 订阅所有任务更新频道 (使用模式匹配)
            self.pubsub.psubscribe("task_updates:*")
            
            logger.info("Redis subscriber started successfully")
            
            # 开始监听消息
            await self._listen()
            
        except Exception as e:
            logger.error(f"Failed to start Redis subscriber: {e}")
            self.running = False
    
    async def stop(self):
        """停止订阅器"""
        self.running = False
        
        if self.pubsub:
            try:
                self.pubsub.punsubscribe("task_updates:*")
                self.pubsub.close()
                logger.info("Redis subscriber stopped")
            except Exception as e:
                logger.error(f"Error stopping Redis subscriber: {e}")
    
    async def _listen(self):
        """监听Redis消息"""
        logger.info("Listening for Redis messages...")
        
        while self.running:
            try:
                # 使用非阻塞方式获取消息
                message = self.pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                
                if message and message['type'] == 'pmessage':
                    await self._handle_message(message)
                
                # 短暂休眠，避免CPU占用过高
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error in Redis subscriber loop: {e}")
                await asyncio.sleep(1)
    
    async def _handle_message(self, message: dict):
        """处理接收到的消息"""
        try:
            # 解析频道名获取用户ID
            channel = message['channel'].decode() if isinstance(message['channel'], bytes) else message['channel']
            user_id = channel.split(':')[1]
            
            # 解析消息数据
            data_str = message['data'].decode() if isinstance(message['data'], bytes) else message['data']
            data = json.loads(data_str)
            
            logger.info(f"Received message for user {user_id}: {data}")
            
            # 通过WebSocket推送给用户
            await manager.send_personal_message(data, user_id)
            
        except Exception as e:
            logger.error(f"Error handling Redis message: {e}")


# 创建全局订阅器实例
redis_subscriber = RedisSubscriber()


async def start_redis_subscriber():
    """启动Redis订阅器（在应用启动时调用）"""
    await redis_subscriber.start()


async def stop_redis_subscriber():
    """停止Redis订阅器（在应用关闭时调用）"""
    await redis_subscriber.stop()
