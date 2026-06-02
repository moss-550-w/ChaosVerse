import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
    },
    {
      path: '/attractor',
      name: 'attractor',
      component: () => import('@/views/AttractorView.vue'),
    },
    // 预留后续模块路由
    // /fractal /poincare /bifurcation /threebody /journey
  ],
})

export default router
