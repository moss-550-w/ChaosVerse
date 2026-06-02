import { api } from './client'

export type PresetMap = 'logistic' | 'sine' | 'cubic'

/** 预置映射分岔扫描请求 */
export interface ScanRequest {
  map: PresetMap
  r_min?: number
  r_max?: number
  steps?: number
  x0?: number
  transient?: number
  samples?: number
}

/** 分岔扫描响应 */
export interface ScanResponse {
  data: number[][]      // [[r,x],...]
  lyapunov: number[][]  // [[r,lambda],...]
}

/** 自定义映射请求 */
export interface CustomScanRequest {
  expression: string
  r_min?: number
  r_max?: number
  steps?: number
  x0?: number
  transient?: number
  samples?: number
}

/** Lyapunov 热力图请求 */
export interface HeatmapRequest {
  map: PresetMap
  p1_min?: number
  p1_max?: number
  p2_min?: number
  p2_max?: number
  res1?: number
  res2?: number
}

/** Lyapunov 热力图响应 */
export interface HeatmapResponse {
  grid: number[][]
  p1_range: number[]
  p2_range: number[]
  res1: number
  res2: number
}

export function fetchScan(data: ScanRequest, signal?: AbortSignal) {
  return api.post<ScanResponse>('/bifurcation/scan', data, { signal })
}

export function fetchCustomScan(data: CustomScanRequest, signal?: AbortSignal) {
  return api.post<ScanResponse>('/bifurcation/custom', data, { signal })
}

export function fetchHeatmap(data: HeatmapRequest, signal?: AbortSignal) {
  return api.post<HeatmapResponse>('/bifurcation/lyapunov_heatmap', data, { signal })
}
