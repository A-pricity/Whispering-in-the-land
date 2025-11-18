"""Update API key enums to use uppercase names

Revision ID: update_api_key_enums
Revises: 
Create Date: 2025-11-13 20:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'update_api_key_enums'
down_revision = 'add_syllabus_quiz_fields'
branch_labels = None
depends_on = None


def upgrade():
    """
    更新 ServiceProvider 和 FunctionType 枚举类型，使用大写名称
    """
    # 1. 创建新的枚举类型（使用大写名称）
    op.execute("""
        CREATE TYPE serviceprovider_new AS ENUM ('MODELSCOPE', 'ZHIPU', 'OPENAI');
    """)
    
    op.execute("""
        CREATE TYPE functiontype_new AS ENUM ('TEXT_GENERATION', 'IMAGE_GENERATION', 'SPEECH_SYNTHESIS', 'SPEECH_RECOGNITION');
    """)
    
    # 2. 更新 api_keys 表，将小写值转换为大写
    op.execute("""
        ALTER TABLE api_keys 
        ALTER COLUMN provider TYPE serviceprovider_new 
        USING (CASE 
            WHEN provider::text = 'modelscope' THEN 'MODELSCOPE'::serviceprovider_new
            WHEN provider::text = 'zhipu' THEN 'ZHIPU'::serviceprovider_new
            WHEN provider::text = 'openai' THEN 'OPENAI'::serviceprovider_new
            ELSE provider::text::serviceprovider_new
        END);
    """)
    
    op.execute("""
        ALTER TABLE api_keys 
        ALTER COLUMN function_type TYPE functiontype_new 
        USING (CASE 
            WHEN function_type::text = 'text_generation' THEN 'TEXT_GENERATION'::functiontype_new
            WHEN function_type::text = 'image_generation' THEN 'IMAGE_GENERATION'::functiontype_new
            WHEN function_type::text = 'speech_synthesis' THEN 'SPEECH_SYNTHESIS'::functiontype_new
            WHEN function_type::text = 'speech_recognition' THEN 'SPEECH_RECOGNITION'::functiontype_new
            ELSE function_type::text::functiontype_new
        END);
    """)
    
    # 3. 删除旧的枚举类型
    op.execute("DROP TYPE IF EXISTS serviceprovider CASCADE;")
    op.execute("DROP TYPE IF EXISTS functiontype CASCADE;")
    
    # 4. 重命名新的枚举类型
    op.execute("ALTER TYPE serviceprovider_new RENAME TO serviceprovider;")
    op.execute("ALTER TYPE functiontype_new RENAME TO functiontype;")


def downgrade():
    """
    回滚到小写值的枚举类型
    """
    # 1. 创建旧的枚举类型（使用小写值）
    op.execute("""
        CREATE TYPE serviceprovider_old AS ENUM ('modelscope', 'zhipu', 'openai');
    """)
    
    op.execute("""
        CREATE TYPE functiontype_old AS ENUM ('text_generation', 'image_generation', 'speech_synthesis', 'speech_recognition');
    """)
    
    # 2. 更新 api_keys 表，将大写值转换为小写
    op.execute("""
        ALTER TABLE api_keys 
        ALTER COLUMN provider TYPE serviceprovider_old 
        USING (CASE 
            WHEN provider::text = 'MODELSCOPE' THEN 'modelscope'::serviceprovider_old
            WHEN provider::text = 'ZHIPU' THEN 'zhipu'::serviceprovider_old
            WHEN provider::text = 'OPENAI' THEN 'openai'::serviceprovider_old
            ELSE provider::text::serviceprovider_old
        END);
    """)
    
    op.execute("""
        ALTER TABLE api_keys 
        ALTER COLUMN function_type TYPE functiontype_old 
        USING (CASE 
            WHEN function_type::text = 'TEXT_GENERATION' THEN 'text_generation'::functiontype_old
            WHEN function_type::text = 'IMAGE_GENERATION' THEN 'image_generation'::functiontype_old
            WHEN function_type::text = 'SPEECH_SYNTHESIS' THEN 'speech_synthesis'::functiontype_old
            WHEN function_type::text = 'SPEECH_RECOGNITION' THEN 'speech_recognition'::functiontype_old
            ELSE function_type::text::functiontype_old
        END);
    """)
    
    # 3. 删除新的枚举类型
    op.execute("DROP TYPE IF EXISTS serviceprovider CASCADE;")
    op.execute("DROP TYPE IF EXISTS functiontype CASCADE;")
    
    # 4. 重命名旧的枚举类型
    op.execute("ALTER TYPE serviceprovider_old RENAME TO serviceprovider;")
    op.execute("ALTER TYPE functiontype_old RENAME TO functiontype;")
