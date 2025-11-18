"""
AI任务管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from database import get_db
from models import AITask, User, TaskStatus
from auth import get_current_user
from schemas import AITaskResponse, AITaskListResponse

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ai-tasks", tags=["AI Tasks"])


@router.get("/", response_model=AITaskListResponse)
async def get_user_tasks(
    task_type: Optional[str] = Query(None, description="任务类型筛选"),
    status: Optional[TaskStatus] = Query(None, description="任务状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    limit: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的AI任务列表
    
    支持按任务类型和状态筛选，支持分页
    """
    # 构建查询
    query = db.query(AITask).filter(AITask.user_id == current_user.id)
    
    # 应用筛选条件
    if task_type:
        query = query.filter(AITask.task_type == task_type)
    
    if status:
        query = query.filter(AITask.status == status)
    
    # 计算总数
    total = query.count()
    
    # 分页查询
    tasks = query.order_by(AITask.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    
    return {
        "items": tasks,
        "total": total,
        "page": page,
        "pages": (total + limit - 1) // limit
    }


@router.get("/{task_id}", response_model=AITaskResponse)
async def get_task_status(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询指定任务的状态和进度
    
    Args:
        task_id: 任务ID
    
    Returns:
        任务详细信息
    """
    # 查询任务
    task = db.query(AITask).filter(
        AITask.id == task_id,
        AITask.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在或无权访问"
        )
    
    return task


@router.delete("/{task_id}")
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除指定任务记录
    
    注意：只能删除已完成或失败的任务
    
    Args:
        task_id: 任务ID
    
    Returns:
        删除成功消息
    """
    # 查询任务
    task = db.query(AITask).filter(
        AITask.id == task_id,
        AITask.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在或无权访问"
        )
    
    # 检查任务状态
    if task.status not in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只能删除已完成或失败的任务"
        )
    
    # 删除任务
    db.delete(task)
    db.commit()
    
    logger.info(f"Task {task_id} deleted by user {current_user.id}")
    
    return {"message": "任务已删除"}


@router.get("/stats/summary")
async def get_task_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的任务统计信息
    
    Returns:
        任务统计数据
    """
    # 统计各状态的任务数量
    stats = {
        "total": db.query(AITask).filter(AITask.user_id == current_user.id).count(),
        "pending": db.query(AITask).filter(
            AITask.user_id == current_user.id,
            AITask.status == TaskStatus.PENDING
        ).count(),
        "processing": db.query(AITask).filter(
            AITask.user_id == current_user.id,
            AITask.status == TaskStatus.PROCESSING
        ).count(),
        "completed": db.query(AITask).filter(
            AITask.user_id == current_user.id,
            AITask.status == TaskStatus.COMPLETED
        ).count(),
        "failed": db.query(AITask).filter(
            AITask.user_id == current_user.id,
            AITask.status == TaskStatus.FAILED
        ).count()
    }
    
    # 按任务类型统计
    task_types = db.query(
        AITask.task_type,
        db.func.count(AITask.id).label('count')
    ).filter(
        AITask.user_id == current_user.id
    ).group_by(AITask.task_type).all()
    
    stats["by_type"] = {task_type: count for task_type, count in task_types}
    
    return stats
