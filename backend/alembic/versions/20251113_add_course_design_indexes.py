"""Add indexes to course_designs table for search and filtering optimization

Revision ID: add_course_design_indexes
Revises: 20251113_add_syllabus_quiz_fields
Create Date: 2025-11-13 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_course_design_indexes'
down_revision = 'add_syllabus_quiz_fields'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    添加课程设计表的索引以优化搜索和筛选性能
    
    索引说明：
    - idx_course_designs_theme: 主题字段索引，用于主题搜索
    - idx_course_designs_grade_level: 年级字段索引，用于年级筛选
    - idx_course_designs_created_at: 创建时间字段索引，用于时间排序
    - idx_course_designs_user_id: 用户ID字段索引，用于用户筛选（如果不存在）
    """
    # 添加主题索引（用于搜索）
    op.create_index(
        'idx_course_designs_theme',
        'course_designs',
        ['theme'],
        unique=False
    )
    
    # 添加年级索引（用于筛选）
    op.create_index(
        'idx_course_designs_grade_level',
        'course_designs',
        ['grade_level'],
        unique=False
    )
    
    # 添加创建时间索引（用于排序）
    op.create_index(
        'idx_course_designs_created_at',
        'course_designs',
        ['created_at'],
        unique=False
    )
    
    # 添加用户ID索引（如果不存在）
    # 注意：如果该索引已存在，这个操作可能会失败，可以根据实际情况调整
    try:
        op.create_index(
            'idx_course_designs_user_id',
            'course_designs',
            ['user_id'],
            unique=False
        )
    except Exception:
        # 索引可能已存在，忽略错误
        pass
    
    # 添加复合索引以优化常见查询模式（用户ID + 创建时间）
    op.create_index(
        'idx_course_designs_user_created',
        'course_designs',
        ['user_id', 'created_at'],
        unique=False
    )
    
    # 添加复合索引以优化筛选查询（用户ID + 年级）
    op.create_index(
        'idx_course_designs_user_grade',
        'course_designs',
        ['user_id', 'grade_level'],
        unique=False
    )


def downgrade() -> None:
    """
    移除课程设计表的索引
    """
    # 移除复合索引
    op.drop_index('idx_course_designs_user_grade', table_name='course_designs')
    op.drop_index('idx_course_designs_user_created', table_name='course_designs')
    
    # 移除单列索引
    try:
        op.drop_index('idx_course_designs_user_id', table_name='course_designs')
    except Exception:
        # 索引可能不存在，忽略错误
        pass
    
    op.drop_index('idx_course_designs_created_at', table_name='course_designs')
    op.drop_index('idx_course_designs_grade_level', table_name='course_designs')
    op.drop_index('idx_course_designs_theme', table_name='course_designs')
