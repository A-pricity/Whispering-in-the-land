<template>
  <div class="markdown-editor" :class="{ 'fullscreen': isFullscreen }">
    <div class="editor-toolbar">
      <!-- 视图模式切换 -->
      <el-button-group>
        <el-button 
          :type="mode === 'edit' ? 'primary' : ''" 
          size="small" 
          @click="mode = 'edit'"
          title="编辑模式"
        >
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
        <el-button 
          :type="mode === 'preview' ? 'primary' : ''" 
          size="small" 
          @click="mode = 'preview'"
          title="预览模式"
        >
          <el-icon><View /></el-icon>
          预览
        </el-button>
        <el-button 
          :type="mode === 'split' ? 'primary' : ''" 
          size="small" 
          @click="mode = 'split'"
          title="分屏模式"
        >
          <el-icon><Grid /></el-icon>
          分屏
        </el-button>
      </el-button-group>
      
      <!-- Markdown 格式工具栏 -->
      <div v-if="toolbar && (mode === 'edit' || mode === 'split')" class="toolbar-actions">
        <el-divider direction="vertical" />
        
        <!-- 标题 -->
        <el-dropdown @command="handleHeading" trigger="click">
          <el-button size="small" title="标题">
            <el-icon><Rank /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="1">一级标题</el-dropdown-item>
              <el-dropdown-item command="2">二级标题</el-dropdown-item>
              <el-dropdown-item command="3">三级标题</el-dropdown-item>
              <el-dropdown-item command="4">四级标题</el-dropdown-item>
              <el-dropdown-item command="5">五级标题</el-dropdown-item>
              <el-dropdown-item command="6">六级标题</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <!-- 粗体 -->
        <el-button size="small" @click="insertMarkdown('**', '**')" title="粗体 (Ctrl+B)">
          <strong>B</strong>
        </el-button>
        
        <!-- 斜体 -->
        <el-button size="small" @click="insertMarkdown('*', '*')" title="斜体 (Ctrl+I)">
          <em>I</em>
        </el-button>
        
        <!-- 删除线 -->
        <el-button size="small" @click="insertMarkdown('~~', '~~')" title="删除线">
          <s>S</s>
        </el-button>
        
        <el-divider direction="vertical" />
        
        <!-- 无序列表 -->
        <el-button size="small" @click="insertList('unordered')" title="无序列表">
          <el-icon><List /></el-icon>
        </el-button>
        
        <!-- 有序列表 -->
        <el-button size="small" @click="insertList('ordered')" title="有序列表">
          <el-icon><Tickets /></el-icon>
        </el-button>
        
        <!-- 引用 -->
        <el-button size="small" @click="insertLinePrefix('> ')" title="引用">
          <el-icon><ChatLineSquare /></el-icon>
        </el-button>
        
        <!-- 代码块 -->
        <el-button size="small" @click="insertCodeBlock" title="代码块">
          <el-icon><Document /></el-icon>
        </el-button>
        
        <el-divider direction="vertical" />
        
        <!-- 链接 -->
        <el-button size="small" @click="insertLink" title="链接 (Ctrl+K)">
          <el-icon><Link /></el-icon>
        </el-button>
        
        <!-- 图片 -->
        <el-button size="small" @click="insertImage" title="图片">
          <el-icon><Picture /></el-icon>
        </el-button>
        
        <!-- 表格 -->
        <el-button size="small" @click="insertTable" title="表格">
          <el-icon><Grid /></el-icon>
        </el-button>
        
        <el-divider direction="vertical" />
        
        <!-- 分割线 -->
        <el-button size="small" @click="insertHorizontalRule" title="分割线">
          <el-icon><Minus /></el-icon>
        </el-button>
      </div>
      
      <!-- 右侧操作按钮 -->
      <div class="toolbar-right">
        <el-button 
          size="small" 
          :icon="isFullscreen ? 'FullScreen' : 'FullScreen'" 
          @click="toggleFullscreen"
          :title="isFullscreen ? '退出全屏' : '全屏编辑'"
        >
          {{ isFullscreen ? '退出全屏' : '全屏' }}
        </el-button>
      </div>
    </div>
    
    <div class="editor-content" :class="{ 'split-mode': mode === 'split' }">
      <!-- 编辑区域 -->
      <div v-show="mode === 'edit' || mode === 'split'" class="edit-panel">
        <el-input
          ref="textareaRef"
          v-model="localContent"
          type="textarea"
          :rows="rows"
          :placeholder="placeholder"
          @input="handleInput"
          @keydown="handleKeydown"
          class="markdown-textarea"
        />
      </div>
      
      <!-- 预览区域 -->
      <div v-show="mode === 'preview' || mode === 'split'" class="preview-panel">
        <MarkdownRenderer :content="localContent" />
      </div>
    </div>
    
    <!-- 自动保存提示 -->
    <div v-if="autosave && lastSaved" class="autosave-indicator">
      <el-icon><CircleCheck /></el-icon>
      草稿已保存于 {{ lastSaved }}
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, onMounted, onUnmounted, computed } from 'vue'
import { 
  Edit, View, Grid, Rank, List, Tickets, ChatLineSquare, 
  Document, Link, Picture, Minus, CircleCheck 
} from '@element-plus/icons-vue'
import MarkdownRenderer from './MarkdownRenderer.vue'
import { debounce } from '@/utils/debounce'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  rows: {
    type: Number,
    default: 20
  },
  placeholder: {
    type: String,
    default: '请输入内容，支持 Markdown 格式...'
  },
  toolbar: {
    type: Boolean,
    default: true
  },
  preview: {
    type: Boolean,
    default: true
  },
  autosave: {
    type: Boolean,
    default: false
  },
  autosaveDelay: {
    type: Number,
    default: 3000
  },
  height: {
    type: String,
    default: '400px'
  },
  draftKey: {
    type: String,
    default: 'markdown-draft'
  }
})

const emit = defineEmits(['update:modelValue', 'save', 'autosave'])

const mode = ref('split')
const localContent = ref(props.modelValue)
const textareaRef = ref(null)
const isFullscreen = ref(false)
const lastSaved = ref('')

// 创建防抖的保存函数
const debouncedSaveDraft = debounce(() => {
  saveDraft()
}, props.autosaveDelay)

// 创建防抖的更新函数
const debouncedEmit = debounce((value) => {
  emit('update:modelValue', value)
}, 100)

// 监听外部值变化
watch(() => props.modelValue, (newValue) => {
  if (newValue !== localContent.value) {
    localContent.value = newValue
  }
})

// 监听内部值变化 - 使用防抖优化性能
watch(localContent, (newValue) => {
  // 立即更新本地状态，但防抖发送到父组件
  debouncedEmit(newValue)
  
  // 自动保存 - 使用防抖机制
  if (props.autosave) {
    debouncedSaveDraft()
  }
})

// 组件挂载时恢复草稿
onMounted(() => {
  if (props.autosave) {
    restoreDraft()
  }
  
  // 监听全屏退出
  document.addEventListener('fullscreenchange', handleFullscreenChange)
  document.addEventListener('keydown', handleGlobalKeydown)
})

onUnmounted(() => {
  document.removeEventListener('fullscreenchange', handleFullscreenChange)
  document.removeEventListener('keydown', handleGlobalKeydown)
})

function handleInput() {
  emit('update:modelValue', localContent.value)
}

function handleKeydown(event) {
  // Tab 键插入空格
  if (event.key === 'Tab') {
    event.preventDefault()
    insertText('  ')
  }
  
  // Ctrl+B 粗体
  if (event.ctrlKey && event.key === 'b') {
    event.preventDefault()
    insertMarkdown('**', '**')
  }
  
  // Ctrl+I 斜体
  if (event.ctrlKey && event.key === 'i') {
    event.preventDefault()
    insertMarkdown('*', '*')
  }
  
  // Ctrl+K 链接
  if (event.ctrlKey && event.key === 'k') {
    event.preventDefault()
    insertLink()
  }
  
  // Ctrl+S 保存
  if (event.ctrlKey && event.key === 's') {
    event.preventDefault()
    emit('save', localContent.value)
  }
}

function handleGlobalKeydown(event) {
  // ESC 退出全屏
  if (event.key === 'Escape' && isFullscreen.value) {
    toggleFullscreen()
  }
}

function insertText(text) {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  
  localContent.value = value.substring(0, start) + text + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + text.length, start + text.length)
  })
}

function insertMarkdown(before, after) {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  const selectedText = value.substring(start, end)
  
  const newText = before + selectedText + after
  localContent.value = value.substring(0, start) + newText + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    if (selectedText) {
      textarea.setSelectionRange(start, start + newText.length)
    } else {
      textarea.setSelectionRange(start + before.length, start + before.length)
    }
  })
}

function insertLinePrefix(prefix) {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  
  // 找到当前行的开始位置
  let lineStart = start
  while (lineStart > 0 && value[lineStart - 1] !== '\n') {
    lineStart--
  }
  
  localContent.value = value.substring(0, lineStart) + prefix + value.substring(lineStart)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + prefix.length, end + prefix.length)
  })
}

function handleHeading(level) {
  const prefix = '#'.repeat(parseInt(level)) + ' '
  insertLinePrefix(prefix)
}

function insertList(type) {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  const selectedText = value.substring(start, end)
  
  let newText = ''
  if (selectedText) {
    const lines = selectedText.split('\n')
    newText = lines.map((line, index) => {
      const prefix = type === 'ordered' ? `${index + 1}. ` : '- '
      return prefix + line
    }).join('\n')
  } else {
    newText = type === 'ordered' ? '1. ' : '- '
  }
  
  localContent.value = value.substring(0, start) + newText + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + newText.length, start + newText.length)
  })
}

function insertCodeBlock() {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  const selectedText = value.substring(start, end)
  
  const newText = '```\n' + selectedText + '\n```'
  localContent.value = value.substring(0, start) + newText + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + 4, start + 4 + selectedText.length)
  })
}

function insertLink() {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  const selectedText = value.substring(start, end)
  
  const linkText = selectedText || '链接文本'
  const newText = `[${linkText}](url)`
  localContent.value = value.substring(0, start) + newText + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    if (selectedText) {
      textarea.setSelectionRange(start + linkText.length + 3, start + linkText.length + 6)
    } else {
      textarea.setSelectionRange(start + 1, start + 1 + linkText.length)
    }
  })
}

function insertImage() {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const end = textarea.selectionEnd
  const value = localContent.value
  const selectedText = value.substring(start, end)
  
  const altText = selectedText || '图片描述'
  const newText = `![${altText}](image-url)`
  localContent.value = value.substring(0, start) + newText + value.substring(end)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + altText.length + 4, start + altText.length + 13)
  })
}

function insertTable() {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const value = localContent.value
  
  const table = '\n| 列1 | 列2 | 列3 |\n| --- | --- | --- |\n| 内容 | 内容 | 内容 |\n'
  localContent.value = value.substring(0, start) + table + value.substring(start)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + table.length, start + table.length)
  })
}

function insertHorizontalRule() {
  const textarea = textareaRef.value?.textarea
  if (!textarea) return
  
  const start = textarea.selectionStart
  const value = localContent.value
  
  const hr = '\n---\n'
  localContent.value = value.substring(0, start) + hr + value.substring(start)
  
  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(start + hr.length, start + hr.length)
  })
}

function toggleFullscreen() {
  isFullscreen.value = !isFullscreen.value
  
  if (isFullscreen.value) {
    document.body.style.overflow = 'hidden'
  } else {
    document.body.style.overflow = ''
  }
}

function handleFullscreenChange() {
  if (!document.fullscreenElement) {
    isFullscreen.value = false
    document.body.style.overflow = ''
  }
}

// 保存草稿到 localStorage
function saveDraft() {
  if (!props.autosave) return
  
  try {
    // 使用自定义的 draftKey 存储草稿
    localStorage.setItem(props.draftKey, localContent.value)
    const now = new Date()
    lastSaved.value = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    emit('autosave', localContent.value)
  } catch (error) {
    console.error('保存草稿失败:', error)
  }
}

// 页面加载时恢复草稿
function restoreDraft() {
  try {
    const draft = localStorage.getItem(props.draftKey)
    // 只有在没有初始内容时才恢复草稿
    if (draft && !props.modelValue) {
      localContent.value = draft
      emit('update:modelValue', draft)
      const now = new Date()
      lastSaved.value = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    }
  } catch (error) {
    console.error('恢复草稿失败:', error)
  }
}

// 清除草稿（保存成功后调用）
function clearDraft() {
  try {
    localStorage.removeItem(props.draftKey)
    lastSaved.value = ''
  } catch (error) {
    console.error('清除草稿失败:', error)
  }
}

// 暴露方法供父组件调用
defineExpose({
  clearDraft
})
</script>

<style scoped>
.markdown-editor {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
  position: relative;
  transition: all 0.3s ease;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.markdown-editor.fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100vw;
  height: 100vh;
  z-index: 9999;
  border-radius: 0;
  margin: 0;
}

.editor-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background-color: #f5f7fa;
  border-bottom: 1px solid #dcdfe6;
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
}

.editor-content {
  display: flex;
  min-height: 400px;
  max-height: 600px;
  overflow: hidden;
}

.fullscreen .editor-content {
  min-height: calc(100vh - 60px);
  max-height: calc(100vh - 60px);
}

.editor-content.split-mode {
  display: flex;
}

.edit-panel,
.preview-panel {
  flex: 1;
  overflow-y: auto;
  transition: all 0.3s ease;
}

.edit-panel {
  border-right: 1px solid #dcdfe6;
  position: relative;
}

.split-mode .edit-panel {
  border-right: 1px solid #dcdfe6;
}

.preview-panel {
  padding: 16px;
  background-color: #fafafa;
  overflow-y: auto;
}

.split-mode .edit-panel,
.split-mode .preview-panel {
  width: 50%;
}

.edit-panel :deep(.el-textarea) {
  height: 100%;
}

.edit-panel :deep(.el-textarea__inner) {
  border: none;
  border-radius: 0;
  resize: none;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', 'Consolas', monospace;
  font-size: 14px;
  line-height: 1.8;
  padding: 16px;
  height: 100%;
  min-height: 400px;
  background-color: #fff;
  color: #2c3e50;
}

.fullscreen .edit-panel :deep(.el-textarea__inner) {
  min-height: calc(100vh - 60px);
}

.edit-panel :deep(.el-textarea__inner):focus {
  box-shadow: none;
}

/* 语法高亮样式 */
.edit-panel :deep(.el-textarea__inner) {
  tab-size: 2;
}

/* 自动保存提示 */
.autosave-indicator {
  position: absolute;
  bottom: 8px;
  right: 8px;
  padding: 4px 12px;
  background-color: rgba(103, 194, 58, 0.1);
  border: 1px solid #67c23a;
  border-radius: 4px;
  font-size: 12px;
  color: #67c23a;
  display: flex;
  align-items: center;
  gap: 4px;
  z-index: 10;
}

/* 工具栏按钮样式优化 */
.toolbar-actions .el-button {
  padding: 5px 8px;
  min-width: 32px;
}

.toolbar-actions .el-button strong,
.toolbar-actions .el-button em,
.toolbar-actions .el-button s {
  font-size: 14px;
}

/* 分隔线样式 */
.toolbar-actions .el-divider--vertical {
  height: 20px;
  margin: 0 8px;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .editor-content.split-mode {
    flex-direction: column;
  }
  
  .split-mode .edit-panel,
  .split-mode .preview-panel {
    width: 100%;
    min-height: 300px;
  }
  
  .split-mode .edit-panel {
    border-right: none;
    border-bottom: 1px solid #dcdfe6;
  }
}

@media (max-width: 768px) {
  .editor-toolbar {
    padding: 6px 8px;
  }
  
  .toolbar-actions {
    overflow-x: auto;
    flex-wrap: nowrap;
    -webkit-overflow-scrolling: touch;
  }
  
  .toolbar-actions::-webkit-scrollbar {
    height: 4px;
  }
  
  .toolbar-actions::-webkit-scrollbar-thumb {
    background-color: #dcdfe6;
    border-radius: 2px;
  }
  
  .toolbar-right {
    margin-left: 8px;
  }
  
  .editor-content {
    min-height: 300px;
    max-height: 500px;
  }
  
  .edit-panel :deep(.el-textarea__inner) {
    font-size: 13px;
    padding: 12px;
    min-height: 300px;
  }
  
  .preview-panel {
    padding: 12px;
  }
  
  .autosave-indicator {
    bottom: 4px;
    right: 4px;
    padding: 3px 8px;
    font-size: 11px;
  }
}

@media (max-width: 480px) {
  .editor-toolbar {
    padding: 4px 6px;
  }
  
  .toolbar-actions .el-button {
    padding: 4px 6px;
    min-width: 28px;
    font-size: 12px;
  }
  
  .toolbar-right .el-button {
    padding: 4px 8px;
    font-size: 12px;
  }
  
  .editor-content {
    min-height: 250px;
    max-height: 400px;
  }
  
  .edit-panel :deep(.el-textarea__inner) {
    font-size: 12px;
    padding: 10px;
    min-height: 250px;
  }
  
  .preview-panel {
    padding: 10px;
    font-size: 13px;
  }
}

/* 滚动条样式 */
.edit-panel::-webkit-scrollbar,
.preview-panel::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

.edit-panel::-webkit-scrollbar-thumb,
.preview-panel::-webkit-scrollbar-thumb {
  background-color: #dcdfe6;
  border-radius: 4px;
}

.edit-panel::-webkit-scrollbar-thumb:hover,
.preview-panel::-webkit-scrollbar-thumb:hover {
  background-color: #c0c4cc;
}

.edit-panel::-webkit-scrollbar-track,
.preview-panel::-webkit-scrollbar-track {
  background-color: #f5f7fa;
}
</style>