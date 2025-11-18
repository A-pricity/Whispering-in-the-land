# 前端项目设置说明

## 已完成的配置

### 1. 项目初始化 ✓
- 使用 Vite 创建 Vue 3 项目
- 安装核心依赖：
  - vue-router@4 (路由管理)
  - pinia (状态管理)
  - element-plus (UI组件库)
  - axios (HTTP客户端)

### 2. 路由系统配置 ✓
**文件**: `src/router/index.js`

- 配置了完整的路由表，包括：
  - 首页、登录、注册
  - 控制台、个人中心
  - API密钥管理
  - 班级管理
  - 诗词库管理
  - 教学大纲管理
  - 在线测验和错题本
  - 成就系统
  - 管理后台
  - 404页面

- 实现了路由守卫：
  - 认证检查 (requiresAuth)
  - 角色权限检查 (roles)
  - 自动重定向到登录页

### 3. 状态管理配置 ✓
**文件**: 
- `src/stores/auth.js` - 用户认证状态
- `src/stores/app.js` - 应用全局状态

**auth store 功能**:
- 登录/注册/登出
- JWT令牌管理
- 用户信息持久化
- 认证状态计算属性

**app store 功能**:
- 全局加载状态
- 侧边栏折叠状态
- 通知消息管理

### 4. Axios HTTP客户端配置 ✓
**文件**: `src/utils/api.js`

**功能**:
- 统一的API基础URL配置
- 请求拦截器：自动添加JWT令牌
- 响应拦截器：
  - 401: 自动登出并跳转登录页
  - 403: 权限不足提示
  - 404: 资源不存在提示
  - 422: 数据验证错误提示
  - 429: 请求频率限制提示
  - 500: 服务器错误提示
- 网络错误处理

### 5. WebSocket客户端配置 ✓
**文件**: `src/utils/websocket.js`

**功能**:
- WebSocket连接管理
- 自动重连机制（最多5次）
- 心跳保持（每30秒）
- 事件监听系统
- 消息发送/接收
- 连接状态管理

### 6. 环境变量配置 ✓
**文件**: 
- `.env.development` - 开发环境
- `.env.production` - 生产环境

**变量**:
- VITE_APP_TITLE: 应用标题
- VITE_API_BASE_URL: API基础URL
- VITE_WS_BASE_URL: WebSocket基础URL

### 7. Vite配置 ✓
**文件**: `vite.config.js`

**配置项**:
- 路径别名 (@指向src目录)
- 开发服务器端口 (5173)
- API代理配置 (避免跨域)
- WebSocket代理配置
- 构建优化配置

### 8. 工具函数 ✓
**文件**: 
- `src/utils/constants.js` - 常量定义
- `src/utils/helpers.js` - 辅助函数

**constants.js 包含**:
- 用户角色常量
- 学段常量
- 题型常量
- 教学材料类型常量
- AI服务提供商常量
- 任务状态常量
- 班级成员状态常量

**helpers.js 包含**:
- 日期时间格式化
- API密钥脱敏
- 邮箱脱敏
- 文件大小格式化
- 防抖/节流函数
- 深拷贝
- 文件下载
- 剪贴板复制

### 9. 页面组件 ✓
已创建所有路由对应的页面组件（占位符）：

**认证相关**:
- Login.vue - 登录页面（已实现基础功能）
- Register.vue - 注册页面（已实现基础功能）

**主要功能页面**:
- Home.vue - 首页
- Dashboard.vue - 控制台
- Profile.vue - 个人中心
- ApiKeys.vue - API密钥管理
- Achievements.vue - 成就中心
- NotFound.vue - 404页面

**子模块页面**:
- classes/ClassList.vue - 班级列表
- poetry/PoetryList.vue - 诗词列表
- syllabus/SyllabusList.vue - 大纲列表
- quiz/QuizList.vue - 测验列表
- quiz/WrongQuestions.vue - 错题本
- admin/AdminPanel.vue - 管理后台

### 10. 主应用配置 ✓
**文件**: 
- `src/main.js` - 应用入口
- `src/App.vue` - 根组件

**main.js 配置**:
- Pinia状态管理集成
- Vue Router集成
- Element Plus UI库集成（中文语言包）
- 全局样式导入

**App.vue 功能**:
- WebSocket自动连接（用户登录后）
- 全局样式重置
- 路由视图容器

## 项目结构

```
frontend/
├── public/                      # 静态资源
├── src/
│   ├── assets/                 # 资源文件
│   ├── components/             # 公共组件（待开发）
│   ├── router/
│   │   └── index.js           # ✓ 路由配置
│   ├── stores/
│   │   ├── auth.js            # ✓ 认证状态
│   │   └── app.js             # ✓ 应用状态
│   ├── utils/
│   │   ├── api.js             # ✓ Axios配置
│   │   ├── websocket.js       # ✓ WebSocket客户端
│   │   ├── constants.js       # ✓ 常量定义
│   │   └── helpers.js         # ✓ 辅助函数
│   ├── views/                  # ✓ 页面组件（占位符）
│   ├── App.vue                 # ✓ 根组件
│   └── main.js                 # ✓ 应用入口
├── .env.development            # ✓ 开发环境变量
├── .env.production             # ✓ 生产环境变量
├── .gitignore                  # ✓ Git忽略配置
├── vite.config.js              # ✓ Vite配置
├── package.json                # ✓ 项目依赖
└── README.md                   # ✓ 项目文档
```

## 使用指南

### 启动开发服务器

```bash
cd frontend
npm run dev
```

访问: http://localhost:5173

### 构建生产版本

```bash
npm run build
```

### 预览生产构建

```bash
npm run preview
```

## 下一步开发任务

根据 tasks.md 文档，接下来需要开发的功能模块：

1. **任务17**: 前端认证与个人中心
   - 完善个人中心页面
   - 实现API密钥管理界面

2. **任务18**: 前端班级管理（教师端）
   - 班级列表和详情页面
   - 学生管理功能

3. **任务19**: 前端班级管理（学生端）
   - 加入班级功能
   - 班级详情查看

4. **任务20**: 前端诗词库模块
   - 诗词列表和搜索
   - 诗词CRUD操作

5. **任务21**: 前端教学大纲模块
   - 大纲上传功能
   - 大纲列表和详情

6. **任务22**: 前端AI内容生成模块
   - 教学材料生成界面
   - 练习题生成界面
   - 课程设计生成界面

7. **任务23**: 前端测验与错题本模块
   - 测验创建和答题
   - 错题本管理

8. **任务24**: 前端成就系统
   - 成就中心界面

9. **任务25**: 前端管理后台
   - 用户管理
   - 成就管理
   - 基础数据管理

## 注意事项

1. **后端依赖**: 确保后端服务运行在 http://localhost:8000
2. **WebSocket**: 需要用户登录后才会建立连接
3. **代理配置**: 开发环境已配置代理，无需担心跨域问题
4. **环境变量**: 生产环境需要修改 .env.production 中的URL

## 技术支持

如有问题，请参考：
- Vue 3 文档: https://vuejs.org/
- Vite 文档: https://vitejs.dev/
- Element Plus 文档: https://element-plus.org/
- Pinia 文档: https://pinia.vuejs.org/
- Vue Router 文档: https://router.vuejs.org/
