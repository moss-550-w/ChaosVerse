import { api } from './client'

export type SystemType = 'lorenz' | 'chen' | 'rossler'
export type Axis = 0 | 1 | 2
export type Direction = 'up' | 'down' | 'both'

/** 截面上的周期不动点 */
export interface PeriodicFixedPoint {
  period: number
  point: number[] // [u,v]
}

/** 截面请求 */
export interface SectionRequest {
  type: SystemType
  params?: Record<string, number> | null
  initial?: number[] | null
  axis: Axis
  value: number
  direction?: Direction
  num_crossings?: number
  steps?: number
  dt?: number
}

/** 截面响应 */
export interface SectionResponse {
  points: number[][]     // 2D [[u,v],...]
  points3d: number[][]   // 3D [[x,y,z],...]
  axis: number
  value: number
  proj: number[]         // [u_axis, v_axis]
  periodic: PeriodicFixedPoint[]
}

/** 播种请求 */
export interface SeedRequest {
  type: SystemType
  params?: Record<string, number> | null
  seed_point: number[]
  axis: Axis
  value: number
  direction?: Direction
  num_crossings?: number
  steps?: number
  dt?: number
}

/** 播种响应 */
export interface SeedResponse {
  points: number[][]
  points3d: number[][]
}

export function fetchSection(data: SectionRequest, signal?: AbortSignal) {
  return api.post<SectionResponse>('/poincare/section', data, { signal })
}

export function fetchSeed(data: SeedRequest, signal?: AbortSignal) {
  return api.post<SeedResponse>('/poincare/seed', data, { signal })
}
