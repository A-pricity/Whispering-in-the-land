# 导航栏菜单优化

## 问题描述

管理员账号登录后，顶部导航栏的"管理后台"菜单项与右侧的用户下拉菜单重叠，导致无法正常点击。

## 问题原因

导航栏中的菜单项过多，特别是管理员账号有额外的"API密钥"和"管理后台"菜单项，导致水平空间不足，菜单项溢出并与用户区域重叠。

## 解决方案

### 1. 启用菜单省略功能

将 Element Plus 菜单的 `ellipsis` 属性从 `false` 改为 `true`，允许菜单在空间不足时自动折叠。

**修改前：**
```vue
<el-menu
  :ellipsis="false"
  class="main-menu"
>
```

**修改后：**
```vue
<el-menu
  :ellipsis="true"
  class="main-menu"
>
```

### 2. 将不常用菜单项移到用户下拉菜单

将"API密钥"和"管理后台"从顶部导航栏移到用户下拉菜单中，减少顶部菜单项数量。

**移除的顶部菜单项：**
```vue
<!-- 移除这两个菜单项 -->
<el-menu-item v-if="isTeacher || isAdmin" index="/api-keys">
  <el-icon><Key /></el-icon>
  <span>API密钥</span>
</el-menu-item>

<el-menu-item v-if="isAdmin" index="/admin">
  <el-icon><Setting /></el-icon>
  <span>管理后台</span>
</el-menu-item>
```

**添加到用户下拉菜单：**
```vue
<el-dropdown-menu>
  <el-dropdown-item command="profile">
    <el-icon><User /></el-icon>
    个人中心
  </el-dropdown-item>
  
  <!-- 新增：API密钥 -->
  <el-dropdown-item v-if="isTeacher || isAdmin" command="api-keys">
    <el-icon><Key /></el-icon>
    API密钥
  </el-dropdown-item>
  
  <!-- 新增：管理后台 -->
  <el-dropdown-item v-if="isAdmin" command="admin" divided>
    <el-icon><Setting /></el-icon>
    管理后台
  </el-dropdown-item>
  
  <el-dropdown-item divided command="logout">
    <el-icon><SwitchButton /></el-icon>
    退出登录
  </el-dropdown-item>
</el-dropdown-menu>
```

### 3. 更新命令处理函数

添加对新菜单项的路由跳转处理。

**修改前：**
```javascript
function handleCommand(command) {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'logout') {
    handleLogout()
  }
}
```

**修改后：**
```javascript
function handleCommand(command) {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'api-keys') {
    router.push('/api-keys')
  } else if (command === 'admin') {
    router.push('/admin')
  } else if (command === 'logout') {
    handleLogout()
  }
}
```

## 优化效果

### 修改前的导航栏结构（管理员）
```
Logo | 首页 | 诗词库 | 教学大纲 | AI生成 | 教学材料 | 练习题管理 | 班级 | 测验 | 成就 | API密钥 | 管理后台 | [用户]
                                                                                    ↑ 重叠区域 ↑
```

### 修改后的导航栏结构（管理员）
```
Logo | 首页 | 诗词库 | 教学大纲 | AI生成 | 教学材料 | 练习题管理 | 班级 | 测验 | 成就 | [用户 ▼]
                                                                                    └─ 个人中心
                                                                                    └─ API密钥
                                                                                    └─ 管理后台
                                                                                    └─ 退出登录
```

## 用户体验改进

1. **减少视觉混乱**：顶部导航栏更简洁，菜单项数量减少
2. **避免重叠**：用户区域有足够的空间，不会被菜单项遮挡
3. **逻辑分组**：将用户相关的功能（个人中心、API密钥、管理后台）集中在用户下拉菜单中
4. **自动适应**：启用 ellipsis 后，菜单会根据屏幕宽度自动调整

## 菜单项优先级

### 保留在顶部导航栏的菜单项（高频使用）
1. 首页
2. 诗词库
3. 教学大纲
4. AI生成（子菜单）
5. 教学材料
6. 练习题管理
7. 班级
8. 测验
9. 错题本（学生）
10. 成就

### 移到用户下拉菜单的菜单项（低频使用）
1. 个人中心
2. API密钥（教师/管理员）
3. 管理后台（管理员）
4. 退出登录

## 响应式行为

- **桌面设备**：所有菜单项正常显示，不会重叠
- **平板设备**：如果空间不足，ellipsis 会自动折叠部分菜单项
- **移动设备**：主菜单隐藏，只显示 Logo 和用户头像

## 相关文件

- `frontend/src/components/Layout.vue` - 布局组件（已优化）

## 测试验证

优化后应该满足：
1. ✅ 管理员登录后，导航栏不会重叠
2. ✅ 所有菜单项都可以正常点击
3. ✅ 用户下拉菜单包含"API密钥"和"管理后台"选项
4. ✅ 点击下拉菜单项可以正确跳转
5. ✅ 在不同屏幕尺寸下都能正常显示
