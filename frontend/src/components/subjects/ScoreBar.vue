<script setup lang="ts">
// Шкала БРС: набранные баллы по частям, серая зона (сколько ещё можно получить за КМ) и пороги цели
import { computed } from 'vue'
import { COLORS, GOAL_LABEL, CFG, TOTAL } from '@/config'
import type { Stats } from '@/lib/calc'
import type { Subject } from '@/types'

const p = defineProps<{ subject: Subject; stats: Stats; mini?: boolean }>()
const pct = (v: number) => Math.max(0, Math.min(100, (v / TOTAL) * 100))

const segs = computed(() => {
  const { parts } = p.stats
  return [
    { key: 'att', color: COLORS.att, v: parts.att },
    { key: 'ctl', color: COLORS.ctl, v: parts.ctl },
    { key: 'exam', color: COLORS.exam, v: parts.exam },
    { key: 'ach', color: COLORS.ach, v: parts.ach },
    { key: 'bonus', color: COLORS.bonus, v: parts.bonus },
    { key: 'potential', color: COLORS.potential, v: Math.min(p.stats.potential, TOTAL - p.stats.now) },
  ].filter((s) => s.v > 0)
})
// для цели «4 или 5» рисуем две отметки
const ticks = computed(() =>
  p.subject.goal === '45'
    ? [{ v: CFG.thr['4'], label: '4' }, { v: CFG.thr['5'], label: '5' }]
    : [{ v: p.stats.thr, label: GOAL_LABEL[p.subject.goal] }],
)
</script>

<template>
  <div class="sb" :class="{ mini }">
    <div class="track"><i v-for="s in segs" :key="s.key" :style="{ width: pct(s.v) + '%', background: s.color }" /></div>
    <b v-for="t in ticks" :key="t.label" class="tick" :style="{ left: pct(t.v) + '%' }"><span v-if="!mini">{{ t.label }}</span></b>
  </div>
</template>

<style scoped>
.sb { position: relative; padding-top: 1.5rem; width: 100%; }
.track { display: flex; height: 1.6rem; border-radius: .8rem; overflow: hidden; background: var(--surface-3); }
.track i { display: block; height: 100%; }
.track i + i { box-shadow: inset 1px 0 var(--surface); }
.tick { position: absolute; top: 1.1rem; bottom: -.25rem; width: 2px; margin-left: -1px; background: var(--fg); border-radius: 1px; }
.tick span { position: absolute; bottom: 100%; left: 50%; transform: translateX(-50%); font-size: .75rem; font-weight: 700; margin-bottom: .1rem; white-space: nowrap; }
.mini { padding-top: 0; }
.mini .track { height: .5rem; border-radius: .25rem; }
.mini .tick { top: -.2rem; bottom: -.2rem; width: 2px; }
</style>
