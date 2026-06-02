/**
 * 庞加莱截面 / 切割平面几何工具。
 * 计算轨迹点集与「某坐标轴 = 常量」平面的交点（线性插值定位），
 * 供 3D 截面切割与后续庞加莱映射模块复用。
 */

export type Axis = 0 | 1 | 2

export interface SectionResult {
  /** 交点 3D 坐标 [[x,y,z],...] */
  points: number[][]
  /** 各交点对应的原始段起始索引 */
  segIndices: number[]
}

/**
 * 求轨迹折线与平面 `coord[axis] = value` 的所有交点。
 * 仅在相邻两点跨越平面时插值，方向不限（双向穿越都计入）。
 */
export function intersectTrajectoryPlane(
  points: number[][],
  axis: Axis,
  value: number,
): SectionResult {
  const out: number[][] = []
  const segIndices: number[] = []
  if (points.length < 2) return { points: out, segIndices }

  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i]
    const b = points[i + 1]
    const da = a[axis] - value
    const db = b[axis] - value
    // 跨越（含恰好命中端点的情形），同号且非零则不跨越
    if ((da < 0 && db < 0) || (da > 0 && db > 0)) continue
    const denom = db - da
    if (denom === 0) continue // 平行于平面的段，跳过
    const t = -da / denom
    if (t < 0 || t > 1) continue
    out.push([
      a[0] + t * (b[0] - a[0]),
      a[1] + t * (b[1] - a[1]),
      a[2] + t * (b[2] - a[2]),
    ])
    segIndices.push(i)
  }
  return { points: out, segIndices }
}

/** 在交点集中找到距给定 3D 坐标最近的点，返回其索引（无点返回 -1）。 */
export function nearestPointIndex(points: number[][], target: number[]): number {
  let best = -1
  let bestDist = Infinity
  for (let i = 0; i < points.length; i++) {
    const dx = points[i][0] - target[0]
    const dy = points[i][1] - target[1]
    const dz = points[i][2] - target[2]
    const d = dx * dx + dy * dy + dz * dz
    if (d < bestDist) {
      bestDist = d
      best = i
    }
  }
  return best
}
