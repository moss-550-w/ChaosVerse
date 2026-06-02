import { ref, watch, onUnmounted, type Ref } from 'vue'
import { useMessage } from '@/utils/naiveApi'
import {
  fetchSystems,
  fetchTrajectory,
  fetchPerturb,
  fetchPeriodic,
  type SystemDefaults,
  type SystemType,
  type TrajectoryRequest,
  type PerturbRequest,
  type PeriodicRequest,
} from '@/api/attractor'
import { useExperimentStore } from '@/stores/experimentStore'
import { useJournalStore } from '@/stores/journalStore'

/**
 * 吸引子数据获取 + 取消/防抖 composable。
 * 在参数变化时自动获取新轨迹并回写 store。
 */
export function useAttractor() {
  const store = useExperimentStore()
  const journal = useJournalStore()
  const message = useMessage()

  const loading = ref(false)
  const error = ref<string | null>(null)

  const systems = ref<SystemDefaults[]>([])
  let debounceTimer: ReturnType<typeof setTimeout> | null = null

  /** 加载可用系统列表 */
  async function loadSystems() {
    try {
      const { data } = await fetchSystems()
      systems.value = data
      // 若默认 lorenz，初始化其默认值
      const lz = data.find((s) => s.type === 'lorenz')
      if (lz) {
        store.setSystem('lorenz', { ...lz.params }, [...lz.initial])
      }
    } catch (e: unknown) {
      console.error('加载系统列表失败', e)
    }
  }

  /** 获取主轨迹（全局主粒子 id === 1） */
  async function loadMainTrajectory(signal?: AbortSignal) {
    loading.value = true
    error.value = null
    try {
      const req: TrajectoryRequest = {
        type: store.activeSystem,
        params: { ...store.params },
        initial: [...store.defaultInitial],
        steps: store.steps,
        dt: store.dt,
      }
      const { data } = await fetchTrajectory(req, signal)

      // 若主粒子尚不存在则添加
      if (!store.mainParticle) {
        const id = store.addParticle([...store.defaultInitial], '#79c0ff', 1)
        store.setTrajectory(id, data)
      } else {
        store.setTrajectory(store.mainParticle.id, data)
      }
    } catch (e: unknown) {
      if (e instanceof Error && e.name === 'CanceledError') return
      const msg = e instanceof Error ? e.message : '未知错误'
      if (msg.includes('422') || msg.includes('发散')) {
        error.value = '参数导致系统发散，请调整'
        message.error('参数导致系统发散，请调整')
      } else {
        error.value = msg
        console.error('获取轨迹失败', e)
      }
    } finally {
      loading.value = false
    }
  }

  /** 注入扰动，获取分叉支线 */
  async function injectPerturb(injectStep: number, delta = 1e-6, signal?: AbortSignal) {
    loading.value = true
    error.value = null
    // 分叉颜色：半透明暖色
    const color: `#${string}` = '#f78166'
    try {
      const req: PerturbRequest = {
        type: store.activeSystem,
        params: { ...store.params },
        initial: [...store.defaultInitial],
        steps: store.steps,
        dt: store.dt,
        inject_step: injectStep,
        delta,
      }
      const { data } = await fetchPerturb(req, signal)

      // 扰动支线的初始点就是注入点
      const perturbedInitial = data.points[0] || [0, 0, 0]

      const parentId = store.mainParticle?.id ?? null
      const childId = store.addParticle(perturbedInitial, color, 0.6, parentId, injectStep)
      store.setTrajectory(childId, data)

      journal.record('attractor', 'perturb', `在第 ${injectStep} 步注入扰动 Δ=${delta}`)
      message.success(`扰动 Δ=${delta} 已注入，观测分叉支线`)
    } catch (e: unknown) {
      if (e instanceof Error && e.name === 'CanceledError') return
      const msg = e instanceof Error ? e.message : '未知错误'
      if (msg.includes('422') || msg.includes('发散')) {
        message.error('扰动导致系统发散，请调整')
      } else {
        console.error('扰动计算失败', e)
      }
    } finally {
      loading.value = false
    }
  }

  /** 探测周期轨道（庞加莱截面聚类） */
  async function findPeriodicOrbits() {
    loading.value = true
    error.value = null
    try {
      const req: PeriodicRequest = {
        type: store.activeSystem,
        params: { ...store.params },
        initial: [...store.defaultInitial],
        steps: Math.max(8000, store.steps),
        dt: store.dt,
      }
      const { data } = await fetchPeriodic(req)
      store.setPeriodicOrbits(data.orbits)
      if (data.orbits.length === 0) {
        message.info('未发现低周期轨道（当前参数可能处于混沌区）')
      } else {
        const periods = data.orbits.map((o) => o.period).join('、')
        journal.record('attractor', 'note', `探测到周期轨道：周期 ${periods}`)
        message.success(`发现 ${data.orbits.length} 条周期轨道（周期 ${periods}）`)
      }
    } catch (e: unknown) {
      if (e instanceof Error && e.name === 'CanceledError') return
      const msg = e instanceof Error ? e.message : '未知错误'
      if (msg.includes('422') || msg.includes('发散')) {
        message.error('参数导致系统发散，请调整')
      } else {
        console.error('周期轨道探测失败', e)
      }
    } finally {
      loading.value = false
    }
  }

  /** 参数变化时防抖重新请求主轨迹（取消上一个进行中的请求） */
  function scheduleReload() {
    // 取消上一个请求
    if (debounceTimer) clearTimeout(debounceTimer)
    debounceTimer = setTimeout(() => {
      loadMainTrajectory()
    }, 150)
  }

  // 监听参数变化触发重新请求
  watch(
    () => [store.params, store.activeSystem, store.defaultInitial],
    () => scheduleReload(),
    { deep: true }
  )

  // 监听步数/步长变化
  watch([() => store.steps, () => store.dt], () => scheduleReload())

  onUnmounted(() => {
    if (debounceTimer) clearTimeout(debounceTimer)
  })

  return {
    loading,
    error,
    systems,
    loadSystems,
    loadMainTrajectory,
    injectPerturb,
    findPeriodicOrbits,
  }
}
