import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    meta: { requiresAuth: true },
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '数据看板', icon: 'DataLine' }
      },
      {
        path: 'employees',
        name: 'Employees',
        component: () => import('@/views/Employees.vue'),
        meta: { title: '员工管理', icon: 'User' }
      },
      {
        path: 'stress-ranking',
        name: 'StressRanking',
        component: () => import('@/views/StressRanking.vue'),
        meta: { title: '压力排行', icon: 'TrendCharts' }
      },
      {
        path: 'care-tasks',
        name: 'CareTasks',
        component: () => import('@/views/CareTasks.vue'),
        meta: { title: '关怀任务', icon: 'Bell' }
      },
      {
        path: 'counseling',
        name: 'Counseling',
        component: () => import('@/views/Counseling.vue'),
        meta: { title: '心理咨询', icon: 'ChatDotRound' }
      },
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('@/views/Reports.vue'),
        meta: { title: '报告中心', icon: 'Document' }
      },
      {
        path: 'data-source',
        name: 'DataSource',
        component: () => import('@/views/DataSource.vue'),
        meta: { title: '数据管理', icon: 'FolderOpened' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  
  if (to.meta.requiresAuth && !userStore.token) {
    next('/login')
  } else if (to.path === '/login' && userStore.token) {
    next('/')
  } else {
    next()
  }
})

export default router
