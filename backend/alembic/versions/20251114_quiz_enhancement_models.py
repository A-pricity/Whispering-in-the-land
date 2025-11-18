"""quiz enhancement - add quiz_type, scores, poetry associations

Revision ID: quiz_enhancement_models
Revises: add_syllabus_quiz_fields
Create Date: 2025-11-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = 'quiz_enhancement_models'
down_revision = 'add_syllabus_quiz_fields'
branch_labels = None
depends_on = None


def upgrade():
    """Add quiz enhancement fields and tables"""
    
    # 1. Create quiz_poetry intermediate table for many-to-many relationship
    op.create_table(
        'quiz_poetry',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('quiz_id', UUID(as_uuid=True), nullable=False),
        sa.Column('poetry_id', UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['quiz_id'], ['quizzes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['poetry_id'], ['poetry.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for quiz_poetry table
    op.create_index('ix_quiz_poetry_quiz_id', 'quiz_poetry', ['quiz_id'])
    op.create_index('ix_quiz_poetry_poetry_id', 'quiz_poetry', ['poetry_id'])
    
    # Create unique constraint to prevent duplicate associations
    op.create_unique_constraint('uq_quiz_poetry', 'quiz_poetry', ['quiz_id', 'poetry_id'])
    
    # 2. Add new fields to quizzes table
    op.add_column('quizzes', sa.Column('quiz_type', sa.String(length=20), nullable=True))
    op.add_column('quizzes', sa.Column('total_score', sa.Integer(), nullable=True))
    op.add_column('quizzes', sa.Column('pass_score', sa.Integer(), nullable=True))
    
    # Set default values for existing quizzes
    op.execute("UPDATE quizzes SET quiz_type = 'single' WHERE quiz_type IS NULL")
    op.execute("UPDATE quizzes SET total_score = 100 WHERE total_score IS NULL")
    
    # Make quiz_type NOT NULL with default value
    op.alter_column('quizzes', 'quiz_type', nullable=False, server_default='single')
    
    # Make total_score NOT NULL with default value
    op.alter_column('quizzes', 'total_score', nullable=False, server_default='100')
    
    # Make poetry_id nullable (for comprehensive quizzes)
    op.alter_column('quizzes', 'poetry_id', nullable=True)
    
    # Create index for quiz_type field
    op.create_index('ix_quizzes_quiz_type', 'quizzes', ['quiz_type'])
    
    # 3. Add new fields to quiz_questions table
    op.add_column('quiz_questions', sa.Column('poetry_id', UUID(as_uuid=True), nullable=True))
    op.add_column('quiz_questions', sa.Column('source_exercise_id', UUID(as_uuid=True), nullable=True))
    
    # Add foreign key constraints
    op.create_foreign_key(
        'fk_quiz_questions_poetry_id',
        'quiz_questions', 'poetry',
        ['poetry_id'], ['id']
    )
    op.create_foreign_key(
        'fk_quiz_questions_source_exercise_id',
        'quiz_questions', 'exercises',
        ['source_exercise_id'], ['id']
    )
    
    # Create indexes for new fields
    op.create_index('ix_quiz_questions_poetry_id', 'quiz_questions', ['poetry_id'])
    op.create_index('ix_quiz_questions_source_exercise_id', 'quiz_questions', ['source_exercise_id'])
    
    # Set default value for order field if not already set
    op.execute("UPDATE quiz_questions SET \"order\" = 0 WHERE \"order\" IS NULL")


def downgrade():
    """Remove quiz enhancement fields and tables"""
    
    # Drop indexes from quiz_questions
    op.drop_index('ix_quiz_questions_source_exercise_id', table_name='quiz_questions')
    op.drop_index('ix_quiz_questions_poetry_id', table_name='quiz_questions')
    
    # Drop foreign key constraints from quiz_questions
    op.drop_constraint('fk_quiz_questions_source_exercise_id', 'quiz_questions', type_='foreignkey')
    op.drop_constraint('fk_quiz_questions_poetry_id', 'quiz_questions', type_='foreignkey')
    
    # Drop columns from quiz_questions
    op.drop_column('quiz_questions', 'source_exercise_id')
    op.drop_column('quiz_questions', 'poetry_id')
    
    # Drop index from quizzes
    op.drop_index('ix_quizzes_quiz_type', table_name='quizzes')
    
    # Restore poetry_id to NOT NULL (need to ensure all quizzes have a poetry_id first)
    op.execute("UPDATE quizzes SET poetry_id = (SELECT id FROM poetry LIMIT 1) WHERE poetry_id IS NULL")
    op.alter_column('quizzes', 'poetry_id', nullable=False)
    
    # Drop columns from quizzes
    op.drop_column('quizzes', 'pass_score')
    op.drop_column('quizzes', 'total_score')
    op.drop_column('quizzes', 'quiz_type')
    
    # Drop quiz_poetry table
    op.drop_constraint('uq_quiz_poetry', 'quiz_poetry', type_='unique')
    op.drop_index('ix_quiz_poetry_poetry_id', table_name='quiz_poetry')
    op.drop_index('ix_quiz_poetry_quiz_id', table_name='quiz_poetry')
    op.drop_table('quiz_poetry')
