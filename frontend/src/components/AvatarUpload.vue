<template>
  <div class="avatar-upload-container">
    <!-- 当前头像显示 -->
    <div class="avatar-preview">
      <el-avatar 
        :size="120" 
        :src="previewUrl || currentAvatar" 
        :icon="UserFilled"
        class="avatar-image"
      />
      <div 
        v-if="uploading" 
        class="upload-overlay"
      >
        <el-progress 
          type="circle" 
          :percentage="uploadProgress"
          :width="80"
        />
      </div>
    </div>

    <!-- 上传区域 -->
    <div 
      class="upload-area"
      :class="{ 'is-dragover': isDragOver }"
      @drop.prevent="handleDrop"
      @dragover.prevent="handleDragOver"
      @dragleave.prevent="handleDragLeave"
    >
      <input
        ref="fileInputRef"
        type="file"
        accept="image/jpeg,image/png,image/gif"
        @change="handleFileSelect"
        class="file-input"
      />
      
      <div class="upload-content">
        <el-icon class="upload-icon"><Upload /></el-icon>
        <div class="upload-text">
          <p class="main-text">点击或拖拽图片到此处上传</p>
          <p class="sub-text">支持 JPG、PNG、GIF 格式，最大 5MB</p>
        </div>
      </div>
    </div>

    <!-- 操作按钮 -->
    <div class="action-buttons">
      <el-button 
        type="primary" 
        @click="triggerFileInput"
        :loading="uploading"
        :disabled="uploading"
      >
        <el-icon><Upload /></el-icon>
        选择图片
      </el-button>
      
      <el-button 
        v-if="currentAvatar || previewUrl"
        type="danger"
        plain
        @click="handleRemove"
        :disabled="uploading"
      >
        <el-icon><Delete /></el-icon>
        删除头像
      </el-button>
    </div>

    <!-- 错误提示 -->
    <div v-if="errorMessage" class="error-message">
      <el-alert
        :title="errorMessage"
        type="error"
        :closable="true"
        @close="errorMessage = ''"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { UserFilled, Upload, Delete } from '@element-plus/icons-vue'

const props = defineProps({
  currentAvatar: {
    type: String,
    default: ''
  },
  maxSize: {
    type: Number,
    default: 5 * 1024 * 1024 // 5MB
  }
})

const emit = defineEmits(['upload', 'remove'])

// 状态
const fileInputRef = ref(null)
const previewUrl = ref('')
const uploading = ref(false)
const uploadProgress = ref(0)
const isDragOver = ref(false)
const errorMessage = ref('')

// 触发文件选择
function triggerFileInput() {
  fileInputRef.value?.click()
}

// 处理文件选择
function handleFileSelect(event) {
  const file = event.target.files?.[0]
  if (file) {
    validateAndProcessFile(file)
  }
  // 清空input，允许重复选择同一文件
  event.target.value = ''
}

// 处理拖放
function handleDrop(event) {
  isDragOver.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) {
    validateAndProcessFile(file)
  }
}

function handleDragOver() {
  isDragOver.value = true
}

function handleDragLeave() {
  isDragOver.value = false
}

// 验证并处理文件
function validateAndProcessFile(file) {
  errorMessage.value = ''

  // 验证文件类型
  const validTypes = ['image/jpeg', 'image/png', 'image/gif']
  if (!validTypes.includes(file.type)) {
    errorMessage.value = '只支持 JPG、PNG、GIF 格式的图片'
    ElMessage.error(errorMessage.value)
    return
  }

  // 验证文件大小
  if (file.size > props.maxSize) {
    const maxSizeMB = (props.maxSize / (1024 * 1024)).toFixed(1)
    errorMessage.value = `图片大小不能超过 ${maxSizeMB}MB`
    ElMessage.error(errorMessage.value)
    return
  }

  // 生成预览
  generatePreview(file)

  // 触发上传
  uploadFile(file)
}

// 生成预览
function generatePreview(file) {
  const reader = new FileReader()
  reader.onload = (e) => {
    previewUrl.value = e.target?.result
  }
  reader.readAsDataURL(file)
}

// 上传文件
async function uploadFile(file) {
  uploading.value = true
  uploadProgress.value = 0

  try {
    // 模拟上传进度
    const progressInterval = setInterval(() => {
      if (uploadProgress.value < 90) {
        uploadProgress.value += 10
      }
    }, 100)

    // 触发上传事件
    await emit('upload', file, (progress) => {
      uploadProgress.value = progress
    })

    clearInterval(progressInterval)
    uploadProgress.value = 100

    ElMessage.success('头像上传成功')
  } catch (error) {
    errorMessage.value = error.message || '上传失败，请重试'
    ElMessage.error(errorMessage.value)
    previewUrl.value = '' // 清除预览
  } finally {
    uploading.value = false
    setTimeout(() => {
      uploadProgress.value = 0
    }, 1000)
  }
}

// 删除头像
function handleRemove() {
  previewUrl.value = ''
  emit('remove')
}
</script>

<style scoped>
.avatar-upload-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  padding: 20px;
}

.avatar-preview {
  position: relative;
  width: 120px;
  height: 120px;
}

.avatar-image {
  width: 100%;
  height: 100%;
  border: 2px solid #e0e0e0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.upload-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.upload-area {
  width: 100%;
  max-width: 400px;
  min-height: 150px;
  border: 2px dashed #d9d9d9;
  border-radius: 8px;
  background: #fafafa;
  cursor: pointer;
  /* 添加浏览器前缀的过渡效果 */
  -webkit-transition: all 0.3s ease;
  -moz-transition: all 0.3s ease;
  -ms-transition: all 0.3s ease;
  -o-transition: all 0.3s ease;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
  box-sizing: border-box;
}

.upload-area:hover {
  border-color: #409eff;
  background: #f0f9ff;
}

.upload-area.is-dragover {
  border-color: #409eff;
  background: #e6f7ff;
  /* 添加浏览器前缀的变换效果 */
  -webkit-transform: scale(1.02);
  -moz-transform: scale(1.02);
  -ms-transform: scale(1.02);
  -o-transform: scale(1.02);
  transform: scale(1.02);
}

.file-input {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}

.upload-content {
  /* 添加flexbox浏览器前缀 */
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-orient: vertical;
  -webkit-box-direction: normal;
  -ms-flex-direction: column;
  flex-direction: column;
  -webkit-box-align: center;
  -ms-flex-align: center;
  align-items: center;
  -webkit-box-pack: center;
  -ms-flex-pack: center;
  justify-content: center;
  padding: 30px;
  pointer-events: none;
}

.upload-icon {
  font-size: 48px;
  color: #8c939d;
  margin-bottom: 16px;
}

.upload-text {
  text-align: center;
}

.main-text {
  font-size: 14px;
  color: #606266;
  margin: 0 0 8px 0;
}

.sub-text {
  font-size: 12px;
  color: #909399;
  margin: 0;
}

.action-buttons {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}

.error-message {
  width: 100%;
  max-width: 400px;
}

@media (max-width: 768px) {
  .avatar-upload-container {
    padding: 15px;
  }

  .upload-area {
    min-height: 120px;
  }

  .upload-content {
    padding: 20px;
  }

  .upload-icon {
    font-size: 36px;
  }

  .action-buttons {
    width: 100%;
  }

  .action-buttons .el-button {
    flex: 1;
  }
}
</style>
