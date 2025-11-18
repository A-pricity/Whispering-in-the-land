# AI适配器修复说明

## 问题描述

您遇到的错误是因为ModelScope适配器尚未完全实现。当系统尝试分析教学大纲时，调用了ModelScope的文本生成功能，但该功能抛出了`NotImplementedError`异常。

## 已完成的修复

✅ **实现了ModelScope适配器的文本生成功能**
- 使用阿里云DashScope API
- 支持通义千问(Qwen)系列模型
- 使用HTTP请求方式调用API

✅ **实现了智谱AI适配器的文本生成功能**
- 使用智谱开放平台API
- 支持GLM-4系列模型
- 使用HTTP请求方式调用API

✅ **OpenAI适配器已经可用**
- 支持GPT系列模型

## 下一步操作

### 1. 确认API密钥配置

您需要确保已经正确配置了API密钥。根据日志显示，系统找到了用户的ModelScope密钥，但调用失败了。

**检查步骤：**

1. 登录平台，进入"个人中心" → "API密钥管理"
2. 确认已添加ModelScope的API密钥
3. 确认该密钥已激活（用于文本生成功能）
4. 确认API密钥是有效的

### 2. 验证API密钥有效性

**ModelScope (阿里云DashScope)**
- 登录 https://dashscope.console.aliyun.com/
- 检查API密钥是否正确
- 确认账户余额充足
- 确认API密钥有调用权限

**智谱AI**
- 登录 https://open.bigmodel.cn/
- 检查API密钥是否正确
- 确认账户余额充足

**OpenAI**
- 登录 https://platform.openai.com/
- 检查API密钥是否正确
- 确认账户有可用额度

### 3. 重启Celery Worker

修复代码后，需要重启Celery worker以加载新代码：

```powershell
# 停止当前运行的Celery worker (按 Ctrl+C)

# 重新启动
cd backend
venv\Scripts\activate
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```

### 4. 重新测试

1. 重启Celery worker后
2. 在平台上重新上传教学大纲
3. 或者对已上传的大纲点击"重新分析"
4. 查看Celery日志，确认是否成功调用AI服务

## API端点说明

### ModelScope (DashScope)
- **端点**: `https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation`
- **认证**: Bearer Token
- **默认模型**: qwen-turbo
- **文档**: https://help.aliyun.com/zh/dashscope/

### 智谱AI
- **端点**: `https://open.bigmodel.cn/api/paas/v4/chat/completions`
- **认证**: Bearer Token
- **默认模型**: glm-4
- **文档**: https://open.bigmodel.cn/dev/api

### OpenAI
- **端点**: `https://api.openai.com/v1/chat/completions`
- **认证**: Bearer Token
- **默认模型**: gpt-3.5-turbo
- **文档**: https://platform.openai.com/docs/api-reference

## 常见问题

### Q: 为什么还是失败？

**可能原因：**
1. API密钥无效或过期
2. 账户余额不足
3. 网络连接问题
4. API限流

**解决方法：**
1. 检查服务商平台的使用记录
2. 查看详细的错误信息
3. 尝试切换到其他服务商
4. 联系服务商客服

### Q: 如何切换服务商？

在"API密钥管理"页面：
1. 添加其他服务商的密钥
2. 激活新的密钥
3. 系统会自动使用新激活的密钥

### Q: 哪个服务商最好？

**推荐顺序（针对中文诗词教学）：**
1. **智谱AI (GLM-4)** - 中文能力强，适合教育场景
2. **ModelScope (通义千问)** - 性价比高，速度快
3. **OpenAI (GPT-4)** - 效果最好，但需要国际网络

## 技术细节

### 请求格式

**ModelScope:**
```json
{
  "model": "qwen-turbo",
  "input": {
    "messages": [
      {"role": "user", "content": "提示词"}
    ]
  },
  "parameters": {
    "temperature": 0.7,
    "max_tokens": 2000,
    "result_format": "message"
  }
}
```

**智谱AI:**
```json
{
  "model": "glm-4",
  "messages": [
    {"role": "user", "content": "提示词"}
  ],
  "temperature": 0.7,
  "max_tokens": 2000
}
```

**OpenAI:**
```json
{
  "model": "gpt-3.5-turbo",
  "messages": [
    {"role": "user", "content": "提示词"}
  ],
  "temperature": 0.7,
  "max_tokens": 2000
}
```

## 测试建议

1. **先测试API密钥**
   - 使用curl或Postman直接调用API
   - 确认密钥可用后再在平台中配置

2. **查看详细日志**
   - Celery worker的日志会显示详细错误信息
   - 根据错误信息定位问题

3. **逐步排查**
   - 先确认网络连接
   - 再确认API密钥
   - 最后确认账户余额

## 更新日志

- **2025-11-11**: 实现ModelScope和智谱AI的文本生成功能
- 使用HTTP请求方式，无需安装额外SDK
- 支持自定义模型、温度、最大token数等参数

---

如有问题，请查看详细的错误日志或联系技术支持。
