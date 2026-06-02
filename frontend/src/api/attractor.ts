import { api, withCancel } from './client'

/** 系统类型 */
export type SystemType = 'lorenz' | 'chen' | 'rossler'

/** 系统默认配置（/systems 返回） */
export interface SystemDefaults {
  type: SystemType
  params: Record<string, number>
  initial: number[]
}

/** 轨迹请求体 */
export interface TrajectoryRequest {
  type: SystemType
  params?: Record<string, number> | null
  initial?: number[] | null
  steps: number
  dt: number
}

/** 轨迹响应 */
export interface TrajectoryResponse {
  id: string
  type: SystemType
  points: number[][]  // [[x,y,z], ...]
  times: number[]
}

/** 扰动请求体 */
export interface PerturbRequest extends TrajectoryRequest {
  inject_step: number
  delta: number
}

/** 扰动响应 */
export interface PerturbResponse {
  id: string
  type: SystemType
  points: number[][]
  times: number[]
  inject_step: number
}

// ---- API 调用 ----

export function fetchSystems(signal?: AbortSignal) {
  return api.get<SystemDefaults[]>('/attractor/systems', { signal })
}

export function fetchTrajectory(data: TrajectoryRequest, signal?: AbortSignal) {
  return api.post<TrajectoryResponse>('/attractor/trajectory', data, { signal })
}

export function fetchPerturb(data: PerturbRequest, signal?: AbortSignal) {
  return api.post<PerturbResponse>('/attractor/perturb', data, { signal })
}
