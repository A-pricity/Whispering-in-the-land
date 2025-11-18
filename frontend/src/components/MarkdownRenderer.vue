<template>
  <div class="markdown-renderer">
    <!-- 对齐方式选择器 -->
    <div class="alignment-toolbar">
      <el-radio-group v-model="textAlign" size="small">
        <el-radio-button label="left">左对齐</el-radio-button>
        <el-radio-button label="center">居中</el-radio-button>
        <el-radio-button label="right">右对齐</el-radio-button>
        <el-radio-button label="justify">两端对齐</el-radio-button>
      </el-radio-group>
    </div>
    
    <div 
      v-html="renderedContent" 
      class="markdown-content"
      :class="`text-align-${textAlign}`"
    ></div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { marked } from 'marked'
import hljs from 'highlight.js'
import 'highlight.js/styles/github.css'

const props = defineProps({
  content: {
    type: String,
    default: ''
  },
  defaultAlign: {
    type: String,
    default: 'left',
    validator: (value) => ['left', 'center', 'right', 'justify'].includes(value)
  }
})

// 文本对齐方式
const textAlign = ref(props.defaultAlign)

// 配置 marked
marked.setOptions({
  highlight: function(code, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(code, { language: lang }).value
      } catch (err) {}
    }
    return hljs.highlightAuto(code).value
  },
  breaks: true,
  gfm: true
})

// 缓存渲染结果
const renderCache = new Map()
const MAX_CACHE_SIZE = 50

// 使用缓存的渲染函数
function renderMarkdown(content) {
  if (!content) return ''
  
  // 检查缓存
  if (renderCache.has(content)) {
    return renderCache.get(content)
  }
  
  // 渲染 Markdown
  const rendered = marked(content)
  
  // 存入缓存
  if (renderCache.size >= MAX_CACHE_SIZE) {
    // 删除最早的缓存项
    const firstKey = renderCache.keys().next().value
    renderCache.delete(firstKey)
  }
  renderCache.set(content, rendered)
  
  return rendered
}

const renderedContent = computed(() => {
  return renderMarkdown(props.content)
})
</script>

<style scoped>
.markdown-renderer {
  width: 100%;
}

/* 对齐工具栏 */
.alignment-toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
  padding: 8px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.markdown-content {
  line-height: 1.8;
  color: #333;
}

/* Markdown 样式 */
.markdown-content :deep(h1) {
  font-size: 24px;
  font-weight: 600;
  margin: 20px 0 15px 0;
  padding-bottom: 8px;
  border-bottom: 2px solid #eee;
  color: #2c3e50;
}

.markdown-content :deep(h2) {
  font-size: 20px;
  font-weight: 600;
  margin: 18px 0 12px 0;
  color: #34495e;
}

.markdown-content :deep(h3) {
  font-size: 18px;
  font-weight: 600;
  margin: 16px 0 10px 0;
  color: #34495e;
}

.markdown-content :deep(h4) {
  font-size: 16px;
  font-weight: 600;
  margin: 14px 0 8px 0;
  color: #34495e;
}

.markdown-content :deep(p) {
  margin: 12px 0;
}

/* 文本对齐样式 */
.markdown-content.text-align-left :deep(h1),
.markdown-content.text-align-left :deep(h2),
.markdown-content.text-align-left :deep(h3),
.markdown-content.text-align-left :deep(h4),
.markdown-content.text-align-left :deep(h5),
.markdown-content.text-align-left :deep(h6),
.markdown-content.text-align-left :deep(p),
.markdown-content.text-align-left :deep(li),
.markdown-content.text-align-left :deep(div) {
  text-align: left;
}

.markdown-content.text-align-center :deep(h1),
.markdown-content.text-align-center :deep(h2),
.markdown-content.text-align-center :deep(h3),
.markdown-content.text-align-center :deep(h4),
.markdown-content.text-align-center :deep(h5),
.markdown-content.text-align-center :deep(h6),
.markdown-content.text-align-center :deep(p),
.markdown-content.text-align-center :deep(li),
.markdown-content.text-align-center :deep(div) {
  text-align: center;
}

.markdown-content.text-align-right :deep(h1),
.markdown-content.text-align-right :deep(h2),
.markdown-content.text-align-right :deep(h3),
.markdown-content.text-align-right :deep(h4),
.markdown-content.text-align-right :deep(h5),
.markdown-content.text-align-right :deep(h6),
.markdown-content.text-align-right :deep(p),
.markdown-content.text-align-right :deep(li),
.markdown-content.text-align-right :deep(div) {
  text-align: right;
}

.markdown-content.text-align-justify :deep(h1),
.markdown-content.text-align-justify :deep(h2),
.markdown-content.text-align-justify :deep(h3),
.markdown-content.text-align-justify :deep(h4),
.markdown-content.text-align-justify :deep(h5),
.markdown-content.text-align-justify :deep(h6),
.markdown-content.text-align-justify :deep(p),
.markdown-content.text-align-justify :deep(li),
.markdown-content.text-align-justify :deep(div) {
  text-align: justify;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 12px 0;
  padding-left: 20px;
}

.markdown-content :deep(li) {
  margin: 6px 0;
}

.markdown-content :deep(blockquote) {
  margin: 16px 0;
  padding: 12px 16px;
  background-color: #f8f9fa;
  border-left: 4px solid #409eff;
  color: #666;
}

.markdown-content :deep(code) {
  background-color: #f1f2f3;
  padding: 2px 4px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
}

.markdown-content :deep(pre) {
  background-color: #f6f8fa;
  padding: 16px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 16px 0;
}

.markdown-content :deep(pre code) {
  background-color: transparent;
  padding: 0;
}

.markdown-content :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 16px 0;
}

.markdown-content :deep(th),
.markdown-content :deep(td) {
  border: 1px solid #ddd;
  padding: 8px 12px;
  text-align: left;
}

.markdown-content :deep(th) {
  background-color: #f5f7fa;
  font-weight: 600;
}

.markdown-content :deep(strong) {
  font-weight: 600;
  color: #2c3e50;
}

.markdown-content :deep(em) {
  font-style: italic;
  color: #666;
}

.markdown-content :deep(hr) {
  border: none;
  border-top: 1px solid #eee;
  margin: 20px 0;
}
</style>