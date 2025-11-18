<template>
  <Transition name="achievement-unlock">
    <div v-if="show" class="achievement-unlock-overlay" @click="handleClose">
      <div class="achievement-unlock-card" @click.stop>
        <div class="achievement-glow"></div>
        
        <div class="achievement-icon-wrapper">
          <div class="achievement-icon-glow"></div>
          <!-- 如果是emoji或单字符，直接显示 -->
          <div 
            v-if="achievement?.icon_url && achievement.icon_url.length <= 4" 
            class="achievement-icon emoji-icon"
          >
            {{ achievement.icon_url }}
          </div>
          <!-- 如果是URL，显示图片 -->
          <img 
            v-else-if="achievement?.icon_url" 
            :src="achievement.icon_url" 
            :alt="achievement.name"
            class="achievement-icon"
          />
          <!-- 默认图标 -->
          <div v-else class="achievement-icon-placeholder">
            <el-icon :size="80">
              <component :is="getDefaultIcon" />
            </el-icon>
          </div>
        </div>

        <h2 class="achievement-title">🎉 成就解锁！</h2>
        <h3 class="achievement-name">{{ achievement?.name }}</h3>
        <p class="achievement-description">{{ achievement?.description }}</p>
        
        <div class="achievement-points">
          <el-icon><Star /></el-icon>
          <span>+{{ achievement?.points }} 积分</span>
        </div>

        <el-button 
          type="primary" 
          size="large" 
          @click="handleClose"
          class="close-button"
        >
          太棒了！
        </el-button>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { computed } from 'vue'
import { 
  Trophy, Star,
  Reading, EditPen, Picture, Notebook, Medal
} from '@element-plus/icons-vue'

const props = defineProps({
  show: {
    type: Boolean,
    default: false
  },
  achievement: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

// 根据成就类型获取默认图标组件
const getDefaultIcon = computed(() => {
  if (!props.achievement?.trigger_condition?.event_type) {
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

const handleClose = () => {
  emit('close')
}
</script>

<style scoped>
.achievement-unlock-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  backdrop-filter: blur(5px);
}

.achievement-unlock-card {
  position: relative;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 20px;
  padding: 40px;
  max-width: 500px;
  width: 90%;
  text-align: center;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  animation: cardAppear 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
  overflow: hidden;
}

.achievement-glow {
  position: absolute;
  top: -50%;
  left: -50%;
  right: -50%;
  bottom: -50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.3) 0%, transparent 70%);
  animation: glowPulse 2s ease-in-out infinite;
}

.achievement-icon-wrapper {
  position: relative;
  width: 160px;
  height: 160px;
  margin: 0 auto 30px;
}

.achievement-icon-glow {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 180px;
  height: 180px;
  background: radial-gradient(circle, rgba(255, 215, 0, 0.6) 0%, transparent 70%);
  border-radius: 50%;
  animation: iconGlow 1.5s ease-in-out infinite;
}

.achievement-icon,
.achievement-icon-placeholder {
  position: relative;
  width: 160px;
  height: 160px;
  border-radius: 50%;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
  animation: iconBounce 0.8s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.achievement-icon {
  object-fit: cover;
}

.emoji-icon {
  font-size: 80px;
  line-height: 1;
}

.achievement-icon-placeholder {
  color: #667eea;
  font-size: 80px;
}

.achievement-title {
  font-size: 32px;
  font-weight: bold;
  color: white;
  margin: 0 0 15px 0;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
  animation: textAppear 0.8s ease-out 0.2s both;
}

.achievement-name {
  font-size: 28px;
  font-weight: 600;
  color: #ffd700;
  margin: 0 0 15px 0;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
  animation: textAppear 0.8s ease-out 0.3s both;
}

.achievement-description {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.9);
  margin: 0 0 25px 0;
  line-height: 1.6;
  animation: textAppear 0.8s ease-out 0.4s both;
}

.achievement-points {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: rgba(255, 255, 255, 0.2);
  padding: 10px 20px;
  border-radius: 25px;
  color: #ffd700;
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 30px;
  animation: textAppear 0.8s ease-out 0.5s both;
}

.close-button {
  animation: textAppear 0.8s ease-out 0.6s both;
}

/* Animations */
@keyframes cardAppear {
  0% {
    opacity: 0;
    transform: scale(0.5) translateY(50px);
  }
  100% {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

@keyframes iconBounce {
  0% {
    opacity: 0;
    transform: scale(0) rotate(-180deg);
  }
  50% {
    transform: scale(1.1) rotate(10deg);
  }
  100% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }
}

@keyframes textAppear {
  0% {
    opacity: 0;
    transform: translateY(20px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes glowPulse {
  0%, 100% {
    opacity: 0.5;
  }
  50% {
    opacity: 0.8;
  }
}

@keyframes iconGlow {
  0%, 100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.6;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.2);
    opacity: 0.3;
  }
}

/* Transition */
.achievement-unlock-enter-active,
.achievement-unlock-leave-active {
  transition: opacity 0.3s ease;
}

.achievement-unlock-enter-from,
.achievement-unlock-leave-to {
  opacity: 0;
}
</style>
