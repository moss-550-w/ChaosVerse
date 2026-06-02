<script setup lang="ts">
import { watch, ref, onUnmounted, onMounted } from 'vue'
import {
  BufferGeometry,
  Float32BufferAttribute,
  Line,
  LineBasicMaterial,
  SphereGeometry,
  MeshBasicMaterial,
  Mesh,
  Group,
  TubeGeometry,
  CatmullRomCurve3,
  Vector3,
  Raycaster,
  type Intersection,
  RingGeometry,
  PlaneGeometry,
  DoubleSide,
  Points,
  PointsMaterial,
} from 'three'
import { useExperimentStore } from '@/stores/experimentStore'
import { useThreeScene } from '@/composables/useThreeScene'
import { intersectTrajectoryPlane, nearestPointIndex } from '@/utils/section'

const emit = defineEmits<{
  (e: 'track-click', stepIndex: number): void
  (e: 'seed-particle', initial: number[]): void
}>()

const store = useExperimentStore()
const { container, scene, camera, controls, addAnimationCallback } = useThreeScene(0x0d1117)

// 跟踪用户是否已进行交互，用于隐藏提示
const hasInteracted = ref(false)

// ---- 渲染容器 ----
const trajGroup = new Group()
scene.add(trajGroup)

/** 当前时间小球（指示 timeIndex 处粒子位置） */
const timeBalls = new Group()
scene.add(timeBalls)

/** 扰动注入点标记 */
const injectMarkers = new Group()
scene.add(injectMarkers)

/** 周期轨道高亮（design.md 3.1 周期轨道自动探测） */
const periodicGroup = new Group()
scene.add(periodicGroup)

/** 截面切割：半透明平面 + 交线点云（design.md 3.1 截面切割工具） */
const sectionGroup = new Group()
scene.add(sectionGroup)

/** 切割平面沿 Z 轴的位置；null 表示未启用 */
const sectionZ = ref<number | null>(null)
/** 当前交点集（用于点击播种） */
let sectionPoints: number[][] = []

// ---- 坐标轴参考 ----
const axisLen = 20
function addAxis(dir: 'x' | 'y' | 'z', color: number, length: number) {
  const geo = new BufferGeometry()
  const pts = [0, 0, 0]
  if (dir === 'x') pts[0] = length
  if (dir === 'y') pts[1] = length
  if (dir === 'z') pts[2] = length
  geo.setAttribute('position', new Float32BufferAttribute(pts, 3))
  const line = new Line(geo, new LineBasicMaterial({ color, opacity: 0.35, transparent: true }))
  scene.add(line)
}
addAxis('x', 0x444444, axisLen)
addAxis('y', 0x444444, axisLen)
addAxis('z', 0x444444, axisLen)

// ---- 构建轨迹管道 ----
function buildTube(points3: Vector3[], color: number, alpha: number): Mesh | Line {
  if (points3.length < 2) {
    return new Line(new BufferGeometry(), new LineBasicMaterial())
  }
  // 点数 ≤5000，用 TubeGeometry
  const curve = new CatmullRomCurve3(points3, false, 'catmullrom', 0.5)
  const tubeGeo = new TubeGeometry(curve, Math.min(512, points3.length * 2), 0.15, 8, false)
  const tubeMat = new MeshBasicMaterial({ color, transparent: alpha < 1, opacity: alpha })
  return new Mesh(tubeGeo, tubeMat)
}

/** 当前时间指示小球 */
const ballGeo = new SphereGeometry(0.3, 16, 16)

function buildTimeBall(position: Vector3, color: `#${string}`): Mesh {
  const mat = new MeshBasicMaterial({ color, transparent: true, opacity: 0.9 })
  const ball = new Mesh(ballGeo, mat)
  ball.position.copy(position)
  return ball
}

/** 扰动注入点标记 */
const injectRingGeo = new RingGeometry(0.4, 0.6, 32)

function buildInjectMarker(position: Vector3): Group {
  const group = new Group()
  
  // 外圈环
  const ringMat = new MeshBasicMaterial({ 
    color: 0xf78166, 
    transparent: true, 
    opacity: 0.8,
    side: 2,
  })
  const ring = new Mesh(injectRingGeo, ringMat)
  group.add(ring)
  
  // 中心点
  const center = new Mesh(
    new SphereGeometry(0.2, 16, 16),
    new MeshBasicMaterial({ color: 0xf78166 })
  )
  group.add(center)
  
  group.position.copy(position)

  // 让环始终面向相机
  group.lookAt(camera.position)

  return group
}

/** 周期轨道高亮配色（按周期循环） */
const PERIOD_COLORS = [0xffd700, 0x00e5ff, 0xff6ec7, 0x7cff6e, 0xffa657]

/** 更新周期轨道高亮 */
function updatePeriodicOrbits() {
  while (periodicGroup.children.length > 0) periodicGroup.remove(periodicGroup.children[0])
  store.periodicOrbits.forEach((orbit, i) => {
    if (!orbit.points || orbit.points.length < 2) return
    const vec3s = orbit.points.map((p) => new Vector3(p[0], p[1], p[2]))
    const color = PERIOD_COLORS[i % PERIOD_COLORS.length]
    // 用较粗的发光管道高亮周期轨道
    const curve = new CatmullRomCurve3(vec3s, false, 'catmullrom', 0.5)
    const geo = new TubeGeometry(curve, Math.min(256, vec3s.length * 2), 0.28, 8, false)
    const mat = new MeshBasicMaterial({ color, transparent: true, opacity: 0.95 })
    periodicGroup.add(new Mesh(geo, mat))
  })
}

/** 重建截面切割平面与交线点云 */
function updateSection() {
  while (sectionGroup.children.length > 0) sectionGroup.remove(sectionGroup.children[0])
  sectionPoints = []
  const z = sectionZ.value
  if (z === null) return

  // 半透明平面（XY 平面，位于 z 处）
  const plane = new Mesh(
    new PlaneGeometry(50, 50),
    new MeshBasicMaterial({ color: 0x58a6ff, transparent: true, opacity: 0.12, side: DoubleSide }),
  )
  plane.position.set(0, 0, z)
  sectionGroup.add(plane)

  // 各粒子轨迹与平面 z=常量 的交点
  const allPts: number[][] = []
  for (const particle of store.particles) {
    const pts = particle.trajectory?.points
    if (!pts || pts.length < 2) continue
    const { points: hits } = intersectTrajectoryPlane(pts, 2, z)
    allPts.push(...hits)
  }
  sectionPoints = allPts

  if (allPts.length > 0) {
    const geo = new BufferGeometry()
    geo.setAttribute('position', new Float32BufferAttribute(allPts.flat(), 3))
    const mat = new PointsMaterial({ color: 0xffd700, size: 0.5, sizeAttenuation: true })
    sectionGroup.add(new Points(geo, mat))
  }
}

// ---- 响应式更新 ----

/** 过渡动画时长（帧数近似），每帧 opacity 步进 */
const FADE_STEP = 0.06

/**
 * 更新轨迹管道：旧管道淡出、新管道生长（design.md 四-2 平滑过渡）。
 * 通过 userData.fadeTarget 标记目标透明度，由动画回调逐帧逼近。
 */
function updateTubes() {
  // 现存管道标记为淡出
  for (const child of trajGroup.children) {
    child.userData.fadeTarget = 0
    child.userData.removing = true
  }

  const injectPositions = new Set<string>()
  while (injectMarkers.children.length > 0) injectMarkers.remove(injectMarkers.children[0])

  for (const particle of store.particles) {
    const pts = particle.trajectory?.points
    if (!pts || pts.length < 2) continue
    const vec3s = pts.map((p) => new Vector3(p[0], p[1], p[2]))
    const targetAlpha = particle.alpha ?? 1
    const mesh = buildTube(vec3s, parseInt(particle.color.slice(1), 16), 0) as Mesh
    const mat = mesh.material as MeshBasicMaterial
    mat.transparent = true
    mat.opacity = 0
    mesh.userData = {
      particleId: particle.id,
      injectStep: particle.injectStep,
      fadeTarget: targetAlpha,
      removing: false,
    }
    trajGroup.add(mesh)

    // 扰动注入点标记
    if (particle.injectStep !== undefined && particle.perturbParent !== null) {
      const parent = store.particles.find((p) => p.id === particle.perturbParent)
      if (parent && parent.trajectory && parent.trajectory.points.length > particle.injectStep) {
        const injectPos = parent.trajectory.points[particle.injectStep]
        const key = `${injectPos[0].toFixed(2)},${injectPos[1].toFixed(2)},${injectPos[2].toFixed(2)}`
        if (!injectPositions.has(key)) {
          injectPositions.add(key)
          injectMarkers.add(buildInjectMarker(new Vector3(injectPos[0], injectPos[1], injectPos[2])))
        }
      }
    }
  }
}

/** 更新时间指示小球（仅随时间轴/粒子变化，轻量） */
function updateTimeBalls() {
  while (timeBalls.children.length > 0) timeBalls.remove(timeBalls.children[0])
  for (const particle of store.particles) {
    const pts = particle.trajectory?.points
    if (!pts || pts.length < 2) continue
    const idx = Math.min(store.timeIndex, pts.length - 1)
    const ball = buildTimeBall(new Vector3(pts[idx][0], pts[idx][1], pts[idx][2]), particle.color)
    ball.userData = { particleId: particle.id }
    timeBalls.add(ball)
  }
}

/** 逐帧推进管道淡入淡出，淡出完成后移除 */
function stepTubeFade() {
  for (let i = trajGroup.children.length - 1; i >= 0; i--) {
    const child = trajGroup.children[i] as Mesh
    const mat = child.material as MeshBasicMaterial
    const target = (child.userData.fadeTarget ?? 1) as number
    if (mat.opacity < target) {
      mat.opacity = Math.min(target, mat.opacity + FADE_STEP)
      mat.transparent = mat.opacity < 1
    } else if (mat.opacity > target) {
      mat.opacity = Math.max(target, mat.opacity - FADE_STEP)
      mat.transparent = true
      if (child.userData.removing && mat.opacity <= 0.001) {
        trajGroup.remove(child)
        child.geometry.dispose()
        mat.dispose()
      }
    }
  }
}

// 轨迹结构变化（粒子数 / 轨迹 id 变化）→ 带过渡重建管道
watch(
  () => store.particles.map((p) => p.trajectory?.id).join(','),
  () => { updateTubes(); updateTimeBalls() },
)

// 时间轴变化 → 仅更新小球（轻量，无需重建管道）
watch(
  () => store.timeIndex,
  () => updateTimeBalls(),
)

// 监听周期轨道探测结果
watch(
  () => store.periodicOrbits,
  () => updatePeriodicOrbits(),
  { deep: true }
)

// 截面位置变化或轨迹变化时重建交线
watch(sectionZ, () => updateSection())
watch(
  () => store.particles.map((p) => p.trajectory?.id),
  () => { if (sectionZ.value !== null) updateSection() },
  { deep: true }
)

// ---- 注册动画回调：让注入标记始终面向相机 ----
onMounted(() => {
  // 首帧渲染既有粒子
  updateTubes()
  updateTimeBalls()
  addAnimationCallback(() => {
    stepTubeFade()
    for (const marker of injectMarkers.children) {
      marker.lookAt(camera.position)
    }
  })
})

// ---- 射线检测：点击轨迹获取步索引 ----
const raycaster = new Raycaster()
raycaster.params.Line!.threshold = 0.8
raycaster.params.Points!.threshold = 0.6

function screenToNdc(event: MouseEvent) {
  const rect = container.value!.getBoundingClientRect()
  return {
    x: ((event.clientX - rect.left) / rect.width) * 2 - 1,
    y: -((event.clientY - rect.top) / rect.height) * 2 + 1,
  }
}

function onCanvasClick(event: MouseEvent) {
  hasInteracted.value = true
  if (!container.value) return
  raycaster.setFromCamera(screenToNdc(event) as any, camera)

  // 截面激活时：优先把点击就近吸附到交点，作为新轨迹初值播种
  if (sectionZ.value !== null && sectionPoints.length > 0) {
    const hits: Intersection[] = []
    raycaster.intersectObjects(sectionGroup.children, false, hits)
    const hitPoint = hits.find((h) => h.point)?.point
    if (hitPoint) {
      const idx = nearestPointIndex(sectionPoints, [hitPoint.x, hitPoint.y, hitPoint.z])
      if (idx >= 0) {
        emit('seed-particle', sectionPoints[idx])
        return
      }
    }
  }

  const children = trajGroup.children
  if (children.length === 0) return
  const intersects: Intersection[] = []
  raycaster.intersectObjects(children, false, intersects)
  if (intersects.length > 0) {
    const obj = intersects[0].object as Mesh
    const hit = intersects[0].point
    // 用命中点在该轨迹中的最近点索引作为注入步，使扰动从「点击处」分叉，
    // 而非恒定从起点（原 timeIndex 退化逻辑）注入。
    const pid = obj.userData?.particleId as number | undefined
    const pts = store.particles.find((p) => p.id === pid)?.trajectory?.points
    let step = obj.userData?.injectStep as number | undefined
    if (pts && hit) {
      const idx = nearestPointIndex(pts, [hit.x, hit.y, hit.z])
      if (idx >= 0) step = idx
    }
    if (step === undefined) step = Math.floor(store.timeIndex)
    emit('track-click', step)
  }
}

// ---- Shift+拖拽：沿 Z 轴移动切割平面（design.md 3.1 截面切割工具） ----
let dragging = false
let lastY = 0

function onPointerDown(event: PointerEvent) {
  hasInteracted.value = true
  if (!event.shiftKey) return
  // 进入切割模式：禁用 OrbitControls，初始化平面位置
  dragging = true
  lastY = event.clientY
  controls.enabled = false
  if (sectionZ.value === null) sectionZ.value = 15 // 默认置于吸引子中部
  event.preventDefault()
}

function onPointerMove(event: PointerEvent) {
  if (!dragging || sectionZ.value === null) return
  const dy = event.clientY - lastY
  lastY = event.clientY
  // 上拖增大 z，下拖减小；灵敏度 0.1/px
  sectionZ.value = Math.max(-10, Math.min(50, sectionZ.value - dy * 0.1))
}

function onPointerUp() {
  if (!dragging) return
  dragging = false
  controls.enabled = true
}

/** 关闭截面切割 */
function clearSection() {
  sectionZ.value = null
}
defineExpose({ clearSection })

// 挂载交互监听
onMounted(() => {
  const el = container.value
  if (!el) return
  el.addEventListener('click', onCanvasClick)
  el.addEventListener('pointerdown', onPointerDown)
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)
})
onUnmounted(() => {
  const el = container.value
  el?.removeEventListener('click', onCanvasClick)
  el?.removeEventListener('pointerdown', onPointerDown)
  window.removeEventListener('pointermove', onPointerMove)
  window.removeEventListener('pointerup', onPointerUp)
})
</script>

<template>
  <div ref="container" class="attractor-canvas">
    <!-- 交互提示覆盖层 -->
    <div class="overlay-hints" v-if="!hasInteracted">
      <div class="hint-bubble">
        <span class="hint-bubble-text">🖱️ 点击轨迹注入扰动</span>
      </div>
      <div class="hint-bubble shift-hint">
        <span class="hint-bubble-text">⇧ Shift+拖拽 切割吸引子</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.attractor-canvas {
  flex: 1;
  min-width: 0;
  min-height: 0;
  position: relative;
  cursor: grab;
}
.attractor-canvas:active {
  cursor: grabbing;
}

.overlay-hints {
  position: absolute;
  top: 20px;
  left: 20px;
  right: 20px;
  pointer-events: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  z-index: 10;
}

.hint-bubble {
  align-self: flex-start;
  background: rgba(88, 166, 255, 0.15);
  border: 1px solid rgba(88, 166, 255, 0.3);
  border-radius: 8px;
  padding: 8px 12px;
  backdrop-filter: blur(4px);
  animation: fadeIn 0.3s ease-out;
}

.hint-bubble.shift-hint {
  background: rgba(255, 215, 0, 0.15);
  border-color: rgba(255, 215, 0, 0.3);
  align-self: flex-start;
}

.hint-bubble-text {
  font-size: 12px;
  color: var(--text-secondary);
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
