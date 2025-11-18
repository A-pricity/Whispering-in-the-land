# MarkdownEditor 自动保存功能使用说明

## 功能概述

MarkdownEditor 组件现在支持自动保存草稿功能，可以防止用户在编辑过程中意外丢失内容。

## 主要特性

1. **自动保存逻辑**：在用户停止输入后自动保存内容到 localStorage
2. **防抖机制**：默认 3 秒无操作后保存，避免频繁保存影响性能
3. **页面加载时恢复草稿**：组件挂载时自动检查并恢复之前保存的草稿
4. **保存成功后清除草稿**：当用户正式保存内容后，可以清除草稿
5. **自定义存储键**：支持为不同的编辑器实例使用不同的存储键

## 使用方法

### 基础用法

```vue
<template>
  <MarkdownEditor
    v-model="content"
    :autosave="true"
    :autosaveDelay="3000"
    @autosave="handleAutosave"
  />
</template>

<script setup>
import { ref } from 'vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'

const content = ref('')

function handleAutosave(value) {
  console.log('草稿已自动保存:', value)
}
</script>
```

### 自定义存储键

当页面中有多个编辑器时，可以为每个编辑器指定不同的存储键：

```vue
<template>
  <MarkdownEditor
    v-model="content1"
    :autosave="true"
    draftKey="course-design-draft"
  />
  
  <MarkdownEditor
    v-model="content2"
    :autosave="true"
    draftKey="exercise-draft"
  />
</template>
```

### 清除草稿

在用户成功保存内容后，应该清除草稿：

```vue
<template>
  <MarkdownEditor
    ref="editorRef"
    v-model="content"
    :autosave="true"
    @save="handleSave"
  />
</template>

<script setup>
import { ref } from 'vue'
import MarkdownEditor from '@/components/MarkdownEditor.vue'

const editorRef = ref(null)
const content = ref('')

async function handleSave(value) {
  try {
    // 保存到服务器
    await api.saveCourseDesign({ content: value })
    
    // 保存成功后清除草稿
    editorRef.value?.clearDraft()
    
    ElMessage.success('保存成功')
  } catch (error) {
    ElMessage.error('保存失败')
  }
}
</script>
```

## Props 说明

| 属性 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| autosave | Boolean | false | 是否启用自动保存 |
| autosaveDelay | Number | 3000 | 自动保存延迟时间（毫秒） |
| draftKey | String | 'markdown-draft' | localStorage 存储键 |

## Events 说明

| 事件名 | 参数 | 说明 |
|--------|------|------|
| autosave | (value: string) | 自动保存时触发 |

## 暴露的方法

| 方法名 | 参数 | 说明 |
|--------|------|------|
| clearDraft | - | 清除保存的草稿 |

## 工作原理

1. **防抖保存**：用户输入时，组件会启动一个定时器，在 3 秒（可配置）无操作后自动保存
2. **localStorage 存储**：草稿保存在浏览器的 localStorage 中，即使关闭页面也不会丢失
3. **自动恢复**：组件挂载时，如果发现有保存的草稿且当前没有内容，会自动恢复草稿
4. **手动清除**：保存成功后，父组件可以调用 `clearDraft()` 方法清除草稿

## 注意事项

1. localStorage 有存储大小限制（通常为 5-10MB），不适合存储超大文件
2. 草稿只保存在本地浏览器，不会同步到其他设备
3. 清除浏览器数据会导致草稿丢失
4. 建议在用户正式保存后清除草稿，避免下次打开时误恢复旧内容

## 实际应用场景

### 课程设计编辑页面

```vue
<template>
  <div class="course-design-editor">
    <el-form>
      <el-form-item label="课程主题">
        <el-input v-model="courseDesign.theme" />
      </el-form-item>
      
      <el-form-item label="课程内容">
        <MarkdownEditor
          ref="editorRef"
          v-model="courseDesign.content"
          :autosave="true"
          :autosaveDelay="3000"
          draftKey="course-design-content-draft"
          @autosave="handleAutosave"
        />
      </el-form-item>
      
      <el-form-item>
        <el-button type="primary" @click="saveCourseDesign">保存</el-button>
        <el-button @click="cancelEdit">取消</el-button>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import MarkdownEditor from '@/components/MarkdownEditor.vue'
import api from '@/api'

const editorRef = ref(null)
const courseDesign = ref({
  theme: '',
  content: ''
})

function handleAutosave(value) {
  console.log('草稿已自动保存')
}

async function saveCourseDesign() {
  try {
    await api.updateCourseDesign(courseDesign.value)
    
    // 保存成功后清除草稿
    editorRef.value?.clearDraft()
    
    ElMessage.success('保存成功')
  } catch (error) {
    ElMessage.error('保存失败：' + error.message)
  }
}

function cancelEdit() {
  // 取消编辑时不清除草稿，以便用户下次继续编辑
  router.back()
}
</script>
```

## 测试建议

1. 测试自动保存是否在 3 秒后触发
2. 测试页面刷新后草稿是否能正确恢复
3. 测试保存成功后草稿是否被清除
4. 测试多个编辑器实例是否使用不同的存储键
5. 测试 localStorage 存储失败的情况（如存储空间已满）
