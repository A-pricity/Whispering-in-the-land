# API Keys 枚举值修复

## 问题描述

在添加 API 密钥时出现数据库错误：
```
invalid input value for enum serviceprovider: "modelscope"
```

## 问题原因

前端和后端的枚举值大小写不一致：

**后端（models.py）**:
```python
class ServiceProvider(str, enum.Enum):
    """AI服务提供商"""
    MODELSCOPE = "modelscope"  # 枚举名称是大写
    ZHIPU = "zhipu"
    OPENAI = "openai"

class FunctionType(str, enum.Enum):
    """AI功能类型"""
    TEXT_GENERATION = "text_generation"  # 枚举名称是大写
    IMAGE_GENERATION = "image_generation"
    SPEECH_SYNTHESIS = "speech_synthesis"
    SPEECH_RECOGNITION = "speech_recognition"
```

**前端（ApiKeys.vue）- 修复前**:
```javascript
const providerNames = {
  modelscope: '魔搭 ModelScope',  // 使用小写
  zhipu: '智谱 Zhipu',
  openai: 'OpenAI'
}

const functionTypeNames = {
  text_generation: '文本生成',  // 使用小写
  image_generation: '图像生成',
  speech_synthesis: '语音合成',
  speech_recognition: '语音识别'
}
```

虽然后端枚举的值（value）是小写的，但在数据库中存储的是枚举的名称（name），即大写形式。

## 解决方案

修改前端代码，使用大写的枚举名称与后端保持一致。

### 修改内容

文件: `frontend/src/views/ApiKeys.vue`

**修改前**:
```javascript
// 服务商配置
const providerNames = {
  modelscope: '魔搭 ModelScope',
  zhipu: '智谱 Zhipu',
  openai: 'OpenAI'
}

const providerDescriptions = {
  modelscope: '阿里云魔搭社区',
  zhipu: '智谱AI GLM系列',
  openai: 'OpenAI GPT系列'
}

// 功能类型配置
const functionTypeNames = {
  text_generation: '文本生成',
  image_generation: '图像生成',
  speech_synthesis: '语音合成',
  speech_recognition: '语音识别'
}

const functionTypeColors = {
  text_generation: 'primary',
  image_generation: 'success',
  speech_synthesis: 'warning',
  speech_recognition: 'info'
}
```

**修改后**:
```javascript
// 服务商配置
const providerNames = {
  MODELSCOPE: '魔搭 ModelScope',
  ZHIPU: '智谱 Zhipu',
  OPENAI: 'OpenAI'
}

const providerDescriptions = {
  MODELSCOPE: '阿里云魔搭社区',
  ZHIPU: '智谱AI GLM系列',
  OPENAI: 'OpenAI GPT系列'
}

// 功能类型配置
const functionTypeNames = {
  TEXT_GENERATION: '文本生成',
  IMAGE_GENERATION: '图像生成',
  SPEECH_SYNTHESIS: '语音合成',
  SPEECH_RECOGNITION: '语音识别'
}

const functionTypeColors = {
  TEXT_GENERATION: 'primary',
  IMAGE_GENERATION: 'success',
  SPEECH_SYNTHESIS: 'warning',
  SPEECH_RECOGNITION: 'info'
}
```

## 技术说明

### Python 枚举的存储方式

在 SQLAlchemy 中使用 Python 枚举时，默认情况下会将枚举的名称（name）存储到数据库中，而不是值（value）。

例如：
```python
class ServiceProvider(str, enum.Enum):
    MODELSCOPE = "modelscope"
```

- `ServiceProvider.MODELSCOPE.name` = `"MODELSCOPE"` (存储到数据库)
- `ServiceProvider.MODELSCOPE.value` = `"modelscope"` (不存储)

### 为什么会出现这个问题？

1. 后端定义的枚举使用大写名称（如 `MODELSCOPE`）
2. 数据库中存储的是枚举名称（大写）
3. 前端发送的是小写值（如 `modelscope`）
4. 数据库尝试将小写值转换为枚举时失败

### 解决方案的选择

有两种解决方案：

**方案1：修改前端使用大写（已采用）**
- 优点：简单直接，只需修改前端代码
- 缺点：前端代码中使用大写可能不太符合 JavaScript 命名习惯

**方案2：修改后端枚举定义**
```python
class ServiceProvider(str, enum.Enum):
    modelscope = "modelscope"  # 使用小写名称
    zhipu = "zhipu"
    openai = "openai"
```
- 优点：前后端都使用小写，更一致
- 缺点：需要修改数据库枚举类型，可能影响现有数据

我们选择了方案1，因为它更简单且不需要修改数据库。

## 验证方法

修复后，应该能够成功添加 API 密钥：

1. 登录系统
2. 进入"API密钥"页面
3. 点击"添加密钥"
4. 选择服务商（如"魔搭 ModelScope"）
5. 选择功能类型（如"文本生成"）
6. 输入 API 密钥
7. 点击"添加"
8. 应该成功添加，不再出现枚举错误

## 相关文件

- `backend/models.py` - 数据模型定义（枚举定义）
- `frontend/src/views/ApiKeys.vue` - API 密钥管理页面（已修复）

## 注意事项

如果将来需要添加新的服务商或功能类型：

1. 在后端 `models.py` 中添加枚举值（使用大写名称）
2. 在前端 `ApiKeys.vue` 中添加对应的显示名称（使用大写键）
3. 确保前后端的枚举名称保持一致

例如，添加新服务商 "BAIDU"：

**后端**:
```python
class ServiceProvider(str, enum.Enum):
    MODELSCOPE = "modelscope"
    ZHIPU = "zhipu"
    OPENAI = "openai"
    BAIDU = "baidu"  # 新增
```

**前端**:
```javascript
const providerNames = {
  MODELSCOPE: '魔搭 ModelScope',
  ZHIPU: '智谱 Zhipu',
  OPENAI: 'OpenAI',
  BAIDU: '百度文心'  // 新增
}
```
