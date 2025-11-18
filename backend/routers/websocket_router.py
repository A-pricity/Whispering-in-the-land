"""
WebSocket路由
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, status
from fastapi.exceptions import HTTPException
from websocket_manager import manager
from auth import verify_token
import logging
import json

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_current_user_ws(token: str = Query(...)):
    """
    从WebSocket查询参数中验证JWT令牌
    
    Args:
        token: JWT令牌
    
    Returns:
        用户信息字典
    
    Raises:
        HTTPException: 令牌无效时抛出
    """
    try:
        payload = verify_token(token)
        return payload
    except Exception as e:
        logger.error(f"WebSocket authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str, token: str = Query(...)):
    """
    WebSocket端点
    
    客户端连接示例:
    ws://localhost:8000/api/v1/ws/{user_id}?token={jwt_token}
    
    Args:
        websocket: WebSocket连接对象
        user_id: 用户ID
        token: JWT令牌（通过查询参数传递）
    """
    try:
        # 验证用户身份
        user_payload = await get_current_user_ws(token)
        
        # 验证用户ID是否匹配
        if user_payload.get("sub") != user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            logger.warning(f"User ID mismatch: {user_payload.get('sub')} != {user_id}")
            return
        
        # 建立连接
        await manager.connect(websocket, user_id)
        
        # 发送连接成功消息
        await websocket.send_json({
            "type": "connection_established",
            "message": "WebSocket连接已建立",
            "user_id": user_id
        })
        
        try:
            # 保持连接并处理心跳
            while True:
                # 接收客户端消息
                data = await websocket.receive_text()
                
                # 处理心跳
                if data == "ping":
                    await websocket.send_text("pong")
                    logger.debug(f"Heartbeat from user {user_id}")
                
                # 处理其他消息类型
                else:
                    try:
                        message = json.loads(data)
                        message_type = message.get("type")
                        
                        if message_type == "subscribe_task":
                            # 客户端订阅特定任务的更新
                            task_id = message.get("task_id")
                            logger.info(f"User {user_id} subscribed to task {task_id}")
                            await websocket.send_json({
                                "type": "subscription_confirmed",
                                "task_id": task_id
                            })
                        
                        elif message_type == "unsubscribe_task":
                            # 客户端取消订阅任务
                            task_id = message.get("task_id")
                            logger.info(f"User {user_id} unsubscribed from task {task_id}")
                            await websocket.send_json({
                                "type": "unsubscription_confirmed",
                                "task_id": task_id
                            })
                        
                        else:
                            logger.warning(f"Unknown message type from user {user_id}: {message_type}")
                    
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON from user {user_id}: {data}")
        
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for user {user_id}")
        
        finally:
            # 断开连接
            manager.disconnect(websocket, user_id)
    
    except HTTPException as e:
        # 认证失败，关闭连接
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        logger.warning(f"WebSocket authentication failed for user {user_id}")
    
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        try:
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        except:
            pass


@router.get("/ws/stats")
async def get_websocket_stats():
    """
    获取WebSocket连接统计信息
    
    Returns:
        连接统计数据
    """
    return {
        "active_users": len(manager.get_active_users()),
        "total_connections": manager.get_connection_count(),
        "users": manager.get_active_users()
    }
