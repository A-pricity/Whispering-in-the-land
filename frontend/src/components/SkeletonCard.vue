<template>
  <el-card shadow="hover" class="skeleton-card">
    <template #header>
      <div class="skeleton-header">
        <el-skeleton :rows="1" animated />
      </div>
    </template>
    <div class="skeleton-content">
      <el-skeleton :rows="3" animated />
    </div>
    <div class="skeleton-actions">
      <el-skeleton :rows="1" animated />
    </div>
  </el-card>
</template>

<script setup>
</script>

<style scoped>
.skeleton-card {
  height: 100%;
}

.skeleton-header {
  padding: 4px 0;
}

.skeleton-content {
  padding: 10px 0;
  min-height: 120px;
}

.skeleton-actions {
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}
</style>
