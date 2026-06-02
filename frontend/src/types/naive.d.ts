/**
 * Naive UI 离散API类型声明
 */

import type { 
  MessageApi, 
  DialogApi, 
  NotificationApi, 
  LoadingBarApi 
} from 'naive-ui'

declare global {
  interface Window {
    __naive_discrete_api__?: {
      message: MessageApi
      dialog: DialogApi
      notification: NotificationApi
      loadingBar: LoadingBarApi
    }
  }
}

export {}
