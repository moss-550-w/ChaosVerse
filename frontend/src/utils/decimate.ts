/**
 * 曲线减采样（绘制准备）。
 * LTTB（Largest-Triangle-Three-Buckets）：在大幅压缩点数的同时保留曲线视觉特征，
 * 优于均匀抽样。用于距离曲线、庞加莱/分岔等大点集的前端绘制准备（design.md 六）。
 */

export interface XYSeries {
  times: number[]
  values: number[]
}

/**
 * 对 (times, values) 序列做 LTTB 减采样至约 threshold 个点。
 * 始终保留首尾点；threshold >= 点数或 < 3 时原样返回。
 */
export function lttb(times: number[], values: number[], threshold: number): XYSeries {
  const n = Math.min(times.length, values.length)
  if (threshold >= n || threshold < 3) {
    return { times: times.slice(0, n), values: values.slice(0, n) }
  }

  const sampledT: number[] = [times[0]]
  const sampledV: number[] = [values[0]]

  // 每个桶的点数（首尾各占一点，中间 threshold-2 个桶）
  const bucketSize = (n - 2) / (threshold - 2)
  let a = 0 // 上一个被选中点的索引

  for (let i = 0; i < threshold - 2; i++) {
    // 下一个桶的平均点（用于构成三角形的第三顶点）
    const nextStart = Math.floor((i + 1) * bucketSize) + 1
    const nextEnd = Math.min(Math.floor((i + 2) * bucketSize) + 1, n)
    let avgT = 0
    let avgV = 0
    const count = nextEnd - nextStart
    for (let j = nextStart; j < nextEnd; j++) {
      avgT += times[j]
      avgV += values[j]
    }
    avgT /= count || 1
    avgV /= count || 1

    // 当前桶范围
    const rangeStart = Math.floor(i * bucketSize) + 1
    const rangeEnd = Math.floor((i + 1) * bucketSize) + 1

    // 在当前桶内选与 (a, avg) 构成最大三角形面积的点
    let maxArea = -1
    let chosen = rangeStart
    for (let j = rangeStart; j < rangeEnd; j++) {
      const area = Math.abs(
        (times[a] - avgT) * (values[j] - values[a]) -
        (times[a] - times[j]) * (avgV - values[a]),
      )
      if (area > maxArea) {
        maxArea = area
        chosen = j
      }
    }
    sampledT.push(times[chosen])
    sampledV.push(values[chosen])
    a = chosen
  }

  sampledT.push(times[n - 1])
  sampledV.push(values[n - 1])
  return { times: sampledT, values: sampledV }
}
