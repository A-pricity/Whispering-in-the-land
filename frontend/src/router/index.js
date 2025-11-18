import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import Layout from '@/components/Layout.vue'

const routes = [
  // 公开页面（无需布局）
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/Register.vue'),
    meta: { requiresAuth: false }
  },
  
  // 需要认证的页面（使用布局）
  {
    path: '/',
    component: Layout,
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'api-keys',
        name: 'ApiKeys',
        component: () => import('@/views/ApiKeys.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'classes',
        name: 'Classes',
        component: () => import('@/views/classes/ClassList.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'classes/join',
        name: 'JoinClass',
        component: () => import('@/views/classes/JoinClass.vue'),
        meta: { requiresAuth: true, roles: ['student'] }
      },
      {
        path: 'classes/:id',
        name: 'ClassDetail',
        component: () => import('@/views/classes/ClassDetail.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'classes/:classId/performance',
        name: 'StudentPerformance',
        component: () => import('@/views/classes/StudentPerformance.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'poetry',
        name: 'Poetry',
        component: () => import('@/views/poetry/PoetryList.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'poetry/create',
        name: 'PoetryCreate',
        component: () => import('@/views/poetry/PoetryForm.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'poetry/:id',
        name: 'PoetryDetail',
        component: () => import('@/views/poetry/PoetryDetail.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'poetry/:id/edit',
        name: 'PoetryEdit',
        component: () => import('@/views/poetry/PoetryForm.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'poetry/:id/image-generation',
        name: 'PoetryImageGeneration',
        component: () => import('@/views/poetry/PoetryImageGeneration.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'image-gallery',
        name: 'ImageGallery',
        component: () => import('@/views/poetry/ImageGallery.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'syllabi',
        name: 'Syllabi',
        component: () => import('@/views/syllabus/SyllabusList.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'syllabi/:id',
        name: 'SyllabusDetail',
        component: () => import('@/views/syllabus/SyllabusDetail.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'quizzes',
        name: 'Quizzes',
        component: () => import('@/views/quiz/QuizList.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'quizzes/create',
        name: 'QuizCreate',
        component: () => import('@/views/quiz/QuizCreate.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'quizzes/management',
        name: 'QuizManagement',
        component: () => import('@/views/quiz/QuizManagement.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'quizzes/:id/edit',
        name: 'QuizEditor',
        component: () => import('@/views/quiz/QuizEditor.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'quizzes/:id/taking',
        name: 'QuizTaking',
        component: () => import('@/views/quiz/QuizTaking.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'quiz-results/:id',
        name: 'QuizResult',
        component: () => import('@/views/quiz/QuizResult.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'quiz-history',
        name: 'QuizHistory',
        component: () => import('@/views/quiz/QuizList.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'wrong-questions',
        name: 'WrongQuestions',
        component: () => import('@/views/quiz/WrongQuestions.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'achievements',
        name: 'Achievements',
        component: () => import('@/views/Achievements.vue'),
        meta: { requiresAuth: true }
      },
      {
        path: 'admin',
        name: 'Admin',
        component: () => import('@/views/admin/AdminPanel.vue'),
        meta: { requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'ai',
        name: 'AIGeneration',
        component: () => import('@/views/ai/AIGeneration.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'ai/teaching-materials',
        name: 'TeachingMaterialGenerate',
        component: () => import('@/views/ai/TeachingMaterialGenerate.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'teaching-materials',
        name: 'TeachingMaterialList',
        component: () => import('@/views/ai/TeachingMaterialList.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'exercises',
        name: 'ExerciseList',
        component: () => import('@/views/ai/ExerciseList.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'ai/exercises',
        name: 'ExerciseGenerate',
        component: () => import('@/views/ai/ExerciseGenerate.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'ai/course-designs',
        name: 'CourseDesignGenerate',
        component: () => import('@/views/ai/CourseDesignGenerate.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'course-designs',
        name: 'CourseDesignList',
        component: () => import('@/views/ai/CourseDesignList.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'course-designs/:id',
        name: 'CourseDesignDetail',
        component: () => import('@/views/ai/CourseDesignDetail.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      },
      {
        path: 'course-designs/:id/edit',
        name: 'CourseDesignEdit',
        component: () => import('@/views/ai/CourseDesignDetail.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] },
        props: { editMode: true }
      },
      {
        path: 'ai/tasks',
        name: 'AITaskManager',
        component: () => import('@/views/ai/AITaskManager.vue'),
        meta: { requiresAuth: true, roles: ['teacher', 'admin'] }
      }
    ]
  },
  
  // 404页面
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/NotFound.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  
  // 如果已登录，访问登录/注册页面时重定向到仪表板
  if (authStore.isAuthenticated && (to.name === 'Login' || to.name === 'Register')) {
    next({ name: 'Dashboard' })
    return
  }
  
  // 检查是否需要认证
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
    return
  }
  
  // 检查角色权限
  if (to.meta.roles && authStore.isAuthenticated) {
    const userRole = authStore.user?.role
    if (!to.meta.roles.includes(userRole)) {
      // 如果没有权限，重定向到仪表板并显示提示
      next({ name: 'Dashboard' })
      return
    }
  }
  
  next()
})

// 路由错误处理
router.onError((error) => {
  console.error('路由错误:', error)
})

export default router
