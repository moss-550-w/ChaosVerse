<script setup lang="ts">
import type { ExperimentManual } from '@/assets/manuals/types'

/**
 * 实验手册抽屉（design.md 七）。
 * 固定五段式：想一下 / 动手做 / 观察 / 为什么 / 延伸。
 * 通过 props 注入内容，可被任意模块复用。
 */
defineProps<{
  manual: ExperimentManual
}>()

const show = defineModel<boolean>('show', { default: false })
</script>

<template>
  <n-drawer v-model:show="show" placement="right" :width="380">
    <n-drawer-content :title="manual.title + ' · 实验手册'" :native-scrollbar="false">
      <div class="manual">
        <section class="seg">
          <h4 class="seg-title think">想一下</h4>
          <p class="seg-body">{{ manual.think }}</p>
        </section>

        <section class="seg">
          <h4 class="seg-title do">动手做</h4>
          <ol class="seg-steps">
            <li v-for="(step, i) in manual.doSteps" :key="i">{{ step }}</li>
          </ol>
        </section>

        <section class="seg">
          <h4 class="seg-title observe">观察</h4>
          <p class="seg-body">{{ manual.observe }}</p>
        </section>

        <section class="seg">
          <h4 class="seg-title why">为什么</h4>
          <p class="seg-body">{{ manual.why }}</p>
        </section>

        <section class="seg">
          <h4 class="seg-title extend">延伸</h4>
          <ul class="seg-links">
            <li v-for="(link, i) in manual.extend" :key="i">
              <a v-if="link.url" :href="link.url" target="_blank" rel="noopener">{{ link.label }}</a>
              <span v-else>{{ link.label }}</span>
            </li>
          </ul>
        </section>
      </div>
    </n-drawer-content>
  </n-drawer>
</template>

<style scoped>
.manual {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.seg-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 8px;
  padding-left: 8px;
  border-left: 3px solid var(--accent);
  color: var(--text-primary);
}

.seg-title.think { border-left-color: var(--accent); }
.seg-title.do { border-left-color: var(--success); }
.seg-title.observe { border-left-color: var(--warning); }
.seg-title.why { border-left-color: var(--accent-glow); }
.seg-title.extend { border-left-color: var(--text-muted); }

.seg-body {
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-secondary);
}

.seg-steps {
  margin: 0;
  padding-left: 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.seg-steps li {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.seg-links {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.seg-links li {
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-muted);
}

.seg-links a {
  color: var(--accent);
  text-decoration: none;
}

.seg-links a:hover {
  text-decoration: underline;
}
</style>
