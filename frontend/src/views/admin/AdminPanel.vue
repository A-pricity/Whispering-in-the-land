<template>
  <div class="admin-panel">
    <el-tabs v-model="activeTab" type="border-card">
      <el-tab-pane label="系统概览" name="dashboard">
        <SystemDashboard />
      </el-tab-pane>
      
      <el-tab-pane label="用户管理" name="users">
        <UserManagement />
      </el-tab-pane>
      
      <el-tab-pane label="成就管理" name="achievements">
        <AchievementManagement />
      </el-tab-pane>
      
      <el-tab-pane label="基础数据" name="basic-data">
        <BasicDataManagement />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import SystemDashboard from './SystemDashboard.vue'
import UserManagement from './UserManagement.vue'
import AchievementManagement from './AchievementManagement.vue'
import BasicDataManagement from './BasicDataManagement.vue'

const activeTab = ref('dashboard')
</script>

<style scoped>
.admin-panel {
  padding: 20px;
}

:deep(.el-tabs--border-card) {
  border: none;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

:deep(.el-tabs__header) {
  background-color: #f5f7fa;
}

:deep(.el-tabs__item) {
  font-size: 16px;
  padding: 0 30px;
}
</style>
