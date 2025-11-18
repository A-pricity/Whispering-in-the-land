"""
图像生成功能数据库索引优化脚本

添加复合索引以优化常见查询模式：
1. 用户图像列表查询
2. 诗词相关图像查询
3. 任务状态查询
4. 版本历史查询
"""
from sqlalchemy import text, Index
from sqlalchemy.orm import Session
from database import engine, get_db
import logging

logger = logging.getLogger(__name__)


def create_image_indexes():
    """创建图像相关的复合索引"""
    
    indexes_to_create = [
        # 1. 用户图像列表查询优化 (user_id + created_at + generation_type + style)
        {
            "name": "idx_poetry_images_user_list",
            "table": "poetry_images",
            "columns": ["user_id", "created_at DESC", "generation_type", "style"],
            "description": "优化用户图像列表查询，支持按时间倒序和类型筛选"
        },
        
        # 2. 诗词相关图像查询优化 (poetry_id + user_id + created_at)
        {
            "name": "idx_poetry_images_poetry_user",
            "table": "poetry_images",
            "columns": ["poetry_id", "user_id", "created_at DESC"],
            "description": "优化特定诗词的用户图像查询"
        },
        
        # 3. 版本历史查询优化 (parent_image_id + version)
        {
            "name": "idx_poetry_images_version_history",
            "table": "poetry_images",
            "columns": ["parent_image_id", "version"],
            "description": "优化图像版本历史查询"
        },
        
        # 4. 班级分享图像查询优化 (class_id + is_shared_to_class + created_at)
        {
            "name": "idx_poetry_images_class_shared",
            "table": "poetry_images",
            "columns": ["class_id", "is_shared_to_class", "created_at DESC"],
            "description": "优化班级分享图像查询"
        },
        
        # 5. 公开图像查询优化 (is_public + created_at)
        {
            "name": "idx_poetry_images_public",
            "table": "poetry_images",
            "columns": ["is_public", "created_at DESC"],
            "description": "优化公开图像查询"
        },
        
        # 6. 用户任务状态查询优化 (user_id + status + created_at)
        {
            "name": "idx_image_tasks_user_status",
            "table": "image_generation_tasks",
            "columns": ["user_id", "status", "created_at DESC"],
            "description": "优化用户任务状态查询"
        },
        
        # 7. Celery任务ID查询优化 (celery_task_id + status)
        {
            "name": "idx_image_tasks_celery_status",
            "table": "image_generation_tasks",
            "columns": ["celery_task_id", "status"],
            "description": "优化Celery任务状态查询"
        },
        
        # 8. 任务结果关联查询优化 (result_image_id + status)
        {
            "name": "idx_image_tasks_result",
            "table": "image_generation_tasks",
            "columns": ["result_image_id", "status"],
            "description": "优化任务结果关联查询"
        },
        
        # 9. 用户统计查询优化 (user_id + provider + created_at)
        {
            "name": "idx_poetry_images_user_stats",
            "table": "poetry_images",
            "columns": ["user_id", "provider", "created_at"],
            "description": "优化用户生成统计查询"
        },
        
        # 10. 任务时间范围查询优化 (user_id + created_at + completed_at)
        {
            "name": "idx_image_tasks_time_range",
            "table": "image_generation_tasks",
            "columns": ["user_id", "created_at", "completed_at"],
            "description": "优化任务时间范围查询"
        }
    ]
    
    with engine.connect() as conn:
        for index_info in indexes_to_create:
            try:
                # 检查索引是否已存在
                check_sql = text(f"""
                    SELECT COUNT(*) 
                    FROM pg_indexes 
                    WHERE indexname = '{index_info['name']}'
                """)
                
                result = conn.execute(check_sql).scalar()
                
                if result > 0:
                    logger.info(f"Index {index_info['name']} already exists, skipping")
                    continue
                
                # 构建CREATE INDEX语句
                columns_str = ", ".join(index_info['columns'])
                create_sql = text(f"""
                    CREATE INDEX CONCURRENTLY {index_info['name']} 
                    ON {index_info['table']} ({columns_str})
                """)
                
                logger.info(f"Creating index: {index_info['name']}")
                logger.info(f"Description: {index_info['description']}")
                logger.info(f"SQL: CREATE INDEX CONCURRENTLY {index_info['name']} ON {index_info['table']} ({columns_str})")
                
                conn.execute(create_sql)
                conn.commit()
                
                logger.info(f"Successfully created index: {index_info['name']}")
                
            except Exception as e:
                logger.error(f"Failed to create index {index_info['name']}: {e}")
                conn.rollback()


def create_partial_indexes():
    """创建部分索引（带WHERE条件的索引）"""
    
    partial_indexes = [
        # 1. 只索引活跃的图像（未删除的）
        {
            "name": "idx_poetry_images_active_user",
            "table": "poetry_images",
            "columns": ["user_id", "created_at DESC"],
            "condition": "is_approved = true",
            "description": "只索引已审核通过的图像"
        },
        
        # 2. 只索引进行中的任务
        {
            "name": "idx_image_tasks_processing",
            "table": "image_generation_tasks",
            "columns": ["user_id", "created_at DESC"],
            "condition": "status IN ('pending', 'processing')",
            "description": "只索引进行中的任务"
        },
        
        # 3. 只索引有父图像的版本（子版本）
        {
            "name": "idx_poetry_images_child_versions",
            "table": "poetry_images",
            "columns": ["parent_image_id", "version", "created_at"],
            "condition": "parent_image_id IS NOT NULL",
            "description": "只索引子版本图像"
        },
        
        # 4. 只索引分享到班级的图像
        {
            "name": "idx_poetry_images_shared_only",
            "table": "poetry_images",
            "columns": ["class_id", "created_at DESC", "generation_type"],
            "condition": "is_shared_to_class = true",
            "description": "只索引分享到班级的图像"
        }
    ]
    
    with engine.connect() as conn:
        for index_info in partial_indexes:
            try:
                # 检查索引是否已存在
                check_sql = text(f"""
                    SELECT COUNT(*) 
                    FROM pg_indexes 
                    WHERE indexname = '{index_info['name']}'
                """)
                
                result = conn.execute(check_sql).scalar()
                
                if result > 0:
                    logger.info(f"Partial index {index_info['name']} already exists, skipping")
                    continue
                
                # 构建CREATE INDEX语句
                columns_str = ", ".join(index_info['columns'])
                create_sql = text(f"""
                    CREATE INDEX CONCURRENTLY {index_info['name']} 
                    ON {index_info['table']} ({columns_str})
                    WHERE {index_info['condition']}
                """)
                
                logger.info(f"Creating partial index: {index_info['name']}")
                logger.info(f"Description: {index_info['description']}")
                logger.info(f"Condition: {index_info['condition']}")
                
                conn.execute(create_sql)
                conn.commit()
                
                logger.info(f"Successfully created partial index: {index_info['name']}")
                
            except Exception as e:
                logger.error(f"Failed to create partial index {index_info['name']}: {e}")
                conn.rollback()


def analyze_query_performance():
    """分析查询性能并提供优化建议"""
    
    # 常见查询模式的性能分析
    test_queries = [
        {
            "name": "用户图像列表查询",
            "sql": """
                EXPLAIN ANALYZE
                SELECT * FROM poetry_images 
                WHERE user_id = '00000000-0000-0000-0000-000000000001'
                ORDER BY created_at DESC 
                LIMIT 20
            """,
            "expected_index": "idx_poetry_images_user_list"
        },
        
        {
            "name": "诗词相关图像查询",
            "sql": """
                EXPLAIN ANALYZE
                SELECT * FROM poetry_images 
                WHERE poetry_id = '00000000-0000-0000-0000-000000000001'
                AND user_id = '00000000-0000-0000-0000-000000000001'
                ORDER BY created_at DESC
            """,
            "expected_index": "idx_poetry_images_poetry_user"
        },
        
        {
            "name": "版本历史查询",
            "sql": """
                EXPLAIN ANALYZE
                SELECT * FROM poetry_images 
                WHERE parent_image_id = '00000000-0000-0000-0000-000000000001'
                ORDER BY version
            """,
            "expected_index": "idx_poetry_images_version_history"
        },
        
        {
            "name": "用户任务状态查询",
            "sql": """
                EXPLAIN ANALYZE
                SELECT * FROM image_generation_tasks 
                WHERE user_id = '00000000-0000-0000-0000-000000000001'
                AND status = 'processing'
                ORDER BY created_at DESC
            """,
            "expected_index": "idx_image_tasks_user_status"
        }
    ]
    
    with engine.connect() as conn:
        logger.info("=== 查询性能分析 ===")
        
        for query_info in test_queries:
            try:
                logger.info(f"\n分析查询: {query_info['name']}")
                logger.info(f"期望使用索引: {query_info['expected_index']}")
                
                result = conn.execute(text(query_info['sql']))
                
                # 获取执行计划
                for row in result:
                    logger.info(row[0])
                
            except Exception as e:
                logger.warning(f"查询分析失败 {query_info['name']}: {e}")


def get_index_usage_stats():
    """获取索引使用统计"""
    
    stats_sql = text("""
        SELECT 
            schemaname,
            tablename,
            indexname,
            idx_tup_read,
            idx_tup_fetch,
            idx_scan
        FROM pg_stat_user_indexes 
        WHERE tablename IN ('poetry_images', 'image_generation_tasks')
        ORDER BY idx_scan DESC
    """)
    
    with engine.connect() as conn:
        try:
            result = conn.execute(stats_sql)
            
            logger.info("=== 索引使用统计 ===")
            logger.info(f"{'索引名':<40} {'扫描次数':<10} {'读取行数':<12} {'获取行数':<12}")
            logger.info("-" * 80)
            
            for row in result:
                logger.info(f"{row.indexname:<40} {row.idx_scan:<10} {row.idx_tup_read:<12} {row.idx_tup_fetch:<12}")
                
        except Exception as e:
            logger.error(f"获取索引统计失败: {e}")


def optimize_table_statistics():
    """更新表统计信息以优化查询计划"""
    
    tables = ['poetry_images', 'image_generation_tasks']
    
    with engine.connect() as conn:
        for table in tables:
            try:
                logger.info(f"更新表统计信息: {table}")
                
                # 更新统计信息
                conn.execute(text(f"ANALYZE {table}"))
                conn.commit()
                
                logger.info(f"成功更新 {table} 统计信息")
                
            except Exception as e:
                logger.error(f"更新 {table} 统计信息失败: {e}")


def main():
    """主函数：执行所有优化操作"""
    
    logger.info("开始数据库索引优化...")
    
    try:
        # 1. 创建复合索引
        logger.info("=== 创建复合索引 ===")
        create_image_indexes()
        
        # 2. 创建部分索引
        logger.info("\n=== 创建部分索引 ===")
        create_partial_indexes()
        
        # 3. 更新表统计信息
        logger.info("\n=== 更新表统计信息 ===")
        optimize_table_statistics()
        
        # 4. 分析查询性能
        logger.info("\n=== 分析查询性能 ===")
        analyze_query_performance()
        
        # 5. 获取索引使用统计
        logger.info("\n=== 索引使用统计 ===")
        get_index_usage_stats()
        
        logger.info("\n数据库索引优化完成！")
        
    except Exception as e:
        logger.error(f"数据库优化过程中出现错误: {e}")
        raise


if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    main()