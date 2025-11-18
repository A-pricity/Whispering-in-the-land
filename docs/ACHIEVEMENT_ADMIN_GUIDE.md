# 成就系统管理员操作指南

## 目录

1. [概述](#概述)
2. [追溯解锁功能](#追溯解锁功能)
3. [成就系统健康检查](#成就系统健康检查)
4. [成就管理](#成就管理)
5. [故障排查](#故障排查)
6. [最佳实践](#最佳实践)

---

## 概述

本指南面向系统管理员，介绍如何管理和维护成就系统，特别是追溯解锁功能的使用。

### 什么是追溯解锁

追溯解锁（Retroactive Unlock）是一个管理员工具，用于为已满足成就条件但未解锁的用户补发成就。这在以下场景中特别有用：

- **新增成就后**: 为已满足条件的现有用户解锁新成就
- **系统升级后**: 修复之前未正确触发的成就
- **数据迁移后**: 重新计算用户的成就状态
- **Bug修复后**: 补发因系统问题未解锁的成就

### 功能特性

- **批量处理**: 一次性为所有用户检查和解锁成就
- **单用户处理**: 为特定用户追溯解锁成就
- **特定成就解锁**: 为所有符合条件的用户解锁特定成就
- **详细日志**: 记录所有追溯解锁操作的详细信息
- **实时通知**: 通过WebSocket通知用户新解锁的成就

---

## 追溯解锁功能

### 访问管理界面

1. 使用管理员账户登录系统
2. 进入"管理中心"
3. 点击"成就管理"菜单
4. 进入"追溯解锁"页面

### 为所有用户追溯解锁

**使用场景**: 新增成就后，为所有符合条件的用户解锁

**操作步骤**:

1. 在追溯解锁页面点击"全部用户追溯解锁"按钮
2. 系统显示确认对话框，说明将要执行的操作
3. 确认后，系统开始处理：
   - 遍历所有用户
   - 检查每个用户的所有成就条件
   - 自动解锁满足条件的成就
   - 通过WebSocket通知用户
4. 处理完成后显示结果摘要

**API调用示例**:

```bash
curl -X POST "http://localhost:8000/api/v1/achievements/admin/retroactive-unlock" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json"
```

**响应示例**:

```json
{
  "total_users": 50,
  "processed_users": 50,
  "total_unlocked": 125,
  "details": [
    {
      "user_id": "uuid",
      "username": "teacher1",
      "unlocked_count": 3,
      "unlocked_achievements": [
        "课程设计新手",
        "意境画师",
        "出题达人"
      ]
    }
  ]
}
```

**注意事项**:

- 处理时间取决于用户数量，可能需要几分钟
- 建议在系统低峰期执行
- 操作不可撤销，请谨慎确认
- 已解锁的成就不会重复解锁

### 为特定用户追溯解锁

**使用场景**: 用户反馈成就未正确解锁，需要单独处理

**操作步骤**:

1. 在追溯解锁页面输入用户ID或用户名
2. 点击"搜索用户"
3. 确认用户信息无误
4. 点击"追溯解锁"按钮
5. 系统检查该用户的所有成就条件
6. 自动解锁满足条件的成就
7. 显示解锁结果

**API调用示例**:

```bash
curl -X POST "http://localhost:8000/api/v1/achievements/admin/retroactive-unlock/{user_id}" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json"
```

**响应示例**:

```json
{
  "user_id": "uuid",
  "checked_count": 14,
  "unlocked_count": 3,
  "unlocked_achievements": [
    "初出茅庐",
    "教学新手",
    "诗词收藏家"
  ]
}
```

### 解锁特定成就

**使用场景**: 新增了一个成就，需要为所有符合条件的用户解锁

**操作步骤**:

1. 在成就列表中找到目标成就
2. 点击"批量解锁"按钮
3. 系统显示将要处理的用户数量预估
4. 确认后开始处理：
   - 遍历所有用户
   - 检查是否满足该成就的条件
   - 为符合条件的用户解锁
   - 通过WebSocket通知用户
5. 显示解锁结果

**API调用示例**:

```bash
curl -X POST "http://localhost:8000/api/v1/achievements/admin/unlock-achievement/{achievement_id}" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json"
```

**响应示例**:

```json
{
  "achievement_id": "uuid",
  "achievement_name": "课程设计新手",
  "unlocked_count": 15,
  "user_ids": ["uuid1", "uuid2", "uuid3", "..."]
}
```

**使用建议**:

- 新增成就后立即执行此操作
- 确保成就的触发条件配置正确
- 检查解锁的用户数量是否合理

---

## 成就系统健康检查

### 执行健康检查

**操作步骤**:

1. 进入"成就管理"页面
2. 点击"系统健康检查"按钮
3. 查看检查结果

**API调用示例**:

```bash
curl -X GET "http://localhost:8000/api/v1/achievements/admin/health-check" \
  -H "Authorization: Bearer <admin_token>"
```

**响应示例**:

```json
{
  "status": "healthy",
  "total_achievements": 14,
  "total_users": 50,
  "total_unlocked": 250,
  "average_completion_rate": 42.5,
  "recent_unlocks": 15,
  "issues": []
}
```

### 健康指标说明

**status**: 系统状态
- `healthy`: 系统正常
- `warning`: 有警告但不影响使用
- `error`: 存在严重问题

**total_achievements**: 系统中定义的成就总数

**total_users**: 注册用户总数

**total_unlocked**: 所有用户解锁的成就总数

**average_completion_rate**: 平均成就完成率（百分比）

**recent_unlocks**: 最近24小时内解锁的成就数量

**issues**: 发现的问题列表（如果有）

### 常见问题诊断

**完成率异常低**
- 检查成就触发条件是否过于严格
- 确认成就检查是否正常触发
- 考虑调整成就难度

**最近解锁数为0**
- 检查WebSocket连接是否正常
- 确认成就检查服务是否运行
- 查看错误日志

**用户反馈成就未解锁**
- 使用单用户追溯解锁功能
- 检查该用户的操作记录
- 确认触发条件是否满足

---

## 成就管理

### 查看成就列表

**操作步骤**:

1. 进入"成就管理"页面
2. 查看所有成就定义
3. 显示每个成就的：
   - 名称和描述
   - 触发条件
   - 积分奖励
   - 解锁用户数
   - 平均进度

### 创建新成就

**操作步骤**:

1. 点击"创建成就"按钮
2. 填写成就信息：
   - **名称**: 成就的显示名称
   - **描述**: 成就的详细说明
   - **图标URL**: 成就图标的URL（可选）
   - **积分**: 解锁后获得的积分
   - **触发条件**: JSON格式的触发条件
3. 点击"保存"
4. 建议立即执行"解锁特定成就"操作

**触发条件配置示例**:

```json
{
  "event_type": "quiz_completed",
  "threshold": 10
}
```

**支持的事件类型**:

- `quiz_completed`: 完成测验
- `high_score`: 获得高分（90分以上）
- `perfect_score`: 获得满分
- `material_generated`: 生成教学材料
- `exercise_generated`: 生成练习题
- `poetry_added`: 添加诗词
- `course_design_created`: 创建课程设计
- `quiz_created`: 创建测验
- `image_generated`: 生成诗词意境图像

### 编辑成就

**操作步骤**:

1. 在成就列表中找到目标成就
2. 点击"编辑"按钮
3. 修改成就信息
4. 点击"保存"

**注意事项**:

- 修改触发条件后，建议执行追溯解锁
- 不建议修改已广泛解锁的成就
- 修改积分不会影响已解锁的成就

### 删除成就

**操作步骤**:

1. 在成就列表中找到目标成就
2. 点击"删除"按钮
3. 确认删除操作

**注意事项**:

- 删除成就会同时删除所有用户的解锁记录
- 此操作不可恢复
- 建议先禁用成就而不是删除

---

## 故障排查

### 追溯解锁失败

**症状**: 执行追溯解锁后，部分用户未解锁应得的成就

**排查步骤**:

1. 检查错误日志：
   ```bash
   tail -f backend/logs/achievement_service.log
   ```

2. 验证触发条件配置：
   - 确认JSON格式正确
   - 确认event_type拼写正确
   - 确认threshold值合理

3. 检查用户数据：
   - 确认用户确实满足条件
   - 查询数据库验证数据完整性

4. 重试操作：
   - 对失败的用户单独执行追溯解锁

### WebSocket通知未发送

**症状**: 成就解锁了但用户未收到通知

**排查步骤**:

1. 检查WebSocket连接：
   - 确认用户已建立WebSocket连接
   - 查看WebSocket连接日志

2. 检查Redis连接：
   - 确认Redis服务正常运行
   - 测试Redis连接

3. 检查通知发送日志：
   ```bash
   grep "achievement_unlocked" backend/logs/websocket.log
   ```

4. 解决方案：
   - 用户刷新页面可看到已解锁的成就
   - 修复WebSocket连接问题

### 进度计算不准确

**症状**: 成就进度显示与实际不符

**排查步骤**:

1. 检查事件触发：
   - 确认相关操作正确触发了成就检查
   - 查看achievement_service日志

2. 检查数据库记录：
   ```sql
   SELECT * FROM user_achievements 
   WHERE user_id = 'xxx' AND achievement_id = 'xxx';
   ```

3. 重新计算进度：
   - 对该用户执行追溯解锁
   - 系统会重新计算所有成就进度

### 性能问题

**症状**: 追溯解锁执行时间过长

**优化建议**:

1. 分批处理：
   - 不要一次性处理所有用户
   - 按批次执行追溯解锁

2. 在低峰期执行：
   - 选择用户活跃度低的时间段
   - 避免影响正常业务

3. 优化数据库查询：
   - 确保相关表有适当的索引
   - 使用批量查询减少数据库访问

4. 使用后台任务：
   - 将追溯解锁作为后台任务执行
   - 不阻塞用户界面

---

## 最佳实践

### 新增成就的流程

1. **设计成就**
   - 明确成就的目的和意义
   - 设计合理的触发条件
   - 确定适当的积分奖励

2. **创建成就**
   - 在管理界面创建成就
   - 仔细配置触发条件
   - 添加清晰的描述

3. **测试成就**
   - 使用测试账户验证触发逻辑
   - 确认进度计算正确
   - 测试WebSocket通知

4. **追溯解锁**
   - 为现有用户执行追溯解锁
   - 检查解锁数量是否合理
   - 查看用户反馈

5. **监控和调整**
   - 监控成就解锁情况
   - 根据数据调整难度
   - 收集用户反馈

### 定期维护

**每周检查**:
- 执行系统健康检查
- 查看成就解锁统计
- 检查错误日志

**每月检查**:
- 分析成就完成率
- 评估成就难度是否合理
- 考虑新增或调整成就

**季度检查**:
- 全面审查成就系统
- 优化触发条件
- 更新成就内容

### 数据备份

**备份内容**:
- 成就定义（achievements表）
- 用户成就记录（user_achievements表）
- 成就相关日志

**备份频率**:
- 每日自动备份
- 重大操作前手动备份

**恢复测试**:
- 定期测试备份恢复
- 确保数据完整性

### 用户沟通

**新增成就时**:
- 发布公告说明新成就
- 告知用户追溯解锁已执行
- 鼓励用户查看成就中心

**系统维护时**:
- 提前通知用户
- 说明维护内容和时间
- 维护完成后发布公告

**问题处理时**:
- 及时响应用户反馈
- 透明说明问题原因
- 告知解决方案和时间

---

## 命令行工具

### 追溯解锁脚本

创建一个命令行脚本用于批量操作：

```python
# backend/run_retroactive_unlock.py
import asyncio
from sqlalchemy.orm import Session
from database import SessionLocal
from retroactive_unlock_service import RetroactiveUnlockService

async def main():
    db = SessionLocal()
    try:
        service = RetroactiveUnlockService(db)
        
        # 为所有用户追溯解锁
        result = await service.unlock_all_users()
        
        print(f"处理完成:")
        print(f"- 总用户数: {result['total_users']}")
        print(f"- 已处理: {result['processed_users']}")
        print(f"- 总解锁数: {result['total_unlocked']}")
        
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
```

**使用方法**:

```bash
cd backend
python run_retroactive_unlock.py
```

### 健康检查脚本

```bash
# 快速健康检查
curl -X GET "http://localhost:8000/api/v1/achievements/admin/health-check" \
  -H "Authorization: Bearer $(cat .admin_token)" \
  | jq '.'
```

---

## 附录

### 相关文件

- `backend/retroactive_unlock_service.py`: 追溯解锁服务实现
- `backend/achievement_service.py`: 成就业务逻辑
- `backend/routers/achievements_router.py`: 成就API路由
- `backend/logs/achievement_service.log`: 成就系统日志

### 相关文档

- [成就系统使用指南](ACHIEVEMENT_SYSTEM_USAGE.md)
- [API文档](API_DOCUMENTATION.md)
- [教师端使用手册](USER_MANUAL_TEACHER.md)

### 技术支持

如遇到无法解决的问题，请联系技术支持：

- 邮箱: admin@poetry-platform.com
- 技术文档: https://docs.poetry-platform.com
- 问题追踪: https://github.com/poetry-platform/issues

---

**最后更新**: 2024-01-15
