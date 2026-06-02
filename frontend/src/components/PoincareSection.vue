<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useMessage } from '@/utils/naiveApi'
import {
  Group,
  Vector3,
  CatmullRomCurve3,
  TubeGeometry,
  MeshBasicMaterial,
  Mesh,
  SphereGeometry,
  PlaneGeometry,
  DoubleSide,
  BufferGeometry,
  Float32BufferAttribute,
  Line,
  LineBasicMaterial,
} from 'three'
import { useThreeScene } from '@/composables/useThreeScene'
import { fetchTrajectory, type SystemType } from '@/api/attractor'
import {
  fetchSection,
  fetchSeed,
  type Axis,
  type SectionResponse,
} from '@/api/poincare'
import { withCancel } from '@/api/client'
import { intersectTrajectoryPlane } from '@/utils/section'
import { useJournalStore } from '@/stores/journalStore'
import { useAchievementStore } from '@/stores/achievementStore'

const message = useMessage()
const journal = useJournalStore()
const achievements = useAchievementStore()

// ---- 控制状态 ----
const system = ref<SystemType>('lorenz')
const axis = ref<Axis>(2)
const value = ref(27.0)
const loading = ref(false)

interface Preset {
  id: string
  label: string
  system: SystemType
  axis: Axis
  secValue: number
  params?: Record<string, number>
}

// 预置含「周期窗口」参数：Rössler 小 c 处于倍周期极限环，截面有清晰的周期不动点 Pn；
// 默认混沌参数（Lorenz / Rössler c=5.7 / Chen）的截面无低周期点，属正常现象。
const PRESETS: Preset[] = [
  { id: 'lorenz', label: '洛伦兹·混沌 (z=27)', system: 'lorenz', axis: 2, secValue: 27.0 },
  { id: 'rossler-chaos', label: '若斯叻·混沌 (c=5.7)', system: 'rossler', axis: 0, secValue: 0.0, params: { a: 0.2, b: 0.2, c: 5.7 } },
  { id: 'rossler-p2', label: '若斯叻·周期2 (c=3) ★Pn', system: 'rossler', axis: 0, secValue: 0.0, params: { a: 0.2, b: 0.2, c: 3.0 } },
  { id: 'rossler-p4', label: '若斯叻·周期4 (c=4) ★Pn', system: 'rossler', axis: 0, secValue: 0.0, params: { a: 0.2, b: 0.2, c: 4.0 } },
  { id: 'chen', label: '陈氏·混沌 (z=20)', system: 'chen', axis: 2, secValue: 20.0 },
]

const presetId = ref('lorenz')

const AXIS_LABEL = ['x', 'y', 'z']

// ---- 左侧 3D 场景 ----
const { container, scene, camera, addAnimationCallback } = useThreeScene(0x0d1117)
const trajGroup = new Group(); scene.add(trajGroup)
const planeGroup = new Group(); scene.add(planeGroup)
const crossGroup = new Group(); scene.add(crossGroup)

const crossGeo = new SphereGeometry(0.35, 12, 12)
let highlightPhase = 0

const section = ref<SectionResponse | null>(null)

/** 缓存的主轨迹 3D 点（拖动滑块时本地实时求截面交点，零网络往返，实现连续预览） */
let mainTraj: number[][] = []
/** 各截面轴对应的 2D 投影轴（与后端 _PROJ_AXES 一致） */
const PROJ_AXES: Record<Axis, [number, number]> = { 0: [1, 2], 1: [0, 2], 2: [0, 1] }
/** 拖动停止后触发后端高精度计算（含周期点）的防抖定时器 */
let slideTimer: ReturnType<typeof setTimeout> | null = null

function currentParams(): Record<string, number> | undefined {
  return PRESETS.find((p) => p.id === presetId.value)?.params
}

/** 创建截面平面网格（按 axis/value 定位与朝向） */
function makeSectionPlane(): Mesh {
  const plane = new Mesh(
    new PlaneGeometry(60, 60),
    new MeshBasicMaterial({ color: 0x58a6ff, transparent: true, opacity: 0.15, side: DoubleSide }),
  )
  // 默认 PlaneGeometry 在 xy 平面（法向 z），根据 axis 旋转到对应朝向
  if (axis.value === 0) {
    plane.rotation.y = Math.PI / 2
    plane.position.set(value.value, 0, 15)
  } else if (axis.value === 1) {
    plane.rotation.x = Math.PI / 2
    plane.position.set(0, value.value, 15)
  } else {
    plane.position.set(0, 0, value.value)
  }
  return plane
}

/** 重建截面平面与穿越点小球（轻量，拖动预览复用，不触碰轨迹管道） */
function rebuildPlaneAndCrossings(points3d: number[][]) {
  ;[planeGroup, crossGroup].forEach((g) => {
    while (g.children.length > 0) g.remove(g.children[0])
  })
  planeGroup.add(makeSectionPlane())
  for (const p of points3d) {
    const m = new Mesh(crossGeo, new MeshBasicMaterial({ color: 0xffd700 }))
    m.position.set(p[0], p[1], p[2])
    crossGroup.add(m)
  }
}

function rebuild3D(points3d: number[][], traj: number[][]) {
  // 轨迹管道（仅系统/轨迹变化时重建）
  while (trajGroup.children.length > 0) trajGroup.remove(trajGroup.children[0])
  if (traj.length >= 2) {
    const vecs = traj.map((p) => new Vector3(p[0], p[1], p[2]))
    const curve = new CatmullRomCurve3(vecs, false, 'catmullrom', 0.5)
    const geo = new TubeGeometry(curve, Math.min(600, vecs.length), 0.08, 6, false)
    trajGroup.add(new Mesh(geo, new MeshBasicMaterial({ color: 0x3a6ea5, transparent: true, opacity: 0.55 })))
  }
  rebuildPlaneAndCrossings(points3d)
}

// ---- 右侧 2D 截面 ----
const canvas2d = ref<HTMLCanvasElement | null>(null)
const C2D = 420
const PAD = 30

/** 已播种生长的额外点（动态序列） */
const seededPoints = ref<number[][]>([])
/** 当前 2D 视图坐标范围（用于点击换算与绘制） */
let bounds = { uMin: -1, uMax: 1, vMin: -1, vMax: 1 }
/** 完整主轨迹在截面投影平面上的 2D 点（淡色背景参考，凸显 z 变化） */
let trajProjected: number[][] = []

function computeBounds(pts: number[][]) {
  if (pts.length === 0) { bounds = { uMin: -1, uMax: 1, vMin: -1, vMax: 1 }; return }
  let uMin = Infinity, uMax = -Infinity, vMin = Infinity, vMax = -Infinity
  for (const [u, v] of pts) {
    if (u < uMin) uMin = u; if (u > uMax) uMax = u
    if (v < vMin) vMin = v; if (v > vMax) vMax = v
  }
  const du = (uMax - uMin) * 0.1 || 1
  const dv = (vMax - vMin) * 0.1 || 1
  bounds = { uMin: uMin - du, uMax: uMax + du, vMin: vMin - dv, vMax: vMax + dv }
}

function uvToPx(u: number, v: number): [number, number] {
  const x = PAD + ((u - bounds.uMin) / (bounds.uMax - bounds.uMin)) * (C2D - 2 * PAD)
  const y = C2D - PAD - ((v - bounds.vMin) / (bounds.vMax - bounds.vMin)) * (C2D - 2 * PAD)
  return [x, y]
}

function pxToUv(x: number, y: number): [number, number] {
  const u = bounds.uMin + ((x - PAD) / (C2D - 2 * PAD)) * (bounds.uMax - bounds.uMin)
  const v = bounds.vMin + ((C2D - PAD - y) / (C2D - 2 * PAD)) * (bounds.vMax - bounds.vMin)
  return [u, v]
}

const PERIOD_COLORS = ['#ffd700', '#00e5ff', '#ff6ec7', '#7cff6e', '#ffa657']

function draw2D() {
  const ctx = canvas2d.value?.getContext('2d')
  if (!ctx || !section.value) return
  ctx.clearRect(0, 0, C2D, C2D)
  ctx.fillStyle = '#161b22'; ctx.fillRect(0, 0, C2D, C2D)

  // 边框
  ctx.strokeStyle = '#30363d'; ctx.lineWidth = 1
  ctx.strokeRect(PAD, PAD, C2D - 2 * PAD, C2D - 2 * PAD)

  // 背景：完整轨迹投影（淡灰），作为截面点的位置参考，凸显 z 变化
  ctx.fillStyle = 'rgba(110,118,129,0.22)'
  for (const [u, v] of trajProjected) {
    const [x, y] = uvToPx(u, v)
    ctx.fillRect(x, y, 1, 1)
  }

  // 截面点
  ctx.fillStyle = '#79c0ff'
  for (const [u, v] of section.value.points) {
    const [x, y] = uvToPx(u, v)
    ctx.beginPath(); ctx.arc(x, y, 1.6, 0, Math.PI * 2); ctx.fill()
  }

  // 播种序列点（暖色，区分）
  ctx.fillStyle = '#f78166'
  for (const [u, v] of seededPoints.value) {
    const [x, y] = uvToPx(u, v)
    ctx.beginPath(); ctx.arc(x, y, 2.2, 0, Math.PI * 2); ctx.fill()
  }

  // 周期不动点：彩色圆圈标注
  section.value.periodic.forEach((fp, i) => {
    const [x, y] = uvToPx(fp.point[0], fp.point[1])
    ctx.strokeStyle = PERIOD_COLORS[i % PERIOD_COLORS.length]
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.stroke()
    ctx.fillStyle = PERIOD_COLORS[i % PERIOD_COLORS.length]
    ctx.font = '11px sans-serif'; ctx.textAlign = 'left'
    ctx.fillText(`P${fp.period}`, x + 10, y - 8)
  })

  // 坐标轴标签
  const [ua, va] = section.value.proj
  ctx.fillStyle = '#6e7681'; ctx.font = '11px sans-serif'
  ctx.textAlign = 'center'; ctx.fillText(AXIS_LABEL[ua], C2D / 2, C2D - 8)
  ctx.save(); ctx.translate(10, C2D / 2); ctx.rotate(-Math.PI / 2)
  ctx.fillText(AXIS_LABEL[va], 0, 0); ctx.restore()
}

// ---- 计算截面 ----
let sectionCancel: (() => void) | null = null

async function computeSection() {
  sectionCancel?.()
  const { signal, cancel } = withCancel()
  sectionCancel = cancel
  loading.value = true
  seededPoints.value = []
  try {
    // 主轨迹（左视图）
    const trajReq = await fetchTrajectory(
      { type: system.value, params: currentParams() ?? null, initial: null, steps: 6000, dt: system.value === 'rossler' ? 0.02 : 0.01 },
      signal,
    )
    // 截面
    const { data } = await fetchSection(
      {
        type: system.value,
        params: currentParams() ?? null,
        axis: axis.value,
        value: value.value,
        direction: 'up',
        num_crossings: 400,
        steps: 12000,
        dt: system.value === 'rossler' ? 0.02 : 0.01,
      },
      signal,
    )
    section.value = data
    mainTraj = trajReq.data.points
    // 坐标系固定为整条轨迹的投影范围（而非随截面点自适应缩放）。
    // 否则不同 z 的截面点各自被归一化填满画布，视觉上几乎无差异，
    // 让用户误以为「截面 z 不起作用」。
    const [ua, va] = data.proj
    trajProjected = mainTraj.map((p) => [p[ua], p[va]])
    computeBounds(trajProjected)
    rebuild3D(data.points3d, trajReq.data.points)
    draw2D()
    if (data.periodic.length > 0) {
      journal.record('poincare', 'note', `${system.value} 截面识别周期点：${data.periodic.map((p) => 'P' + p.period).join(' ')}`)
    }
  } catch (e: unknown) {
    if (e instanceof Error && e.name === 'CanceledError') return
    const msg = e instanceof Error ? e.message : '未知错误'
    if (msg.includes('422') || msg.includes('发散')) message.error('参数导致系统发散')
    else console.error('截面计算失败', e)
  } finally {
    loading.value = false
  }
}

function onPresetChange(id: string) {
  const p = PRESETS.find((x) => x.id === id)
  if (!p) return
  presetId.value = id
  system.value = p.system
  axis.value = p.axis
  value.value = p.secValue
  computeSection()
}

/**
 * 拖动截面滑块：用已缓存主轨迹本地实时求截面交点（零网络往返），
 * 即时重绘 2D 截面与 3D 平面/穿越点，实现连续平滑变化；
 * 停止拖动 250ms 后再请求后端高精度截面（含周期不动点）。
 */
function onSlide(v: number) {
  value.value = v
  if (mainTraj.length >= 2) {
    const { points: cross3d } = intersectTrajectoryPlane(mainTraj, axis.value, v)
    const [ua, va] = PROJ_AXES[axis.value]
    section.value = {
      points: cross3d.map((p) => [p[ua], p[va]]),
      points3d: cross3d,
      axis: axis.value,
      value: v,
      proj: [ua, va],
      periodic: [],
    }
    seededPoints.value = []
    rebuildPlaneAndCrossings(cross3d)
    draw2D()
  }
  if (slideTimer) clearTimeout(slideTimer)
  slideTimer = setTimeout(() => computeSection(), 250)
}

// ---- 截面点击播种（design.md 3.3） ----
let seedCancel: (() => void) | null = null

async function onCanvas2DClick(e: MouseEvent) {
  if (!canvas2d.value || !section.value) return
  const rect = canvas2d.value.getBoundingClientRect()
  const x = ((e.clientX - rect.left) / rect.width) * C2D
  const y = ((e.clientY - rect.top) / rect.height) * C2D
  const [u, v] = pxToUv(x, y)

  // 由 2D 截面坐标 + 平面常量构造 3D 播种初值
  const [ua, va] = section.value.proj
  const seed3d = [0, 0, 0]
  seed3d[ua] = u
  seed3d[va] = v
  seed3d[axis.value] = value.value

  seedCancel?.()
  const { signal, cancel } = withCancel()
  seedCancel = cancel
  try {
    const { data } = await fetchSeed(
      {
        type: system.value,
        params: currentParams() ?? null,
        seed_point: seed3d,
        axis: axis.value,
        value: value.value,
        direction: 'up',
        num_crossings: 120,
        steps: 12000,
        dt: system.value === 'rossler' ? 0.02 : 0.01,
      },
      signal,
    )
    // 动态生长：逐点加入
    seededPoints.value = []
    if (data.points.length === 0) {
      message.info('该点未产生后续穿越，请在截面点云密集处点击')
    } else {
      growSeed(data.points, 0)
      message.success(`已播种：生长 ${data.points.length} 个后续穿越点`)
      journal.record('poincare', 'note', `截面播种点 (${u.toFixed(2)}, ${v.toFixed(2)})`)
      achievements.unlock('hidden')
    }
  } catch (e) {
    if (e instanceof Error && e.name === 'CanceledError') return
    const emsg = e instanceof Error ? e.message : '未知错误'
    if (emsg.includes('422') || emsg.includes('发散')) message.error('该播种点导致系统发散，请换一处')
    else { console.error('播种失败', e); message.error('播种失败：' + emsg) }
  }
}

/** 逐点动态生长播种序列（每帧加一点的动画感） */
function growSeed(pts: number[][], i: number) {
  if (i >= pts.length) return
  seededPoints.value = pts.slice(0, i + 1)
  draw2D()
  if (i < pts.length - 1) {
    setTimeout(() => growSeed(pts, i + 1), 30)
  }
}

// ---- 穿越点闪烁动画（双视图联动感） ----
onMounted(() => {
  addAnimationCallback(() => {
    highlightPhase += 0.05
    const s = 1 + 0.3 * Math.sin(highlightPhase)
    for (const m of crossGroup.children) {
      m.scale.setScalar(s)
    }
  })
  computeSection()
})
onUnmounted(() => {
  if (slideTimer) clearTimeout(slideTimer)
  sectionCancel?.()
  seedCancel?.()
})
</script>

<template>
  <div class="poincare">
    <div class="toolbar">
      <n-select
        :value="presetId"
        :options="PRESETS.map((p) => ({ label: p.label, value: p.id }))"
        size="small"
        style="width: 220px"
        @update:value="onPresetChange"
      />
      <span class="ctrl-label">截面 {{ AXIS_LABEL[axis] }} =</span>
      <n-slider
        :value="value"
        :min="axis === 2 ? -5 : -15"
        :max="axis === 2 ? 45 : 15"
        :step="0.5"
        style="width: 200px"
        @update:value="(v: number) => onSlide(v)"
      />
      <span class="ctrl-val">{{ value.toFixed(1) }}</span>
      <n-spin v-if="loading" size="small" />
    </div>

    <div class="viewports">
      <div class="vp-3d">
        <div class="vp-title">3D 轨迹 · 截面平面（蓝）· 穿越点（金）</div>
        <div ref="container" class="three-canvas" />
      </div>
      <div class="vp-2d">
        <div class="vp-title">庞加莱截面 · 点击播种后续穿越（橙）</div>
        <canvas ref="canvas2d" :width="C2D" :height="C2D" class="section-canvas" @click="onCanvas2DClick" />
        <div class="legend">
          <span class="lg blue">截面点</span>
          <span class="lg orange">播种序列</span>
          <span class="lg gold">周期不动点 Pn</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.poincare {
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

.ctrl-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.ctrl-val {
  font-size: 11px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.viewports {
  flex: 1;
  display: flex;
  min-height: 0;
}

.vp-3d {
  flex: 1;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border);
  min-width: 0;
}

.vp-2d {
  width: 460px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  padding: 8px;
}

.vp-title {
  font-size: 12px;
  color: var(--text-secondary);
  padding: 6px 12px;
}

.three-canvas {
  flex: 1;
  min-height: 0;
  position: relative;
  cursor: grab;
}

.three-canvas:active {
  cursor: grabbing;
}

.section-canvas {
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: crosshair;
  width: 420px;
  height: 420px;
}

.legend {
  display: flex;
  gap: 14px;
  margin-top: 8px;
  font-size: 11px;
}

.lg::before {
  content: '●';
  margin-right: 4px;
}

.lg.blue { color: var(--text-secondary); }
.lg.blue::before { color: #79c0ff; }
.lg.orange { color: var(--text-secondary); }
.lg.orange::before { color: #f78166; }
.lg.gold { color: var(--text-secondary); }
.lg.gold::before { color: #ffd700; }
</style>
