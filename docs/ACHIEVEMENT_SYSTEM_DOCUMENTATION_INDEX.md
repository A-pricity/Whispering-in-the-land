# 成就系统文档索引

## 概述

本文档索引提供了成就系统所有相关文档的快速导航，帮助不同角色的用户快速找到所需信息。

---

## 文档分类

### 用户文档

#### 教师用户
- **[教师端使用手册 - 成就系统章节](USER_MANUAL_TEACHER.md#成就系统)**
  - 成就系统概述
  - 查看和筛选成就
  - 成就类型说明
  - 成就解锁和进度追踪
  - 使用技巧

#### 学生用户
- **[学生端使用手册](USER_MANUAL_STUDENT.md)** （待更新）
  - 查看个人成就
  - 成就进度追踪
  - 成就解锁通知

### 开发文档

#### API文档
- **[API文档 - 成就系统接口](API_DOCUMENTATION.md#成就系统接口)**
  - 用户端点（获取成就列表、统计、进度等）
  - 管理员端点（追溯解锁、健康检查等）
  - WebSocket通知格式
  - 请求和响应示例

#### 系统使用指南
- **[成就系统使用指南](../backend/ACHIEVEMENT_SYSTEM_USAGE.md)**
  - 功能特性说明
  - API接口详解
  - WebSocket通知
  - 触发条件配置
  - 模块集成方法
  - 前端集成建议

### 管理员文档

#### 操作指南
- **[成就系统管理员操作指南](ACHIEVEMENT_ADMIN_GUIDE.md)**
  - 追溯解锁功能使用
  - 系统健康检查
  - 成就管理（创建、编辑、删除）
  - 故障排查
  - 最佳实践
  - 命令行工具

#### 配置指南
- **[成就系统配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md)**
  - 系统架构说明
  - 环境变量配置
  - 成就定义配置
  - 触发条件配置
  - 模块集成配置
  - 性能优化配置
  - 监控和日志配置
  - 部署配置

---

## 快速导航

### 我想...

#### 作为教师用户

**查看我的成就**
→ [教师端使用手册 - 查看成就](USER_MANUAL_TEACHER.md#查看成就)

**了解成就类型**
→ [教师端使用手册 - 成就类型](USER_MANUAL_TEACHER.md#成就类型)

**查看成就进度**
→ [教师端使用手册 - 成就进度追踪](USER_MANUAL_TEACHER.md#成就进度追踪)

#### 作为管理员

**执行追溯解锁**
→ [管理员操作指南 - 追溯解锁功能](ACHIEVEMENT_ADMIN_GUIDE.md#追溯解锁功能)

**检查系统健康状态**
→ [管理员操作指南 - 系统健康检查](ACHIEVEMENT_ADMIN_GUIDE.md#成就系统健康检查)

**创建新成就**
→ [管理员操作指南 - 成就管理](ACHIEVEMENT_ADMIN_GUIDE.md#成就管理)

**排查问题**
→ [管理员操作指南 - 故障排查](ACHIEVEMENT_ADMIN_GUIDE.md#故障排查)

#### 作为开发者

**调用成就API**
→ [API文档 - 成就系统接口](API_DOCUMENTATION.md#成就系统接口)

**集成成就系统到新模块**
→ [配置指南 - 模块集成配置](ACHIEVEMENT_CONFIGURATION_GUIDE.md#模块集成配置)

**配置触发条件**
→ [配置指南 - 触发条件配置](ACHIEVEMENT_CONFIGURATION_GUIDE.md#触发条件配置)

**添加新的事件类型**
→ [配置指南 - 添加新的事件类型](ACHIEVEMENT_CONFIGURATION_GUIDE.md#添加新的事件类型)

**优化性能**
→ [配置指南 - 性能优化配置](ACHIEVEMENT_CONFIGURATION_GUIDE.md#性能优化配置)

**配置日志和监控**
→ [配置指南 - 监控和日志配置](ACHIEVEMENT_CONFIGURATION_GUIDE.md#监控和日志配置)

---

## 功能特性索引

### 核心功能

| 功能 | 用户文档 | 开发文档 | 管理员文档 |
|------|---------|---------|-----------|
| 成就列表查看 | [教师手册](USER_MANUAL_TEACHER.md#查看成就) | [API文档](API_DOCUMENTATION.md#获取成就列表) | - |
| 成就进度追踪 | [教师手册](USER_MANUAL_TEACHER.md#成就进度追踪) | [API文档](API_DOCUMENTATION.md#获取成就进度详情) | - |
| 按类别筛选 | [教师手册](USER_MANUAL_TEACHER.md#成就筛选) | [API文档](API_DOCUMENTATION.md#按类别获取成就) | - |
| 追溯解锁 | - | [使用指南](../backend/ACHIEVEMENT_SYSTEM_USAGE.md) | [操作指南](ACHIEVEMENT_ADMIN_GUIDE.md#追溯解锁功能) |
| 系统健康检查 | - | [API文档](API_DOCUMENTATION.md#管理员---健康检查) | [操作指南](ACHIEVEMENT_ADMIN_GUIDE.md#成就系统健康检查) |
| WebSocket通知 | [教师手册](USER_MANUAL_TEACHER.md#解锁通知) | [API文档](API_DOCUMENTATION.md#websocket接口) | - |

### 成就类型

| 类型 | 说明 | 文档链接 |
|------|------|---------|
| 学习类 | 测验、成绩相关成就 | [教师手册](USER_MANUAL_TEACHER.md#学习类成就) |
| 教学类 | 教学材料、课程设计、测验创建 | [教师手册](USER_MANUAL_TEACHER.md#教学类成就) |
| 诗词类 | 诗词收藏、意境图像生成 | [教师手册](USER_MANUAL_TEACHER.md#诗词类成就) |

### 事件类型

| 事件类型 | 说明 | 配置示例 |
|---------|------|---------|
| quiz_completed | 完成测验 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#quiz_completed---完成测验) |
| high_score | 获得高分 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#high_score---获得高分) |
| perfect_score | 获得满分 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#perfect_score---获得满分) |
| material_generated | 生成教学材料 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#material_generated---生成教学材料) |
| exercise_generated | 生成练习题 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#exercise_generated---生成练习题) |
| quiz_created | 创建测验 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#quiz_created---创建测验) |
| course_design_created | 创建课程设计 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#course_design_created---创建课程设计) |
| poetry_added | 添加诗词 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#poetry_added---添加诗词) |
| image_generated | 生成意境图像 | [配置指南](ACHIEVEMENT_CONFIGURATION_GUIDE.md#image_generated---生成诗词意境图像) |

---

## 常见任务指南

### 初次部署

1. [配置环境变量](ACHIEVEMENT_CONFIGURATION_GUIDE.md#环境变量配置)
2. [创建数据库表和索引](ACHIEVEMENT_CONFIGURATION_GUIDE.md#数据库表结构)
3. [初始化默认成就](../backend/ACHIEVEMENT_SYSTEM_USAGE.md#初始化默认成就)
4. [执行追溯解锁](ACHIEVEMENT_ADMIN_GUIDE.md#为所有用户追溯解锁)
5. [验证系统健康](ACHIEVEMENT_ADMIN_GUIDE.md#执行健康检查)

### 添加新成就

1. [设计成就](ACHIEVEMENT_ADMIN_GUIDE.md#新增成就的流程)
2. [配置触发条件](ACHIEVEMENT_CONFIGURATION_GUIDE.md#触发条件配置)
3. [创建成就](ACHIEVEMENT_ADMIN_GUIDE.md#创建新成就)
4. [测试成就](ACHIEVEMENT_ADMIN_GUIDE.md#新增成就的流程)
5. [执行追溯解锁](ACHIEVEMENT_ADMIN_GUIDE.md#解锁特定成就)

### 集成新模块

1. [添加事件类型](ACHIEVEMENT_CONFIGURATION_GUIDE.md#添加新的事件类型)
2. [配置模块集成](ACHIEVEMENT_CONFIGURATION_GUIDE.md#模块集成配置)
3. [添加错误处理](ACHIEVEMENT_CONFIGURATION_GUIDE.md#错误处理配置)
4. [测试触发逻辑](../backend/ACHIEVEMENT_SYSTEM_USAGE.md#集成到业务流程)

### 故障排查

1. [检查常见问题](ACHIEVEMENT_ADMIN_GUIDE.md#故障排查)
2. [查看日志](ACHIEVEMENT_CONFIGURATION_GUIDE.md#日志配置)
3. [执行健康检查](ACHIEVEMENT_ADMIN_GUIDE.md#执行健康检查)
4. [联系技术支持](ACHIEVEMENT_ADMIN_GUIDE.md#技术支持)

---

## 版本历史

### v2.0.0 (2024-01-15) - 成就系统增强
- ✨ 新增成就进度追踪功能
- ✨ 新增按类别获取成就接口
- ✨ 新增追溯解锁机制
- ✨ 新增系统健康检查
- ✨ 集成课程设计模块
- ✨ 集成测验创建模块
- ✨ 集成诗词意境图像模块
- 📝 完善文档体系

### v1.0.0 (2024-01-01) - 初始版本
- 🎉 成就系统基础功能
- 🎉 自动解锁机制
- 🎉 WebSocket实时通知
- 🎉 基础API接口

---

## 技术支持

### 问题反馈

如果您在使用过程中遇到问题，请按以下方式反馈：

1. **查阅文档**: 首先查看相关文档是否有解决方案
2. **查看日志**: 检查系统日志获取错误信息
3. **联系支持**: 
   - 邮箱: support@poetry-platform.com
   - 在线客服: 工作日 9:00-18:00
   - 问题追踪: https://github.com/poetry-platform/issues

### 文档贡献

欢迎贡献文档改进：

1. Fork 项目仓库
2. 创建文档分支
3. 提交改进内容
4. 发起 Pull Request

---

## 附录

### 相关资源

- [项目主页](https://poetry-platform.com)
- [开发者文档](DEVELOPER_GUIDE.md)
- [API参考](API_DOCUMENTATION.md)
- [部署指南](../DEPLOYMENT.md)

### 术语表

| 术语 | 说明 |
|------|------|
| Achievement | 成就定义 |
| UserAchievement | 用户成就记录 |
| Trigger Condition | 触发条件 |
| Progress | 进度（0-100） |
| Retroactive Unlock | 追溯解锁 |
| Event Type | 事件类型 |
| Threshold | 阈值 |
| WebSocket | 实时通信协议 |

---

**最后更新**: 2024-01-15
**文档版本**: 2.0.0
