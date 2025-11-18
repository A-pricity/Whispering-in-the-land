"""
测验批改器
负责自动批改测验，包括客观题和主观题的AI批改
"""
from typing import List, Dict, Any
from uuid import UUID
import logging
from sqlalchemy.orm import Session

from models import Exercise, QuestionType, WrongQuestion
from ai_scheduler import AITaskScheduler, call_ai_service_with_retry
from ai_adapters import AIServiceAdapter

logger = logging.getLogger(__name__)


class QuizGrader:
    """测验批改器"""
    
    def __init__(self, db_session: Session, ai_scheduler: AITaskScheduler):
        """
        初始化批改器
        
        Args:
            db_session: 数据库会话
            ai_scheduler: AI任务调度器
        """
        self.db = db_session
        self.ai_scheduler = ai_scheduler
    
    def grade_quiz(
        self,
        user_id: UUID,
        answers: List[Dict[str, Any]],
        quiz_creator_id: UUID = None
    ) -> Dict[str, Any]:
        """
        批改测验
        
        Args:
            user_id: 用户ID（答题者）
            answers: 答案列表，格式：[{"question_id": UUID, "answer": str}, ...]
            quiz_creator_id: 测验创建者ID（可选，用于AI批改时的API密钥回退）
            
        Returns:
            批改结果字典：
            {
                "total_questions": int,
                "correct_count": int,
                "score": float,
                "results": [
                    {
                        "question_id": UUID,
                        "is_correct": bool,
                        "correct_answer": str,
                        "explanation": str,
                        "ai_graded": bool
                    },
                    ...
                ]
            }
        """
        results = []
        correct_count = 0
        
        for answer_data in answers:
            question_id = answer_data["question_id"]
            student_answer = answer_data["answer"]
            
            # 查询题目
            question = self.db.query(Exercise).filter(
                Exercise.id == question_id
            ).first()
            
            if not question:
                logger.warning(f"Question {question_id} not found, skipping")
                continue
            
            # 根据题型批改
            if question.question_type in [QuestionType.CHOICE, QuestionType.FILL_BLANK]:
                # 客观题自动批改
                is_correct = self._grade_objective(question, student_answer)
                explanation = question.explanation if not is_correct else None
                ai_graded = False
            else:
                # 主观题AI批改
                is_correct, explanation = self._grade_subjective(
                    user_id, question, student_answer, quiz_creator_id
                )
                ai_graded = True
            
            if is_correct:
                correct_count += 1
            else:
                # 错题自动加入错题本
                self._add_to_wrong_book(user_id, question, student_answer, explanation)
            
            results.append({
                "question_id": question_id,
                "is_correct": is_correct,
                "correct_answer": question.correct_answer,
                "explanation": explanation,
                "ai_graded": ai_graded
            })
        
        # 计算成绩
        total_questions = len(answers)
        score = (correct_count / total_questions * 100) if total_questions > 0 else 0
        
        return {
            "total_questions": total_questions,
            "correct_count": correct_count,
            "score": round(score, 2),
            "results": results
        }
    
    def _grade_objective(self, question: Exercise, student_answer: str) -> bool:
        """
        批改客观题（选择题、填空题）
        
        Args:
            question: 题目对象
            student_answer: 学生答案
            
        Returns:
            是否正确
        """
        # 标准化答案（去除空格，转小写）
        correct_answer = question.correct_answer.strip().lower()
        student_answer = student_answer.strip().lower()
        
        # 对于选择题，可能是多选，需要排序后比较
        if question.question_type == QuestionType.CHOICE:
            # 如果答案包含逗号或分号，说明是多选
            if ',' in correct_answer or ';' in correct_answer:
                correct_parts = sorted([p.strip() for p in correct_answer.replace(';', ',').split(',')])
                student_parts = sorted([p.strip() for p in student_answer.replace(';', ',').split(',')])
                return correct_parts == student_parts
        
        # 简单字符串比较
        return correct_answer == student_answer
    
    def _grade_subjective(
        self,
        user_id: UUID,
        question: Exercise,
        student_answer: str,
        quiz_creator_id: UUID = None
    ) -> tuple[bool, str]:
        """
        AI批改主观题（简答题）
        
        Args:
            user_id: 用户ID（答题者）
            question: 题目对象
            student_answer: 学生答案
            quiz_creator_id: 测验创建者ID（用于API密钥回退）
            
        Returns:
            (是否正确, 详细解析)
        """
        try:
            # 尝试获取学生的AI适配器
            adapter = None
            try:
                adapter = self.ai_scheduler.get_active_adapter(user_id, "TEXT_GENERATION")
                logger.info(f"Using student {user_id}'s API key for grading")
            except ValueError as e:
                # 学生没有配置API密钥，尝试使用测验创建者的密钥
                logger.info(f"Student {user_id} has no API key, trying quiz creator's key")
                if quiz_creator_id:
                    try:
                        adapter = self.ai_scheduler.get_active_adapter(quiz_creator_id, "TEXT_GENERATION")
                        logger.info(f"Using quiz creator {quiz_creator_id}'s API key for grading")
                    except ValueError:
                        # 测验创建者也没有密钥，尝试使用题目创建者的密钥
                        logger.info(f"Quiz creator has no API key, trying question creator's key")
                        if question.user_id and question.user_id != quiz_creator_id:
                            try:
                                adapter = self.ai_scheduler.get_active_adapter(question.user_id, "TEXT_GENERATION")
                                logger.info(f"Using question creator {question.user_id}'s API key for grading")
                            except ValueError:
                                logger.warning(f"Question creator {question.user_id} also has no API key")
                                raise e
                        else:
                            raise e
                elif question.user_id:
                    # 没有测验创建者ID，尝试使用题目创建者的密钥
                    try:
                        adapter = self.ai_scheduler.get_active_adapter(question.user_id, "TEXT_GENERATION")
                        logger.info(f"Using question creator {question.user_id}'s API key for grading")
                    except ValueError:
                        logger.warning(f"Question creator {question.user_id} also has no API key")
                        raise e
                else:
                    raise e
            
            if not adapter:
                raise ValueError("无法获取AI适配器")
            
            # 构建批改提示词
            prompt = self._build_grading_prompt(question, student_answer)
            
            # 调用AI批改
            result = call_ai_service_with_retry(
                adapter,
                "generate_text",
                prompt,
                max_retries=2
            )
            
            # 解析AI返回结果
            is_correct, explanation = self._parse_grading_result(result)
            
            logger.info(
                f"AI graded question {question.id}: "
                f"correct={is_correct}, explanation_length={len(explanation)}"
            )
            
            return is_correct, explanation
            
        except ValueError as e:
            # API密钥未配置
            logger.warning(f"AI grading skipped for question {question.id}: {e}")
            return False, f"AI批改功能需要配置API密钥。请参考标准答案：{question.correct_answer}\n\n{question.explanation or ''}"
        except Exception as e:
            logger.error(f"AI grading failed for question {question.id}: {e}", exc_info=True)
            # 如果AI批改失败，采用保守策略：标记为错误，并生成默认解析
            return False, f"AI批改暂时不可用，请参考标准答案：{question.correct_answer}\n\n{question.explanation or ''}"
    
    def _build_grading_prompt(self, question: Exercise, student_answer: str) -> str:
        """
        构建AI批改提示词
        
        Args:
            question: 题目对象
            student_answer: 学生答案
            
        Returns:
            提示词字符串
        """
        prompt = f"""你是一位专业的古诗文教师，请批改以下学生的答题。

题目：{question.question_text}

标准答案：{question.correct_answer}

学生答案：{student_answer}

请按照以下格式回答：
1. 首先判断学生答案是否正确，只回答"正确"或"错误"
2. 然后提供详细的解析，包括：
   - 如果正确：肯定学生的理解，并可以适当补充
   - 如果错误：指出错误之处，解释正确答案的要点，并给出改进建议

请严格按照以下格式输出：
判断：[正确/错误]
解析：[详细解析内容]
"""
        return prompt
    
    def _parse_grading_result(self, ai_result: str) -> tuple[bool, str]:
        """
        解析AI批改结果
        
        Args:
            ai_result: AI返回的批改结果
            
        Returns:
            (是否正确, 详细解析)
        """
        try:
            # 提取判断结果
            is_correct = False
            explanation = ai_result
            
            # 查找"判断："关键词
            if "判断：" in ai_result or "判断:" in ai_result:
                lines = ai_result.split('\n')
                for i, line in enumerate(lines):
                    if "判断" in line:
                        # 提取判断结果
                        if "正确" in line and "错误" not in line:
                            is_correct = True
                        elif "错误" in line:
                            is_correct = False
                        
                        # 提取解析部分
                        explanation_lines = []
                        for j in range(i + 1, len(lines)):
                            if "解析" in lines[j]:
                                # 从解析行开始收集
                                explanation_lines = lines[j:]
                                break
                        
                        if explanation_lines:
                            explanation = '\n'.join(explanation_lines)
                            # 移除"解析："前缀
                            explanation = explanation.replace("解析：", "").replace("解析:", "").strip()
                        break
            else:
                # 如果没有找到标准格式，尝试简单判断
                if "正确" in ai_result[:50] and "错误" not in ai_result[:50]:
                    is_correct = True
                explanation = ai_result
            
            return is_correct, explanation
            
        except Exception as e:
            logger.error(f"Failed to parse AI grading result: {e}")
            # 解析失败时，采用保守策略
            return False, ai_result
    
    def _add_to_wrong_book(
        self,
        user_id: UUID,
        question: Exercise,
        wrong_answer: str,
        explanation: str
    ):
        """
        将错题添加到错题本
        
        Args:
            user_id: 用户ID
            question: 题目对象
            wrong_answer: 错误答案
            explanation: 解析
        """
        try:
            # 检查是否已存在该错题
            existing = self.db.query(WrongQuestion).filter(
                WrongQuestion.user_id == user_id,
                WrongQuestion.question_id == question.id
            ).first()
            
            if existing:
                # 更新错误次数和最后错误时间
                existing.wrong_count += 1
                existing.last_wrong_at = func.now()
                existing.wrong_answer = wrong_answer
                if explanation:
                    existing.ai_explanation = explanation
                # 重新标记为未掌握
                existing.is_mastered = False
                
                logger.info(
                    f"Updated wrong question {question.id} for user {user_id}, "
                    f"count={existing.wrong_count}"
                )
            else:
                # 创建新的错题记录
                wrong_question = WrongQuestion(
                    user_id=user_id,
                    question_id=question.id,
                    wrong_answer=wrong_answer,
                    ai_explanation=explanation,
                    wrong_count=1,
                    is_mastered=False
                )
                self.db.add(wrong_question)
                
                logger.info(f"Added new wrong question {question.id} for user {user_id}")
            
            self.db.commit()
            
        except Exception as e:
            logger.error(f"Failed to add wrong question to book: {e}")
            self.db.rollback()
    
    def generate_explanation_for_wrong_answer(
        self,
        user_id: UUID,
        question: Exercise,
        wrong_answer: str
    ) -> str:
        """
        为错题生成AI解析
        
        Args:
            user_id: 用户ID
            question: 题目对象
            wrong_answer: 错误答案
            
        Returns:
            AI生成的详细解析
        """
        try:
            # 获取AI适配器
            adapter = self.ai_scheduler.get_active_adapter(user_id, "TEXT_GENERATION")
            
            # 构建解析提示词
            prompt = f"""你是一位专业的古诗文教师，请为以下错题生成详细解析。

题目：{question.question_text}

正确答案：{question.correct_answer}

学生答案：{wrong_answer}

请提供详细的解析，包括：
1. 分析学生为什么会答错（可能的误解或知识盲点）
2. 解释正确答案的要点和依据
3. 给出记忆技巧或解题思路
4. 提供相关的知识拓展

请用通俗易懂的语言，帮助学生真正理解和掌握这道题。
"""
            
            # 调用AI生成解析
            explanation = call_ai_service_with_retry(
                adapter,
                "generate_text",
                prompt,
                max_retries=2
            )
            
            logger.info(
                f"Generated explanation for wrong question {question.id}, "
                f"length={len(explanation)}"
            )
            
            return explanation
            
        except Exception as e:
            logger.error(f"Failed to generate explanation: {e}")
            # 返回默认解析
            return f"正确答案是：{question.correct_answer}\n\n{question.explanation or '请仔细对比你的答案和正确答案，找出差异。'}"


# 导入func用于时间戳
from sqlalchemy.sql import func
