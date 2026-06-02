import { describe, it, expect } from 'vitest'
import { lttb } from '@/utils/decimate'

describe('lttb', () => {
  it('点数不足阈值时原样返回', () => {
    const t = [0, 1, 2]
    const v = [0, 1, 2]
    const r = lttb(t, v, 10)
    expect(r.times).toEqual(t)
    expect(r.values).toEqual(v)
  })

  it('减采样至目标点数并保留首尾', () => {
    const n = 1000
    const t = Array.from({ length: n }, (_, i) => i)
    const v = t.map((x) => Math.sin(x / 10))
    const r = lttb(t, v, 100)
    expect(r.times).toHaveLength(100)
    expect(r.times[0]).toBe(0)
    expect(r.times[r.times.length - 1]).toBe(n - 1)
    expect(r.values[0]).toBeCloseTo(v[0])
    expect(r.values[r.values.length - 1]).toBeCloseTo(v[n - 1])
  })

  it('保留尖峰特征（极值点附近被选中）', () => {
    // 平直序列中插入一个尖峰，减采样后应保留接近峰值的点
    const n = 500
    const v = new Array(n).fill(0)
    v[250] = 100
    const t = Array.from({ length: n }, (_, i) => i)
    const r = lttb(t, v, 50)
    expect(Math.max(...r.values)).toBeGreaterThan(50)
  })

  it('阈值小于 3 时原样返回', () => {
    const t = [0, 1, 2, 3, 4]
    const v = [0, 1, 2, 3, 4]
    expect(lttb(t, v, 2).times).toEqual(t)
  })
})
