"""
课程设计管理API路由
提供课程设计的生成、查询、编辑、删除等功能
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import logging

from database import get_db
from models import User, CourseDesign, AITask, TaskStatus, GradeLevel
from auth import get_current_user
from rbac_utils import require_role
from schemas import MessageResponse
from course_design_tasks import generate_course_design
from achievement_service import trigger_achievement_check, AchievementService
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/course-designs", tags=["course-designs"])


# ============ 请求/响应模式 ============

class CourseDesignCreateRequest(BaseModel):
    """创建课程设计请求"""
    theme: str = Field(..., min_length=1, max_length=200, description="课程主题")
    grade_level: str = Field(..., description="年级/学段")
    class_hours: Optional[int] = Field(2, ge=1, le=10, description="课时数")
    objectives: Optional[str] = Field(None, max_length=1000, description="教学目标")
    key_points: Optional[str] = Field(None, max_length=1000, description="教学重点")
    custom_requirements: Optional[str] = Field(None, max_length=1000, description="自定义要求")
    
    class Config:
        json_schema_extra = {
            "example": {
                "theme": "唐诗中的边塞诗赏析",
                "grade_level": "high",
                "class_hours": 2,
                "objectives": "理解边塞诗的艺术特色",
                "key_points": "重点分析王昌龄、岑参等诗人的代表作品",
                "custom_requirements": "结合历史背景进行讲解"
            }
        }


class CourseDesignManualCreateRequest(BaseModel):
    """手动创建课程设计请求"""
    theme: str = Field(..., min_length=1, max_length=200, description="课程主题")
    grade_level: str = Field(..., description="年级/学段")
    content: str = Field(..., min_length=1, description="课程内容（Markdown格式）")
    class_hours: Optional[int] = Field(2, ge=1, le=10, description="课时数")
    objectives: Optional[str] = Field(None, max_length=1000, description="教学目标")
    key_points: Optional[str] = Field(None, max_length=1000, description="教学重点")
    custom_requirements: Optional[str] = Field(None, max_length=1000, description="自定义要求")
    
    class Config:
        json_schema_extra = {
            "example": {
                "theme": "唐诗中的边塞诗赏析",
                "grade_level": "high",
                "content": "# 课程设计\n\n## 教学目标\n...",
                "class_hours": 2,
                "objectives": "理解边塞诗的艺术特色",
                "key_points": "重点分析王昌龄、岑参等诗人的代表作品",
                "custom_requirements": "结合历史背景进行讲解"
            }
        }


class CourseDesignUpdateRequest(BaseModel):
    """更新课程设计请求"""
    theme: Optional[str] = Field(None, min_length=1, max_length=200, description="课程主题")
    grade_level: Optional[str] = Field(None, description="年级/学段")
    class_hours: Optional[int] = Field(None, ge=1, le=10, description="课时数")
    objectives: Optional[str] = Field(None, max_length=1000, description="教学目标")
    key_points: Optional[str] = Field(None, max_length=1000, description="教学重点")
    content: Optional[str] = Field(None, min_length=1, description="课程内容（Markdown格式）")
    
    class Config:
        json_schema_extra = {
            "example": {
                "theme": "唐诗中的边塞诗赏析",
                "grade_level": "high",
                "class_hours": 2,
                "objectives": "理解边塞诗的艺术特色",
                "key_points": "重点分析王昌龄、岑参等诗人的代表作品",
                "content": "# 课程设计\n\n## 教学目标\n..."
            }
        }


class CourseDesignResponse(BaseModel):
    """课程设计响应"""
    id: UUID
    title: str
    grade_level: str
    grade_level_display: str
    theme: str
    requirements: Optional[str]
    content: str
    user_id: UUID
    created_at: str
    updated_at: Optional[str]
    
    class Config:
        from_attributes = True


class CourseDesignListResponse(BaseModel):
    """课程设计列表响应（不包含完整内容）"""
    id: UUID
    title: str
    grade_level: str
    grade_level_display: str
    theme: str
    content_preview: str
    user_id: UUID
    created_at: str
    
    class Config:
        from_attributes = True


class CourseDesignListWithCountResponse(BaseModel):
    """课程设计列表响应（包含总数）"""
    items: List[CourseDesignListResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class TaskTriggerResponse(BaseModel):
    """任务触发响应"""
    message: str
    task_id: str
    ai_task_id: str
    title: str
    theme: str


class GradeLevelsResponse(BaseModel):
    """学段列表响应"""
    levels: List[dict]


# ============ API端点 ============

@router.get("/grade-levels", response_model=GradeLevelsResponse)
async def get_grade_levels():
    """
    获取所有支持的学段
    
    Returns:
        学段列表及其显示名称
    """
    levels = [
        {"value": GradeLevel.PRIMARY.value, "label": "小学"},
        {"value": GradeLevel.MIDDLE.value, "label": "初中"},
        {"value": GradeLevel.HIGH.value, "label": "高中"}
    ]
    
    return GradeLevelsResponse(levels=levels)


@router.post("", response_model=TaskTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
@require_role("teacher")
async def create_course_design(
    request: CourseDesignCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成课程设计（异步任务）
    
    触发Celery异步任务生成课程设计大纲。
    任务完成后会通过WebSocket推送通知。
    
    Args:
        request: 生成请求，包含标题、学段、主题和自定义要求
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        任务触发响应，包含任务ID
        
    Raises:
        HTTPException 400: 学段无效
    """
    # 验证学段
    valid_levels = [gl.value for gl in GradeLevel]
    if request.grade_level not in valid_levels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的学段: {request.grade_level}。支持的学段: {', '.join(valid_levels)}"
        )
    
    # 生成标题（从主题和学段组合）
    grade_display = {
        GradeLevel.PRIMARY.value: "小学",
        GradeLevel.MIDDLE.value: "初中",
        GradeLevel.HIGH.value: "高中"
    }.get(request.grade_level, request.grade_level)
    
    title = f"{grade_display}《{request.theme}》课程设计"
    
    # 组合要求
    requirements_parts = []
    if request.class_hours:
        requirements_parts.append(f"课时数：{request.class_hours}课时")
    if request.objectives:
        requirements_parts.append(f"教学目标：{request.objectives}")
    if request.key_points:
        requirements_parts.append(f"教学重点：{request.key_points}")
    if request.custom_requirements:
        requirements_parts.append(f"其他要求：{request.custom_requirements}")
    
    requirements = "\n".join(requirements_parts) if requirements_parts else None
    
    # 创建AI任务记录
    ai_task = AITask(
        task_type="course_design",
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_data={
            "title": title,
            "grade_level": request.grade_level,
            "theme": request.theme,
            "class_hours": request.class_hours,
            "objectives": request.objectives,
            "key_points": request.key_points,
            "custom_requirements": request.custom_requirements,
            "requirements": requirements
        }
    )
    db.add(ai_task)
    db.commit()
    db.refresh(ai_task)
    
    # 触发Celery异步任务
    task = generate_course_design.delay(
        user_id=str(current_user.id),
        title=title,
        grade_level=request.grade_level,
        theme=request.theme,
        requirements=requirements,
        ai_task_id=str(ai_task.id)
    )
    
    # 更新AI任务记录的Celery任务ID
    ai_task.celery_task_id = task.id
    db.commit()
    
    logger.info(
        f"Course design generation task triggered: "
        f"task_id={task.id}, ai_task_id={ai_task.id}, "
        f"title={title}, theme={request.theme}"
    )
    
    return TaskTriggerResponse(
        message="课程设计生成任务已启动，请稍候...",
        task_id=task.id,
        ai_task_id=str(ai_task.id),
        title=title,
        theme=request.theme
    )


@router.post("/manual", response_model=CourseDesignResponse, status_code=status.HTTP_201_CREATED)
@require_role("teacher")
async def create_course_design_manual(
    request: CourseDesignManualCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    手动创建课程设计（不触发AI生成）
    
    允许教师直接创建课程设计，无需AI生成。
    适用于教师已有完整课程设计内容的场景。
    
    Args:
        request: 创建请求，包含主题、学段、内容等必填字段
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        创建的课程设计详情
        
    Raises:
        HTTPException 400: 学段无效或数据验证失败
    """
    # 验证学段
    valid_levels = [gl.value for gl in GradeLevel]
    if request.grade_level not in valid_levels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的学段: {request.grade_level}。支持的学段: {', '.join(valid_levels)}"
        )
    
    # 生成标题（从主题和学段组合）
    grade_display = {
        GradeLevel.PRIMARY.value: "小学",
        GradeLevel.MIDDLE.value: "初中",
        GradeLevel.HIGH.value: "高中"
    }.get(request.grade_level, request.grade_level)
    
    title = f"{grade_display}《{request.theme}》课程设计"
    
    # 组合要求
    requirements_parts = []
    if request.class_hours:
        requirements_parts.append(f"课时数：{request.class_hours}课时")
    if request.objectives:
        requirements_parts.append(f"教学目标：{request.objectives}")
    if request.key_points:
        requirements_parts.append(f"教学重点：{request.key_points}")
    if request.custom_requirements:
        requirements_parts.append(f"其他要求：{request.custom_requirements}")
    
    requirements = "\n".join(requirements_parts) if requirements_parts else None
    
    # 创建课程设计记录
    course_design = CourseDesign(
        title=title,
        grade_level=GradeLevel(request.grade_level),
        theme=request.theme,
        requirements=requirements,
        content=request.content,
        user_id=current_user.id
    )
    
    db.add(course_design)
    db.commit()
    db.refresh(course_design)
    
    logger.info(
        f"Course design manually created: "
        f"id={course_design.id}, title={title}, "
        f"user_id={current_user.id}"
    )
    
    # 触发成就检查
    try:
        await trigger_achievement_check(
            db,
            current_user.id,
            AchievementService.EVENT_MATERIAL_GENERATED
        )
        logger.info(f"Achievement check triggered for user {current_user.id} after course design creation")
    except Exception as e:
        # 成就系统失败不影响主业务流程
        logger.error(f"Failed to trigger achievement check for user {current_user.id}: {e}")
    
    return CourseDesignResponse(
        id=course_design.id,
        title=course_design.title,
        grade_level=course_design.grade_level.value,
        grade_level_display=grade_display,
        theme=course_design.theme,
        requirements=course_design.requirements,
        content=course_design.content,
        user_id=course_design.user_id,
        created_at=course_design.created_at.isoformat(),
        updated_at=course_design.updated_at.isoformat() if course_design.updated_at else None
    )


@router.get("", response_model=CourseDesignListWithCountResponse)
async def get_course_designs(
    grade_level: Optional[str] = Query(None, alias="grade", description="按学段筛选"),
    search: Optional[str] = Query(None, description="搜索标题或主题"),
    sort: Optional[str] = Query("created_at", description="排序字段：created_at（创建时间）、theme（主题）或 title（标题）"),
    order: Optional[str] = Query("desc", description="排序方向：asc（升序）或 desc（降序）"),
    page: int = Query(1, ge=1, description="页码（从1开始）"),
    page_size: int = Query(12, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询课程设计列表
    
    支持按学段筛选、关键词搜索和自定义排序，返回当前用户创建的课程设计。
    使用分页机制提高性能，支持按创建时间、主题或标题排序。
    
    Args:
        grade_level: 学段（可选），支持 primary（小学）、middle（初中）、high（高中）
        search: 搜索关键词（可选），在标题和主题中搜索
        sort: 排序字段（可选），支持 created_at（创建时间）、theme（主题）或 title（标题），默认为 created_at
        order: 排序方向（可选），支持 asc（升序）或 desc（降序），默认为 desc
        page: 页码（从1开始）
        page_size: 每页数量（1-100）
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        课程设计列表（包含总数和分页信息）
        
    Raises:
        HTTPException 400: 学段、排序字段或排序方向无效
    """
    # 验证排序字段
    valid_sort_fields = ["created_at", "theme", "title"]
    if sort not in valid_sort_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的排序字段: {sort}。支持的字段: {', '.join(valid_sort_fields)}"
        )
    
    # 验证排序方向
    valid_orders = ["asc", "desc"]
    if order not in valid_orders:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的排序方向: {order}。支持的方向: {', '.join(valid_orders)}"
        )
    
    # 构建基础查询
    query = db.query(CourseDesign).filter(
        CourseDesign.user_id == current_user.id
    )
    
    # 按学段筛选
    if grade_level:
        valid_levels = [gl.value for gl in GradeLevel]
        if grade_level not in valid_levels:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的学段: {grade_level}。支持的学段: {', '.join(valid_levels)}"
            )
        query = query.filter(CourseDesign.grade_level == grade_level)
    
    # 搜索标题或主题
    if search:
        # 使用 ILIKE 进行不区分大小写的搜索
        # 注意：对于中文搜索，ILIKE 和 LIKE 效果相同
        search_pattern = f"%{search}%"
        query = query.filter(
            (CourseDesign.title.ilike(search_pattern)) |
            (CourseDesign.theme.ilike(search_pattern))
        )
    
    # 获取总数（在应用排序和分页之前）
    total = query.count()
    
    # 应用排序
    sort_column = getattr(CourseDesign, sort)
    if order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())
    
    # 计算偏移量
    offset = (page - 1) * page_size
    
    # 分页
    course_designs = query.offset(offset).limit(page_size).all()
    
    # 计算总页数
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    # 构建响应
    results = []
    for cd in course_designs:
        grade_level_display = {
            GradeLevel.PRIMARY.value: "小学",
            GradeLevel.MIDDLE.value: "初中",
            GradeLevel.HIGH.value: "高中"
        }.get(cd.grade_level.value, cd.grade_level.value)
        
        # 内容预览（前200字符）
        content_preview = cd.content[:200] + "..." if len(cd.content) > 200 else cd.content
        
        results.append(CourseDesignListResponse(
            id=cd.id,
            title=cd.title,
            grade_level=cd.grade_level.value,
            grade_level_display=grade_level_display,
            theme=cd.theme,
            content_preview=content_preview,
            user_id=cd.user_id,
            created_at=cd.created_at.isoformat()
        ))
    
    logger.info(
        f"Course designs list query: user_id={current_user.id}, "
        f"grade={grade_level}, search={search}, sort={sort}, order={order}, "
        f"page={page}, page_size={page_size}, total={total}"
    )
    
    return CourseDesignListWithCountResponse(
        items=results,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get("/{course_design_id}", response_model=CourseDesignResponse)
async def get_course_design(
    course_design_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取课程设计详情
    
    Args:
        course_design_id: 课程设计ID
        current_user: 当前登录用户
        db: 数据库会话
        
    Returns:
        课程设计详情（包含完整内容）
        
    Raises:
        HTTPException 404: 课程设计不存在或无权访问
    """
    course_design = db.query(CourseDesign).filter(
        CourseDesign.id == course_design_id,
        CourseDesign.user_id == current_user.id
    ).first()
    
    if not course_design:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程设计不存在或您无权访问"
        )
    
    grade_level_display = {
        GradeLevel.PRIMARY.value: "小学",
        GradeLevel.MIDDLE.value: "初中",
        GradeLevel.HIGH.value: "高中"
    }.get(course_design.grade_level.value, course_design.grade_level.value)
    
    return CourseDesignResponse(
        id=course_design.id,
        title=course_design.title,
        grade_level=course_design.grade_level.value,
        grade_level_display=grade_level_display,
        theme=course_design.theme,
        requirements=course_design.requirements,
        content=course_design.content,
        user_id=course_design.user_id,
        created_at=course_design.created_at.isoformat(),
        updated_at=course_design.updated_at.isoformat() if course_design.updated_at else None
    )


@router.put("/{course_design_id}", response_model=CourseDesignResponse)
@require_role("teacher")
async def update_course_design(
    course_design_id: UUID,
    request: CourseDesignUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新课程设计
    
    允许教师编辑已生成的课程设计内容，支持更新所有字段。
    可以更新主题、年级、课时数、教学目标、教学重点和课程内容。
    
    Args:
        course_design_id: 课程设计ID
        request: 更新请求，包含要更新的字段
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        更新后的课程设计
        
    Raises:
        HTTPException 404: 课程设计不存在或无权访问
        HTTPException 400: 没有提供任何更新字段或学段无效
    """
    course_design = db.query(CourseDesign).filter(
        CourseDesign.id == course_design_id,
        CourseDesign.user_id == current_user.id
    ).first()
    
    if not course_design:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程设计不存在或您无权访问"
        )
    
    # 检查是否有更新字段
    update_data = request.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="没有提供任何更新字段"
        )
    
    # 验证学段（如果提供）
    if 'grade_level' in update_data:
        valid_levels = [gl.value for gl in GradeLevel]
        if update_data['grade_level'] not in valid_levels:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"无效的学段: {update_data['grade_level']}。支持的学段: {', '.join(valid_levels)}"
            )
    
    # 处理需要特殊处理的字段
    theme_updated = 'theme' in update_data
    grade_level_updated = 'grade_level' in update_data
    requirements_fields_updated = any(k in update_data for k in ['class_hours', 'objectives', 'key_points'])
    
    # 如果更新了主题或学段，需要重新生成标题
    if theme_updated or grade_level_updated:
        new_theme = update_data.get('theme', course_design.theme)
        new_grade_level = update_data.get('grade_level', course_design.grade_level.value)
        
        grade_display = {
            GradeLevel.PRIMARY.value: "小学",
            GradeLevel.MIDDLE.value: "初中",
            GradeLevel.HIGH.value: "高中"
        }.get(new_grade_level, new_grade_level)
        
        course_design.title = f"{grade_display}《{new_theme}》课程设计"
        course_design.theme = new_theme
        
        if grade_level_updated:
            course_design.grade_level = GradeLevel(update_data['grade_level'])
    
    # 如果更新了 requirements 相关字段，需要重新组合 requirements
    if requirements_fields_updated:
        # 解析现有的 requirements（如果存在）
        existing_requirements = {}
        if course_design.requirements:
            for line in course_design.requirements.split('\n'):
                if '：' in line:
                    key, value = line.split('：', 1)
                    existing_requirements[key] = value
        
        # 更新字段
        if 'class_hours' in update_data:
            existing_requirements['课时数'] = f"{update_data['class_hours']}课时"
        if 'objectives' in update_data:
            existing_requirements['教学目标'] = update_data['objectives']
        if 'key_points' in update_data:
            existing_requirements['教学重点'] = update_data['key_points']
        
        # 重新组合 requirements
        requirements_parts = [f"{k}：{v}" for k, v in existing_requirements.items()]
        course_design.requirements = "\n".join(requirements_parts) if requirements_parts else None
    
    # 更新内容字段
    if 'content' in update_data:
        course_design.content = update_data['content']
    
    # 提交更改（updated_at 会自动更新）
    db.commit()
    db.refresh(course_design)
    
    logger.info(
        f"Course design updated: {course_design_id} by user {current_user.id}, "
        f"fields: {list(update_data.keys())}"
    )
    
    grade_level_display = {
        GradeLevel.PRIMARY.value: "小学",
        GradeLevel.MIDDLE.value: "初中",
        GradeLevel.HIGH.value: "高中"
    }.get(course_design.grade_level.value, course_design.grade_level.value)
    
    return CourseDesignResponse(
        id=course_design.id,
        title=course_design.title,
        grade_level=course_design.grade_level.value,
        grade_level_display=grade_level_display,
        theme=course_design.theme,
        requirements=course_design.requirements,
        content=course_design.content,
        user_id=course_design.user_id,
        created_at=course_design.created_at.isoformat(),
        updated_at=course_design.updated_at.isoformat() if course_design.updated_at else None
    )


@router.delete("/{course_design_id}", response_model=MessageResponse)
@require_role("teacher")
async def delete_course_design(
    course_design_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除课程设计
    
    Args:
        course_design_id: 课程设计ID
        current_user: 当前登录用户（教师）
        db: 数据库会话
        
    Returns:
        删除成功消息
        
    Raises:
        HTTPException 404: 课程设计不存在或无权访问
    """
    course_design = db.query(CourseDesign).filter(
        CourseDesign.id == course_design_id,
        CourseDesign.user_id == current_user.id
    ).first()
    
    if not course_design:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程设计不存在或您无权访问"
        )
    
    course_title = course_design.title
    db.delete(course_design)
    db.commit()
    
    logger.info(f"Course design deleted: {course_design_id} by user {current_user.id}")
    
    return MessageResponse(message=f"课程设计《{course_title}》已删除")
