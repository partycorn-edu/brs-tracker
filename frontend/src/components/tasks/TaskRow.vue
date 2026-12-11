<script setup lang="ts">
// Строка задачи в стиле Microsoft To Do
import { Bell, Calendar, Check, StickyNote, Star } from 'lucide-vue-next'
import { computed } from 'vue'
import { daysFromToday, fmtRel } from '@/lib/dates'
import { taskBody, useData } from '@/stores/data'
import { useUi } from '@/stores/ui'
import type { Task } from '@/types'

const p = defineProps<{ task: Task }>()
const data = useData()
const ui = useUi()
const subject = computed(() => data.subjects.find((s) => s.id === p.task.subject_id))
const dueTone = computed(() => {
  if (!p.task.deadline || p.task.done) return ''
  const n = daysFromToday(p.task.deadline)
  return n < 0 ? 'bad' : n === 0 ? 'today' : ''
})
const remind = computed(() => {
  const r = p.task.remind_at
  if (!r || p.task.done) return ''
  return daysFromToday(r.slice(0, 10)) === 0 ? r.slice(11, 16) : `${fmtRel(r.slice(0, 10))}, ${r.slice(11, 16)}`
})
const toggleStar = () => data.saveTask({ ...taskBody(p.task), star: !p.task.star }, p.task.id)
</script>

<template>
  <div class="task" :class="{ done: task.done }">
    <button class="check" :aria-label="task.done ? 'Вернуть в работу' : 'Выполнено'" @click="data.toggleTask(task)"><Check v-if="task.done" :size="15" :stroke-width="3" /></button>
    <div class="body" @click="ui.open('taskForm', { id: task.id })">
      <b>{{ task.title }}</b>
      <small>
        <span v-if="subject">{{ subject.name }}</span>
        <span v-if="task.deadline" class="due" :class="dueTone"><Calendar :size="13" />{{ fmtRel(task.deadline) }}</span>
        <span v-if="remind" class="due"><Bell :size="13" />{{ remind }}</span>
        <StickyNote v-if="task.note" :size="13" />
      </small>
    </div>
    <button class="star" :class="{ on: task.star }" :aria-label="'Важное'" @click="toggleStar"><Star :size="22" /></button>
  </div>
</template>

<style scoped>
.task { display: flex; align-items: center; gap: .9rem; background: var(--surface); border-radius: .5rem; padding: .8rem .9rem; margin-bottom: .15rem; }
.check { width: 1.55rem; height: 1.55rem; border-radius: 50%; border: 2px solid var(--muted); flex: none; display: grid; place-items: center; color: var(--on-primary); }
.done .check { background: var(--primary); border-color: var(--primary); }
.body { flex: 1; min-width: 0; }
.body b { display: block; font-weight: 500; }
.done .body { opacity: .5; } .done .body b { text-decoration: line-through; }
small { display: flex; flex-wrap: wrap; align-items: center; gap: .2rem .7rem; margin-top: .15rem; }
.due { display: inline-flex; align-items: center; gap: .2rem; }
.due.bad { color: var(--danger); } .due.today { color: var(--primary); }
.star { color: var(--muted); padding: .2rem; }
.star.on { color: var(--primary); } .star.on :deep(svg) { fill: currentColor; }
</style>
