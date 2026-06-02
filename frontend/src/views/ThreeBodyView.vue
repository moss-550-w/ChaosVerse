<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import ThreeBody from '@/components/ThreeBody.vue'
import ExperimentManual from '@/components/ExperimentManual.vue'
import { threebodyManual } from '@/assets/manuals/threebody'

const router = useRouter()
const showManual = ref(false)
</script>

<template>
  <div class="threebody-view">
    <div class="topbar">
      <n-button text size="small" @click="router.push('/')">← 返回</n-button>
      <span class="topbar-title">🌌 三体 · 宇宙级混沌</span>
      <n-button text size="small" @click="showManual = true">📖 实验手册</n-button>
    </div>

    <ThreeBody />

    <ExperimentManual v-model:show="showManual" :manual="threebodyManual" />
  </div>
</template>

<style scoped>
.threebody-view {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  background: rgba(13, 17, 23, 0.9);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.topbar-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--accent-glow);
  flex: 1;
}
</style>
