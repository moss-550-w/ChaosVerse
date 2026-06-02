import { describe, it, expect } from 'vitest'
import { intersectTrajectoryPlane, nearestPointIndex } from '@/utils/section'

describe('intersectTrajectoryPlane', () => {
  it('穿越 z=0 平面时线性插值定位交点', () => {
    // 从 z=-1 直线上升到 z=1，应在中点 z=0 处相交
    const pts = [[0, 0, -1], [2, 4, 1]]
    const { points, segIndices } = intersectTrajectoryPlane(pts, 2, 0)
    expect(points).toHaveLength(1)
    expect(points[0][0]).toBeCloseTo(1)
    expect(points[0][1]).toBeCloseTo(2)
    expect(points[0][2]).toBeCloseTo(0)
    expect(segIndices).toEqual([0])
  })

  it('多次穿越全部计入（双向）', () => {
    const pts = [[0, 0, -1], [0, 0, 1], [0, 0, -1], [0, 0, 1]]
    const { points } = intersectTrajectoryPlane(pts, 2, 0)
    expect(points).toHaveLength(3)
  })

  it('完全在平面一侧时无交点', () => {
    const pts = [[0, 0, 1], [0, 0, 2], [0, 0, 3]]
    const { points } = intersectTrajectoryPlane(pts, 2, 0)
    expect(points).toHaveLength(0)
  })

  it('不同轴可独立工作（x 轴）', () => {
    const pts = [[-2, 5, 5], [2, 5, 5]]
    const { points } = intersectTrajectoryPlane(pts, 0, 0)
    expect(points).toHaveLength(1)
    expect(points[0][0]).toBeCloseTo(0)
  })

  it('点数不足返回空', () => {
    expect(intersectTrajectoryPlane([[0, 0, 0]], 2, 0).points).toEqual([])
  })
})

describe('nearestPointIndex', () => {
  it('返回距目标最近的点索引', () => {
    const pts = [[0, 0, 0], [10, 10, 10], [1, 1, 1]]
    expect(nearestPointIndex(pts, [1.1, 1.1, 1.1])).toBe(2)
  })

  it('空集返回 -1', () => {
    expect(nearestPointIndex([], [0, 0, 0])).toBe(-1)
  })
})
