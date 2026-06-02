<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAchievementStore } from '@/stores/achievementStore'

const router = useRouter()
const achievements = useAchievementStore()

function enter(route: string, accessible: boolean) {
  if (!accessible) return
  router.push(route)
}
</script>

<template>
  <div class="journey-view">
    <div class="topbar">
      <n-button text size="small" @click="router.push('/')">← 返回首页</n-button>
      <span class="topbar-title">混沌之旅 · 引导式学习路径</span>
      <span class="progress">{{ achievements.unlockedCount }} / {{ achievements.CHAPTERS.length }} 章已点亮</span>
    </div>

    <div class="chapters">
      <div
        v-for="(ch, i) in achievements.CHAPTERS"
        :key="ch.id"
        class="chapter"
        :class="{
          unlocked: achievements.isUnlocked(ch.id),
          locked: !achievements.isAccessible(ch.id),
        }"
        @click="enter(ch.route, achievements.isAccessible(ch.id))"
      >
        <div class="ch-badge">
          <span v-if="achievements.isUnlocked(ch.id)">{{ ch.badge }}</span>
          <span v-else-if="achievements.isAccessible(ch.id)">{{ i + 1 }}</span>
          <span v-else>🔒</span>
        </div>
        <div class="ch-body">
          <div class="ch-title">第 {{ i + 1 }} 章 · {{ ch.title }}</div>
          <div class="ch-goal">{{ ch.goal }}</div>
          <div class="ch-task">任务：{{ ch.task }}</div>
        </div>
        <div class="ch-status">
          <span v-if="achievements.isUnlocked(ch.id)" class="done">已点亮</span>
          <span v-else-if="achievements.isAccessible(ch.id)" class="go">前往 →</span>
          <span v-else class="lock-tip">完成上一章解锁</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.journey-view {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  background: var(--bg-panel);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.topbar-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  flex: 1;
}

.progress {
  font-size: 12px;
  color: var(--accent);
}

.chapters {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 760px;
  width: 100%;
  margin: 0 auto;
}

.chapter {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.chapter:hover:not(.locked) {
  border-color: var(--accent);
}

.chapter.unlocked {
  border-color: var(--success);
}

.chapter.locked {
  opacity: 0.45;
  cursor: not-allowed;
}

.ch-badge {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--bg-panel);
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}

.ch-body {
  flex: 1;
}

.ch-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.ch-goal {
  font-size: 12px;
  color: var(--text-secondary);
  margin: 4px 0;
}

.ch-task {
  font-size: 11px;
  color: var(--text-muted);
}

.ch-status {
  flex-shrink: 0;
  font-size: 12px;
}

.ch-status .done { color: var(--success); }
.ch-status .go { color: var(--accent); }
.ch-status .lock-tip { color: var(--text-muted); }
</style>
