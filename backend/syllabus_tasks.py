"""
教学大纲分析Celery任务
"""
from celery import Task
from sqlalchemy.orm import Session
from uuid import UUID
import logging
import json
import re
from typing import List, Dict, Optional

from tasks import celery_app
from database import SessionLocal
from models import Syllabus, Poetry, TaskStatus, GradeLevel
from document_parsers import parse_document
from ai_scheduler import AITaskScheduler
from redis_client import redis_client
from achievement_service import trigger_achievement_check, AchievementService
import asyncio

logger = logging.getLogger(__name__)


class SyllabusAnalysisTask(Task):
    """大纲分析任务基类"""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """任务失败时的回调"""
        logger.error(f"Task {task_id} failed: {exc}")
        logger.error(f"Exception info: {einfo}")
        
        # 更新数据库状态
        syllabus_id = args[0] if args else kwargs.get('syllabus_id')
        if syllabus_id:
            db = SessionLocal()
            try:
                syllabus = db.query(Syllabus).filter(Syllabus.id == syllabus_id).first()
                if syllabus:
                    syllabus.analysis_status = TaskStatus.FAILED
                    syllabus.analysis_result = {
                        "error": str(exc),
                        "error_type": type(exc).__name__
                    }
                    db.commit()
            finally:
                db.close()


@celery_app.task(
    bind=True,
    base=SyllabusAnalysisTask,
    max_retries=3,
    default_retry_delay=60
)
def analyze_syllabus(self, syllabus_id: str, user_id: str):
    """
    分析教学大纲异步任务
    
    工作流程:
    1. 解析文档内容
    2. 使用AI提取诗词信息
    3. 自动入库（避免重复）
    4. 更新任务进度和WebSocket推送
    5. 处理失败和重试
    
    Args:
        syllabus_id: 大纲ID
        user_id: 用户ID
    """
    db = SessionLocal()
    
    try:
        # 更新任务状态为处理中
        syllabus = db.query(Syllabus).filter(Syllabus.id == syllabus_id).first()
        if not syllabus:
            raise ValueError(f"Syllabus not found: {syllabus_id}")
        
        syllabus.analysis_status = TaskStatus.PROCESSING
        db.commit()
        
        # 推送进度更新: 10%
        publish_progress(user_id, syllabus_id, 10, "开始解析文档...")
        self.update_state(state='PROGRESS', meta={'progress': 10, 'status': '解析文档中...'})
        
        # 步骤1: 解析文档内容
        logger.info(f"Parsing document: {syllabus.file_path}")
        try:
            document_content = parse_document(syllabus.file_path)
            logger.info("="*80)
            logger.info("DOCUMENT PARSING RESULT")
            logger.info("="*80)
            logger.info(f"Document Length: {len(document_content)} characters")
            logger.info(f"Document Preview (first 800 chars):\n{document_content[:800]}")
            logger.info("="*80)
            
            # 检查文档内容是否为空或太短
            if not document_content or len(document_content.strip()) < 10:
                raise ValueError("文档内容为空或太短，无法进行分析")
            
            # 如果大纲还没有存储原始内容，现在存储
            if not syllabus.original_content:
                syllabus.original_content = document_content
                db.commit()
                logger.info("Stored original content in database")
        except Exception as e:
            logger.error(f"Failed to parse document: {e}")
            raise ValueError(f"文档解析失败: {str(e)}")
        
        # 推送进度更新: 30%
        publish_progress(user_id, syllabus_id, 30, "文档解析完成，开始AI分析...")
        self.update_state(state='PROGRESS', meta={'progress': 30, 'status': 'AI分析中...'})
        
        # 步骤2: 使用AI提取诗词信息
        logger.info(f"Extracting poetry using AI for syllabus: {syllabus_id}")
        scheduler = AITaskScheduler(db)
        
        try:
            poetry_list = extract_poetry_with_ai(
                scheduler=scheduler,
                user_id=UUID(user_id),
                document_content=document_content
            )
            logger.info(f"Extracted {len(poetry_list)} poems from document")
        except ValueError as e:
            # 用户未配置AI密钥或其他验证错误
            error_msg = str(e)
            logger.error(f"AI extraction failed (ValueError): {error_msg}", exc_info=True)
            raise ValueError(f"AI分析失败: {error_msg}")
        except Exception as e:
            # 其他错误，记录详细信息
            error_msg = str(e)
            error_type = type(e).__name__
            logger.error(f"AI extraction failed ({error_type}): {error_msg}", exc_info=True)
            raise ValueError(f"AI分析失败 ({error_type}): {error_msg}")
        
        # 推送进度更新: 70%
        publish_progress(
            user_id, syllabus_id, 70,
            f"AI分析完成，提取到{len(poetry_list)}首诗词，正在入库..."
        )
        self.update_state(state='PROGRESS', meta={'progress': 70, 'status': '诗词入库中...'})
        
        # 步骤3: 诗词自动入库（避免重复）
        saved_count, skipped_count = save_poetry_to_database(
            db=db,
            poetry_list=poetry_list,
            user_id=UUID(user_id),
            syllabus_id=UUID(syllabus_id)
        )
        
        logger.info(
            f"Poetry saved: {saved_count} new, {skipped_count} skipped (duplicates)"
        )
        
        # 推送进度更新: 90%
        publish_progress(
            user_id, syllabus_id, 90,
            f"诗词入库完成，新增{saved_count}首，跳过{skipped_count}首重复..."
        )
        self.update_state(state='PROGRESS', meta={'progress': 90, 'status': '完成中...'})
        
        # 步骤4: 更新大纲分析结果
        syllabus.analysis_status = TaskStatus.COMPLETED
        syllabus.analysis_result = {
            "total_extracted": len(poetry_list),
            "saved_count": saved_count,
            "skipped_count": skipped_count,
            "document_length": len(document_content),
            "task_id": self.request.id
        }
        db.commit()
        
        # 推送进度更新: 100%
        publish_progress(
            user_id, syllabus_id, 100,
            f"分析完成！共提取{len(poetry_list)}首诗词，新增{saved_count}首"
        )
        self.update_state(state='SUCCESS', meta={'progress': 100, 'status': '完成'})
        
        # 推送完成通知
        publish_completion(user_id, syllabus_id, {
            "syllabus_id": syllabus_id,
            "total_extracted": len(poetry_list),
            "saved_count": saved_count,
            "skipped_count": skipped_count
        })
        
        logger.info(f"Syllabus analysis completed successfully: {syllabus_id}")
        
        # 触发成就检查 - 教学大纲分析完成（添加诗词）
        try:
            logger.info(f"Triggering achievement check for syllabus analysis completion, user: {user_id}")
            asyncio.run(trigger_achievement_check(
                db=db,
                user_id=UUID(user_id),
                event_type=AchievementService.EVENT_POETRY_ADDED,  # 修复：使用正确的事件类型
                event_data={
                    "syllabus_id": syllabus_id,
                    "poetry_count": saved_count
                }
            ))
            logger.info(f"Achievement check completed for user {user_id} after syllabus analysis")
        except Exception as achievement_error:
            # 成就系统失败不应影响主业务流程
            logger.error(
                f"Failed to trigger achievement check for user {user_id} "
                f"after syllabus analysis: {achievement_error}",
                exc_info=True
            )
            # 继续执行，不抛出异常
        
        return {
            "syllabus_id": syllabus_id,
            "status": "completed",
            "total_extracted": len(poetry_list),
            "saved_count": saved_count,
            "skipped_count": skipped_count
        }
        
    except Exception as e:
        logger.error(f"Syllabus analysis failed: {e}", exc_info=True)
        
        # 更新失败状态
        try:
            syllabus = db.query(Syllabus).filter(Syllabus.id == syllabus_id).first()
            if syllabus:
                syllabus.analysis_status = TaskStatus.FAILED
                syllabus.analysis_result = {
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "task_id": self.request.id
                }
                db.commit()
        except Exception as db_error:
            logger.error(f"Failed to update error status: {db_error}")
        
        # 推送失败通知
        publish_failure(user_id, syllabus_id, str(e))
        
        # 如果是可重试的错误，进行重试
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task, attempt {self.request.retries + 1}/{self.max_retries}")
            raise self.retry(exc=e, countdown=60)
        
        raise
        
    finally:
        db.close()


def extract_poetry_with_ai(
    scheduler: AITaskScheduler,
    user_id: UUID,
    document_content: str
) -> List[Dict]:
    """
    使用AI从文档内容中提取诗词信息
    
    Args:
        scheduler: AI任务调度器
        user_id: 用户ID
        document_content: 文档内容
        
    Returns:
        提取的诗词列表，每个诗词包含: title, author, dynasty, content等字段
    """
    # 构建提示词
    prompt = build_poetry_extraction_prompt(document_content)
    
    # 调用AI生成
    def task_func(adapter):
        return adapter.generate_text(
            prompt=prompt,
            temperature=0.3,  # 较低的温度以获得更准确的提取
            max_tokens=4000
        )
    
    try:
        result = scheduler.execute_with_fallback(
            user_id=user_id,
            function_type="TEXT_GENERATION",
            task_func=task_func,
            max_retries=2
        )
        
        ai_response = result["result"]
        logger.info(f"AI extraction completed using provider: {result['provider']}")
        logger.info(f"AI response length: {len(ai_response)} characters")
        logger.info(f"AI response preview: {ai_response[:500]}...")
        
        # 解析AI返回的JSON格式诗词列表
        poetry_list = parse_ai_poetry_response(ai_response)
        
        if not poetry_list:
            logger.warning("="*80)
            logger.warning("AI RETURNED EMPTY POETRY LIST")
            logger.warning("="*80)
            logger.warning(f"AI Response: {ai_response}")
            logger.warning(f"Document preview: {document_content[:300]}...")
            logger.warning("="*80)
            
            # 检查文档内容，给出更具体的提示
            if any(keyword in document_content for keyword in ['算法', '数据结构', 'Algorithm', '编程', '代码']):
                raise ValueError("上传的文档似乎是计算机/算法相关课程的教学大纲，不包含古诗词内容。本功能仅支持提取语文古诗词教学大纲。请上传包含古诗词的教学大纲文档。")
            elif any(keyword in document_content for keyword in ['数学', '物理', '化学', '生物', '英语']):
                raise ValueError("上传的文档似乎不是语文古诗词教学大纲。本功能仅支持提取包含中国古典诗词（唐诗、宋词等）的教学大纲。")
            else:
                raise ValueError("文档中未找到古诗词内容。请确保上传的是语文古诗词教学大纲，且文档中包含诗词的标题、作者和内容。")
        
        logger.info(f"Successfully extracted {len(poetry_list)} poems")
        return poetry_list
        
    except ValueError as e:
        # 用户未配置密钥或解析错误
        logger.error(f"ValueError in AI extraction: {str(e)}", exc_info=True)
        raise e
    except Exception as e:
        error_msg = str(e)
        error_type = type(e).__name__
        logger.error(f"AI poetry extraction failed ({error_type}): {error_msg}", exc_info=True)
        raise Exception(f"AI提取诗词失败 ({error_type}): {error_msg}")


def build_poetry_extraction_prompt(document_content: str) -> str:
    """
    构建诗词提取的AI提示词
    
    Args:
        document_content: 文档内容
        
    Returns:
        提示词字符串
    """
    # 如果文档太长，截取前8000字符
    if len(document_content) > 8000:
        document_content = document_content[:8000] + "\n...(文档内容过长，已截断)"
    
    prompt = f"""你是一个专业的古诗词提取助手。请从以下教学大纲文档中提取所有古诗词信息。

文档内容：
{document_content}

请严格按照以下JSON格式返回提取的诗词列表（只返回JSON，不要添加任何其他说明文字）：

```json
[
  {{
    "title": "诗词标题",
    "author": "作者姓名",
    "dynasty": "朝代（如：唐、宋、明等）",
    "content": "诗词完整内容（保留原文格式，包含换行）",
    "grade_level": "primary",
    "textbook_version": "人教版"
  }}
]
```

重要要求：
1. 只提取中国古典诗词（唐诗、宋词、元曲等），不要提取现代诗歌
2. content字段必须包含诗词的完整原文，保持原有格式
3. 如果文档中没有明确的学段信息，grade_level可以设为null
4. 如果文档中没有明确的教材版本，textbook_version可以设为null
5. 如果文档中完全没有古诗词，返回空数组: []
6. 必须返回有效的JSON格式，确保所有字符串都用双引号包裹
7. 不要在JSON前后添加任何说明文字，只返回JSON数组

现在开始提取，直接返回JSON数组："""
    
    return prompt


def parse_ai_poetry_response(ai_response: str) -> List[Dict]:
    """
    解析AI返回的诗词JSON数据
    
    Args:
        ai_response: AI返回的文本
        
    Returns:
        诗词列表
    """
    try:
        # 尝试多种方式提取JSON内容
        json_str = None
        
        # 方法1: 提取 ```json ... ``` 代码块
        json_match = re.search(r'```json\s*(.*?)\s*```', ai_response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
            logger.debug("Extracted JSON from ```json``` code block")
        
        # 方法2: 提取 ``` ... ``` 代码块（不带json标记）
        if not json_str:
            json_match = re.search(r'```\s*(.*?)\s*```', ai_response, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                logger.debug("Extracted JSON from ``` code block")
        
        # 方法3: 查找JSON数组 [...] 
        if not json_str:
            json_match = re.search(r'\[\s*\{.*?\}\s*\]', ai_response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                logger.debug("Extracted JSON array directly")
        
        # 方法4: 尝试整个响应作为JSON
        if not json_str:
            json_str = ai_response.strip()
            logger.debug("Using entire response as JSON")
        
        logger.debug(f"JSON string to parse (first 300 chars): {json_str[:300]}...")
        
        # 解析JSON
        poetry_list = json.loads(json_str)
        
        if not isinstance(poetry_list, list):
            logger.warning("AI response is not a list, wrapping in array")
            poetry_list = [poetry_list] if poetry_list else []
        
        logger.info(f"Parsed JSON array with {len(poetry_list)} items")
        
        # 验证和清理数据
        validated_list = []
        for idx, item in enumerate(poetry_list):
            if not isinstance(item, dict):
                logger.warning(f"Item {idx} is not a dict, skipping: {type(item)}")
                continue
            
            # 必需字段验证
            title = item.get('title', '').strip()
            content = item.get('content', '').strip()
            
            if not title or not content:
                logger.warning(f"Item {idx} missing title or content, skipping. Title: '{title}', Content length: {len(content)}")
                continue
            
            # 标准化学段字段
            grade_level = item.get('grade_level')
            if grade_level:
                grade_level = grade_level.lower()
                if grade_level not in ['primary', 'middle', 'high']:
                    logger.debug(f"Invalid grade_level '{grade_level}', setting to None")
                    grade_level = None
            
            validated_item = {
                'title': title,
                'author': (item.get('author') or '佚名').strip(),
                'dynasty': (item.get('dynasty') or '').strip() or None,
                'content': content,
                'grade_level': grade_level,
                'textbook_version': (item.get('textbook_version') or '').strip() or None
            }
            
            validated_list.append(validated_item)
            logger.debug(f"Validated item {idx}: {validated_item['title']} by {validated_item['author']}")
        
        logger.info(f"Successfully validated {len(validated_list)} poems from {len(poetry_list)} items")
        return validated_list
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        logger.error(f"Failed to parse at position {e.pos}")
        logger.error(f"AI response (first 1000 chars): {ai_response[:1000]}")
        raise ValueError(f"AI返回的数据格式无效，无法解析为JSON。错误位置: {e.pos}")
    except Exception as e:
        logger.error(f"Unexpected error parsing AI response: {e}", exc_info=True)
        logger.error(f"AI response (first 1000 chars): {ai_response[:1000]}")
        raise ValueError(f"解析AI返回数据失败: {str(e)}")


def save_poetry_to_database(
    db: Session,
    poetry_list: List[Dict],
    user_id: UUID,
    syllabus_id: UUID
) -> tuple[int, int]:
    """
    将诗词保存到数据库，避免重复
    
    Args:
        db: 数据库会话
        poetry_list: 诗词列表
        user_id: 用户ID
        syllabus_id: 大纲ID
        
    Returns:
        (saved_count, skipped_count) 新增数量和跳过数量
    """
    saved_count = 0
    skipped_count = 0
    
    for poetry_data in poetry_list:
        try:
            # 检查是否已存在相同的诗词（同一用户、同一标题和作者）
            existing = db.query(Poetry).filter(
                Poetry.user_id == user_id,
                Poetry.title == poetry_data['title'],
                Poetry.author == poetry_data['author']
            ).first()
            
            if existing:
                logger.info(
                    f"Poetry already exists, skipping: {poetry_data['title']} by {poetry_data['author']}"
                )
                skipped_count += 1
                continue
            
            # 转换学段枚举
            grade_level = None
            if poetry_data.get('grade_level'):
                try:
                    grade_level = GradeLevel(poetry_data['grade_level'])
                except ValueError:
                    logger.warning(f"Invalid grade level: {poetry_data['grade_level']}")
            
            # 创建新诗词记录
            poetry = Poetry(
                title=poetry_data['title'],
                author=poetry_data['author'],
                dynasty=poetry_data.get('dynasty'),
                content=poetry_data['content'],
                grade_level=grade_level,
                textbook_version=poetry_data.get('textbook_version'),
                user_id=user_id,
                source_syllabus_id=syllabus_id
            )
            
            db.add(poetry)
            saved_count += 1
            
            logger.info(f"Saved poetry: {poetry_data['title']} by {poetry_data['author']}")
            
        except Exception as e:
            logger.error(f"Failed to save poetry {poetry_data.get('title')}: {e}")
            # 继续处理其他诗词
            continue
    
    # 提交所有更改
    try:
        db.commit()
        logger.info(f"Successfully committed {saved_count} poems to database")
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to commit poetry to database: {e}")
        raise
    
    return saved_count, skipped_count


def publish_progress(user_id: str, syllabus_id: str, progress: int, message: str):
    """
    通过Redis发布任务进度更新
    
    Args:
        user_id: 用户ID
        syllabus_id: 大纲ID
        progress: 进度百分比 (0-100)
        message: 进度消息
    """
    try:
        update_data = {
            "type": "syllabus_analysis_progress",
            "syllabus_id": syllabus_id,
            "progress": progress,
            "message": message
        }
        
        # 发布到用户专属频道
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(update_data))
        
        logger.debug(f"Published progress update to {channel}: {progress}%")
        
    except Exception as e:
        logger.error(f"Failed to publish progress update: {e}")


def publish_completion(user_id: str, syllabus_id: str, result: dict):
    """
    发布任务完成通知
    
    Args:
        user_id: 用户ID
        syllabus_id: 大纲ID
        result: 结果数据
    """
    try:
        update_data = {
            "type": "syllabus_analysis_completed",
            "syllabus_id": syllabus_id,
            "result": result
        }
        
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(update_data))
        
        logger.info(f"Published completion notification to {channel}")
        
    except Exception as e:
        logger.error(f"Failed to publish completion notification: {e}")


def publish_failure(user_id: str, syllabus_id: str, error_message: str):
    """
    发布任务失败通知
    
    Args:
        user_id: 用户ID
        syllabus_id: 大纲ID
        error_message: 错误消息
    """
    try:
        update_data = {
            "type": "syllabus_analysis_failed",
            "syllabus_id": syllabus_id,
            "error": error_message
        }
        
        channel = f"task_updates:{user_id}"
        redis_client.publish(channel, json.dumps(update_data))
        
        logger.info(f"Published failure notification to {channel}")
        
    except Exception as e:
        logger.error(f"Failed to publish failure notification: {e}")
