"""
测验管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import Optional
from uuid import UUID
import random
from datetime import datetime
import json
import csv
import io

from database import get_db
from auth import get_current_user
from models import User, Quiz, QuizQuestion, Exercise, Poetry, QuizRecord, UserRole
from schemas import (
    QuizCreate, QuizResponse, ExerciseResponse,
    MessageResponse, PaginatedResponse, QuizSubmit, QuizResultResponse,
    QuizFromExercisesCreate, QuizImportCreate, QuizUpdate, QuizListItemResponse
)
from quiz_grader import QuizGrader
from ai_scheduler import AITaskScheduler
from encouragement_tasks import trigger_encouragement_generation, get_encouragement_from_cache
from quiz_import_service import QuizImportService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/quizzes", tags=["Quizzes"])


@router.get("/template")
async def download_import_template(
    current_user: User = Depends(get_current_user)
):
    """
    下载题目导入模板
    
    - 生成包含示例的Excel模板
    - 设置正确的响应头（Content-Type, Content-Disposition）
    - 返回Excel文件供下载
    """
    try:
        # 生成模板
        template_file = QuizImportService.generate_template()
        
        # 设置文件名
        filename = "quiz_import_template.xlsx"
        
        logger.info(f"User {current_user.id} downloaded quiz import template")
        
        # 返回文件流
        return StreamingResponse(
            template_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            }
        )
        
    except Exception as e:
        logger.error(f"Error generating template: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成模板失败: {str(e)}"
        )


@router.post("/from-exercises", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_quiz_from_exercises(
    quiz_data: QuizFromExercisesCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    从选定的练习题创建测验
    
    - 接受 title、description、poetry_id、exercise_ids、time_limit
    - 验证所有 exercise_ids 存在
    - 创建状态为 'draft' 的测验
    - 创建 quiz_questions 关联
    - 返回测验详情
    """
    try:
        # 验证诗词是否存在
        poetry = db.query(Poetry).filter(Poetry.id == quiz_data.poetry_id).first()
        if not poetry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="诗词不存在"
            )
        
        # 验证所有练习题是否存在且属于该诗词
        exercises = db.query(Exercise).filter(
            Exercise.id.in_(quiz_data.exercise_ids),
            Exercise.poetry_id == quiz_data.poetry_id
        ).all()
        
        if len(exercises) != len(quiz_data.exercise_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="部分练习题不存在或不属于该诗词"
            )
        
        # 创建测验（状态为 draft）
        quiz = Quiz(
            poetry_id=quiz_data.poetry_id,
            user_id=current_user.id,
            title=quiz_data.title,
            description=quiz_data.description,
            quiz_type='single',  # 从练习题创建默认为单首诗词测验
            status='draft',
            time_limit=quiz_data.time_limit
        )
        db.add(quiz)
        db.flush()
        
        # 创建测验-诗词关联
        from models import QuizPoetry
        quiz_poetry = QuizPoetry(
            quiz_id=quiz.id,
            poetry_id=quiz_data.poetry_id
        )
        db.add(quiz_poetry)
        
        # 创建测验题目关联（按照传入的顺序）
        for order, exercise_id in enumerate(quiz_data.exercise_ids, start=1):
            quiz_question = QuizQuestion(
                quiz_id=quiz.id,
                exercise_id=exercise_id,
                poetry_id=quiz_data.poetry_id,
                source_exercise_id=exercise_id,
                order=order
            )
            db.add(quiz_question)
        
        db.commit()
        db.refresh(quiz)
        
        # 加载题目详情和诗词列表
        quiz_with_details = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz.id).first()
        
        # 构建题目响应
        questions = [
            ExerciseResponse(
                id=qq.exercise.id,
                poetry_id=qq.exercise.poetry_id,
                question_type=qq.exercise.question_type,
                question_text=qq.exercise.question_text,
                options=qq.exercise.options,
                correct_answer=qq.exercise.correct_answer,
                explanation=qq.exercise.explanation,
                difficulty=qq.exercise.difficulty,
                created_at=qq.exercise.created_at
            )
            for qq in sorted(quiz_with_details.questions, key=lambda x: x.order)
        ]
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz_with_details.poetries
        ] if quiz_with_details.poetries else []
        
        logger.info(f"User {current_user.id} created quiz {quiz.id} from exercises with {len(questions)} questions")
        
        # 触发成就检查（异步）
        try:
            from achievement_service import trigger_achievement_check, AchievementService
            
            await trigger_achievement_check(
                db,
                current_user.id,
                AchievementService.EVENT_QUIZ_CREATED
            )
            
            logger.info(f"Achievement check triggered for quiz creation by user {current_user.id}")
        except Exception as e:
            # 成就检查失败不影响主流程
            logger.warning(f"Failed to trigger achievement check for quiz creation: {e}")
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating quiz from exercises: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建测验失败: {str(e)}"
        )


@router.post("/import")
async def import_questions_from_file(
    file: UploadFile = File(...),
    poetry_id: Optional[UUID] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    从文件导入题目（预览模式）
    
    - 接收文件上传（multipart/form-data）
    - 支持 .xlsx 和 .csv 格式
    - 解析并验证文件内容
    - 返回导入结果（成功数、失败数、错误列表、题目数据）
    - 不直接创建测验，仅返回解析结果供前端预览
    
    返回格式：
    {
        "success": 成功数量,
        "failed": 失败数量,
        "errors": [{"row": 行号, "field": 字段, "message": 错误信息}],
        "questions": [题目数据列表]
    }
    """
    try:
        # 验证文件格式
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件名不能为空"
            )
        
        if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls') or file.filename.endswith('.csv')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件格式，请上传.xlsx或.csv文件"
            )
        
        # 验证文件大小（最大10MB）
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="文件大小超过限制（最大10MB）"
            )
        
        # 如果提供了诗词ID，验证诗词是否存在
        if poetry_id:
            poetry = db.query(Poetry).filter(Poetry.id == poetry_id).first()
            if not poetry:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="诗词不存在"
                )
        
        # 使用导入服务解析文件
        result = QuizImportService.parse_file(content, file.filename)
        
        logger.info(
            f"User {current_user.id} imported questions from file: "
            f"success={result['success']}, failed={result['failed']}"
        )
        
        return {
            "success": result['success'],
            "failed": result['failed'],
            "errors": result['errors'],
            "questions": result['questions']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error importing questions from file: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"导入题目失败: {str(e)}"
        )


@router.post("", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_quiz(
    quiz_data: QuizCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建测验（增强版）
    
    - 支持 quiz_type 字段（single 或 comprehensive）
    - 支持 poetry_ids 数组，创建测验-诗词关联
    - 支持批量创建题目（包含 poetry_id 和 source_exercise_id）
    - 创建状态为 'draft' 的测验
    - 返回测验详情和题目列表
    """
    try:
        # 验证所有诗词是否存在
        poetries = db.query(Poetry).filter(Poetry.id.in_(quiz_data.poetry_ids)).all()
        if len(poetries) != len(quiz_data.poetry_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="部分诗词不存在"
            )
        
        # 创建测验
        quiz = Quiz(
            user_id=current_user.id,
            title=quiz_data.title,
            description=quiz_data.description,
            quiz_type=quiz_data.quiz_type,
            status='draft',
            time_limit=quiz_data.time_limit,
            total_score=quiz_data.total_score,
            pass_score=quiz_data.pass_score,
            poetry_id=quiz_data.poetry_ids[0] if quiz_data.quiz_type == 'single' else None,
            class_id=quiz_data.class_id,
            start_time=quiz_data.start_time,
            end_time=quiz_data.end_time
        )
        db.add(quiz)
        db.flush()
        
        # 创建测验-诗词关联
        from models import QuizPoetry
        for poetry_id in quiz_data.poetry_ids:
            quiz_poetry = QuizPoetry(
                quiz_id=quiz.id,
                poetry_id=poetry_id
            )
            db.add(quiz_poetry)
        
        # 如果提供了题目列表，创建题目关联
        if quiz_data.questions:
            for question_data in quiz_data.questions:
                # 验证练习题是否存在
                exercise = db.query(Exercise).filter(
                    Exercise.id == question_data.exercise_id
                ).first()
                
                if not exercise:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"练习题 {question_data.exercise_id} 不存在"
                    )
                
                quiz_question = QuizQuestion(
                    quiz_id=quiz.id,
                    exercise_id=question_data.exercise_id,
                    poetry_id=question_data.poetry_id if hasattr(question_data, 'poetry_id') else exercise.poetry_id,
                    source_exercise_id=question_data.source_exercise_id if hasattr(question_data, 'source_exercise_id') else None,
                    order=question_data.order if hasattr(question_data, 'order') else 0
                )
                db.add(quiz_question)
        
        db.commit()
        db.refresh(quiz)
        
        # 加载题目详情和诗词列表
        quiz_with_details = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz.id).first()
        
        # 构建题目响应
        questions = [
            ExerciseResponse(
                id=qq.exercise.id,
                poetry_id=qq.exercise.poetry_id,
                question_type=qq.exercise.question_type,
                question_text=qq.exercise.question_text,
                options=qq.exercise.options,
                correct_answer=qq.exercise.correct_answer,
                explanation=qq.exercise.explanation,
                difficulty=qq.exercise.difficulty,
                created_at=qq.exercise.created_at
            )
            for qq in sorted(quiz_with_details.questions, key=lambda x: x.order)
        ]
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz_with_details.poetries
        ]
        
        logger.info(
            f"User {current_user.id} created {quiz_data.quiz_type} quiz {quiz.id} "
            f"with {len(poetries_response)} poetries and {len(questions)} questions"
        )
        
        # 触发成就检查（异步）
        try:
            from achievement_service import trigger_achievement_check, AchievementService
            
            await trigger_achievement_check(
                db,
                current_user.id,
                AchievementService.EVENT_QUIZ_CREATED
            )
            
            logger.info(f"Achievement check triggered for quiz creation by user {current_user.id}")
        except Exception as e:
            # 成就检查失败不影响主流程
            logger.warning(f"Failed to trigger achievement check for quiz creation: {e}")
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建测验失败: {str(e)}"
        )


@router.get("/{quiz_id}", response_model=QuizResponse)
async def get_quiz_detail(
    quiz_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询测验详情（返回完整题目列表和关联诗词列表）
    
    - 返回测验基本信息（包含描述、状态、发布时间、测验类型）
    - 返回所有关联练习题的完整详情（包含内容、选项、答案）
    - 返回关联的诗词列表
    - 如果是创建者或已完成，显示答案；否则隐藏答案
    """
    try:
        # 查询测验（包含题目和诗词）
        quiz = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz_id).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在"
            )
        
        # 权限检查：创建者可以访问任何状态的测验，其他用户只能访问已发布的测验
        if quiz.user_id != current_user.id and quiz.status != 'published':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此测验"
            )
        
        # 检查是否已完成测验
        quiz_record = db.query(QuizRecord).filter(
            QuizRecord.quiz_id == quiz_id,
            QuizRecord.user_id == current_user.id
        ).first()
        
        # 构建题目列表（包含完整详情）
        questions = []
        for qq in sorted(quiz.questions, key=lambda x: x.order):
            exercise = qq.exercise
            # 只有创建者可以看到答案（用于编辑），学生答题时不显示答案
            show_answers = (quiz.user_id == current_user.id)
            
            questions.append(ExerciseResponse(
                id=exercise.id,
                poetry_id=exercise.poetry_id,
                question_type=exercise.question_type,
                question_text=exercise.question_text,
                options=exercise.options,
                correct_answer=exercise.correct_answer if show_answers else "",
                explanation=exercise.explanation if show_answers else None,
                difficulty=exercise.difficulty,
                created_at=exercise.created_at
            ))
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz.poetries
        ]
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting quiz detail: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询测验详情失败: {str(e)}"
        )


@router.patch("/{quiz_id}", response_model=QuizResponse)
async def update_quiz(
    quiz_id: UUID,
    quiz_update: QuizUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新测验（增强版）
    
    - 允许更新 title、description、time_limit、total_score、pass_score
    - 允许更新 quiz_type 和 poetry_ids
    - 允许更新练习题选择和顺序
    - 仅允许编辑草稿或未发布的测验
    """
    try:
        # 查询测验
        quiz = db.query(Quiz).filter(
            Quiz.id == quiz_id,
            Quiz.user_id == current_user.id
        ).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在或无权访问"
            )
        
        # 检查是否可以编辑（只能编辑草稿）
        if quiz.status != 'draft':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能编辑草稿状态的测验，请先取消发布"
            )
        
        # 更新基本信息
        if quiz_update.title is not None:
            quiz.title = quiz_update.title
        if quiz_update.description is not None:
            quiz.description = quiz_update.description
        if quiz_update.quiz_type is not None:
            quiz.quiz_type = quiz_update.quiz_type
        if quiz_update.time_limit is not None:
            quiz.time_limit = quiz_update.time_limit
        if quiz_update.total_score is not None:
            quiz.total_score = quiz_update.total_score
        if quiz_update.pass_score is not None:
            quiz.pass_score = quiz_update.pass_score
        
        # 更新诗词关联
        if quiz_update.poetry_ids is not None:
            # 验证所有诗词是否存在
            poetries = db.query(Poetry).filter(Poetry.id.in_(quiz_update.poetry_ids)).all()
            if len(poetries) != len(quiz_update.poetry_ids):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="部分诗词不存在"
                )
            
            # 删除旧的诗词关联
            from models import QuizPoetry
            db.query(QuizPoetry).filter(QuizPoetry.quiz_id == quiz_id).delete()
            
            # 创建新的诗词关联
            for poetry_id in quiz_update.poetry_ids:
                quiz_poetry = QuizPoetry(
                    quiz_id=quiz_id,
                    poetry_id=poetry_id
                )
                db.add(quiz_poetry)
            
            # 更新 poetry_id 字段（用于单首诗词测验）
            if quiz.quiz_type == 'single' and len(quiz_update.poetry_ids) > 0:
                quiz.poetry_id = quiz_update.poetry_ids[0]
        
        # 更新练习题列表
        if quiz_update.exercise_ids is not None:
            # 验证所有练习题是否存在
            exercises = db.query(Exercise).filter(
                Exercise.id.in_(quiz_update.exercise_ids)
            ).all()
            
            if len(exercises) != len(quiz_update.exercise_ids):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="部分练习题不存在"
                )
            
            # 删除旧的题目关联
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz_id).delete()
            
            # 创建新的题目关联
            for order, exercise_id in enumerate(quiz_update.exercise_ids, start=1):
                exercise = next((e for e in exercises if e.id == exercise_id), None)
                quiz_question = QuizQuestion(
                    quiz_id=quiz_id,
                    exercise_id=exercise_id,
                    poetry_id=exercise.poetry_id if exercise else None,
                    order=order
                )
                db.add(quiz_question)
        
        db.commit()
        db.refresh(quiz)
        
        # 加载题目详情和诗词列表
        quiz_with_details = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz.id).first()
        
        # 构建题目响应
        questions = [
            ExerciseResponse(
                id=qq.exercise.id,
                poetry_id=qq.exercise.poetry_id,
                question_type=qq.exercise.question_type,
                question_text=qq.exercise.question_text,
                options=qq.exercise.options,
                correct_answer=qq.exercise.correct_answer,
                explanation=qq.exercise.explanation,
                difficulty=qq.exercise.difficulty,
                created_at=qq.exercise.created_at
            )
            for qq in sorted(quiz_with_details.questions, key=lambda x: x.order)
        ]
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz_with_details.poetries
        ]
        
        logger.info(f"User {current_user.id} updated quiz {quiz_id}")
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新测验失败: {str(e)}"
        )


@router.get("", response_model=PaginatedResponse)
async def get_user_quizzes(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    poetry_id: Optional[UUID] = Query(None, description="按诗词筛选"),
    status_filter: Optional[str] = Query(None, description="按状态筛选：draft, published, archived"),
    search: Optional[str] = Query(None, description="按标题搜索"),
    view_mode: Optional[str] = Query("my", description="查看模式：my(我的测验), available(可用测验)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询测验列表
    
    - 支持分页
    - 支持按诗词筛选
    - 支持按状态筛选
    - 支持按标题搜索
    - view_mode='my': 查询用户创建的测验（老师端）
    - view_mode='available': 查询已发布的测验（学生端）
    - 返回测验基本信息（包含练习题数量、状态、发布时间）
    """
    try:
        # 构建查询
        if view_mode == "available":
            # 学生端：查看所有已发布的测验
            query = db.query(Quiz).filter(Quiz.status == 'published')
        else:
            # 老师端：查看自己创建的测验
            query = db.query(Quiz).filter(Quiz.user_id == current_user.id)
        
        # 按诗词筛选
        if poetry_id:
            query = query.filter(Quiz.poetry_id == poetry_id)
        
        # 按状态筛选
        if status_filter:
            query = query.filter(Quiz.status == status_filter)
        
        # 按标题搜索
        if search:
            query = query.filter(Quiz.title.ilike(f"%{search}%"))
        
        # 按创建时间倒序
        query = query.order_by(Quiz.created_at.desc())
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        quizzes = query.offset(offset).limit(page_size).all()
        
        # 构建响应
        items = []
        for quiz in quizzes:
            # 查询题目数量
            question_count = db.query(QuizQuestion).filter(
                QuizQuestion.quiz_id == quiz.id
            ).count()
            
            # 查询是否已完成
            quiz_record = db.query(QuizRecord).filter(
                QuizRecord.quiz_id == quiz.id,
                QuizRecord.user_id == current_user.id
            ).first()
            
            items.append({
                "id": quiz.id,
                "poetry_id": quiz.poetry_id,
                "title": quiz.title,
                "description": quiz.description,
                "status": quiz.status,
                "time_limit": quiz.time_limit,
                "question_count": question_count,
                "published_at": quiz.published_at,
                "is_completed": quiz_record is not None,
                "quiz_record_id": quiz_record.id if quiz_record else None,
                "score": quiz_record.score if quiz_record else None,
                "completed_at": quiz_record.completed_at if quiz_record else None,
                "created_at": quiz.created_at
            })
        
        pages = (total + page_size - 1) // page_size
        
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"Error getting user quizzes: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询测验列表失败: {str(e)}"
        )


@router.get("/history/records", response_model=PaginatedResponse)
async def get_quiz_history(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    poetry_id: Optional[UUID] = Query(None, description="按诗词筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询测验历史记录
    
    - 学生：返回已完成的测验记录
    - 老师：返回创建的测验列表
    - 支持分页和筛选
    """
    try:
        if current_user.role == UserRole.STUDENT:
            # 学生：查询自己完成的测验记录
            query = db.query(QuizRecord).join(Quiz).filter(
                QuizRecord.user_id == current_user.id
            )
            
            # 按诗词筛选
            if poetry_id:
                query = query.filter(Quiz.poetry_id == poetry_id)
            
            # 按时间筛选
            if start_date:
                query = query.filter(QuizRecord.completed_at >= start_date)
            if end_date:
                query = query.filter(QuizRecord.completed_at <= end_date)
            
            # 按完成时间倒序
            query = query.order_by(QuizRecord.completed_at.desc())
            
            # 计算总数
            total = query.count()
            
            # 分页
            offset = (page - 1) * page_size
            records = query.offset(offset).limit(page_size).all()
            
            # 构建响应
            items = []
            for record in records:
                quiz = db.query(Quiz).options(
                    joinedload(Quiz.poetry)
                ).filter(Quiz.id == record.quiz_id).first()
                
                items.append({
                    "id": record.id,
                    "quiz_id": record.quiz_id,
                    "quiz_title": quiz.title if quiz else "未知测验",
                    "poetry_id": quiz.poetry_id if quiz else None,
                    "poetry_title": quiz.poetry.title if quiz and quiz.poetry else None,
                    "score": record.score,
                    "total_questions": record.total_questions,
                    "correct_count": record.correct_count,
                    "started_at": record.started_at,
                    "completed_at": record.completed_at
                })
        else:
            # 老师：查询自己创建的测验
            query = db.query(Quiz).filter(Quiz.user_id == current_user.id)
            
            # 按诗词筛选
            if poetry_id:
                query = query.filter(Quiz.poetry_id == poetry_id)
            
            # 按时间筛选
            if start_date:
                query = query.filter(Quiz.created_at >= start_date)
            if end_date:
                query = query.filter(Quiz.created_at <= end_date)
            
            # 按创建时间倒序
            query = query.order_by(Quiz.created_at.desc())
            
            # 计算总数
            total = query.count()
            
            # 分页
            offset = (page - 1) * page_size
            quizzes = query.offset(offset).limit(page_size).all()
            
            # 构建响应
            items = []
            for quiz in quizzes:
                # 统计该测验的完成情况
                records_count = db.query(QuizRecord).filter(
                    QuizRecord.quiz_id == quiz.id
                ).count()
                
                avg_score = db.query(func.avg(QuizRecord.score)).filter(
                    QuizRecord.quiz_id == quiz.id
                ).scalar() or 0.0
                
                # 计算题目数量
                total_questions = db.query(QuizQuestion).filter(
                    QuizQuestion.quiz_id == quiz.id
                ).count()
                
                # 判断是否已发布
                is_published = quiz.status == 'published'
                
                items.append({
                    "id": quiz.id,
                    "quiz_id": quiz.id,
                    "quiz_title": quiz.title,
                    "poetry_id": quiz.poetry_id,
                    "poetry_title": quiz.poetry.title if quiz.poetry else None,
                    "score": round(avg_score, 1),  # 平均分
                    "total_questions": total_questions,
                    "correct_count": records_count,  # 完成人数
                    "started_at": quiz.created_at,
                    "completed_at": quiz.created_at,
                    "is_published": is_published,
                    "records_count": records_count
                })
        
        pages = (total + page_size - 1) // page_size
        
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages
        )
        
    except Exception as e:
        logger.error(f"Error getting quiz history: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询测验历史失败: {str(e)}"
        )


@router.get("/history/stats")
async def get_quiz_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取测验统计数据
    
    学生：返回自己的测验统计
    老师：返回创建的测验的统计
    """
    try:
        if current_user.role == UserRole.STUDENT:
            # 学生：查询自己完成的测验记录
            records = db.query(QuizRecord).filter(
                QuizRecord.user_id == current_user.id
            ).all()
            
            if not records:
                return {
                    "total_quizzes": 0,
                    "average_score": 0,
                    "highest_score": 0,
                    "lowest_score": 0,
                    "total_questions": 0,
                    "correct_count": 0,
                    "average_accuracy": 0
                }
            
            # 计算统计数据
            total_quizzes = len(records)
            scores = [r.score for r in records]
            average_score = sum(scores) / len(scores)
            highest_score = max(scores)
            lowest_score = min(scores)
            
            total_questions = sum(r.total_questions for r in records)
            correct_count = sum(r.correct_count for r in records)
            accuracy_rate = (correct_count / total_questions * 100) if total_questions > 0 else 0
            
            return {
                "total_quizzes": total_quizzes,
                "average_score": round(average_score, 2),
                "highest_score": highest_score,
                "lowest_score": lowest_score,
                "total_questions": total_questions,
                "correct_count": correct_count,
                "average_accuracy": round(accuracy_rate, 2)
            }
        else:
            # 老师：查询创建的测验统计
            quizzes = db.query(Quiz).filter(Quiz.user_id == current_user.id).all()
            
            if not quizzes:
                return {
                    "total_quizzes": 0,
                    "average_score": 0,
                    "highest_score": 0,
                    "lowest_score": 0,
                    "total_questions": 0,
                    "correct_count": 0,
                    "average_accuracy": 0
                }
            
            # 统计所有测验的完成情况
            quiz_ids = [q.id for q in quizzes]
            all_records = db.query(QuizRecord).filter(
                QuizRecord.quiz_id.in_(quiz_ids)
            ).all()
            
            total_quizzes = len(quizzes)
            
            if all_records:
                scores = [r.score for r in all_records]
                average_score = sum(scores) / len(scores)
                highest_score = max(scores)
                lowest_score = min(scores)
                
                total_questions = sum(r.total_questions for r in all_records)
                correct_count = sum(r.correct_count for r in all_records)
                accuracy_rate = (correct_count / total_questions * 100) if total_questions > 0 else 0
            else:
                average_score = 0
                highest_score = 0
                lowest_score = 0
                total_questions = 0
                correct_count = 0
                accuracy_rate = 0
            
            return {
                "total_quizzes": total_quizzes,
                "average_score": round(average_score, 2),
                "highest_score": highest_score,
                "lowest_score": lowest_score,
                "total_questions": total_questions,
                "correct_count": correct_count,
                "average_accuracy": round(accuracy_rate, 2)
            }
        
    except Exception as e:
        logger.error(f"Error getting quiz stats: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取测验统计失败: {str(e)}"
        )


@router.post("/{quiz_id}/submit", response_model=QuizResultResponse)
async def submit_quiz(
    quiz_id: UUID,
    quiz_submit: QuizSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    提交测验答案并批改
    
    - 记录答案和提交时间
    - 自动批改客观题
    - AI批改主观题
    - 计算成绩并保存
    - 错题自动加入错题本
    """
    try:
        # 验证测验是否存在
        quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在"
            )
        
        # 权限检查：只能提交已发布的测验（创建者除外）
        if quiz.user_id != current_user.id and quiz.status != 'published':
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="该测验未发布，无法提交"
            )
        
        # 检查是否已提交过
        existing_record = db.query(QuizRecord).filter(
            QuizRecord.quiz_id == quiz_id,
            QuizRecord.user_id == current_user.id
        ).first()
        
        if existing_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该测验已提交，不能重复提交"
            )
        
        # 创建AI调度器和批改器
        ai_scheduler = AITaskScheduler(db)
        grader = QuizGrader(db, ai_scheduler)
        
        # 批改测验（传递测验创建者ID用于API密钥回退）
        grading_result = grader.grade_quiz(
            user_id=current_user.id,
            answers=[
                {"question_id": ans.question_id, "answer": ans.answer}
                for ans in quiz_submit.answers
            ],
            quiz_creator_id=quiz.user_id
        )
        
        # 创建测验记录
        quiz_record = QuizRecord(
            quiz_id=quiz_id,
            user_id=current_user.id,
            score=grading_result["score"],
            total_questions=grading_result["total_questions"],
            correct_count=grading_result["correct_count"],
            completed_at=datetime.now()
        )
        db.add(quiz_record)
        db.flush()
        
        # 保存每道题的答案记录
        from models import QuizAnswer
        for result in grading_result["results"]:
            # 找到对应的学生答案
            student_answer = next(
                (ans.answer for ans in quiz_submit.answers if ans.question_id == result["question_id"]),
                ""
            )
            
            quiz_answer = QuizAnswer(
                quiz_record_id=quiz_record.id,
                question_id=result["question_id"],
                answer=student_answer,
                is_correct=result["is_correct"],
                explanation=result["explanation"]
            )
            db.add(quiz_answer)
        
        db.commit()
        db.refresh(quiz_record)
        
        logger.info(
            f"User {current_user.id} submitted quiz {quiz_id}, "
            f"score={quiz_record.score}, correct={quiz_record.correct_count}/{quiz_record.total_questions}"
        )
        
        # 触发成就检查（异步）
        try:
            from achievement_service import trigger_achievement_check, AchievementService
            
            # 检查测验完成相关成就
            await trigger_achievement_check(
                db, 
                current_user.id, 
                AchievementService.EVENT_QUIZ_COMPLETED,
                {"score": quiz_record.score}
            )
            
            # 检查高分成就
            if quiz_record.score >= 90:
                await trigger_achievement_check(
                    db,
                    current_user.id,
                    AchievementService.EVENT_HIGH_SCORE,
                    {"score": quiz_record.score}
                )
            
            # 检查满分成就
            if quiz_record.score >= 100:
                await trigger_achievement_check(
                    db,
                    current_user.id,
                    AchievementService.EVENT_PERFECT_SCORE,
                    {"score": quiz_record.score}
                )
            
            logger.info(f"Achievement check triggered for user {current_user.id}")
        except Exception as e:
            # 成就检查失败不影响主流程
            logger.warning(f"Failed to trigger achievement check: {e}")
        
        # 触发AI鼓励师任务（异步）
        try:
            task_id = trigger_encouragement_generation(
                quiz_record_id=quiz_record.id,
                user_id=current_user.id
            )
            logger.info(f"Triggered encouragement task {task_id} for quiz record {quiz_record.id}")
        except Exception as e:
            # 鼓励生成失败不影响主流程
            logger.warning(f"Failed to trigger encouragement generation: {e}")
        
        return QuizResultResponse(
            quiz_record_id=quiz_record.id,
            score=quiz_record.score,
            total_questions=quiz_record.total_questions,
            correct_count=quiz_record.correct_count,
            completed_at=quiz_record.completed_at,
            results=grading_result["results"]
        )
        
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
        logger.error(f"Error submitting quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"提交测验失败: {str(e)}"
        )


@router.get("/results/{quiz_record_id}", response_model=QuizResultResponse)
async def get_quiz_result(
    quiz_record_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询测验结果
    
    - 返回批改结果和详细解析
    """
    try:
        # 查询测验记录
        quiz_record = db.query(QuizRecord).filter(
            QuizRecord.id == quiz_record_id,
            QuizRecord.user_id == current_user.id
        ).first()
        
        if not quiz_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验记录不存在"
            )
        
        # 查询答案详情
        from models import QuizAnswer
        answers = db.query(QuizAnswer).filter(
            QuizAnswer.quiz_record_id == quiz_record.id
        ).all()
        
        # 批量查询所有相关的Exercise（避免N+1查询）
        question_ids = [ans.question_id for ans in answers]
        exercises_dict = {}
        if question_ids:
            exercises = db.query(Exercise).options(
                joinedload(Exercise.poetry)
            ).filter(Exercise.id.in_(question_ids)).all()
            exercises_dict = {ex.id: ex for ex in exercises}
        
        results = []
        for ans in answers:
            exercise = exercises_dict.get(ans.question_id)
            if exercise:
                results.append({
                    "question_id": ans.question_id,
                    "question_text": exercise.question_text,
                    "question_type": exercise.question_type.value,
                    "options": exercise.options,
                    "student_answer": ans.answer,  # 字段名是 answer，不是 student_answer
                    "is_correct": ans.is_correct,
                    "correct_answer": exercise.correct_answer,
                    "explanation": ans.explanation or exercise.explanation,
                    "ai_graded": ans.explanation is not None
                })
            else:
                logger.warning(f"Exercise {ans.question_id} not found for answer")
                results.append({
                    "question_id": ans.question_id,
                    "question_text": "题目已被删除",
                    "question_type": "unknown",
                    "options": None,
                    "student_answer": ans.answer,  # 字段名是 answer，不是 student_answer
                    "is_correct": ans.is_correct,
                    "correct_answer": "N/A",
                    "explanation": ans.explanation,
                    "ai_graded": ans.explanation is not None
                })
        
        # 获取鼓励内容
        encouragement_data = None
        try:
            encouragement = get_encouragement_from_cache(str(quiz_record.id))
            if encouragement:
                encouragement_data = {
                    "content": encouragement.get("encouragement_text", ""),
                    "image_url": encouragement.get("image_url", ""),
                    "audio_url": encouragement.get("audio_url", ""),
                    "generated_at": encouragement.get("generated_at")
                }
        except Exception as e:
            logger.warning(f"Failed to get encouragement: {e}")
        
        # 构建响应
        response_data = QuizResultResponse(
            quiz_record_id=quiz_record.id,
            score=quiz_record.score,
            total_questions=quiz_record.total_questions,
            correct_count=quiz_record.correct_count,
            completed_at=quiz_record.completed_at,
            results=results
        )
        
        # 添加鼓励数据
        response_dict = response_data.model_dump()  # Pydantic v2 使用 model_dump() 而不是 dict()
        response_dict['encouragement'] = encouragement_data
        
        return response_dict
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting quiz result: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询测验结果失败: {str(e)}"
        )


@router.get("/results/{quiz_record_id}/encouragement", response_model=dict)
async def get_quiz_encouragement(
    quiz_record_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取测验鼓励内容
    
    - 返回AI生成的鼓励语和配图
    - 如果尚未生成，返回生成状态
    """
    try:
        # 查询测验记录
        quiz_record = db.query(QuizRecord).filter(
            QuizRecord.id == quiz_record_id,
            QuizRecord.user_id == current_user.id
        ).first()
        
        if not quiz_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验记录不存在"
            )
        
        # 从缓存获取鼓励内容
        encouragement = get_encouragement_from_cache(str(quiz_record.id))
        
        if encouragement:
            return {
                "status": "completed",
                "content": encouragement.get("encouragement_text", ""),
                "image_url": encouragement.get("image_url", ""),
                "audio_url": encouragement.get("audio_url", ""),
                "generated_at": encouragement.get("generated_at")
            }
        else:
            return {
                "status": "generating",
                "message": "鼓励内容正在生成中，请稍后查询"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting encouragement: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取鼓励内容失败: {str(e)}"
        )


@router.post("/{quiz_id}/publish", response_model=QuizResponse)
async def publish_quiz(
    quiz_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    发布测验
    
    - 将状态从 'draft' 更改为 'published'
    - 设置 published_at 时间戳
    - 防止在不取消发布的情况下进一步编辑
    """
    try:
        # 查询测验
        quiz = db.query(Quiz).filter(
            Quiz.id == quiz_id,
            Quiz.user_id == current_user.id
        ).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在或无权访问"
            )
        
        # 检查当前状态
        if quiz.status == 'published':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="测验已经是发布状态"
            )
        
        # 检查是否有题目
        question_count = db.query(QuizQuestion).filter(
            QuizQuestion.quiz_id == quiz_id
        ).count()
        
        if question_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="测验至少需要包含一道题目才能发布"
            )
        
        # 更新状态
        quiz.status = 'published'
        quiz.published_at = datetime.now()
        
        db.commit()
        db.refresh(quiz)
        
        # 加载题目详情和诗词列表
        quiz_with_details = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz.id).first()
        
        # 构建题目响应
        questions = [
            ExerciseResponse(
                id=qq.exercise.id,
                poetry_id=qq.exercise.poetry_id,
                question_type=qq.exercise.question_type,
                question_text=qq.exercise.question_text,
                options=qq.exercise.options,
                correct_answer=qq.exercise.correct_answer,
                explanation=qq.exercise.explanation,
                difficulty=qq.exercise.difficulty,
                created_at=qq.exercise.created_at
            )
            for qq in sorted(quiz_with_details.questions, key=lambda x: x.order)
        ]
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz_with_details.poetries
        ]
        
        logger.info(f"User {current_user.id} published quiz {quiz_id}")
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error publishing quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发布测验失败: {str(e)}"
        )


@router.post("/{quiz_id}/unpublish", response_model=QuizResponse)
async def unpublish_quiz(
    quiz_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    取消发布测验
    
    - 将状态从 'published' 更改为 'draft'
    - 清除 published_at 时间戳
    - 再次允许编辑
    """
    try:
        # 查询测验
        quiz = db.query(Quiz).filter(
            Quiz.id == quiz_id,
            Quiz.user_id == current_user.id
        ).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在或无权访问"
            )
        
        # 检查当前状态
        if quiz.status != 'published':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能取消发布已发布的测验"
            )
        
        # 更新状态
        quiz.status = 'draft'
        quiz.published_at = None
        
        db.commit()
        db.refresh(quiz)
        
        # 加载题目详情和诗词列表
        quiz_with_details = db.query(Quiz).options(
            joinedload(Quiz.questions).joinedload(QuizQuestion.exercise),
            joinedload(Quiz.poetries)
        ).filter(Quiz.id == quiz.id).first()
        
        # 构建题目响应
        questions = [
            ExerciseResponse(
                id=qq.exercise.id,
                poetry_id=qq.exercise.poetry_id,
                question_type=qq.exercise.question_type,
                question_text=qq.exercise.question_text,
                options=qq.exercise.options,
                correct_answer=qq.exercise.correct_answer,
                explanation=qq.exercise.explanation,
                difficulty=qq.exercise.difficulty,
                created_at=qq.exercise.created_at
            )
            for qq in sorted(quiz_with_details.questions, key=lambda x: x.order)
        ]
        
        # 构建诗词响应
        from schemas import PoetrySimpleResponse
        poetries_response = [
            PoetrySimpleResponse(
                id=p.id,
                title=p.title,
                author=p.author,
                dynasty=p.dynasty
            )
            for p in quiz_with_details.poetries
        ]
        
        logger.info(f"User {current_user.id} unpublished quiz {quiz_id}")
        
        return QuizResponse(
            id=quiz.id,
            poetry_id=quiz.poetry_id,
            title=quiz.title,
            description=quiz.description,
            quiz_type=quiz.quiz_type,
            status=quiz.status,
            time_limit=quiz.time_limit,
            total_score=quiz.total_score,
            pass_score=quiz.pass_score,
            published_at=quiz.published_at,
            questions=questions,
            poetries=poetries_response,
            created_at=quiz.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error unpublishing quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取消发布测验失败: {str(e)}"
        )


@router.delete("/{quiz_id}", response_model=MessageResponse)
async def delete_quiz(
    quiz_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除测验
    
    - 只能删除自己创建的测验
    - 仅允许删除草稿测验
    - 在错误消息中显示确认要求
    - 级联删除关联的 quiz_questions
    """
    try:
        # 查询测验
        quiz = db.query(Quiz).filter(
            Quiz.id == quiz_id,
            Quiz.user_id == current_user.id
        ).first()
        
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="测验不存在或无权删除"
            )
        
        # 检查是否可以删除（只能删除草稿）
        if quiz.status != 'draft':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能删除草稿状态的测验。如需删除已发布的测验，请先取消发布。确认删除后，所有关联的题目和记录将被永久删除。"
            )
        
        # 删除测验（级联删除 quiz_questions）
        db.delete(quiz)
        db.commit()
        
        logger.info(f"User {current_user.id} deleted quiz {quiz_id}")
        
        return MessageResponse(message="测验删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting quiz: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除测验失败: {str(e)}"
        )
