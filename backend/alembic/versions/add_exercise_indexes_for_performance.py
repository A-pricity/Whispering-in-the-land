"""add exercise indexes for performance

Revision ID: add_exercise_indexes
Revises: 
Create Date: 2024-11-14

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_exercise_indexes'
down_revision = None  # Update this to your latest migration
branch_labels = None
depends_on = None


def upgrade():
    """
    添加练习题表的性能优化索引
    
    优化点：
    1. 为 poetry_id 添加索引，优化按诗词查询
    2. 为 user_id + created_at 添加复合索引，优化用户练习题列表查询
    3. 为 question_type 添加索引，优化按题型筛选
    4. 为 difficulty 添加索引，优化按难度筛选
    """
    # 为 exercises 表添加索引
    op.create_index(
        'idx_exercises_poetry_id',
        'exercises',
        ['poetry_id'],
        unique=False
    )
    
    op.create_index(
        'idx_exercises_user_created',
        'exercises',
        ['user_id', 'created_at'],
        unique=False
    )
    
    op.create_index(
        'idx_exercises_question_type',
        'exercises',
        ['question_type'],
        unique=False
    )
    
    op.create_index(
        'idx_exercises_difficulty',
        'exercises',
        ['difficulty'],
        unique=False
    )
    
    # 为 questions 表添加索引（如果存在）
    op.create_index(
        'idx_questions_quiz_id',
        'questions',
        ['quiz_id'],
        unique=False
    )
    
    op.create_index(
        'idx_questions_poetry_id',
        'questions',
        ['poetry_id'],
        unique=False
    )
    
    op.create_index(
        'idx_questions_order',
        'questions',
        ['quiz_id', 'order'],
        unique=False
    )


def downgrade():
    """移除索引"""
    op.drop_index('idx_exercises_poetry_id', table_name='exercises')
    op.drop_index('idx_exercises_user_created', table_name='exercises')
    op.drop_index('idx_exercises_question_type', table_name='exercises')
    op.drop_index('idx_exercises_difficulty', table_name='exercises')
    
    op.drop_index('idx_questions_quiz_id', table_name='questions')
    op.drop_index('idx_questions_poetry_id', table_name='questions')
    op.drop_index('idx_questions_order', table_name='questions')
