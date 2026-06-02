<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { useMessage } from '@/utils/naiveApi'
import {
  tileUrl,
  fetchIteration,
  fetchBoxCount,
  type FractalType,
  type Region,
  type IterationResponse,
} from '@/api/fractal'
import { withCancel } from '@/api/client'
import { useJournalStore } from '@/stores/journalStore'
import { useAchievementStore } from '@/stores/achievementStore'

const message = useMessage()
const journal = useJournalStore()
const achievements = useAchievementStore()

// ---- 视口与渲染 ----
const CANVAS = 600
const mainCanvas = ref<HTMLCanvasElement | null>(null)
const juliaCanvas = ref<HTMLCanvasElement | null>(null)

/** 当前曼德勃罗视口区域（复平面） */
const region = ref<Region>({ xMin: -2.2, xMax: 0.8, yMin: -1.5, yMax: 1.5 })
const maxIter = ref(200)
const loading = ref(false)

/** 当前主图像（用于点选时换算坐标） */
let mainImg: HTMLImageElement | null = null
let loadToken = 0

/** 把画布像素坐标换算为复平面坐标 */
function pxToComplex(px: number, py: number, reg: Region): [number, number] {
  const re = reg.xMin + (px / CANVAS) * (reg.xMax - reg.xMin)
  // 画布 y 向下，复平面虚部向上
  const im = reg.yMax - (py / CANVAS) * (reg.yMax - reg.yMin)
  return [re, im]
}

/** 加载主视口瓦片（withCancel 取消旧请求 + token 防过期回灌） */
function renderMain() {
  const token = ++loadToken
  loading.value = true
  const url = tileUrl('mandelbrot', region.value, maxIter.value)
  const img = new Image()
  img.onload = () => {
    if (token !== loadToken) return // 已有更新的请求，丢弃
    mainImg = img
    const ctx = mainCanvas.value?.getContext('2d')
    if (ctx) {
      ctx.imageSmoothingEnabled = false
      ctx.clearRect(0, 0, CANVAS, CANVAS)
      ctx.drawImage(img, 0, 0, CANVAS, CANVAS)
      drawCMarker(ctx)
      drawSelection(ctx)
    }
    loading.value = false
  }
  img.onerror = () => {
    if (token === loadToken) loading.value = false
  }
  img.src = url
}

// ---- 朱利亚联动 ----
/** 当前 c 值（朱利亚参数），初始为经典连通值 */
const cReal = ref(-0.4)
const cImag = ref(0.6)
let juliaToken = 0

function renderJulia() {
  const token = ++juliaToken
  // 朱利亚固定视口
  const jreg: Region = { xMin: -1.8, xMax: 1.8, yMin: -1.8, yMax: 1.8 }
  const url = tileUrl('julia', jreg, maxIter.value, cReal.value, cImag.value)
  const img = new Image()
  img.onload = () => {
    if (token !== juliaToken) return
    const ctx = juliaCanvas.value?.getContext('2d')
    if (ctx) {
      ctx.imageSmoothingEnabled = false
      ctx.drawImage(img, 0, 0, CANVAS / 2, CANVAS / 2)
    }
  }
  img.src = url
}

/** 在主图上绘制可拖拽的 c 标记 */
function complexToPx(re: number, im: number, reg: Region): [number, number] {
  const px = ((re - reg.xMin) / (reg.xMax - reg.xMin)) * CANVAS
  const py = ((reg.yMax - im) / (reg.yMax - reg.yMin)) * CANVAS
  return [px, py]
}

function drawCMarker(ctx: CanvasRenderingContext2D) {
  const [px, py] = complexToPx(cReal.value, cImag.value, region.value)
  ctx.strokeStyle = '#ffd700'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.arc(px, py, 7, 0, Math.PI * 2)
  ctx.stroke()
  ctx.beginPath()
  ctx.moveTo(px - 11, py); ctx.lineTo(px + 11, py)
  ctx.moveTo(px, py - 11); ctx.lineTo(px, py + 11)
  ctx.stroke()
}

// ---- 交互模式 ----
type Mode = 'iterate' | 'cmark' | 'box'
const mode = ref<Mode>('cmark')

// ---- 点选迭代回放 ----
const iteration = ref<IterationResponse | null>(null)
const iterPoint = ref<[number, number] | null>(null)
let iterCancel: (() => void) | null = null

async function doIteration(re: number, im: number) {
  iterCancel?.()
  const { signal, cancel } = withCancel()
  iterCancel = cancel
  try {
    const { data } = await fetchIteration(
      { type: 'mandelbrot', c_real: re, c_imag: im, max_iter: maxIter.value },
      signal,
    )
    iteration.value = data
    iterPoint.value = [re, im]
    drawMainOverlay()
  } catch (e) {
    if (e instanceof Error && e.name === 'CanceledError') return
    console.error('迭代序列获取失败', e)
  }
}

/** 重绘主图 + 叠加层（迭代路径 / c 标记 / 框选） */
function drawMainOverlay() {
  const ctx = mainCanvas.value?.getContext('2d')
  if (!ctx || !mainImg) return
  ctx.clearRect(0, 0, CANVAS, CANVAS)
  ctx.drawImage(mainImg, 0, 0, CANVAS, CANVAS)

  // 迭代路径动画（复平面路径）
  if (iteration.value && mode.value === 'iterate') {
    const seq = iteration.value.z
    ctx.strokeStyle = '#58a6ff'
    ctx.lineWidth = 1
    ctx.beginPath()
    for (let i = 0; i < seq.length; i++) {
      const [px, py] = complexToPx(seq[i][0], seq[i][1], region.value)
      if (i === 0) ctx.moveTo(px, py)
      else ctx.lineTo(px, py)
    }
    ctx.stroke()
    // 起点高亮
    const [sx, sy] = complexToPx(seq[0][0], seq[0][1], region.value)
    ctx.fillStyle = '#3fb950'
    ctx.beginPath(); ctx.arc(sx, sy, 4, 0, Math.PI * 2); ctx.fill()
  }

  if (mode.value === 'cmark') drawCMarker(ctx)
  drawSelection(ctx)
}

// ---- 缩放 / 平移 ----
function onWheel(e: WheelEvent) {
  e.preventDefault()
  if (!mainCanvas.value) return
  const rect = mainCanvas.value.getBoundingClientRect()
  const px = ((e.clientX - rect.left) / rect.width) * CANVAS
  const py = ((e.clientY - rect.top) / rect.height) * CANVAS
  const [cx, cy] = pxToComplex(px, py, region.value)
  const factor = e.deltaY < 0 ? 0.8 : 1.25 // 上滚放大
  const r = region.value
  region.value = {
    xMin: cx + (r.xMin - cx) * factor,
    xMax: cx + (r.xMax - cx) * factor,
    yMin: cy + (r.yMin - cy) * factor,
    yMax: cy + (r.yMax - cy) * factor,
  }
  renderMain()
}

// ---- 框选盒计数 ----
const selecting = ref(false)
let selStart: [number, number] | null = null
let selEnd: [number, number] | null = null
const dimension = ref<number | null>(null)

function drawSelection(ctx: CanvasRenderingContext2D) {
  if (mode.value !== 'box' || !selStart || !selEnd) return
  const [x0, y0] = selStart
  const [x1, y1] = selEnd
  ctx.strokeStyle = '#f85149'
  ctx.lineWidth = 1.5
  ctx.setLineDash([5, 3])
  ctx.strokeRect(Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0))
  ctx.setLineDash([])
}

// ---- 鼠标事件分发 ----
let draggingC = false

function canvasPx(e: MouseEvent): [number, number] {
  const rect = mainCanvas.value!.getBoundingClientRect()
  return [
    ((e.clientX - rect.left) / rect.width) * CANVAS,
    ((e.clientY - rect.top) / rect.height) * CANVAS,
  ]
}

function onMouseDown(e: MouseEvent) {
  if (!mainCanvas.value) return
  const [px, py] = canvasPx(e)
  if (mode.value === 'cmark') {
    draggingC = true
    updateCFromPx(px, py)
  } else if (mode.value === 'box') {
    selecting.value = true
    selStart = [px, py]
    selEnd = [px, py]
  } else if (mode.value === 'iterate') {
    const [re, im] = pxToComplex(px, py, region.value)
    doIteration(re, im)
  }
}

function onMouseMove(e: MouseEvent) {
  if (!mainCanvas.value) return
  const [px, py] = canvasPx(e)
  if (draggingC) {
    updateCFromPx(px, py)
  } else if (selecting.value) {
    selEnd = [px, py]
    drawMainOverlay()
  }
}

function onMouseUp() {
  if (draggingC) {
    draggingC = false
    journal.record('fractal', 'note', `朱利亚 c=(${cReal.value.toFixed(3)}, ${cImag.value.toFixed(3)})`)
  }
  if (selecting.value) {
    selecting.value = false
    runBoxCount()
  }
}

function updateCFromPx(px: number, py: number) {
  const [re, im] = pxToComplex(px, py, region.value)
  cReal.value = re
  cImag.value = im
  drawMainOverlay()
  renderJulia()
}

async function runBoxCount() {
  if (!selStart || !selEnd) return
  const [re0, im0] = pxToComplex(selStart[0], selStart[1], region.value)
  const [re1, im1] = pxToComplex(selEnd[0], selEnd[1], region.value)
  if (Math.abs(re1 - re0) < 1e-4 || Math.abs(im1 - im0) < 1e-4) return
  try {
    const { data } = await fetchBoxCount({
      type: 'mandelbrot',
      x_min: Math.min(re0, re1), x_max: Math.max(re0, re1),
      y_min: Math.min(im0, im1), y_max: Math.max(im0, im1),
      max_iter: maxIter.value,
      resolution: 512,
    })
    dimension.value = data.dimension
    journal.record('fractal', 'note', `框选盒计数维数 D≈${data.dimension.toFixed(3)}`)
    message.success(`盒计数维数 D ≈ ${data.dimension.toFixed(3)}`)
    achievements.unlock('infinite')
  } catch (e) {
    console.error('盒计数失败', e)
  }
}

function resetView() {
  region.value = { xMin: -2.2, xMax: 0.8, yMin: -1.5, yMax: 1.5 }
  renderMain()
}

// 切换模式时重绘叠加层
watch(mode, () => drawMainOverlay())

onMounted(() => {
  renderMain()
  renderJulia()
  mainCanvas.value?.addEventListener('wheel', onWheel, { passive: false })
})
onUnmounted(() => {
  mainCanvas.value?.removeEventListener('wheel', onWheel)
  iterCancel?.()
})
</script>

<template>
  <div class="mandelbrot-explorer">
    <div class="toolbar">
      <n-radio-group v-model:value="mode" size="small">
        <n-radio-button value="cmark">🟡 朱利亚 c</n-radio-button>
        <n-radio-button value="iterate">🔁 点选迭代</n-radio-button>
        <n-radio-button value="box">▦ 盒计数框选</n-radio-button>
      </n-radio-group>
      <span class="iter-label">迭代上限</span>
      <n-slider
        :value="maxIter"
        :min="50"
        :max="1000"
        :step="50"
        style="width: 140px"
        @update:value="(v: number) => { maxIter = v; renderMain(); renderJulia() }"
      />
      <span class="iter-val">{{ maxIter }}</span>
      <n-button size="small" @click="resetView">复位视图</n-button>
      <n-spin v-if="loading" size="small" />
    </div>

    <div class="canvas-row">
      <!-- 主曼德勃罗视图 -->
      <div class="main-wrap">
        <canvas
          ref="mainCanvas"
          :width="CANVAS"
          :height="CANVAS"
          class="fractal-canvas"
          @mousedown="onMouseDown"
          @mousemove="onMouseMove"
          @mouseup="onMouseUp"
          @mouseleave="onMouseUp"
        />
        <div class="canvas-hint">滚轮缩放 · 当前模式：{{ mode === 'cmark' ? '拖动黄点改变朱利亚 c' : mode === 'iterate' ? '点击查看该点迭代轨道' : '拖框计算盒计数维数' }}</div>
      </div>

      <!-- 右侧：朱利亚联动 + 迭代信息 -->
      <div class="side-panel">
        <div class="panel-block">
          <div class="block-title">朱利亚集 J(c)</div>
          <canvas
            ref="juliaCanvas"
            :width="CANVAS / 2"
            :height="CANVAS / 2"
            class="julia-canvas"
          />
          <div class="cval">c = {{ cReal.toFixed(3) }} {{ cImag >= 0 ? '+' : '−' }} {{ Math.abs(cImag).toFixed(3) }}i</div>
        </div>

        <div class="panel-block" v-if="iteration && mode === 'iterate'">
          <div class="block-title">迭代序列 z → z² + c</div>
          <div class="iter-info">
            <p>选点 c = {{ iterPoint?.[0].toFixed(4) }}, {{ iterPoint?.[1].toFixed(4) }}</p>
            <p v-if="iteration.escaped" class="escaped">
              逃逸 · 第 {{ iteration.escape_step }} 步
            </p>
            <p v-else class="bounded">
              有界（集内）{{ iteration.period ? ` · 周期 ${iteration.period}` : '' }}
            </p>
            <p class="seq-len">序列长度 {{ iteration.z.length }}</p>
          </div>
        </div>

        <div class="panel-block" v-if="dimension !== null">
          <div class="block-title">盒计数维数</div>
          <div class="dim-value">D ≈ {{ dimension.toFixed(3) }}</div>
          <div class="dim-ref">参照：海岸线 ~1.2 · 曼德边界 ~2</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mandelbrot-explorer {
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

.iter-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.iter-val {
  font-size: 11px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.canvas-row {
  flex: 1;
  display: flex;
  gap: 16px;
  padding: 16px;
  overflow: auto;
  min-height: 0;
}

.main-wrap {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.fractal-canvas {
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: crosshair;
  background: #000;
  width: 600px;
  height: 600px;
}

.canvas-hint {
  font-size: 11px;
  color: var(--text-muted);
}

.side-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 320px;
}

.panel-block {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
}

.block-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.julia-canvas {
  border: 1px solid var(--border);
  border-radius: 4px;
  background: #000;
  width: 300px;
  height: 300px;
}

.cval {
  margin-top: 6px;
  font-size: 12px;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
}

.iter-info p {
  margin: 4px 0;
  font-size: 12px;
  color: var(--text-secondary);
}

.iter-info .escaped { color: var(--danger); }
.iter-info .bounded { color: var(--success); }
.seq-len { color: var(--text-muted) !important; }

.dim-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--accent-glow);
  font-variant-numeric: tabular-nums;
}

.dim-ref {
  margin-top: 4px;
  font-size: 11px;
  color: var(--text-muted);
}
</style>
