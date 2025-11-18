"""
教学材料生成Celery任务
负责异步生成各类教学材料（诗歌鉴赏、意象分析、写作背景、艺术手法、主题思想）
"""
from celery import Task
from sqlalchemy.orm import Session
from sqlalchemy import or_
from uuid import UUID
import logging
import json
from datetime import datetime

from tasks import celery_app
from database import SessionLocal
from models import TeachingMaterial, Poetry, AITask, TaskStatus, User
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
from task_publisher import publish_task_update, publish_task_progress, publish_task_started, publish_task_completed, publish_task_failed

logger = logging.getLogger(__name__)


# 教学材料类型定义
class MaterialType:
    """教学材料类型常量"""
    APPRECIATION = "appreciation"  # 诗歌鉴赏
    IMAGERY_ANALYSIS = "imagery_analysis"  # 意象分析
    WRITING_BACKGROUND = "writing_background"  # 写作背景
    ARTISTIC_TECHNIQUES = "artistic_techniques"  # 艺术手法
    THEME_ANALYSIS = "theme_analysis"  # 主题思想
    
    @classmethod
    def get_all_types(cls):
        """获取所有材料类型"""
        return [
            cls.APPRECIATION,
            cls.IMAGERY_ANALYSIS,
            cls.WRITING_BACKGROUND,
            cls.ARTISTIC_TECHNIQUES,
            cls.THEME_ANALYSIS
        ]
    
    @classmethod
    def get_type_display_name(cls, material_type: str) -> str:
        """获取材料类型的显示名称"""
        display_names = {
            cls.APPRECIATION: "诗歌鉴赏",
            cls.IMAGERY_ANALYSIS: "意象分析",
            cls.WRITING_BACKGROUND: "写作背景",
            cls.ARTISTIC_TECHNIQUES: "艺术手法",
            cls.THEME_ANALYSIS: "主题思想"
        }
        return display_names.get(material_type, material_type)


def build_material_prompt(poetry: Poetry, material_type: str, custom_requirements: str = None) -> str:
    """
    构建教学材料生成的Prompt模板
    
    Args:
        poetry: 诗词对象
        material_type: 材料类型
        
    Returns:
        构建好的Prompt字符串
    """
    base_info = f"""
诗词信息：
标题：{poetry.title}
作者：{poetry.author}
朝代：{poetry.dynasty or '未知'}
内容：
{poetry.content}
"""
    
    if poetry.translation:
        base_info += f"\n翻译：\n{poetry.translation}\n"
    
    if poetry.annotation:
        base_info += f"\n注释：\n{poetry.annotation}\n"
    
    prompts = {
        MaterialType.APPRECIATION: f"""
{base_info}

请为这首诗词撰写一篇详细的诗歌鉴赏文章，要求：

1. 整体赏析：从整体上把握诗词的主题、情感和艺术特色
2. 分句解读：逐句分析诗词的意境、用词和表达技巧
3. 艺术手法：分析诗词运用的修辞手法、表现手法
4. 情感体验：深入挖掘诗人的情感世界和创作意图
5. 文学价值：评价诗词的文学地位和影响

请用优美流畅的语言撰写，字数在800-1200字之间。
请使用Markdown格式输出，包含适当的标题、段落和列表。
""",
        
        MaterialType.IMAGERY_ANALYSIS: f"""
{base_info}

请对这首诗词进行深入的意象分析，要求：

1. 意象识别：识别诗词中的主要意象（如月、风、雨、山、水等）
2. 意象解读：分析每个意象的象征意义和文化内涵
3. 意象组合：分析多个意象如何组合营造整体意境
4. 情感寄托：说明诗人通过意象寄托的情感和思想
5. 意境营造：分析意象如何共同营造诗词的整体意境

请条理清晰，深入浅出，字数在600-800字之间。
请使用Markdown格式输出，包含适当的标题、段落和列表。
""",
        
        MaterialType.WRITING_BACKGROUND: f"""
{base_info}

请介绍这首诗词的写作背景，要求：

1. 历史背景：介绍诗词创作时期的历史环境和社会状况
2. 作者生平：简要介绍作者的生平经历和创作风格
3. 创作缘由：说明诗词创作的具体原因和契机
4. 时代特征：分析诗词反映的时代特征和社会风貌
5. 背景影响：说明写作背景对诗词内容和风格的影响

请史料准确，叙述生动，字数在600-800字之间。
请使用Markdown格式输出，包含适当的标题、段落和列表。
""",
        
        MaterialType.ARTISTIC_TECHNIQUES: f"""
{base_info}

请分析这首诗词运用的艺术手法，要求：

1. 修辞手法：识别并分析比喻、拟人、夸张、对偶等修辞手法
2. 表现手法：分析借景抒情、托物言志、虚实结合等表现手法
3. 结构技巧：分析诗词的结构安排和章法布局
4. 语言特色：分析诗词的语言风格和用词特点
5. 艺术效果：说明这些艺术手法产生的表达效果

请分析透彻，举例说明，字数在700-900字之间。
请使用Markdown格式输出，包含适当的标题、段落和列表。
""",
        
        MaterialType.THEME_ANALYSIS: f"""
{base_info}

请分析这首诗词的主题思想，要求：

1. 主题概括：用简洁的语言概括诗词的中心主题
2. 思想内涵：深入挖掘诗词蕴含的思想内容和哲理
3. 情感基调：分析诗词的整体情感基调和情感变化
4. 价值观念：分析诗词体现的价值观念和人生态度
5. 现实意义：说明诗词主题对当代的启示和意义

请立意深刻，论述充分，字数在600-800字之间。
请使用Markdown格式输出，包含适当的标题、段落和列表。
"""
    }
    
    base_prompt = prompts.get(material_type, prompts[MaterialType.APPRECIATION])
    
    # 如果有自定义要求，添加到提示词中
    if custom_requirements and custom_requirements.strip():
        base_prompt += f"""

用户自定义要求：
{custom_requirements.strip()}

请在满足上述基本要求的同时，特别注意用户的自定义要求。
"""
    
    return base_prompt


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
def generate_teaching_material(
    self,
    user_id: str,
    poetry_id: str,
    material_type: str,
    ai_task_id: str = None,
    custom_requirements: str = None
):
    """
    生成教学材料异步任务
    
    Args:
        self: Celery任务实例
        user_id: 用户ID（字符串格式）
        poetry_id: 诗词ID（字符串格式）
        material_type: 材料类型
        ai_task_id: AI任务记录ID（可选）
        
    Returns:
        包含生成结果的字典
    """
    db = self.db
    user_uuid = UUID(user_id)
    poetry_uuid = UUID(poetry_id)
    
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
            'message': '正在准备生成教学材料...'
        })
        
        # 获取诗词信息（允许访问自己的诗词或公共诗词）
        logger.info(f"Fetching poetry {poetry_id} for user {user_id}")
        poetry = db.query(Poetry).filter(
            Poetry.id == poetry_uuid,
            or_(
                Poetry.user_id == user_uuid,
                Poetry.is_public == True
            )
        ).first()
        
        if not poetry:
            raise ValueError(f"诗词不存在或无权访问: {poetry_id}")
        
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
        prompt = build_material_prompt(poetry, material_type, custom_requirements)
        logger.info(f"Built prompt for material type: {material_type}")
        
        # 获取AI调度器
        scheduler = AITaskScheduler(db)
        
        self.update_state(state='PROGRESS', meta={'progress': 30, 'status': '正在调用AI服务...'})
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 30,
            'message': '正在调用AI服务生成内容...'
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
            'message': '正在保存生成的教学材料...'
        })
        
        # 生成标题
        type_display_name = MaterialType.get_type_display_name(material_type)
        title = f"《{poetry.title}》{type_display_name}"
        
        # 保存教学材料
        material = TeachingMaterial(
            poetry_id=poetry_uuid,
            material_type=material_type,
            title=title,
            content=content,
            user_id=user_uuid
        )
        db.add(material)
        db.commit()
        db.refresh(material)
        
        logger.info(f"Teaching material saved with ID: {material.id}")
        
        # 触发成就检查（异步）
        try:
            import asyncio
            from achievement_service import trigger_achievement_check, AchievementService
            
            # 在同步任务中运行异步函数
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                trigger_achievement_check(
                    db,
                    user_uuid,
                    AchievementService.EVENT_MATERIAL_GENERATED,
                    {"material_type": material_type}
                )
            )
            loop.close()
            logger.info(f"Achievement check triggered for material generation")
        except Exception as e:
            # 成就检查失败不影响主流程
            logger.warning(f"Failed to trigger achievement check: {e}")
        
        # 更新AI任务记录为完成
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.COMPLETED
                ai_task.progress = 100
                ai_task.completed_at = datetime.now()
                ai_task.result_data = {
                    'material_id': str(material.id),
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
            'message': '教学材料生成完成！',
            'result': {
                'material_id': str(material.id),
                'title': title,
                'poetry_title': poetry.title,
                'material_type': material_type,
                'type_display_name': type_display_name
            }
        })
        
        return {
            'material_id': str(material.id),
            'title': title,
            'content_length': len(content),
            'poetry_title': poetry.title
        }
        
    except Exception as e:
        logger.error(f"Teaching material generation failed: {e}", exc_info=True)
        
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
            'message': f'教学材料生成失败: {str(e)}',
            'error': str(e)
        })
        
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def generate_multiple_materials(
    self,
    user_id: str,
    poetry_id: str,
    material_types: list,
    ai_task_id: str = None,
    custom_requirements: str = None
):
    """
    批量生成多种类型的教学材料
    
    Args:
        self: Celery任务实例
        user_id: 用户ID
        poetry_id: 诗词ID
        material_types: 材料类型列表
        ai_task_id: AI任务记录ID（可选）
        
    Returns:
        包含所有生成结果的字典
    """
    db = self.db
    user_uuid = UUID(user_id)
    poetry_uuid = UUID(poetry_id)
    
    try:
        # 验证诗词存在（允许访问自己的诗词或公共诗词）
        poetry = db.query(Poetry).filter(
            Poetry.id == poetry_uuid,
            or_(
                Poetry.user_id == user_uuid,
                Poetry.is_public == True
            )
        ).first()
        
        if not poetry:
            raise ValueError(f"诗词不存在或无权访问: {poetry_id}")
        
        total_types = len(material_types)
        results = []
        
        # 更新AI任务记录
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.PROCESSING
                ai_task.started_at = datetime.now()
                db.commit()
        
        # 逐个生成材料
        for index, material_type in enumerate(material_types):
            try:
                progress = int((index / total_types) * 100)
                type_display_name = MaterialType.get_type_display_name(material_type)
                
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'progress': progress,
                        'status': f'正在生成{type_display_name}... ({index + 1}/{total_types})'
                    }
                )
                
                publish_task_update(user_id, {
                    'type': 'task_update',
                    'task_id': self.request.id,
                    'ai_task_id': ai_task_id,
                    'status': 'processing',
                    'progress': progress,
                    'message': f'正在生成{type_display_name}... ({index + 1}/{total_types})'
                })
                
                # 直接调用生成逻辑（避免在任务内调用其他任务）
                try:
                    # 构建Prompt
                    prompt = build_material_prompt(poetry, material_type, custom_requirements)
                    logger.info(f"Built prompt for material type: {material_type}")
                    
                    # 获取AI调度器
                    scheduler = AITaskScheduler(db)
                    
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
                    
                    # 生成标题
                    title = f"《{poetry.title}》{type_display_name}"
                    
                    # 保存教学材料
                    material = TeachingMaterial(
                        poetry_id=poetry_uuid,
                        material_type=material_type,
                        title=title,
                        content=content,
                        user_id=user_uuid
                    )
                    db.add(material)
                    db.commit()
                    db.refresh(material)
                    
                    logger.info(f"Teaching material saved with ID: {material.id}")
                    
                    # 触发成就检查（异步）
                    try:
                        import asyncio
                        from achievement_service import trigger_achievement_check, AchievementService
                        
                        # 在同步任务中运行异步函数
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(
                            trigger_achievement_check(
                                db,
                                user_uuid,
                                AchievementService.EVENT_MATERIAL_GENERATED,
                                {"material_type": material_type}
                            )
                        )
                        loop.close()
                        logger.info(f"Achievement check triggered for material generation")
                    except Exception as e:
                        # 成就检查失败不影响主流程
                        logger.warning(f"Failed to trigger achievement check: {e}")
                    
                    result = {
                        'material_id': str(material.id),
                        'title': title,
                        'poetry_title': poetry.title,
                        'material_type': material_type,
                        'type_display_name': type_display_name
                    }
                    
                    results.append({
                        'material_type': material_type,
                        'type_display_name': type_display_name,
                        'success': True,
                        'result': result
                    })
                    
                except Exception as material_error:
                    logger.error(f"Failed to generate {material_type}: {material_error}")
                    results.append({
                        'material_type': material_type,
                        'type_display_name': type_display_name,
                        'success': False,
                        'error': str(material_error)
                    })
                    continue
                
            except Exception as e:
                logger.error(f"Failed to generate {material_type}: {e}")
                results.append({
                    'material_type': material_type,
                    'type_display_name': MaterialType.get_type_display_name(material_type),
                    'success': False,
                    'error': str(e)
                })
        
        # 统计结果
        success_count = sum(1 for r in results if r['success'])
        
        # 更新AI任务记录
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.COMPLETED
                ai_task.progress = 100
                ai_task.completed_at = datetime.now()
                ai_task.result_data = {
                    'total': total_types,
                    'success': success_count,
                    'failed': total_types - success_count,
                    'results': results
                }
                db.commit()
        
        # 推送完成通知
        publish_task_update(user_id, {
            'type': 'task_update',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'completed',
            'progress': 100,
            'message': f'批量生成完成！成功{success_count}个，失败{total_types - success_count}个',
            'result': {
                'total': total_types,
                'success': success_count,
                'failed': total_types - success_count,
                'poetry_title': poetry.title
            }
        })
        
        return {
            'total': total_types,
            'success': success_count,
            'failed': total_types - success_count,
            'results': results
        }
        
    except Exception as e:
        logger.error(f"Batch material generation failed: {e}", exc_info=True)
        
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
            'message': f'批量生成失败: {str(e)}',
            'error': str(e)
        })
        
        raise

