<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import BifurcationDiagram from '@/components/BifurcationDiagram.vue'
import ExperimentManual from '@/components/ExperimentManual.vue'
import { bifurcationManual } from '@/assets/manuals/bifurcation'

const router = useRouter()
const showManual = ref(false)
</script>

<template>
  <div class="bifurcation-view">
    <div class="topbar">
      <n-button text size="small" @click="router.push('/')">← 返回首页</n-button>
      <span class="topbar-title">分岔图与参数扫描 · 通往混沌之路</span>
      <n-button text size="small" @click="showManual = true">📖 实验手册</n-button>
    </div>

    <BifurcationDiagram />

    <ExperimentManual v-model:show="showManual" :manual="bifurcationManual" />
  </div>
</template>

<style scoped>
.bifurcation-view {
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
  background: var(--bg-panel);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.topbar-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  flex: 1;
}
</style>
