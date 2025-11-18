<template>
  <div class="empty-state">
    <div class="empty-icon">
      <el-icon :size="iconSize" :color="iconColor">
        <component :is="icon" />
      </el-icon>
    </div>
    <h3 v-if="title" class="empty-title">{{ title }}</h3>
    <p v-if="description" class="empty-description">{{ description }}</p>
    <div v-if="$slots.actions" class="empty-actions">
      <slot name="actions"></slot>
    </div>
  </div>
</template>

<script setup>
import { Document, FolderOpened, Search, Warning } from '@element-plus/icons-vue'

const props = defineProps({
  icon: {
    type: [String, Object],
    default: 'Document'
  },
  iconSize: {
    type: Number,
    default: 100
  },
  iconColor: {
    type: String,
    default: '#909399'
  },
  title: {
    type: String,
    default: ''
  },
  description: {
    type: String,
    default: ''
  }
})
</script>

<style scoped>
.empty-state {
  padding: 60px 20px;
  text-align: center;
  animation: fadeIn 0.4s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.empty-icon {
  margin-bottom: 20px;
  opacity: 0.6;
}

.empty-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
}

.empty-description {
  font-size: 14px;
  color: #909399;
  margin: 0 0 24px 0;
  line-height: 1.6;
}

.empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .empty-state {
    padding: 40px 15px;
  }

  .empty-icon :deep(.el-icon) {
    font-size: 80px !important;
  }

  .empty-title {
    font-size: 16px;
  }

  .empty-description {
    font-size: 13px;
  }

  .empty-actions {
    flex-direction: column;
  }

  .empty-actions .el-button {
    width: 100%;
  }
}
</style>
