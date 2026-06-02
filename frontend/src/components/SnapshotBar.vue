<script setup lang="ts">
import { ref } from 'vue'
import { useMessage, useDialog } from 'naive-ui'
import { useExperimentStore } from '@/stores/experimentStore'
import { useSnapshotStore } from '@/stores/snapshotStore'
import type { SystemType } from '@/api/attractor'

const message = useMessage()
const dialog = useDialog()
const store = useExperimentStore()
const snapshotStore = useSnapshotStore()

const showComparison = ref(false)
const inputName = ref('')

function captureSnapshot() {
  dialog.create({
    title: '保存快照',
    content: '为这个实验快照起个名字：',
    positiveText: '保存',
    negativeText: '取消',
    closable: true,
    style: 'width: 420px',
    onPositiveClick: () => {
      const name = inputName.value || `快照 ${snapshotStore.snapshots.length + 1}`
      snapshotStore.createSnapshot(name, {
        system: store.activeSystem,
        params: { ...store.params },
        initial: [...store.defaultInitial],
        steps: store.steps,
        dt: store.dt,
        particles: store.particles.map((p) => ({
          initial: [...p.initial],
          color: p.color,
          alpha: p.alpha ?? 1,
        })),
      })
      inputName.value = ''
      message.success('快照已保存！')
    },
  })
}

function loadSnapshot(snapshot: any) {
  store.setSystem(
    snapshot.system as SystemType,
    { ...snapshot.params },
    [...snapshot.initial]
  )
  store.steps = snapshot.steps
  store.dt = snapshot.dt
  store.clearParticles()

  snapshot.particles.forEach((p: any) => {
    store.addParticle(p.initial, p.color as `#${string}`, p.alpha)
  })

  message.info('快照已加载')
}

function toggleComparison() {
  showComparison.value = !showComparison.value
}

function addToComparison(snapshot: any, index: number) {
  snapshotStore.setComparisonSlot(index, snapshot)
}

function removeFromComparison(index: number) {
  snapshotStore.setComparisonSlot(index, null)
}

function formatTime(timestamp: number) {
  return new Date(timestamp).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>

<template>
  <div class="snapshot-bar">
    <div class="bar-left">
      <n-button
        quaternary
        size="small"
        @click="captureSnapshot"
      >
        <template #icon>
          <span>📷</span>
        </template>
        保存快照
      </n-button>

      <n-button
        v-if="snapshotStore.snapshots.length > 0"
        quaternary
        size="small"
        @click="toggleComparison"
      >
        <template #icon>
          <span>⚖️</span>
        </template>
        对比台
      </n-button>
    </div>

    <div class="bar-center">
      <div
        v-for="snap in snapshotStore.snapshots"
        :key="snap.id"
        class="snapshot-item"
        @click="loadSnapshot(snap)"
      >
        <div class="snap-dot" />
        <span class="snap-name">{{ snap.name }}</span>
        <span class="snap-time">{{ formatTime(snap.timestamp) }}</span>
        <n-button
          text
          size="tiny"
          @click.stop="snapshotStore.removeSnapshot(snap.id)"
          style="margin-left: auto; opacity: 0.5"
        >
          ×
        </n-button>
      </div>
    </div>

    <!-- 对比台抽屉 -->
    <n-drawer v-model:show="showComparison" placement="bottom" height="320">
      <n-drawer-content title="对比台" :native-scrollbar="false">
        <div class="comparison-panel">
          <div class="slots-grid">
            <div
              v-for="(slot, idx) in snapshotStore.comparisonSlots"
              :key="idx"
              class="comparison-slot"
              :class="{ filled: slot !== null }"
            >
              <template v-if="slot">
                <div class="slot-header">
                  <span class="slot-title">{{ slot.name }}</span>
                  <n-button
                    text
                    size="tiny"
                    @click="removeFromComparison(idx)"
                  >
                    移除
                  </n-button>
                </div>
                <div class="slot-content">
                  <p>系统: {{ slot.system }}</p>
                  <p v-for="(v, k) in slot.params" :key="k">
                    {{ k }}: {{ v.toFixed(2) }}
                  </p>
                  <n-button
                    size="small"
                    @click="loadSnapshot(slot)"
                    style="margin-top: 8px"
                  >
                    加载
                  </n-button>
                </div>
              </template>
              <template v-else>
                <div class="slot-empty">
                  拖入快照<br />
                  <n-dropdown
                    trigger="click"
                    :options="snapshotStore.snapshots.map((s) => ({
                      label: s.name,
                      key: s.id,
                    }))"
                    @select="(id: number) => addToComparison(snapshotStore.snapshots.find((s) => s.id === id), idx)"
                  >
                    <n-button text size="small">选择快照</n-button>
                  </n-dropdown>
                </div>
              </template>
            </div>
          </div>
        </div>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<style scoped>
.snapshot-bar {
  display: flex;
  align-items: center;
  padding: 6px 16px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border);
  gap: 16px;
}

.bar-left {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.bar-center {
  display: flex;
  gap: 8px;
  flex: 1;
  overflow-x: auto;
  padding: 2px 0;
  scrollbar-width: none;
}

.bar-center::-webkit-scrollbar {
  display: none;
}

.snapshot-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: var(--bg-panel);
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.snapshot-item:hover {
  border-color: var(--accent);
  background: rgba(88, 166, 255, 0.1);
}

.snap-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
}

.snap-name {
  font-size: 12px;
  color: var(--text-primary);
  white-space: nowrap;
}

.snap-time {
  font-size: 10px;
  color: var(--text-muted);
  white-space: nowrap;
}

.comparison-panel {
  padding: 16px;
  height: 100%;
  overflow: auto;
}

.slots-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.comparison-slot {
  border: 2px dashed var(--border);
  border-radius: 12px;
  min-height: 200px;
  display: flex;
  flex-direction: column;
  transition: all 0.2s;
}

.comparison-slot.filled {
  border-style: solid;
  border-color: var(--accent);
}

.slot-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border-bottom: 1px solid var(--border);
}

.slot-title {
  font-weight: 600;
  color: var(--text-primary);
}

.slot-content {
  padding: 12px;
  flex: 1;
}

.slot-content p {
  margin: 4px 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.slot-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
  font-size: 13px;
  text-align: center;
  gap: 8px;
}
</style>
