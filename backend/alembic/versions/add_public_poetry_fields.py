"""add public poetry fields

Revision ID: add_public_poetry_fields
Revises: 4943925df691
Create Date: 2025-01-11

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_public_poetry_fields'
down_revision = '4943925df691'  # 依赖于初始迁移
branch_labels = None
depends_on = None


def upgrade():
    # 添加新字段
    op.add_column('poetry', sa.Column('semester', sa.String(length=20), nullable=True))
    op.add_column('poetry', sa.Column('unit', sa.String(length=100), nullable=True))
    op.add_column('poetry', sa.Column('is_public', sa.Boolean(), nullable=True))
    
    # 创建索引
    op.create_index(op.f('ix_poetry_is_public'), 'poetry', ['is_public'], unique=False)
    
    # 设置默认值
    op.execute("UPDATE poetry SET is_public = false WHERE is_public IS NULL")
    
    # 修改为 NOT NULL
    op.alter_column('poetry', 'is_public', nullable=False, server_default=sa.false())


def downgrade():
    # 删除索引
    op.drop_index(op.f('ix_poetry_is_public'), table_name='poetry')
    
    # 删除字段
    op.drop_column('poetry', 'is_public')
    op.drop_column('poetry', 'unit')
    op.drop_column('poetry', 'semester')
