<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()
const showThreeBodyHint = ref(false)
const hoverTimer = ref<number | null>(null)

function onMouseEnter() {
  hoverTimer.value = window.setTimeout(() => {
    showThreeBodyHint.value = true
  }, 3000)
}

function onMouseLeave() {
  if (hoverTimer.value) {
    clearTimeout(hoverTimer.value)
    hoverTimer.value = null
  }
  showThreeBodyHint.value = false
}

function goToThreeBody() {
  router.push('/threebody')
  showThreeBodyHint.value = false
}
</script>

<template>
  <div class="global-nav">
    <div class="nav-brand" @click="router.push('/')">
      <span class="brand-icon">🌌</span>
      <span class="brand-text">混沌视界</span>
    </div>

    <div class="nav-links">
      <router-link to="/" :class="{ active: route.path === '/' }">
        首页
      </router-link>
      <router-link to="/attractor" :class="{ active: route.path === '/attractor' }">
        3D 吸引子
      </router-link>
      <router-link to="/fractal" :class="{ active: route.path === '/fractal' }">
        分形探索
      </router-link>
      <router-link to="/poincare" :class="{ active: route.path === '/poincare' }">
        庞加莱映射
      </router-link>
      <router-link to="/bifurcation" :class="{ active: route.path === '/bifurcation' }">
        分岔图
      </router-link>
      <router-link to="/journey" :class="{ active: route.path === '/journey' }">
        混沌之旅
      </router-link>
    </div>

    <div
      class="threebody-trigger"
      @mouseenter="onMouseEnter"
      @mouseleave="onMouseLeave"
      @click="goToThreeBody"
    >
      <div class="stars-container">
        <span class="star" v-for="i in 3" :key="i" :style="{ animationDelay: `${i * 0.3}s` }" />
      </div>
      <n-tooltip v-if="showThreeBodyHint">
        <template #trigger>
          <div />
        </template>
        发现了什么？点击进入三体彩蛋
      </n-tooltip>
    </div>
  </div>
</template>

<style scoped>
.global-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 20px;
  background: linear-gradient(to bottom, var(--bg-panel), transparent);
  border-bottom: 1px solid var(--border);
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.brand-icon {
  font-size: 20px;
}

.brand-text {
  font-weight: 700;
  font-size: 16px;
  color: var(--text-primary);
}

.nav-links {
  display: flex;
  gap: 24px;
}

.nav-links a,
.nav-link {
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 13px;
  transition: color 0.2s;
  position: relative;
}

.nav-links a:hover,
.nav-links a.active {
  color: var(--accent);
}

.nav-links a.active::after {
  content: '';
  position: absolute;
  bottom: -4px;
  left: 0;
  right: 0;
  height: 2px;
  background: var(--accent);
}

.nav-link.disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.threebody-trigger {
  position: relative;
  width: 32px;
  height: 32px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stars-container {
  position: relative;
  width: 20px;
  height: 20px;
}

.star {
  position: absolute;
  width: 6px;
  height: 6px;
  background: #ffd700;
  border-radius: 50%;
  box-shadow: 0 0 8px 2px rgba(255, 215, 0, 0.6);
  animation: twinkle 1.5s ease-in-out infinite;
}

.star:nth-child(1) {
  top: 0;
  left: 50%;
  transform: translateX(-50%);
}

.star:nth-child(2) {
  bottom: 2px;
  left: 0;
}

.star:nth-child(3) {
  bottom: 2px;
  right: 0;
}

@keyframes twinkle {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.3; transform: scale(0.7); }
}
</style>
