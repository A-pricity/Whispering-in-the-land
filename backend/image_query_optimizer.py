"""
图像查询优化器

提供优化的查询方法，减少数据库负载并提高查询性能
"""
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import and_, or_, desc, func, text
from uuid import UUID
import logging

from models import (
    PoetryImage, ImageGenerationTask, Poetry, User, Class,
    ImageGenerationType, ImageStyle, TaskStatus
)
from image_cache_service import image_cache_service

logger = logging.getLogger(__name__)


class ImageQueryOptimizer:
    """图像查询优化器"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user_images_optimized(
        self,
        user_id: UUID,
        filters: Optional[Dict] = None,
        page: int = 1,
        page_size: int = 20,
        include_relations: bool = True
    ) -> Tuple[List[PoetryImage], int]:
        """
        优化的用户图像列表查询
        
        优化策略：
        1. 使用复合索引 (user_id, created_at DESC)
        2. 预加载关联数据减少N+1查询
        3. 使用缓存减少重复查询
        4. 只查询必要字段
        
        Args:
            user_id: 用户ID
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            include_relations: 是否包含关联数据
            
        Returns:
            (图像列表, 总数)
        """
        # 尝试从缓存获取
        cached_result = image_cache_service.get_cached_user_image_list(
            str(user_id), filters, page, page_size
        )
        
        if cached_result:
            logger.debug(f"Cache hit for user images: {user_id}")
            return cached_result['images'], cached_result['total']
        
        # 构建基础查询
        query = self.db.query(PoetryImage).filter(PoetryImage.user_id == user_id)
        
        # 预加载关联数据以避免N+1查询
        if include_relations:
            query = query.options(
                joinedload(PoetryImage.poetry),  # 预加载诗词信息
                joinedload(PoetryImage.user),    # 预加载用户信息
                selectinload(PoetryImage.versions)  # 预加载版本信息
            )
        
        # 应用筛选条件
        if filters:
            query = self._apply_image_filters(query, filters)
        
        # 获取总数（使用优化的计数查询）
        count_query = self.db.query(func.count(PoetryImage.id)).filter(
            PoetryImage.user_id == user_id
        )
        if filters:
            count_query = self._apply_image_filters(count_query, filters)
        
        total = count_query.scalar()
        
        # 分页查询（使用索引优化的排序）
        offset = (page - 1) * page_size
        images = query.order_by(desc(PoetryImage.created_at)).offset(offset).limit(page_size).all()
        
        # 缓存结果
        result_data = {
            'images': images,
            'total': total
        }
        image_cache_service.cache_user_image_list(
            str(user_id), result_data, filters, page, page_size
        )
        
        logger.debug(f"Optimized query returned {len(images)} images for user {user_id}")
        return images, total
    
    def get_poetry_images_optimized(
        self,
        poetry_id: UUID,
        user_id: Optional[UUID] = None,
        limit: int = 10
    ) -> List[PoetryImage]:
        """
        优化的诗词相关图像查询
        
        优化策略：
        1. 使用复合索引 (poetry_id, user_id, created_at)
        2. 限制返回数量
        3. 只查询必要字段
        
        Args:
            poetry_id: 诗词ID
            user_id: 用户ID（可选，用于权限过滤）
            limit: 返回数量限制
            
        Returns:
            图像列表
        """
        query = self.db.query(PoetryImage).filter(PoetryImage.poetry_id == poetry_id)
        
        # 如果指定用户，添加用户过滤
        if user_id:
            query = query.filter(
                or_(
                    PoetryImage.user_id == user_id,
                    PoetryImage.is_public == True,
                    PoetryImage.is_shared_to_class == True
                )
            )
        else:
            # 只返回公开的图像
            query = query.filter(
                or_(
                    PoetryImage.is_public == True,
                    PoetryImage.is_shared_to_class == True
                )
            )
        
        # 预加载用户信息
        query = query.options(joinedload(PoetryImage.user))
        
        # 按创建时间倒序，限制数量
        images = query.order_by(desc(PoetryImage.created_at)).limit(limit).all()
        
        logger.debug(f"Found {len(images)} images for poetry {poetry_id}")
        return images
    
    def get_image_versions_optimized(
        self,
        image_id: UUID,
        user_id: Optional[UUID] = None
    ) -> List[PoetryImage]:
        """
        优化的图像版本历史查询
        
        优化策略：
        1. 使用递归CTE查找所有版本
        2. 使用复合索引 (parent_image_id, version)
        3. 一次查询获取所有版本
        
        Args:
            image_id: 图像ID（任意版本）
            user_id: 用户ID（权限检查）
            
        Returns:
            版本列表（按版本号排序）
        """
        # 使用递归CTE查找所有版本
        versions_cte = text("""
            WITH RECURSIVE image_versions AS (
                -- 找到根图像
                SELECT id, parent_image_id, version, 1 as level
                FROM poetry_images 
                WHERE id = :image_id AND parent_image_id IS NULL
                
                UNION ALL
                
                SELECT id, parent_image_id, version, 1 as level
                FROM poetry_images 
                WHERE parent_image_id = :image_id
                
                UNION ALL
                
                -- 递归查找所有子版本
                SELECT p.id, p.parent_image_id, p.version, iv.level + 1
                FROM poetry_images p
                INNER JOIN image_versions iv ON p.parent_image_id = iv.id
                WHERE iv.level < 10  -- 防止无限递归
            )
            SELECT DISTINCT id FROM image_versions
        """)
        
        # 执行CTE查询获取所有版本ID
        result = self.db.execute(versions_cte, {"image_id": str(image_id)})
        version_ids = [row[0] for row in result]
        
        if not version_ids:
            return []
        
        # 查询所有版本的详细信息
        query = self.db.query(PoetryImage).filter(PoetryImage.id.in_(version_ids))
        
        # 权限检查
        if user_id:
            query = query.filter(
                or_(
                    PoetryImage.user_id == user_id,
                    PoetryImage.is_public == True,
                    PoetryImage.is_shared_to_class == True
                )
            )
        
        # 预加载关联数据
        query = query.options(
            joinedload(PoetryImage.poetry),
            joinedload(PoetryImage.user)
        )
        
        # 按版本号排序
        versions = query.order_by(PoetryImage.version).all()
        
        logger.debug(f"Found {len(versions)} versions for image {image_id}")
        return versions
    
    def get_user_tasks_optimized(
        self,
        user_id: UUID,
        status_filter: Optional[List[TaskStatus]] = None,
        limit: int = 50
    ) -> List[ImageGenerationTask]:
        """
        优化的用户任务查询
        
        优化策略：
        1. 使用复合索引 (user_id, status, created_at)
        2. 预加载关联数据
        3. 限制返回数量
        
        Args:
            user_id: 用户ID
            status_filter: 状态过滤列表
            limit: 返回数量限制
            
        Returns:
            任务列表
        """
        query = self.db.query(ImageGenerationTask).filter(
            ImageGenerationTask.user_id == user_id
        )
        
        # 状态过滤
        if status_filter:
            query = query.filter(ImageGenerationTask.status.in_(status_filter))
        
        # 预加载关联数据
        query = query.options(
            joinedload(ImageGenerationTask.poetry),
            joinedload(ImageGenerationTask.result_image)
        )
        
        # 按创建时间倒序，限制数量
        tasks = query.order_by(desc(ImageGenerationTask.created_at)).limit(limit).all()
        
        logger.debug(f"Found {len(tasks)} tasks for user {user_id}")
        return tasks
    
    def get_class_shared_images_optimized(
        self,
        class_id: UUID,
        limit: int = 20
    ) -> List[PoetryImage]:
        """
        优化的班级分享图像查询
        
        优化策略：
        1. 使用部分索引 (class_id, is_shared_to_class = true)
        2. 预加载关联数据
        3. 限制返回数量
        
        Args:
            class_id: 班级ID
            limit: 返回数量限制
            
        Returns:
            分享图像列表
        """
        query = self.db.query(PoetryImage).filter(
            and_(
                PoetryImage.class_id == class_id,
                PoetryImage.is_shared_to_class == True
            )
        )
        
        # 预加载关联数据
        query = query.options(
            joinedload(PoetryImage.poetry),
            joinedload(PoetryImage.user)
        )
        
        # 按创建时间倒序，限制数量
        images = query.order_by(desc(PoetryImage.created_at)).limit(limit).all()
        
        logger.debug(f"Found {len(images)} shared images for class {class_id}")
        return images
    
    def get_user_generation_stats_optimized(
        self,
        user_id: UUID,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        优化的用户生成统计查询
        
        优化策略：
        1. 使用聚合查询减少数据传输
        2. 使用索引优化时间范围查询
        3. 缓存统计结果
        
        Args:
            user_id: 用户ID
            days: 统计天数
            
        Returns:
            统计数据
        """
        # 尝试从缓存获取
        cached_stats = image_cache_service.get_cached_generation_stats(str(user_id))
        if cached_stats:
            logger.debug(f"Cache hit for generation stats: {user_id}")
            return cached_stats
        
        # 时间范围
        from datetime import datetime, timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # 图像统计查询
        image_stats = self.db.query(
            func.count(PoetryImage.id).label('total_images'),
            func.count(func.distinct(PoetryImage.poetry_id)).label('unique_poetry'),
            func.avg(PoetryImage.generation_time).label('avg_generation_time'),
            func.sum(PoetryImage.view_count).label('total_views')
        ).filter(
            and_(
                PoetryImage.user_id == user_id,
                PoetryImage.created_at >= start_date
            )
        ).first()
        
        # 按服务商统计
        provider_stats = self.db.query(
            PoetryImage.provider,
            func.count(PoetryImage.id).label('count')
        ).filter(
            and_(
                PoetryImage.user_id == user_id,
                PoetryImage.created_at >= start_date
            )
        ).group_by(PoetryImage.provider).all()
        
        # 按生成类型统计
        type_stats = self.db.query(
            PoetryImage.generation_type,
            func.count(PoetryImage.id).label('count')
        ).filter(
            and_(
                PoetryImage.user_id == user_id,
                PoetryImage.created_at >= start_date
            )
        ).group_by(PoetryImage.generation_type).all()
        
        # 任务统计
        task_stats = self.db.query(
            ImageGenerationTask.status,
            func.count(ImageGenerationTask.id).label('count')
        ).filter(
            and_(
                ImageGenerationTask.user_id == user_id,
                ImageGenerationTask.created_at >= start_date
            )
        ).group_by(ImageGenerationTask.status).all()
        
        # 组装统计结果
        stats = {
            'total_images': image_stats.total_images or 0,
            'unique_poetry': image_stats.unique_poetry or 0,
            'avg_generation_time': float(image_stats.avg_generation_time or 0),
            'total_views': image_stats.total_views or 0,
            'provider_distribution': {
                stat.provider.value: stat.count for stat in provider_stats
            },
            'type_distribution': {
                stat.generation_type.value: stat.count for stat in type_stats
            },
            'task_status_distribution': {
                stat.status.value: stat.count for stat in task_stats
            },
            'period_days': days
        }
        
        # 缓存统计结果
        image_cache_service.cache_generation_stats(str(user_id), stats)
        
        logger.debug(f"Generated stats for user {user_id}: {stats['total_images']} images")
        return stats
    
    def _apply_image_filters(self, query, filters: Dict[str, Any]):
        """应用图像筛选条件"""
        
        if 'poetry_id' in filters and filters['poetry_id']:
            query = query.filter(PoetryImage.poetry_id == filters['poetry_id'])
        
        if 'generation_type' in filters and filters['generation_type']:
            query = query.filter(PoetryImage.generation_type == filters['generation_type'])
        
        if 'style' in filters and filters['style']:
            query = query.filter(PoetryImage.style == filters['style'])
        
        if 'provider' in filters and filters['provider']:
            query = query.filter(PoetryImage.provider == filters['provider'])
        
        if 'is_shared_to_class' in filters:
            query = query.filter(PoetryImage.is_shared_to_class == filters['is_shared_to_class'])
        
        if 'is_public' in filters:
            query = query.filter(PoetryImage.is_public == filters['is_public'])
        
        if 'date_from' in filters and filters['date_from']:
            query = query.filter(PoetryImage.created_at >= filters['date_from'])
        
        if 'date_to' in filters and filters['date_to']:
            query = query.filter(PoetryImage.created_at <= filters['date_to'])
        
        return query
    
    def bulk_update_view_counts(self, image_views: List[Tuple[UUID, int]]):
        """
        批量更新图像浏览次数
        
        优化策略：
        1. 使用批量更新减少数据库往返
        2. 使用事务保证一致性
        
        Args:
            image_views: [(image_id, view_increment), ...]
        """
        if not image_views:
            return
        
        try:
            # 构建批量更新语句
            case_statements = []
            image_ids = []
            
            for image_id, increment in image_views:
                case_statements.append(f"WHEN '{image_id}' THEN view_count + {increment}")
                image_ids.append(str(image_id))
            
            if case_statements:
                update_sql = text(f"""
                    UPDATE poetry_images 
                    SET view_count = CASE id 
                        {' '.join(case_statements)}
                        ELSE view_count 
                    END
                    WHERE id IN ({','.join([f"'{id}'" for id in image_ids])})
                """)
                
                self.db.execute(update_sql)
                self.db.commit()
                
                logger.debug(f"Bulk updated view counts for {len(image_views)} images")
                
        except Exception as e:
            logger.error(f"Failed to bulk update view counts: {e}")
            self.db.rollback()
            raise
    
    def cleanup_old_tasks(self, days: int = 30) -> int:
        """
        清理旧的已完成任务记录
        
        Args:
            days: 保留天数
            
        Returns:
            删除的任务数量
        """
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # 只删除已完成或失败的任务
        deleted_count = self.db.query(ImageGenerationTask).filter(
            and_(
                ImageGenerationTask.completed_at < cutoff_date,
                ImageGenerationTask.status.in_([TaskStatus.COMPLETED, TaskStatus.FAILED])
            )
        ).delete()
        
        self.db.commit()
        
        logger.info(f"Cleaned up {deleted_count} old tasks")
        return deleted_count