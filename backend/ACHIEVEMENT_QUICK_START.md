# 成就系统快速开始指南

## 快速部署

### 1. 初始化默认成就
```bash
# 确保数据库和Redis正在运行
python backend/init_achievements.py
```

### 2. 启动服务
成就系统已集成到主应用，无需额外配置：
```bash
cd backend
uvicorn main:app --reload
```

### 3. 验证安装
访问API文档查看成就接口：
```
http://localhost:8000/docs#/Achievements
```

## 快速测试

### 测试成就解锁

#### 1. 注册并登录
```bash
# 注册用户
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "role": "student"
  }'

# 登录获取token
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }'
```

#### 2. 查看成就列表
```bash
curl -X GET "http://localhost:8000/api/v1/achievements" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 3. 完成一次测验解锁"初出茅庐"
```bash
# 创建测验
curl -X POST "http://localhost:8000/api/v1/quizzes" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "poetry_id": "POETRY_UUID",
    "question_count": 5
  }'

# 提交测验（会自动触发成就检查）
curl -X POST "http://localhost:8000/api/v1/quizzes/QUIZ_UUID/submit" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "answers": [...]
  }'
```

#### 4. 查看解锁的成就
```bash
curl -X GET "http://localhost:8000/api/v1/achievements/unlocked" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## WebSocket实时通知

### 连接WebSocket
```javascript
const userId = 'YOUR_USER_ID';
const token = 'YOUR_JWT_TOKEN';
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/${userId}?token=${token}`);

ws.onopen = () => {
  console.log('WebSocket connected');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'achievement_unlocked') {
    console.log('🎉 Achievement unlocked:', data.achievement_name);
    // 显示成就解锁动画
    showAchievementNotification(data);
  } else if (data.type === 'achievement_progress') {
    console.log('📊 Progress update:', data.achievement_name, data.progress + '%');
    // 更新进度条
    updateProgressBar(data);
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket disconnected');
};
```

## 管理员操作

### 创建自定义成就
```bash
curl -X POST "http://localhost:8000/api/v1/achievements" \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "学霸之路",
    "description": "连续7天完成测验",
    "icon_url": "https://example.com/icon.png",
    "trigger_condition": {
      "event_type": "consecutive_days",
      "threshold": 7
    },
    "points": 100
  }'
```

### 查看所有成就定义
```bash
curl -X GET "http://localhost:8000/api/v1/achievements/admin/all" \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

### 更新成就
```bash
curl -X PUT "http://localhost:8000/api/v1/achievements/ACHIEVEMENT_UUID" \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "points": 150
  }'
```

### 删除成就
```bash
curl -X DELETE "http://localhost:8000/api/v1/achievements/ACHIEVEMENT_UUID" \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

## 默认成就列表

| 成就名称 | 描述 | 触发条件 | 积分 |
|---------|------|---------|------|
| 初出茅庐 | 完成第一次测验 | 完成1次测验 | 10 |
| 勤学苦练 | 完成10次测验 | 完成10次测验 | 50 |
| 百炼成钢 | 完成100次测验 | 完成100次测验 | 200 |
| 优秀学子 | 获得一次90分以上的成绩 | 得分≥90 | 30 |
| 满分达人 | 获得一次满分 | 获得1次满分 | 50 |
| 完美主义者 | 获得10次满分 | 获得10次满分 | 200 |
| 教学新手 | 生成第一份教学材料 | 生成1份材料 | 10 |
| 备课达人 | 生成50份教学材料 | 生成50份材料 | 100 |
| 资深教师 | 生成200份教学材料 | 生成200份材料 | 300 |
| 题库建设者 | 生成100道练习题 | 生成100道题 | 100 |
| 题库大师 | 生成500道练习题 | 生成500道题 | 300 |
| 诗词收藏家 | 添加10首诗词 | 添加10首诗词 | 50 |
| 诗词博学者 | 添加50首诗词 | 添加50首诗词 | 150 |
| 诗词大师 | 添加200首诗词 | 添加200首诗词 | 500 |

## 常见问题

### Q: 成就没有自动解锁？
A: 检查以下几点：
1. 确认触发条件配置正确
2. 查看日志确认成就检查是否被触发
3. 验证用户行为是否满足条件

### Q: WebSocket通知收不到？
A: 检查：
1. WebSocket连接是否建立成功
2. Redis服务是否正常运行
3. 查看WebSocket连接日志

### Q: 如何添加新的事件类型？
A: 参考`ACHIEVEMENT_SYSTEM_USAGE.md`中的"扩展建议"章节

### Q: 成就进度不更新？
A: 检查：
1. 数据库中的UserAchievement记录
2. 事件触发时是否传递了正确的event_data
3. 查看achievement_service日志

## 相关文档

- **完整使用指南**: `ACHIEVEMENT_SYSTEM_USAGE.md`
- **实施总结**: `TASK_11_ACHIEVEMENT_SYSTEM_SUMMARY.md`
- **API文档**: http://localhost:8000/docs

## 技术支持

如遇问题，请查看：
1. 应用日志: `backend/logs/app.log`
2. 数据库Achievement和UserAchievement表
3. Redis连接状态

## 下一步

1. 根据业务需求添加更多成就
2. 实现前端成就展示页面
3. 添加成就解锁动画效果
4. 实现成就排行榜功能
