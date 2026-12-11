<script setup lang="ts">
import { computed } from 'vue'
import { kmDue } from '@/lib/calc'
import { daysFromToday, fmtDue } from '@/lib/dates'
import { useData } from '@/stores/data'
import { useUi } from '@/stores/ui'

const data = useData()
const ui = useUi()
// чем меньше вес, тем срочнее: дни до срока, минус бонус за баллы и отсутствие запаса
const best = computed(() => {
  const stats = new Map(data.statsList.map((e) => [e.subject.id, e]))
  const kms = data.kms.filter((k) => k.status === 'open' && k.got === null && kmDue(k) && !stats.get(k.subject_id)?.stats.secured)
    .map((k) => ({ title: k.title, due: kmDue(k)!, sub: stats.get(k.subject_id)?.subject.name, w: daysFromToday(kmDue(k)!) - k.max_points / 10 - (stats.get(k.subject_id)?.stats.hot ? 3 : 0), go: () => ui.open('kmForm', { subjectId: k.subject_id, id: k.id }) }))
  const tasks = data.tasks.filter((t) => !t.done && t.deadline && !t.km_id)
    .map((t) => ({ title: t.title, due: t.deadline!, sub: stats.get(t.subject_id!)?.subject.name, w: daysFromToday(t.deadline!) - (t.star ? 3 : 0), go: () => ui.open('taskForm', { id: t.id }) }))
  return [...kms, ...tasks].filter((x) => daysFromToday(x.due) >= -7).sort((a, b) => a.w - b.w)[0]
})
</script>

<template>
  <button v-if="best" class="card now" @click="best.go">
    <small class="muted">Что делать сейчас</small>
    <b>{{ best.title }}</b>
    <small>{{ best.sub }}, {{ daysFromToday(best.due) < 0 ? 'просрочено' : 'срок ' + fmtDue(best.due) }}</small>
  </button>
</template>

<style scoped>.now { display: flex; flex-direction: column; gap: .2rem; width: 100%; text-align: left; padding: .8rem 1rem; margin-bottom: 1rem; border-color: var(--primary); } b { font-size: 1.1rem; }</style>
