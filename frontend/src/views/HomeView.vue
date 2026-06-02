<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="home">
    <div class="hero">
      <h1 class="title">混沌视界 <span class="subtitle">ChaosVerse</span></h1>
      <p class="tagline">亲手做混沌实验 · 从"看见"混沌到"理解"混沌</p>
    </div>

    <div class="modules">
      <n-card
        title="🦋 3D 吸引子实验室"
        size="small"
        hoverable
        @click="router.push('/attractor')"
      >
        <p>洛伦兹 / 陈氏 / 若斯叻吸引子三维探索。注入扰动、观测蝴蝶效应、时间轴与距离曲线。</p>
      </n-card>

      <n-card
        title="🔬 分形无限探索"
        size="small"
        hoverable
        @click="router.push('/fractal')"
      >
        <p>曼德勃罗集缩放、朱利亚集联动拖拽、点选迭代回放、分形维度计算。</p>
      </n-card>

      <n-card
        title="📐 庞加莱映射实验室"
        size="small"
        hoverable
        @click="router.push('/poincare')"
      >
        <p>轨迹-截面双视口联动、截面点击播种、混沌海与稳定岛、周期不动点识别。</p>
      </n-card>

      <n-card
        title="📊 分岔图与参数扫描"
        size="small"
        hoverable
        @click="router.push('/bifurcation')"
      >
        <p>倍周期分岔动画、自定义映射沙箱、Lyapunov 双参数热力图、点击联动。</p>
      </n-card>
    </div>
  </div>
</template>

<style scoped>
.home {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  overflow-y: auto;
}

.hero {
  text-align: center;
  margin-bottom: 48px;
}

.title {
  font-size: 36px;
  font-weight: 700;
  color: var(--accent);
}

.subtitle {
  font-size: 20px;
  color: var(--text-secondary);
  margin-left: 12px;
}

.tagline {
  color: var(--text-muted);
  margin-top: 8px;
  font-size: 15px;
}

.modules {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  max-width: 700px;
  width: 100%;
}

.modules .n-card {
  cursor: pointer;
}

.modules .disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

@media (max-width: 640px) {
  .modules {
    grid-template-columns: 1fr;
  }
}
</style>
