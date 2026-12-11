<script setup lang="ts">
// Предупреждение о завале: сколько сроков в каждый из ближайших 7 дней. Закрывается до следующей недели
import { X } from 'lucide-vue-next'
import { computed } from 'vue'
import { addDays, parse, today } from '@/lib/dates'
import { buildItems, EV_DEFAULTS } from '@/lib/events'
import { persisted } from '@/lib/persist'
import { useData } from '@/stores/data'

const data = useData()
const hidden = persisted('brs.crowd', { week: '' })
const week = addDays(today(), -((parse(today()).getDay() + 6) % 7))
const days = computed(() => {
  const open = buildItems(data.subjects, data.kms, data.tasks, EV_DEFAULTS).filter((e) => e.state === 'open')
  return Array.from({ length: 7 }, (_, i) => {
    const d = addDays(today(), i + 1)
    return { d, wd: parse(d).toLocaleDateString('ru', { weekday: 'short' }), n: open.filter((e) => e.due === d).length }
  })
})
const total = computed(() => days.value.reduce((s, x) => s + x.n, 0))
const max = computed(() => Math.max(1, ...days.value.map((x) => x.n)))
const word = computed(() => ({ one: 'срок', few: 'срока' } as Record<string, string>)[new Intl.PluralRules('ru').select(total.value)] ?? 'сроков')
</script>

<template>
  <aside v-if="total >= 4 && hidden.week !== week" class="crowd">
    <header>
      <div><b>Впереди завал</b><p>{{ total }} {{ word }} за 7 дней. Начни что-то заранее.</p></div>
      <button aria-label="Скрыть до следующей недели" @click="hidden.week = week"><X :size="18" /></button>
    </header>
    <ol>
      <li v-for="x in days" :key="x.d" :class="{ zero: !x.n }">
        <span class="n">{{ x.n || '' }}</span><span class="col"><i :style="{ height: x.n ? (x.n / max) * 100 + '%' : '3px' }" /></span><small>{{ x.wd }}</small>
      </li>
    </ol>
  </aside>
</template>

<style scoped>
.crowd { margin-bottom: .8rem; padding: .85rem 1rem .6rem; border-radius: 1.1rem; background: color-mix(in srgb, var(--warn) var(--tint), var(--surface)); }
header { display: flex; align-items: flex-start; justify-content: space-between; gap: .6rem; }
header b { font-size: 1.1rem; } header p { font-size: .82rem; color: var(--muted); }
header button { padding: .35rem; margin: -.2rem -.35rem 0 0; color: var(--muted); }
ol { display: grid; grid-template-columns: repeat(7, 1fr); gap: .35rem; margin: .5rem 0 0; padding: 0; list-style: none; text-align: center; }
li { display: flex; flex-direction: column; align-items: center; }
.n { height: 1rem; font-size: .72rem; font-weight: 700; }
.col { display: flex; align-items: flex-end; width: 100%; height: 2.2rem; }
i { display: block; width: 100%; border-radius: .3rem; background: var(--warn); }
.zero i { background: var(--surface-3); }
</style>
