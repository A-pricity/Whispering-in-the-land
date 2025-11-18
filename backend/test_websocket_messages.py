"""
测试WebSocket消息流程
验证从Celery任务到前端的完整消息传递
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

import json
from redis_client import redis_client
from task_publisher import publish_task_update

def test_message_flow():
    """测试消息流程"""
    
    # 测试用户ID和任务ID
    test_user_id = "test-user-123"
    test_task_id = "test-task-456"
    test_ai_task_id = "test-ai-task-789"
    
    print("=" * 60)
    print("测试WebSocket消息流程")
    print("=" * 60)
    
    # 1. 测试进度消息
    print("\n1. 发送进度消息...")
    progress_message = {
        'type': 'task_progress',
        'task_id': test_task_id,
        'ai_task_id': test_ai_task_id,
        'status': 'processing',
        'progress': 50,
        'message': '正在生成题目...',
        'poetry_count': 1,
        'completed_count': 0
    }
    
    channel = f"task_updates:{test_user_id}"
    redis_client.publish(channel, json.dumps(progress_message))
    print(f"   ✓ 已发布到频道: {channel}")
    print(f"   ✓ 消息内容: {progress_message}")
    
    # 2. 测试完成消息
    print("\n2. 发送完成消息...")
    completed_message = {
        'type': 'task_completed',
        'task_id': test_task_id,
        'ai_task_id': test_ai_task_id,
        'status': 'completed',
        'progress': 100,
        'message': '批量生成完成！共为1首诗词生成了10道题目',
        'result': {
            'total_generated': 10,
            'total_poetries': 1,
            'success_count': 1,
            'failed_count': 0,
            'exercises': [
                {
                    'poetry_id': 'test-poetry-id',
                    'poetry_title': '测试诗词',
                    'question_type': 'choice',
                    'question_text': '这是一道测试题目？',
                    'content': '这是一道测试题目？',
                    'options': {'A': '选项A', 'B': '选项B', 'C': '选项C', 'D': '选项D'},
                    'correct_answer': 'A',
                    'explanation': '这是答案解析',
                    'difficulty': 'medium',
                    'score': 10
                }
            ]
        }
    }
    
    redis_client.publish(channel, json.dumps(completed_message))
    print(f"   ✓ 已发布到频道: {channel}")
    print(f"   ✓ 消息内容: {json.dumps(completed_message, ensure_ascii=False, indent=2)}")
    
    # 3. 测试失败消息
    print("\n3. 发送失败消息...")
    failed_message = {
        'type': 'task_failed',
        'task_id': test_task_id,
        'ai_task_id': test_ai_task_id,
        'status': 'failed',
        'progress': 0,
        'message': '生成失败: 测试错误',
        'error': '测试错误'
    }
    
    redis_client.publish(channel, json.dumps(failed_message))
    print(f"   ✓ 已发布到频道: {channel}")
    print(f"   ✓ 消息内容: {failed_message}")
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("\n提示：")
    print("1. 确保后端服务正在运行")
    print("2. 确保Redis订阅器已启动")
    print("3. 在浏览器中打开前端，连接WebSocket")
    print("4. 检查浏览器控制台是否收到消息")
    print("=" * 60)

if __name__ == "__main__":
    test_message_flow()
