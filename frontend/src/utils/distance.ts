/**
 * 两轨迹间的按时间对齐欧氏距离序列。
 * 取较短长度对齐，返回 { times, distances }，长度均为 minLen。
 */

export interface DistanceSeries {
  times: number[]
  distances: number[]
}

export function computeDistance(
  timesA: number[],
  pointsA: number[][],
  timesB: number[],
  pointsB: number[][],
): DistanceSeries {
  const n = Math.min(timesA.length, pointsA.length, timesB.length, pointsB.length)
  if (n < 2) return { times: [], distances: [] }

  const distances: number[] = []
  for (let i = 0; i < n; i++) {
    const dx = pointsA[i][0] - pointsB[i][0]
    const dy = pointsA[i][1] - pointsB[i][1]
    const dz = pointsA[i][2] - pointsB[i][2]
    distances.push(Math.sqrt(dx * dx + dy * dy + dz * dz))
  }
  return { times: timesA.slice(0, n), distances }
}

/** 检测距离相对初差的放大倍数是否超过阈值 */
export function checkPredictionLoss(
  distances: number[],
  initialDist: number,
  threshold = 1000,
): { exceeded: boolean; exceedStep: number } {
  const thresholdDist = initialDist * threshold
  for (let i = 0; i < distances.length; i++) {
    if (distances[i] > thresholdDist) {
      return { exceeded: true, exceedStep: i }
    }
  }
  return { exceeded: false, exceedStep: -1 }
}
