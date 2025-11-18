# 数据导入脚本使用说明

本目录包含了各种数据导入和初始化脚本，用于快速设置诗词教学平台的基础数据。

## 📋 脚本列表

### 1. 基础数据导入（推荐首次使用）

#### `import_basic_data.py` - 一键导入所有基础数据
**功能：** 批量导入学段、教材版本和成就数据

**使用方法：**
```bash
# Windows
cd backend
venv\Scripts\python.exe scripts\import_basic_data.py

# 或直接运行批处理文件
import_basic_data.bat
```

**导入内容：**
- ✅ 学段数据（3个）：小学、初中、高中
- ✅ 教材版本（18个）：人教版、北师大版、苏教版等
- ✅ 成就数据（21个）：包含学习、测验、练习等各类成就

**特点：**
- 自动跳过已存在的数据，可重复运行
- 使用emoji图标，无需额外图片资源
- 触发条件格式符合前端要求

---

### 2. 用户管理

#### `create_admin.py` - 创建管理员账号
**功能：** 创建系统管理员账号

**使用方法：**
```bash
cd backend
venv\Scripts\python.exe create_admin.py
```

**默认账号信息：**
- 用户名：`admin`
- 密码：`admin123456`
- 邮箱：`admin@poetry-platform.com`

⚠️ **重要：** 首次登录后请立即修改密码！

---

### 3. 诗词数据导入

#### `import_primary_poetry.py` - 导入小学古诗词
**功能：** 批量导入部编人教版小学1-6年级古诗词（44首）

**使用方法：**
```bash
cd backend
venv\Scripts\python.exe scripts\import_primary_poetry.py admin

# 或直接运行批处理文件
import_poetry.bat
```

**导入内容：**
- 一年级上下册：11首
- 二年级上下册：12首
- 三年级上下册：6首
- 四年级上下册：5首
- 五年级上下册：5首
- 六年级上下册：5首

---

### 4. 成就数据更新

#### `update_achievements.py` - 更新成就数据
**功能：** 删除旧成就数据并导入新的成就数据

**使用方法：**
```bash
cd backend
echo yes | venv\Scripts\python.exe scripts\update_achievements.py

# 或直接运行批处理文件
update_achievements.bat
```

⚠️ **警告：** 此操作会删除所有现有成就数据！

---

### 5. 功能类型更新

#### `update_function_type.py` - 更新API密钥功能类型
**功能：** 在数据库中添加语音合成和语音识别功能类型支持

**使用方法：**
```bash
cd backend
venv\Scripts\python.exe scripts\update_function_type.py

# 或直接运行批处理文件
update_function_type.bat
```

**添加的功能类型：**
- `speech_synthesis` - 语音合成
- `speech_recognition` - 语音识别

---

## 🚀 快速开始指南

### 首次部署推荐步骤：

1. **创建管理员账号**
   ```bash
   cd backend
   venv\Scripts\python.exe create_admin.py
   ```

2. **导入基础数据**
   ```bash
   import_basic_data.bat
   ```

3. **导入诗词数据**
   ```bash
   import_poetry.bat
   ```

4. **更新功能类型（如需语音功能）**
   ```bash
   update_function_type.bat
   ```

完成！现在可以使用 `admin/admin123456` 登录系统。

---

## 📊 数据统计

### 当前支持的数据：

| 数据类型 | 数量 | 说明 |
|---------|------|------|
| 学段 | 3 | 小学、初中、高中 |
| 教材版本 | 18 | 覆盖主流教材版本 |
| 成就 | 21 | 包含各类学习成就 |
| 诗词 | 44 | 部编版小学1-6年级 |
| 功能类型 | 4 | 文本生成、图像生成、语音合成、语音识别 |

---

## 🔧 故障排除

### 问题1：找不到管理员用户
**错误信息：** `错误：未找到管理员用户 'admin'`

**解决方法：** 先运行 `create_admin.py` 创建管理员账号

### 问题2：数据库连接失败
**错误信息：** `could not connect to server`

**解决方法：** 
1. 确保PostgreSQL服务正在运行
2. 检查 `.env` 文件中的数据库配置
3. 验证数据库密码是否正确

### 问题3：模块导入错误
**错误信息：** `ModuleNotFoundError`

**解决方法：** 确保在虚拟环境中运行脚本
```bash
cd backend
venv\Scripts\python.exe scripts\xxx.py
```

---

## 📝 注意事项

1. **数据安全**
   - 所有导入脚本都支持重复运行
   - 已存在的数据会自动跳过
   - 建议在导入前备份数据库

2. **管理员权限**
   - 大部分脚本需要管理员账号
   - 确保先创建管理员账号

3. **编码问题**
   - 所有脚本使用UTF-8编码
   - Windows下批处理文件会自动设置编码

4. **环境要求**
   - Python 3.8+
   - PostgreSQL 12+
   - 已安装项目依赖

---

## 🆘 获取帮助

如有问题，请查看：
- 项目文档：`docs/` 目录
- 开发者指南：`docs/DEVELOPER_GUIDE.md`
- 用户手册：`docs/USER_MANUAL_TEACHER.md`
