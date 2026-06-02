<script setup lang="ts">
import { darkTheme, zhCN } from 'naive-ui'
import GlobalNav from '@/components/GlobalNav.vue'

// Naive UI 暗色主题 + 中文
</script>

<template>
  <n-config-provider :theme="darkTheme" :locale="zhCN">
    <n-message-provider>
      <n-dialog-provider>
        <div class="app-shell">
          <GlobalNav />
          <router-view />
        </div>
      </n-dialog-provider>
    </n-message-provider>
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
