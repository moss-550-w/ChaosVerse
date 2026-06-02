import { ref } from 'vue'
import { defineStore } from 'pinia'

/**
 * 实验笔记记录类型。
 * design.md 四-3：用户在模块中的每次重要操作都追加到「今日实验记录」，可导出 Markdown。
 */
export type JournalKind = 'param' | 'particle' | 'perturb' | 'snapshot' | 'note'

export interface JournalEntry {
  id: number
  timestamp: number
  /** 所属模块，如 'attractor' */
  module: string
  kind: JournalKind
  /** 一句话描述本次操作 */
  text: string
}

const KIND_LABEL: Record<JournalKind, string> = {
  param: '调参',
  particle: '发射粒子',
  perturb: '注入扰动',
  snapshot: '保存快照',
  note: '笔记',
}

export const useJournalStore = defineStore('journal', () => {
  const entries = ref<JournalEntry[]>([])
  const nextId = ref(1)

  /** 追加一条记录 */
  function record(module: string, kind: JournalKind, text: string) {
    entries.value.push({
      id: nextId.value++,
      timestamp: Date.now(),
      module,
      kind,
      text,
    })
  }

  /** 清空当前记录 */
  function clear() {
    entries.value = []
    nextId.value = 1
  }

  /** 导出为 Markdown 文本 */
  function exportMarkdown(): string {
    const date = new Date().toLocaleDateString('zh-CN')
    const lines = [`# 混沌视界 · 实验记录（${date}）`, '']
    for (const e of entries.value) {
      const time = new Date(e.timestamp).toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      })
      lines.push(`- \`${time}\` **[${KIND_LABEL[e.kind]}]** ${e.text}`)
    }
    if (entries.value.length === 0) lines.push('_（暂无记录）_')
    return lines.join('\n')
  }

  return { entries, record, clear, exportMarkdown }
})
