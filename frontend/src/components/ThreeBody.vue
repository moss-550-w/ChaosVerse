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
} from 'three'
import { useThreeScene } from '@/composables/useThreeScene'
import {
  fetchPreset,
  fetchPerturb,
  type PerturbResponse,
} from '@/api/threebody'
import { withCancel } from '@/api/client'
import { useAchievementStore } from '@/stores/achievementStore'
import { useJournalStore } from '@/stores/journalStore'

const message = useMessage()
const achievements = useAchievementStore()
const journal = useJournalStore()

const { container, scene, addAnimationCallback } = useThreeScene(0x05060a)

// 两套系统的轨迹组（原始蓝 / 微扰橙）
const baseGroup = new Group(); scene.add(baseGroup)
const pertGroup = new Group(); scene.add(pertGroup)
const bodyGroup = new Group(); scene.add(bodyGroup)

const BASE_COLORS = [0x58a6ff, 0x79c0ff, 0xa5d6ff]
const PERT_COLORS = [0xf78166, 0xffa657, 0xffd0b0]

const delta = ref(1e-4)
const loading = ref(false)
const data = ref<PerturbResponse | null>(null)
const energyDrift = ref(0)

let preset = { masses: [1, 1, 1], positions: [[0, 0, 0]], velocities: [[0, 0, 0]] }

const bodySpheres: Mesh[] = []
let frame = 0
let maxFrame = 0

function buildTube(frames: number[][], color: number, opacity: number): Mesh | null {
  if (frames.length < 2) return null
  const vecs = frames.map((p) => new Vector3(p[0] * 8, p[1] * 8, p[2] * 8))
  const curve = new CatmullRomCurve3(vecs, false, 'catmullrom', 0.5)
  const geo = new TubeGeometry(curve, Math.min(600, vecs.length), 0.04, 6, false)
  return new Mesh(geo, new MeshBasicMaterial({ color, transparent: true, opacity }))
}

function rebuild(d: PerturbResponse) {
  ;[baseGroup, pertGroup, bodyGroup].forEach((g) => {
    while (g.children.length > 0) g.remove(g.children[0])
  })
  bodySpheres.length = 0

  const base = d.base.trajectories
  const pert = d.perturbed.trajectories
  maxFrame = base[0]?.length ?? 0

  base.forEach((body, i) => {
    const t = buildTube(body, BASE_COLORS[i % 3], 0.5)
    if (t) baseGroup.add(t)
  })
  pert.forEach((body, i) => {
    const t = buildTube(body, PERT_COLORS[i % 3], 0.5)
    if (t) pertGroup.add(t)
  })

  // 运动天体（原始系统）小球
  const sphGeo = new SphereGeometry(0.25, 16, 16)
  base.forEach((_, i) => {
    const s = new Mesh(sphGeo, new MeshBasicMaterial({ color: BASE_COLORS[i % 3] }))
    bodyGroup.add(s)
    bodySpheres.push(s)
  })
  frame = 0
}

let cancel: (() => void) | null = null

async function run() {
  cancel?.()
  const { signal, cancel: c } = withCancel()
  cancel = c
  loading.value = true
  try {
    const { data: d } = await fetchPerturb(
      {
        masses: preset.masses,
        positions: preset.positions,
        velocities: preset.velocities,
        steps: 8000,
        dt: 0.002,
        delta: delta.value,
        method: 'yoshida',
        record_every: 8,
      },
      signal,
    )
    data.value = d
    energyDrift.value = d.base.energy_drift
    rebuild(d)
    journal.record('threebody', 'note', `微扰对比 Δ=${delta.value}，能量漂移 ${d.base.energy_drift.toExponential(1)}`)
    // 完成微扰对比 → 解锁三体章节
    achievements.unlock('threebody')
  } catch (e: unknown) {
    if (e instanceof Error && e.name === 'CanceledError') return
    console.error('三体计算失败', e)
    message.error('三体计算失败')
  } finally {
    loading.value = false
  }
}

// 动画：天体沿原始轨迹运动
onMounted(async () => {
  try {
    const { data: p } = await fetchPreset()
    preset = p
  } catch {
    /* 用默认 */
  }
  await run()
  addAnimationCallback(() => {
    if (!data.value || maxFrame < 2) return
    frame = (frame + 1) % maxFrame
    const base = data.value.base.trajectories
    bodySpheres.forEach((s, i) => {
      const pos = base[i]?.[frame]
      if (pos) s.position.set(pos[0] * 8, pos[1] * 8, pos[2] * 8)
    })
  })
})

onUnmounted(() => {
  cancel?.()
})

// ---- 距离曲线（可预测性丧失）----
const distCanvas = ref<HTMLCanvasElement | null>(null)
const DC_W = 360
const DC_H = 120

function drawDistance() {
  const ctx = distCanvas.value?.getContext('2d')
  if (!ctx || !data.value) return
  const dist = data.value.distance
  ctx.clearRect(0, 0, DC_W, DC_H)
  ctx.fillStyle = '#161b22'; ctx.fillRect(0, 0, DC_W, DC_H)
  if (dist.length < 2) return
  const maxD = Math.max(...dist, 1e-9)
  ctx.strokeStyle = '#f78166'; ctx.lineWidth = 1.5; ctx.beginPath()
  dist.forEach((dval, i) => {
    const x = (i / (dist.length - 1)) * DC_W
    const y = DC_H - (dval / maxD) * (DC_H - 10) - 5
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
  })
  ctx.stroke()
  // Lyapunov 时间估计：距离首次超过 0.1 的位置
  const lyapIdx = dist.findIndex((dval) => dval > 0.1)
  if (lyapIdx > 0) {
    const x = (lyapIdx / (dist.length - 1)) * DC_W
    ctx.strokeStyle = '#3fb950'; ctx.setLineDash([3, 3])
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, DC_H); ctx.stroke()
    ctx.setLineDash([])
    ctx.fillStyle = '#3fb950'; ctx.font = '10px sans-serif'; ctx.textAlign = 'left'
    const t = data.value.times[lyapIdx] ?? 0
    ctx.fillText(`可预测性丧失 t≈${t.toFixed(1)}`, x + 4, 14)
  }
}

function onDeltaChange(v: number) {
  delta.value = v
  run().then(() => drawDistance())
}

// run() 完成后画一次距离曲线
import { watch } from 'vue'
watch(data, () => drawDistance())
</script>

<template>
  <div class="threebody">
    <div class="toolbar">
      <span class="title-eg">「弱小和无知不是生存的障碍，傲慢才是。」</span>
      <span class="ctrl-label">微扰 Δ</span>
      <n-slider
        :value="delta"
        :min="1e-6"
        :max="1e-2"
        :step="1e-6"
        :format-tooltip="(v: number) => v.toExponential(1)"
        style="width: 180px"
        @update:value="onDeltaChange"
      />
      <span class="ctrl-val">{{ delta.toExponential(1) }}</span>
      <span class="drift">能量漂移 {{ energyDrift.toExponential(1) }}</span>
      <n-spin v-if="loading" size="small" />
    </div>

    <div class="stage">
      <div ref="container" class="three-canvas" />

      <div class="overlay">
        <div class="ov-block">
          <div class="ov-title">微扰对比 · 可预测性丧失</div>
          <canvas ref="distCanvas" :width="DC_W" :height="DC_H" class="dist-canvas" />
          <p class="ov-note">蓝=原始星系，橙=偏移 Δ 的孪生星系。微小差异随时间被引力混沌指数放大——半人马座 α 三星正是这样一个混沌系统。</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.threebody {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  background: #05060a;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  background: rgba(13, 17, 23, 0.8);
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}

.title-eg {
  font-size: 12px;
  color: var(--accent-glow);
  font-style: italic;
  flex: 1;
}

.ctrl-label { font-size: 12px; color: var(--text-secondary); }
.ctrl-val { font-size: 11px; color: var(--text-muted); font-variant-numeric: tabular-nums; }
.drift { font-size: 11px; color: var(--success); }

.stage {
  flex: 1;
  position: relative;
  min-height: 0;
}

.three-canvas {
  width: 100%;
  height: 100%;
  position: relative;
  cursor: grab;
}

.three-canvas:active { cursor: grabbing; }

.overlay {
  position: absolute;
  right: 16px;
  bottom: 16px;
  pointer-events: none;
}

.ov-block {
  background: rgba(13, 17, 23, 0.85);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
  width: 384px;
}

.ov-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.dist-canvas {
  width: 360px;
  height: 120px;
  border-radius: 4px;
}

.ov-note {
  margin-top: 8px;
  font-size: 11px;
  line-height: 1.6;
  color: var(--text-secondary);
}
</style>
