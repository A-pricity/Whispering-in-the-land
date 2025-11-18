# API密钥检查功能

## 功能说明

为了提升用户体验，系统在用户使用AI功能前会自动检查是否已配置相应的API密钥。如果未配置，会友好地引导用户前往配置页面。

## 实现的功能

### 1. 后端API

**端点**: `GET /api/v1/api-keys/check/status`

**功能**: 检查当前用户的API密钥配置状态

**响应示例**:
```json
{
  "text_generation": {
    "configured": true,
    "provider": "modelscope"
  },
  "image_generation": {
    "configured": false,
    "provider": null
  }
}
```

### 2. 前端Composable

**文件**: `frontend/src/composables/useApiKeyCheck.js`

**提供的方法**:
- `checkTextGenerationKey()` - 检查文本生成API密钥
- `checkImageGenerationKey()` - 检查图像生成API密钥
- `checkApiKey(functionType, showDialog)` - 通用检查方法

**使用示例**:
```javascript
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const { checkTextGenerationKey } = useApiKeyCheck()

async function handleUpload() {
  // 检查API密钥，如果未配置会自动弹窗引导
  const hasKey = await checkTextGenerationKey()
  if (hasKey) {
    // 继续上传流程
  }
}
```

### 3. 用户体验流程

1. **用户点击"上传大纲"按钮**
2. **系统自动检查API密钥**
   - 如果已配置 → 直接打开上传对话框
   - 如果未配置 → 显示友好提示对话框
3. **提示对话框内容**:
   ```
   检测到您还未配置文本生成功能的API密钥。
   
   使用AI功能需要先配置API密钥，是否现在去配置？
   
   [去配置] [稍后配置]
   ```
4. **用户点击"去配置"** → 自动跳转到个人中心的API密钥管理页面
5. **用户点击"稍后配置"** → 关闭对话框，不执行上传操作

## 已应用的页面

- ✅ 教学大纲上传页面 (`SyllabusList.vue`)
- ✅ 生成教学材料页面 (`TeachingMaterialGenerate.vue`)
- ✅ 生成练习题页面 (`ExerciseGenerate.vue`)
- ✅ 生成课程设计页面 (`CourseDesignGenerate.vue`)

## 待扩展的页面

可以在以下页面应用相同的检查逻辑：

- 生成鼓励语（需要图像生成密钥）
- 其他需要AI功能的页面

## 扩展方法

在任何需要使用AI功能的组件中：

```vue
<script setup>
import { useApiKeyCheck } from '@/composables/useApiKeyCheck'

const { checkTextGenerationKey, checkImageGenerationKey } = useApiKeyCheck()

// 文本生成功能
async function handleTextGeneration() {
  const hasKey = await checkTextGenerationKey()
  if (!hasKey) return
  
  // 执行文本生成逻辑
}

// 图像生成功能
async function handleImageGeneration() {
  const hasKey = await checkImageGenerationKey()
  if (!hasKey) return
  
  // 执行图像生成逻辑
}
</script>
```

## 优势

1. **主动提示**: 在用户操作前就检查，避免操作失败
2. **友好引导**: 清晰告知用户需要配置API密钥，并提供快捷跳转
3. **减少困惑**: 避免用户看到"AI分析失败"等技术性错误信息
4. **提升转化**: 直接引导用户完成配置，提高功能使用率

## 技术细节

### 缓存策略

目前每次检查都会请求后端API。如果需要优化性能，可以考虑：
- 在 Pinia store 中缓存检查结果
- 设置合理的缓存过期时间
- 在用户添加/删除API密钥后清除缓存

### 错误处理

- 网络错误：静默失败，不阻止用户操作
- 用户取消：返回 false，不执行后续操作
- API错误：记录日志，不影响用户体验

## 更新日志

- **2025-11-12**: 初始实现，应用于教学大纲上传功能
