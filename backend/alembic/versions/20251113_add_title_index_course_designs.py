"""Add title index to course_designs table for improved search performance

Revision ID: add_title_index_course_designs
Revises: add_course_design_indexes
Create Date: 2025-11-13 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_title_index_course_designs'
down_revision = 'update_api_key_enums'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    添加课程设计表的标题索引以优化搜索性能
    
    索引说明：
    - idx_course_designs_title: 标题字段索引，用于标题搜索和排序
    """
    # 添加标题索引（用于搜索和排序）
    op.create_index(
        'idx_course_designs_title',
        'course_designs',
        ['title'],
        unique=False
    )


def downgrade() -> None:
    """
    移除课程设计表的标题索引
    """
    op.drop_index('idx_course_designs_title', table_name='course_designs')
