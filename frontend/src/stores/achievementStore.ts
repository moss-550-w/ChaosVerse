import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

/**
 * 成就 / 学习旅程进度（design.md 五 + 九）。
 * 基于 localStorage 持久化。五章线性解锁，每章对应一枚徽章。
 */

export interface Chapter {
  id: string
  title: string
  goal: string
  task: string
  badge: string
  /** 关联模块路由，供「前往实验」跳转 */
  route: string
}

/** 旅程章节定义（线性顺序） */
export const CHAPTERS: Chapter[] = [
  {
    id: 'butterfly',
    title: '蝴蝶效应',
    goal: '通过扰动粒子，看到轨迹分离，理解敏感依赖。',
    task: '使两个粒子在 200 步内距离 > 初始差的 500 倍。',
    badge: '🦋',
    route: '/attractor',
  },
  {
    id: 'infinite',
    title: '无限细节',
    goal: '探索曼德勃罗集，发现自相似，理解分形维度。',
    task: '框选一处边界，计算其盒计数维数。',
    badge: '🔬',
    route: '/fractal',
  },
  {
    id: 'order2chaos',
    title: '从有序到混沌',
    goal: '操作分岔图，亲眼见证倍周期分岔进入混沌。',
    task: '定位 Logistic 的周期 3 窗口（r≈3.83）。',
    badge: '📊',
    route: '/bifurcation',
  },
  {
    id: 'hidden',
    title: '隐藏的秩序',
    goal: '通过庞加莱映射寻找稳定岛，理解相空间结构。',
    task: '在截面上点击播种，观察其是否进入周期轨道。',
    badge: '📐',
    route: '/poincare',
  },
  {
    id: 'threebody',
    title: '宇宙级混沌：三体',
    goal: '介绍三体问题，进行微扰对比，发现混沌的宇宙尺度。',
    task: '运行微扰对比，观察两套星系的可预测性丧失。',
    badge: '🌌',
    route: '/threebody',
  },
]

const STORAGE_KEY = 'chaosverse_achievements'

export const useAchievementStore = defineStore('achievement', () => {
  /** 已解锁章节 id 集合 */
  const unlocked = ref<Set<string>>(new Set())

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (raw) unlocked.value = new Set(JSON.parse(raw))
    } catch (e) {
      console.warn('加载成就失败', e)
    }
  }

  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...unlocked.value]))
    } catch (e) {
      console.warn('保存成就失败', e)
    }
  }

  /** 解锁某章（完成任务后调用） */
  function unlock(id: string) {
    if (!unlocked.value.has(id)) {
      unlocked.value = new Set([...unlocked.value, id])
      save()
    }
  }

  function isUnlocked(id: string): boolean {
    return unlocked.value.has(id)
  }

  /** 某章是否可进入：第一章或前一章已解锁（线性解锁） */
  function isAccessible(id: string): boolean {
    const idx = CHAPTERS.findIndex((c) => c.id === id)
    if (idx <= 0) return true
    return unlocked.value.has(CHAPTERS[idx - 1].id)
  }

  const unlockedCount = computed(() => unlocked.value.size)

  load()

  return { unlocked, unlock, isUnlocked, isAccessible, unlockedCount, CHAPTERS }
})
