import { api } from './client'

/** 分形类型 */
export type FractalType = 'mandelbrot' | 'julia'

/** 复平面区域 */
export interface Region {
  xMin: number
  xMax: number
  yMin: number
  yMax: number
}

/** 单点迭代序列请求 */
export interface IterationRequest {
  type: FractalType
  c_real: number
  c_imag: number
  max_iter?: number
  z_real?: number
  z_imag?: number
}

/** 单点迭代序列响应 */
export interface IterationResponse {
  z: number[][] // [[re,im],...]
  escaped: boolean
  period: number | null
  escape_step: number | null
}

/** 盒计数请求 */
export interface BoxCountRequest {
  type: FractalType
  x_min: number
  x_max: number
  y_min: number
  y_max: number
  max_iter?: number
  c_real?: number
  c_imag?: number
  resolution?: number
}

/** 盒计数响应 */
export interface BoxCountResponse {
  dimension: number
  loglog_data: number[][] // [[log(1/eps), log(N)],...]
}

/**
 * 构造瓦片 URL（用作 <img> src，由浏览器按 immutable 缓存）。
 * 后端按相同参数永久缓存，故同 URL 永远返回同一图像。
 */
export function tileUrl(
  type: FractalType,
  region: Region,
  maxIter: number,
  cReal = 0,
  cImag = 0,
): string {
  const p = new URLSearchParams({
    type,
    x_min: String(region.xMin),
    x_max: String(region.xMax),
    y_min: String(region.yMin),
    y_max: String(region.yMax),
    max_iter: String(maxIter),
    c_real: String(cReal),
    c_imag: String(cImag),
  })
  return `/api/fractal/tile?${p.toString()}`
}

export function fetchIteration(data: IterationRequest, signal?: AbortSignal) {
  return api.post<IterationResponse>('/fractal/iteration', data, { signal })
}

export function fetchBoxCount(data: BoxCountRequest, signal?: AbortSignal) {
  return api.post<BoxCountResponse>('/fractal/boxcount', data, { signal })
}
