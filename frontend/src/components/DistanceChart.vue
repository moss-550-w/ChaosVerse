<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed } from 'vue'
import { useExperimentStore } from '@/stores/experimentStore'
import { computeDistance, checkPredictionLoss } from '@/utils/distance'
import { useMessage } from 'naive-ui'

const store = useExperimentStore()
const message = useMessage()
const canvas = ref<HTMLCanvasElement | null>(null)

const W = 400
const H = 220
const PAD = { top: 20, right: 20, bottom: 30, left: 50 }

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

  // 绘制每对粒子的距离曲线
  const colors = ['#79c0ff', '#f78166', '#3fb950', '#d2a8ff', '#ffa657']
  let colorIdx = 0
  let globalMaxDist = 0.1
  let globalMaxTime = 1

  // 先收集全部数据算范围
  const series: { times: number[]; distances: number[]; label: string; color: string; initDist: number }[] = []
  for (const pair of pairs.value) {
    const a = store.particles.find((p) => p.id === pair.aId)
    const b = store.particles.find((p) => p.id === pair.bId)
    if (!a?.trajectory || !b?.trajectory) continue
    const { times, distances } = computeDistance(
      a.trajectory.times, a.trajectory.points,
      b.trajectory.times, b.trajectory.points,
    )
    if (times.length < 2) continue
    const maxD = Math.max(...distances, 0.01)
    const maxT = times[times.length - 1]
    if (maxD > globalMaxDist) globalMaxDist = maxD
    if (maxT > globalMaxTime) globalMaxTime = maxT
    series.push({ times, distances, label: pair.label, color: colors[colorIdx % colors.length], initDist: distances[0] || 1e-6 })
    colorIdx++
  }

  // 预测失效检查（取第一对检查）
  if (series.length > 0) {
    const first = series[0]
    const result = checkPredictionLoss(first.distances, first.initDist)
    if (result.exceeded && !predicted.value) {
      predicted.value = true
      message.warning('⚠ 预测失效：两粒子距离已超过初始差的 1000 倍', { duration: 6000 })
    }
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

watch(() => [store.particles.map((p) => p.trajectory?.id), store.timeIndex], () => draw(), { deep: true })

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
    draw()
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
