# MarkdownEditor 组件增强说明

## 概述

MarkdownEditor 组件已按照课程设计管理功能需求进行了全面增强，提供了丰富的编辑功能和更好的用户体验。

## 新增功能

### 1. 增强的工具栏

工具栏现在包含以下格式化按钮：

- **标题**：支持 H1-H6 六级标题（下拉菜单选择）
- **粗体**：快捷键 Ctrl+B
- **斜体**：快捷键 Ctrl+I
- **删除线**：添加删除线格式
- **无序列表**：插入无序列表
- **有序列表**：插入有序列表
- **引用**：插入引用块
- **代码块**：插入代码块（带语法高亮支持）
- **链接**：插入链接（快捷键 Ctrl+K）
- **图片**：插入图片
- **表格**：插入表格模板
- **分割线**：插入水平分割线

### 2. 分屏预览模式

- **编辑模式**：仅显示编辑器
- **预览模式**：仅显示渲染后的内容
- **分屏模式**：左侧编辑，右侧实时预览（默认模式）

### 3. 全屏编辑模式

- 点击"全屏"按钮进入全屏编辑模式
- 按 ESC 键退出全屏
- 全屏模式下编辑器占据整个屏幕，提供更专注的编辑体验

### 4. 语法高亮

- 编辑器使用等宽字体（Monaco, Menlo, Consolas）
- 优化的行高和间距，提高可读性
- 支持 Tab 键缩进（2 个空格）

### 5. 快捷键支持

- **Ctrl+B**：粗体
- **Ctrl+I**：斜体
- **Ctrl+K**：插入链接
- **Ctrl+S**：保存（触发 save 事件）
- **Tab**：插入 2 个空格
- **ESC**：退出全屏模式

### 6. 自动保存草稿

- 启用 `autosave` 属性后，编辑器会自动保存草稿到 localStorage
- 默认延迟 3 秒（可通过 `autosaveDelay` 属性配置）
- 页面重新加载时自动恢复草稿
- 显示最后保存时间提示

## 组件属性（Props）

```javascript
{
  modelValue: String,        // v-model 绑定的内容
  rows: Number,              // 编辑器行数（默认 20）
  placeholder: String,       // 占位符文本
  toolbar: Boolean,          // 是否显示工具栏（默认 true）
  preview: Boolean,          // 是否支持预览（默认 true）
  autosave: Boolean,         // 是否自动保存（默认 false）
  autosaveDelay: Number,     // 自动保存延迟（默认 3000ms）
  height: String             // 编辑器高度（默认 '400px'）
}
```

## 组件事件（Events）

```javascript
{
  'update:modelValue': (value) => {},  // 内容更新
  'save': (value) => {},               // 保存事件（Ctrl+S）
  'autosave': (value) => {}            // 自动保存事件
}
```

## 暴露的方法

```javascript
{
  clearDraft: () => {}  // 清除保存的草稿
}
```

## 使用示例

### 基础使用

```vue
<template>
  <MarkdownEditor 
    v-model="content"
    :toolbar="true"
    :preview="true"
  />
</template>

<script setup>
import { ref } from 'vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'

const content = ref('')
</script>
```

### 启用自动保存

```vue
<template>
  <MarkdownEditor 
    v-model="content"
    :autosave="true"
    :autosaveDelay="3000"
    @autosave="handleAutosave"
    @save="handleSave"
  />
</template>

<script setup>
import { ref } from 'vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'

const content = ref('')

function handleAutosave(value) {
  console.log('草稿已自动保存')
}

function handleSave(value) {
  console.log('用户手动保存')
  // 执行保存逻辑
}
</script>
```

### 清除草稿

```vue
<template>
  <MarkdownEditor 
    ref="editorRef"
    v-model="content"
    :autosave="true"
  />
  <el-button @click="clearDraft">清除草稿</el-button>
</template>

<script setup>
import { ref } from 'vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'

const editorRef = ref(null)
const content = ref('')

function clearDraft() {
  editorRef.value?.clearDraft()
}
</script>
```

## 响应式设计

- 在移动设备上，分屏模式自动切换为上下布局
- 工具栏在小屏幕上支持横向滚动
- 优化的触摸交互体验

## 样式定制

组件使用 scoped 样式，可以通过以下方式自定义：

```vue
<style>
/* 自定义编辑器高度 */
.markdown-editor .editor-content {
  min-height: 600px;
}

/* 自定义工具栏背景色 */
.markdown-editor .editor-toolbar {
  background-color: #e8f4f8;
}
</style>
```

## 技术实现

- **框架**：Vue 3 Composition API
- **UI 组件**：Element Plus
- **Markdown 渲染**：MarkdownRenderer 组件（基于 marked）
- **存储**：localStorage（草稿保存）
- **字体**：等宽字体（Monaco, Menlo, Consolas）

## 浏览器兼容性

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- 移动端浏览器（iOS Safari, Chrome Mobile）

## 性能优化

- 使用防抖机制减少自动保存频率
- 优化的 DOM 更新策略
- 懒加载预览渲染
- 高效的文本插入算法

## 已知限制

1. 草稿保存依赖 localStorage，有 5-10MB 的存储限制
2. 全屏模式在某些移动浏览器上可能表现不一致
3. 大文件（>1MB）编辑可能影响性能

## 未来改进方向

1. 支持图片上传和粘贴
2. 支持拖拽插入文件
3. 支持协同编辑
4. 支持更多 Markdown 扩展语法
5. 支持自定义工具栏按钮
6. 支持主题切换（暗色模式）

## 相关文件

- `frontend/src/components/MarkdownEditor.vue` - 主组件
- `frontend/src/components/MarkdownRenderer.vue` - 渲染组件
- `.kiro/specs/course-design-management/requirements_zh.md` - 需求文档
- `.kiro/specs/course-design-management/design_zh.md` - 设计文档
