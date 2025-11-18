# AI页面优化指南

## 优化原则

### 1. 布局统一
- 使用一致的容器宽度（max-width: 1200px）
- 统一的内边距（padding: 24px）
- 卡片间距统一（gap: 20px）

### 2. 表单优化
```vue
<!-- 推荐的表单布局 -->
<el-form label-position="top" :model="form">
  <el-row :gutter="20">
    <el-col :span="12">
      <el-form-item label="字段1">
        <!-- 控件 -->
      </el-form-item>
    </el-col>
    <el-col :span="12">
      <el-form-item label="字段2">
        <!-- 控件 -->
      </el-form-item>
    </el-col>
  </el-row>
</el-form>
```

### 3. 按钮组优化
```vue
<div class="action-buttons">
  <el-button type="primary" :loading="loading">
    <el-icon><MagicStick /></el-icon>
    主要操作
  </el-button>
  <el-button>次要操作</el-button>
</div>

<style>
.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 24px;
}
</style>
```

### 4. 进度显示优化
```vue
<el-card v-if="taskId" class="progress-card">
  <div class="progress-header">
    <span class="progress-title">生成进度</span>
    <el-tag :type="statusType">{{ statusLabel }}</el-tag>
  </div>
  
  <el-progress 
    :percentage="progress" 
    :status="progressStatus"
    :stroke-width="24"
    :text-inside="true"
  />
  
  <div class="progress-info">
    <span>{{ progressMessage }}</span>
  </div>
</el-card>

<style>
.progress-card {
  margin-top: 20px;
  background: linear-gradient(to bottom, #f9fafb 0%, #ffffff 100%);
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.progress-title {
  font-size: 16px;
  font-weight: 600;
}

.progress-info {
  margin-top: 12px;
  font-size: 14px;
  color: #666;
}
</style>
```

### 5. 结果展示优化
```vue
<el-card class="results-card">
  <template #header>
    <div class="results-header">
      <span>生成结果</span>
      <el-button size="small" @click="exportAll">
        <el-icon><Download /></el-icon>
        导出全部
      </el-button>
    </div>
  </template>
  
  <div class="results-grid">
    <el-card 
      v-for="result in results" 
      :key="result.id"
      class="result-item"
      shadow="hover"
    >
      <div class="result-header">
        <el-icon><Document /></el-icon>
        <span>{{ result.title }}</span>
        <el-tag size="small" type="success">已生成</el-tag>
      </div>
      
      <div class="result-content">
        <!-- 内容 -->
      </div>
      
      <div class="result-actions">
        <el-button-group>
          <el-button size="small" @click="copy(result)">
            <el-icon><CopyDocument /></el-icon>
          </el-button>
          <el-button size="small" @click="edit(result)">
            <el-icon><Edit /></el-icon>
          </el-button>
          <el-button size="small" @click="download(result)">
            <el-icon><Download /></el-icon>
          </el-button>
        </el-button-group>
      </div>
    </el-card>
  </div>
</el-card>

<style>
.results-card {
  margin-top: 20px;
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 16px;
}

.result-item {
  transition: all 0.3s ease;
}

.result-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #eee;
}

.result-actions {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #eee;
  display: flex;
  justify-content: flex-end;
}
</style>
```

### 6. 诗词预览优化
```vue
<el-card v-if="selectedPoetry" class="poetry-preview" shadow="never">
  <div class="poetry-header">
    <h3>{{ selectedPoetry.title }}</h3>
    <el-tag>{{ selectedPoetry.dynasty }}</el-tag>
  </div>
  <p class="poetry-author">{{ selectedPoetry.author }}</p>
  <div class="poetry-content">{{ selectedPoetry.content }}</div>
</el-card>

<style>
.poetry-preview {
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border: 1px solid #667eea30;
}

.poetry-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.poetry-header h3 {
  font-size: 20px;
  font-weight: 600;
  margin: 0;
}

.poetry-author {
  text-align: center;
  color: #666;
  margin: 12px 0;
  font-size: 14px;
}

.poetry-content {
  white-space: pre-wrap;
  line-height: 2;
  text-align: center;
  font-size: 15px;
  color: #333;
  padding: 16px;
  background: rgba(255, 255, 255, 0.5);
  border-radius: 8px;
}
</style>
```

## 通用CSS变量

建议在全局CSS中定义：

```css
:root {
  --container-max-width: 1200px;
  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
  
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  
  --shadow-sm: 0 2px 4px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 4px 8px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 8px 16px rgba(0, 0, 0, 0.15);
}
```

## 响应式设计

```css
/* 移动端优化 */
@media (max-width: 768px) {
  .container {
    padding: 12px;
  }
  
  .results-grid {
    grid-template-columns: 1fr;
  }
  
  .action-buttons {
    flex-direction: column;
  }
  
  .action-buttons .el-button {
    width: 100%;
  }
}
```

## 需要优化的具体页面

1. **TeachingMaterialGenerate.vue**
   - 表单布局改为两列
   - 优化诗词预览样式
   - 改进进度显示
   - 优化结果展示

2. **ExerciseGenerate.vue**
   - 同上

3. **CourseDesignGenerate.vue**
   - 同上

4. **列表页面**
   - 使用卡片网格布局
   - 添加筛选和排序
   - 优化操作按钮

## 实施步骤

1. 先创建通用组件（如果需要）
2. 逐个页面优化
3. 测试响应式布局
4. 统一配色和间距
5. 优化加载和错误状态
