"""
错题本路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from typing import Optional
from uuid import UUID
from datetime import datetime

from database import get_db
from auth import get_current_user
from models import User, WrongQuestion, Exercise, Poetry, QuestionType
from schemas import WrongQuestionResponse, WrongQuestionMasteredUpdate, MessageResponse, PaginatedResponse
from quiz_grader import QuizGrader
from ai_scheduler import AITaskScheduler
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/wrong-questions", tags=["Wrong Questions"])


@router.get("")
async def get_wrong_questions(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    poetry_id: Optional[UUID] = Query(None, description="按诗词筛选"),
    question_type: Optional[QuestionType] = Query(None, description="按题型筛选"),
    is_mastered: Optional[bool] = Query(None, description="按掌握状态筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询错题本
    
    - 支持分页
    - 支持按诗词、题型、掌握状态、时间范围筛选
    - 返回错题详情和AI解析
    """
    try:
        # 清除会话缓存，确保读取最新数据
        db.expire_all()
        
        # 调试：直接查询已掌握数量
        debug_mastered = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == current_user.id,
            WrongQuestion.is_mastered == True
        ).count()
        logger.info(f"DEBUG: Direct mastered count = {debug_mastered}")
        
        # 构建查询
        query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == current_user.id
        )
        
        # 按诗词筛选
        if poetry_id:
            query = query.filter(Exercise.poetry_id == poetry_id)
        
        # 按题型筛选
        if question_type:
            query = query.filter(Exercise.question_type == question_type)
        
        # 按掌握状态筛选
        if is_mastered is not None:
            query = query.filter(WrongQuestion.is_mastered == is_mastered)
        
        # 按时间范围筛选
        if start_date:
            query = query.filter(WrongQuestion.created_at >= start_date)
        if end_date:
            query = query.filter(WrongQuestion.created_at <= end_date)
        
        # 按最后错误时间倒序
        query = query.order_by(WrongQuestion.last_wrong_at.desc())
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        wrong_questions = query.offset(offset).limit(page_size).all()
        
        # 构建响应
        items = []
        for wq in wrong_questions:
            question = db.query(Exercise).options(
                joinedload(Exercise.poetry)
            ).filter(Exercise.id == wq.question_id).first()
            
            items.append({
                "id": wq.id,
                "question_id": wq.question_id,
                "question_text": question.question_text,
                "question_type": question.question_type.value,
                "poetry_id": question.poetry_id,
                "poetry_title": question.poetry.title if question.poetry else None,
                "poetry_author": question.poetry.author if question.poetry else None,
                "wrong_answer": wq.wrong_answer,
                "correct_answer": question.correct_answer,
                "ai_explanation": wq.ai_explanation,
                "wrong_count": wq.wrong_count,
                "is_mastered": wq.is_mastered,
                "created_at": wq.created_at,
                "last_wrong_at": wq.last_wrong_at
            })
        
        pages = (total + page_size - 1) // page_size
        
        # 计算已掌握数量
        # 注意：mastered_count 应该反映当前筛选条件下的已掌握数量
        if is_mastered is not None:
            # 如果用户筛选了掌握状态
            # - 筛选"已掌握"时：所有显示的题目都是已掌握的，所以 mastered_count = total
            # - 筛选"未掌握"时：所有显示的题目都是未掌握的，所以 mastered_count = 0
            mastered_count = total if is_mastered else 0
        else:
            # 如果没有筛选掌握状态，需要在当前筛选条件下计算已掌握的数量
            mastered_query = db.query(WrongQuestion).join(Exercise).filter(
                WrongQuestion.user_id == current_user.id,
                WrongQuestion.is_mastered == True
            )
            
            # 应用相同的筛选条件（诗词、题型、时间范围）
            if poetry_id:
                mastered_query = mastered_query.filter(Exercise.poetry_id == poetry_id)
            if question_type:
                mastered_query = mastered_query.filter(Exercise.question_type == question_type)
            if start_date:
                mastered_query = mastered_query.filter(WrongQuestion.created_at >= start_date)
            if end_date:
                mastered_query = mastered_query.filter(WrongQuestion.created_at <= end_date)
            
            mastered_count = mastered_query.count()
        
        logger.info(f"DEBUG: Calculated mastered_count = {mastered_count}, total = {total}")
        
        # 直接返回字典，包含所有需要的字段
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
            "mastered_count": mastered_count
        }
        
    except Exception as e:
        logger.error(f"Error getting wrong questions: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询错题本失败: {str(e)}"
        )


@router.get("/{wrong_question_id}", response_model=dict)
async def get_wrong_question_detail(
    wrong_question_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询错题详情
    
    - 返回完整的题目信息和AI解析
    """
    try:
        # 查询错题
        wrong_question = db.query(WrongQuestion).filter(
            WrongQuestion.id == wrong_question_id,
            WrongQuestion.user_id == current_user.id
        ).first()
        
        if not wrong_question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="错题不存在或无权访问"
            )
        
        # 查询题目详情
        question = db.query(Exercise).options(
            joinedload(Exercise.poetry)
        ).filter(Exercise.id == wrong_question.question_id).first()
        
        return {
            "id": wrong_question.id,
            "question": {
                "id": question.id,
                "question_text": question.question_text,
                "question_type": question.question_type.value,
                "options": question.options,
                "correct_answer": question.correct_answer,
                "explanation": question.explanation,
                "difficulty": question.difficulty,
                "poetry_id": question.poetry_id,
                "poetry_title": question.poetry.title if question.poetry else None,
                "poetry_content": question.poetry.content if question.poetry else None
            },
            "wrong_answer": wrong_question.wrong_answer,
            "ai_explanation": wrong_question.ai_explanation,
            "wrong_count": wrong_question.wrong_count,
            "is_mastered": wrong_question.is_mastered,
            "created_at": wrong_question.created_at,
            "last_wrong_at": wrong_question.last_wrong_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting wrong question detail: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询错题详情失败: {str(e)}"
        )


@router.put("/{wrong_question_id}/mastered", response_model=MessageResponse)
async def mark_as_mastered(
    wrong_question_id: UUID,
    update_data: WrongQuestionMasteredUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    标记错题为已掌握/未掌握
    
    - 更新掌握状态
    """
    logger.info(f"=== MARK MASTERED API CALLED === ID: {wrong_question_id}, is_mastered: {update_data.is_mastered}")
    try:
        # 查询错题
        wrong_question = db.query(WrongQuestion).filter(
            WrongQuestion.id == wrong_question_id,
            WrongQuestion.user_id == current_user.id
        ).first()
        
        if not wrong_question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="错题不存在或无权访问"
            )
        
        logger.info(f"Before update: is_mastered = {wrong_question.is_mastered}")
        
        # 更新掌握状态
        wrong_question.is_mastered = update_data.is_mastered
        db.flush()  # 先刷新到数据库
        
        logger.info(f"After flush: is_mastered = {wrong_question.is_mastered}")
        
        db.commit()  # 提交事务
        
        logger.info(f"After commit: is_mastered = {wrong_question.is_mastered}")
        
        # 验证更新
        db.expire_all()
        verify = db.query(WrongQuestion).filter(
            WrongQuestion.id == wrong_question_id
        ).first()
        logger.info(f"Verification query: is_mastered = {verify.is_mastered if verify else 'NOT FOUND'}")
        
        # 统计当前用户的掌握数量
        mastered_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == current_user.id,
            WrongQuestion.is_mastered == True
        ).count()
        logger.info(f"Total mastered count for user: {mastered_count}")
        
        logger.info(
            f"User {current_user.id} marked wrong question {wrong_question_id} "
            f"as {'mastered' if update_data.is_mastered else 'not mastered'}"
        )
        
        return MessageResponse(
            message=f"已标记为{'已掌握' if update_data.is_mastered else '未掌握'}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating wrong question: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新错题状态失败: {str(e)}"
        )


@router.post("/{wrong_question_id}/regenerate-explanation", response_model=dict)
async def regenerate_explanation(
    wrong_question_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    重新生成错题解析
    
    - 调用AI重新生成详细解析
    """
    try:
        # 查询错题
        wrong_question = db.query(WrongQuestion).filter(
            WrongQuestion.id == wrong_question_id,
            WrongQuestion.user_id == current_user.id
        ).first()
        
        if not wrong_question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="错题不存在或无权访问"
            )
        
        # 查询题目
        question = db.query(Exercise).filter(
            Exercise.id == wrong_question.question_id
        ).first()
        
        # 创建AI调度器和批改器
        ai_scheduler = AITaskScheduler(db)
        grader = QuizGrader(db, ai_scheduler)
        
        # 生成新的解析
        new_explanation = grader.generate_explanation_for_wrong_answer(
            user_id=current_user.id,
            question=question,
            wrong_answer=wrong_question.wrong_answer
        )
        
        # 更新解析
        wrong_question.ai_explanation = new_explanation
        db.commit()
        
        logger.info(f"Regenerated explanation for wrong question {wrong_question_id}")
        
        return {
            "message": "解析已重新生成",
            "explanation": new_explanation
        }
        
    except HTTPException:
        raise
    except ValueError as e:
        # AI配置错误
        logger.error(f"AI configuration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error regenerating explanation: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新生成解析失败: {str(e)}"
        )


@router.get("/debug/check-mastered", response_model=dict)
async def debug_check_mastered(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """调试：检查数据库中的 is_mastered 状态"""
    all_questions = db.query(WrongQuestion).filter(
        WrongQuestion.user_id == current_user.id
    ).all()
    
    return {
        "total": len(all_questions),
        "mastered": sum(1 for q in all_questions if q.is_mastered),
        "not_mastered": sum(1 for q in all_questions if not q.is_mastered),
        "sample_records": [
            {
                "id": str(q.id),
                "is_mastered": q.is_mastered,
                "wrong_count": q.wrong_count
            }
            for q in all_questions[:5]
        ]
    }


@router.get("/statistics/summary", response_model=dict)
async def get_wrong_questions_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取错题统计信息
    
    - 错题总数
    - 已掌握数量
    - 未掌握数量
    - 按题型分组统计
    - 按诗词分组统计
    """
    try:
        # 总错题数
        total_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == current_user.id
        ).count()
        
        # 已掌握数量
        mastered_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == current_user.id,
            WrongQuestion.is_mastered == True
        ).count()
        
        # 未掌握数量
        not_mastered_count = total_count - mastered_count
        
        # 掌握进度
        mastery_rate = (mastered_count / total_count * 100) if total_count > 0 else 0
        
        # 按题型统计
        type_stats = db.query(
            Exercise.question_type,
            func.count(WrongQuestion.id).label('count')
        ).join(
            WrongQuestion, Exercise.id == WrongQuestion.question_id
        ).filter(
            WrongQuestion.user_id == current_user.id
        ).group_by(
            Exercise.question_type
        ).all()
        
        by_type = {
            stat.question_type.value: stat.count
            for stat in type_stats
        }
        
        # 按诗词统计（前10）
        poetry_stats = db.query(
            Poetry.id,
            Poetry.title,
            func.count(WrongQuestion.id).label('count')
        ).join(
            Exercise, Poetry.id == Exercise.poetry_id
        ).join(
            WrongQuestion, Exercise.id == WrongQuestion.question_id
        ).filter(
            WrongQuestion.user_id == current_user.id
        ).group_by(
            Poetry.id, Poetry.title
        ).order_by(
            func.count(WrongQuestion.id).desc()
        ).limit(10).all()
        
        by_poetry = [
            {
                "poetry_id": str(stat.id),
                "poetry_title": stat.title,
                "count": stat.count
            }
            for stat in poetry_stats
        ]
        
        # 最近错题趋势（最近7天）
        from datetime import timedelta
        seven_days_ago = datetime.now() - timedelta(days=7)
        recent_count = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == current_user.id,
            WrongQuestion.last_wrong_at >= seven_days_ago
        ).count()
        
        return {
            "total_count": total_count,
            "mastered_count": mastered_count,
            "not_mastered_count": not_mastered_count,
            "mastery_rate": round(mastery_rate, 2),
            "recent_7days_count": recent_count,
            "by_type": by_type,
            "top_poetry": by_poetry
        }
        
    except Exception as e:
        logger.error(f"Error getting wrong questions statistics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取错题统计失败: {str(e)}"
        )


@router.delete("/{wrong_question_id}", response_model=MessageResponse)
async def delete_wrong_question(
    wrong_question_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除错题
    
    - 从错题本中移除
    """
    try:
        # 查询错题
        wrong_question = db.query(WrongQuestion).filter(
            WrongQuestion.id == wrong_question_id,
            WrongQuestion.user_id == current_user.id
        ).first()
        
        if not wrong_question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="错题不存在或无权删除"
            )
        
        db.delete(wrong_question)
        db.commit()
        
        logger.info(f"User {current_user.id} deleted wrong question {wrong_question_id}")
        
        return MessageResponse(message="错题已删除")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting wrong question: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除错题失败: {str(e)}"
        )


@router.post("/practice/generate", response_model=dict)
async def generate_practice_from_wrong_questions(
    poetry_id: Optional[UUID] = Query(None, description="按诗词筛选"),
    question_type: Optional[QuestionType] = Query(None, description="按题型筛选"),
    count: int = Query(10, ge=1, le=50, description="题目数量"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    从错题本生成专项练习
    
    - 选择未掌握的错题
    - 支持按诗词和题型筛选
    - 返回练习题列表
    """
    try:
        # 构建查询
        query = db.query(WrongQuestion).join(Exercise).filter(
            WrongQuestion.user_id == current_user.id,
            WrongQuestion.is_mastered == False
        )
        
        # 按诗词筛选
        if poetry_id:
            query = query.filter(Exercise.poetry_id == poetry_id)
        
        # 按题型筛选
        if question_type:
            query = query.filter(Exercise.question_type == question_type)
        
        # 按错误次数倒序（优先练习错误次数多的）
        query = query.order_by(WrongQuestion.wrong_count.desc())
        
        # 获取错题
        wrong_questions = query.limit(count).all()
        
        if not wrong_questions:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="没有符合条件的未掌握错题"
            )
        
        # 构建练习题列表
        practice_questions = []
        for wq in wrong_questions:
            question = db.query(Exercise).filter(
                Exercise.id == wq.question_id
            ).first()
            
            practice_questions.append({
                "question_id": question.id,
                "question_text": question.question_text,
                "question_type": question.question_type.value,
                "options": question.options,
                "difficulty": question.difficulty,
                "wrong_count": wq.wrong_count,
                "last_wrong_at": wq.last_wrong_at
            })
        
        logger.info(
            f"Generated practice with {len(practice_questions)} questions "
            f"from wrong book for user {current_user.id}"
        )
        
        return {
            "message": f"已生成{len(practice_questions)}道专项练习题",
            "count": len(practice_questions),
            "questions": practice_questions
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating practice: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成专项练习失败: {str(e)}"
        )
