# 诗词意境图像生成 API 快速入门

## 快速开始

### 1. 生成图像（最简单的例子）

```python
import requests

# 配置
API_BASE = "http://localhost:8000/api/v1"
TOKEN = "your_jwt_token"

# 生成图像
response = requests.post(
    f"{API_BASE}/poetry-images/generate",
    headers={"Authorization": f"Bearer {TOKEN}"},
    json={
        "poetry_id": "your_poetry_uuid",
        "generation_type": "teacher_teaching",
        "style": "ink_wash",
        "size": "1024x1024",
        "quality": "hd",
        "provider": "modelscope"
    }
)

task_id = response.json()["task_id"]
print(f"任务已创建: {task_id}")
```

### 2. 查询任务状态

```python
# 查询任务
status_response = requests.get(
    f"{API_BASE}/poetry-images/tasks/{task_id}",
    headers={"Authorization": f"Bearer {TOKEN}"}
)

status = status_response.json()
print(f"状态: {status['status']}")
print(f"进度: {status['progress']}%")

if status['status'] == 'completed':
    image_id = status['result_image_id']
    print(f"图像已生成: {image_id}")
```

### 3. 获取图像详情

```python
# 获取图像
image_response = requests.get(
    f"{API_BASE}/poetry-images/{image_id}",
    headers={"Authorization": f"Bearer {TOKEN}"}
)

image = image_response.json()
print(f"图像URL: {image['image_url']}")
print(f"风格: {image['style']}")
print(f"版本: {image['version']}")
```

### 4. 微调图像

```python
# 微调图像（让月光更明亮）
refine_response = requests.post(
    f"{API_BASE}/poetry-images/{image_id}/refine",
    headers={"Authorization": f"Bearer {TOKEN}"},
    json={
        "refinement_type": "adjust_lighting",
        "refinement_instruction": "让月光更明亮一些",
        "strength": 0.7
    }
)

refine_task_id = refine_response.json()["task_id"]
print(f"微调任务已创建: {refine_task_id}")
```

### 5. 获取图像列表

```python
# 获取我的所有图像
list_response = requests.get(
    f"{API_BASE}/poetry-images",
    headers={"Authorization": f"Bearer {TOKEN}"},
    params={
        "page": 1,
        "page_size": 20,
        "style": "ink_wash"  # 可选筛选
    }
)

images = list_response.json()
print(f"总计: {images['total']} 个图像")
for img in images['images']:
    print(f"- {img['id']}: {img['poetry']['title']}")
```

## 常用场景

### 场景1: 教师生成教学图像

```python
def generate_teaching_image(poetry_id, description=None):
    """教师生成教学用图"""
    response = requests.post(
        f"{API_BASE}/poetry-images/generate",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "poetry_id": poetry_id,
            "generation_type": "teacher_teaching",
            "user_description": description,
            "style": "ink_wash",
            "size": "1024x1024",
            "quality": "hd",
            "provider": "modelscope"
        }
    )
    return response.json()["task_id"]
```

### 场景2: 学生创作意境图

```python
def create_student_artwork(poetry_id, my_interpretation):
    """学生根据自己的理解创作"""
    response = requests.post(
        f"{API_BASE}/poetry-images/generate",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "poetry_id": poetry_id,
            "generation_type": "student_creative",
            "user_description": my_interpretation,
            "style": "modern_illustration",
            "size": "1024x1024",
            "quality": "standard",
            "provider": "zhipu"
        }
    )
    return response.json()["task_id"]
```

### 场景3: 知识融合图像

```python
def generate_knowledge_fusion_image(poetry_id, knowledge_points):
    """生成融合知识点的图像"""
    response = requests.post(
        f"{API_BASE}/poetry-images/generate",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "poetry_id": poetry_id,
            "generation_type": "knowledge_fusion",
            "knowledge_points": knowledge_points,  # ["意象:月", "情感:思乡"]
            "style": "gongbi",
            "size": "1024x1024",
            "quality": "hd",
            "provider": "modelscope"
        }
    )
    return response.json()["task_id"]
```

### 场景4: 图像不满意，重新生成

```python
def regenerate_with_adjustment(image_id, adjustment):
    """基于调整指令重新生成"""
    response = requests.post(
        f"{API_BASE}/poetry-images/{image_id}/regenerate",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "adjustment_instruction": adjustment,
            "regeneration_mode": "full",
            "style": "watercolor",  # 可以改变风格
            "size": "1792x1024"     # 可以改变尺寸
        }
    )
    return response.json()["task_id"]
```

### 场景5: 分享图像到班级

```python
def share_to_class(image_id, class_id, description):
    """教师分享图像到班级"""
    response = requests.post(
        f"{API_BASE}/poetry-images/{image_id}/share",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "class_id": class_id,
            "description": description
        }
    )
    return response.json()
```

### 场景6: 查看版本历史

```python
def get_version_history(image_id):
    """获取图像的所有版本"""
    response = requests.get(
        f"{API_BASE}/poetry-images/{image_id}/versions",
        headers={"Authorization": f"Bearer {TOKEN}"}
    )
    versions = response.json()
    
    print(f"共有 {len(versions)} 个版本:")
    for v in versions:
        print(f"版本 {v['version']}: {v['created_at']}")
        if v['adjustment_instruction']:
            print(f"  调整: {v['adjustment_instruction']}")
    
    return versions
```

## WebSocket 实时进度

```javascript
// 前端监听图像生成进度
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}`);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'image_generation_progress') {
    console.log(`任务 ${data.task_id}: ${data.status} - ${data.progress}%`);
    console.log(`消息: ${data.message}`);
    
    if (data.status === 'completed') {
      console.log(`图像已生成: ${data.result_image_id}`);
      // 加载图像
      loadImage(data.result_image_id);
    } else if (data.status === 'failed') {
      console.error(`生成失败: ${data.error_message}`);
    }
  }
};
```

## 错误处理

```python
def generate_image_with_error_handling(poetry_id):
    """带错误处理的图像生成"""
    try:
        response = requests.post(
            f"{API_BASE}/poetry-images/generate",
            headers={"Authorization": f"Bearer {TOKEN}"},
            json={
                "poetry_id": poetry_id,
                "generation_type": "teacher_teaching",
                "style": "ink_wash",
                "size": "1024x1024",
                "quality": "hd",
                "provider": "modelscope"
            }
        )
        
        if response.status_code == 200:
            return response.json()["task_id"]
        elif response.status_code == 400:
            error = response.json()
            print(f"请求参数错误: {error['error']['message']}")
        elif response.status_code == 401:
            print("未认证，请先登录")
        elif response.status_code == 403:
            print("权限不足")
        elif response.status_code == 404:
            print("诗词不存在")
        else:
            print(f"服务器错误: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"网络错误: {e}")
    
    return None
```

## 完整工作流示例

```python
import time

def complete_workflow_example():
    """完整的图像生成工作流"""
    
    # 1. 生成图像
    print("1. 生成图像...")
    task_id = generate_teaching_image(
        poetry_id="your_poetry_uuid",
        description="强调月光的清冷感"
    )
    
    # 2. 轮询任务状态
    print("2. 等待生成完成...")
    while True:
        status = requests.get(
            f"{API_BASE}/poetry-images/tasks/{task_id}",
            headers={"Authorization": f"Bearer {TOKEN}"}
        ).json()
        
        print(f"   状态: {status['status']} - {status['progress']}%")
        
        if status['status'] == 'completed':
            image_id = status['result_image_id']
            break
        elif status['status'] == 'failed':
            print(f"   失败: {status['error_message']}")
            return
        
        time.sleep(2)  # 等待2秒后再查询
    
    # 3. 获取图像详情
    print("3. 获取图像详情...")
    image = requests.get(
        f"{API_BASE}/poetry-images/{image_id}",
        headers={"Authorization": f"Bearer {TOKEN}"}
    ).json()
    
    print(f"   图像URL: {image['image_url']}")
    print(f"   生成时间: {image['generation_time']}秒")
    
    # 4. 如果不满意，微调图像
    print("4. 微调图像...")
    refine_task_id = requests.post(
        f"{API_BASE}/poetry-images/{image_id}/refine",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "refinement_type": "adjust_color",
            "refinement_instruction": "增加色彩饱和度",
            "strength": 0.8
        }
    ).json()["task_id"]
    
    # 5. 等待微调完成
    print("5. 等待微调完成...")
    while True:
        status = requests.get(
            f"{API_BASE}/poetry-images/tasks/{refine_task_id}",
            headers={"Authorization": f"Bearer {TOKEN}"}
        ).json()
        
        if status['status'] == 'completed':
            refined_image_id = status['result_image_id']
            print(f"   微调完成: {refined_image_id}")
            break
        
        time.sleep(2)
    
    # 6. 查看版本历史
    print("6. 查看版本历史...")
    versions = get_version_history(image_id)
    
    # 7. 分享到班级（如果是教师）
    print("7. 分享到班级...")
    share_to_class(
        refined_image_id,
        class_id="your_class_uuid",
        description="这是《静夜思》的意境图，注意月光的表现"
    )
    
    print("✓ 完成！")

# 运行完整工作流
complete_workflow_example()
```

## 参数说明

### 生成类型 (generation_type)
- `teacher_teaching`: 教师教学用图
- `student_creative`: 学生创意图
- `knowledge_fusion`: 知识融合图

### 艺术风格 (style)
- `ink_wash`: 水墨画
- `gongbi`: 工笔画
- `oil_painting`: 油画
- `modern_illustration`: 现代插画
- `watercolor`: 水彩画

### 图像尺寸 (size)
- `1024x1024`: 方形
- `1792x1024`: 横向
- `1024x1792`: 纵向

### 图像质量 (quality)
- `standard`: 标准
- `hd`: 高清

### AI服务商 (provider)
- `modelscope`: 魔搭
- `zhipu`: 智谱
- `openai`: OpenAI

### 微调类型 (refinement_type)
- `adjust_color`: 调整色彩
- `adjust_composition`: 调整构图
- `adjust_detail`: 调整细节
- `adjust_lighting`: 调整光影
- `adjust_atmosphere`: 调整氛围

### 再生成模式 (regeneration_mode)
- `full`: 完全重新生成
- `refine`: 微调
- `inpaint`: 局部重绘

## 注意事项

1. **API密钥**: 使用前需要先配置AI服务商的API密钥
2. **异步处理**: 图像生成是异步的，需要轮询或使用WebSocket
3. **权限**: 只有创建者可以更新和删除图像
4. **教师权限**: 只有教师可以分享图像到班级
5. **版本管理**: 重新生成会创建新版本，不会覆盖原图
6. **速率限制**: 注意API调用频率限制

## 更多信息

- 完整API文档: `POETRY_IMAGES_API_REFERENCE.md`
- 实现总结: `TASK_06_API_IMPLEMENTATION_SUMMARY.md`
- 用户指南: `docs/POETRY_IMAGE_GENERATION_USER_GUIDE.md`
