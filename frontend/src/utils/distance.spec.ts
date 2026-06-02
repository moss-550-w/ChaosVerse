import { describe, it, expect } from 'vitest'
import { computeDistance, checkPredictionLoss } from '@/utils/distance'

describe('computeDistance', () => {
  it('两条等长轨迹逐点欧氏距离正确', () => {
    const t = [0, 1, 2]
    const a = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
    const b = [[3, 4, 0], [0, 0, 0], [1, 2, 2]]
    const { times, distances } = computeDistance(t, a, t, b)
    expect(times).toEqual([0, 1, 2])
    expect(distances[0]).toBeCloseTo(5) // 3-4-5
    expect(distances[1]).toBeCloseTo(0)
    expect(distances[2]).toBeCloseTo(3) // sqrt(1+4+4)
  })

  it('长度不一致时按较短对齐', () => {
    const { distances } = computeDistance(
      [0, 1, 2, 3],
      [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]],
      [0, 1],
      [[1, 0, 0], [0, 1, 0]],
    )
    expect(distances).toHaveLength(2)
  })

  it('点数不足返回空', () => {
    const { times, distances } = computeDistance([0], [[0, 0, 0]], [0], [[1, 1, 1]])
    expect(times).toEqual([])
    expect(distances).toEqual([])
  })
})

describe('checkPredictionLoss', () => {
  it('超过阈值时返回首个越界步', () => {
    const r = checkPredictionLoss([1, 10, 100, 2000], 1, 1000)
    expect(r.exceeded).toBe(true)
    expect(r.exceedStep).toBe(3)
  })

  it('未超过阈值时返回 false', () => {
    const r = checkPredictionLoss([1, 2, 3], 1, 1000)
    expect(r.exceeded).toBe(false)
    expect(r.exceedStep).toBe(-1)
  })
})
