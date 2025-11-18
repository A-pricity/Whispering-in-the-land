"""
班级管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime
import logging
import random
import string

from database import get_db
from models import User, Class, ClassMembership, MembershipStatus, UserRole, QuizRecord, WrongQuestion
from schemas import (
    ClassCreate,
    ClassResponse,
    ClassJoinRequest,
    ClassMembershipResponse,
    PendingApplicationResponse,
    PendingApplicationsResponse,
    StudentInClassResponse,
    MembershipApprovalRequest,
    MessageResponse
)
from auth import get_current_user, require_teacher, check_resource_ownership

router = APIRouter()
logger = logging.getLogger(__name__)


def generate_invite_code(length: int = 6) -> str:
    """
    生成唯一邀请码
    
    Args:
        length: 邀请码长度
        
    Returns:
        邀请码字符串
    """
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


# ============ 教师端班级管理 ============

@router.post("", response_model=ClassResponse, status_code=status.HTTP_201_CREATED)
def create_class(
    class_data: ClassCreate,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    创建班级（教师端）
    
    教师创建新班级并生成唯一邀请码
    
    - **name**: 班级名称
    - **description**: 班级描述（可选）
    """
    # 生成唯一邀请码
    invite_code = generate_invite_code()
    
    # 确保邀请码唯一
    while db.query(Class).filter(Class.invite_code == invite_code).first():
        invite_code = generate_invite_code()
    
    # 创建班级
    new_class = Class(
        name=class_data.name,
        description=class_data.description,
        invite_code=invite_code,
        teacher_id=current_user.id
    )
    
    try:
        db.add(new_class)
        db.commit()
        db.refresh(new_class)
        
        logger.info(f"Class created: {new_class.name} (ID: {new_class.id}) by teacher {current_user.username}")
        
        return new_class
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating class: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建班级失败"
        )


@router.get("")
def get_teacher_classes(
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询教师的班级列表（教师端）
    
    返回当前教师创建的所有班级，包含学生数量和待审核数量
    """
    classes = db.query(Class).filter(Class.teacher_id == current_user.id).all()
    
    result = []
    for cls in classes:
        # 统计已批准的学生数量
        student_count = db.query(ClassMembership).filter(
            ClassMembership.class_id == cls.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).count()
        
        # 统计待审核的申请数量
        pending_count = db.query(ClassMembership).filter(
            ClassMembership.class_id == cls.id,
            ClassMembership.status == MembershipStatus.PENDING
        ).count()
        
        result.append({
            "id": cls.id,
            "name": cls.name,
            "description": cls.description,
            "invite_code": cls.invite_code,
            "teacher_id": cls.teacher_id,
            "created_at": cls.created_at,
            "student_count": student_count,
            "pending_count": pending_count
        })
    
    logger.info(f"Teacher {current_user.username} retrieved {len(classes)} classes")
    
    return {"classes": result}


@router.get("/{class_id}", response_model=ClassResponse)
def get_class_detail(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询班级详情
    
    教师可以查看完整信息（包括邀请码），学生只能查看基本信息
    """
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    # 检查权限：教师必须是班级创建者，学生必须是班级成员
    if current_user.role == UserRole.TEACHER:
        check_resource_ownership(class_obj.teacher_id, current_user)
    elif current_user.role == UserRole.STUDENT:
        # 检查学生是否在班级中
        membership = db.query(ClassMembership).filter(
            ClassMembership.class_id == class_id,
            ClassMembership.student_id == current_user.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).first()
        
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="您不在该班级中"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    return class_obj


@router.get("/{class_id}/students", response_model=list[StudentInClassResponse])
def get_class_students(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询班级学生列表
    
    教师可以查看详细统计数据，学生只能查看基本信息
    """
    # 验证班级存在
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    # 检查权限：教师必须是班级创建者，学生必须是班级成员
    if current_user.role == UserRole.TEACHER:
        check_resource_ownership(class_obj.teacher_id, current_user)
    elif current_user.role == UserRole.STUDENT:
        # 检查学生是否在班级中
        membership = db.query(ClassMembership).filter(
            ClassMembership.class_id == class_id,
            ClassMembership.student_id == current_user.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).first()
        
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="您不在该班级中"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 查询已批准的学生
    memberships = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).all()
    
    students_data = []
    
    for membership in memberships:
        student = membership.student
        
        # 教师可以看到详细统计，学生只能看到基本信息
        if current_user.role == UserRole.TEACHER:
            # 统计学生的测验数量
            quiz_count = db.query(func.count(QuizRecord.id)).filter(
                QuizRecord.user_id == student.id
            ).scalar() or 0
            
            # 计算平均分
            avg_score = db.query(func.avg(QuizRecord.score)).filter(
                QuizRecord.user_id == student.id
            ).scalar() or 0.0
            
            # 统计错题数量
            wrong_question_count = db.query(func.count(WrongQuestion.id)).filter(
                WrongQuestion.user_id == student.id,
                WrongQuestion.is_mastered == False
            ).scalar() or 0
        else:
            # 学生端不显示其他学生的统计数据
            quiz_count = 0
            avg_score = 0.0
            wrong_question_count = 0
        
        students_data.append(StudentInClassResponse(
            id=student.id,
            username=student.username,
            email=student.email,
            quiz_count=quiz_count,
            avg_score=float(avg_score),
            wrong_question_count=wrong_question_count,
            joined_at=membership.approved_at or membership.joined_at
        ))
    
    logger.info(f"User {current_user.username} retrieved {len(students_data)} students from class {class_id}")
    
    return students_data


@router.get("/{class_id}/applications", response_model=PendingApplicationsResponse)
def get_pending_requests(
    class_id: str,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询待审核的加入申请（教师端）
    
    返回班级的所有待审核加入申请
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 查询待审核的申请（包含学生信息）
    pending_requests = db.query(ClassMembership, User).join(
        User, ClassMembership.student_id == User.id
    ).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.status == MembershipStatus.PENDING
    ).all()
    
    # 构建响应数据
    applications = []
    for membership, student in pending_requests:
        applications.append(PendingApplicationResponse(
            id=membership.id,
            class_id=membership.class_id,
            student_id=membership.student_id,
            student_username=student.username,
            student_email=student.email,
            status=membership.status,
            joined_at=membership.joined_at,
            created_at=membership.joined_at,  # 使用joined_at作为created_at
            approved_at=membership.approved_at
        ))
    
    logger.info(f"Teacher {current_user.username} retrieved {len(applications)} pending requests for class {class_id}")
    
    return PendingApplicationsResponse(applications=applications)


@router.post("/{class_id}/approve-request", response_model=MessageResponse)
def approve_join_request(
    class_id: str,
    approval_data: MembershipApprovalRequest,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    审核学生加入申请（教师端）
    
    批准或拒绝学生的加入申请
    
    - **membership_id**: 成员关系ID
    - **approved**: 是否批准（true/false）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 查询成员关系
    membership = db.query(ClassMembership).filter(
        ClassMembership.id == approval_data.membership_id,
        ClassMembership.class_id == class_id
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="加入申请不存在"
        )
    
    if membership.status != MembershipStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该申请已被处理"
        )
    
    # 更新状态
    try:
        if approval_data.approved:
            membership.status = MembershipStatus.APPROVED
            membership.approved_at = datetime.utcnow()
            message = "已批准学生加入班级"
        else:
            membership.status = MembershipStatus.REJECTED
            message = "已拒绝学生加入申请"
        
        db.commit()
        
        logger.info(
            f"Teacher {current_user.username} {'approved' if approval_data.approved else 'rejected'} "
            f"membership {membership.id} for class {class_id}"
        )
        
        return MessageResponse(message=message)
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error approving membership: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="审核失败"
        )


@router.put("/{class_id}/applications/{application_id}/approve", response_model=MessageResponse)
def approve_application(
    class_id: str,
    application_id: str,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    批准学生加入申请（教师端）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 查询成员关系
    membership = db.query(ClassMembership).filter(
        ClassMembership.id == application_id,
        ClassMembership.class_id == class_id
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="加入申请不存在"
        )
    
    if membership.status != MembershipStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该申请已被处理"
        )
    
    # 批准申请
    try:
        membership.status = MembershipStatus.APPROVED
        membership.approved_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Teacher {current_user.username} approved membership {membership.id} for class {class_id}")
        
        return MessageResponse(message="已批准学生加入班级")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error approving membership: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="批准失败"
        )


@router.put("/{class_id}/applications/{application_id}/reject", response_model=MessageResponse)
def reject_application(
    class_id: str,
    application_id: str,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    拒绝学生加入申请（教师端）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 查询成员关系
    membership = db.query(ClassMembership).filter(
        ClassMembership.id == application_id,
        ClassMembership.class_id == class_id
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="加入申请不存在"
        )
    
    if membership.status != MembershipStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该申请已被处理"
        )
    
    # 拒绝申请
    try:
        membership.status = MembershipStatus.REJECTED
        db.commit()
        
        logger.info(f"Teacher {current_user.username} rejected membership {membership.id} for class {class_id}")
        
        return MessageResponse(message="已拒绝学生加入申请")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error rejecting membership: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="拒绝失败"
        )


@router.delete("/{class_id}/students/{student_id}", response_model=MessageResponse)
def remove_student_from_class(
    class_id: str,
    student_id: str,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    移除学生（教师端）
    
    将学生从班级中移除
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 查询成员关系
    membership = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.student_id == student_id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="学生不在该班级中"
        )
    
    # 删除成员关系
    try:
        db.delete(membership)
        db.commit()
        
        logger.info(f"Teacher {current_user.username} removed student {student_id} from class {class_id}")
        
        return MessageResponse(message="学生已从班级中移除")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error removing student: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="移除学生失败"
        )


# ============ 学生端班级管理 ============

@router.post("/join", response_model=ClassMembershipResponse, status_code=status.HTTP_201_CREATED)
def join_class(
    join_data: ClassJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    加入班级（学生端）
    
    学生通过邀请码申请加入班级
    
    - **invite_code**: 班级邀请码
    """
    # 验证邀请码
    class_obj = db.query(Class).filter(Class.invite_code == join_data.invite_code).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="邀请码无效"
        )
    
    # 检查是否已在班级中
    existing_membership = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_obj.id,
        ClassMembership.student_id == current_user.id
    ).first()
    
    if existing_membership:
        if existing_membership.status == MembershipStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="您已在该班级中"
            )
        elif existing_membership.status == MembershipStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="您的加入申请正在审核中"
            )
        elif existing_membership.status == MembershipStatus.REJECTED:
            # 如果之前被拒绝，允许重新申请
            existing_membership.status = MembershipStatus.PENDING
            existing_membership.joined_at = datetime.utcnow()
            
            try:
                db.commit()
                db.refresh(existing_membership)
                
                logger.info(f"Student {current_user.username} reapplied to join class {class_obj.id}")
                
                return existing_membership
                
            except Exception as e:
                db.rollback()
                logger.error(f"Error reapplying to class: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="重新申请失败"
                )
    
    # 创建新的加入申请
    new_membership = ClassMembership(
        class_id=class_obj.id,
        student_id=current_user.id,
        status=MembershipStatus.PENDING
    )
    
    try:
        db.add(new_membership)
        db.commit()
        db.refresh(new_membership)
        
        logger.info(f"Student {current_user.username} applied to join class {class_obj.id}")
        
        return new_membership
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error joining class: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="加入班级失败"
        )


@router.get("/student/classes")
def get_student_classes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    查询学生已加入的班级列表（学生端）
    
    返回学生已加入（已批准）的所有班级，包含学生数量
    """
    # 查询已批准的班级成员关系
    memberships = db.query(ClassMembership).filter(
        ClassMembership.student_id == current_user.id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).all()
    
    # 获取班级信息并添加统计数据
    result = []
    for membership in memberships:
        cls = membership.class_obj
        
        # 统计已批准的学生数量
        student_count = db.query(ClassMembership).filter(
            ClassMembership.class_id == cls.id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).count()
        
        # 获取教师信息
        teacher = db.query(User).filter(User.id == cls.teacher_id).first()
        
        result.append({
            "id": cls.id,
            "name": cls.name,
            "description": cls.description,
            "invite_code": cls.invite_code,
            "teacher_id": cls.teacher_id,
            "teacher_name": teacher.username if teacher else "未知",
            "created_at": cls.created_at,
            "student_count": student_count
        })
    
    logger.info(f"Student {current_user.username} retrieved {len(result)} classes")
    
    return {"classes": result}


@router.delete("/student/classes/{class_id}", response_model=MessageResponse)
def leave_class(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    退出班级（学生端）
    
    学生主动退出已加入的班级
    """
    # 查询成员关系
    membership = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.student_id == current_user.id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="您不在该班级中"
        )
    
    # 删除成员关系
    try:
        db.delete(membership)
        db.commit()
        
        logger.info(f"Student {current_user.username} left class {class_id}")
        
        return MessageResponse(message="已退出班级")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error leaving class: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="退出班级失败"
        )


# ============ 学生学情监控（教师端） ============

@router.get("/{class_id}/students/performance")
def get_students_performance_list(
    class_id: str,
    poetry_id: Optional[str] = Query(None, description="按诗词筛选"),
    question_type: Optional[str] = Query(None, description="按题型筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询班级所有学生的表现列表（教师端）
    
    返回班级中每个学生的测验统计数据
    
    - **poetry_id**: 按诗词筛选（可选）
    - **question_type**: 按题型筛选（可选）
    - **start_date**: 开始日期（可选）
    - **end_date**: 结束日期（可选）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 获取班级所有已批准的学生
    memberships = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).all()
    
    if not memberships:
        return {
            "class_id": class_id,
            "class_name": class_obj.name,
            "students": []
        }
    
    # 构建学生表现数据
    students_performance = []
    
    for membership in memberships:
        student = membership.student
        student_id = str(student.id)
        
        # 构建测验记录查询
        from models import Quiz, Exercise
        quiz_query = db.query(QuizRecord).filter(QuizRecord.user_id == student_id)
        
        # 应用筛选条件
        if poetry_id:
            quiz_query = quiz_query.join(Quiz).filter(Quiz.poetry_id == poetry_id)
        
        if start_date:
            quiz_query = quiz_query.filter(QuizRecord.completed_at >= start_date)
        
        if end_date:
            quiz_query = quiz_query.filter(QuizRecord.completed_at <= end_date)
        
        quiz_records = quiz_query.all()
        
        # 计算统计数据
        total_quizzes = len(quiz_records)
        total_questions = sum(r.total_questions for r in quiz_records)
        total_correct = sum(r.correct_count for r in quiz_records)
        total_score = sum(r.score for r in quiz_records)
        
        average_score = total_score / total_quizzes if total_quizzes > 0 else 0.0
        correct_rate = (total_correct / total_questions * 100) if total_questions > 0 else 0.0
        
        # 查询错题数量
        wrong_questions_query = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == student_id,
            WrongQuestion.is_mastered == False
        )
        
        if poetry_id:
            wrong_questions_query = wrong_questions_query.join(Exercise).filter(
                Exercise.poetry_id == poetry_id
            )
        
        wrong_questions_count = wrong_questions_query.count()
        
        # 最近一次测验时间
        last_quiz_time = None
        if quiz_records:
            last_quiz_time = max(r.completed_at for r in quiz_records)
        
        students_performance.append({
            "student_id": student_id,
            "username": student.username,
            "student_name": student.username,
            "student_email": student.email,
            "quiz_count": total_quizzes,
            "total_quizzes": total_quizzes,
            "avg_score": round(average_score, 2),
            "average_score": round(average_score, 2),
            "correct_rate": round(correct_rate, 2),
            "total_questions": total_questions,
            "total_correct": total_correct,
            "wrong_question_count": wrong_questions_count,
            "wrong_questions_count": wrong_questions_count,
            "last_quiz_time": last_quiz_time,
            "joined_at": membership.joined_at
        })
    
    # 按平均分降序排序
    students_performance.sort(key=lambda x: x["average_score"], reverse=True)
    
    logger.info(
        f"Teacher {current_user.username} retrieved performance list for class {class_id}, "
        f"{len(students_performance)} students"
    )
    
    return {
        "class_id": class_id,
        "class_name": class_obj.name,
        "students": students_performance
    }


@router.get("/{class_id}/students/{student_id}/performance")
def get_student_performance(
    class_id: str,
    student_id: str,
    poetry_id: Optional[str] = Query(None, description="按诗词筛选"),
    question_type: Optional[str] = Query(None, description="按题型筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询学生详细学情（教师端）
    
    返回学生的答题记录、得分和错题详情，支持多维度筛选
    
    - **poetry_id**: 按诗词筛选（可选）
    - **question_type**: 按题型筛选（可选）
    - **start_date**: 开始日期（可选）
    - **end_date**: 结束日期（可选）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 验证学生在班级中
    membership = db.query(ClassMembership).filter(
        ClassMembership.class_id == class_id,
        ClassMembership.student_id == student_id,
        ClassMembership.status == MembershipStatus.APPROVED
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="学生不在该班级中"
        )
    
    student = membership.student
    
    # 构建测验记录查询
    quiz_query = db.query(QuizRecord).filter(QuizRecord.user_id == student_id)
    
    # 应用筛选条件
    if poetry_id:
        from models import Quiz
        quiz_query = quiz_query.join(Quiz).filter(Quiz.poetry_id == poetry_id)
    
    if start_date:
        quiz_query = quiz_query.filter(QuizRecord.completed_at >= start_date)
    
    if end_date:
        quiz_query = quiz_query.filter(QuizRecord.completed_at <= end_date)
    
    quiz_records = quiz_query.order_by(QuizRecord.completed_at.desc()).all()
    
    # 构建错题查询
    wrong_query = db.query(WrongQuestion).filter(WrongQuestion.user_id == student_id)
    
    if poetry_id:
        from models import Exercise
        wrong_query = wrong_query.join(Exercise).filter(Exercise.poetry_id == poetry_id)
    
    if question_type:
        from models import Exercise
        wrong_query = wrong_query.join(Exercise).filter(Exercise.question_type == question_type)
    
    if start_date:
        wrong_query = wrong_query.filter(WrongQuestion.last_wrong_at >= start_date)
    
    if end_date:
        wrong_query = wrong_query.filter(WrongQuestion.last_wrong_at <= end_date)
    
    wrong_questions = wrong_query.filter(WrongQuestion.is_mastered == False).all()
    
    # 构建响应数据
    quiz_records_data = []
    for record in quiz_records:
        quiz = record.quiz
        poetry = quiz.poetry if quiz else None
        
        quiz_records_data.append({
            "quiz_id": str(record.quiz_id),
            "poetry_title": poetry.title if poetry else "未知",
            "poetry_author": poetry.author if poetry else "未知",
            "score": record.score,
            "total_questions": record.total_questions,
            "correct_count": record.correct_count,
            "completed_at": record.completed_at.isoformat()
        })
    
    wrong_questions_data = []
    for wq in wrong_questions:
        question = wq.question
        poetry = question.poetry if question else None
        
        wrong_questions_data.append({
            "id": str(wq.id),
            "question_id": str(wq.question_id),
            "question_text": question.question_text if question else "未知",
            "question_type": question.question_type.value if question else "未知",
            "poetry_title": poetry.title if poetry else "未知",
            "wrong_answer": wq.wrong_answer,
            "correct_answer": question.correct_answer if question else "未知",
            "ai_explanation": wq.ai_explanation,
            "wrong_count": wq.wrong_count,
            "last_wrong_at": wq.last_wrong_at.isoformat()
        })
    
    logger.info(
        f"Teacher {current_user.username} retrieved performance data for student {student_id} "
        f"in class {class_id}"
    )
    
    return {
        "student": {
            "id": str(student.id),
            "username": student.username,
            "email": student.email
        },
        "quiz_records": quiz_records_data,
        "wrong_questions": wrong_questions_data,
        "statistics": {
            "total_quizzes": len(quiz_records),
            "average_score": sum(r.score for r in quiz_records) / len(quiz_records) if quiz_records else 0.0,
            "total_wrong_questions": len(wrong_questions)
        }
    }


@router.get("/{class_id}/statistics")
def get_class_statistics(
    class_id: str,
    poetry_id: Optional[str] = Query(None, description="按诗词筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询班级整体统计数据（教师端）
    
    返回班级的平均分、正确率等统计指标，支持筛选
    
    - **poetry_id**: 按诗词筛选（可选）
    - **start_date**: 开始日期（可选）
    - **end_date**: 结束日期（可选）
    """
    # 验证班级存在且属于当前教师
    class_obj = db.query(Class).filter(Class.id == class_id).first()
    
    if not class_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="班级不存在"
        )
    
    check_resource_ownership(class_obj.teacher_id, current_user)
    
    # 获取班级所有学生ID
    student_ids = [
        m.student_id for m in db.query(ClassMembership).filter(
            ClassMembership.class_id == class_id,
            ClassMembership.status == MembershipStatus.APPROVED
        ).all()
    ]
    
    if not student_ids:
        return {
            "class_id": class_id,
            "class_name": class_obj.name,
            "student_count": 0,
            "statistics": {
                "total_quizzes": 0,
                "average_score": 0.0,
                "average_correct_rate": 0.0,
                "total_questions_answered": 0,
                "total_correct_answers": 0
            }
        }
    
    # 构建查询
    from models import Quiz
    quiz_query = db.query(QuizRecord).filter(QuizRecord.user_id.in_(student_ids))
    
    if poetry_id:
        quiz_query = quiz_query.join(Quiz).filter(Quiz.poetry_id == poetry_id)
    
    if start_date:
        quiz_query = quiz_query.filter(QuizRecord.completed_at >= start_date)
    
    if end_date:
        quiz_query = quiz_query.filter(QuizRecord.completed_at <= end_date)
    
    quiz_records = quiz_query.all()
    
    # 计算统计数据
    total_quizzes = len(quiz_records)
    total_questions = sum(r.total_questions for r in quiz_records)
    total_correct = sum(r.correct_count for r in quiz_records)
    total_score = sum(r.score for r in quiz_records)
    
    average_score = total_score / total_quizzes if total_quizzes > 0 else 0.0
    average_correct_rate = (total_correct / total_questions * 100) if total_questions > 0 else 0.0
    
    # 查询错题总数
    from models import Exercise
    wrong_query = db.query(WrongQuestion).filter(
        WrongQuestion.user_id.in_(student_ids),
        WrongQuestion.is_mastered == False
    )
    
    if poetry_id:
        wrong_query = wrong_query.join(Exercise).filter(Exercise.poetry_id == poetry_id)
    
    if start_date:
        wrong_query = wrong_query.filter(WrongQuestion.last_wrong_at >= start_date)
    
    if end_date:
        wrong_query = wrong_query.filter(WrongQuestion.last_wrong_at <= end_date)
    
    total_wrong_questions = wrong_query.count()
    
    logger.info(f"Teacher {current_user.username} retrieved statistics for class {class_id}")
    
    return {
        "class_id": class_id,
        "class_name": class_obj.name,
        "student_count": len(student_ids),
        "statistics": {
            "total_quizzes": total_quizzes,
            "average_score": round(average_score, 2),
            "average_correct_rate": round(average_correct_rate, 2),
            "total_questions_answered": total_questions,
            "total_correct_answers": total_correct,
            "total_wrong_questions": total_wrong_questions
        }
    }


# ============ 别名路由（兼容前端） ============

@router.get("/{class_id}/stats")
def get_class_stats(
    class_id: str,
    poetry_id: Optional[str] = Query(None, description="按诗词筛选"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    """
    查询班级整体统计数据（别名路由）
    
    这是 /statistics 接口的别名，用于兼容前端调用
    """
    return get_class_statistics(
        class_id=class_id,
        poetry_id=poetry_id,
        start_date=start_date,
        end_date=end_date,
        current_user=current_user,
        db=db
    )
