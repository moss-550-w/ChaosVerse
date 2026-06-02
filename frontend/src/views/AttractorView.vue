<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useExperimentStore } from '@/stores/experimentStore'
import { useJournalStore } from '@/stores/journalStore'
import { useAttractor } from '@/composables/useAttractor'
import AttractorScene from '@/components/AttractorScene.vue'
import ParamPanel from '@/components/ParamPanel.vue'
import DistanceChart from '@/components/DistanceChart.vue'
import SnapshotBar from '@/components/SnapshotBar.vue'
import ExperimentManual from '@/components/ExperimentManual.vue'
import { attractorManual } from '@/assets/manuals/attractor'

const router = useRouter()
const store = useExperimentStore()
const journal = useJournalStore()
const { loading, error, systems, loadSystems, loadMainTrajectory, injectPerturb, findPeriodicOrbits } = useAttractor()

// ---- 实验手册抽屉 ----
const showManual = ref(false)

// ---- 时间轴 ----
const maxTimeIdx = ref(100)

function onTimeSliderChange(v: number) {
  store.setTimeIndex(v)
}

// 当粒子轨迹更新后更新 max
import { watch } from 'vue'
watch(
  () => store.particles.map((p) => p.trajectory?.times.length ?? 0),
  () => { maxTimeIdx.value = Math.max(1, store.getMaxTimeIndex() - 1) },
  { deep: true }
)

// ---- 粒子操作 ----
const PARTICLE_COLORS: `#${string}`[] = ['#79c0ff', '#f78166', '#3fb950', '#d2a8ff', '#ffa657']

function addNewParticle() {
  if (store.particles.length >= 5) return
  const offset = store.particles.length * 0.001
  const init = [
    store.defaultInitial[0] + offset,
    store.defaultInitial[1],
    store.defaultInitial[2],
  ]
  const color = PARTICLE_COLORS[store.particles.length % PARTICLE_COLORS.length]
  const id = store.addParticle(init, color)

  // 为新粒子获取轨迹（使用相同参数，只改初值）
  import('@/api/attractor').then(({ fetchTrajectory }) => {
    fetchTrajectory({
      type: store.activeSystem,
      params: { ...store.params },
      initial: init,
      steps: store.steps,
      dt: store.dt,
    }).then(({ data }) => {
      store.setTrajectory(id, data)
    })
  })
  journal.record('attractor', 'particle', `发射粒子，初值 [${init.map((v) => v.toFixed(3)).join(', ')}]`)
}

function clearAll() {
  store.clearParticles()
}

function togglePause() {
  store.paused = !store.paused
}

// ---- 轨迹点击（扰动注入） ----
function onTrackClick(stepIndex: number) {
  if (!store.mainParticle?.trajectory) return
  injectPerturb(stepIndex, 1e-6)
}

// ---- 截面交点播种新轨迹（design.md 3.1 截面切割工具） ----
function onSeedParticle(initial: number[]) {
  if (store.particles.length >= 5) {
    window.alert?.('粒子数已达上限（5）')
    return
  }
  const color = PARTICLE_COLORS[store.particles.length % PARTICLE_COLORS.length]
  const id = store.addParticle(initial, color)
  import('@/api/attractor').then(({ fetchTrajectory }) => {
    fetchTrajectory({
      type: store.activeSystem,
      params: { ...store.params },
      initial,
      steps: store.steps,
      dt: store.dt,
    }).then(({ data }) => {
      store.setTrajectory(id, data)
    })
  })
  journal.record('attractor', 'particle', `从截面交点播种轨迹 [${initial.map((v) => v.toFixed(2)).join(', ')}]`)
}

// ---- 初始化 ----
onMounted(async () => {
  await loadSystems()
  await loadMainTrajectory()
})
</script>

<template>
  <div class="attractor-view">
    <!-- 顶部导航条 -->
    <div class="topbar">
      <n-button text size="small" @click="router.push('/')">← 返回首页</n-button>
      <span class="topbar-title">{{ store.activeSystem === 'lorenz' ? '洛伦兹' : store.activeSystem === 'chen' ? '陈氏' : '若斯叻' }}吸引子 · 3D 实验室</span>
      <n-spin v-if="loading" size="small" />
      <span v-else-if="error" class="error-badge">{{ error }}</span>
      <n-button text size="small" type="primary" @click="showManual = true">📖 实验手册</n-button>
    </div>

    <!-- 快照栏 -->
    <SnapshotBar />

    <!-- 主体三栏：参数 / 3D 场景 / (右侧暂无) -->
    <div class="main-row">
      <ParamPanel
        @add-particle="addNewParticle"
        @clear="clearAll"
        @toggle-pause="togglePause"
        @find-periodic="findPeriodicOrbits"
      />

      <AttractorScene @track-click="onTrackClick" @seed-particle="onSeedParticle" />
    </div>

    <!-- 底部：时间轴 + 距离曲线 -->
    <div class="bottom-row">
      <div class="timeline-bar">
        <span class="tl-label">时间轴</span>
        <n-slider
          :value="store.timeIndex"
          :min="0"
          :max="maxTimeIdx"
          :step="1"
          :disabled="maxTimeIdx <= 1"
          style="flex: 1; margin: 0 12px"
          @update:value="onTimeSliderChange"
        />
        <span class="tl-val">{{ store.timeIndex }} / {{ maxTimeIdx }}</span>
      </div>
      <DistanceChart />
    </div>

    <!-- 交互提示栏 -->
    <div class="hint-bar">
      <div class="hint-content">
        <div class="hint-item">
          <span class="hint-icon">🎯</span>
          <span class="hint-text">点击轨迹注入扰动</span>
        </div>
        <div class="hint-item">
          <span class="hint-icon">✂️</span>
          <span class="hint-text">Shift+拖拽切割吸引子</span>
        </div>
        <div class="hint-item">
          <span class="hint-icon">🎲</span>
          <span class="hint-text">点击金色点播种新粒子</span>
        </div>
        <div class="hint-item">
          <span class="hint-icon">📖</span>
          <span class="hint-text">点击顶部「实验手册」查看详细指引</span>
        </div>
      </div>
    </div>

    <!-- 实验手册抽屉 -->
    <ExperimentManual v-model:show="showManual" :manual="attractorManual" />
  </div>
</template>

<style scoped>
.attractor-view {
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

.error-badge {
  color: var(--danger);
  font-size: 12px;
}

.main-row {
  flex: 1;
  display: flex;
  min-height: 0;
}

.bottom-row {
  flex-shrink: 0;
  border-top: 1px solid var(--border);
}

.timeline-bar {
  display: flex;
  align-items: center;
  padding: 6px 16px;
  background: var(--bg-panel);
  border-bottom: 1px solid var(--border);
}

.tl-label {
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.tl-val {
  font-size: 11px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.hint-bar {
  padding: 8px 16px;
  background: linear-gradient(90deg, rgba(88, 166, 255, 0.05), rgba(255, 215, 0, 0.05));
  border-top: 1px solid var(--border);
  flex-shrink: 0;
}

.hint-content {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.hint-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

.hint-icon {
  font-size: 14px;
}
</style>
