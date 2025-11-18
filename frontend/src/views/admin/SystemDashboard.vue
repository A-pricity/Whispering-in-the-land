<template>
  <div class="system-dashboard">
    <h2 class="page-title">系统统计仪表板</h2>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon user-icon">
              <el-icon :size="40"><User /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_users || 0 }}</div>
              <div class="stat-label">总用户数</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon teacher-icon">
              <el-icon :size="40"><Reading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_teachers || 0 }}</div>
              <div class="stat-label">教师用户</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon student-icon">
              <el-icon :size="40"><School /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_students || 0 }}</div>
              <div class="stat-label">学生用户</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon class-icon">
              <el-icon :size="40"><OfficeBuilding /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_classes || 0 }}</div>
              <div class="stat-label">班级数量</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 内容统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="8">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon poetry-icon">
              <el-icon :size="40"><Document /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_poetry || 0 }}</div>
              <div class="stat-label">诗词总数</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon material-icon">
              <el-icon :size="40"><Files /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_teaching_materials || 0 }}</div>
              <div class="stat-label">教学材料</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon quiz-icon">
              <el-icon :size="40"><Edit /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total_quizzes || 0 }}</div>
              <div class="stat-label">测验总数</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 用户分布图表 -->
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>用户角色分布</h3>
          </template>
          <div ref="userChartRef" style="height: 300px"></div>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>系统活动概览</h3>
          </template>
          <div class="activity-list">
            <div class="activity-item">
              <el-icon class="activity-icon"><User /></el-icon>
              <span>总用户数：{{ stats.total_users || 0 }}</span>
            </div>
            <div class="activity-item">
              <el-icon class="activity-icon"><OfficeBuilding /></el-icon>
              <span>活跃班级：{{ stats.total_classes || 0 }}</span>
            </div>
            <div class="activity-item">
              <el-icon class="activity-icon"><Document /></el-icon>
              <span>诗词库容量：{{ stats.total_poetry || 0 }}</span>
            </div>
            <div class="activity-item">
              <el-icon class="activity-icon"><Files /></el-icon>
              <span>生成材料数：{{ stats.total_teaching_materials || 0 }}</span>
            </div>
            <div class="activity-item">
              <el-icon class="activity-icon"><Edit /></el-icon>
              <span>完成测验数：{{ stats.total_quizzes || 0 }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  User,
  Reading,
  School,
  OfficeBuilding,
  Document,
  Files,
  Edit
} from '@element-plus/icons-vue'
import api from '@/utils/api'
import * as echarts from 'echarts'

const stats = ref({
  total_users: 0,
  total_teachers: 0,
  total_students: 0,
  total_classes: 0,
  total_poetry: 0,
  total_teaching_materials: 0,
  total_quizzes: 0
})

const userChartRef = ref(null)
let userChart = null

const fetchStats = async () => {
  try {
    const response = await api.get('/admin/stats')
    stats.value = response.data
    
    // 更新图表
    await nextTick()
    initUserChart()
  } catch (error) {
    console.error('获取统计数据失败:', error)
    ElMessage.error('获取统计数据失败')
  }
}

const initUserChart = () => {
  if (!userChartRef.value) return
  
  if (userChart) {
    userChart.dispose()
  }
  
  userChart = echarts.init(userChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left',
      data: ['管理员', '教师', '学生']
    },
    series: [
      {
        name: '用户角色',
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false,
          position: 'center'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 20,
            fontWeight: 'bold'
          }
        },
        labelLine: {
          show: false
        },
        data: [
          {
            value: stats.value.total_users - stats.value.total_teachers - stats.value.total_students,
            name: '管理员',
            itemStyle: { color: '#f56c6c' }
          },
          {
            value: stats.value.total_teachers,
            name: '教师',
            itemStyle: { color: '#67c23a' }
          },
          {
            value: stats.value.total_students,
            name: '学生',
            itemStyle: { color: '#409eff' }
          }
        ]
      }
    ]
  }
  
  userChart.setOption(option)
}

onMounted(() => {
  fetchStats()
  
  // 响应式调整图表大小
  window.addEventListener('resize', () => {
    if (userChart) {
      userChart.resize()
    }
  })
})
</script>

<style scoped>
.system-dashboard {
  padding: 20px;
}

.page-title {
  margin: 0 0 20px 0;
  font-size: 24px;
  color: #303133;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-5px);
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
}

.user-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.teacher-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.student-icon {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.class-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  color: white;
}

.poetry-icon {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: white;
}

.material-icon {
  background: linear-gradient(135deg, #30cfd0 0%, #330867 100%);
  color: white;
}

.quiz-icon {
  background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%);
  color: white;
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

.activity-list {
  padding: 20px 0;
}

.activity-item {
  display: flex;
  align-items: center;
  padding: 15px 0;
  border-bottom: 1px solid #ebeef5;
  font-size: 16px;
  color: #606266;
}

.activity-item:last-child {
  border-bottom: none;
}

.activity-icon {
  margin-right: 15px;
  font-size: 20px;
  color: #409eff;
}
</style>
