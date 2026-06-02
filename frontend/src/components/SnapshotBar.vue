<script setup lang="ts">
import { ref, computed } from 'vue'
import { useMessage, useDialog } from '@/utils/naiveApi'
import { useExperimentStore } from '@/stores/experimentStore'
import { useSnapshotStore } from '@/stores/snapshotStore'
import type { Snapshot } from '@/stores/snapshotStore'
import { useJournalStore } from '@/stores/journalStore'
import type { SystemType } from '@/api/attractor'

const message = useMessage()
const dialog = useDialog()
const store = useExperimentStore()
const snapshotStore = useSnapshotStore()
const journal = useJournalStore()

const showComparison = ref(false)
const showJournal = ref(false)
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
      journal.record('attractor', 'snapshot', `保存快照「${name}」`)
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

// ---- 拖拽落位 ----
const dragId = ref<number | null>(null)
const dragOverIdx = ref<number | null>(null)

function onDragStart(snap: Snapshot) {
  dragId.value = snap.id
}

function onDrop(index: number) {
  const snap = snapshotStore.snapshots.find((s) => s.id === dragId.value)
  if (snap) {
    snapshotStore.setComparisonSlot(index, snap)
    showComparison.value = true
  }
  dragId.value = null
  dragOverIdx.value = null
}

// ---- 差异参数高亮 ----
/** 在所有已填充对比槽中出现过多个不同取值的参数键集合 */
const diffParamKeys = computed(() => {
  const filled = snapshotStore.comparisonSlots.filter((s): s is Snapshot => s !== null)
  if (filled.length < 2) return new Set<string>()
  const keys = new Set<string>()
  filled.forEach((s) => Object.keys(s.params).forEach((k) => keys.add(k)))
  const diff = new Set<string>()
  keys.forEach((k) => {
    const vals = filled.map((s) => s.params[k])
    if (new Set(vals).size > 1) diff.add(k)
  })
  // 系统不同也算差异
  if (new Set(filled.map((s) => s.system)).size > 1) diff.add('__system__')
  return diff
})


function formatTime(timestamp: number) {
  return new Date(timestamp).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** 导出实验记录为 Markdown 文件 */
function exportJournal() {
  if (journal.entries.length === 0) {
    message.warning('暂无实验记录')
    return
  }
  const md = journal.exportMarkdown()
  const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `chaosverse-journal-${new Date().toISOString().slice(0, 10)}.md`
  a.click()
  URL.revokeObjectURL(url)
  message.success('实验记录已导出')
}

const KIND_EMOJI: Record<string, string> = {
  param: '🎚️',
  particle: '✨',
  perturb: '🦋',
  snapshot: '📷',
  note: '📝',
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

      <n-button
        quaternary
        size="small"
        @click="showJournal = true"
      >
        <template #icon>
          <span>📒</span>
        </template>
        实验记录
        <span v-if="journal.entries.length" class="journal-badge">{{ journal.entries.length }}</span>
      </n-button>
    </div>

    <div class="bar-center">
      <div
        v-for="snap in snapshotStore.snapshots"
        :key="snap.id"
        class="snapshot-item"
        draggable="true"
        @click="loadSnapshot(snap)"
        @dragstart="onDragStart(snap)"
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
              :class="{ filled: slot !== null, dragover: dragOverIdx === idx }"
              @dragover.prevent="dragOverIdx = idx"
              @dragleave="dragOverIdx = null"
              @drop.prevent="onDrop(idx)"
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
                  <p :class="{ diff: diffParamKeys.has('__system__') }">系统: {{ slot.system }}</p>
                  <p
                    v-for="(v, k) in slot.params"
                    :key="k"
                    :class="{ diff: diffParamKeys.has(k as string) }"
                  >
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

    <!-- 实验记录抽屉 -->
    <n-drawer v-model:show="showJournal" placement="bottom" height="320">
      <n-drawer-content :native-scrollbar="false">
        <template #header>
          <div class="journal-header">
            <span>今日实验记录</span>
            <div class="journal-actions">
              <n-button size="tiny" @click="exportJournal">导出 Markdown</n-button>
              <n-button size="tiny" quaternary @click="journal.clear()">清空</n-button>
            </div>
          </div>
        </template>
        <div class="journal-list">
          <div v-if="journal.entries.length === 0" class="journal-empty">
            还没有记录。调参、发射粒子、注入扰动、保存快照都会自动记入。
          </div>
          <div
            v-for="e in [...journal.entries].reverse()"
            :key="e.id"
            class="journal-entry"
          >
            <span class="je-emoji">{{ KIND_EMOJI[e.kind] }}</span>
            <span class="je-time">{{ formatTime(e.timestamp) }}</span>
            <span class="je-text">{{ e.text }}</span>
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
  cursor: grab;
  transition: all 0.2s;
  flex-shrink: 0;
}

.snapshot-item:active {
  cursor: grabbing;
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

.comparison-slot.dragover {
  border-color: var(--accent-glow);
  background: rgba(88, 166, 255, 0.08);
}

.slot-content p.diff {
  color: var(--danger);
  font-weight: 600;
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

.journal-badge {
  display: inline-block;
  margin-left: 4px;
  padding: 0 5px;
  font-size: 10px;
  line-height: 16px;
  border-radius: 8px;
  background: var(--accent);
  color: #fff;
}

.journal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.journal-actions {
  display: flex;
  gap: 8px;
}

.journal-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.journal-empty {
  color: var(--text-muted);
  font-size: 13px;
  padding: 24px 0;
  text-align: center;
}

.journal-entry {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  border-radius: 6px;
  background: var(--bg-panel);
}

.je-emoji {
  font-size: 14px;
}

.je-time {
  font-size: 11px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.je-text {
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
