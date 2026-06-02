import { describe, it, expect, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useJournalStore } from '@/stores/journalStore'

describe('journalStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('record 追加记录并自增 id', () => {
    const j = useJournalStore()
    j.record('attractor', 'param', '改 ρ=28')
    j.record('attractor', 'perturb', '注入 Δ=1e-6')
    expect(j.entries).toHaveLength(2)
    expect(j.entries[0].id).toBe(1)
    expect(j.entries[1].id).toBe(2)
    expect(j.entries[0].kind).toBe('param')
  })

  it('clear 清空记录并重置 id', () => {
    const j = useJournalStore()
    j.record('attractor', 'note', 'x')
    j.clear()
    expect(j.entries).toHaveLength(0)
    j.record('attractor', 'note', 'y')
    expect(j.entries[0].id).toBe(1)
  })

  it('exportMarkdown 含标题与中文操作标签', () => {
    const j = useJournalStore()
    j.record('attractor', 'snapshot', '保存快照「实验1」')
    const md = j.exportMarkdown()
    expect(md).toContain('# 混沌视界 · 实验记录')
    expect(md).toContain('[保存快照]')
    expect(md).toContain('实验1')
  })

  it('无记录时导出占位文本', () => {
    const j = useJournalStore()
    expect(j.exportMarkdown()).toContain('暂无记录')
  })
})
