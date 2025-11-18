"""add poetry image generation models

Revision ID: add_poetry_image_generation
Revises: quiz_enhancement_models
Create Date: 2025-11-15

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, ENUM
import uuid


# revision identifiers, used by Alembic.
revision = 'add_poetry_image_generation'
down_revision = 'quiz_enhancement_models'
branch_labels = None
depends_on = None


def upgrade():
    """Add poetry image generation tables and enums"""
    
    # 1. Create enum types (with IF NOT EXISTS check)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE imagestyle AS ENUM (
                'ink_wash',
                'gongbi',
                'oil_painting',
                'modern_illustration',
                'watercolor'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE imagesize AS ENUM (
                '1024x1024',
                '1792x1024',
                '1024x1792'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE imagequality AS ENUM (
                'standard',
                'hd'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE imagegenerationtype AS ENUM (
                'teacher_teaching',
                'student_creative',
                'knowledge_fusion'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE regenerationmode AS ENUM (
                'full',
                'refine',
                'inpaint'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE refinementtype AS ENUM (
                'adjust_color',
                'adjust_composition',
                'adjust_detail',
                'adjust_lighting',
                'adjust_atmosphere'
            );
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    # 2. Create poetry_images table
    op.create_table(
        'poetry_images',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('poetry_id', UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', UUID(as_uuid=True), nullable=False),
        
        # 图像信息
        sa.Column('image_url', sa.String(500), nullable=False),
        sa.Column('image_path', sa.String(500), nullable=True),
        
        # 生成参数
        sa.Column('generation_type', ENUM('teacher_teaching', 'student_creative', 'knowledge_fusion', name='imagegenerationtype', create_type=False), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('user_description', sa.Text(), nullable=True),
        sa.Column('style', ENUM('ink_wash', 'gongbi', 'oil_painting', 'modern_illustration', 'watercolor', name='imagestyle', create_type=False), nullable=False),
        sa.Column('size', ENUM('1024x1024', '1792x1024', '1024x1792', name='imagesize', create_type=False), nullable=False),
        sa.Column('quality', ENUM('standard', 'hd', name='imagequality', create_type=False), nullable=False),
        
        # 知识融合信息
        sa.Column('knowledge_points', sa.JSON(), nullable=True),
        
        # 服务商信息
        sa.Column('provider', ENUM('modelscope', 'zhipu', 'openai', name='serviceprovider', create_type=False), nullable=False),
        sa.Column('model_name', sa.String(100), nullable=True),
        
        # 版本管理
        sa.Column('parent_image_id', UUID(as_uuid=True), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, default=1),
        sa.Column('adjustment_instruction', sa.Text(), nullable=True),
        
        # 再生成模式
        sa.Column('regeneration_mode', ENUM('full', 'refine', 'inpaint', name='regenerationmode', create_type=False), nullable=True),
        sa.Column('refinement_type', ENUM('adjust_color', 'adjust_composition', 'adjust_detail', 'adjust_lighting', 'adjust_atmosphere', name='refinementtype', create_type=False), nullable=True),
        sa.Column('refinement_strength', sa.Float(), nullable=True),
        
        # 局部重绘信息
        sa.Column('inpaint_mask_path', sa.String(500), nullable=True),
        sa.Column('inpaint_coordinates', sa.JSON(), nullable=True),
        
        # 分享与可见性
        sa.Column('is_shared_to_class', sa.Boolean(), nullable=False, default=False),
        sa.Column('class_id', UUID(as_uuid=True), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=False, default=False),
        
        # 统计信息
        sa.Column('generation_time', sa.Float(), nullable=True),
        sa.Column('view_count', sa.Integer(), nullable=False, default=0),
        
        # 审核状态
        sa.Column('is_approved', sa.Boolean(), nullable=False, default=True),
        sa.Column('moderation_result', sa.JSON(), nullable=True),
        
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()),
        
        # Foreign keys
        sa.ForeignKeyConstraint(['poetry_id'], ['poetry.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_image_id'], ['poetry_images.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['class_id'], ['classes.id'], ondelete='SET NULL'),
    )
    
    # Create indexes for poetry_images
    op.create_index('ix_poetry_images_poetry_id', 'poetry_images', ['poetry_id'])
    op.create_index('ix_poetry_images_user_id', 'poetry_images', ['user_id'])
    op.create_index('ix_poetry_images_generation_type', 'poetry_images', ['generation_type'])
    op.create_index('ix_poetry_images_parent_image_id', 'poetry_images', ['parent_image_id'])
    op.create_index('ix_poetry_images_is_shared_to_class', 'poetry_images', ['is_shared_to_class'])
    op.create_index('ix_poetry_images_class_id', 'poetry_images', ['class_id'])
    op.create_index('ix_poetry_images_is_public', 'poetry_images', ['is_public'])
    op.create_index('ix_poetry_images_created_at', 'poetry_images', ['created_at'])
    
    # Composite indexes for common queries
    op.create_index('ix_poetry_images_user_poetry', 'poetry_images', ['user_id', 'poetry_id'])
    op.create_index('ix_poetry_images_user_type', 'poetry_images', ['user_id', 'generation_type'])
    
    # 3. Create image_generation_tasks table
    op.create_table(
        'image_generation_tasks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', UUID(as_uuid=True), nullable=False),
        sa.Column('poetry_id', UUID(as_uuid=True), nullable=False),
        
        # 任务信息
        sa.Column('celery_task_id', sa.String(255), nullable=False, unique=True),
        sa.Column('status', ENUM('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED', name='taskstatus', create_type=False), nullable=False, server_default='PENDING'),
        
        # 生成参数
        sa.Column('generation_type', ENUM('teacher_teaching', 'student_creative', 'knowledge_fusion', name='imagegenerationtype', create_type=False), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('user_description', sa.Text(), nullable=True),
        sa.Column('style', ENUM('ink_wash', 'gongbi', 'oil_painting', 'modern_illustration', 'watercolor', name='imagestyle', create_type=False), nullable=False),
        sa.Column('size', ENUM('1024x1024', '1792x1024', '1024x1792', name='imagesize', create_type=False), nullable=False),
        sa.Column('quality', ENUM('standard', 'hd', name='imagequality', create_type=False), nullable=False),
        sa.Column('knowledge_points', sa.JSON(), nullable=True),
        
        # 服务商信息
        sa.Column('provider', ENUM('modelscope', 'zhipu', 'openai', name='serviceprovider', create_type=False), nullable=False),
        
        # 结果信息
        sa.Column('result_image_id', UUID(as_uuid=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        
        # 时间统计
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        
        # Foreign keys
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['poetry_id'], ['poetry.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['result_image_id'], ['poetry_images.id'], ondelete='SET NULL'),
    )
    
    # Create indexes for image_generation_tasks
    op.create_index('ix_image_generation_tasks_user_id', 'image_generation_tasks', ['user_id'])
    op.create_index('ix_image_generation_tasks_poetry_id', 'image_generation_tasks', ['poetry_id'])
    op.create_index('ix_image_generation_tasks_celery_task_id', 'image_generation_tasks', ['celery_task_id'])
    op.create_index('ix_image_generation_tasks_status', 'image_generation_tasks', ['status'])
    op.create_index('ix_image_generation_tasks_result_image_id', 'image_generation_tasks', ['result_image_id'])
    op.create_index('ix_image_generation_tasks_created_at', 'image_generation_tasks', ['created_at'])
    
    # Composite indexes for common queries
    op.create_index('ix_image_generation_tasks_user_status', 'image_generation_tasks', ['user_id', 'status'])


def downgrade():
    """Remove poetry image generation tables and enums"""
    
    # Drop indexes from image_generation_tasks
    op.drop_index('ix_image_generation_tasks_user_status', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_created_at', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_result_image_id', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_status', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_celery_task_id', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_poetry_id', table_name='image_generation_tasks')
    op.drop_index('ix_image_generation_tasks_user_id', table_name='image_generation_tasks')
    
    # Drop image_generation_tasks table
    op.drop_table('image_generation_tasks')
    
    # Drop indexes from poetry_images
    op.drop_index('ix_poetry_images_user_type', table_name='poetry_images')
    op.drop_index('ix_poetry_images_user_poetry', table_name='poetry_images')
    op.drop_index('ix_poetry_images_created_at', table_name='poetry_images')
    op.drop_index('ix_poetry_images_is_public', table_name='poetry_images')
    op.drop_index('ix_poetry_images_class_id', table_name='poetry_images')
    op.drop_index('ix_poetry_images_is_shared_to_class', table_name='poetry_images')
    op.drop_index('ix_poetry_images_parent_image_id', table_name='poetry_images')
    op.drop_index('ix_poetry_images_generation_type', table_name='poetry_images')
    op.drop_index('ix_poetry_images_user_id', table_name='poetry_images')
    op.drop_index('ix_poetry_images_poetry_id', table_name='poetry_images')
    
    # Drop poetry_images table
    op.drop_table('poetry_images')
    
    # Drop enum types
    op.execute('DROP TYPE refinementtype')
    op.execute('DROP TYPE regenerationmode')
    op.execute('DROP TYPE imagegenerationtype')
    op.execute('DROP TYPE imagequality')
    op.execute('DROP TYPE imagesize')
    op.execute('DROP TYPE imagestyle')
