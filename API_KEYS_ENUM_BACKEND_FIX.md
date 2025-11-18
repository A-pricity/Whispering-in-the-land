# API Keys 枚举转换修复（后端）

## 问题描述

即使修改了前端代码使用大写枚举值，仍然出现数据库错误：
```
invalid input value for enum serviceprovider: "modelscope"
```

日志显示数据库仍然收到小写值：
```
'provider': 'modelscope', 'function_type': 'text_generation'
```

## 根本原因

问题出在后端的枚举转换逻辑上。

### Python 枚举的两种访问方式

Python 枚举有两个属性：
- `name`: 枚举成员的名称（大写）
- `value`: 枚举成员的值（小写）

例如：
```python
class ServiceProvider(str, enum.Enum):
    MODELSCOPE = "modelscope"
    
# 访问方式：
ServiceProvider.MODELSCOPE.name   # "MODELSCOPE"
ServiceProvider.MODELSCOPE.value  # "modelscope"
```

### 枚举的两种构造方式

1. **通过值构造**（原代码使用的方式）：
```python
provider = ServiceProvider("modelscope")  # 通过 value 查找
# 结果：ServiceProvider.MODELSCOPE
```

2. **通过名称构造**（修复后使用的方式）：
```python
provider = ServiceProvider["MODELSCOPE"]  # 通过 name 查找
# 结果：ServiceProvider.MODELSCOPE
```

### 数据库存储方式

SQLAlchemy 在存储枚举到 PostgreSQL 时，默认使用枚举的 **名称（name）**，而不是值（value）。

因此：
- 数据库期望：`"MODELSCOPE"` (name)
- 原代码发送：`"modelscope"` (value)
- 结果：数据库无法识别，报错

## 解决方案

修改后端代码，将输入的字符串转换为大写，然后通过枚举名称来查找枚举成员。

### 修改内容

文件: `backend/routers/api_keys_router.py`

**修改前**:
```python
# 验证服务商和功能类型
try:
    provider = ServiceProvider(key_data.provider)  # 通过 value 查找
except ValueError:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"不支持的服务提供商: {key_data.provider}"
    )

try:
    function_type = FunctionType(key_data.function_type)  # 通过 value 查找
except ValueError:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"不支持的功能类型: {key_data.function_type}"
    )
```

**修改后**:
```python
# 验证服务商和功能类型
# 将输入转换为大写以匹配枚举名称
try:
    provider_name = key_data.provider.upper()
    provider = ServiceProvider[provider_name]  # 通过 name 查找
except (KeyError, AttributeError):
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"不支持的服务提供商: {key_data.provider}。支持的提供商: {[p.name for p in ServiceProvider]}"
    )

try:
    function_type_name = key_data.function_type.upper()
    function_type = FunctionType[function_type_name]  # 通过 name 查找
except (KeyError, AttributeError):
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"不支持的功能类型: {key_data.function_type}。支持的类型: {[f.name for f in FunctionType]}"
    )
```

## 技术细节

### 为什么使用 `ServiceProvider[name]` 而不是 `ServiceProvider(value)`？

1. **数据库兼容性**：
   - PostgreSQL 枚举类型存储的是枚举名称
   - SQLAlchemy 默认使用枚举名称进行序列化

2. **灵活性**：
   - 支持前端发送大写或小写值
   - 通过 `.upper()` 转换确保一致性

3. **错误处理**：
   - 使用 `KeyError` 捕获无效的枚举名称
   - 使用 `AttributeError` 捕获 None 或非字符串输入

### 为什么不修改数据库枚举定义？

有几种可选方案：

**方案1：修改后端转换逻辑（已采用）**
- 优点：不需要修改数据库，向后兼容
- 缺点：需要在代码中进行转换

**方案2：修改 SQLAlchemy 配置使用枚举值**
```python
provider = Column(SQLEnum(ServiceProvider, values_callable=lambda x: [e.value for e in x]))
```
- 优点：数据库存储小写值，更直观
- 缺点：需要修改现有数据库数据

**方案3：修改枚举定义使用小写名称**
```python
class ServiceProvider(str, enum.Enum):
    modelscope = "modelscope"
    zhipu = "zhipu"
    openai = "openai"
```
- 优点：前后端都使用小写
- 缺点：不符合 Python 枚举命名规范（应使用大写）

我们选择方案1，因为它最简单且不需要修改数据库。

## 兼容性

修改后的代码支持以下输入格式：

```python
# 前端发送大写（推荐）
{"provider": "MODELSCOPE", "function_type": "TEXT_GENERATION"}

# 前端发送小写（也支持）
{"provider": "modelscope", "function_type": "text_generation"}

# 前端发送混合大小写（也支持）
{"provider": "ModelScope", "function_type": "Text_Generation"}
```

所有格式都会被转换为大写并正确处理。

## 测试验证

修复后，应该能够成功添加 API 密钥：

1. 清除浏览器缓存或使用无痕模式
2. 登录系统
3. 进入"API密钥"页面
4. 点击"添加密钥"
5. 选择服务商（如"魔搭 ModelScope"）
6. 选择功能类型（如"文本生成"）
7. 输入 API 密钥
8. 点击"添加"
9. 应该成功添加，不再出现枚举错误

## 相关文件

- `backend/routers/api_keys_router.py` - API 密钥路由（已修复）
- `backend/models.py` - 数据模型定义（枚举定义）
- `frontend/src/views/ApiKeys.vue` - API 密钥管理页面

## 注意事项

1. **前端可以使用任意大小写**：后端会自动转换为大写
2. **数据库存储大写名称**：这是 SQLAlchemy 的默认行为
3. **API 响应使用小写值**：通过 `.value` 属性返回小写值给前端

## 完整的数据流

```
前端输入: "modelscope" (小写)
    ↓
后端接收: "modelscope"
    ↓
转换为大写: "MODELSCOPE"
    ↓
查找枚举: ServiceProvider["MODELSCOPE"]
    ↓
获取枚举: ServiceProvider.MODELSCOPE
    ↓
存储到数据库: "MODELSCOPE" (name)
    ↓
从数据库读取: ServiceProvider.MODELSCOPE
    ↓
返回给前端: "modelscope" (value)
```

这样确保了前后端的兼容性和数据库的正确性。
