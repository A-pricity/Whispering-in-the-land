"""Allow null celery_task_id in image_generation_tasks

Revision ID: allow_null_celery_task_id
Revises: update_api_key_enums
Create Date: 2025-11-15 17:17:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'allow_null_celery_task_id'
down_revision = 'update_api_key_enums'
branch_labels = None
depends_on = None


def upgrade():
    """
    允许 image_generation_tasks 表的 celery_task_id 字段为 NULL
    """
    op.alter_column('image_generation_tasks', 'celery_task_id',
                    existing_type=sa.String(),
                    nullable=True)


def downgrade():
    """
    恢复 celery_task_id 字段为 NOT NULL
    """
    op.alter_column('image_generation_tasks', 'celery_task_id',
                    existing_type=sa.String(),
                    nullable=False)
