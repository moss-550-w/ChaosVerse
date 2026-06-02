<script setup lang="ts">
import { computed } from 'vue'
import { useExperimentStore } from '@/stores/experimentStore'
import type { SystemType } from '@/api/attractor'

const store = useExperimentStore()

const emit = defineEmits<{
  (e: 'add-particle'): void
  (e: 'clear'): void
  (e: 'toggle-pause'): void
  (e: 'find-periodic'): void
}>()

const systemOptions = [
  { label: '洛伦兹 (Lorenz)', value: 'lorenz' },
  { label: '陈氏 (Chen)', value: 'chen' },
  { label: '若斯叻 (Rössler)', value: 'rossler' },
]

const paramDefs: Record<SystemType, { key: string; label: string; min: number; max: number; step: number }[]> = {
  lorenz: [
    { key: 'sigma', label: 'σ (sigma)', min: 0, max: 50, step: 0.5 },
    { key: 'rho', label: 'ρ (rho)', min: 0, max: 200, step: 1 },
    { key: 'beta', label: 'β (beta)', min: 0, max: 10, step: 0.1 },
  ],
  chen: [
    { key: 'a', label: 'a', min: 0, max: 60, step: 1 },
    { key: 'b', label: 'b', min: 0, max: 10, step: 0.1 },
    { key: 'c', label: 'c', min: 0, max: 60, step: 1 },
  ],
  rossler: [
    { key: 'a', label: 'a', min: 0, max: 2, step: 0.05 },
    { key: 'b', label: 'b', min: 0, max: 2, step: 0.05 },
    { key: 'c', label: 'c', min: 0, max: 20, step: 0.5 },
  ],
}

const currentDefs = computed(() => paramDefs[store.activeSystem])

function onSystemChange(val: SystemType) {
  const defs = paramDefs[val]
  const p: Record<string, number> = {}
  defs.forEach((d) => { p[d.key] = d.max / 2 })
  store.setSystem(val, p, [1, 1, 1])
}

function onParamChange(key: string, val: number) {
  store.setParams({ ...store.params, [key]: val })
}

function getParamVal(key: string): number {
  return store.params[key] ?? 0
}

const particleCount = computed(() => store.particles.length)
</script>

<template>
  <div class="param-panel">
    <h3 class="panel-title">🎛️ 吸引子实验室</h3>

    <!-- 系统选择 -->
    <div class="control-section">
      <h4 class="section-title">系统选择</h4>
      <div class="control-row">
        <n-select
          :value="store.activeSystem"
          :options="systemOptions"
          size="small"
          @update:value="onSystemChange"
        />
      </div>
    </div>

    <!-- 参数滑块 -->
    <div class="control-section">
      <h4 class="section-title">参数调节</h4>
      <div class="control-row" v-for="def in currentDefs" :key="def.key">
        <label class="slider-label">{{ def.label }}</label>
        <n-slider
          :value="getParamVal(def.key)"
          :min="def.min"
          :max="def.max"
          :step="def.step"
          @update:value="(v: number) => onParamChange(def.key, v)"
        />
        <span class="slider-val">{{ getParamVal(def.key).toFixed(def.step < 1 ? 2 : 0) }}</span>
      </div>
    </div>

    <!-- 初始条件微调 -->
    <div class="control-section">
      <h4 class="section-title">初始条件</h4>
      <div class="control-row initial-row">
        <label class="slider-label">初值</label>
        <n-input-number
          :value="store.defaultInitial[0]"
          :step="0.1"
          size="tiny"
          placeholder="x0"
          @update:value="(v: number | null) => { if (v != null) store.defaultInitial[0] = v }"
          style="width: 70px"
        />
        <n-input-number
          :value="store.defaultInitial[1]"
          :step="0.1"
          size="tiny"
          placeholder="y0"
          @update:value="(v: number | null) => { if (v != null) store.defaultInitial[1] = v }"
          style="width: 70px"
        />
        <n-input-number
          :value="store.defaultInitial[2]"
          :step="0.1"
          size="tiny"
          placeholder="z0"
          @update:value="(v: number | null) => { if (v != null) store.defaultInitial[2] = v }"
          style="width: 70px"
        />
      </div>
    </div>

    <!-- 步数 / 步长 -->
    <div class="control-section">
      <h4 class="section-title">计算设置</h4>
      <div class="control-row">
        <label class="slider-label">采样点数</label>
        <n-slider
          :value="store.steps"
          :min="500"
          :max="10000"
          :step="100"
          @update:value="(v: number) => { store.steps = v }"
        />
        <span class="slider-val">{{ store.steps }}</span>
      </div>
      <div class="control-row">
        <label class="slider-label">步长 dt</label>
        <n-slider
          :value="store.dt"
          :min="0.001"
          :max="0.1"
          :step="0.001"
          @update:value="(v: number) => { store.dt = v }"
        />
        <span class="slider-val">{{ store.dt.toFixed(3) }}</span>
      </div>
    </div>

    <!-- 操作按钮 -->
    <div class="control-section">
      <h4 class="section-title">操作</h4>
      <div class="button-row">
        <n-button size="small" type="primary" @click="emit('add-particle')" :disabled="particleCount >= 5">
          发射粒子 ({{ particleCount }})
        </n-button>
        <n-button size="small" @click="emit('toggle-pause')">
          {{ store.paused ? '▶ 继续' : '⏸ 暂停' }}
        </n-button>
        <n-button size="small" type="error" secondary @click="emit('clear')">清除</n-button>
      </div>
    </div>

    <!-- 周期轨道探测 -->
    <div class="control-section">
      <div class="button-row">
        <n-button size="small" type="primary" secondary block @click="emit('find-periodic')">
          🔍 寻找周期轨道
        </n-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.param-panel {
  width: 300px;
  flex-shrink: 0;
  background: var(--bg-panel);
  border-right: 1px solid var(--border);
  padding: 16px 14px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--accent);
  margin-bottom: 8px;
}

.control-section {
  padding: 10px 0;
  border-top: 1px solid var(--border);
}

.control-section:first-of-type {
  border-top: none;
  padding-top: 0;
}

.section-title {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 8px;
}

.control-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding: 4px 0;
}

.initial-row {
  flex-wrap: nowrap;
}

.slider-label {
  flex: 0 0 80px;
  font-size: 12px;
  color: var(--text-secondary);
}

.slider-val {
  flex: 0 0 45px;
  font-size: 11px;
  text-align: right;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
  font-weight: 500;
}

.button-row {
  display: flex;
  gap: 6px;
  margin-top: 4px;
  flex-wrap: wrap;
}
</style>
