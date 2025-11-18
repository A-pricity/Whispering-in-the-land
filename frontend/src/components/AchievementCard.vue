<template>
  <div 
    class="achievement-card" 
    :class="{ 
      'unlocked': achievement.is_unlocked,
      'in-progress': !achievement.is_unlocked && achievement.progress > 0,
      'locked': !achievement.is_unlocked && achievement.progress === 0
    }"
  >
    <div class="achievement-icon-container">
      <!-- 如果是emoji或单字符，直接显示 -->
      <div 
        v-if="achievement.icon_url && achievement.icon_url.length <= 4" 
        class="achievement-icon emoji-icon"
        :class="{ 'grayscale': !achievement.is_unlocked }"
      >
        {{ achievement.icon_url }}
      </div>
      <!-- 如果是URL，显示图片 -->
      <img 
        v-else-if="achievement.icon_url" 
        :src="achievement.icon_url" 
        :alt="achievement.name"
        class="achievement-icon"
        :class="{ 'grayscale': !achievement.is_unlocked }"
      />
      <!-- 默认图标 -->
      <div v-else class="achievement-icon-placeholder" :class="{ 'grayscale': !achievement.is_unlocked }">
        <el-icon :size="48">
          <component :is="getDefaultIcon" />
        </el-icon>
      </div>
      
      <div v-if="achievement.is_unlocked" class="unlock-badge">
        <el-icon><Check /></el-icon>
      </div>
      
      <div v-if="!achievement.is_unlocked && achievement.progress > 0" class="progress-ring">
        <svg width="100%" height="100%" viewBox="0 0 100 100">
          <circle
            cx="50"
            cy="50"
            r="45"
            fill="none"
            stroke="#e0e0e0"
            stroke-width="8"
          />
          <circle
            cx="50"
            cy="50"
            r="45"
            fill="none"
            stroke="#409eff"
            stroke-width="8"
            :stroke-dasharray="circumference"
            :stroke-dashoffset="progressOffset"
            transform="rotate(-90 50 50)"
            class="progress-circle"
          />
        </svg>
        <span class="progress-text">{{ achievement.progress }}%</span>
      </div>
    </div>

    <div class="achievement-content">
      <h3 class="achievement-name">{{ achievement.name }}</h3>
      <p class="achievement-description">{{ achievement.description }}</p>
      
      <!-- 进度详情（未解锁且有进度时显示） -->
      <div v-if="!achievement.is_unlocked && achievement.progress > 0" class="progress-detail">
        <div class="progress-bar-container">
          <el-progress 
            :percentage="achievement.progress" 
            :stroke-width="8"
            :show-text="false"
          />
        </div>
        <div class="progress-values">
          <span class="current-value">{{ achievement.current_value || 0 }}</span>
          <span class="separator">/</span>
          <span class="target-value">{{ achievement.target_value || '?' }}</span>
        </div>
      </div>
      
      <div class="achievement-footer">
        <div class="achievement-points">
          <el-icon><Star /></el-icon>
          <span>{{ achievement.points }} 积分</span>
        </div>
        
        <div v-if="achievement.is_unlocked" class="unlock-time">
          <el-icon><Clock /></el-icon>
          <span>{{ formatDate(achievement.unlocked_at) }}</span>
        </div>
        
        <div v-else-if="achievement.progress > 0" class="progress-info">
          <el-icon><TrendCharts /></el-icon>
          <span>{{ achievement.progress }}%</span>
        </div>
        
        <div v-else class="locked-info">
          <el-icon><Lock /></el-icon>
          <span>未解锁</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { 
  Trophy, Check, Star, Clock, Lock, TrendCharts,
  Reading, EditPen, Picture, Notebook, Medal
} from '@element-plus/icons-vue'

const props = defineProps({
  achievement: {
    type: Object,
    required: true
  }
})

const circumference = computed(() => 2 * Math.PI * 45)
const progressOffset = computed(() => {
  const progress = props.achievement.progress || 0
  return circumference.value - (progress / 100) * circumference.value
})

// 根据成就类型获取默认图标组件
const getDefaultIcon = computed(() => {
  if (!props.achievement.trigger_condition?.event_type) {
    return Trophy
  }
  
  const eventType = props.achievement.trigger_condition.event_type
  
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
})

const formatDate = (dateString) => {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}
</script>

<style scoped>
.achievement-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
  display: flex;
  gap: 20px;
  position: relative;
  overflow: hidden;
}

.achievement-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #409eff, #67c23a);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.achievement-card.unlocked::before {
  opacity: 1;
}

.achievement-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.achievement-card.locked {
  opacity: 0.7;
}

.achievement-icon-container {
  position: relative;
  flex-shrink: 0;
  width: 100px;
  height: 100px;
}

.achievement-icon,
.achievement-icon-placeholder {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
}

.achievement-icon {
  object-fit: cover;
}

.emoji-icon {
  font-size: 48px;
  line-height: 1;
}

.achievement-icon-placeholder {
  color: #909399;
}

.grayscale {
  filter: grayscale(100%);
}

.achievement-card.unlocked .achievement-icon,
.achievement-card.unlocked .achievement-icon-placeholder {
  box-shadow: 0 0 20px rgba(103, 194, 58, 0.4);
}

.unlock-badge {
  position: absolute;
  bottom: -5px;
  right: -5px;
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #67c23a, #85ce61);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.4);
  animation: badgePop 0.5s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.progress-ring {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.progress-circle {
  transition: stroke-dashoffset 0.5s ease;
}

.progress-text {
  position: absolute;
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.achievement-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.achievement-name {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.achievement-card.locked .achievement-name {
  color: #909399;
}

.achievement-description {
  font-size: 14px;
  color: #606266;
  margin: 0;
  line-height: 1.6;
  flex: 1;
}

.achievement-card.locked .achievement-description {
  color: #c0c4cc;
}

.progress-detail {
  margin: 12px 0;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.progress-bar-container {
  margin-bottom: 8px;
}

.progress-values {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  font-size: 16px;
  font-weight: 600;
}

.current-value {
  color: #409eff;
}

.separator {
  color: #909399;
}

.target-value {
  color: #606266;
}

.achievement-footer {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 13px;
  color: #909399;
  margin-top: auto;
}

.achievement-points,
.unlock-time,
.progress-info,
.locked-info {
  display: flex;
  align-items: center;
  gap: 4px;
}

.achievement-points {
  color: #f59e0b;
  font-weight: 600;
}

.unlock-time {
  color: #67c23a;
}

.progress-info {
  color: #409eff;
}

@keyframes badgePop {
  0% {
    transform: scale(0);
  }
  50% {
    transform: scale(1.2);
  }
  100% {
    transform: scale(1);
  }
}

@media (max-width: 768px) {
  .achievement-card {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }

  .achievement-footer {
    flex-wrap: wrap;
    justify-content: center;
  }
}
</style>
