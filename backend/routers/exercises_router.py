"""
练习题管理API路由
提供练习题的生成、查询、删除等功能
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from uuid import UUID
import logging

from database import get_db
from models import User, Exercise, Poetry, AITask, TaskStatus, QuestionType
from auth import get_current_user
from rbac_utils import require_role
from schemas import MessageResponse, ExerciseResponse, ExerciseSaveRequest
from exercise_tasks import generate_exercises
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/exercises", tags=["exercises"])


# ============ 请求/响应模式 ============

class QuestionTypeConfig(BaseModel):
    """题目类型配置"""
    type: str = Field(..., description="题目类型")
    count: int = Field(..., ge=1, le=10, description="该类型的题目数量")


class ExerciseGenerateRequest(BaseModel):
    """生成练习题请求"""
    poetry_id: UUID = Field(..., description="诗词ID")
    question_types: List[QuestionTypeConfig] = Field(..., description="题目类型配置列表")
    difficulty: Optional[str] = Field(None, description="难度等级")
    
    class Config:
        json_schema_extra = {
            "example": {
                "poetry_id": "123e4567-e89b-12d3-a456-426614174000",
                "question_types": [
                    {"type": "choice", "count": 5},
                    {"type": "fill_blank", "count": 3}
                ],
                "difficulty": "medium"
            }
        }


class BatchGenerateRequest(BaseModel):
    """批量生成练习题请求"""
    poetry_ids: List[UUID] = Field(..., min_items=1, description="诗词ID列表")
    question_config: dict = Field(..., description="题目生成配置")
    
    class Config:
        json_schema_extra = {
            "example": {
                "poetry_ids": [
                    "123e4567-e89b-12d3-a456-426614174000",
                    "223e4567-e89b-12d3-a456-426614174001"
                ],
                "question_config": {
                    "choice_count": 5,
                    "fill_blank_count": 3,
                    "short_answer_count": 2,
                    "difficulty": "medium",
                    "custom_requirements": "重点考查诗词理解和意境分析"
                }
            }
        }


class TaskTriggerResponse(BaseModel):
    """任务触发响应"""
    message: str
    task_id: str
    ai_task_id: str
    poetry_id: UUID


class QuestionTypesResponse(BaseModel):
    """题目类型列表响应"""
    types: List[dict]


class ExerciseDetailResponse(BaseModel):
    """练习题详情响应（包含诗词信息）"""
    id: UUID
    poetry_id: UUID
    poetry_title: str
    poetry_author: str = Field(default="未知", description="诗词作者")
    question_type: str
    question_type_display: str
    question_text: str
    options: Optional[dict]
    correct_answer: str
    explanation: Optional[str]
    difficulty: int
    user_id: UUID
    created_at: str
    
    class Config:
        from_attributes = True


# ============ API端点 ============

@router.get("/types", response_model=QuestionTypesResponse)
async def get_question_types():
    """
    获取所有支持的题目类型
    
    Returns:
        题目类型列表及其显示名称
    """
    types = [
        {"value": QuestionType.CHOICE.value, "label": "选择题"},
        {"value": QuestionType.FILL_BLANK.value, "label": "填空题"},
        {"value": QuestionType.SHORT_ANSWER.value, "label": "简答题"}
    ]
    
    return QuestionTypesResponse(types=types)


@router.post("/save", response_model=ExerciseResponse, status_code=status.HTTP_201_CREATED)
@require_role("teacher")
async def save_exercise(
    request: ExerciseSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    保存单个练习题
    
    直接保存一道练习题到数据库（不使用AI生成）。
    用于保存AI生成后的题目或手动创建的题目。
    
    Args:
        request: 题目数据
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        保存后的题目信息
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
        HTTPException 400: 数据验证失败
    """
    # 验证诗词存在且用户有权访问
    poetry = db.query(Poetry).filter(
        Poetry.id == request.poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 创建练习题
    # 将question_type字符串转换为枚举（使用小写值）
    question_type_value = request.question_type.lower()
    exercise = Exercise(
        poetry_id=request.poetry_id,
        user_id=current_user.id,
        question_type=QuestionType(question_type_value),
        question_text=request.question_text,
        options=request.options,
        correct_answer=request.correct_answer,
        explanation=request.explanation or '',
        difficulty=request.difficulty
    )
    
    db.add(exercise)
    db.commit()
    db.refresh(exercise)
    
    logger.info(f"Exercise saved: {exercise.id} by user {current_user.id}")
    
    return ExerciseResponse.from_orm(exercise)


@router.post("", response_model=TaskTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
@require_role("teacher")
async def create_exercises(
    request: ExerciseGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成练习题（异步任务）
    
    触发Celery异步任务生成指定类型和数量的练习题。
    任务完成后会通过WebSocket推送通知。
    
    Args:
        request: 生成请求，包含诗词ID、题目类型列表和数量
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        任务触发响应，包含任务ID
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
        HTTPException 400: 题目类型无效或列表为空
    """
    # 验证题目类型列表
    if not request.question_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="题目类型列表不能为空"
        )
    
    valid_types = [qt.value for qt in QuestionType]
    invalid_types = [qt_config.type for qt_config in request.question_types if qt_config.type not in valid_types]
    
    if invalid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的题目类型: {', '.join(invalid_types)}。支持的类型: {', '.join(valid_types)}"
        )
    
    # 验证诗词存在（允许访问自己的诗词或公共诗词）
    poetry = db.query(Poetry).filter(
        Poetry.id == request.poetry_id,
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 创建AI任务记录
    ai_task = AITask(
        task_type="exercise_generation",
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_data={
            "poetry_id": str(request.poetry_id),
            "question_types": [{"type": qt.type, "count": qt.count} for qt in request.question_types],
            "difficulty": request.difficulty,
            "poetry_title": poetry.title
        }
    )
    db.add(ai_task)
    db.commit()
    db.refresh(ai_task)
    
    # 触发Celery异步任务
    task = generate_exercises.delay(
        user_id=str(current_user.id),
        poetry_id=str(request.poetry_id),
        question_types=[{"type": qt.type, "count": qt.count} for qt in request.question_types],
        difficulty=request.difficulty,
        ai_task_id=str(ai_task.id)
    )
    
    # 更新AI任务记录的Celery任务ID
    ai_task.celery_task_id = task.id
    db.commit()
    
    logger.info(
        f"Exercise generation task triggered: "
        f"task_id={task.id}, ai_task_id={ai_task.id}, "
        f"poetry_id={request.poetry_id}, types={request.question_types}"
    )
    
    return TaskTriggerResponse(
        message=f"练习题生成任务已启动，将生成{len(request.question_types)}种类型的题目...",
        task_id=task.id,
        ai_task_id=str(ai_task.id),
        poetry_id=request.poetry_id,
        question_types=[{"type": qt.type, "count": qt.count} for qt in request.question_types],
        difficulty=request.difficulty
    )


@router.post("/generate-batch", response_model=TaskTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
@require_role("teacher")
async def generate_batch_exercises(
    request: BatchGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量生成练习题（异步任务）
    
    为多首诗词批量生成练习题。支持为每首诗词生成指定数量和类型的题目。
    任务完成后会通过WebSocket推送进度和结果通知。
    
    Args:
        request: 批量生成请求，包含多个诗词ID和生成配置
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        任务触发响应，包含任务ID
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
        HTTPException 400: 配置参数无效
    """
    # 验证诗词ID列表
    if not request.poetry_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="诗词ID列表不能为空"
        )
    
    # 验证配置参数
    config = request.question_config
    choice_count = config.get('choice_count', 0)
    fill_blank_count = config.get('fill_blank_count', 0)
    short_answer_count = config.get('short_answer_count', 0)
    difficulty = config.get('difficulty', 'medium')
    custom_requirements = config.get('custom_requirements', '')
    
    # 至少要生成一种类型的题目
    if choice_count + fill_blank_count + short_answer_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="至少需要生成一种类型的题目"
        )
    
    # 验证所有诗词存在且用户有权访问
    poetries = db.query(Poetry).filter(
        Poetry.id.in_(request.poetry_ids),
        or_(
            Poetry.user_id == current_user.id,
            Poetry.is_public == True
        )
    ).all()
    
    if len(poetries) != len(request.poetry_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="部分诗词不存在或您无权访问"
        )
    
    # 构建题目类型配置列表
    question_types = []
    if choice_count > 0:
        question_types.append({"type": QuestionType.CHOICE.value, "count": choice_count})
    if fill_blank_count > 0:
        question_types.append({"type": QuestionType.FILL_BLANK.value, "count": fill_blank_count})
    if short_answer_count > 0:
        question_types.append({"type": QuestionType.SHORT_ANSWER.value, "count": short_answer_count})
    
    # 创建AI任务记录
    ai_task = AITask(
        task_type="batch_exercise_generation",
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_data={
            "poetry_ids": [str(pid) for pid in request.poetry_ids],
            "poetry_count": len(request.poetry_ids),
            "poetry_titles": [p.title for p in poetries],
            "question_config": config,
            "question_types": question_types,
            "total_questions_per_poetry": choice_count + fill_blank_count + short_answer_count
        }
    )
    db.add(ai_task)
    db.commit()
    db.refresh(ai_task)
    
    # 触发批量生成任务
    from exercise_tasks import generate_batch_exercises
    
    task = generate_batch_exercises.delay(
        user_id=str(current_user.id),
        poetry_ids=[str(pid) for pid in request.poetry_ids],
        question_config=config,
        ai_task_id=str(ai_task.id)
    )
    
    # 更新AI任务记录
    ai_task.celery_task_id = task.id
    db.commit()
    
    logger.info(
        f"Batch exercise generation task triggered: "
        f"task_id={task.id}, ai_task_id={ai_task.id}, "
        f"poetry_count={len(request.poetry_ids)}, config={config}"
    )
    
    return TaskTriggerResponse(
        message=f"批量生成任务已启动，将为{len(request.poetry_ids)}首诗词生成练习题...",
        task_id=task.id,
        ai_task_id=str(ai_task.id),
        poetry_id=request.poetry_ids[0]  # 返回第一个诗词ID作为参考
    )


class ExercisesListResponse(BaseModel):
    """练习题列表响应（带分页）"""
    items: List[ExerciseDetailResponse]
    total: int
    page: int
    page_size: int
    
    class Config:
        from_attributes = True


@router.get("", response_model=ExercisesListResponse)
async def get_exercises(
    poetry_ids: Optional[str] = Query(None, description="按多个诗词ID筛选，用逗号分隔"),
    question_type: Optional[str] = Query(None, description="按题目类型筛选：choice, fill_blank, short_answer"),
    difficulty: Optional[int] = Query(None, ge=1, le=5, description="按难度筛选（1-5）"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询练习题列表（优化版）
    
    支持按多个诗词ID、题目类型和难度筛选，返回当前用户创建的练习题。
    返回数据包含诗词信息（poetry_title, poetry_author）和分页信息。
    
    优化点：
    1. 使用 joinedload 预加载关联的诗词数据，减少N+1查询问题
    2. 优化分页查询，先获取总数再获取数据
    3. 使用字典缓存诗词信息，避免重复查询
    
    Args:
        poetry_ids: 诗词ID列表，用逗号分隔（可选）
        question_type: 题目类型（可选）：choice, fill_blank, short_answer
        difficulty: 难度等级（可选）：1-5
        page: 页码（默认1）
        page_size: 每页数量（默认20，最大100）
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        练习题列表（带分页信息）
    """
    from sqlalchemy.orm import joinedload
    
    # 构建基础查询 - 优化：使用 joinedload 预加载诗词数据
    query = db.query(Exercise).options(
        joinedload(Exercise.poetry)
    ).filter(
        Exercise.user_id == current_user.id
    )
    
    # 按多个诗词ID筛选
    if poetry_ids:
        try:
            poetry_id_list = [UUID(pid.strip()) for pid in poetry_ids.split(',')]
            query = query.filter(Exercise.poetry_id.in_(poetry_id_list))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的诗词ID格式"
            )
    
    # 按题目类型筛选
    if question_type:
        valid_types = [qt.value for qt in QuestionType]
        if question_type not in valid_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的题目类型: {question_type}。支持的类型: {', '.join(valid_types)}"
            )
        query = query.filter(Exercise.question_type == question_type)
    
    # 按难度筛选
    if difficulty:
        query = query.filter(Exercise.difficulty == difficulty)
    
    # 优化：使用 count() 前先复制查询，避免影响主查询
    count_query = query.with_entities(Exercise.id)
    total = count_query.count()
    
    # 按创建时间倒序排列
    query = query.order_by(Exercise.created_at.desc())
    
    # 分页
    offset = (page - 1) * page_size
    exercises = query.offset(offset).limit(page_size).all()
    
    # 优化：由于使用了 joinedload，诗词数据已经预加载，无需额外查询
    # 构建响应
    results = []
    question_type_map = {
        QuestionType.CHOICE.value: "选择题",
        QuestionType.FILL_BLANK.value: "填空题",
        QuestionType.SHORT_ANSWER.value: "简答题"
    }
    
    for exercise in exercises:
        poetry = exercise.poetry  # 直接使用预加载的关联数据
        
        question_type_display = question_type_map.get(
            exercise.question_type.value, 
            exercise.question_type.value
        )
        
        results.append(ExerciseDetailResponse(
            id=exercise.id,
            poetry_id=exercise.poetry_id,
            poetry_title=poetry.title if poetry else "未知",
            poetry_author=poetry.author if poetry else "未知",
            question_type=exercise.question_type.value,
            question_type_display=question_type_display,
            question_text=exercise.question_text,
            options=exercise.options,
            correct_answer=exercise.correct_answer,
            explanation=exercise.explanation,
            difficulty=exercise.difficulty,
            user_id=exercise.user_id,
            created_at=exercise.created_at.isoformat()
        ))
    
    logger.info(
        f"Exercises query: user={current_user.id}, total={total}, "
        f"page={page}, page_size={page_size}, filters={{poetry_ids={poetry_ids}, "
        f"question_type={question_type}, difficulty={difficulty}}}"
    )
    
    return ExercisesListResponse(
        items=results,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{exercise_id}", response_model=ExerciseDetailResponse)
async def get_exercise(
    exercise_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取练习题详情
    
    Args:
        exercise_id: 练习题ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        练习题详情
        
    Raises:
        HTTPException 404: 练习题不存在或无权访问
    """
    exercise = db.query(Exercise).filter(
        Exercise.id == exercise_id,
        Exercise.user_id == current_user.id
    ).first()
    
    if not exercise:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="练习题不存在或您无权访问"
        )
    
    poetry = db.query(Poetry).filter(Poetry.id == exercise.poetry_id).first()
    
    question_type_display = {
        QuestionType.CHOICE.value: "选择题",
        QuestionType.FILL_BLANK.value: "填空题",
        QuestionType.SHORT_ANSWER.value: "简答题"
    }.get(exercise.question_type.value, exercise.question_type.value)
    
    return ExerciseDetailResponse(
        id=exercise.id,
        poetry_id=exercise.poetry_id,
        poetry_title=poetry.title if poetry else "未知",
        poetry_author=poetry.author if poetry else "未知",
        question_type=exercise.question_type.value,
        question_type_display=question_type_display,
        question_text=exercise.question_text,
        options=exercise.options,
        correct_answer=exercise.correct_answer,
        explanation=exercise.explanation,
        difficulty=exercise.difficulty,
        user_id=exercise.user_id,
        created_at=exercise.created_at.isoformat()
    )


class ExerciseUpdateRequest(BaseModel):
    """更新练习题请求"""
    question_text: Optional[str] = Field(None, description="题目文本")
    options: Optional[list] = Field(None, description="选项列表")
    correct_answer: Optional[str] = Field(None, description="正确答案")
    explanation: Optional[str] = Field(None, description="解析")
    difficulty: Optional[int] = Field(None, ge=1, le=5, description="难度等级")


@router.put("/{exercise_id}", response_model=ExerciseDetailResponse)
async def update_exercise(
    exercise_id: UUID,
    request: ExerciseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新练习题
    
    Args:
        exercise_id: 练习题ID
        request: 更新请求
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        更新后的练习题详情
        
    Raises:
        HTTPException 404: 练习题不存在或无权访问
    """
    exercise = db.query(Exercise).filter(
        Exercise.id == exercise_id,
        Exercise.user_id == current_user.id
    ).first()
    
    if not exercise:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="练习题不存在或您无权访问"
        )
    
    # 更新字段
    if request.question_text is not None:
        exercise.question_text = request.question_text
    if request.options is not None:
        exercise.options = request.options
    if request.correct_answer is not None:
        exercise.correct_answer = request.correct_answer
    if request.explanation is not None:
        exercise.explanation = request.explanation
    if request.difficulty is not None:
        exercise.difficulty = request.difficulty
    
    db.commit()
    db.refresh(exercise)
    
    logger.info(f"Exercise updated: {exercise_id} by user {current_user.id}")
    
    # 获取诗词信息
    poetry = db.query(Poetry).filter(Poetry.id == exercise.poetry_id).first()
    
    question_type_display = {
        QuestionType.CHOICE.value: "选择题",
        QuestionType.FILL_BLANK.value: "填空题",
        QuestionType.SHORT_ANSWER.value: "简答题"
    }.get(exercise.question_type.value, exercise.question_type.value)
    
    return ExerciseDetailResponse(
        id=exercise.id,
        poetry_id=exercise.poetry_id,
        poetry_title=poetry.title if poetry else "未知",
        poetry_author=poetry.author if poetry else "未知",
        question_type=exercise.question_type.value,
        question_type_display=question_type_display,
        question_text=exercise.question_text,
        options=exercise.options,
        correct_answer=exercise.correct_answer,
        explanation=exercise.explanation,
        difficulty=exercise.difficulty,
        user_id=exercise.user_id,
        created_at=exercise.created_at.isoformat()
    )


@router.delete("/{exercise_id}", response_model=MessageResponse)
async def delete_exercise(
    exercise_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除练习题
    
    Args:
        exercise_id: 练习题ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        删除成功消息
        
    Raises:
        HTTPException 404: 练习题不存在或无权访问
    """
    exercise = db.query(Exercise).filter(
        Exercise.id == exercise_id,
        Exercise.user_id == current_user.id
    ).first()
    
    if not exercise:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="练习题不存在或您无权访问"
        )
    
    db.delete(exercise)
    db.commit()
    
    logger.info(f"Exercise deleted: {exercise_id} by user {current_user.id}")
    
    return MessageResponse(message="练习题已删除")


@router.get("/poetry/{poetry_id}/summary")
async def get_poetry_exercises_summary(
    poetry_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取指定诗词的练习题汇总
    
    返回该诗词已生成的题目类型和数量统计。
    
    Args:
        poetry_id: 诗词ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        练习题汇总信息
        
    Raises:
        HTTPException 404: 诗词不存在或无权访问
    """
    # 验证诗词存在且属于当前用户
    poetry = db.query(Poetry).filter(
        Poetry.id == poetry_id,
        Poetry.user_id == current_user.id
    ).first()
    
    if not poetry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="诗词不存在或您无权访问"
        )
    
    # 查询该诗词的所有练习题
    exercises = db.query(Exercise).filter(
        Exercise.poetry_id == poetry_id,
        Exercise.user_id == current_user.id
    ).all()
    
    # 统计各类型题目
    type_counts = {}
    difficulty_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    
    for exercise in exercises:
        qt = exercise.question_type.value
        type_counts[qt] = type_counts.get(qt, 0) + 1
        difficulty_counts[exercise.difficulty] = difficulty_counts.get(exercise.difficulty, 0) + 1
    
    # 构建响应
    summary = {
        "poetry_id": str(poetry_id),
        "poetry_title": poetry.title,
        "total_exercises": len(exercises),
        "question_types": [],
        "difficulty_distribution": difficulty_counts
    }
    
    for qt in QuestionType:
        type_display = {
            QuestionType.CHOICE.value: "选择题",
            QuestionType.FILL_BLANK.value: "填空题",
            QuestionType.SHORT_ANSWER.value: "简答题"
        }.get(qt.value, qt.value)
        
        summary["question_types"].append({
            "type": qt.value,
            "display_name": type_display,
            "count": type_counts.get(qt.value, 0),
            "generated": qt.value in type_counts
        })
    
    return summary
