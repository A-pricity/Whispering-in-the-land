"""
WebSocket连接管理器
"""
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set, Any
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

# 消息类型常量
MESSAGE_TYPE_TASK_UPDATE = "task_update"
MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED = "achievement_unlocked"
MESSAGE_TYPE_ACHIEVEMENT_PROGRESS = "achievement_progress"
MESSAGE_TYPE_ERROR = "error"


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 用户ID -> WebSocket连接集合
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """建立WebSocket连接"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        logger.info(f"WebSocket connected for user {user_id}. Total connections: {len(self.active_connections[user_id])}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """断开WebSocket连接"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            
            # 如果该用户没有活跃连接了，删除用户记录
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
            
            logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal_message(self, message: dict, user_id: str) -> bool:
        """
        发送个人消息到指定用户的所有连接
        
        Args:
            message: 要发送的消息字典
            user_id: 目标用户ID
        
        Returns:
            bool: 是否成功发送到至少一个连接
        """
        if user_id not in self.active_connections:
            logger.warning(f"User {user_id} has no active connections")
            return False
        
        disconnected = []
        success_count = 0
        
        for connection in self.active_connections[user_id]:
            try:
                await connection.send_json(message)
                success_count += 1
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for user {user_id}")
                disconnected.append(connection)
            except Exception as e:
                logger.error(f"Failed to send message to user {user_id}: {e}")
                disconnected.append(connection)
        
        # 清理断开的连接
        for connection in disconnected:
            self.disconnect(connection, user_id)
        
        if success_count > 0:
            logger.debug(f"Message sent to {success_count} connection(s) for user {user_id}")
            return True
        else:
            logger.warning(f"Failed to send message to any connection for user {user_id}")
            return False
    
    async def broadcast(self, message: dict) -> int:
        """
        广播消息到所有连接
        
        Args:
            message: 要广播的消息字典
        
        Returns:
            int: 成功接收消息的用户数量
        """
        success_count = 0
        for user_id in list(self.active_connections.keys()):
            if await self.send_personal_message(message, user_id):
                success_count += 1
        
        logger.info(f"Broadcast message sent to {success_count} user(s)")
        return success_count
    
    def get_active_users(self) -> list:
        """获取所有活跃用户ID列表"""
        return list(self.active_connections.keys())
    
    def get_connection_count(self, user_id: str = None) -> int:
        """获取连接数量"""
        if user_id:
            return len(self.active_connections.get(user_id, set()))
        return sum(len(connections) for connections in self.active_connections.values())
    
    async def send_achievement_notification(self, user_id: str, notification_data: Dict[str, Any]) -> bool:
        """
        发送成就通知（带降级处理）
        
        Args:
            user_id: 用户ID
            notification_data: 通知数据
        
        Returns:
            bool: 是否成功发送
        """
        try:
            # 确保消息包含type字段
            if 'type' not in notification_data:
                logger.warning(f"Achievement notification missing 'type' field for user {user_id}")
                return False
            
            # 验证消息类型
            msg_type = notification_data.get('type')
            if msg_type not in [MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED, MESSAGE_TYPE_ACHIEVEMENT_PROGRESS]:
                logger.warning(f"Invalid achievement message type: {msg_type}")
                return False
            
            # 尝试发送消息
            success = await self.send_personal_message(notification_data, user_id)
            
            if not success:
                logger.warning(
                    f"Failed to send achievement notification to user {user_id}. "
                    f"User will see achievement on next page refresh."
                )
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending achievement notification to user {user_id}: {e}")
            return False
    
    async def send_error_notification(self, user_id: str, error_message: str, error_code: str = None):
        """
        发送错误通知
        
        Args:
            user_id: 用户ID
            error_message: 错误消息
            error_code: 错误代码（可选）
        """
        try:
            error_data = {
                'type': MESSAGE_TYPE_ERROR,
                'message': error_message,
                'timestamp': str(datetime.utcnow())
            }
            
            if error_code:
                error_data['code'] = error_code
            
            await self.send_personal_message(error_data, user_id)
            
        except Exception as e:
            logger.error(f"Failed to send error notification to user {user_id}: {e}")


# 创建全局连接管理器实例
manager = ConnectionManager()


# 辅助函数：安全地发送成就通知
async def safe_send_achievement_notification(user_id: str, notification_data: Dict[str, Any]) -> bool:
    """
    安全地发送成就通知，包含完整的错误处理
    
    Args:
        user_id: 用户ID
        notification_data: 通知数据
    
    Returns:
        bool: 是否成功发送
    """
    try:
        return await manager.send_achievement_notification(user_id, notification_data)
    except Exception as e:
        logger.error(f"Unexpected error in safe_send_achievement_notification: {e}")
        return False
