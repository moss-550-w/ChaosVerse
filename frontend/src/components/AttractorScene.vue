<script setup lang="ts">
import { watch, ref, onUnmounted, computed } from 'vue'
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
  ShaderMaterial,
  Raycaster,
  type Intersection,
  RingGeometry,
} from 'three'
import { useExperimentStore } from '@/stores/experimentStore'
import { useThreeScene } from '@/composables/useThreeScene'

const emit = defineEmits<{
  (e: 'track-click', stepIndex: number): void
}>()

const store = useExperimentStore()
const { container, scene, camera, controls, addAnimationCallback } = useThreeScene(0x0d1117)

// ---- 渲染容器 ----
const trajGroup = new Group()
scene.add(trajGroup)

/** 当前时间小球（指示 timeIndex 处粒子位置） */
const timeBalls = new Group()
scene.add(timeBalls)

/** 扰动注入点标记 */
const injectMarkers = new Group()
scene.add(injectMarkers)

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

// ---- 响应式更新 ----
function updateScene() {
  // 清空
  while (trajGroup.children.length > 0) trajGroup.remove(trajGroup.children[0])
  while (timeBalls.children.length > 0) timeBalls.remove(timeBalls.children[0])
  while (injectMarkers.children.length > 0) injectMarkers.remove(injectMarkers.children[0])

  // 收集所有注入点的位置（避免重复标记）
  const injectPositions = new Set<string>()

  for (const particle of store.particles) {
    const pts = particle.trajectory?.points
    if (!pts || pts.length < 2) continue
    const vec3s = pts.map((p) => new Vector3(p[0], p[1], p[2]))
    const mesh = buildTube(vec3s, parseInt(particle.color.slice(1), 16), particle.alpha ?? 1)
    mesh.userData = { particleId: particle.id, injectStep: particle.injectStep }
    trajGroup.add(mesh)

    // 时间球
    const idx = Math.min(store.timeIndex, pts.length - 1)
    const pos = new Vector3(pts[idx][0], pts[idx][1], pts[idx][2])
    const ball = buildTimeBall(pos, particle.color)
    ball.userData = { particleId: particle.id }
    timeBalls.add(ball)

    // 如果是扰动粒子，添加注入点标记
    if (particle.injectStep !== undefined && particle.perturbParent !== null) {
      // 找到父粒子并在注入点位置添加标记
      const parent = store.particles.find((p) => p.id === particle.perturbParent)
      if (parent && parent.trajectory && parent.trajectory.points.length > particle.injectStep) {
        const injectPos = parent.trajectory.points[particle.injectStep]
        const key = `${injectPos[0].toFixed(2)},${injectPos[1].toFixed(2)},${injectPos[2].toFixed(2)}`
        if (!injectPositions.has(key)) {
          injectPositions.add(key)
          const marker = buildInjectMarker(new Vector3(injectPos[0], injectPos[1], injectPos[2]))
          injectMarkers.add(marker)
        }
      }
    }
  }
}

// 监听粒子变化（深层）+ 时间索引
watch(
  () => [store.particles.map((p) => p.trajectory?.id), store.timeIndex],
  () => updateScene(),
  { deep: true }
)

// ---- 注册动画回调：让注入标记始终面向相机 ----
onMounted(() => {
  addAnimationCallback(() => {
    for (const marker of injectMarkers.children) {
      marker.lookAt(camera.position)
    }
  })
})

// ---- 射线检测：点击轨迹获取步索引 ----
const raycaster = new Raycaster()
raycaster.params.Line!.threshold = 0.8

function onCanvasClick(event: MouseEvent) {
    if (!container.value) return
    const rect = container.value.getBoundingClientRect()
    const mouse = {
      x: ((event.clientX - rect.left) / rect.width) * 2 - 1,
      y: -((event.clientY - rect.top) / rect.height) * 2 + 1,
    }
    raycaster.setFromCamera(mouse as any, camera)
  const children = trajGroup.children
  if (children.length === 0) return
  const intersects: Intersection[] = []
  raycaster.intersectObjects(children, false, intersects)
  if (intersects.length > 0) {
    const obj = intersects[0].object as Mesh
    const step = obj.userData?.injectStep ?? Math.floor(store.timeIndex)
    if (typeof step === 'number') {
      emit('track-click', step)
    }
  }
}

// 挂载点击监听
import { onMounted } from 'vue'
onMounted(() => {
  container.value?.addEventListener('click', onCanvasClick)
})
onUnmounted(() => {
  container.value?.removeEventListener('click', onCanvasClick)
})
</script>

<template>
  <div ref="container" class="attractor-canvas" />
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
</style>
