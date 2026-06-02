import { api } from './client'

export type Method = 'verlet' | 'yoshida'

/** 单条轨迹响应 */
export interface TrajectoryResponse {
  trajectories: number[][][] // [body][frame][xyz]
  times: number[]
  energy: number[]
  energy_drift: number
}

/** 轨迹请求 */
export interface TrajectoryRequest {
  masses: number[]
  positions: number[][]
  velocities: number[][]
  steps?: number
  dt?: number
  method?: Method
  record_every?: number
}

/** 微扰对比请求 */
export interface PerturbRequest extends TrajectoryRequest {
  delta?: number
}

/** 微扰对比响应 */
export interface PerturbResponse {
  base: TrajectoryResponse
  perturbed: TrajectoryResponse
  distance: number[]
  times: number[]
  delta: number
}

/** 预置轨道 */
export interface PresetResponse {
  masses: number[]
  positions: number[][]
  velocities: number[][]
}

/** 搜索响应 */
export interface SearchResponse {
  candidates: { offset: number; return_distance: number; energy_drift: number }[]
}

export function fetchPreset(signal?: AbortSignal) {
  return api.get<PresetResponse>('/threebody/preset', { signal })
}

export function fetchTrajectory(data: TrajectoryRequest, signal?: AbortSignal) {
  return api.post<TrajectoryResponse>('/threebody/trajectory', data, { signal })
}

export function fetchPerturb(data: PerturbRequest, signal?: AbortSignal) {
  return api.post<PerturbResponse>('/threebody/perturb', data, { signal })
}

export function fetchSearch(data: { n_trials?: number; steps?: number; dt?: number }, signal?: AbortSignal) {
  return api.post<SearchResponse>('/threebody/search_orbits', data, { signal })
}
