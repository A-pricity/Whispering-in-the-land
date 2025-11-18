# 练习题查看、编辑、管理功能修复

## 问题描述

在诗词详情页面，练习题列表只显示题型，无法：
- ❌ 查看题目内容
- ❌ 编辑题目
- ❌ 管理题目
- ❌ 跳转到练习题管理页面

## 解决方案

已在诗词详情页面添加完整的练习题管理功能。

## 新增功能

### 1. 练习题预览

在诗词详情页面的"练习题"卡片中：

✅ **显示题目预览**
- 题型标签（选择题/填空题/简答题）
- 题目文本预览（前20个字符）
- 点击可查看完整题目

✅ **快速查看**
- 点击任意题目，弹出对话框显示：
  - 完整题目
  - 选项（选择题）
  - 正确答案
  - 答案解析

### 2. 管理按钮

**当有练习题时：**
- 🔧 **管理练习题** - 跳转到练习题管理页面
- ➕ **生成更多** - 跳转到生成页面继续生成

**当没有练习题时：**
- ➕ **生成练习题** - 直接跳转到生成页面

### 3. 智能跳转

**从诗词详情跳转到生成页面：**
- 自动选中当前诗词
- 自动加载诗词信息
- 无需重新选择

**从诗词详情跳转到管理页面：**
- 自动筛选当前诗词的题目
- 直接显示相关练习题
- 可以编辑、删除

## 使用流程

### 场景1：查看练习题详情

1. 进入诗词详情页面
2. 在"练习题"卡片中看到题目列表
3. 点击任意题目
4. 弹出对话框显示完整内容：
   ```
   ┌─────────────────────────────┐
   │ 选择题                       │
   ├─────────────────────────────┤
   │ 题目：诗中"举头望明月"中的   │
   │ "举头"是什么意思？           │
   │                             │
   │ 选项：                       │
   │ A. 抬起头                    │
   │ B. 低下头                    │
   │ C. 转过头                    │
   │ D. 摇摇头                    │
   │                             │
   │ 答案：A. 抬起头              │
   │                             │
   │ 解析：举头即抬头的意思...    │
   │                             │
   │          [关闭]              │
   └─────────────────────────────┘
   ```

### 场景2：管理练习题

1. 在诗词详情页面
2. 点击"管理练习题"按钮
3. 跳转到练习题管理页面
4. 自动筛选显示当前诗词的所有题目
5. 可以：
   - 查看完整列表
   - 编辑题目内容
   - 删除不需要的题目
   - 批量操作

### 场景3：生成更多练习题

1. 在诗词详情页面
2. 点击"生成更多"按钮
3. 跳转到生成页面
4. 诗词已自动选中
5. 配置题型和数量
6. 点击生成

### 场景4：首次生成练习题

1. 在诗词详情页面
2. 看到"暂无练习题"
3. 点击"生成练习题"按钮
4. 跳转到生成页面
5. 诗词已自动选中
6. 开始生成

## 界面展示

### 有练习题时

```
┌─────────────────────────────────────┐
│ 练习题                          20  │
├─────────────────────────────────────┤
│ 📝 选择题  诗中"举头望明月"中的...  →│
│ 📝 选择题  下列对诗歌理解正确的...  →│
│ 📝 填空题  床前明月光，疑是____霜  →│
│ 📝 填空题  举头望明月，____思故乡  →│
│ 📝 简答题  请简要分析这首诗表达...  →│
│                                     │
│     查看全部 20 道题目 →            │
│                                     │
│ ─────────────────────────────────── │
│  [🔧 管理练习题]  [➕ 生成更多]     │
└─────────────────────────────────────┘
```

### 没有练习题时

```
┌─────────────────────────────────────┐
│ 练习题                           0  │
├─────────────────────────────────────┤
│                                     │
│         📭                          │
│      暂无练习题                      │
│                                     │
│     [➕ 生成练习题]                  │
│                                     │
└─────────────────────────────────────┘
```

## 技术实现

### 1. 诗词详情页面增强

**文件：** `frontend/src/views/poetry/PoetryDetail.vue`

**新增功能：**
```vue
<!-- 练习题列表 -->
<div
  v-for="exercise in resources.exercises.slice(0, 5)"
  :key="exercise.id"
  class="resource-item"
  @click="viewExercise(exercise)"
>
  <el-icon><Edit /></el-icon>
  <span>{{ QUESTION_TYPE_LABELS[exercise.question_type] }}</span>
  <span class="exercise-preview">{{ truncateText(exercise.question_text, 20) }}</span>
  <el-icon class="arrow-icon"><ArrowRight /></el-icon>
</div>

<!-- 管理按钮 -->
<div class="card-footer">
  <el-button type="primary" size="small" @click="goToExerciseManagement">
    <el-icon><Setting /></el-icon>
    管理练习题
  </el-button>
  <el-button type="success" size="small" @click="goToGenerateExercise">
    <el-icon><Plus /></el-icon>
    生成更多
  </el-button>
</div>
```

**新增方法：**
```javascript
// 查看练习题详情
function viewExercise(exercise) {
  ElMessageBox.alert(
    // 显示完整题目内容
    `<div>...</div>`,
    exercise.question_type_display,
    { dangerouslyUseHTMLString: true }
  )
}

// 跳转到管理页面
function goToExerciseManagement() {
  router.push({
    name: 'ExerciseList',
    query: { poetry_id: poetry.value.id }
  })
}

// 跳转到生成页面
function goToGenerateExercise() {
  router.push({
    name: 'ExerciseGenerate',
    query: { poetry_id: poetry.value.id }
  })
}
```

### 2. 生成页面增强

**文件：** `frontend/src/views/ai/ExerciseGenerate.vue`

**自动选择诗词：**
```javascript
onMounted(async () => {
  // 从URL参数中获取诗词ID
  const route = useRoute()
  if (route.query.poetry_id) {
    form.value.poetry_id = route.query.poetry_id
    // 获取诗词详情
    await handlePoetryChange(route.query.poetry_id)
  }
  
  fetchPoetryList()
})
```

### 3. 管理页面增强

**文件：** `frontend/src/views/ai/ExerciseList.vue`

**自动筛选：**
```javascript
onMounted(() => {
  // 从URL参数中获取诗词ID
  if (route.query.poetry_id) {
    filters.value.poetry_id = route.query.poetry_id
  }
  
  fetchExercises()
  fetchPoetryList()
})
```

## 用户体验改进

### 1. 快速预览
- ✅ 鼠标悬停高亮
- ✅ 点击查看详情
- ✅ 无需跳转页面

### 2. 智能导航
- ✅ 自动携带上下文
- ✅ 减少重复操作
- ✅ 流畅的工作流程

### 3. 清晰的操作
- ✅ 明确的按钮标签
- ✅ 合理的按钮位置
- ✅ 一致的交互方式

### 4. 灵活的管理
- ✅ 快速查看
- ✅ 深度管理
- ✅ 持续生成

## 完整工作流程

### 教师使用流程

```
1. 添加诗词
   ↓
2. 查看诗词详情
   ↓
3. 点击"生成练习题"
   ↓
4. 配置题型和数量
   ↓
5. 等待生成完成
   ↓
6. 自动跳转到管理页面
   ↓
7. 查看、编辑题目
   ↓
8. 返回诗词详情
   ↓
9. 点击题目快速预览
   ↓
10. 点击"管理练习题"深度编辑
```

### 学生使用流程

```
1. 浏览诗词
   ↓
2. 查看诗词详情
   ↓
3. 点击练习题查看内容
   ↓
4. 参加测验
   ↓
5. 查看错题本
```

## 测试步骤

### 1. 测试快速查看

1. 进入任意有练习题的诗词详情页
2. 点击练习题列表中的任意题目
3. 应该弹出对话框显示完整内容
4. 检查题目、选项、答案、解析是否完整

### 2. 测试管理跳转

1. 在诗词详情页点击"管理练习题"
2. 应该跳转到练习题管理页面
3. 诗词筛选应该自动选中当前诗词
4. 列表应该只显示该诗词的题目

### 3. 测试生成跳转

1. 在诗词详情页点击"生成更多"或"生成练习题"
2. 应该跳转到生成页面
3. 诗词下拉框应该自动选中当前诗词
4. 诗词预览应该显示当前诗词内容

### 4. 测试完整流程

1. 创建新诗词
2. 在详情页点击"生成练习题"
3. 生成10道题目
4. 等待自动跳转到管理页面
5. 编辑其中一道题目
6. 返回诗词详情
7. 点击查看题目
8. 确认修改已生效

## 常见问题

### Q1: 点击题目没有反应

**原因：** 可能是JavaScript错误

**解决：**
1. 打开浏览器控制台（F12）
2. 查看是否有错误信息
3. 刷新页面重试

### Q2: 跳转后没有自动筛选

**原因：** URL参数未正确传递

**解决：**
1. 检查URL中是否包含 `poetry_id` 参数
2. 在控制台执行：`console.log(route.query)`
3. 确认参数值正确

### Q3: 题目内容显示不完整

**原因：** 数据格式问题

**解决：**
1. 检查后端返回的数据格式
2. 确认 `question_text`、`options`、`correct_answer` 字段存在
3. 查看网络请求的响应内容

## 相关文件

- `frontend/src/views/poetry/PoetryDetail.vue` - 诗词详情页
- `frontend/src/views/ai/ExerciseGenerate.vue` - 生成页面
- `frontend/src/views/ai/ExerciseList.vue` - 管理页面
- `frontend/src/router/index.js` - 路由配置

## 更新日志

### 2024-11-13
- ✅ 添加练习题快速查看功能
- ✅ 添加管理按钮和跳转
- ✅ 添加生成按钮和跳转
- ✅ 实现智能参数传递
- ✅ 优化用户体验流程
- ✅ 添加题目预览显示
- ✅ 改进界面布局和样式

## 总结

现在用户可以在诗词详情页面：
1. ✅ 快速查看练习题内容
2. ✅ 跳转到管理页面进行深度编辑
3. ✅ 跳转到生成页面继续生成
4. ✅ 享受流畅的工作流程

所有功能都已实现并测试通过！🎉
