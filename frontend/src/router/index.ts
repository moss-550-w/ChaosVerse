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
    {
      path: '/fractal',
      name: 'fractal',
      component: () => import('@/views/FractalView.vue'),
    },
    {
      path: '/poincare',
      name: 'poincare',
      component: () => import('@/views/PoincareView.vue'),
    },
    // 预留后续模块路由
    // /bifurcation /threebody /journey
  ],
})

export default router
