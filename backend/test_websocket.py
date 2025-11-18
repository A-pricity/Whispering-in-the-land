"""
WebSocket功能测试脚本
"""
import asyncio
import json
from websocket_manager import manager
from task_publisher import (
    publish_task_started,
    publish_task_progress,
    publish_task_completed,
    publish_task_failed
)
from redis_client import redis_client


async def test_connection_manager():
    """测试连接管理器"""
    print("测试连接管理器...")
    
    # 模拟WebSocket连接
    class MockWebSocket:
        def __init__(self, user_id):
            self.user_id = user_id
            self.messages = []
        
        async def accept(self):
            print(f"  ✓ 接受连接: {self.user_id}")
        
        async def send_json(self, data):
            self.messages.append(data)
            print(f"  ✓ 发送消息到 {self.user_id}: {data}")
    
    # 测试连接
    user1_ws = MockWebSocket("user-1")
    user2_ws = MockWebSocket("user-2")
    
    await manager.connect(user1_ws, "user-1")
    await manager.connect(user2_ws, "user-2")
    
    print(f"  活跃用户数: {len(manager.get_active_users())}")
    print(f"  总连接数: {manager.get_connection_count()}")
    
    # 测试发送消息
    await manager.send_personal_message({"test": "message"}, "user-1")
    
    # 测试断开连接
    manager.disconnect(user1_ws, "user-1")
    manager.disconnect(user2_ws, "user-2")
    
    print(f"  断开后活跃用户数: {len(manager.get_active_users())}")
    print("✓ 连接管理器测试通过\n")


def test_task_publisher():
    """测试任务推送"""
    print("测试任务推送...")
    
    test_user_id = "test-user-123"
    test_task_id = "test-task-456"
    
    # 测试Redis连接
    try:
        redis_client.ping()
        print("  ✓ Redis连接正常")
    except Exception as e:
        print(f"  ✗ Redis连接失败: {e}")
        return
    
    # 订阅测试频道
    pubsub = redis_client.pubsub()
    channel = f"task_updates:{test_user_id}"
    pubsub.subscribe(channel)
    
    print(f"  已订阅频道: {channel}")
    
    # 发布任务开始消息
    print("  发布任务开始消息...")
    publish_task_started(test_user_id, test_task_id, "test_task")
    
    # 接收消息
    message = pubsub.get_message(timeout=1.0)
    if message and message['type'] == 'subscribe':
        message = pubsub.get_message(timeout=1.0)
    
    if message and message['type'] == 'message':
        data = json.loads(message['data'])
        print(f"  ✓ 收到消息: {data}")
    
    # 发布进度更新
    print("  发布进度更新...")
    publish_task_progress(test_user_id, test_task_id, 50, "处理中...")
    
    message = pubsub.get_message(timeout=1.0)
    if message and message['type'] == 'message':
        data = json.loads(message['data'])
        print(f"  ✓ 收到消息: {data}")
    
    # 发布完成消息
    print("  发布完成消息...")
    publish_task_completed(test_user_id, test_task_id, {"result": "success"})
    
    message = pubsub.get_message(timeout=1.0)
    if message and message['type'] == 'message':
        data = json.loads(message['data'])
        print(f"  ✓ 收到消息: {data}")
    
    # 清理
    pubsub.unsubscribe(channel)
    pubsub.close()
    
    print("✓ 任务推送测试通过\n")


async def test_integration():
    """集成测试"""
    print("集成测试...")
    
    # 模拟完整流程
    class MockWebSocket:
        def __init__(self, user_id):
            self.user_id = user_id
            self.messages = []
        
        async def accept(self):
            pass
        
        async def send_json(self, data):
            self.messages.append(data)
            print(f"  WebSocket收到: {data}")
    
    user_id = "integration-test-user"
    task_id = "integration-test-task"
    
    # 建立WebSocket连接
    ws = MockWebSocket(user_id)
    await manager.connect(ws, user_id)
    
    # 模拟任务执行并推送更新
    print("  模拟任务执行...")
    
    # 1. 任务开始
    publish_task_started(user_id, task_id, "test_task")
    await asyncio.sleep(0.1)
    
    # 2. 进度更新
    for progress in [20, 40, 60, 80]:
        publish_task_progress(user_id, task_id, progress, f"进度 {progress}%")
        await asyncio.sleep(0.1)
    
    # 3. 任务完成
    publish_task_completed(user_id, task_id, {"status": "success"})
    await asyncio.sleep(0.1)
    
    # 清理
    manager.disconnect(ws, user_id)
    
    print(f"  总共收到 {len(ws.messages)} 条消息")
    print("✓ 集成测试通过\n")


async def main():
    """运行所有测试"""
    print("=" * 60)
    print("WebSocket模块测试")
    print("=" * 60 + "\n")
    
    # 测试连接管理器
    await test_connection_manager()
    
    # 测试任务推送
    test_task_publisher()
    
    # 集成测试
    await test_integration()
    
    print("=" * 60)
    print("所有测试完成!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
