"""
测试成就系统WebSocket通知功能
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from uuid import uuid4
from datetime import datetime
from websocket_manager import (
    ConnectionManager,
    MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
    MESSAGE_TYPE_ACHIEVEMENT_PROGRESS,
    MESSAGE_TYPE_ERROR,
    safe_send_achievement_notification
)


class TestConnectionManager:
    """测试连接管理器"""
    
    @pytest.fixture
    def manager(self):
        """创建连接管理器实例"""
        return ConnectionManager()
    
    @pytest.fixture
    def mock_websocket(self):
        """创建模拟WebSocket连接"""
        ws = AsyncMock()
        ws.send_json = AsyncMock()
        return ws
    
    @pytest.mark.asyncio
    async def test_send_personal_message_success(self, manager, mock_websocket):
        """测试成功发送个人消息"""
        user_id = str(uuid4())
        
        # 添加连接
        await manager.connect(mock_websocket, user_id)
        
        # 发送消息
        message = {'type': 'test', 'data': 'hello'}
        result = await manager.send_personal_message(message, user_id)
        
        assert result is True
        mock_websocket.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_send_personal_message_no_connection(self, manager):
        """测试发送消息到不存在的用户"""
        user_id = str(uuid4())
        message = {'type': 'test', 'data': 'hello'}
        
        result = await manager.send_personal_message(message, user_id)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_send_personal_message_connection_error(self, manager, mock_websocket):
        """测试发送消息时连接错误"""
        user_id = str(uuid4())
        
        # 模拟发送失败
        mock_websocket.send_json.side_effect = Exception("Connection error")
        
        await manager.connect(mock_websocket, user_id)
        
        message = {'type': 'test', 'data': 'hello'}
        result = await manager.send_personal_message(message, user_id)
        
        # 应该返回False，并清理断开的连接
        assert result is False
        assert user_id not in manager.active_connections
    
    @pytest.mark.asyncio
    async def test_send_achievement_notification_success(self, manager, mock_websocket):
        """测试成功发送成就通知"""
        user_id = str(uuid4())
        await manager.connect(mock_websocket, user_id)
        
        notification = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
            'achievement_id': str(uuid4()),
            'achievement_name': '测试成就',
            'achievement_description': '这是一个测试成就',
            'points': 10,
            'unlocked_at': datetime.utcnow().isoformat()
        }
        
        result = await manager.send_achievement_notification(user_id, notification)
        
        assert result is True
        mock_websocket.send_json.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_achievement_notification_missing_type(self, manager, mock_websocket):
        """测试发送缺少type字段的成就通知"""
        user_id = str(uuid4())
        await manager.connect(mock_websocket, user_id)
        
        notification = {
            'achievement_id': str(uuid4()),
            'achievement_name': '测试成就'
        }
        
        result = await manager.send_achievement_notification(user_id, notification)
        
        assert result is False
        mock_websocket.send_json.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_send_achievement_notification_invalid_type(self, manager, mock_websocket):
        """测试发送无效类型的成就通知"""
        user_id = str(uuid4())
        await manager.connect(mock_websocket, user_id)
        
        notification = {
            'type': 'invalid_type',
            'achievement_id': str(uuid4())
        }
        
        result = await manager.send_achievement_notification(user_id, notification)
        
        assert result is False
        mock_websocket.send_json.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_send_achievement_progress_notification(self, manager, mock_websocket):
        """测试发送成就进度通知"""
        user_id = str(uuid4())
        await manager.connect(mock_websocket, user_id)
        
        notification = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_PROGRESS,
            'achievement_id': str(uuid4()),
            'achievement_name': '测试成就',
            'progress': 50,
            'current_value': 5,
            'target_value': 10
        }
        
        result = await manager.send_achievement_notification(user_id, notification)
        
        assert result is True
        mock_websocket.send_json.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_broadcast_message(self, manager):
        """测试广播消息"""
        # 创建多个用户连接
        users = [str(uuid4()) for _ in range(3)]
        websockets = []
        
        for user_id in users:
            ws = AsyncMock()
            ws.send_json = AsyncMock()
            await manager.connect(ws, user_id)
            websockets.append(ws)
        
        # 广播消息
        message = {'type': 'broadcast', 'data': 'hello all'}
        success_count = await manager.broadcast(message)
        
        assert success_count == 3
        for ws in websockets:
            ws.send_json.assert_called_once_with(message)
    
    @pytest.mark.asyncio
    async def test_send_error_notification(self, manager, mock_websocket):
        """测试发送错误通知"""
        user_id = str(uuid4())
        await manager.connect(mock_websocket, user_id)
        
        await manager.send_error_notification(user_id, "Test error", "ERR_001")
        
        mock_websocket.send_json.assert_called_once()
        call_args = mock_websocket.send_json.call_args[0][0]
        
        assert call_args['type'] == MESSAGE_TYPE_ERROR
        assert call_args['message'] == "Test error"
        assert call_args['code'] == "ERR_001"


class TestSafeSendAchievementNotification:
    """测试安全发送成就通知函数"""
    
    @pytest.mark.asyncio
    async def test_safe_send_success(self):
        """测试成功发送"""
        user_id = str(uuid4())
        notification = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
            'achievement_id': str(uuid4()),
            'achievement_name': '测试成就'
        }
        
        with patch('websocket_manager.manager') as mock_manager:
            mock_manager.send_achievement_notification = AsyncMock(return_value=True)
            
            result = await safe_send_achievement_notification(user_id, notification)
            
            assert result is True
            mock_manager.send_achievement_notification.assert_called_once_with(
                user_id, notification
            )
    
    @pytest.mark.asyncio
    async def test_safe_send_failure(self):
        """测试发送失败"""
        user_id = str(uuid4())
        notification = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
            'achievement_id': str(uuid4())
        }
        
        with patch('websocket_manager.manager') as mock_manager:
            mock_manager.send_achievement_notification = AsyncMock(return_value=False)
            
            result = await safe_send_achievement_notification(user_id, notification)
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_safe_send_exception(self):
        """测试发送时抛出异常"""
        user_id = str(uuid4())
        notification = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
            'achievement_id': str(uuid4())
        }
        
        with patch('websocket_manager.manager') as mock_manager:
            mock_manager.send_achievement_notification = AsyncMock(
                side_effect=Exception("Unexpected error")
            )
            
            result = await safe_send_achievement_notification(user_id, notification)
            
            # 应该捕获异常并返回False
            assert result is False


class TestAchievementServiceWebSocketIntegration:
    """测试成就服务与WebSocket的集成"""
    
    @pytest.mark.asyncio
    async def test_unlock_achievement_sends_notification(self):
        """测试解锁成就时发送通知"""
        from achievement_service import AchievementService
        from models import Achievement, UserAchievement
        from unittest.mock import MagicMock
        
        # 创建模拟数据库会话
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None
        mock_db.commit = MagicMock()
        
        # 创建模拟成就
        achievement = Achievement(
            id=uuid4(),
            name='测试成就',
            description='测试描述',
            icon_url=None,
            points=10,
            trigger_condition={'event_type': 'quiz_completed', 'threshold': 1}
        )
        
        service = AchievementService(mock_db)
        user_id = uuid4()
        
        with patch('achievement_service.safe_send_achievement_notification') as mock_send:
            mock_send.return_value = True
            
            await service._unlock_achievement(user_id, achievement)
            
            # 验证通知被发送
            mock_send.assert_called_once()
            call_args = mock_send.call_args[0]
            
            assert call_args[0] == str(user_id)
            assert call_args[1]['type'] == MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED
            assert call_args[1]['achievement_name'] == '测试成就'
    
    @pytest.mark.asyncio
    async def test_update_progress_sends_notification(self):
        """测试更新进度时发送通知"""
        from achievement_service import AchievementService
        from models import Achievement, UserAchievement
        from unittest.mock import MagicMock
        
        # 创建模拟数据库会话
        mock_db = MagicMock()
        
        # 创建现有的用户成就记录
        existing_achievement = UserAchievement(
            user_id=uuid4(),
            achievement_id=uuid4(),
            progress=30
        )
        mock_db.query.return_value.filter.return_value.first.return_value = existing_achievement
        mock_db.commit = MagicMock()
        
        # 创建模拟成就
        achievement = Achievement(
            id=existing_achievement.achievement_id,
            name='测试成就',
            description='测试描述',
            icon_url=None,
            points=10,
            trigger_condition={'event_type': 'quiz_completed', 'threshold': 10}
        )
        
        service = AchievementService(mock_db)
        user_id = existing_achievement.user_id
        
        with patch('achievement_service.safe_send_achievement_notification') as mock_send:
            mock_send.return_value = True
            
            await service._update_progress(user_id, achievement, 50)
            
            # 验证通知被发送
            mock_send.assert_called_once()
            call_args = mock_send.call_args[0]
            
            assert call_args[0] == str(user_id)
            assert call_args[1]['type'] == MESSAGE_TYPE_ACHIEVEMENT_PROGRESS
            assert call_args[1]['progress'] == 50


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
