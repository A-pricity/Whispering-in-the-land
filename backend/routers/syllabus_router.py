"""
教学大纲管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Request
from sqlalchemy.orm import Session
from typing import List
import os
import uuid
from datetime import datetime

from database import get_db
from auth import get_current_user
from models import User, Syllabus, Poetry, TaskStatus
from schemas import MessageResponse, SyllabusContentUpdate, SyllabusAIChatRequest, SyllabusAIChatResponse
from rate_limits import limiter, RateLimits
from security_validators import FileSecurityValidator
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def save_uploaded_file(file: UploadFile, user_id: uuid.UUID) -> tuple[str, int]:
    """
    保存上传的文件到磁盘
    
    Returns:
        (file_path, file_size)
    """
    # 创建用户专属目录
    user_dir = os.path.join("uploads", "syllabi", str(user_id))
    os.makedirs(user_dir, exist_ok=True)
    
    # 生成唯一文件名
    file_ext = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(user_dir, unique_filename)
    
    # 保存文件并计算大小
    file_size = 0
    try:
        with open(file_path, "wb") as f:
            while chunk := file.file.read(8192):  # 8KB chunks
                file_size += len(chunk)
                
                # 检查文件大小
                if file_size > MAX_FILE_SIZE:
                    # 删除已写入的文件
                    f.close()
                    os.remove(file_path)
                    raise ValueError(f"文件大小超过限制（最大{MAX_FILE_SIZE // 1024 // 1024}MB）")
                
                f.write(chunk)
    except Exception as e:
        # 清理文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise e
    
    return file_path, file_size


@router.post("/upload", status_code=status.HTTP_201_CREATED)
@limiter.limit(RateLimits.FILE_UPLOAD)
async def upload_syllabus(
    request: Request,
    file: UploadFile = File(..., description="教学大纲文件"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    上传教学大纲文件
    
    - 支持格式: .docx, .pdf, .md, .txt
    - 最大文件大小: 50MB
    - 文件将被保存到 uploads/syllabi/{user_id}/ 目录
    - 上传成功后会创建数据库记录并触发异步分析任务
    
    速率限制：每小时最多20次
    """
    # 验证文件安全性
    is_valid, error_msg = await FileSecurityValidator.validate_upload_file(
        file, 
        file_type='document'
    )
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    
    # 清理文件名
    safe_filename = FileSecurityValidator.sanitize_filename(file.filename)
    
    try:
        # 保存文件
        file_path, file_size = save_uploaded_file(file, current_user.id)
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        # 提取原始内容
        original_content = None
        try:
            from document_parsers import parse_document
            original_content = parse_document(file_path)
            logger.info(f"Extracted original content, length: {len(original_content)}")
        except Exception as e:
            logger.warning(f"Failed to extract original content during upload: {e}")
            # 不阻止上传，继续创建记录
        
        # 创建数据库记录（使用清理后的文件名）
        syllabus = Syllabus(
            title=safe_filename,
            file_path=file_path,
            file_type=file_ext,
            file_size=file_size,
            user_id=current_user.id,
            analysis_status=TaskStatus.PENDING,
            original_content=original_content
        )
        
        db.add(syllabus)
        db.commit()
        db.refresh(syllabus)
        
        logger.info(
            f"Syllabus uploaded successfully: {syllabus.id} by user {current_user.id}"
        )
        
        # 触发异步分析任务
        from syllabus_tasks import analyze_syllabus
        task = analyze_syllabus.delay(str(syllabus.id), str(current_user.id))
        
        logger.info(f"Triggered analysis task {task.id} for syllabus {syllabus.id}")
        
        return {
            "id": syllabus.id,
            "title": syllabus.title,
            "file_type": syllabus.file_type,
            "file_size": syllabus.file_size,
            "analysis_status": syllabus.analysis_status,
            "created_at": syllabus.created_at,
            "message": "文件上传成功，正在分析中..."
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to upload syllabus: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文件上传失败，请稍后重试"
        )



@router.get("/")
async def get_syllabi(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取用户的教学大纲列表（分页）
    
    - 仅显示当前用户创建的大纲
    - 支持分页查询
    """
    # 计算偏移量
    offset = (page - 1) * page_size
    
    # 查询总数
    total = db.query(Syllabus).filter(
        Syllabus.user_id == current_user.id
    ).count()
    
    # 查询大纲列表
    syllabi = db.query(Syllabus).filter(
        Syllabus.user_id == current_user.id
    ).order_by(
        Syllabus.created_at.desc()
    ).offset(offset).limit(page_size).all()
    
    # 计算总页数
    pages = (total + page_size - 1) // page_size
    
    return {
        "items": [
            {
                "id": s.id,
                "title": s.title,
                "file_type": s.file_type,
                "file_size": s.file_size,
                "analysis_status": s.analysis_status,
                "created_at": s.created_at,
                "poetry_count": db.query(Poetry).filter(
                    Poetry.source_syllabus_id == s.id
                ).count()
            }
            for s in syllabi
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages
    }


@router.get("/{syllabus_id}")
async def get_syllabus_detail(
    syllabus_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取教学大纲详情
    
    - 包含提取的诗词列表
    - 仅能查看自己创建的大纲
    """
    # 查询大纲
    syllabus = db.query(Syllabus).filter(
        Syllabus.id == syllabus_id,
        Syllabus.user_id == current_user.id
    ).first()
    
    if not syllabus:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学大纲不存在或无权访问"
        )
    
    # 查询关联的诗词
    poetry_list = db.query(Poetry).filter(
        Poetry.source_syllabus_id == syllabus_id
    ).all()
    
    return {
        "id": syllabus.id,
        "title": syllabus.title,
        "file_type": syllabus.file_type,
        "file_size": syllabus.file_size,
        "analysis_status": syllabus.analysis_status,
        "analysis_result": syllabus.analysis_result,
        "original_content": syllabus.original_content,
        "created_at": syllabus.created_at,
        "poetry_list": [
            {
                "id": p.id,
                "title": p.title,
                "author": p.author,
                "dynasty": p.dynasty,
                "grade_level": p.grade_level,
                "created_at": p.created_at
            }
            for p in poetry_list
        ]
    }


@router.patch("/{syllabus_id}")
async def update_syllabus_content(
    syllabus_id: uuid.UUID,
    content_update: SyllabusContentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新教学大纲内容
    
    - 更新大纲的 original_content 字段
    - 仅能更新自己创建的大纲
    - 内容会被清理和验证
    """
    logger.info(f"Updating syllabus content: {syllabus_id} by user {current_user.id}")
    logger.debug(f"Content length: {len(content_update.original_content)}")
    
    # 查询大纲
    syllabus = db.query(Syllabus).filter(
        Syllabus.id == syllabus_id,
        Syllabus.user_id == current_user.id
    ).first()
    
    if not syllabus:
        logger.warning(f"Syllabus not found or access denied: {syllabus_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学大纲不存在或无权访问"
        )
    
    try:
        # 更新内容
        syllabus.original_content = content_update.original_content
        db.commit()
        db.refresh(syllabus)
        
        logger.info(
            f"Syllabus content updated successfully: {syllabus_id} by user {current_user.id}"
        )
        
        return {
            "id": syllabus.id,
            "title": syllabus.title,
            "file_type": syllabus.file_type,
            "file_size": syllabus.file_size,
            "analysis_status": syllabus.analysis_status,
            "analysis_result": syllabus.analysis_result,
            "original_content": syllabus.original_content,
            "created_at": syllabus.created_at,
            "message": "大纲内容已更新"
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update syllabus content: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新失败，请稍后重试"
        )


@router.post("/{syllabus_id}/ai-chat", response_model=SyllabusAIChatResponse)
async def syllabus_ai_chat(
    syllabus_id: uuid.UUID,
    chat_request: SyllabusAIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    基于大纲内容的AI辅助对话
    
    - 使用大纲内容作为上下文
    - 与现有AI适配器系统集成
    - 支持多AI服务商
    """
    # 查询大纲
    syllabus = db.query(Syllabus).filter(
        Syllabus.id == syllabus_id,
        Syllabus.user_id == current_user.id
    ).first()
    
    if not syllabus:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学大纲不存在或无权访问"
        )
    
    # 检查是否有大纲内容
    if not syllabus.original_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="大纲内容为空，无法进行AI对话"
        )
    
    try:
        # 使用AI调度器进行对话
        from ai_scheduler import AITaskScheduler
        
        scheduler = AITaskScheduler(db)
        
        # 构建包含大纲上下文的提示词
        context_prompt = f"""你是一位专业的古诗文教学助手。以下是教学大纲的内容：

{syllabus.original_content[:3000]}

用户问题：{chat_request.message}

请基于上述大纲内容，为用户提供专业、准确的回答。"""
        
        # 定义AI任务函数
        def task_func(adapter):
            return adapter.generate_text(
                prompt=context_prompt,
                temperature=0.7,
                max_tokens=2000
            )
        
        # 执行AI任务
        result = scheduler.execute_with_fallback(
            user_id=current_user.id,
            function_type="text_generation",
            task_func=task_func,
            max_retries=2
        )
        
        logger.info(
            f"AI chat completed for syllabus {syllabus_id} "
            f"using provider: {result['provider']}"
        )
        
        return {
            "response": result["result"],
            "provider": result["provider"]
        }
        
    except ValueError as e:
        # 用户未配置AI密钥
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"AI chat failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI对话失败，请稍后重试"
        )


@router.delete("/{syllabus_id}", response_model=MessageResponse)
async def delete_syllabus(
    syllabus_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除教学大纲
    
    - 级联删除关联的文件和诗词
    - 仅能删除自己创建的大纲
    """
    # 查询大纲
    syllabus = db.query(Syllabus).filter(
        Syllabus.id == syllabus_id,
        Syllabus.user_id == current_user.id
    ).first()
    
    if not syllabus:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="教学大纲不存在或无权访问"
        )
    
    try:
        # 删除文件
        if os.path.exists(syllabus.file_path):
            os.remove(syllabus.file_path)
            logger.info(f"Deleted file: {syllabus.file_path}")
        
        # 删除关联的诗词（会级联删除教学材料和练习题）
        poetry_count = db.query(Poetry).filter(
            Poetry.source_syllabus_id == syllabus_id
        ).count()
        
        db.query(Poetry).filter(
            Poetry.source_syllabus_id == syllabus_id
        ).delete()
        
        # 删除大纲记录
        db.delete(syllabus)
        db.commit()
        
        logger.info(
            f"Syllabus deleted: {syllabus_id}, "
            f"poetry deleted: {poetry_count}, "
            f"by user: {current_user.id}"
        )
        
        return {
            "message": f"教学大纲已删除，同时删除了{poetry_count}首关联诗词"
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete syllabus: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除失败，请稍后重试"
        )
