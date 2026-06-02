import { onUnmounted } from 'vue'
import { computeDistance } from '@/utils/distance'
import { lttb } from '@/utils/decimate'
import type {
  DistanceWorkerRequest,
  DistanceWorkerResponse,
} from '@/utils/distanceWorker'

export interface DistanceResult {
  times: number[]
  distances: number[]
}

/**
 * 距离计算 + 减采样调度。
 * 优先使用 Web Worker（大数据不阻塞主线程），Worker 不可用时回退主线程同步计算。
 * 同一时刻仅保留最后一次请求的回调，避免快速操作下的过期结果回灌。
 */
export function useDistanceWorker() {
  let worker: Worker | null = null
  let reqId = 0
  const pending = new Map<number, (r: DistanceResult) => void>()

  try {
    // Vite 原生 Worker 导入；测试/无 Worker 环境会抛错并走回退
    worker = new Worker(new URL('@/utils/distanceWorker.ts', import.meta.url), {
      type: 'module',
    })
    worker.onmessage = (e: MessageEvent<DistanceWorkerResponse>) => {
      const cb = pending.get(e.data.id)
      if (cb) {
        pending.delete(e.data.id)
        cb({ times: e.data.times, distances: e.data.distances })
      }
    }
  } catch {
    worker = null
  }

  /** 计算两轨迹距离曲线并减采样到 threshold 点 */
  function compute(
    timesA: number[],
    pointsA: number[][],
    timesB: number[],
    pointsB: number[][],
    threshold: number,
  ): Promise<DistanceResult> {
    return new Promise((resolve) => {
      if (worker) {
        const id = ++reqId
        pending.set(id, resolve)
        const msg: DistanceWorkerRequest = { id, timesA, pointsA, timesB, pointsB, threshold }
        worker.postMessage(msg)
      } else {
        // 主线程回退
        const { times, distances } = computeDistance(timesA, pointsA, timesB, pointsB)
        const ds = lttb(times, distances, threshold)
        resolve({ times: ds.times, distances: ds.values })
      }
    })
  }

  onUnmounted(() => {
    worker?.terminate()
    worker = null
    pending.clear()
  })

  return { compute }
}
