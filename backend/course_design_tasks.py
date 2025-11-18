"""
课程设计生成Celery任务
负责异步生成课程设计（教学大纲）
"""
from celery import Task
from sqlalchemy.orm import Session
from uuid import UUID
import logging
import json
from datetime import datetime

from tasks import celery_app
from database import SessionLocal
from models import CourseDesign, AITask, TaskStatus, User, GradeLevel
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
from redis_client import redis_client
from achievement_service import trigger_achievement_check, AchievementService
import asyncio

logger = logging.getLogger(__name__)


def build_course_design_prompt(
    grade_level: str,
    theme: str,
    requirements: str = None
) -> str:
    """
    构建课程设计生成的Prompt模板
    
    Args:
        grade_level: 年级/学段
        theme: 课程主题
        requirements: 自定义要求（可选）
        
    Returns:
        构建好的Prompt字符串
    """
    grade_display = {
        GradeLevel.PRIMARY.value: "小学",
        GradeLevel.MIDDLE.value: "初中",
        GradeLevel.HIGH.value: "高中"
    }.get(grade_level, grade_level)
    
    prompt = f"""
请为{grade_display}阶段设计一份关于"{theme}"的古诗文教学课程大纲。

课程设计要求：

1. 教学目标
   - 知识与技能目标
   - 过程与方法目标
   - 情感态度与价值观目标

2. 教学内容
   - 核心知识点
   - 重点难点分析
   - 相关诗词作品推荐（3-5首）

3. 教学方法
   - 教学策略
   - 教学手段
   - 互动活动设计

4. 教学过程
   - 导入环节（5-10分钟）
   - 新课讲授（20-30分钟）
   - 巩固练习（10-15分钟）
   - 总结提升（5分钟）

5. 教学评价
   - 评价方式
   - 评价标准
   - 作业设计

6. 教学资源
   - 教材资源
   - 多媒体资源
   - 拓展阅读材料
"""
    
    if requirements:
        prompt += f"""

特殊要求：
{requirements}
"""
    
    prompt += """

请用专业、详细的语言撰写，确保内容符合教学规范和学段特点。
课程设计应该完整、系统、可操作，字数在2000-3000字之间。
"""
    
    return prompt


def publish_task_update(user_id: str, message: dict):
    """
    通过Redis发布任务更新消息
    
    Args:
        user_id: 用户ID
        message: 消息内容
    """
    try:
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(message))
        logger.info(f"Published task update to {channel}: {message}")
    except Exception as e:
        logger.error(f"Failed to publish task update: {e}")


class DatabaseTask(Task):
    """
    自定义Celery任务基类，自动管理数据库会话
    """
    _db = None
    
    @property
    def db(self) -> Session:
        if self._db is None:
            self._db = SessionLocal()
        return self._db
    
    def after_return(self, *args, **kwargs):
        if self._db is not None:
            self._db.close()
            self._db = None


@celery_app.task(bind=True, base=DatabaseTask)
def generate_course_design(
    self,
    user_id: str,
    title: str,
    grade_level: str,
    theme: str,
    requirements: str = None,
    ai_task_id: str = None
):
    """
    生成课程设计异步任务
    
    Args:
        self: Celery任务实例
        user_id: 用户ID（字符串格式）
        title: 课程设计标题
        grade_level: 年级/学段
        theme: 课程主题
        requirements: 自定义要求（可选）
        ai_task_id: AI任务记录ID（可选）
        
    Returns:
        包含生成结果的字典
    """
    db = self.db
    user_uuid = UUID(user_id)
    
    try:
        # 更新任务状态为处理中
        self.update_state(state='PROGRESS', meta={'progress': 10, 'status': '正在准备...'})
        
        # 更新AI任务记录
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.PROCESSING
                ai_task.progress = 10
                ai_task.started_at = datetime.now()
                db.commit()
        
        # 推送进度更新
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 10,
            'message': '正在准备生成课程设计...'
        })
        
        # 验证用户存在
        logger.info(f"Generating course design for user {user_id}")
        user = db.query(User).filter(User.id == user_uuid).first()
        
        if not user:
            raise ValueError(f"用户不存在: {user_id}")
        
        self.update_state(state='PROGRESS', meta={'progress': 20, 'status': '正在构建提示词...'})
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 20,
            'message': '正在构建AI提示词...'
        })
        
        # 构建Prompt
        prompt = build_course_design_prompt(grade_level, theme, requirements)
        logger.info(f"Built prompt for course design: {title}")
        
        # 获取AI调度器
        scheduler = AITaskScheduler(db)
        
        self.update_state(state='PROGRESS', meta={'progress': 30, 'status': '正在调用AI服务...'})
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 30,
            'message': '正在调用AI服务生成课程设计...'
        })
        
        # 调用AI生成
        logger.info(f"Calling AI service for user {user_id}")
        adapter = scheduler.get_active_adapter(user_uuid, 'TEXT_GENERATION')
        
        content = call_ai_service_with_retry(
            adapter,
            'generate_text',
            prompt,
            max_retries=3
        )
        
        logger.info(f"AI generation completed, content length: {len(content)}")
        
        self.update_state(state='PROGRESS', meta={'progress': 80, 'status': '正在保存结果...'})
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 80,
            'message': '正在保存课程设计...'
        })
        
        # 保存课程设计
        course_design = CourseDesign(
            title=title,
            grade_level=GradeLevel(grade_level),
            theme=theme,
            requirements=requirements,
            content=content,
            user_id=user_uuid
        )
        db.add(course_design)
        db.commit()
        db.refresh(course_design)
        
        logger.info(f"Course design saved with ID: {course_design.id}")
        
        # 触发成就检查
        try:
            # 在Celery任务中运行异步函数
            asyncio.run(trigger_achievement_check(
                db,
                user_uuid,
                AchievementService.EVENT_MATERIAL_GENERATED
            ))
            logger.info(f"Achievement check triggered for user {user_uuid} after course design generation")
        except Exception as e:
            # 成就系统失败不影响主业务流程
            logger.error(f"Failed to trigger achievement check for user {user_uuid}: {e}")
        
        # 更新AI任务记录为完成
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.COMPLETED
                ai_task.progress = 100
                ai_task.completed_at = datetime.now()
                ai_task.result_data = {
                    'course_design_id': str(course_design.id),
                    'title': title,
                    'content_length': len(content)
                }
                db.commit()
        
        # 推送完成通知
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'completed',
            'progress': 100,
            'message': '课程设计生成完成！',
            'result': {
                'course_design_id': str(course_design.id),
                'title': title,
                'theme': theme,
                'grade_level': grade_level
            }
        })
        
        return {
            'course_design_id': str(course_design.id),
            'title': title,
            'content_length': len(content)
        }
        
    except Exception as e:
        logger.error(f"Course design generation failed: {e}", exc_info=True)
        
        # 更新AI任务记录为失败
        if ai_task_id:
            try:
                ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
                if ai_task:
                    ai_task.status = TaskStatus.FAILED
                    ai_task.error_message = str(e)
                    ai_task.completed_at = datetime.now()
                    db.commit()
            except Exception as update_error:
                logger.error(f"Failed to update AI task status: {update_error}")
        
        # 推送失败通知
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'failed',
            'progress': 0,
            'message': f'课程设计生成失败: {str(e)}',
            'error': str(e)
        })
        
        raise
