"""
练习题生成Celery任务
负责异步生成各类练习题（选择题、填空题、简答题）
"""
from celery import Task
from sqlalchemy.orm import Session
from sqlalchemy import or_
from uuid import UUID
import logging
import json
from datetime import datetime
from typing import List, Dict, Any

from tasks import celery_app
from database import SessionLocal
from models import Exercise, Poetry, AITask, TaskStatus, User, QuestionType
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
from redis_client import redis_client

logger = logging.getLogger(__name__)


def build_exercise_prompt(poetry: Poetry, question_type: str, count: int) -> str:
    """
    构建练习题生成的Prompt模板
    
    Args:
        poetry: 诗词对象
        question_type: 题目类型
        count: 生成数量
        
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
        QuestionType.CHOICE.value: f"""
{base_info}

请为这首诗词生成{count}道选择题。

**重要格式要求：**
1. question_text 只包含题目问题本身，不要包含选项内容
2. 选项内容单独放在 options 对象中
3. 每个选项只包含选项内容，不要包含 A/B/C/D 标记

**题目要求：**
1. 题目类型：单项选择题（4个选项，A/B/C/D）
2. 考查内容：可以涉及诗词理解、意象分析、艺术手法、作者背景等
3. 难度适中：适合学生练习
4. 答案明确：只有一个正确答案
5. 解析详细：提供详细的答案解析

**输出格式示例：**
{{
  "questions": [
    {{
      "question_text": "《江南》一诗的作者属于哪个朝代？",
      "options": {{
        "A": "唐",
        "B": "宋",
        "C": "汉",
        "D": "明"
      }},
      "correct_answer": "C",
      "explanation": "《江南》是汉乐府民歌，创作于汉代。",
      "difficulty": 1
    }}
  ]
}}

**注意事项：**
- question_text 不要包含选项内容，只写问题
- options 中的值不要包含 A/B/C/D 标记
- difficulty 为 1-5 的整数
- correct_answer 必须是 A/B/C/D 之一
- 确保输出是有效的 JSON 格式
- 不要在 JSON 前后添加任何其他文字
""",
        
        QuestionType.FILL_BLANK.value: f"""
{base_info}

请为这首诗词生成{count}道填空题，要求：

1. 题目类型：填空题（可以是诗句填空、关键词填空等）
2. 考查内容：诗词原文、关键意象、重要概念等
3. 空格设置：每题1-3个空格
4. 答案明确：答案应该唯一或有明确的标准答案
5. 解析详细：提供详细的答案解析

请严格按照以下JSON格式输出（不要包含任何其他文字）：
{{
  "questions": [
    {{
      "question_text": "题目内容（用______表示空格）",
      "correct_answer": "标准答案（多个答案用|分隔）",
      "explanation": "答案解析",
      "difficulty": 2
    }}
  ]
}}

示例：
{{
  "questions": [
    {{
      "question_text": "《静夜思》中'______，疑是地上霜'描写了月光的明亮。",
      "correct_answer": "床前明月光",
      "explanation": "这是《静夜思》的第一句，描写了月光照在床前的景象。",
      "difficulty": 1
    }}
  ]
}}

注意：
- difficulty为1-5的整数
- 如果有多个可接受的答案，用|分隔（如"答案1|答案2"）
- 确保输出是有效的JSON格式
""",
        
        QuestionType.SHORT_ANSWER.value: f"""
{base_info}

请为这首诗词生成{count}道简答题，要求：

1. 题目类型：简答题（需要学生用自己的语言回答）
2. 考查内容：诗词理解、情感分析、艺术手法、主题思想等
3. 答案开放：允许学生有一定的发挥空间
4. 参考答案：提供详细的参考答案和评分要点
5. 解析详细：说明答题思路和关键点

请严格按照以下JSON格式输出（不要包含任何其他文字）：
{{
  "questions": [
    {{
      "question_text": "题目内容",
      "correct_answer": "参考答案（包含主要得分点）",
      "explanation": "答题思路和评分要点",
      "difficulty": 3
    }}
  ]
}}

示例：
{{
  "questions": [
    {{
      "question_text": "请分析《静夜思》中诗人表达的情感。",
      "correct_answer": "诗人通过描写月夜思乡的情景，表达了深切的思乡之情。关键点：1) 月光引发思乡；2) 举头望月、低头思故乡的动作描写；3) 孤独寂寞的情感基调。",
      "explanation": "评分要点：能够准确识别思乡主题（2分），能够结合诗句分析（2分），语言表达清晰（1分）。",
      "difficulty": 3
    }}
  ]
}}

注意：
- difficulty为1-5的整数
- correct_answer应包含主要得分点
- explanation应说明评分标准
- 确保输出是有效的JSON格式
"""
    }
    
    return prompts.get(question_type, prompts[QuestionType.CHOICE.value])


def parse_exercise_response(content: str, question_type: str) -> List[Dict[str, Any]]:
    """
    解析AI返回的练习题JSON内容
    
    Args:
        content: AI返回的JSON字符串
        question_type: 题目类型
        
    Returns:
        解析后的题目列表
        
    Raises:
        ValueError: JSON解析失败或格式不正确
    """
    try:
        # 尝试提取JSON内容（处理可能包含其他文字的情况）
        content = content.strip()
        
        # 查找JSON开始和结束位置
        start_idx = content.find('{')
        end_idx = content.rfind('}')
        
        if start_idx == -1 or end_idx == -1:
            raise ValueError("未找到有效的JSON内容")
        
        json_content = content[start_idx:end_idx + 1]
        data = json.loads(json_content)
        
        if 'questions' not in data:
            raise ValueError("JSON格式错误：缺少questions字段")
        
        questions = data['questions']
        
        if not isinstance(questions, list):
            raise ValueError("JSON格式错误：questions应该是数组")
        
        # 验证每个题目的格式
        parsed_questions = []
        for idx, q in enumerate(questions):
            if not isinstance(q, dict):
                logger.warning(f"Question {idx} is not a dict, skipping")
                continue
            
            # 验证必需字段
            required_fields = ['question_text', 'correct_answer', 'explanation']
            missing_fields = [f for f in required_fields if f not in q]
            
            if missing_fields:
                logger.warning(f"Question {idx} missing fields: {missing_fields}, skipping")
                continue
            
            # 对于选择题，验证options字段
            if question_type == QuestionType.CHOICE.value:
                if 'options' not in q:
                    logger.warning(f"Choice question {idx} missing options, skipping")
                    continue
                
                if not isinstance(q['options'], dict):
                    logger.warning(f"Choice question {idx} options is not a dict, skipping")
                    continue
                
                # 验证选项包含A/B/C/D
                required_options = ['A', 'B', 'C', 'D']
                if not all(opt in q['options'] for opt in required_options):
                    logger.warning(f"Choice question {idx} missing required options, skipping")
                    continue
                
                # 验证correct_answer是有效的选项
                if q['correct_answer'] not in required_options:
                    logger.warning(f"Choice question {idx} has invalid correct_answer, skipping")
                    continue
            
            # 设置默认难度
            if 'difficulty' not in q or not isinstance(q['difficulty'], int):
                q['difficulty'] = 2
            
            # 确保难度在1-5范围内
            q['difficulty'] = max(1, min(5, q['difficulty']))
            
            parsed_questions.append(q)
        
        if not parsed_questions:
            raise ValueError("没有解析到有效的题目")
        
        logger.info(f"Successfully parsed {len(parsed_questions)} questions from AI response")
        return parsed_questions
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing failed: {e}")
        logger.error(f"Content: {content[:500]}...")  # 只记录前500字符
        raise ValueError(f"AI返回的内容不是有效的JSON格式: {str(e)}")
    except Exception as e:
        logger.error(f"Exercise parsing failed: {e}")
        raise ValueError(f"解析练习题失败: {str(e)}")


def publish_task_update(user_id: str, message: dict):
    """
    通过Redis发布任务更新消息
    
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
def generate_exercises(
    self,
    user_id: str,
    poetry_id: str,
    question_types: List[dict],
    difficulty: str = None,
    ai_task_id: str = None
):
    """
    生成练习题异步任务
    
    Args:
        self: Celery任务实例
        user_id: 用户ID（字符串格式）
        poetry_id: 诗词ID（字符串格式）
        question_types: 题目类型配置列表，格式：[{"type": "choice", "count": 5}, ...]
        difficulty: 难度等级（可选）
        ai_task_id: AI任务记录ID（可选）
        
    Returns:
        包含生成结果的字典
    """
    db = self.db
    user_uuid = UUID(user_id)
    poetry_uuid = UUID(poetry_id)
    
    try:
        # 更新任务状态为处理中
        self.update_state(state='PROGRESS', meta={'progress': 5, 'status': '正在准备...'})
        
        # 更新AI任务记录
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.PROCESSING
                ai_task.progress = 5
                ai_task.started_at = datetime.now()
                db.commit()
        
        # 推送进度更新
        publish_task_update(user_id, {
            'type': 'task_progress',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 5,
            'message': '正在准备生成练习题...'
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
        
        # 获取AI调度器
        scheduler = AITaskScheduler(db)
        
        total_types = len(question_types)
        all_exercises = []
        generated_count = 0
        
        # 逐个类型生成题目
        for idx, question_config in enumerate(question_types):
            try:
                question_type = question_config["type"]
                count_per_type = question_config["count"]
                
                progress = 10 + int((idx / total_types) * 70)
                type_name = {
                    QuestionType.CHOICE.value: "选择题",
                    QuestionType.FILL_BLANK.value: "填空题",
                    QuestionType.SHORT_ANSWER.value: "简答题"
                }.get(question_type, question_type)
                
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'progress': progress,
                        'status': f'正在生成{type_name}... ({idx + 1}/{total_types})'
                    }
                )
                
                publish_task_update(user_id, {
                    'type': 'task_progress',
                    'task_id': self.request.id,
                    'ai_task_id': ai_task_id,
                    'status': 'processing',
                    'progress': progress,
                    'message': f'正在生成{type_name}... ({idx + 1}/{total_types})'
                })
                
                # 构建Prompt
                prompt = build_exercise_prompt(poetry, question_type, count_per_type)
                logger.info(f"Built prompt for question type: {question_type}")
                
                # 调用AI生成
                logger.info(f"Calling AI service for question type: {question_type}")
                adapter = scheduler.get_active_adapter(user_uuid, 'TEXT_GENERATION')
                
                content = call_ai_service_with_retry(
                    adapter,
                    'generate_text',
                    prompt,
                    max_retries=3
                )
                
                logger.info(f"AI generation completed for {question_type}, content length: {len(content)}")
                
                # 解析AI返回的题目
                parsed_questions = parse_exercise_response(content, question_type)
                logger.info(f"Parsed {len(parsed_questions)} questions for {question_type}")
                
                # 保存题目到数据库
                for question_data in parsed_questions:
                    exercise = Exercise(
                        poetry_id=poetry_uuid,
                        question_type=QuestionType(question_type),
                        question_text=question_data['question_text'],
                        options=question_data.get('options'),  # 只有选择题有options
                        correct_answer=question_data['correct_answer'],
                        explanation=question_data.get('explanation', ''),
                        difficulty=question_data.get('difficulty', 2),
                        user_id=user_uuid
                    )
                    db.add(exercise)
                    all_exercises.append({
                        'question_type': question_type,
                        'question_text': question_data['question_text']
                    })
                    generated_count += 1
                
                db.commit()
                logger.info(f"Saved {len(parsed_questions)} exercises for {question_type}")
                
            except Exception as type_error:
                logger.error(f"Failed to generate {question_type}: {type_error}")
                # 继续处理其他类型，不中断整个任务
                continue
        
        if generated_count == 0:
            raise ValueError("未能生成任何有效的练习题")
        
        # 更新进度到90%
        self.update_state(state='PROGRESS', meta={'progress': 90, 'status': '正在完成...'})
        publish_task_update(user_id, {
            'type': 'task_progress',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 90,
            'message': '正在完成练习题生成...'
        })
        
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
                    AchievementService.EVENT_EXERCISE_GENERATED,
                    {"count": generated_count}
                )
            )
            loop.close()
            logger.info(f"Achievement check triggered for exercise generation")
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
                    'total_generated': generated_count,
                    'poetry_title': poetry.title,
                    'question_types': question_types
                }
                db.commit()
        
        # 推送完成通知
        publish_task_update(user_id, {
            'type': 'task_completed',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'completed',
            'progress': 100,
            'message': f'练习题生成完成！共生成{generated_count}道题目',
            'result': {
                'total_generated': generated_count,
                'poetry_title': poetry.title,
                'question_types': question_types
            }
        })
        
        return {
            'total_generated': generated_count,
            'poetry_title': poetry.title,
            'question_types': question_types
        }
        
    except Exception as e:
        logger.error(f"Exercise generation failed: {e}", exc_info=True)
        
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
            'type': 'task_failed',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'failed',
            'progress': 0,
            'message': f'练习题生成失败: {str(e)}',
            'error': str(e)
        })
        
        raise



@celery_app.task(bind=True, base=DatabaseTask)
def generate_batch_exercises(
    self,
    user_id: str,
    poetry_ids: List[str],
    question_config: dict,
    ai_task_id: str = None
):
    """
    批量生成练习题异步任务
    
    为多首诗词批量生成练习题，支持实时进度推送。
    
    Args:
        self: Celery任务实例
        user_id: 用户ID（字符串格式）
        poetry_ids: 诗词ID列表（字符串格式）
        question_config: 题目生成配置
        ai_task_id: AI任务记录ID（可选）
        
    Returns:
        包含生成结果的字典
    """
    db = self.db
    user_uuid = UUID(user_id)
    
    try:
        # 更新任务状态为处理中
        self.update_state(state='PROGRESS', meta={'progress': 0, 'status': '正在准备批量生成...'})
        
        # 更新AI任务记录
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.PROCESSING
                ai_task.progress = 0
                ai_task.started_at = datetime.now()
                db.commit()
        
        # 推送进度更新
        publish_task_update(user_id, {
            'type': 'task_progress',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 0,
            'message': f'开始为{len(poetry_ids)}首诗词批量生成练习题...',
            'poetry_count': len(poetry_ids),
            'completed_count': 0
        })
        
        # 解析配置
        choice_count = question_config.get('choice_count', 0)
        fill_blank_count = question_config.get('fill_blank_count', 0)
        short_answer_count = question_config.get('short_answer_count', 0)
        difficulty = question_config.get('difficulty', 'medium')
        custom_requirements = question_config.get('custom_requirements', '')
        
        # 构建题目类型配置
        question_types = []
        if choice_count > 0:
            question_types.append({"type": QuestionType.CHOICE.value, "count": choice_count})
        if fill_blank_count > 0:
            question_types.append({"type": QuestionType.FILL_BLANK.value, "count": fill_blank_count})
        if short_answer_count > 0:
            question_types.append({"type": QuestionType.SHORT_ANSWER.value, "count": short_answer_count})
        
        total_poetries = len(poetry_ids)
        total_generated = 0
        failed_poetries = []
        success_poetries = []
        all_exercises = []  # 存储所有生成的题目
        
        # 逐个诗词生成题目
        for idx, poetry_id_str in enumerate(poetry_ids):
            try:
                poetry_uuid = UUID(poetry_id_str)
                
                # 获取诗词信息
                poetry = db.query(Poetry).filter(
                    Poetry.id == poetry_uuid,
                    or_(
                        Poetry.user_id == user_uuid,
                        Poetry.is_public == True
                    )
                ).first()
                
                if not poetry:
                    logger.warning(f"Poetry {poetry_id_str} not found or no access")
                    failed_poetries.append({
                        'poetry_id': poetry_id_str,
                        'error': '诗词不存在或无权访问'
                    })
                    continue
                
                # 更新进度
                progress = int((idx / total_poetries) * 90)
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'progress': progress,
                        'status': f'正在为《{poetry.title}》生成题目... ({idx + 1}/{total_poetries})'
                    }
                )
                
                publish_task_update(user_id, {
                    'type': 'task_progress',
                    'task_id': self.request.id,
                    'ai_task_id': ai_task_id,
                    'status': 'processing',
                    'progress': progress,
                    'message': f'正在为《{poetry.title}》生成题目... ({idx + 1}/{total_poetries})',
                    'poetry_count': total_poetries,
                    'completed_count': idx,
                    'current_poetry': poetry.title
                })
                
                # 获取AI调度器
                scheduler = AITaskScheduler(db)
                
                # 为每种题型生成题目
                poetry_generated_count = 0
                for question_config_item in question_types:
                    try:
                        question_type = question_config_item["type"]
                        count_per_type = question_config_item["count"]
                        
                        # 构建Prompt
                        prompt = build_exercise_prompt(poetry, question_type, count_per_type)
                        
                        # 调用AI生成
                        adapter = scheduler.get_active_adapter(user_uuid, 'TEXT_GENERATION')
                        content = call_ai_service_with_retry(
                            adapter,
                            'generate_text',
                            prompt,
                            max_retries=3
                        )
                        
                        # 解析AI返回的题目
                        parsed_questions = parse_exercise_response(content, question_type)
                        
                        # 保存题目到数据库
                        for question_data in parsed_questions:
                            exercise = Exercise(
                                poetry_id=poetry_uuid,
                                question_type=QuestionType(question_type),
                                question_text=question_data['question_text'],
                                options=question_data.get('options'),
                                correct_answer=question_data['correct_answer'],
                                explanation=question_data.get('explanation', ''),
                                difficulty=question_data.get('difficulty', 2),
                                user_id=user_uuid
                            )
                            db.add(exercise)
                            poetry_generated_count += 1
                            
                            # 添加到返回列表（用于前端显示）
                            all_exercises.append({
                                'poetry_id': str(poetry_uuid),
                                'poetry_title': poetry.title,
                                'question_type': question_type,
                                'question_text': question_data['question_text'],
                                'content': question_data['question_text'],  # 前端兼容字段
                                'options': question_data.get('options'),
                                'correct_answer': question_data['correct_answer'],
                                'explanation': question_data.get('explanation', ''),
                                'difficulty': {1: 'easy', 2: 'easy', 3: 'medium', 4: 'hard', 5: 'hard'}.get(question_data.get('difficulty', 2), 'medium'),
                                'score': 10
                            })
                        
                        db.commit()
                        
                    except Exception as type_error:
                        logger.error(f"Failed to generate {question_type} for poetry {poetry_id_str}: {type_error}")
                        continue
                
                if poetry_generated_count > 0:
                    total_generated += poetry_generated_count
                    success_poetries.append({
                        'poetry_id': poetry_id_str,
                        'poetry_title': poetry.title,
                        'generated_count': poetry_generated_count
                    })
                else:
                    failed_poetries.append({
                        'poetry_id': poetry_id_str,
                        'poetry_title': poetry.title,
                        'error': '未能生成任何题目'
                    })
                
            except Exception as poetry_error:
                logger.error(f"Failed to process poetry {poetry_id_str}: {poetry_error}")
                failed_poetries.append({
                    'poetry_id': poetry_id_str,
                    'error': str(poetry_error)
                })
                continue
        
        # 更新进度到95%
        self.update_state(state='PROGRESS', meta={'progress': 95, 'status': '正在完成...'})
        publish_task_update(user_id, {
            'type': 'task_progress',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'processing',
            'progress': 95,
            'message': '正在完成批量生成...',
            'poetry_count': total_poetries,
            'completed_count': total_poetries
        })
        
        # 触发成就检查
        try:
            import asyncio
            from achievement_service import trigger_achievement_check, AchievementService
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                trigger_achievement_check(
                    db,
                    user_uuid,
                    AchievementService.EVENT_EXERCISE_GENERATED,
                    {"count": total_generated}
                )
            )
            loop.close()
        except Exception as e:
            logger.warning(f"Failed to trigger achievement check: {e}")
        
        # 更新AI任务记录为完成
        if ai_task_id:
            ai_task = db.query(AITask).filter(AITask.id == UUID(ai_task_id)).first()
            if ai_task:
                ai_task.status = TaskStatus.COMPLETED
                ai_task.progress = 100
                ai_task.completed_at = datetime.now()
                ai_task.result_data = {
                    'total_generated': total_generated,
                    'total_poetries': total_poetries,
                    'success_count': len(success_poetries),
                    'failed_count': len(failed_poetries),
                    'success_poetries': success_poetries,
                    'failed_poetries': failed_poetries,
                    'question_config': question_config
                }
                db.commit()
        
        # 推送完成通知
        result_message = f'批量生成完成！共为{len(success_poetries)}首诗词生成了{total_generated}道题目'
        if failed_poetries:
            result_message += f'，{len(failed_poetries)}首诗词生成失败'
        
        publish_task_update(user_id, {
            'type': 'task_completed',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'completed',
            'progress': 100,
            'message': result_message,
            'result': {
                'total_generated': total_generated,
                'total_poetries': total_poetries,
                'success_count': len(success_poetries),
                'failed_count': len(failed_poetries),
                'success_poetries': success_poetries,
                'failed_poetries': failed_poetries,
                'exercises': all_exercises  # 返回所有生成的题目
            }
        })
        
        return {
            'total_generated': total_generated,
            'total_poetries': total_poetries,
            'success_count': len(success_poetries),
            'failed_count': len(failed_poetries),
            'success_poetries': success_poetries,
            'failed_poetries': failed_poetries
        }
        
    except Exception as e:
        logger.error(f"Batch exercise generation failed: {e}", exc_info=True)
        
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
            'type': 'task_failed',
            'task_id': self.request.id,
            'ai_task_id': ai_task_id,
            'status': 'failed',
            'progress': 0,
            'message': f'批量生成失败: {str(e)}',
            'error': str(e)
        })
        
        raise
