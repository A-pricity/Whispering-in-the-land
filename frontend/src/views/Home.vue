<template>
  <div class="home-container">
    <div class="home-content">
      <!-- 主标题区域 -->
      <div class="hero-section">
        <h1 class="main-title">{{ title }}</h1>
        <p class="subtitle">古诗文AI教辅备课平台</p>
        <p class="description">
          利用人工智能技术，为教师提供智能化的古诗文教学辅助工具，
          帮助学生更好地理解和欣赏中华传统文化
        </p>
        <div class="action-buttons">
          <el-button type="primary" size="large" @click="$router.push('/login')">
            立即登录
          </el-button>
          <el-button size="large" @click="$router.push('/register')">
            免费注册
          </el-button>
        </div>
      </div>

      <!-- 特色功能区域 -->
      <div class="features-section">
        <h2 class="section-title">平台特色</h2>
        <div class="features-grid">
          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><Reading /></el-icon>
            </div>
            <h3>丰富的诗词库</h3>
            <p>收录海量古诗文作品，涵盖各个朝代和流派，为教学提供丰富素材</p>
          </el-card>

          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><MagicStick /></el-icon>
            </div>
            <h3>AI智能生成</h3>
            <p>一键生成教学材料、练习题和课程设计，大幅提升备课效率</p>
          </el-card>

          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><Document /></el-icon>
            </div>
            <h3>教学大纲管理</h3>
            <p>智能解析和管理教学大纲，支持在线编辑和AI辅助对话</p>
          </el-card>

          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><Edit /></el-icon>
            </div>
            <h3>测验管理系统</h3>
            <p>灵活创建和管理测验，支持多种题型和自动评分功能</p>
          </el-card>

          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><School /></el-icon>
            </div>
            <h3>班级协作</h3>
            <p>创建和管理班级，实现师生互动和学习进度跟踪</p>
          </el-card>

          <el-card class="feature-card" shadow="hover">
            <div class="feature-icon">
              <el-icon :size="48" color="#667eea"><Trophy /></el-icon>
            </div>
            <h3>成就系统</h3>
            <p>激励学生学习，通过成就徽章提升学习积极性和参与度</p>
          </el-card>
        </div>
      </div>

      <!-- 用户角色区域 -->
      <div class="roles-section">
        <h2 class="section-title">适用人群</h2>
        <div class="roles-grid">
          <el-card class="role-card" shadow="hover">
            <div class="role-icon">
              <el-icon :size="64" color="#667eea"><User /></el-icon>
            </div>
            <h3>教师</h3>
            <ul class="role-features">
              <li>创建和管理班级</li>
              <li>AI生成教学资源</li>
              <li>布置和批改作业</li>
              <li>跟踪学生学习进度</li>
            </ul>
            <el-button type="primary" @click="$router.push('/register')">
              教师注册
            </el-button>
          </el-card>

          <el-card class="role-card" shadow="hover">
            <div class="role-icon">
              <el-icon :size="64" color="#764ba2"><UserFilled /></el-icon>
            </div>
            <h3>学生</h3>
            <ul class="role-features">
              <li>加入班级学习</li>
              <li>完成练习和测验</li>
              <li>查看学习成就</li>
              <li>管理错题本</li>
            </ul>
            <el-button type="primary" @click="$router.push('/register')">
              学生注册
            </el-button>
          </el-card>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { 
  Reading, 
  MagicStick, 
  Document, 
  Edit, 
  School, 
  Trophy,
  User,
  UserFilled
} from '@element-plus/icons-vue'

const title = ref(import.meta.env.VITE_APP_TITLE || '诗词里的山河')
</script>

<style scoped>
.home-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
}

.home-content {
  max-width: var(--container-max-width, 1400px);
  margin: 0 auto;
}

/* 主标题区域 */
.hero-section {
  text-align: center;
  padding: 80px 20px;
  color: white;
}

.main-title {
  font-size: 3.5em;
  font-weight: 700;
  margin-bottom: 16px;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);
}

.subtitle {
  font-size: 1.5em;
  margin-bottom: 24px;
  opacity: 0.95;
}

.description {
  font-size: 1.1em;
  max-width: 800px;
  margin: 0 auto 40px;
  line-height: 1.8;
  opacity: 0.9;
}

.action-buttons {
  display: flex;
  gap: 16px;
  justify-content: center;
  flex-wrap: wrap;
}

.action-buttons .el-button {
  min-width: 140px;
  font-size: 16px;
  padding: 12px 32px;
}

/* 特色功能区域 */
.features-section {
  padding: 60px 20px;
}

.section-title {
  text-align: center;
  font-size: 2.5em;
  font-weight: 600;
  margin-bottom: 48px;
  color: white;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 24px;
  margin-bottom: 40px;
}

.feature-card {
  text-align: center;
  padding: 32px 24px;
  border-radius: 12px;
  transition: transform 0.3s ease;
}

.feature-card:hover {
  transform: translateY(-8px);
}

.feature-icon {
  margin-bottom: 20px;
}

.feature-card h3 {
  font-size: 1.4em;
  font-weight: 600;
  margin-bottom: 12px;
  color: #333;
}

.feature-card p {
  font-size: 1em;
  color: #666;
  line-height: 1.6;
}

/* 用户角色区域 */
.roles-section {
  padding: 60px 20px;
}

.roles-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 32px;
  max-width: 900px;
  margin: 0 auto;
}

.role-card {
  text-align: center;
  padding: 40px 32px;
  border-radius: 12px;
  transition: transform 0.3s ease;
}

.role-card:hover {
  transform: translateY(-8px);
}

.role-icon {
  margin-bottom: 24px;
}

.role-card h3 {
  font-size: 1.8em;
  font-weight: 600;
  margin-bottom: 24px;
  color: #333;
}

.role-features {
  list-style: none;
  padding: 0;
  margin: 0 0 32px 0;
  text-align: left;
}

.role-features li {
  padding: 12px 0;
  font-size: 1.05em;
  color: #555;
  border-bottom: 1px solid #f0f0f0;
}

.role-features li:last-child {
  border-bottom: none;
}

.role-features li::before {
  content: "✓ ";
  color: #667eea;
  font-weight: bold;
  margin-right: 8px;
}

.role-card .el-button {
  width: 100%;
  font-size: 16px;
  padding: 12px;
}

/* 响应式设计 */
@media (max-width: 767px) {
  .main-title {
    font-size: 2em;
  }

  .subtitle {
    font-size: 1.2em;
  }

  .description {
    font-size: 1em;
  }

  .section-title {
    font-size: 1.8em;
  }

  .features-grid {
    grid-template-columns: 1fr;
  }

  .roles-grid {
    grid-template-columns: 1fr;
  }

  .hero-section {
    padding: 40px 20px;
  }

  .features-section,
  .roles-section {
    padding: 40px 20px;
  }
}

@media (min-width: 768px) and (max-width: 1023px) {
  .main-title {
    font-size: 2.8em;
  }

  .features-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
