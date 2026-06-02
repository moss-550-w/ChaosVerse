<script setup lang="ts">
import { darkTheme, zhCN, createDiscreteApi } from 'naive-ui'
import GlobalNav from '@/components/GlobalNav.vue'

// 创建离散API（可以在任何地方使用，不需要必须在provider内）
const { message, dialog, notification, loadingBar } = createDiscreteApi(
  ['message', 'dialog', 'notification', 'loadingBar'],
  {
    configProviderProps: {
      theme: darkTheme,
      locale: zhCN
    }
  }
)

// 暴露到全局，供composables使用
window.__naive_discrete_api__ = { message, dialog, notification, loadingBar }
</script>

<template>
  <n-config-provider :theme="darkTheme" :locale="zhCN">
    <div class="app-shell">
      <GlobalNav />
      <router-view />
    </div>
  </n-config-provider>
</template>

<style scoped>
.app-shell {
  width: 100vw;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-app);
  color: var(--text-primary);
}
</style>
