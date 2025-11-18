# 诗词里的山河古诗文AI教辅备课平台 - 前端

基于 Vue 3 + Vite + Element Plus 构建的现代化前端应用。

## 技术栈

- **框架**: Vue 3 (Composition API)
- **构建工具**: Vite
- **UI组件库**: Element Plus
- **状态管理**: Pinia
- **路由**: Vue Router 4
- **HTTP客户端**: Axios
- **实时通信**: WebSocket

## 项目结构

```
frontend/
├── public/              # 静态资源
├── src/
│   ├── assets/         # 资源文件（图片、样式等）
│   ├── components/     # 公共组件
│   ├── router/         # 路由配置
│   ├── stores/         # Pinia状态管理
│   ├── utils/          # 工具函数
│   │   ├── api.js      # Axios配置和拦截器
│   │   ├── websocket.js # WebSocket客户端
│   │   ├── constants.js # 常量定义
│   │   └── helpers.js  # 辅助函数
│   ├── views/          # 页面组件
│   │   ├── auth/       # 认证相关页面
│   │   ├── classes/    # 班级管理页面
│   │   ├── poetry/     # 诗词管理页面
│   │   ├── syllabus/   # 大纲管理页面
│   │   ├── quiz/       # 测验相关页面
│   │   └── admin/      # 管理后台页面
│   ├── App.vue         # 根组件
│   └── main.js         # 应用入口
├── .env.development    # 开发环境变量
├── .env.production     # 生产环境变量
├── vite.config.js      # Vite配置
└── package.json        # 项目依赖

```

## 环境变量

### 开发环境 (.env.development)
```
VITE_APP_TITLE=诗词里的山河古诗文AI教辅备课平台
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000/ws
```

### 生产环境 (.env.production)
```
VITE_APP_TITLE=诗词里的山河古诗文AI教辅备课平台
VITE_API_BASE_URL=/api/v1
VITE_WS_BASE_URL=ws://your-domain.com/ws
```

## 开发指南

### 安装依赖
```bash
npm install
```

### 启动开发服务器
```bash
npm run dev
```

访问 http://localhost:5173

### 构建生产版本
```bash
npm run build
```

### 预览生产构建
```bash
npm run preview
```

## 核心功能模块

### 1. 认证系统
- 用户登录/注册
- JWT令牌管理
- 路由守卫和权限控制

### 2. 状态管理
- **auth**: 用户认证状态
- **app**: 应用全局状态

### 3. HTTP客户端
- 统一的API请求封装
- 请求/响应拦截器
- 自动令牌注入
- 错误处理

### 4. WebSocket客户端
- 实时消息推送
- 自动重连机制
- 心跳保持
- 事件监听

### 5. 路由系统
- 基于角色的访问控制
- 路由懒加载
- 导航守卫

## 开发规范

### 组件命名
- 使用 PascalCase 命名组件文件
- 组件名应该是多个单词组成

### 代码风格
- 使用 Composition API
- 使用 `<script setup>` 语法
- 优先使用组合式函数

### 提交规范
- feat: 新功能
- fix: 修复bug
- docs: 文档更新
- style: 代码格式调整
- refactor: 重构
- test: 测试相关
- chore: 构建/工具相关

## API接口文档

后端API文档地址: http://localhost:8000/docs

## 注意事项

1. 确保后端服务已启动（默认端口8000）
2. WebSocket连接需要用户登录后才会建立
3. 开发时使用代理避免跨域问题
4. 生产环境需要配置正确的API和WebSocket地址

## 待开发功能

- [ ] 班级管理界面
- [ ] 诗词库管理界面
- [ ] 教学大纲上传和管理
- [ ] AI内容生成界面
- [ ] 在线测验系统
- [ ] 错题本功能
- [ ] 成就系统
- [ ] 管理后台

## 许可证

MIT
