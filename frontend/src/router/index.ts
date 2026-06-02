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
    {
      path: '/bifurcation',
      name: 'bifurcation',
      component: () => import('@/views/BifurcationView.vue'),
    },
    {
      path: '/journey',
      name: 'journey',
      component: () => import('@/views/JourneyView.vue'),
    },
    {
      // 三体彩蛋：不在主导航显示，经右下角星空入口进入
      path: '/threebody',
      name: 'threebody',
      component: () => import('@/views/ThreeBodyView.vue'),
    },
  ],
})

export default router
