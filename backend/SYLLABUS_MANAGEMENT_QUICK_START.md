# 教学大纲管理模块 - 快速开始指南

## 概述

教学大纲管理模块允许教师上传教学大纲文档，系统会自动使用AI提取其中的古诗词信息并入库。

## 前置条件

1. **用户认证**: 需要有效的JWT令牌
2. **AI密钥配置**: 需要配置文本生成功能的API密钥（魔搭/智谱/OpenAI）

### 配置AI密钥

```bash
# 添加API密钥
curl -X POST "http://localhost:8000/api/v1/api-keys" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "zhipu",
    "function_type": "text_generation",
    "api_key": "YOUR_API_KEY",
    "name": "智谱AI密钥"
  }'

# 激活密钥
curl -X PUT "http://localhost:8000/api/v1/api-keys/{key_id}/activate" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 使用流程

### 1. 上传教学大纲

**支持的文件格式**:
- `.docx` - Microsoft Word文档
- `.pdf` - PDF文档
- `.md` - Markdown文档
- `.txt` - 纯文本文档

**文件大小限制**: 最大50MB

**API请求**:
```bash
curl -X POST "http://localhost:8000/api/v1/syllabi/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/syllabus.docx"
```

**响应示例**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "高中古诗文教学大纲.docx",
  "file_type": ".docx",
  "file_size": 1024000,
  "analysis_status": "pending",
  "created_at": "2024-01-01T10:00:00Z",
  "message": "文件上传成功，正在分析中..."
}
```

### 2. 监听分析进度（WebSocket）

系统会通过WebSocket实时推送分析进度：

**连接WebSocket**:
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/{user_id}');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'syllabus_analysis_progress') {
    console.log(`进度: ${data.progress}% - ${data.message}`);
  }
  
  if (data.type === 'syllabus_analysis_completed') {
    console.log('分析完成！', data.result);
  }
  
  if (data.type === 'syllabus_analysis_failed') {
    console.error('分析失败:', data.error);
  }
};
```

**进度事件**:
- 10%: 开始解析文档
- 30%: 文档解析完成，开始AI分析
- 70%: AI分析完成，提取到N首诗词
- 90%: 诗词入库完成
- 100%: 分析完成

### 3. 查看大纲列表

**API请求**:
```bash
curl -X GET "http://localhost:8000/api/v1/syllabi/?page=1&page_size=20" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**响应示例**:
```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "高中古诗文教学大纲.docx",
      "file_type": ".docx",
      "file_size": 1024000,
      "analysis_status": "completed",
      "created_at": "2024-01-01T10:00:00Z",
      "poetry_count": 15
    }
  ],
  "total": 50,
  "page": 1,
  "page_size": 20,
  "pages": 3
}
```

### 4. 查看大纲详情

**API请求**:
```bash
curl -X GET "http://localhost:8000/api/v1/syllabi/{syllabus_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**响应示例**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "高中古诗文教学大纲.docx",
  "file_type": ".docx",
  "file_size": 1024000,
  "analysis_status": "completed",
  "analysis_result": {
    "total_extracted": 15,
    "saved_count": 12,
    "skipped_count": 3,
    "document_length": 5000,
    "task_id": "celery-task-id"
  },
  "created_at": "2024-01-01T10:00:00Z",
  "poetry_list": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "title": "静夜思",
      "author": "李白",
      "dynasty": "唐",
      "grade_level": "primary",
      "created_at": "2024-01-01T10:05:00Z"
    },
    {
      "id": "660e8400-e29b-41d4-a716-446655440002",
      "title": "春晓",
      "author": "孟浩然",
      "dynasty": "唐",
      "grade_level": "primary",
      "created_at": "2024-01-01T10:05:01Z"
    }
  ]
}
```

### 5. 删除大纲

**注意**: 删除大纲会同时删除：
- 物理文件
- 数据库记录
- 关联的诗词
- 诗词的教学材料和练习题

**API请求**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/syllabi/{syllabus_id}" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**响应示例**:
```json
{
  "message": "教学大纲已删除，同时删除了12首关联诗词"
}
```

## 分析状态说明

| 状态 | 说明 |
|-----|------|
| `pending` | 等待分析 |
| `processing` | 分析中 |
| `completed` | 分析完成 |
| `failed` | 分析失败 |

## 常见问题

### Q1: 上传文件后多久能完成分析？

**A**: 取决于文档大小和AI服务响应速度，通常在30秒到2分钟之间。

### Q2: 为什么有些诗词被跳过（skipped）？

**A**: 系统会自动检测重复的诗词（相同标题和作者），避免重复入库。

### Q3: 分析失败怎么办？

**A**: 系统会自动重试3次。如果仍然失败，请检查：
1. 是否配置了AI密钥
2. AI密钥是否有效
3. 文档格式是否正确
4. 文档内容是否包含诗词

### Q4: 支持哪些AI服务商？

**A**: 目前支持：
- 魔搭（ModelScope）
- 智谱（Zhipu）
- OpenAI

### Q5: 如何提高诗词提取的准确性？

**A**: 建议：
1. 使用结构化的文档格式
2. 明确标注诗词标题和作者
3. 使用标准的诗词格式
4. 避免在文档中混入大量非诗词内容

## Python客户端示例

```python
import requests
import json
import time

class SyllabusClient:
    def __init__(self, base_url, token):
        self.base_url = base_url
        self.headers = {
            'Authorization': f'Bearer {token}'
        }
    
    def upload_syllabus(self, file_path):
        """上传教学大纲"""
        url = f'{self.base_url}/api/v1/syllabi/upload'
        
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, headers=self.headers, files=files)
        
        response.raise_for_status()
        return response.json()
    
    def get_syllabus_detail(self, syllabus_id):
        """获取大纲详情"""
        url = f'{self.base_url}/api/v1/syllabi/{syllabus_id}'
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()
    
    def wait_for_analysis(self, syllabus_id, timeout=300):
        """等待分析完成"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            detail = self.get_syllabus_detail(syllabus_id)
            status = detail['analysis_status']
            
            if status == 'completed':
                return detail
            elif status == 'failed':
                raise Exception(f"分析失败: {detail.get('analysis_result', {}).get('error')}")
            
            time.sleep(5)  # 每5秒检查一次
        
        raise TimeoutError("分析超时")
    
    def list_syllabi(self, page=1, page_size=20):
        """获取大纲列表"""
        url = f'{self.base_url}/api/v1/syllabi/'
        params = {'page': page, 'page_size': page_size}
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()
    
    def delete_syllabus(self, syllabus_id):
        """删除大纲"""
        url = f'{self.base_url}/api/v1/syllabi/{syllabus_id}'
        response = requests.delete(url, headers=self.headers)
        response.raise_for_status()
        return response.json()


# 使用示例
if __name__ == '__main__':
    client = SyllabusClient(
        base_url='http://localhost:8000',
        token='YOUR_JWT_TOKEN'
    )
    
    # 上传大纲
    print("上传教学大纲...")
    result = client.upload_syllabus('syllabus.docx')
    syllabus_id = result['id']
    print(f"上传成功，大纲ID: {syllabus_id}")
    
    # 等待分析完成
    print("等待分析完成...")
    detail = client.wait_for_analysis(syllabus_id)
    
    # 显示结果
    print(f"\n分析完成！")
    print(f"提取诗词数: {detail['analysis_result']['total_extracted']}")
    print(f"新增诗词数: {detail['analysis_result']['saved_count']}")
    print(f"跳过诗词数: {detail['analysis_result']['skipped_count']}")
    
    print(f"\n提取的诗词列表:")
    for poetry in detail['poetry_list']:
        print(f"- {poetry['title']} ({poetry['author']})")
```

## JavaScript/TypeScript客户端示例

```typescript
class SyllabusClient {
  private baseUrl: string;
  private token: string;

  constructor(baseUrl: string, token: string) {
    this.baseUrl = baseUrl;
    this.token = token;
  }

  private get headers() {
    return {
      'Authorization': `Bearer ${this.token}`
    };
  }

  async uploadSyllabus(file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${this.baseUrl}/api/v1/syllabi/upload`, {
      method: 'POST',
      headers: this.headers,
      body: formData
    });

    if (!response.ok) {
      throw new Error(`Upload failed: ${response.statusText}`);
    }

    return response.json();
  }

  async getSyllabusDetail(syllabusId: string): Promise<any> {
    const response = await fetch(
      `${this.baseUrl}/api/v1/syllabi/${syllabusId}`,
      { headers: this.headers }
    );

    if (!response.ok) {
      throw new Error(`Get detail failed: ${response.statusText}`);
    }

    return response.json();
  }

  async listSyllabi(page: number = 1, pageSize: number = 20): Promise<any> {
    const url = new URL(`${this.baseUrl}/api/v1/syllabi/`);
    url.searchParams.append('page', page.toString());
    url.searchParams.append('page_size', pageSize.toString());

    const response = await fetch(url.toString(), {
      headers: this.headers
    });

    if (!response.ok) {
      throw new Error(`List failed: ${response.statusText}`);
    }

    return response.json();
  }

  async deleteSyllabus(syllabusId: string): Promise<any> {
    const response = await fetch(
      `${this.baseUrl}/api/v1/syllabi/${syllabusId}`,
      {
        method: 'DELETE',
        headers: this.headers
      }
    );

    if (!response.ok) {
      throw new Error(`Delete failed: ${response.statusText}`);
    }

    return response.json();
  }

  connectWebSocket(userId: string, onMessage: (data: any) => void): WebSocket {
    const ws = new WebSocket(`ws://${this.baseUrl.replace('http://', '')}/ws/${userId}`);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      onMessage(data);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    return ws;
  }
}

// 使用示例
const client = new SyllabusClient('http://localhost:8000', 'YOUR_JWT_TOKEN');

// 上传文件
const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
const file = fileInput.files[0];

client.uploadSyllabus(file).then(result => {
  console.log('上传成功:', result);
  
  // 连接WebSocket监听进度
  const ws = client.connectWebSocket(userId, (data) => {
    if (data.type === 'syllabus_analysis_progress') {
      console.log(`进度: ${data.progress}%`);
    } else if (data.type === 'syllabus_analysis_completed') {
      console.log('分析完成!', data.result);
      ws.close();
    }
  });
});
```

## 错误处理

### 常见错误码

| HTTP状态码 | 错误说明 | 解决方案 |
|-----------|---------|---------|
| 400 | 文件格式不支持 | 检查文件格式是否为 .docx, .pdf, .md, .txt |
| 400 | 文件过大 | 文件大小不能超过50MB |
| 401 | 未授权 | 检查JWT令牌是否有效 |
| 404 | 大纲不存在 | 检查大纲ID是否正确 |
| 500 | 服务器错误 | 稍后重试或联系管理员 |

### 错误响应示例

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "不支持的文件格式。支持的格式: .docx, .pdf, .md, .txt",
    "details": {}
  },
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

## 最佳实践

1. **文件准备**:
   - 使用结构化的文档格式
   - 确保诗词格式规范
   - 文件大小控制在10MB以内

2. **错误处理**:
   - 实现重试机制
   - 监听WebSocket事件
   - 记录错误日志

3. **性能优化**:
   - 避免同时上传大量文件
   - 使用分页查询大纲列表
   - 及时删除不需要的大纲

4. **安全性**:
   - 妥善保管JWT令牌
   - 不要在客户端暴露API密钥
   - 定期更新密码

## 技术支持

如有问题，请查看：
- API文档: http://localhost:8000/docs
- 实施总结: `TASK_06_IMPLEMENTATION_SUMMARY.md`
- 验证脚本: `verify_syllabus_module.py`
