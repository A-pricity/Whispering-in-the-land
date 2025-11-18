# API Keys 数据库枚举迁移

## 问题描述

即使修改了后端代码，仍然出现数据库错误：
```
invalid input value for enum serviceprovider: "modelscope"
```

## 根本原因

问题出在 `models.py` 中 APIKey 模型的定义：

```python
provider = Column(SQLEnum(ServiceProvider, values_callable=lambda x: [e.value for e in x]), ...)
function_type = Column(SQLEnum(FunctionType, values_callable=lambda x: [e.value for e in x]), ...)
```

`values_callable` 参数告诉 SQLAlchemy 使用枚举的值（value）而不是名称（name）。这导致：
1. 数据库枚举类型创建时使用小写值：`'modelscope'`, `'zhipu'`, `'openai'`
2. 后端代码尝试插入大写名称：`'MODELSCOPE'`, `'ZHIPU'`, `'OPENAI'`
3. 数据库拒绝大写值，因为枚举类型中没有定义

## 解决方案

### 1. 修改模型定义

移除 `values_callable` 参数，让 SQLAlchemy 使用默认行为（存储枚举名称）。

**文件**: `backend/models.py`

**修改前**:
```python
provider = Column(SQLEnum(ServiceProvider, values_callable=lambda x: [e.value for e in x]), ...)
function_type = Column(SQLEnum(FunctionType, values_callable=lambda x: [e.value for e in x]), ...)
```

**修改后**:
```python
provider = Column(SQLEnum(ServiceProvider), ...)
function_type = Column(SQLEnum(FunctionType), ...)
```

### 2. 创建数据库迁移

由于数据库中的枚举类型已经创建为使用小写值，我们需要创建一个迁移来更新它们。

**文件**: `backend/alembic/versions/update_api_key_enums.py`

迁移脚本会：
1. 创建新的枚举类型（使用大写名称）
2. 更新 `api_keys` 表，将现有数据从小写转换为大写
3. 删除旧的枚举类型
4. 重命名新的枚举类型

## 执行迁移

### 步骤 1: 更新迁移脚本的 revision ID

打开 `backend/alembic/versions/update_api_key_enums.py`，找到这一行：

```python
down_revision = None  # 设置为你的上一个迁移ID
```

将 `None` 替换为你的最新迁移 ID。你可以通过以下命令查看：

```bash
cd backend
alembic history
```

找到最新的迁移 ID，然后更新脚本：

```python
down_revision = 'your_latest_migration_id'  # 例如: 'abc123def456'
```

### 步骤 2: 运行迁移

```bash
cd backend
alembic upgrade head
```

### 步骤 3: 验证迁移

连接到数据库并检查枚举类型：

```sql
-- 查看 ServiceProvider 枚举类型
SELECT enum_range(NULL::serviceprovider);
-- 应该返回: {MODELSCOPE,ZHIPU,OPENAI}

-- 查看 FunctionType 枚举类型
SELECT enum_range(NULL::functiontype);
-- 应该返回: {TEXT_GENERATION,IMAGE_GENERATION,SPEECH_SYNTHESIS,SPEECH_RECOGNITION}

-- 查看现有数据
SELECT provider, function_type FROM api_keys;
-- 所有值应该是大写的
```

## 迁移详情

### 升级过程（upgrade）

1. **创建新枚举类型**:
   ```sql
   CREATE TYPE serviceprovider_new AS ENUM ('MODELSCOPE', 'ZHIPU', 'OPENAI');
   CREATE TYPE functiontype_new AS ENUM ('TEXT_GENERATION', 'IMAGE_GENERATION', 'SPEECH_SYNTHESIS', 'SPEECH_RECOGNITION');
   ```

2. **转换现有数据**:
   ```sql
   ALTER TABLE api_keys 
   ALTER COLUMN provider TYPE serviceprovider_new 
   USING (CASE 
       WHEN provider::text = 'modelscope' THEN 'MODELSCOPE'::serviceprovider_new
       WHEN provider::text = 'zhipu' THEN 'ZHIPU'::serviceprovider_new
       WHEN provider::text = 'openai' THEN 'OPENAI'::serviceprovider_new
   END);
   ```

3. **删除旧枚举类型**:
   ```sql
   DROP TYPE serviceprovider CASCADE;
   DROP TYPE functiontype CASCADE;
   ```

4. **重命名新枚举类型**:
   ```sql
   ALTER TYPE serviceprovider_new RENAME TO serviceprovider;
   ALTER TYPE functiontype_new RENAME TO functiontype;
   ```

### 降级过程（downgrade）

如果需要回滚，迁移脚本会：
1. 创建旧的枚举类型（小写值）
2. 将数据从大写转换回小写
3. 删除新的枚举类型
4. 重命名旧的枚举类型

## 注意事项

### 1. 数据备份

在运行迁移之前，建议备份数据库：

```bash
pg_dump -U your_username -d your_database > backup_before_migration.sql
```

### 2. 现有数据

如果 `api_keys` 表中已经有数据，迁移脚本会自动将它们从小写转换为大写。

### 3. 应用重启

运行迁移后，需要重启后端应用以加载新的模型定义：

```bash
# 如果使用 uvicorn
pkill -f uvicorn
python -m uvicorn main:app --reload

# 或者直接重启服务
```

### 4. 前端缓存

确保清除浏览器缓存或使用无痕模式测试，以确保前端使用最新的代码。

## 验证修复

修复后，应该能够成功添加 API 密钥：

1. 重启后端服务
2. 清除浏览器缓存
3. 登录系统
4. 进入"API密钥"页面
5. 点击"添加密钥"
6. 选择服务商和功能类型
7. 输入 API 密钥
8. 点击"添加"
9. 应该成功添加，不再出现枚举错误

## 故障排除

### 问题 1: 迁移失败 - 枚举类型已存在

**错误**: `type "serviceprovider_new" already exists`

**解决方案**:
```sql
DROP TYPE IF EXISTS serviceprovider_new CASCADE;
DROP TYPE IF EXISTS functiontype_new CASCADE;
```

然后重新运行迁移。

### 问题 2: 无法删除旧枚举类型

**错误**: `cannot drop type serviceprovider because other objects depend on it`

**解决方案**: 使用 `CASCADE` 选项（迁移脚本已包含）。

### 问题 3: 数据转换失败

**错误**: `invalid input value for enum`

**原因**: 数据库中有不在 CASE 语句中的值。

**解决方案**: 检查数据库中的实际值：
```sql
SELECT DISTINCT provider, function_type FROM api_keys;
```

然后更新迁移脚本的 CASE 语句以包含所有值。

## 相关文件

- `backend/models.py` - 数据模型定义（已修复）
- `backend/routers/api_keys_router.py` - API 密钥路由（已修复）
- `backend/alembic/versions/update_api_key_enums.py` - 数据库迁移脚本（新建）

## 总结

这个问题的根源是模型定义中使用了 `values_callable` 参数，导致数据库枚举类型使用小写值。修复需要：

1. 移除模型定义中的 `values_callable` 参数
2. 创建数据库迁移来更新枚举类型
3. 运行迁移并重启应用

修复后，系统将使用大写的枚举名称，与 Python 枚举的标准命名规范一致。
