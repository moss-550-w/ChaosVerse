import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { SystemType, TrajectoryResponse, PeriodicOrbit } from '@/api/attractor'

export interface ParticleState {
  id: number
  color: `#${string}`
  alpha?: number       // 透明度，扰动支线用半透明
  initial: number[]
  trajectory: TrajectoryResponse | null
  perturbParent?: number | null  // 扰动来源粒子 id
  injectStep?: number
}

export const useExperimentStore = defineStore('experiment', () => {
  // ---- 当前系统选择 ----
  const activeSystem = ref<SystemType>('lorenz')
  const params = ref<Record<string, number>>({
    sigma: 10, rho: 28, beta: 8 / 3,
  })

  // ---- 粒子集 ----
  const particles = ref<ParticleState[]>([])
  const nextParticleId = ref(1)

  const defaultInitial = ref<number[]>([1, 1, 1])

  /** 请求步数与步长 */
  const steps = ref(4000)
  const dt = ref(0.01)

  /** 当前时间索引（时间轴滑块位置） */
  const timeIndex = ref(0)

  /** 是否暂停 */
  const paused = ref(false)

  /** 探测到的周期轨道（design.md 3.1 周期轨道自动探测） */
  const periodicOrbits = ref<PeriodicOrbit[]>([])

  /** 主粒子（id 最小的一条） */
  const mainParticle = computed(() => particles.value[0] ?? null)

  /** 主轨迹点集 [N,3] */
  const mainPoints = computed(() => mainParticle.value?.trajectory?.points ?? [])

  /** 主轨迹时间序列 */
  const mainTimes = computed(() => mainParticle.value?.trajectory?.times ?? [])

  // ---- Actions ----

  function setSystem(type: SystemType, p: Record<string, number>, init: number[]) {
    activeSystem.value = type
    params.value = { ...p }
    defaultInitial.value = [...init]
    periodicOrbits.value = []
  }

  function setParams(p: Record<string, number>) {
    params.value = { ...p }
    periodicOrbits.value = []
  }

  function setPeriodicOrbits(orbits: PeriodicOrbit[]) {
    periodicOrbits.value = orbits
  }

  function clearPeriodicOrbits() {
    periodicOrbits.value = []
  }

  function addParticle(
    initial: number[],
    color: `#${string}`,
    alpha = 1,
    parentId: number | null = null,
    injectStep: number | null = null,
  ): number {
    const id = nextParticleId.value++
    particles.value.push({
      id,
      color,
      alpha,
      initial: [...initial],
      trajectory: null,
      perturbParent: parentId,
      injectStep: injectStep ?? undefined,
    })
    return id
  }

  function setTrajectory(particleId: number, traj: TrajectoryResponse) {
    const p = particles.value.find((p) => p.id === particleId)
    if (p) {
      p.trajectory = traj
    }
  }

  function removeParticle(particleId: number) {
    particles.value = particles.value.filter((p) => p.id !== particleId)
  }

  function clearParticles() {
    particles.value = []
    nextParticleId.value = 1
    timeIndex.value = 0
  }

  function setTimeIndex(idx: number) {
    timeIndex.value = idx
  }

  function getMaxTimeIndex(): number {
    let max = 0
    for (const p of particles.value) {
      if (p.trajectory && p.trajectory.times.length > max) {
        max = p.trajectory.times.length
      }
    }
    return max
  }

  return {
    activeSystem,
    params,
    particles,
    defaultInitial,
    steps,
    dt,
    timeIndex,
    paused,
    periodicOrbits,
    mainParticle,
    mainPoints,
    mainTimes,
    setSystem,
    setParams,
    setPeriodicOrbits,
    clearPeriodicOrbits,
    addParticle,
    setTrajectory,
    removeParticle,
    clearParticles,
    setTimeIndex,
    getMaxTimeIndex,
  }
})
