# 诗词意境图像生成功能 - 数据库迁移指南

## 目录

1. [迁移概述](#1-迁移概述)
2. [测试环境迁移](#2-测试环境迁移)
3. [生产环境迁移](#3-生产环境迁移)
4. [数据完整性验证](#4-数据完整性验证)
5. [回滚方案](#5-回滚方案)
6. [常见问题](#6-常见问题)

---

## 1. 迁移概述

### 1.1 迁移内容

本次迁移将添加以下数据库对象：

**新增表**:
- `poetry_images`: 诗词意境图像表
- `image_generation_tasks`: 图像生成任务表

**新增枚举类型**:
- `ImageStyle`: 图像艺术风格
- `ImageSize`: 图像尺寸
- `ImageQuality`: 图像质量
- `ImageGenerationType`: 图像生成类型
- `RegenerationMode`: 重新生成模式
- `RefinementType`: 微调类型

**新增索引**:
- 用户和诗词组合索引
- 生成类型和创建时间索引
- 任务状态索引
- 父图像关系索引

### 1.2 迁移影响

**预计停机时间**: 5-10分钟（取决于数据库大小）

**影响范围**:
- 不影响现有功能
- 新增功能需要迁移完成后才能使用

**数据变更**:
- 不修改现有数据
- 只添加新表和索引

### 1.3 前置条件

- [ ] 已备份数据库
- [ ] 已在测试环境验证迁移
- [ ] 已通知用户计划维护时间
- [ ] 已准备回滚方案

---

## 2. 测试环境迁移

### 2.1 准备工作

**步骤1：备份测试数据库**

```bash
# 创建备份目录
mkdir -p backups/test

# 备份数据库
pg_dump -h localhost -U postgres poetry_platform_test > \
  backups/test/before_migration_$(date +%Y%m%d_%H%M%S).sql

# 验证备份文件
ls -lh backups/test/
```

**步骤2：检查数据库状态**

```sql
-- 连接到测试数据库
psql -h localhost -U postgres poetry_platform_test

-- 检查当前表
\dt

-- 检查当前迁移版本
SELECT * FROM alembic_version;

-- 检查数据库大小
SELECT pg_size_pretty(pg_database_size('poetry_platform_test'));
```

### 2.2 创建迁移脚本

**步骤1：生成迁移脚本**

```bash
# 进入backend目录
cd backend

# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 生成迁移脚本
alembic revision --autogenerate -m "Add poetry image generation tables"
```

**步骤2：检查生成的迁移脚本**

迁移脚本位于 `backend/alembic/versions/` 目录，文件名类似：
`xxxx_add_poetry_image_generation_tables.py`

检查脚本内容，确保包含：
- 创建 `poetry_images` 表
- 创建 `image_generation_tasks` 表
- 创建所有必要的枚举类型
- 创建所有索引
- 创建外键约束


### 2.3 执行测试迁移

**步骤1：执行迁移**

```bash
# 查看待执行的迁移
alembic current
alembic history

# 执行迁移（dry-run模式，仅显示SQL）
alembic upgrade head --sql

# 实际执行迁移
alembic upgrade head
```

**步骤2：验证迁移结果**

```sql
-- 检查新表是否创建
\dt poetry_images
\dt image_generation_tasks

-- 检查表结构
\d poetry_images
\d image_generation_tasks

-- 检查索引
\di poetry_images*
\di image_generation_tasks*

-- 检查枚举类型
\dT+ imagestyle
\dT+ imagesize
\dT+ imagequality
\dT+ imagegenerationtype
\dT+ regenerationmode
\dT+ refinementtype

-- 检查外键约束
SELECT
    tc.table_name,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY'
    AND tc.table_name IN ('poetry_images', 'image_generation_tasks');
```

### 2.4 功能测试

**步骤1：测试数据插入**

```python
# test_migration.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import PoetryImage, ImageGenerationTask, ImageStyle, ImageSize
from uuid import uuid4

# 创建数据库连接
engine = create_engine('postgresql://user:pass@localhost/poetry_platform_test')
Session = sessionmaker(bind=engine)
session = Session()

# 测试插入图像记录
test_image = PoetryImage(
    id=uuid4(),
    poetry_id=uuid4(),  # 使用实际存在的诗词ID
    user_id=uuid4(),    # 使用实际存在的用户ID
    image_url="https://example.com/test.jpg",
    generation_type="teacher_teaching",
    prompt="测试提示词",
    style=ImageStyle.INK_WASH,
    size=ImageSize.SQUARE,
    quality="standard",
    provider="modelscope"
)

session.add(test_image)
session.commit()

print(f"Test image created: {test_image.id}")

# 测试查询
image = session.query(PoetryImage).filter_by(id=test_image.id).first()
print(f"Query result: {image.image_url}")

# 清理测试数据
session.delete(test_image)
session.commit()

print("Test completed successfully")
```

**步骤2：运行测试脚本**

```bash
python test_migration.py
```

### 2.5 性能测试

**步骤1：测试索引性能**

```sql
-- 测试用户图像查询性能
EXPLAIN ANALYZE
SELECT * FROM poetry_images
WHERE user_id = 'test-user-id'
ORDER BY created_at DESC
LIMIT 20;

-- 测试诗词图像查询性能
EXPLAIN ANALYZE
SELECT * FROM poetry_images
WHERE poetry_id = 'test-poetry-id';

-- 测试任务状态查询性能
EXPLAIN ANALYZE
SELECT * FROM image_generation_tasks
WHERE status = 'processing'
ORDER BY created_at DESC;
```

**步骤2：分析查询计划**

确保查询使用了索引（查看 `Index Scan` 而不是 `Seq Scan`）。

### 2.6 回滚测试

**步骤1：执行回滚**

```bash
# 查看当前版本
alembic current

# 回滚到上一个版本
alembic downgrade -1

# 验证回滚
psql -h localhost -U postgres poetry_platform_test -c "\dt"
```

**步骤2：重新执行迁移**

```bash
# 再次执行迁移
alembic upgrade head

# 验证迁移
psql -h localhost -U postgres poetry_platform_test -c "\dt"
```

---

## 3. 生产环境迁移

### 3.1 迁移前准备

**步骤1：通知用户**

提前24小时通知用户计划维护时间：
```
尊敬的用户：

我们将于 [日期] [时间] 进行系统维护，预计停机时间5-10分钟。
维护期间，诗词意境图像生成功能将暂时不可用。
其他功能不受影响。

感谢您的理解与支持！
```

**步骤2：完整备份**

```bash
# 创建备份目录
mkdir -p backups/production/$(date +%Y%m%d)

# 备份数据库
pg_dump -h production-db-host -U postgres poetry_platform > \
  backups/production/$(date +%Y%m%d)/before_migration_$(date +%H%M%S).sql

# 压缩备份
gzip backups/production/$(date +%Y%m%d)/before_migration_*.sql

# 备份图像文件（如果有）
tar -czf backups/production/$(date +%Y%m%d)/images_backup.tar.gz \
  /path/to/uploads/poetry_images

# 验证备份
ls -lh backups/production/$(date +%Y%m%d)/
```

**步骤3：停止相关服务**

```bash
# 停止Celery Worker（如果已运行）
sudo supervisorctl stop image_worker

# 或使用systemd
sudo systemctl stop image-worker

# 设置维护模式（可选）
# 在Nginx配置中返回503状态码
```

**步骤4：检查数据库状态**

```sql
-- 连接到生产数据库
psql -h production-db-host -U postgres poetry_platform

-- 检查活动连接
SELECT count(*) FROM pg_stat_activity
WHERE datname = 'poetry_platform';

-- 检查长时间运行的查询
SELECT pid, now() - pg_stat_activity.query_start AS duration, query
FROM pg_stat_activity
WHERE state = 'active'
ORDER BY duration DESC;

-- 如有必要，终止长时间运行的查询
-- SELECT pg_terminate_backend(pid);

-- 检查数据库大小
SELECT pg_size_pretty(pg_database_size('poetry_platform'));

-- 检查表空间
SELECT tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 10;
```

### 3.2 执行生产迁移

**步骤1：执行迁移**

```bash
# 进入backend目录
cd backend

# 激活虚拟环境
source venv/bin/activate

# 设置生产环境变量
export DATABASE_URL="postgresql://user:pass@production-db-host/poetry_platform"

# 查看待执行的迁移
alembic current
alembic history

# 执行迁移
alembic upgrade head

# 记录迁移时间
echo "Migration completed at $(date)" >> migration.log
```

**步骤2：监控迁移过程**

在另一个终端监控数据库：

```bash
# 监控数据库活动
watch -n 1 'psql -h production-db-host -U postgres -c "SELECT count(*) FROM pg_stat_activity WHERE datname = '\''poetry_platform'\'';"'

# 监控表大小变化
watch -n 5 'psql -h production-db-host -U postgres poetry_platform -c "SELECT pg_size_pretty(pg_database_size('\''poetry_platform'\''));"'
```

### 3.3 迁移后验证

**步骤1：验证表结构**

```sql
-- 检查新表
\dt poetry_images
\dt image_generation_tasks

-- 检查表结构
\d+ poetry_images
\d+ image_generation_tasks

-- 检查记录数（应该为0）
SELECT count(*) FROM poetry_images;
SELECT count(*) FROM image_generation_tasks;

-- 检查索引
SELECT
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('poetry_images', 'image_generation_tasks')
ORDER BY tablename, indexname;
```

**步骤2：验证约束**

```sql
-- 检查外键约束
SELECT
    conname AS constraint_name,
    conrelid::regclass AS table_name,
    confrelid::regclass AS referenced_table
FROM pg_constraint
WHERE contype = 'f'
    AND conrelid::regclass::text IN ('poetry_images', 'image_generation_tasks');

-- 检查唯一约束
SELECT
    conname AS constraint_name,
    conrelid::regclass AS table_name
FROM pg_constraint
WHERE contype = 'u'
    AND conrelid::regclass::text IN ('poetry_images', 'image_generation_tasks');

-- 检查非空约束
SELECT
    table_name,
    column_name,
    is_nullable
FROM information_schema.columns
WHERE table_name IN ('poetry_images', 'image_generation_tasks')
    AND is_nullable = 'NO';
```

**步骤3：验证枚举类型**

```sql
-- 检查枚举类型及其值
SELECT
    t.typname AS enum_name,
    e.enumlabel AS enum_value
FROM pg_type t
JOIN pg_enum e ON t.oid = e.enumtypid
WHERE t.typname IN (
    'imagestyle',
    'imagesize',
    'imagequality',
    'imagegenerationtype',
    'regenerationmode',
    'refinementtype'
)
ORDER BY t.typname, e.enumsortorder;
```

### 3.4 启动服务

**步骤1：启动Celery Worker**

```bash
# 使用Supervisor
sudo supervisorctl start image_worker
sudo supervisorctl status image_worker

# 或使用systemd
sudo systemctl start image-worker
sudo systemctl status image-worker

# 检查Worker日志
tail -f /var/log/supervisor/image_worker.log
# 或
sudo journalctl -u image-worker -f
```

**步骤2：取消维护模式**

```bash
# 恢复Nginx配置
sudo nginx -t
sudo systemctl reload nginx
```

**步骤3：验证服务**

```bash
# 检查API健康状态
curl -I https://yourdomain.com/health

# 检查WebSocket连接
wscat -c wss://yourdomain.com/ws/test

# 检查Celery Worker
celery -A tasks inspect active
celery -A tasks inspect stats
```


---

## 4. 数据完整性验证

### 4.1 自动化验证脚本

创建 `scripts/verify_migration.py`:

```python
#!/usr/bin/env python3
"""验证图像生成功能数据库迁移"""

import sys
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
import os

# 数据库连接
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/poetry_platform')
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def check_tables_exist():
    """检查表是否存在"""
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    required_tables = ['poetry_images', 'image_generation_tasks']
    missing_tables = [t for t in required_tables if t not in tables]
    
    if missing_tables:
        print(f"❌ Missing tables: {missing_tables}")
        return False
    
    print("✅ All required tables exist")
    return True

def check_columns():
    """检查表列"""
    inspector = inspect(engine)
    
    # poetry_images表的必需列
    required_columns_images = [
        'id', 'poetry_id', 'user_id', 'image_url', 'generation_type',
        'prompt', 'style', 'size', 'quality', 'provider', 'version',
        'created_at'
    ]
    
    columns_images = [c['name'] for c in inspector.get_columns('poetry_images')]
    missing_columns_images = [c for c in required_columns_images if c not in columns_images]
    
    if missing_columns_images:
        print(f"❌ Missing columns in poetry_images: {missing_columns_images}")
        return False
    
    # image_generation_tasks表的必需列
    required_columns_tasks = [
        'id', 'user_id', 'poetry_id', 'celery_task_id', 'status',
        'prompt', 'provider', 'created_at'
    ]
    
    columns_tasks = [c['name'] for c in inspector.get_columns('image_generation_tasks')]
    missing_columns_tasks = [c for c in required_columns_tasks if c not in columns_tasks]
    
    if missing_columns_tasks:
        print(f"❌ Missing columns in image_generation_tasks: {missing_columns_tasks}")
        return False
    
    print("✅ All required columns exist")
    return True

def check_indexes():
    """检查索引"""
    inspector = inspect(engine)
    
    # poetry_images表的索引
    indexes_images = inspector.get_indexes('poetry_images')
    index_names_images = [idx['name'] for idx in indexes_images]
    
    required_indexes_images = [
        'idx_poetry_images_user_poetry',
        'idx_poetry_images_type_created'
    ]
    
    missing_indexes_images = [idx for idx in required_indexes_images if idx not in index_names_images]
    
    if missing_indexes_images:
        print(f"⚠️  Missing indexes in poetry_images: {missing_indexes_images}")
    
    # image_generation_tasks表的索引
    indexes_tasks = inspector.get_indexes('image_generation_tasks')
    index_names_tasks = [idx['name'] for idx in indexes_tasks]
    
    required_indexes_tasks = [
        'idx_image_tasks_status_created',
        'idx_image_tasks_celery_id'
    ]
    
    missing_indexes_tasks = [idx for idx in required_indexes_tasks if idx not in index_names_tasks]
    
    if missing_indexes_tasks:
        print(f"⚠️  Missing indexes in image_generation_tasks: {missing_indexes_tasks}")
    
    if not missing_indexes_images and not missing_indexes_tasks:
        print("✅ All required indexes exist")
        return True
    
    return False

def check_foreign_keys():
    """检查外键约束"""
    inspector = inspect(engine)
    
    # poetry_images表的外键
    fks_images = inspector.get_foreign_keys('poetry_images')
    fk_columns_images = [fk['constrained_columns'][0] for fk in fks_images]
    
    required_fks_images = ['poetry_id', 'user_id']
    missing_fks_images = [fk for fk in required_fks_images if fk not in fk_columns_images]
    
    if missing_fks_images:
        print(f"❌ Missing foreign keys in poetry_images: {missing_fks_images}")
        return False
    
    # image_generation_tasks表的外键
    fks_tasks = inspector.get_foreign_keys('image_generation_tasks')
    fk_columns_tasks = [fk['constrained_columns'][0] for fk in fks_tasks]
    
    required_fks_tasks = ['user_id', 'poetry_id']
    missing_fks_tasks = [fk for fk in required_fks_tasks if fk not in fk_columns_tasks]
    
    if missing_fks_tasks:
        print(f"❌ Missing foreign keys in image_generation_tasks: {missing_fks_tasks}")
        return False
    
    print("✅ All required foreign keys exist")
    return True

def check_enum_types():
    """检查枚举类型"""
    session = Session()
    
    try:
        result = session.execute(text("""
            SELECT typname
            FROM pg_type
            WHERE typtype = 'e'
                AND typname IN (
                    'imagestyle',
                    'imagesize',
                    'imagequality',
                    'imagegenerationtype',
                    'regenerationmode',
                    'refinementtype'
                )
        """))
        
        enum_types = [row[0] for row in result]
        
        required_enums = [
            'imagestyle',
            'imagesize',
            'imagequality',
            'imagegenerationtype',
            'regenerationmode',
            'refinementtype'
        ]
        
        missing_enums = [e for e in required_enums if e not in enum_types]
        
        if missing_enums:
            print(f"❌ Missing enum types: {missing_enums}")
            return False
        
        print("✅ All required enum types exist")
        return True
        
    finally:
        session.close()

def check_data_integrity():
    """检查数据完整性"""
    session = Session()
    
    try:
        # 检查是否有孤立的图像记录（引用不存在的诗词或用户）
        result = session.execute(text("""
            SELECT count(*)
            FROM poetry_images pi
            LEFT JOIN poetry p ON pi.poetry_id = p.id
            WHERE p.id IS NULL
        """))
        orphaned_images = result.scalar()
        
        if orphaned_images > 0:
            print(f"⚠️  Found {orphaned_images} orphaned image records")
        else:
            print("✅ No orphaned image records")
        
        # 检查是否有孤立的任务记录
        result = session.execute(text("""
            SELECT count(*)
            FROM image_generation_tasks igt
            LEFT JOIN poetry p ON igt.poetry_id = p.id
            WHERE p.id IS NULL
        """))
        orphaned_tasks = result.scalar()
        
        if orphaned_tasks > 0:
            print(f"⚠️  Found {orphaned_tasks} orphaned task records")
        else:
            print("✅ No orphaned task records")
        
        return orphaned_images == 0 and orphaned_tasks == 0
        
    finally:
        session.close()

def main():
    """主验证流程"""
    print("=" * 60)
    print("Poetry Image Generation Migration Verification")
    print("=" * 60)
    print()
    
    checks = [
        ("Tables", check_tables_exist),
        ("Columns", check_columns),
        ("Indexes", check_indexes),
        ("Foreign Keys", check_foreign_keys),
        ("Enum Types", check_enum_types),
        ("Data Integrity", check_data_integrity)
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\nChecking {name}...")
        try:
            result = check_func()
            results.append(result)
        except Exception as e:
            print(f"❌ Error checking {name}: {e}")
            results.append(False)
    
    print()
    print("=" * 60)
    if all(results):
        print("✅ All checks passed! Migration successful.")
        print("=" * 60)
        return 0
    else:
        print("❌ Some checks failed. Please review the output above.")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

### 4.2 运行验证脚本

```bash
# 在测试环境
python scripts/verify_migration.py

# 在生产环境
export DATABASE_URL="postgresql://user:pass@production-db-host/poetry_platform"
python scripts/verify_migration.py
```

### 4.3 手动验证检查清单

- [ ] 所有表已创建
- [ ] 所有列已创建且类型正确
- [ ] 所有索引已创建
- [ ] 所有外键约束已创建
- [ ] 所有枚举类型已创建
- [ ] 没有孤立的数据记录
- [ ] 可以成功插入测试数据
- [ ] 可以成功查询数据
- [ ] 可以成功更新数据
- [ ] 可以成功删除数据

---

## 5. 回滚方案

### 5.1 何时需要回滚

以下情况需要考虑回滚：
- 迁移执行失败
- 验证发现严重问题
- 生产环境出现严重错误
- 性能严重下降

### 5.2 回滚步骤

**步骤1：停止服务**

```bash
# 停止Celery Worker
sudo supervisorctl stop image_worker

# 停止应用服务器（如果需要）
sudo systemctl stop gunicorn
```

**步骤2：执行数据库回滚**

```bash
# 方法1：使用Alembic回滚
cd backend
source venv/bin/activate
alembic downgrade -1

# 方法2：从备份恢复（如果Alembic回滚失败）
# 注意：这会丢失迁移后的所有数据
psql -h production-db-host -U postgres -c "DROP DATABASE poetry_platform;"
psql -h production-db-host -U postgres -c "CREATE DATABASE poetry_platform;"
gunzip -c backups/production/$(date +%Y%m%d)/before_migration_*.sql.gz | \
  psql -h production-db-host -U postgres poetry_platform
```

**步骤3：验证回滚**

```sql
-- 检查表是否已删除
\dt poetry_images
\dt image_generation_tasks

-- 检查数据库版本
SELECT * FROM alembic_version;
```

**步骤4：重启服务**

```bash
# 重启应用服务器
sudo systemctl start gunicorn

# 不启动image_worker（因为功能已回滚）
```

### 5.3 回滚后清理

```bash
# 删除迁移脚本（如果需要）
rm backend/alembic/versions/xxxx_add_poetry_image_generation_tables.py

# 记录回滚
echo "Rollback completed at $(date)" >> migration.log
echo "Reason: [填写回滚原因]" >> migration.log
```

---

## 6. 常见问题

### 6.1 迁移失败

**问题：迁移执行时报错**

可能原因：
- 数据库连接失败
- 权限不足
- 表或列已存在
- 外键引用的表不存在

解决方法：
```bash
# 检查数据库连接
psql -h host -U user -d database -c "SELECT 1;"

# 检查用户权限
psql -h host -U user -d database -c "\du"

# 查看详细错误信息
alembic upgrade head --verbose

# 如果表已存在，手动删除后重试
psql -h host -U user -d database -c "DROP TABLE IF EXISTS poetry_images CASCADE;"
```

### 6.2 索引创建慢

**问题：索引创建耗时过长**

解决方法：
```sql
-- 使用CONCURRENTLY选项创建索引（不锁表）
CREATE INDEX CONCURRENTLY idx_poetry_images_user_poetry
ON poetry_images(user_id, poetry_id);

-- 监控索引创建进度
SELECT
    now()::time,
    query,
    state,
    wait_event_type,
    wait_event
FROM pg_stat_activity
WHERE query LIKE '%CREATE INDEX%';
```

### 6.3 外键约束失败

**问题：创建外键时报错**

可能原因：
- 引用的表不存在
- 引用的列不存在
- 数据类型不匹配

解决方法：
```sql
-- 检查引用的表是否存在
\dt poetry
\dt users

-- 检查列类型是否匹配
\d poetry
\d users
\d poetry_images

-- 如果类型不匹配，修改列类型
ALTER TABLE poetry_images
ALTER COLUMN poetry_id TYPE uuid USING poetry_id::uuid;
```

### 6.4 枚举类型冲突

**问题：枚举类型已存在**

解决方法：
```sql
-- 检查现有枚举类型
\dT+

-- 如果需要，删除现有枚举类型
DROP TYPE IF EXISTS imagestyle CASCADE;

-- 重新创建
CREATE TYPE imagestyle AS ENUM ('ink_wash', 'gongbi', 'oil_painting', 'modern_illustration', 'watercolor');
```

### 6.5 迁移版本冲突

**问题：Alembic版本冲突**

解决方法：
```bash
# 查看当前版本
alembic current

# 查看历史
alembic history

# 标记为特定版本（不执行SQL）
alembic stamp head

# 或回到特定版本
alembic stamp <revision_id>
```

---

## 7. 迁移后监控

### 7.1 监控指标

**数据库性能**:
```sql
-- 监控表大小增长
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE tablename IN ('poetry_images', 'image_generation_tasks')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 监控索引使用情况
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE tablename IN ('poetry_images', 'image_generation_tasks')
ORDER BY idx_scan DESC;

-- 监控查询性能
SELECT
    query,
    calls,
    total_exec_time,
    mean_exec_time,
    max_exec_time
FROM pg_stat_statements
WHERE query LIKE '%poetry_images%' OR query LIKE '%image_generation_tasks%'
ORDER BY mean_exec_time DESC
LIMIT 10;
```

**应用性能**:
```bash
# 监控API响应时间
tail -f /var/log/nginx/access.log | grep "/api/poetry-images"

# 监控Celery任务
celery -A tasks inspect active
celery -A tasks inspect stats

# 监控错误日志
tail -f logs/image_generation_error.log
```

### 7.2 告警设置

设置以下告警：
- 表大小增长异常
- 查询性能下降
- 索引未使用
- 外键约束违反
- 数据完整性问题

---

## 8. 总结

### 8.1 迁移检查清单

**迁移前**:
- [ ] 已在测试环境验证
- [ ] 已备份数据库
- [ ] 已通知用户
- [ ] 已准备回滚方案
- [ ] 已停止相关服务

**迁移中**:
- [ ] 执行迁移脚本
- [ ] 监控迁移进度
- [ ] 记录迁移日志

**迁移后**:
- [ ] 验证表结构
- [ ] 验证索引
- [ ] 验证约束
- [ ] 验证数据完整性
- [ ] 启动服务
- [ ] 功能测试
- [ ] 性能监控

### 8.2 联系支持

如遇到问题，请联系：
- 技术支持邮箱: support@example.com
- 紧急联系电话: +86-xxx-xxxx-xxxx

提供以下信息：
1. 错误日志
2. 迁移脚本版本
3. 数据库版本
4. 操作系统信息

---

**文档版本**: v1.0.0  
**最后更新**: 2024-01-15  
**维护者**: 数据库团队
