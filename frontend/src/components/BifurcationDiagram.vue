<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useMessage } from '@/utils/naiveApi'
import {
  fetchScan,
  fetchCustomScan,
  fetchHeatmap,
  type PresetMap,
  type ScanResponse,
  type HeatmapResponse,
} from '@/api/bifurcation'
import { withCancel } from '@/api/client'
import { useJournalStore } from '@/stores/journalStore'
import { useAchievementStore } from '@/stores/achievementStore'

const message = useMessage()
const journal = useJournalStore()
const achievements = useAchievementStore()

const W = 760
const H = 440
const PAD = { top: 16, right: 16, bottom: 36, left: 48 }

const canvas = ref<HTMLCanvasElement | null>(null)

// ---- 状态 ----
type ViewMode = 'bifurcation' | 'heatmap'
const viewMode = ref<ViewMode>('bifurcation')
const mapName = ref<PresetMap>('logistic')
const rMin = ref(2.5)
const rMax = ref(4.0)
const loading = ref(false)
const useCustom = ref(false)
const expression = ref('r * x * (1 - x)')

const scanData = ref<ScanResponse | null>(null)
const heatmap = ref<HeatmapResponse | null>(null)

const MAP_OPTIONS: { label: string; value: PresetMap; rMin: number; rMax: number }[] = [
  { label: 'Logistic  rx(1-x)', value: 'logistic', rMin: 2.5, rMax: 4.0 },
  { label: 'Sine  r·sin(πx)', value: 'sine', rMin: 0.5, rMax: 1.0 },
  { label: 'Cubic  rx(1-x²)', value: 'cubic', rMin: 1.5, rMax: 3.0 },
]

let scanCancel: (() => void) | null = null

async function runScan(preview = false) {
  scanCancel?.()
  const { signal, cancel } = withCancel()
  scanCancel = cancel
  loading.value = true
  try {
    const steps = preview ? 250 : 900
    const samples = preview ? 40 : 120
    let data: ScanResponse
    if (useCustom.value) {
      data = (await fetchCustomScan(
        { expression: expression.value, r_min: rMin.value, r_max: rMax.value, steps, samples },
        signal,
      )).data
    } else {
      data = (await fetchScan(
        { map: mapName.value, r_min: rMin.value, r_max: rMax.value, steps, samples },
        signal,
      )).data
    }
    scanData.value = data
    drawBifurcation()
    if (!preview) achievements.unlock('order2chaos')
  } catch (e: unknown) {
    if (e instanceof Error && e.name === 'CanceledError') return
    const msg = e instanceof Error ? e.message : '未知错误'
    if (msg.includes('422')) message.error('表达式不被允许或参数无效')
    else console.error('扫描失败', e)
  } finally {
    loading.value = false
  }
}

async function runHeatmap() {
  loading.value = true
  try {
    const { data } = await fetchHeatmap({ map: mapName.value, res1: 160, res2: 100 })
    heatmap.value = data
    drawHeatmap()
    journal.record('bifurcation', 'note', `${mapName.value} Lyapunov 热力图`)
  } catch (e) {
    console.error('热力图失败', e)
  } finally {
    loading.value = false
  }
}

// ---- 绘制：分岔图 ----
function drawBifurcation() {
  const ctx = canvas.value?.getContext('2d')
  if (!ctx || !scanData.value) return
  ctx.clearRect(0, 0, W, H)
  ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, W, H)

  const data = scanData.value.data
  if (data.length === 0) return

  // x 值范围
  let xMin = Infinity, xMax = -Infinity
  for (const [, x] of data) { if (x < xMin) xMin = x; if (x > xMax) xMax = x }
  const xPad = (xMax - xMin) * 0.05 || 1
  xMin -= xPad; xMax += xPad

  const plotW = W - PAD.left - PAD.right
  const plotH = H - PAD.top - PAD.bottom

  // 散点
  ctx.fillStyle = 'rgba(121,192,255,0.55)'
  for (const [r, x] of data) {
    const px = PAD.left + ((r - rMin.value) / (rMax.value - rMin.value)) * plotW
    const py = PAD.top + (1 - (x - xMin) / (xMax - xMin)) * plotH
    ctx.fillRect(px, py, 1, 1)
  }

  // Lyapunov 曲线（叠加，右轴示意）
  const lyap = scanData.value.lyapunov
  if (lyap.length > 0) {
    let lMin = Infinity, lMax = -Infinity
    for (const [, l] of lyap) { if (l < lMin) lMin = l; if (l > lMax) lMax = l }
    const lRange = (lMax - lMin) || 1
    ctx.strokeStyle = '#f78166'; ctx.lineWidth = 1; ctx.beginPath()
    lyap.forEach(([r, l], i) => {
      const px = PAD.left + ((r - rMin.value) / (rMax.value - rMin.value)) * plotW
      const py = PAD.top + (1 - (l - lMin) / lRange) * plotH
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
    })
    ctx.stroke()
    // λ=0 线
    const y0 = PAD.top + (1 - (0 - lMin) / lRange) * plotH
    ctx.strokeStyle = 'rgba(248,81,73,0.4)'; ctx.setLineDash([4, 4])
    ctx.beginPath(); ctx.moveTo(PAD.left, y0); ctx.lineTo(W - PAD.right, y0); ctx.stroke()
    ctx.setLineDash([])
  }

  drawAxes(ctx, 'r', 'x', rMin.value, rMax.value, xMin, xMax)
  drawPlayCursor(ctx)
}

// ---- 绘制：热力图 ----
function drawHeatmap() {
  const ctx = canvas.value?.getContext('2d')
  if (!ctx || !heatmap.value) return
  ctx.clearRect(0, 0, W, H)
  ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, W, H)

  const { grid, res1, res2, p1_range, p2_range } = heatmap.value
  let lMin = Infinity, lMax = -Infinity
  for (const row of grid) for (const v of row) { if (v < lMin) lMin = v; if (v > lMax) lMax = v }
  const range = (lMax - lMin) || 1

  const plotW = W - PAD.left - PAD.right
  const plotH = H - PAD.top - PAD.bottom
  const cw = plotW / res1
  const ch = plotH / res2

  for (let j = 0; j < res2; j++) {
    for (let i = 0; i < res1; i++) {
      const t = (grid[j][i] - lMin) / range
      // 蓝(有序 λ<0) → 红(强混沌 λ>0)
      ctx.fillStyle = lyapColor(grid[j][i])
      void t
      ctx.fillRect(PAD.left + i * cw, PAD.top + (res2 - 1 - j) * ch, cw + 1, ch + 1)
    }
  }
  drawAxes(ctx, 'r', 'x₀', p1_range[0], p1_range[1], p2_range[0], p2_range[1])
}

/** λ<0 蓝、λ≈0 白、λ>0 红 */
function lyapColor(l: number): string {
  if (l < 0) {
    const t = Math.min(1, -l / 1.5)
    return `rgb(${Math.round(80 * (1 - t))}, ${Math.round(120 * (1 - t) + 40)}, 255)`
  }
  const t = Math.min(1, l / 1.0)
  return `rgb(255, ${Math.round(200 * (1 - t))}, ${Math.round(60 * (1 - t))})`
}

function drawAxes(
  ctx: CanvasRenderingContext2D,
  xl: string, yl: string,
  xa: number, xb: number, ya: number, yb: number,
) {
  ctx.strokeStyle = '#8b949e'; ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(PAD.left, PAD.top); ctx.lineTo(PAD.left, H - PAD.bottom)
  ctx.lineTo(W - PAD.right, H - PAD.bottom); ctx.stroke()
  ctx.fillStyle = '#6e7681'; ctx.font = '11px sans-serif'; ctx.textAlign = 'center'
  ctx.fillText(`${xl} ∈ [${xa.toFixed(2)}, ${xb.toFixed(2)}]`, W / 2, H - 8)
  ctx.save(); ctx.translate(12, H / 2); ctx.rotate(-Math.PI / 2)
  ctx.fillText(`${yl} ∈ [${ya.toFixed(2)}, ${yb.toFixed(2)}]`, 0, 0); ctx.restore()
}

// ---- 播放动画（r 缓慢扫过，分岔/混沌提示）----
const playing = ref(false)
const playR = ref(0)
let rafId = 0
let lastNote = ''

function drawPlayCursor(ctx: CanvasRenderingContext2D) {
  if (!playing.value) return
  const plotW = W - PAD.left - PAD.right
  const px = PAD.left + ((playR.value - rMin.value) / (rMax.value - rMin.value)) * plotW
  ctx.strokeStyle = '#3fb950'; ctx.lineWidth = 1.5
  ctx.beginPath(); ctx.moveTo(px, PAD.top); ctx.lineTo(px, H - PAD.bottom); ctx.stroke()
}

function togglePlay() {
  if (playing.value) { stopPlay(); return }
  if (viewMode.value !== 'bifurcation' || !scanData.value) return
  playing.value = true
  playR.value = rMin.value
  lastNote = ''
  step()
}

function step() {
  if (!playing.value) return
  playR.value += (rMax.value - rMin.value) / 600
  // 据 Lyapunov 判定相态切换
  const lyap = scanData.value?.lyapunov ?? []
  const near = lyap.find(([r]) => Math.abs(r - playR.value) < (rMax.value - rMin.value) / 600)
  if (near) {
    const phase = near[1] > 0.01 ? 'chaos' : 'order'
    if (phase !== lastNote) {
      lastNote = phase
      message.info(phase === 'chaos' ? `r≈${playR.value.toFixed(3)} 进入混沌带` : `r≈${playR.value.toFixed(3)} 周期态`)
    }
  }
  drawBifurcation()
  if (playR.value >= rMax.value) { stopPlay(); return }
  rafId = requestAnimationFrame(step)
}

function stopPlay() {
  playing.value = false
  cancelAnimationFrame(rafId)
  drawBifurcation()
}

// ---- 模式切换 ----
function switchMode(m: string | number) {
  viewMode.value = m as ViewMode
  stopPlay()
  if (m === 'heatmap') runHeatmap()
  else runScan()
}

function onMapChange(v: string | number) {
  const val = v as PresetMap
  const opt = MAP_OPTIONS.find((o) => o.value === val)
  mapName.value = val
  if (opt) { rMin.value = opt.rMin; rMax.value = opt.rMax }
  useCustom.value = false
  refresh()
}

function refresh() {
  if (viewMode.value === 'heatmap') runHeatmap()
  else runScan()
}

// 热力图点击 → 加载对应参数分岔图（跨视图联动）
function onCanvasClick(e: MouseEvent) {
  if (viewMode.value !== 'heatmap' || !heatmap.value || !canvas.value) return
  const rect = canvas.value.getBoundingClientRect()
  const x = ((e.clientX - rect.left) / rect.width) * W
  const plotW = W - PAD.left - PAD.right
  const frac = (x - PAD.left) / plotW
  if (frac < 0 || frac > 1) return
  const [r0, r1] = heatmap.value.p1_range
  const r = r0 + frac * (r1 - r0)
  // 以点击 r 为中心，加载局部分岔图
  rMin.value = Math.max(r0, r - 0.3)
  rMax.value = Math.min(r1, r + 0.3)
  switchMode('bifurcation')
  message.success(`加载 r≈${r.toFixed(3)} 附近的分岔图`)
}

onMounted(() => {
  runScan()
  canvas.value?.addEventListener('click', onCanvasClick)
})
onUnmounted(() => {
  canvas.value?.removeEventListener('click', onCanvasClick)
  scanCancel?.()
  cancelAnimationFrame(rafId)
})

defineExpose({ runScan, refresh })
</script>

<template>
  <div class="bifurcation">
    <div class="toolbar">
      <n-radio-group :value="viewMode" size="small" @update:value="switchMode">
        <n-radio-button value="bifurcation">分岔图</n-radio-button>
        <n-radio-button value="heatmap">Lyapunov 热力图</n-radio-button>
      </n-radio-group>

      <n-select
        v-if="!useCustom"
        :value="mapName"
        :options="MAP_OPTIONS"
        size="small"
        style="width: 180px"
        @update:value="onMapChange"
      />

      <template v-if="viewMode === 'bifurcation'">
        <n-checkbox :checked="useCustom" @update:checked="(v: boolean) => { useCustom = v; if (!v) onMapChange(mapName) }">
          自定义映射
        </n-checkbox>
        <template v-if="useCustom">
          <n-input
            :value="expression"
            size="small"
            placeholder="r * x * (1 - x)"
            style="width: 200px"
            @update:value="(v: string) => expression = v"
          />
          <n-button size="small" type="primary" @click="runScan()">运行</n-button>
        </template>
        <n-button size="small" :type="playing ? 'warning' : 'default'" @click="togglePlay">
          {{ playing ? '⏸ 停止' : '▶ 播放扫描' }}
        </n-button>
      </template>

      <n-spin v-if="loading" size="small" />
    </div>

    <div class="canvas-wrap">
      <canvas ref="canvas" :width="W" :height="H" class="bif-canvas" />
      <div class="hint">
        <template v-if="viewMode === 'bifurcation'">
          蓝点：吸引子值 · 橙线：最大 Lyapunov 指数（虚线 λ=0，跨入正区即混沌）· 拖动滑块改变 r 范围
        </template>
        <template v-else>
          蓝=有序(λ&lt;0) → 红=混沌(λ&gt;0) · 点击任意列加载该 r 附近的分岔图
        </template>
      </div>

      <div v-if="viewMode === 'bifurcation'" class="range-row">
        <span class="r-label">r 范围</span>
        <n-slider
          :value="[rMin, rMax]"
          range
          :min="0"
          :max="4"
          :step="0.05"
          style="flex: 1; margin: 0 12px"
          @update:value="(v: [number, number]) => { rMin = v[0]; rMax = v[1]; runScan(true) }"
          @dragend="() => runScan(false)"
        />
        <span class="r-val">[{{ rMin.toFixed(2) }}, {{ rMax.toFixed(2) }}]</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bifurcation {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  background: var(--bg-panel);
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}

.canvas-wrap {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px;
  gap: 10px;
  overflow: auto;
}

.bif-canvas {
  border: 1px solid var(--border);
  border-radius: 6px;
  background: #0d1117;
  max-width: 100%;
  cursor: crosshair;
}

.hint {
  font-size: 11px;
  color: var(--text-muted);
  text-align: center;
}

.range-row {
  display: flex;
  align-items: center;
  width: 760px;
  max-width: 100%;
}

.r-label {
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.r-val {
  font-size: 11px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
</style>
