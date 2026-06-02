import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { SystemType } from '@/api/attractor'

export interface Snapshot {
  id: number
  name: string
  timestamp: number
  thumbnail?: string
  system: SystemType
  params: Record<string, number>
  initial: number[]
  steps: number
  dt: number
  particles: Array<{
    initial: number[]
    color: string
    alpha: number
  }>
}

export const useSnapshotStore = defineStore('snapshot', () => {
  const snapshots = ref<Snapshot[]>([])
  const nextSnapshotId = ref(1)
  const comparisonSlots = ref<(Snapshot | null)[]>([null, null, null, null])

  function createSnapshot(name: string, data: Omit<Snapshot, "id" | "timestamp" | "name">): Snapshot {
    const snapshot: Snapshot = {
      id: nextSnapshotId.value++,
      name,
      timestamp: Date.now(),
      ...data,
    }
    snapshots.value.unshift(snapshot)
    saveToLocalStorage()
    return snapshot
  }

  function removeSnapshot(id: number) {
    snapshots.value = snapshots.value.filter((s) => s.id !== id)
    comparisonSlots.value = comparisonSlots.value.map((s) =>
      s && s.id === id ? null : s
    )
    saveToLocalStorage()
  }

  function setComparisonSlot(index: number, snapshot: Snapshot | null) {
    if (index >= 0 && index < 4) {
      comparisonSlots.value[index] = snapshot
    }
  }

  function clearComparison() {
    comparisonSlots.value = [null, null, null, null]
  }

  function getComparisonSlotsCount() {
    return comparisonSlots.value.filter((s) => s !== null).length
  }

  function loadFromLocalStorage() {
    try {
      const data = localStorage.getItem('chaosverse_snapshots')
      if (data) {
        const parsed = JSON.parse(data)
        snapshots.value = parsed.snapshots || []
        nextSnapshotId.value = parsed.nextId || 1
      }
    } catch (e) {
      console.warn('Failed to load snapshots from localStorage', e)
    }
  }

  function saveToLocalStorage() {
    try {
      localStorage.setItem(
        'chaosverse_snapshots',
        JSON.stringify({
          snapshots: snapshots.value,
          nextId: nextSnapshotId.value,
        })
      )
    } catch (e) {
      console.warn('Failed to save snapshots to localStorage', e)
    }
  }

  loadFromLocalStorage()

  return {
    snapshots,
    comparisonSlots,
    createSnapshot,
    removeSnapshot,
    setComparisonSlot,
    clearComparison,
    getComparisonSlotsCount,
  }
})
