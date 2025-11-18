"""add syllabus original_content and quiz management fields

Revision ID: add_syllabus_quiz_fields
Revises: add_public_poetry_fields
Create Date: 2025-11-13

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_syllabus_quiz_fields'
down_revision = 'add_public_poetry_fields'
branch_labels = None
depends_on = None


def upgrade():
    """Add new fields to syllabi and quizzes tables"""
    
    # Add original_content field to syllabi table
    op.add_column('syllabi', sa.Column('original_content', sa.Text(), nullable=True))
    
    # Add description, status, and published_at fields to quizzes table
    op.add_column('quizzes', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('quizzes', sa.Column('status', sa.String(length=20), nullable=True))
    op.add_column('quizzes', sa.Column('published_at', sa.DateTime(timezone=True), nullable=True))
    
    # Set default status for existing quizzes
    op.execute("UPDATE quizzes SET status = 'draft' WHERE status IS NULL")
    
    # Make status NOT NULL with default value
    op.alter_column('quizzes', 'status', nullable=False, server_default='draft')
    
    # Create index for quiz status field for better query performance
    op.create_index(op.f('ix_quizzes_status'), 'quizzes', ['status'], unique=False)


def downgrade():
    """Remove fields from syllabi and quizzes tables"""
    
    # Drop index
    op.drop_index(op.f('ix_quizzes_status'), table_name='quizzes')
    
    # Drop columns from quizzes table
    op.drop_column('quizzes', 'published_at')
    op.drop_column('quizzes', 'status')
    op.drop_column('quizzes', 'description')
    
    # Drop column from syllabi table
    op.drop_column('syllabi', 'original_content')
