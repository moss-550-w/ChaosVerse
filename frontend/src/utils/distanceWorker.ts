/**
 * 距离计算 + 减采样 Web Worker。
 * 把大轨迹点集的逐点欧氏距离与 LTTB 减采样移出主线程，保持 UI 流畅（design.md 六-2）。
 *
 * 消息协议：
 *   入: { id, timesA, pointsA, timesB, pointsB, threshold }
 *   出: { id, times, distances }  // 已减采样
 */
import { computeDistance } from '@/utils/distance'
import { lttb } from '@/utils/decimate'

export interface DistanceWorkerRequest {
  id: number
  timesA: number[]
  pointsA: number[][]
  timesB: number[]
  pointsB: number[][]
  threshold: number
}

export interface DistanceWorkerResponse {
  id: number
  times: number[]
  distances: number[]
}

self.onmessage = (e: MessageEvent<DistanceWorkerRequest>) => {
  const { id, timesA, pointsA, timesB, pointsB, threshold } = e.data
  const { times, distances } = computeDistance(timesA, pointsA, timesB, pointsB)
  const ds = lttb(times, distances, threshold)
  const res: DistanceWorkerResponse = { id, times: ds.times, distances: ds.values }
  ;(self as unknown as Worker).postMessage(res)
}
