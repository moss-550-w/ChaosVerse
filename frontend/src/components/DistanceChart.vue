<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed } from 'vue'
import { useExperimentStore } from '@/stores/experimentStore'
import { checkPredictionLoss } from '@/utils/distance'
import { useDistanceWorker } from '@/composables/useDistanceWorker'
import { useAchievementStore } from '@/stores/achievementStore'
import { useMessage } from '@/utils/naiveApi'

const store = useExperimentStore()
const message = useMessage()
const achievements = useAchievementStore()
const { compute } = useDistanceWorker()
const canvas = ref<HTMLCanvasElement | null>(null)

const PAD = { top: 20, right: 20, bottom: 30, left: 50 }

/** 距离曲线减采样目标点数（绘制足够，远小于原始轨迹点数） */
const DECIMATE_TARGET = 600

/** 粒子对数 */
const pairs = computed(() => {
  const pts = store.particles
  const result: { aId: number; bId: number; label: string }[] = []
  for (let i = 0; i < pts.length; i++) {
    for (let j = i + 1; j < pts.length; j++) {
      if (pts[i].trajectory && pts[j].trajectory) {
        result.push({ aId: pts[i].id, bId: pts[j].id, label: `#${i + 1} ↔ #${j + 1}` })
      }
    }
  }
  return result
})

const predicted = ref(false)

interface Series {
  times: number[]
  distances: number[]
  label: string
  color: string
  initDist: number
}

/** 已算好的距离序列（由 Worker 异步填充） */
const seriesData = ref<Series[]>([])

const COLORS = ['#79c0ff', '#f78166', '#3fb950', '#d2a8ff', '#ffa657']

/** 异步重算所有粒子对的距离曲线（Worker 减采样），完成后重绘 */
async function recompute() {
  const ps = pairs.value
  const next: Series[] = []
  for (let idx = 0; idx < ps.length; idx++) {
    const pair = ps[idx]
    const a = store.particles.find((p) => p.id === pair.aId)
    const b = store.particles.find((p) => p.id === pair.bId)
    if (!a?.trajectory || !b?.trajectory) continue
    const { times, distances } = await compute(
      a.trajectory.times, a.trajectory.points,
      b.trajectory.times, b.trajectory.points,
      DECIMATE_TARGET,
    )
    if (times.length < 2) continue
    next.push({
      times,
      distances,
      label: pair.label,
      color: COLORS[idx % COLORS.length],
      initDist: distances[0] || 1e-6,
    })
  }
  seriesData.value = next

  // 预测失效检查（取第一对）
  if (next.length > 0) {
    const result = checkPredictionLoss(next[0].distances, next[0].initDist)
    if (result.exceeded && !predicted.value) {
      predicted.value = true
      message.warning('⚠ 预测失效：两粒子距离已超过初始差的 1000 倍', { duration: 6000 })
      // 完成「蝴蝶效应」章任务
      achievements.unlock('butterfly')
    }
  }
  draw()
}

function draw() {
  const ctx = canvas.value?.getContext('2d')
  if (!ctx) return
  const w = canvas.value!.width
  const h = canvas.value!.height
  ctx.clearRect(0, 0, w, h)

  // 背景
  ctx.fillStyle = '#161b22'
  ctx.fillRect(0, 0, w, h)

  // 网格
  ctx.strokeStyle = '#30363d'
  ctx.lineWidth = 0.5
  for (let i = 0; i <= 4; i++) {
    const y = PAD.top + (h - PAD.top - PAD.bottom) * (i / 4)
    ctx.beginPath(); ctx.moveTo(PAD.left, y); ctx.lineTo(w - PAD.right, y); ctx.stroke()
    const x = PAD.left + (w - PAD.left - PAD.right) * (i / 4)
    ctx.beginPath(); ctx.moveTo(x, PAD.top); ctx.lineTo(x, h - PAD.bottom); ctx.stroke()
  }

  // 轴
  ctx.strokeStyle = '#8b949e'
  ctx.lineWidth = 1
  ctx.beginPath(); ctx.moveTo(PAD.left, PAD.top); ctx.lineTo(PAD.left, h - PAD.bottom); ctx.stroke()
  ctx.beginPath(); ctx.moveTo(PAD.left, h - PAD.bottom); ctx.lineTo(w - PAD.right, h - PAD.bottom); ctx.stroke()

  // 标签
  ctx.fillStyle = '#6e7681'
  ctx.font = '10px sans-serif'
  ctx.textAlign = 'center'
  ctx.fillText('时间', w / 2, h - 4)

  const series = seriesData.value
  let globalMaxDist = 0.1
  let globalMaxTime = 1
  for (const s of series) {
    const maxD = Math.max(...s.distances, 0.01)
    const maxT = s.times[s.times.length - 1]
    if (maxD > globalMaxDist) globalMaxDist = maxD
    if (maxT > globalMaxTime) globalMaxTime = maxT
  }

  // 绘制
  for (const s of series) {
    if (s.times.length < 2) continue
    ctx.strokeStyle = s.color
    ctx.lineWidth = 1.5
    ctx.beginPath()
    for (let i = 0; i < s.times.length; i++) {
      const x = PAD.left + (s.times[i] / globalMaxTime) * (w - PAD.left - PAD.right)
      const y = h - PAD.bottom - (s.distances[i] / globalMaxDist) * (h - PAD.top - PAD.bottom)
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }
    ctx.stroke()

    // 标签
    ctx.fillStyle = s.color
    ctx.font = '9px sans-serif'
    ctx.textAlign = 'right'
    const lastX = PAD.left + (s.times[s.times.length - 1] / globalMaxTime) * (w - PAD.left - PAD.right)
    const lastY = h - PAD.bottom - (s.distances[s.distances.length - 1] / globalMaxDist) * (h - PAD.top - PAD.bottom)
    ctx.fillText(s.label, lastX, lastY - 4)
  }

  // 纵轴标签
  ctx.fillStyle = '#6e7681'
  ctx.font = '9px sans-serif'
  ctx.textAlign = 'right'
  ctx.fillText('0', PAD.left - 4, h - PAD.bottom)
  ctx.fillText(globalMaxDist.toExponential(1), PAD.left - 4, PAD.top + 8)

  // 指数分离高亮（横向线条在阈值处）
  if (series.length > 0 && series[0].initDist > 0) {
    const threshold = series[0].initDist * 1000  // 1000× 阈值
    if (threshold < globalMaxDist) {
      const yLine = h - PAD.bottom - (threshold / globalMaxDist) * (h - PAD.top - PAD.bottom)
      ctx.strokeStyle = '#f85149'
      ctx.lineWidth = 0.5
      ctx.setLineDash([4, 4])
      ctx.beginPath(); ctx.moveTo(PAD.left, yLine); ctx.lineTo(w - PAD.right, yLine); ctx.stroke()
      ctx.setLineDash([])
      ctx.fillStyle = '#f85149'
      ctx.textAlign = 'left'
      ctx.fillText('1000× 预测失效', PAD.left + 4, yLine - 4)
    }
  }
}

// 轨迹结构变化 → 异步重算；时间轴变化不影响距离曲线，无需重算
watch(() => store.particles.map((p) => p.trajectory?.id).join(','), () => recompute())

let resizeObs: ResizeObserver | null = null
onMounted(() => {
  if (canvas.value) {
    resizeObs = new ResizeObserver(() => {
      if (canvas.value) {
        canvas.value.width = canvas.value.clientWidth * devicePixelRatio
        canvas.value.height = canvas.value.clientHeight * devicePixelRatio
        draw()
      }
    })
    resizeObs.observe(canvas.value)
    canvas.value.width = canvas.value.clientWidth * devicePixelRatio
    canvas.value.height = canvas.value.clientHeight * devicePixelRatio
    recompute()
  }
})
onUnmounted(() => {
  resizeObs?.disconnect()
})
</script>

<template>
  <div class="distance-panel">
    <div class="distance-header">粒子间距离 vs 时间</div>
    <canvas ref="canvas" class="distance-canvas" />
  </div>
</template>

<style scoped>
.distance-panel {
  background: var(--bg-panel);
  border-top: 1px solid var(--border);
  height: 240px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}

.distance-header {
  font-size: 12px;
  color: var(--text-secondary);
  padding: 6px 12px;
  border-bottom: 1px solid var(--border);
}

.distance-canvas {
  flex: 1;
  width: 100%;
  min-height: 0;
}
</style>
