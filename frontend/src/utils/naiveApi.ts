/**
 * Naive UI 离散API访问工具
 * 解决useMessage需要外层Provider的问题
 */

import type { 
  MessageApi, 
  DialogApi, 
  NotificationApi, 
  LoadingBarApi 
} from 'naive-ui'

interface DiscreteApi {
  message: MessageApi
  dialog: DialogApi
  notification: NotificationApi
  loadingBar: LoadingBarApi
}

// 从全局获取离散API（由App.vue初始化）
export function getNaiveApi(): DiscreteApi {
  const api = (window as any).__naive_discrete_api__
  if (!api) {
    throw new Error('Naive discrete API not initialized! Please check App.vue')
  }
  return api
}

// 便捷导出
export function useMessage() {
  return getNaiveApi().message
}

export function useDialog() {
  return getNaiveApi().dialog
}

export function useNotification() {
  return getNaiveApi().notification
}

export function useLoadingBar() {
  return getNaiveApi().loadingBar
}
