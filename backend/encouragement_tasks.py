"""
AI鼓励师Celery任务
"""
from celery import Task
from sqlalchemy.orm import Session
from uuid import UUID
import logging
from datetime import datetime

from tasks import celery_app
from database import SessionLocal
from models import QuizRecord, User, Poetry, Quiz
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
from redis_client import redis_client
import json

logger = logging.getLogger(__name__)


class DatabaseTask(Task):
    """带数据库会话的任务基类"""
    _db = None
    
    @property
    def db(self):
        if self._db is None:
            self._db = SessionLocal()
        return self._db
    
    def after_return(self, *args, **kwargs):
        if self._db is not None:
            self._db.close()
            self._db = None


@celery_app.task(bind=True, base=DatabaseTask)
def generate_encouragement(self, quiz_record_id: str, user_id: str):
    """
    生成AI鼓励内容（文字+配图）
    
    Args:
        quiz_record_id: 测验记录ID
        user_id: 用户ID
        
    Returns:
        包含鼓励语和配图URL的字典
    """
    try:
        # 更新任务状态
        self.update_state(state='PROGRESS', meta={'progress': 10, 'status': '正在分析测验成绩...'})
        
        # 查询测验记录
        quiz_record = self.db.query(QuizRecord).filter(
            QuizRecord.id == UUID(quiz_record_id)
        ).first()
        
        if not quiz_record:
            raise ValueError(f"Quiz record {quiz_record_id} not found")
        
        # 查询测验和诗词信息
        quiz = self.db.query(Quiz).filter(Quiz.id == quiz_record.quiz_id).first()
        poetry = self.db.query(Poetry).filter(Poetry.id == quiz.poetry_id).first() if quiz else None
        
        # 创建AI调度器
        ai_scheduler = AITaskScheduler(self.db)
        
        # 生成鼓励语
        self.update_state(state='PROGRESS', meta={'progress': 30, 'status': '正在生成鼓励语...'})
        
        encouragement_text = _generate_encouragement_text(
            ai_scheduler=ai_scheduler,
            user_id=UUID(user_id),
            score=quiz_record.score,
            correct_count=quiz_record.correct_count,
            total_questions=quiz_record.total_questions,
            poetry_title=poetry.title if poetry else "古诗词"
        )
        
        logger.info(f"Generated encouragement text for quiz record {quiz_record_id}")
        
        # 生成配图
        self.update_state(state='PROGRESS', meta={'progress': 60, 'status': '正在生成配图...'})
        
        image_url = _generate_encouragement_image(
            ai_scheduler=ai_scheduler,
            user_id=UUID(user_id),
            encouragement_text=encouragement_text,
            score=quiz_record.score
        )
        
        logger.info(f"Generated encouragement image for quiz record {quiz_record_id}")
        
        # 保存结果
        result = {
            "quiz_record_id": quiz_record_id,
            "encouragement_text": encouragement_text,
            "image_url": image_url,
            "generated_at": datetime.now().isoformat()
        }
        
        # 缓存到Redis（24小时过期）
        cache_key = f"encouragement:{quiz_record_id}"
        redis_client.setex(
            cache_key,
            86400,  # 24小时
            json.dumps(result)
        )
        
        # 推送完成通知
        self.update_state(state='PROGRESS', meta={'progress': 100, 'status': '生成完成'})
        _publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'task_type': 'encouragement',
            'status': 'completed',
            'result': result
        })
        
        logger.info(f"Encouragement generation completed for quiz record {quiz_record_id}")
        
        return result
        
    except Exception as e:
        logger.error(f"Encouragement generation failed: {e}", exc_info=True)
        
        # 推送失败通知
        _publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'task_type': 'encouragement',
            'status': 'failed',
            'error': str(e)
        })
        
        raise


def _generate_encouragement_text(
    ai_scheduler: AITaskScheduler,
    user_id: UUID,
    score: float,
    correct_count: int,
    total_questions: int,
    poetry_title: str
) -> str:
    """
    生成鼓励语
    
    Args:
        ai_scheduler: AI调度器
        user_id: 用户ID
        score: 分数
        correct_count: 正确题数
        total_questions: 总题数
        poetry_title: 诗词标题
        
    Returns:
        鼓励语文本
    """
    try:
        # 获取AI适配器
        adapter = ai_scheduler.get_active_adapter(user_id, "TEXT_GENERATION")
        
        # 根据分数确定鼓励基调
        if score >= 90:
            tone = "非常优秀，给予高度赞扬和鼓励继续保持"
        elif score >= 80:
            tone = "表现良好，肯定成绩并鼓励精益求精"
        elif score >= 70:
            tone = "中等水平，鼓励继续努力并指出进步空间"
        elif score >= 60:
            tone = "及格水平，温和鼓励并提供具体建议"
        else:
            tone = "需要加强，给予温暖鼓励和信心支持"
        
        # 构建提示词
        prompt = f"""你是一位温暖、专业的古诗文教师，请为学生生成一段鼓励语。

学生刚完成了《{poetry_title}》的测验：
- 总题数：{total_questions}题
- 答对：{correct_count}题
- 得分：{score}分

鼓励基调：{tone}

请生成一段100-150字的鼓励语，要求：
1. 语气温暖、真诚、积极向上
2. 肯定学生的努力和进步
3. 针对具体成绩给予恰当评价
4. 提供1-2条具体的学习建议
5. 激发学生继续学习的动力
6. 可以引用诗词中的名句来增强感染力

请直接输出鼓励语，不要包含其他说明文字。
"""
        
        # 调用AI生成
        encouragement = call_ai_service_with_retry(
            adapter,
            "generate_text",
            prompt,
            max_retries=2
        )
        
        # 清理文本
        encouragement = encouragement.strip()
        
        return encouragement
        
    except Exception as e:
        logger.error(f"Failed to generate encouragement text: {e}")
        # 返回默认鼓励语
        if score >= 80:
            return f"太棒了！你在《{poetry_title}》的测验中取得了{score}分的好成绩！继续保持这份热情，你一定能在古诗文的世界里走得更远。加油！"
        elif score >= 60:
            return f"不错的表现！你在《{poetry_title}》的测验中得了{score}分。每一次练习都是进步的阶梯，继续努力，你会做得更好！"
        else:
            return f"学习是一个循序渐进的过程，这次《{poetry_title}》的测验虽然得分{score}分，但不要气馁。多读多练，你一定能掌握这些知识。老师相信你！"


def _generate_encouragement_image(
    ai_scheduler: AITaskScheduler,
    user_id: UUID,
    encouragement_text: str,
    score: float
) -> str:
    """
    生成鼓励配图
    
    Args:
        ai_scheduler: AI调度器
        user_id: 用户ID
        encouragement_text: 鼓励语文本
        score: 分数
        
    Returns:
        图片URL
    """
    try:
        # 检查用户是否配置了图像生成功能
        validation = ai_scheduler.validate_user_configuration(
            user_id,
            ["image_generation"]
        )
        
        if not validation["is_valid"]:
            logger.warning(f"User {user_id} has not configured image generation, skipping")
            return ""
        
        # 获取AI适配器
        adapter = ai_scheduler.get_active_adapter(user_id, "image_generation")
        
        # 根据分数确定图片风格
        if score >= 90:
            style = "庆祝、喜悦、金色光芒"
        elif score >= 80:
            style = "温暖、明亮、充满希望"
        elif score >= 70:
            style = "平和、鼓励、柔和色调"
        elif score >= 60:
            style = "温馨、支持、淡雅色彩"
        else:
            style = "温暖、关怀、柔和光线"
        
        # 构建图片生成提示词
        prompt = f"""一幅中国风的鼓励插画，风格：{style}。
画面中有古典书卷、毛笔、梅花等元素，整体氛围积极向上、充满诗意。
适合作为学习鼓励的配图，色彩和谐，构图优美。
"""
        
        # 调用AI生成图片
        image_url = call_ai_service_with_retry(
            adapter,
            "generate_image",
            prompt,
            max_retries=2
        )
        
        logger.info(f"Generated encouragement image: {image_url}")
        
        return image_url
        
    except Exception as e:
        logger.error(f"Failed to generate encouragement image: {e}")
        # 图片生成失败不影响整体流程，返回空字符串
        return ""


def _publish_task_update(user_id: str, message: dict):
    """
    发布任务更新到Redis（供WebSocket推送）
    
    Args:
        user_id: 用户ID
        message: 消息内容
    """
    try:
        # 自动添加type字段（如果没有）
        if 'type' not in message:
            status = message.get('status', 'processing')
            if status == 'completed':
                message['type'] = 'task_completed'
            elif status == 'failed':
                message['type'] = 'task_failed'
            elif status == 'processing':
                message['type'] = 'task_progress'
            else:
                message['type'] = 'task_update'
        
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(message))
        logger.debug(f"Published task update to {channel}")
    except Exception as e:
        logger.error(f"Failed to publish task update: {e}")


def get_encouragement_from_cache(quiz_record_id: str) -> dict:
    """
    从缓存获取鼓励内容
    
    Args:
        quiz_record_id: 测验记录ID
        
    Returns:
        鼓励内容字典，如果不存在返回None
    """
    try:
        cache_key = f"encouragement:{quiz_record_id}"
        cached_data = redis_client.get(cache_key)
        
        if cached_data:
            return json.loads(cached_data)
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to get encouragement from cache: {e}")
        return None


def trigger_encouragement_generation(quiz_record_id: UUID, user_id: UUID) -> str:
    """
    触发鼓励内容生成任务
    
    Args:
        quiz_record_id: 测验记录ID
        user_id: 用户ID
        
    Returns:
        Celery任务ID
    """
    task = generate_encouragement.delay(
        quiz_record_id=str(quiz_record_id),
        user_id=str(user_id)
    )
    
    logger.info(
        f"Triggered encouragement generation task {task.id} "
        f"for quiz record {quiz_record_id}"
    )
    
    return task.id
