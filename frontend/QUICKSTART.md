# 快速开始指南

## 前置要求

- Node.js 20.19+ 或 22.12+ (当前使用 21.6.2 可能有警告但可运行)
- npm 或 yarn
- 后端服务运行在 http://localhost:8000

## 安装和运行

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

应用将运行在: http://localhost:5173

### 3. 访问应用

打开浏览器访问 http://localhost:5173

## 默认账户（需要后端配置）

根据后端配置，可能需要先注册账户或使用预设的测试账户。

## 主要功能入口

### 教师用户
1. 登录后访问控制台
2. 管理班级 - `/classes`
3. 管理诗词库 - `/poetry`
4. 上传教学大纲 - `/syllabi`
5. 配置API密钥 - `/api-keys`

### 学生用户
1. 登录后访问控制台
2. 加入班级 - `/classes`
3. 参加测验 - `/quizzes`
4. 查看错题本 - `/wrong-questions`
5. 查看成就 - `/achievements`

### 管理员用户
1. 访问管理后台 - `/admin`
2. 管理用户
3. 管理成就
4. 管理基础数据

## 开发模式特性

- 热模块替换 (HMR)
- 自动重新加载
- API代理（避免跨域）
- WebSocket代理
- Vue DevTools支持

## 构建生产版本

```bash
npm run build
```

构建产物将输出到 `dist/` 目录。

## 预览生产构建

```bash
npm run preview
```

## 常见问题

### Q: 无法连接到后端API
A: 确保后端服务运行在 http://localhost:8000，检查 `.env.development` 配置。

### Q: WebSocket连接失败
A: 确保已登录，WebSocket只在用户认证后建立连接。

### Q: 页面显示空白
A: 检查浏览器控制台错误信息，确保所有依赖已正确安装。

### Q: Node.js版本警告
A: 当前使用的Node.js 21.6.2可能显示警告，但不影响开发。建议升级到20.19+或22.12+。

## 项目结构说明

```
frontend/
├── src/
│   ├── router/         # 路由配置
│   ├── stores/         # 状态管理
│   ├── utils/          # 工具函数
│   │   ├── api.js      # HTTP客户端
│   │   ├── websocket.js # WebSocket客户端
│   │   ├── constants.js # 常量
│   │   └── helpers.js  # 辅助函数
│   ├── views/          # 页面组件
│   └── main.js         # 入口文件
├── .env.development    # 开发环境变量
└── vite.config.js      # Vite配置
```

## 下一步

查看 `SETUP.md` 了解详细的配置说明和开发指南。

## 技术栈

- Vue 3 (Composition API)
- Vite
- Element Plus
- Pinia
- Vue Router 4
- Axios
- WebSocket

## 获取帮助

- 查看 README.md 了解项目概述
- 查看 SETUP.md 了解详细配置
- 参考后端API文档: http://localhost:8000/docs
