"""
查询优化工具

提供查询优化辅助函数，避免N+1问题
"""
from sqlalchemy.orm import Session, joinedload, selectinload, subqueryload
from sqlalchemy import func
from typing import List, Optional
from uuid import UUID

from models import (
    Poetry, TeachingMaterial, Exercise, Quiz, QuizRecord,
    QuizQuestion, Class, ClassMembership, User, WrongQuestion
)
import logging

logger = logging.getLogger(__name__)


class QueryOptimizer:
    """查询优化器"""
    
    @staticmethod
    def get_poetry_with_resources(db: Session, poetry_id: UUID, user_id: UUID) -> Optional[Poetry]:
        """
        获取诗词及其关联资源（优化版，避免N+1）
        
        使用joinedload预加载关联的教学材料和练习题
        
        Args:
            db: 数据库会话
            poetry_id: 诗词ID
            user_id: 用户ID
            
        Returns:
            Poetry对象（包含预加载的关联资源）
        """
        poetry = db.query(Poetry).options(
            joinedload(Poetry.teaching_materials),
            joinedload(Poetry.exercises)
        ).filter(
            Poetry.id == poetry_id,
            Poetry.user_id == user_id
        ).first()
        
        return poetry
    
    @staticmethod
    def get_poetry_list_with_counts(
        db: Session,
        user_id: UUID,
        filters: dict = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple:
        """
        获取诗词列表及资源统计（优化版）
        
        使用子查询统计关联资源数量，避免N+1问题
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            (诗词列表, 总数)
        """
        # 构建基础查询
        query = db.query(
            Poetry,
            func.count(TeachingMaterial.id).label('material_count'),
            func.count(Exercise.id).label('exercise_count')
        ).outerjoin(
            TeachingMaterial,
            Poetry.id == TeachingMaterial.poetry_id
        ).outerjoin(
            Exercise,
            Poetry.id == Exercise.poetry_id
        ).filter(
            Poetry.user_id == user_id
        ).group_by(Poetry.id)
        
        # 应用筛选条件
        if filters:
            if 'search' in filters and filters['search']:
                search_pattern = f"%{filters['search']}%"
                from sqlalchemy import or_
                query = query.filter(
                    or_(
                        Poetry.title.ilike(search_pattern),
                        Poetry.author.ilike(search_pattern),
                        Poetry.dynasty.ilike(search_pattern)
                    )
                )
            
            if 'grade_level' in filters and filters['grade_level']:
                query = query.filter(Poetry.grade_level == filters['grade_level'])
            
            if 'textbook_version' in filters and filters['textbook_version']:
                query = query.filter(Poetry.textbook_version == filters['textbook_version'])
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        results = query.order_by(Poetry.created_at.desc()).offset(offset).limit(page_size).all()
        
        # 构建结果
        poetry_list = []
        for poetry, material_count, exercise_count in results:
            poetry.material_count = material_count
            poetry.exercise_count = exercise_count
            poetry_list.append(poetry)
        
        return poetry_list, total
    
    @staticmethod
    def get_class_with_students(db: Session, class_id: UUID, teacher_id: UUID) -> Optional[Class]:
        """
        获取班级及学生列表（优化版）
        
        使用selectinload预加载学生信息
        
        Args:
            db: 数据库会话
            class_id: 班级ID
            teacher_id: 教师ID
            
        Returns:
            Class对象（包含预加载的学生）
        """
        class_obj = db.query(Class).options(
            selectinload(Class.memberships).selectinload(ClassMembership.student)
        ).filter(
            Class.id == class_id,
            Class.teacher_id == teacher_id
        ).first()
        
        return class_obj
    
    @staticmethod
    def get_students_with_stats(db: Session, class_id: UUID) -> List[dict]:
        """
        获取班级学生及学习统计（优化版）
        
        使用单个查询获取所有统计数据，避免N+1问题
        
        Args:
            db: 数据库会话
            class_id: 班级ID
            
        Returns:
            学生统计数据列表
        """
        from models import MembershipStatus
        
        # 获取班级学生
        memberships = db.query(ClassMembership).options(
            joinedload(ClassMembership.student)
        ).filter(
            ClassMembership.class_id == class_id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).all()
        
        if not memberships:
            return []
        
        student_ids = [m.student_id for m in memberships]
        
        # 批量查询测验统计
        quiz_stats = db.query(
            QuizRecord.user_id,
            func.count(QuizRecord.id).label('quiz_count'),
            func.avg(QuizRecord.score).label('avg_score')
        ).filter(
            QuizRecord.user_id.in_(student_ids)
        ).group_by(QuizRecord.user_id).all()
        
        # 批量查询错题统计
        wrong_stats = db.query(
            WrongQuestion.user_id,
            func.count(WrongQuestion.id).label('wrong_count')
        ).filter(
            WrongQuestion.user_id.in_(student_ids),
            WrongQuestion.is_mastered == False
        ).group_by(WrongQuestion.user_id).all()
        
        # 构建统计字典
        quiz_dict = {stat.user_id: (stat.quiz_count, stat.avg_score) for stat in quiz_stats}
        wrong_dict = {stat.user_id: stat.wrong_count for stat in wrong_stats}
        
        # 组装结果
        results = []
        for membership in memberships:
            student = membership.student
            quiz_count, avg_score = quiz_dict.get(student.id, (0, 0.0))
            wrong_count = wrong_dict.get(student.id, 0)
            
            results.append({
                "id": student.id,
                "username": student.username,
                "email": student.email,
                "quiz_count": quiz_count,
                "avg_score": float(avg_score) if avg_score else 0.0,
                "wrong_question_count": wrong_count,
                "joined_at": membership.approved_at or membership.joined_at
            })
        
        return results
    
    @staticmethod
    def get_quiz_with_questions(db: Session, quiz_id: UUID, user_id: UUID) -> Optional[Quiz]:
        """
        获取测验及题目（优化版）
        
        使用joinedload预加载题目和练习题
        
        Args:
            db: 数据库会话
            quiz_id: 测验ID
            user_id: 用户ID
            
        Returns:
            Quiz对象（包含预加载的题目）
        """
        quiz = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise)
        ).filter(
            Quiz.id == quiz_id,
            Quiz.user_id == user_id
        ).first()
        
        return quiz
    
    @staticmethod
    def get_quiz_records_with_details(
        db: Session,
        user_id: UUID,
        filters: dict = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple:
        """
        获取测验记录及详情（优化版）
        
        使用joinedload预加载关联数据
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            (记录列表, 总数)
        """
        # 构建查询
        query = db.query(QuizRecord).options(
            joinedload(QuizRecord.quiz).joinedload(Quiz.poetry)
        ).filter(
            QuizRecord.user_id == user_id
        )
        
        # 应用筛选
        if filters and 'poetry_id' in filters and filters['poetry_id']:
            query = query.join(Quiz).filter(Quiz.poetry_id == filters['poetry_id'])
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        records = query.order_by(QuizRecord.completed_at.desc()).offset(offset).limit(page_size).all()
        
        return records, total
    
    @staticmethod
    def get_wrong_questions_with_details(
        db: Session,
        user_id: UUID,
        filters: dict = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple:
        """
        获取错题及详情（优化版）
        
        使用joinedload预加载题目和诗词信息
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            (错题列表, 总数)
        """
        # 构建查询
        query = db.query(WrongQuestion).options(
            joinedload(WrongQuestion.question).joinedload(Exercise.poetry)
        ).filter(
            WrongQuestion.user_id == user_id
        )
        
        # 应用筛选
        if filters:
            if 'poetry_id' in filters and filters['poetry_id']:
                query = query.join(Exercise).filter(Exercise.poetry_id == filters['poetry_id'])
            
            if 'question_type' in filters and filters['question_type']:
                query = query.join(Exercise).filter(Exercise.question_type == filters['question_type'])
            
            if 'is_mastered' in filters:
                query = query.filter(WrongQuestion.is_mastered == filters['is_mastered'])
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        wrong_questions = query.order_by(WrongQuestion.last_wrong_at.desc()).offset(offset).limit(page_size).all()
        
        return wrong_questions, total
    
    @staticmethod
    def batch_load_poetry_for_exercises(db: Session, exercises: List[Exercise]) -> dict:
        """
        批量加载练习题的诗词信息（避免N+1）
        
        Args:
            db: 数据库会话
            exercises: 练习题列表
            
        Returns:
            诗词字典 {poetry_id: Poetry}
        """
        if not exercises:
            return {}
        
        poetry_ids = list(set(ex.poetry_id for ex in exercises))
        
        poetry_list = db.query(Poetry).filter(Poetry.id.in_(poetry_ids)).all()
        
        return {p.id: p for p in poetry_list}
    
    @staticmethod
    def get_user_achievement_progress(db: Session, user_id: UUID) -> dict:
        """
        获取用户成就进度（优化版）
        
        使用单个查询获取所有成就和用户解锁状态
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            成就进度字典
        """
        from models import Achievement, UserAchievement
        
        # 获取所有成就
        all_achievements = db.query(Achievement).all()
        
        # 获取用户已解锁的成就
        user_achievements = db.query(UserAchievement).filter(
            UserAchievement.user_id == user_id
        ).all()
        
        unlocked_ids = {ua.achievement_id for ua in user_achievements}
        
        # 构建结果
        result = {
            "total": len(all_achievements),
            "unlocked": len(unlocked_ids),
            "achievements": []
        }
        
        for achievement in all_achievements:
            result["achievements"].append({
                "id": achievement.id,
                "name": achievement.name,
                "description": achievement.description,
                "icon_url": achievement.icon_url,
                "points": achievement.points,
                "is_unlocked": achievement.id in unlocked_ids,
                "unlocked_at": next(
                    (ua.unlocked_at for ua in user_achievements if ua.achievement_id == achievement.id),
                    None
                )
            })
        
        return result


# 便捷函数
def get_optimized_poetry_list(db: Session, user_id: UUID, **kwargs):
    """获取优化的诗词列表"""
    optimizer = QueryOptimizer()
    return optimizer.get_poetry_list_with_counts(db, user_id, kwargs)


def get_optimized_class_students(db: Session, class_id: UUID):
    """获取优化的班级学生列表"""
    optimizer = QueryOptimizer()
    return optimizer.get_students_with_stats(db, class_id)


def get_optimized_quiz_records(db: Session, user_id: UUID, **kwargs):
    """获取优化的测验记录"""
    optimizer = QueryOptimizer()
    return optimizer.get_quiz_records_with_details(db, user_id, kwargs)


def get_optimized_wrong_questions(db: Session, user_id: UUID, **kwargs):
    """获取优化的错题列表"""
    optimizer = QueryOptimizer()
    return optimizer.get_wrong_questions_with_details(db, user_id, kwargs)
