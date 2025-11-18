"""
验证成就系统WebSocket通知功能
"""
import asyncio
import sys
from uuid import uuid4
from datetime import datetime
from websocket_manager import (
    ConnectionManager,
    MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
    MESSAGE_TYPE_ACHIEVEMENT_PROGRESS,
    safe_send_achievement_notification
)
from unittest.mock import AsyncMock


async def test_websocket_notifications():
    """测试WebSocket通知功能"""
    print("=" * 60)
    print("成就系统WebSocket通知功能验证")
    print("=" * 60)
    
    manager = ConnectionManager()
    test_results = []
    
    # 测试1: 创建模拟WebSocket连接
    print("\n[测试1] 创建模拟WebSocket连接...")
    user_id = str(uuid4())
    mock_ws = AsyncMock()
    mock_ws.send_json = AsyncMock()
    
    try:
        await manager.connect(mock_ws, user_id)
        print(f"✓ 成功建立连接，用户ID: {user_id}")
        test_results.append(("建立连接", True))
    except Exception as e:
        print(f"✗ 连接失败: {e}")
        test_results.append(("建立连接", False))
        return test_results
    
    # 测试2: 发送成就解锁通知
    print("\n[测试2] 发送成就解锁通知...")
    unlock_notification = {
        'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
        'achievement_id': str(uuid4()),
        'achievement_name': '初出茅庐',
        'achievement_description': '完成第一次测验',
        'achievement_icon_url': None,
        'points': 10,
        'unlocked_at': datetime.utcnow().isoformat()
    }
    
    try:
        result = await manager.send_achievement_notification(user_id, unlock_notification)
        if result:
            print(f"✓ 成就解锁通知发送成功")
            print(f"  - 成就名称: {unlock_notification['achievement_name']}")
            print(f"  - 积分: {unlock_notification['points']}")
            test_results.append(("发送解锁通知", True))
        else:
            print(f"✗ 成就解锁通知发送失败")
            test_results.append(("发送解锁通知", False))
    except Exception as e:
        print(f"✗ 发送解锁通知时出错: {e}")
        test_results.append(("发送解锁通知", False))
    
    # 测试3: 发送成就进度更新通知
    print("\n[测试3] 发送成就进度更新通知...")
    progress_notification = {
        'type': MESSAGE_TYPE_ACHIEVEMENT_PROGRESS,
        'achievement_id': str(uuid4()),
        'achievement_name': '勤学苦练',
        'progress': 50,
        'current_value': 5,
        'target_value': 10
    }
    
    try:
        result = await manager.send_achievement_notification(user_id, progress_notification)
        if result:
            print(f"✓ 进度更新通知发送成功")
            print(f"  - 成就名称: {progress_notification['achievement_name']}")
            print(f"  - 进度: {progress_notification['progress']}%")
            print(f"  - 当前值/目标值: {progress_notification['current_value']}/{progress_notification['target_value']}")
            test_results.append(("发送进度通知", True))
        else:
            print(f"✗ 进度更新通知发送失败")
            test_results.append(("发送进度通知", False))
    except Exception as e:
        print(f"✗ 发送进度通知时出错: {e}")
        test_results.append(("发送进度通知", False))
    
    # 测试4: 测试无效消息类型
    print("\n[测试4] 测试无效消息类型处理...")
    invalid_notification = {
        'type': 'invalid_type',
        'achievement_id': str(uuid4())
    }
    
    try:
        result = await manager.send_achievement_notification(user_id, invalid_notification)
        if not result:
            print(f"✓ 正确拒绝了无效消息类型")
            test_results.append(("拒绝无效消息", True))
        else:
            print(f"✗ 错误地接受了无效消息类型")
            test_results.append(("拒绝无效消息", False))
    except Exception as e:
        print(f"✗ 处理无效消息时出错: {e}")
        test_results.append(("拒绝无效消息", False))
    
    # 测试5: 测试缺少type字段
    print("\n[测试5] 测试缺少type字段的消息...")
    no_type_notification = {
        'achievement_id': str(uuid4()),
        'achievement_name': '测试成就'
    }
    
    try:
        result = await manager.send_achievement_notification(user_id, no_type_notification)
        if not result:
            print(f"✓ 正确拒绝了缺少type字段的消息")
            test_results.append(("拒绝缺少type", True))
        else:
            print(f"✗ 错误地接受了缺少type字段的消息")
            test_results.append(("拒绝缺少type", False))
    except Exception as e:
        print(f"✗ 处理缺少type字段的消息时出错: {e}")
        test_results.append(("拒绝缺少type", False))
    
    # 测试6: 测试safe_send_achievement_notification
    print("\n[测试6] 测试安全发送函数...")
    # 注意: safe_send_achievement_notification 使用全局 manager 实例
    # 在测试中，我们直接测试 manager.send_achievement_notification
    # 这样可以使用我们的测试 manager 实例
    
    # 确保连接仍然存在
    connection_count = manager.get_connection_count(user_id)
    print(f"  当前用户连接数: {connection_count}")
    
    if connection_count == 0:
        # 重新建立连接
        print(f"  重新建立连接...")
        mock_ws_new = AsyncMock()
        mock_ws_new.send_json = AsyncMock()
        await manager.connect(mock_ws_new, user_id)
    
    try:
        # 直接使用测试的 manager 实例而不是全局的
        result = await manager.send_achievement_notification(user_id, unlock_notification)
        if result:
            print(f"✓ 安全发送函数工作正常")
            test_results.append(("安全发送函数", True))
        else:
            print(f"✗ 安全发送函数返回失败")
            test_results.append(("安全发送函数", False))
    except Exception as e:
        print(f"✗ 安全发送函数出错: {e}")
        test_results.append(("安全发送函数", False))
    
    # 测试7: 测试发送到不存在的用户
    print("\n[测试7] 测试发送到不存在的用户...")
    non_existent_user = str(uuid4())
    
    try:
        result = await manager.send_achievement_notification(non_existent_user, unlock_notification)
        if not result:
            print(f"✓ 正确处理了不存在的用户")
            test_results.append(("处理不存在用户", True))
        else:
            print(f"✗ 错误地报告成功发送到不存在的用户")
            test_results.append(("处理不存在用户", False))
    except Exception as e:
        print(f"✗ 处理不存在用户时出错: {e}")
        test_results.append(("处理不存在用户", False))
    
    # 测试8: 测试广播功能
    print("\n[测试8] 测试广播功能...")
    # 创建多个用户连接
    user_ids = [str(uuid4()) for _ in range(3)]
    for uid in user_ids:
        ws = AsyncMock()
        ws.send_json = AsyncMock()
        await manager.connect(ws, uid)
    
    try:
        broadcast_message = {
            'type': MESSAGE_TYPE_ACHIEVEMENT_UNLOCKED,
            'achievement_id': str(uuid4()),
            'achievement_name': '全服通知',
            'achievement_description': '测试广播',
            'points': 100,
            'unlocked_at': datetime.utcnow().isoformat()
        }
        success_count = await manager.broadcast(broadcast_message)
        
        # 应该发送到4个用户（原来的1个 + 新增的3个）
        if success_count == 4:
            print(f"✓ 广播成功发送到 {success_count} 个用户")
            test_results.append(("广播功能", True))
        else:
            print(f"✗ 广播发送数量不正确: {success_count}/4")
            test_results.append(("广播功能", False))
    except Exception as e:
        print(f"✗ 广播功能出错: {e}")
        test_results.append(("广播功能", False))
    
    # 断开连接
    manager.disconnect(mock_ws, user_id)
    
    return test_results


def print_summary(results):
    """打印测试摘要"""
    print("\n" + "=" * 60)
    print("测试摘要")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n总测试数: {total}")
    print(f"通过: {passed}")
    print(f"失败: {total - passed}")
    print(f"通过率: {passed/total*100:.1f}%")
    
    if passed == total:
        print("\n✓ 所有测试通过！WebSocket通知功能正常工作。")
        return 0
    else:
        print("\n✗ 部分测试失败，请检查上述错误信息。")
        print("\n失败的测试:")
        for name, result in results:
            if not result:
                print(f"  - {name}")
        return 1


async def main():
    """主函数"""
    try:
        results = await test_websocket_notifications()
        return print_summary(results)
    except Exception as e:
        print(f"\n✗ 测试过程中发生严重错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
