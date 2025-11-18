<template>
  <div class="achievement-management">
    <!-- 系统健康检查和统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon achievements-icon">
              <el-icon :size="40"><Trophy /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ healthData.statistics?.total_achievements || 0 }}</div>
              <div class="stat-label">成就定义总数</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon users-icon">
              <el-icon :size="40"><User /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ healthData.statistics?.total_users || 0 }}</div>
              <div class="stat-label">用户总数</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon unlocked-icon">
              <el-icon :size="40"><CircleCheck /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ healthData.statistics?.total_unlocked || 0 }}</div>
              <div class="stat-label">已解锁总数</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon progress-icon">
              <el-icon :size="40"><Clock /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ healthData.statistics?.in_progress || 0 }}</div>
              <div class="stat-label">进行中</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 系统健康状态 -->
    <el-card class="health-card" :class="healthStatusClass">
      <template #header>
        <div class="card-header">
          <h3>
            <el-icon><Monitor /></el-icon>
            系统健康状态
          </h3>
          <el-button 
            type="primary" 
            size="small" 
            @click="checkHealth"
            :loading="healthChecking"
          >
            <el-icon><Refresh /></el-icon>
            刷新检查
          </el-button>
        </div>
      </template>
      
      <div class="health-content">
        <div class="health-status">
          <el-tag 
            :type="healthData.status === 'healthy' ? 'success' : 'warning'" 
            size="large"
          >
            {{ healthData.status === 'healthy' ? '✓ 正常' : '⚠ 警告' }}
          </el-tag>
          <span class="health-message">{{ healthData.message || '等待检查...' }}</span>
        </div>
        
        <div v-if="healthData.statistics" class="health-stats">
          <div class="stat-item">
            <span class="label">平均解锁率:</span>
            <span class="value">{{ healthData.statistics.average_unlock_rate }}%</span>
          </div>
          <div class="stat-item">
            <span class="label">最后检查时间:</span>
            <span class="value">{{ formatDateTime(healthData.timestamp) }}</span>
          </div>
        </div>

        <div v-if="healthData.issues && healthData.issues.length > 0" class="health-issues">
          <h4>发现的问题:</h4>
          <el-alert
            v-for="(issue, index) in healthData.issues"
            :key="index"
            :title="`成就: ${issue.name}`"
            :description="issue.issue"
            type="warning"
            show-icon
            :closable="false"
            style="margin-bottom: 10px"
          />
        </div>
      </div>
    </el-card>

    <!-- 追溯解锁操作 -->
    <el-card class="retroactive-card">
      <template #header>
        <div class="card-header">
          <h3>
            <el-icon><MagicStick /></el-icon>
            追溯解锁管理
          </h3>
        </div>
      </template>

      <div class="retroactive-content">
        <el-alert
          title="追溯解锁说明"
          type="info"
          :closable="false"
          style="margin-bottom: 20px"
        >
          <p>追溯解锁功能用于为已满足条件但未解锁的成就进行补发。适用场景：</p>
          <ul>
            <li>新增成就后，为符合条件的用户批量解锁</li>
            <li>修复成就系统bug后，补发遗漏的成就</li>
            <li>系统维护后，重新检查所有用户的成就状态</li>
          </ul>
        </el-alert>

        <div class="retroactive-actions">
          <el-button
            type="primary"
            size="large"
            @click="triggerRetroactiveUnlockAll"
            :loading="retroactiveLoading"
            :disabled="retroactiveLoading"
          >
            <el-icon><Promotion /></el-icon>
            为所有用户追溯解锁
          </el-button>

          <el-button
            type="success"
            size="large"
            @click="showUserUnlockDialog = true"
            :disabled="retroactiveLoading"
          >
            <el-icon><User /></el-icon>
            为指定用户追溯解锁
          </el-button>

          <el-button
            type="warning"
            size="large"
            @click="showAchievementUnlockDialog = true"
            :disabled="retroactiveLoading"
          >
            <el-icon><Trophy /></el-icon>
            为特定成就批量解锁
          </el-button>
        </div>

        <!-- 执行结果显示 -->
        <div v-if="retroactiveResult" class="retroactive-result">
          <el-alert
            :title="retroactiveResult.success ? '✓ 追溯解锁完成' : '✗ 追溯解锁失败'"
            :type="retroactiveResult.success ? 'success' : 'error'"
            :closable="false"
            style="margin-bottom: 15px"
          >
            <p>{{ retroactiveResult.message }}</p>
          </el-alert>

          <div v-if="retroactiveResult.success && retroactiveResult.data" class="result-details">
            <h4>执行详情:</h4>
            <div class="detail-grid">
              <div class="detail-item" v-if="retroactiveResult.data.total_users !== undefined">
                <span class="label">总用户数:</span>
                <span class="value">{{ retroactiveResult.data.total_users }}</span>
              </div>
              <div class="detail-item" v-if="retroactiveResult.data.processed_users !== undefined">
                <span class="label">处理用户数:</span>
                <span class="value">{{ retroactiveResult.data.processed_users }}</span>
              </div>
              <div class="detail-item" v-if="retroactiveResult.data.total_unlocked !== undefined">
                <span class="label">解锁成就总数:</span>
                <span class="value highlight">{{ retroactiveResult.data.total_unlocked }}</span>
              </div>
              <div class="detail-item" v-if="retroactiveResult.data.unlocked_count !== undefined">
                <span class="label">解锁数量:</span>
                <span class="value highlight">{{ retroactiveResult.data.unlocked_count }}</span>
              </div>
              <div class="detail-item" v-if="retroactiveResult.data.checked_count !== undefined">
                <span class="label">检查成就数:</span>
                <span class="value">{{ retroactiveResult.data.checked_count }}</span>
              </div>
            </div>

            <!-- 显示解锁的成就列表 -->
            <div v-if="retroactiveResult.data.unlocked_achievements && retroactiveResult.data.unlocked_achievements.length > 0" class="unlocked-list">
              <h4>解锁的成就:</h4>
              <el-tag
                v-for="achievement in retroactiveResult.data.unlocked_achievements"
                :key="achievement"
                type="success"
                style="margin: 5px"
              >
                {{ achievement }}
              </el-tag>
            </div>

            <!-- 显示详细的用户解锁信息 -->
            <div v-if="retroactiveResult.data.details && retroactiveResult.data.details.length > 0" class="user-details">
              <h4>用户解锁详情:</h4>
              <el-table :data="retroactiveResult.data.details" size="small" max-height="300">
                <el-table-column prop="user_id" label="用户ID" width="280" />
                <el-table-column prop="unlocked_count" label="解锁数量" width="100" align="center" />
                <el-table-column label="解锁成就" min-width="200">
                  <template #default="{ row }">
                    <el-tag
                      v-for="achievement in row.unlocked_achievements"
                      :key="achievement"
                      size="small"
                      type="success"
                      style="margin: 2px"
                    >
                      {{ achievement }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 成就定义管理 -->
    <el-card>
      <template #header>
        <div class="card-header">
          <h3>
            <el-icon><List /></el-icon>
            成就定义管理
          </h3>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            创建成就
          </el-button>
        </div>
      </template>

      <!-- 成就列表 -->
      <el-table :data="achievements" v-loading="loading" stripe>
        <el-table-column prop="name" label="成就名称" width="200" />
        <el-table-column prop="description" label="描述" min-width="300" />
        <el-table-column prop="points" label="积分" width="100" align="center" />
        <el-table-column label="图标" width="100" align="center">
          <template #default="{ row }">
            <!-- 如果是emoji或短字符串，直接显示 -->
            <span v-if="row.icon_url && row.icon_url.length <= 4" style="font-size: 32px">
              {{ row.icon_url }}
            </span>
            <!-- 如果是URL，显示小图标 -->
            <img 
              v-else-if="row.icon_url" 
              :src="row.icon_url" 
              alt="icon"
              style="width: 32px; height: 32px; border-radius: 50%; object-fit: cover;"
            />
            <!-- 无图标时显示默认图标 -->
            <el-icon v-else :size="32" style="color: #909399;">
              <component :is="getDefaultIconForEventType(row.trigger_condition?.event_type)" />
            </el-icon>
          </template>
        </el-table-column>
        <el-table-column label="触发条件" width="150">
          <template #default="{ row }">
            <el-tag size="small">{{ getEventTypeLabel(row.trigger_condition?.event_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="handleEdit(row)">
              编辑
            </el-button>
            <el-button type="danger" size="small" @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建/编辑成就对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEditing ? '编辑成就' : '创建成就'"
      width="600px"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="成就名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入成就名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="请输入成就描述"
          />
        </el-form-item>
        <el-form-item label="积分" prop="points">
          <el-input-number v-model="form.points" :min="0" :max="1000" />
        </el-form-item>
        <el-form-item label="图标" prop="icon_url">
          <el-input v-model="form.icon_url" placeholder="输入emoji（如🏆）或图片URL" />
          <span class="form-tip">
            支持emoji表情符号或图片URL。留空将使用默认图标。
          </span>
        </el-form-item>
        <el-form-item label="事件类型" prop="event_type">
          <el-select v-model="form.event_type" placeholder="请选择触发事件类型">
            <el-option label="完成测验" value="quiz_completed" />
            <el-option label="生成教学材料" value="material_generated" />
            <el-option label="生成练习题" value="exercise_generated" />
            <el-option label="创建班级" value="class_created" />
            <el-option label="加入班级" value="class_joined" />
            <el-option label="添加诗词" value="poetry_added" />
            <el-option label="上传大纲" value="syllabus_uploaded" />
            <el-option label="错题掌握" value="wrong_question_mastered" />
          </el-select>
        </el-form-item>
        <el-form-item label="触发次数" prop="threshold">
          <el-input-number v-model="form.threshold" :min="1" :max="1000" />
          <span class="form-tip">达到此次数后解锁成就</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEditing ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 为指定用户追溯解锁对话框 -->
    <el-dialog
      v-model="showUserUnlockDialog"
      title="为指定用户追溯解锁"
      width="500px"
    >
      <el-form label-width="100px">
        <el-form-item label="用户ID">
          <el-input 
            v-model="targetUserId" 
            placeholder="请输入用户UUID"
            clearable
          />
          <span class="form-tip">输入要追溯解锁的用户UUID</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showUserUnlockDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="triggerRetroactiveUnlockUser"
          :loading="retroactiveLoading"
          :disabled="!targetUserId"
        >
          执行追溯解锁
        </el-button>
      </template>
    </el-dialog>

    <!-- 为特定成就批量解锁对话框 -->
    <el-dialog
      v-model="showAchievementUnlockDialog"
      title="为特定成就批量解锁"
      width="500px"
    >
      <el-form label-width="100px">
        <el-form-item label="选择成就">
          <el-select 
            v-model="targetAchievementId" 
            placeholder="请选择成就"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="achievement in achievements"
              :key="achievement.id"
              :label="achievement.name"
              :value="achievement.id"
            >
              <span>{{ achievement.name }}</span>
              <span style="float: right; color: #8492a6; font-size: 13px">
                {{ achievement.points }}积分
              </span>
            </el-option>
          </el-select>
          <span class="form-tip">为所有符合条件的用户解锁此成就</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAchievementUnlockDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="triggerUnlockSpecificAchievement"
          :loading="retroactiveLoading"
          :disabled="!targetAchievementId"
        >
          执行批量解锁
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Trophy, Reading, EditPen, Picture, Notebook, User, CircleCheck, Clock,
  Monitor, Refresh, MagicStick, Promotion, List, Plus
} from '@element-plus/icons-vue'
import api from '@/utils/api'

const achievements = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const isEditing = ref(false)
const formRef = ref(null)

// 健康检查相关
const healthData = ref({
  status: 'unknown',
  message: '等待检查...',
  timestamp: null,
  statistics: {
    total_achievements: 0,
    total_users: 0,
    total_unlocked: 0,
    in_progress: 0,
    average_unlock_rate: 0
  },
  issues: []
})
const healthChecking = ref(false)

// 追溯解锁相关
const retroactiveLoading = ref(false)
const retroactiveResult = ref(null)
const showUserUnlockDialog = ref(false)
const showAchievementUnlockDialog = ref(false)
const targetUserId = ref('')
const targetAchievementId = ref('')

const form = ref({
  id: '',
  name: '',
  description: '',
  points: 10,
  icon_url: '',
  event_type: '',
  threshold: 1
})

const rules = {
  name: [{ required: true, message: '请输入成就名称', trigger: 'blur' }],
  description: [{ required: true, message: '请输入成就描述', trigger: 'blur' }],
  points: [{ required: true, message: '请输入积分', trigger: 'blur' }],
  event_type: [{ required: true, message: '请选择事件类型', trigger: 'change' }],
  threshold: [{ required: true, message: '请输入触发次数', trigger: 'blur' }]
}

const getEventTypeLabel = (eventType) => {
  const labels = {
    quiz_completed: '完成测验',
    material_generated: '生成教学材料',
    exercise_generated: '生成练习题',
    class_created: '创建班级',
    class_joined: '加入班级',
    poetry_added: '添加诗词',
    syllabus_uploaded: '上传大纲',
    wrong_question_mastered: '错题掌握',
    image_generated: '生成图像',
    quiz_created: '创建测验',
    high_score: '高分成绩',
    perfect_score: '满分成绩',
    consecutive_days: '连续学习'
  }
  return labels[eventType] || eventType
}

const getDefaultIconForEventType = (eventType) => {
  if (!eventType) return Trophy
  
  // 学习类成就
  if (['quiz_completed', 'high_score', 'perfect_score', 'consecutive_days'].includes(eventType)) {
    return Reading
  }
  
  // 教学材料类成就
  if (['material_generated', 'course_design_created'].includes(eventType)) {
    return Notebook
  }
  
  // 练习题类成就
  if (['exercise_generated'].includes(eventType)) {
    return EditPen
  }
  
  // 诗词类成就
  if (['poetry_added'].includes(eventType)) {
    return Reading
  }
  
  // 图像生成类成就
  if (['image_generated'].includes(eventType)) {
    return Picture
  }
  
  // 测验创建类成就
  if (['quiz_created'].includes(eventType)) {
    return EditPen
  }
  
  // 默认奖杯图标
  return Trophy
}

const healthStatusClass = computed(() => {
  if (healthData.value.status === 'healthy') return 'health-healthy'
  if (healthData.value.status === 'warning') return 'health-warning'
  return 'health-unknown'
})

const fetchAchievements = async () => {
  loading.value = true
  try {
    const response = await api.get('/achievements/admin/all')
    achievements.value = response.data
  } catch (error) {
    console.error('获取成就列表失败:', error)
    ElMessage.error('获取成就列表失败')
  } finally {
    loading.value = false
  }
}

const checkHealth = async () => {
  healthChecking.value = true
  try {
    const response = await api.get('/achievements/admin/health-check')
    healthData.value = response.data
    
    if (healthData.value.status === 'healthy') {
      ElMessage.success('系统健康检查完成：运行正常')
    } else {
      ElMessage.warning(`系统健康检查完成：${healthData.value.message}`)
    }
  } catch (error) {
    console.error('健康检查失败:', error)
    ElMessage.error(error.response?.data?.detail || '健康检查失败')
    healthData.value = {
      status: 'error',
      message: '健康检查失败',
      timestamp: new Date().toISOString(),
      statistics: healthData.value.statistics,
      issues: []
    }
  } finally {
    healthChecking.value = false
  }
}

const triggerRetroactiveUnlockAll = async () => {
  try {
    await ElMessageBox.confirm(
      '此操作将检查所有用户的成就完成情况，并为符合条件的用户解锁成就。这可能需要一些时间，确定要继续吗？',
      '确认追溯解锁',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    retroactiveLoading.value = true
    retroactiveResult.value = null

    const response = await api.post('/achievements/admin/retroactive-unlock')
    retroactiveResult.value = response.data

    if (response.data.success) {
      ElMessage.success(response.data.message)
      // 刷新健康检查数据
      await checkHealth()
    } else {
      ElMessage.error(response.data.message || '追溯解锁失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('追溯解锁失败:', error)
      retroactiveResult.value = {
        success: false,
        message: error.response?.data?.detail || '追溯解锁失败'
      }
      ElMessage.error(error.response?.data?.detail || '追溯解锁失败')
    }
  } finally {
    retroactiveLoading.value = false
  }
}

const triggerRetroactiveUnlockUser = async () => {
  if (!targetUserId.value) {
    ElMessage.warning('请输入用户ID')
    return
  }

  retroactiveLoading.value = true
  retroactiveResult.value = null

  try {
    const response = await api.post(`/achievements/admin/retroactive-unlock/${targetUserId.value}`)
    retroactiveResult.value = response.data

    if (response.data.success) {
      ElMessage.success(response.data.message)
      showUserUnlockDialog.value = false
      targetUserId.value = ''
      // 刷新健康检查数据
      await checkHealth()
    } else {
      ElMessage.error(response.data.message || '追溯解锁失败')
    }
  } catch (error) {
    console.error('追溯解锁失败:', error)
    retroactiveResult.value = {
      success: false,
      message: error.response?.data?.detail || '追溯解锁失败'
    }
    ElMessage.error(error.response?.data?.detail || '追溯解锁失败')
  } finally {
    retroactiveLoading.value = false
  }
}

const triggerUnlockSpecificAchievement = async () => {
  if (!targetAchievementId.value) {
    ElMessage.warning('请选择成就')
    return
  }

  const achievement = achievements.value.find(a => a.id === targetAchievementId.value)
  
  try {
    await ElMessageBox.confirm(
      `此操作将为所有符合条件的用户解锁成就「${achievement?.name || '未知'}」，确定要继续吗？`,
      '确认批量解锁',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    retroactiveLoading.value = true
    retroactiveResult.value = null

    const response = await api.post(`/achievements/admin/unlock-achievement/${targetAchievementId.value}`)
    retroactiveResult.value = response.data

    if (response.data.success) {
      ElMessage.success(response.data.message)
      showAchievementUnlockDialog.value = false
      targetAchievementId.value = ''
      // 刷新健康检查数据
      await checkHealth()
    } else {
      ElMessage.error(response.data.message || '批量解锁失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量解锁失败:', error)
      retroactiveResult.value = {
        success: false,
        message: error.response?.data?.detail || '批量解锁失败'
      }
      ElMessage.error(error.response?.data?.detail || '批量解锁失败')
    }
  } finally {
    retroactiveLoading.value = false
  }
}

const formatDateTime = (timestamp) => {
  if (!timestamp) return '-'
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const handleCreate = () => {
  isEditing.value = false
  form.value = {
    id: '',
    name: '',
    description: '',
    points: 10,
    icon_url: '',
    event_type: '',
    threshold: 1
  }
  dialogVisible.value = true
}

const handleEdit = (achievement) => {
  isEditing.value = true
  form.value = {
    id: achievement.id,
    name: achievement.name,
    description: achievement.description,
    points: achievement.points,
    icon_url: achievement.icon_url || '',
    event_type: achievement.trigger_condition?.event_type || '',
    threshold: achievement.trigger_condition?.threshold || 1
  }
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      const data = {
        name: form.value.name,
        description: form.value.description,
        points: form.value.points,
        icon_url: form.value.icon_url || null,
        trigger_condition: {
          event_type: form.value.event_type,
          threshold: form.value.threshold
        }
      }
      
      if (isEditing.value) {
        await api.put(`/achievements/${form.value.id}`, data)
        ElMessage.success('成就更新成功')
      } else {
        await api.post('/achievements', data)
        ElMessage.success('成就创建成功')
      }
      
      dialogVisible.value = false
      fetchAchievements()
    } catch (error) {
      console.error('保存成就失败:', error)
      ElMessage.error(error.response?.data?.detail || '保存成就失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleDelete = async (achievement) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除成就 "${achievement.name}" 吗？用户已解锁的记录将保留。`,
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/achievements/${achievement.id}`)
    ElMessage.success('成就删除成功')
    fetchAchievements()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除成就失败:', error)
      ElMessage.error(error.response?.data?.detail || '删除成就失败')
    }
  }
}

onMounted(() => {
  fetchAchievements()
  checkHealth()
})
</script>

<style scoped>
.achievement-management {
  padding: 20px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  cursor: default;
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 10px 0;
}

.stat-icon {
  width: 70px;
  height: 70px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
  color: white;
}

.achievements-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.users-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.unlocked-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.progress-icon {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #303133;
  line-height: 1;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.health-card {
  margin-bottom: 20px;
  transition: all 0.3s;
}

.health-healthy {
  border-left: 4px solid #67c23a;
}

.health-warning {
  border-left: 4px solid #e6a23c;
}

.health-unknown {
  border-left: 4px solid #909399;
}

.health-content {
  padding: 10px 0;
}

.health-status {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-bottom: 20px;
}

.health-message {
  font-size: 16px;
  color: #606266;
}

.health-stats {
  display: flex;
  gap: 30px;
  margin-bottom: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
}

.health-stats .stat-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.health-stats .label {
  font-size: 13px;
  color: #909399;
}

.health-stats .value {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.health-issues {
  margin-top: 20px;
}

.health-issues h4 {
  margin: 0 0 15px 0;
  color: #e6a23c;
}

.retroactive-card {
  margin-bottom: 20px;
}

.retroactive-content {
  padding: 10px 0;
}

.retroactive-content ul {
  margin: 10px 0;
  padding-left: 20px;
}

.retroactive-content li {
  margin: 5px 0;
  color: #606266;
}

.retroactive-actions {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.retroactive-result {
  margin-top: 20px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 4px;
}

.result-details {
  margin-top: 15px;
}

.result-details h4 {
  margin: 0 0 15px 0;
  color: #303133;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  padding: 12px;
  background: white;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
}

.detail-item .label {
  color: #909399;
  font-size: 14px;
}

.detail-item .value {
  font-weight: bold;
  color: #303133;
  font-size: 16px;
}

.detail-item .value.highlight {
  color: #67c23a;
  font-size: 18px;
}

.unlocked-list {
  margin-top: 20px;
}

.unlocked-list h4 {
  margin: 0 0 10px 0;
  color: #303133;
}

.user-details {
  margin-top: 20px;
}

.user-details h4 {
  margin: 0 0 10px 0;
  color: #303133;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2,
.card-header h3 {
  margin: 0;
  font-size: 18px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.form-tip {
  display: block;
  margin-top: 5px;
  color: #909399;
  font-size: 12px;
}
</style>
