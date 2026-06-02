import axios, { type AxiosInstance } from 'axios'

/** 基础 axios 实例：指向同源 /api，Vite dev server 代理到 localhost:8000 */
export const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

/** 创建一个带有 AbortController 取消令牌的请求包装 */
export function withCancel() {
  const controller = new AbortController()
  return {
    signal: controller.signal,
    cancel: () => controller.abort(),
  }
}
