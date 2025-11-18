"""
数据库优化模块

验证和创建数据库索引，提供查询优化工具
"""
from sqlalchemy import text, inspect
from sqlalchemy.orm import Session
from database import engine, SessionLocal
import logging

logger = logging.getLogger(__name__)


class DatabaseOptimizer:
    """数据库优化器"""
    
    def __init__(self, db: Session = None):
        self.db = db or SessionLocal()
        self.inspector = inspect(engine)
    
    def verify_indexes(self) -> dict:
        """
        验证数据库索引是否正确创建
        
        Returns:
            dict: 索引验证结果
        """
        logger.info("Starting index verification...")
        
        # 定义期望的索引（表名 -> 列名列表）
        expected_indexes = {
            "users": ["username", "email", "role"],
            "classes": ["teacher_id", "invite_code"],
            "class_memberships": ["class_id", "student_id", "status"],
            "api_keys": ["user_id", "provider", "function_type", "is_active"],
            "syllabi": ["user_id"],
            "poetry": ["title", "user_id", "grade_level"],
            "teaching_materials": ["poetry_id", "user_id"],
            "exercises": ["poetry_id", "question_type", "user_id"],
            "quizzes": ["user_id", "poetry_id"],
            "quiz_questions": ["quiz_id", "exercise_id"],
            "quiz_records": ["user_id", "quiz_id", "completed_at"],
            "quiz_answers": ["quiz_record_id", "question_id"],
            "wrong_questions": ["user_id", "question_id", "is_mastered"],
            "user_achievements": ["user_id", "achievement_id"],
            "ai_tasks": ["user_id", "status"]
        }
        
        results = {
            "verified": [],
            "missing": [],
            "extra": []
        }
        
        for table_name, expected_columns in expected_indexes.items():
            try:
                # 获取表的所有索引
                indexes = self.inspector.get_indexes(table_name)
                
                # 提取索引列名
                indexed_columns = set()
                for idx in indexes:
                    # 单列索引
                    if len(idx['column_names']) == 1:
                        indexed_columns.add(idx['column_names'][0])
                
                # 检查期望的索引
                for col in expected_columns:
                    if col in indexed_columns:
                        results["verified"].append(f"{table_name}.{col}")
                    else:
                        results["missing"].append(f"{table_name}.{col}")
                        logger.warning(f"Missing index on {table_name}.{col}")
                
            except Exception as e:
                logger.error(f"Error checking indexes for table {table_name}: {e}")
        
        logger.info(
            f"Index verification complete: "
            f"{len(results['verified'])} verified, "
            f"{len(results['missing'])} missing"
        )
        
        return results
    
    def create_missing_indexes(self) -> list:
        """
        创建缺失的索引
        
        Returns:
            list: 创建的索引列表
        """
        logger.info("Creating missing indexes...")
        
        # 定义需要创建的索引（如果不存在）
        index_definitions = [
            # 用户表索引
            "CREATE INDEX IF NOT EXISTS idx_user_username ON users(username)",
            "CREATE INDEX IF NOT EXISTS idx_user_email ON users(email)",
            "CREATE INDEX IF NOT EXISTS idx_user_role ON users(role)",
            
            # 班级表索引
            "CREATE INDEX IF NOT EXISTS idx_class_teacher ON classes(teacher_id)",
            "CREATE INDEX IF NOT EXISTS idx_class_invite_code ON classes(invite_code)",
            
            # 班级成员表索引
            "CREATE INDEX IF NOT EXISTS idx_membership_class ON class_memberships(class_id)",
            "CREATE INDEX IF NOT EXISTS idx_membership_student ON class_memberships(student_id)",
            "CREATE INDEX IF NOT EXISTS idx_membership_status ON class_memberships(status)",
            
            # API密钥表索引
            "CREATE INDEX IF NOT EXISTS idx_apikey_user ON api_keys(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_apikey_provider ON api_keys(provider)",
            "CREATE INDEX IF NOT EXISTS idx_apikey_function ON api_keys(function_type)",
            "CREATE INDEX IF NOT EXISTS idx_apikey_active ON api_keys(is_active)",
            
            # 大纲表索引
            "CREATE INDEX IF NOT EXISTS idx_syllabus_user ON syllabi(user_id)",
            
            # 诗词表索引
            "CREATE INDEX IF NOT EXISTS idx_poetry_user ON poetry(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_poetry_grade ON poetry(grade_level)",
            "CREATE INDEX IF NOT EXISTS idx_poetry_title ON poetry(title)",
            
            # 教学材料表索引
            "CREATE INDEX IF NOT EXISTS idx_material_poetry ON teaching_materials(poetry_id)",
            "CREATE INDEX IF NOT EXISTS idx_material_user ON teaching_materials(user_id)",
            
            # 练习题表索引
            "CREATE INDEX IF NOT EXISTS idx_exercise_poetry ON exercises(poetry_id)",
            "CREATE INDEX IF NOT EXISTS idx_exercise_type ON exercises(question_type)",
            "CREATE INDEX IF NOT EXISTS idx_exercise_user ON exercises(user_id)",
            
            # 测验表索引
            "CREATE INDEX IF NOT EXISTS idx_quiz_user ON quizzes(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_quiz_poetry ON quizzes(poetry_id)",
            
            # 测验题目表索引
            "CREATE INDEX IF NOT EXISTS idx_quiz_question_quiz ON quiz_questions(quiz_id)",
            "CREATE INDEX IF NOT EXISTS idx_quiz_question_exercise ON quiz_questions(exercise_id)",
            
            # 测验记录表索引
            "CREATE INDEX IF NOT EXISTS idx_quiz_record_user ON quiz_records(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_quiz_record_quiz ON quiz_records(quiz_id)",
            "CREATE INDEX IF NOT EXISTS idx_quiz_record_completed ON quiz_records(completed_at)",
            
            # 测验答案表索引
            "CREATE INDEX IF NOT EXISTS idx_quiz_answer_record ON quiz_answers(quiz_record_id)",
            "CREATE INDEX IF NOT EXISTS idx_quiz_answer_question ON quiz_answers(question_id)",
            
            # 错题表索引
            "CREATE INDEX IF NOT EXISTS idx_wrong_question_user ON wrong_questions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_wrong_question_question ON wrong_questions(question_id)",
            "CREATE INDEX IF NOT EXISTS idx_wrong_question_mastered ON wrong_questions(is_mastered)",
            
            # 用户成就表索引
            "CREATE INDEX IF NOT EXISTS idx_user_achievement_user ON user_achievements(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_achievement_achievement ON user_achievements(achievement_id)",
            
            # AI任务表索引
            "CREATE INDEX IF NOT EXISTS idx_ai_task_user ON ai_tasks(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_ai_task_status ON ai_tasks(status)",
        ]
        
        created_indexes = []
        
        with engine.connect() as conn:
            for index_sql in index_definitions:
                try:
                    conn.execute(text(index_sql))
                    conn.commit()
                    index_name = index_sql.split("idx_")[1].split(" ")[0] if "idx_" in index_sql else "unknown"
                    created_indexes.append(index_name)
                    logger.info(f"Created index: {index_name}")
                except Exception as e:
                    logger.error(f"Error creating index: {e}")
        
        logger.info(f"Created {len(created_indexes)} indexes")
        return created_indexes
    
    def analyze_tables(self) -> dict:
        """
        分析表统计信息（PostgreSQL ANALYZE）
        
        Returns:
            dict: 分析结果
        """
        logger.info("Analyzing tables...")
        
        tables = [
            "users", "classes", "class_memberships", "api_keys",
            "syllabi", "poetry", "teaching_materials", "exercises",
            "quizzes", "quiz_questions", "quiz_records", "quiz_answers",
            "wrong_questions", "achievements", "user_achievements", "ai_tasks"
        ]
        
        results = {"analyzed": [], "failed": []}
        
        with engine.connect() as conn:
            for table in tables:
                try:
                    conn.execute(text(f"ANALYZE {table}"))
                    conn.commit()
                    results["analyzed"].append(table)
                    logger.info(f"Analyzed table: {table}")
                except Exception as e:
                    results["failed"].append(table)
                    logger.error(f"Error analyzing table {table}: {e}")
        
        logger.info(f"Analyzed {len(results['analyzed'])} tables")
        return results
    
    def get_table_stats(self) -> dict:
        """
        获取表统计信息
        
        Returns:
            dict: 表统计信息
        """
        logger.info("Getting table statistics...")
        
        stats = {}
        
        with engine.connect() as conn:
            # 查询表大小和行数
            query = text("""
                SELECT 
                    schemaname,
                    tablename,
                    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
                    n_live_tup AS row_count
                FROM pg_stat_user_tables
                ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
            """)
            
            try:
                result = conn.execute(query)
                for row in result:
                    stats[row.tablename] = {
                        "size": row.size,
                        "row_count": row.row_count
                    }
            except Exception as e:
                logger.error(f"Error getting table stats: {e}")
        
        return stats
    
    def vacuum_tables(self) -> dict:
        """
        清理表（PostgreSQL VACUUM）
        
        Returns:
            dict: 清理结果
        """
        logger.info("Vacuuming tables...")
        
        tables = [
            "users", "classes", "class_memberships", "api_keys",
            "syllabi", "poetry", "teaching_materials", "exercises",
            "quizzes", "quiz_questions", "quiz_records", "quiz_answers",
            "wrong_questions", "achievements", "user_achievements", "ai_tasks"
        ]
        
        results = {"vacuumed": [], "failed": []}
        
        # VACUUM需要在自动提交模式下执行
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            for table in tables:
                try:
                    conn.execute(text(f"VACUUM ANALYZE {table}"))
                    results["vacuumed"].append(table)
                    logger.info(f"Vacuumed table: {table}")
                except Exception as e:
                    results["failed"].append(table)
                    logger.error(f"Error vacuuming table {table}: {e}")
        
        logger.info(f"Vacuumed {len(results['vacuumed'])} tables")
        return results


def optimize_database():
    """
    执行完整的数据库优化流程
    """
    logger.info("Starting database optimization...")
    
    optimizer = DatabaseOptimizer()
    
    # 1. 验证索引
    index_results = optimizer.verify_indexes()
    print(f"\n索引验证结果:")
    print(f"  已验证: {len(index_results['verified'])} 个")
    print(f"  缺失: {len(index_results['missing'])} 个")
    
    if index_results['missing']:
        print(f"\n缺失的索引:")
        for idx in index_results['missing']:
            print(f"  - {idx}")
    
    # 2. 创建缺失的索引
    if index_results['missing']:
        print(f"\n正在创建缺失的索引...")
        created = optimizer.create_missing_indexes()
        print(f"  已创建: {len(created)} 个索引")
    
    # 3. 分析表
    print(f"\n正在分析表统计信息...")
    analyze_results = optimizer.analyze_tables()
    print(f"  已分析: {len(analyze_results['analyzed'])} 个表")
    
    # 4. 获取表统计信息
    print(f"\n表统计信息:")
    stats = optimizer.get_table_stats()
    for table, info in sorted(stats.items(), key=lambda x: x[1]['row_count'], reverse=True)[:10]:
        print(f"  {table}: {info['size']}, {info['row_count']} 行")
    
    logger.info("Database optimization complete")
    print(f"\n数据库优化完成!")


if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    optimize_database()
