<script setup lang="ts">
import { ChevronDown, ChevronLeft, ChevronRight, Flag, SlidersHorizontal, X } from 'lucide-vue-next'
import { computed, reactive, ref } from 'vue'
import CrowdCard from '@/components/events/CrowdCard.vue'
import EventCard from '@/components/events/EventCard.vue'
import { addDays, fmtRel, fmtShort, today } from '@/lib/dates'
import { badge, buildItems, FIRST_COLLAPSED, section, SECTIONS, touches, type EvItem } from '@/lib/events'
import { useData } from '@/stores/data'
import { evPrefs as prefs } from '@/stores/evPrefs'
import { useUi } from '@/stores/ui'

const data = useData()
const ui = useUi()
const day = ref<string | null>(null) // выбранный день на ленте
const KINDS = [{ v: 'all', l: 'Всё' }, { v: 'km', l: 'КМ' }, { v: 'task', l: 'Задания' }] as const
const openState = reactive<Record<string, boolean>>({})

const all = computed(() => buildItems(data.subjects, data.kms, data.tasks, { ...prefs, subject: null }))
const items = computed(() => all.value.filter((e) => prefs.subject === null || e.subjectId === prefs.subject))
const subjectChips = computed(() => data.statsList.map((e) => ({ id: e.subject.id, name: e.subject.name, color: all.value.find((i) => i.subjectId === e.subject.id)?.color ?? '#6b7280' })))

// неделя с понедельника по воскресенье, листается стрелками и свайпом
const week = ref(0) // смещение в неделях от текущей
const monday = (d: string) => addDays(d, -((new Date(d + 'T00:00:00').getDay() + 6) % 7))
const weekStart = computed(() => addDays(monday(today()), week.value * 7))
const weekLabel = computed(() => `${fmtShort(weekStart.value)} – ${fmtShort(addDays(weekStart.value, 6))}`)
const days = computed(() =>
  Array.from({ length: 7 }, (_, i) => {
    const d = addDays(weekStart.value, i)
    const dt = new Date(d + 'T00:00:00')
    const colors = [...new Set(items.value.filter((e) => e.state === 'open' && touches(e, d)).map((e) => e.color))].slice(0, 3)
    return { d, n: dt.getDate(), wd: dt.toLocaleDateString('ru', { weekday: 'short' }), weekend: [0, 6].includes(dt.getDay()), colors, today: d === today(), past: d < today() }
  }),
)
const dir = ref('next') // направление анимации смены недели
function go(n: number) { dir.value = n > 0 ? 'next' : 'prev'; week.value += n; day.value = null }
let x0 = 0
const swipeStart = (e: TouchEvent) => { x0 = e.touches[0].clientX }
const swipeEnd = (e: TouchEvent) => { const dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 50) go(dx < 0 ? 1 : -1) }
const dayItems = computed(() => (day.value ? items.value.filter((e) => touches(e, day.value!)) : []))

const sections = computed(() =>
  SECTIONS.map((name, i) => ({ key: 's' + i, name, open: i < FIRST_COLLAPSED, items: items.value.filter((e) => section(e) === i) })).filter((s) => s.items.length),
)
// по дисциплинам: порядок важности, в свёрнутой строке виден ближайший срок и флажок
const groups = computed(() =>
  [...data.statsList.map((e) => ({ id: e.subject.id as number | null, name: e.subject.name })), { id: null, name: 'Без дисциплины' }]
    .map((g) => {
      const list = items.value.filter((e) => e.subjectId === g.id)
      const live = list.filter((e) => e.state === 'open')
      const next = live.find((e) => e.due) ?? null
      const flag = live.map((e) => e.flag).filter((f): f is string => !!f).sort()[0] ?? null
      return { key: 'g' + g.id, name: g.name, color: list[0]?.color ?? '#6b7280', open: prefs.subject !== null, items: list, next, flag }
    })
    .filter((g) => g.items.length),
)

const isOpen = (key: string, def: boolean) => openState[key] ?? def
const toggle = (key: string, def: boolean) => { openState[key] = !isOpen(key, def) }
const pickDay = (d: string) => { day.value = day.value === d ? null : d }
const pickSubject = (id: number | null) => { prefs.subject = prefs.subject === id ? null : id }
function open(e: EvItem) {
  if (e.kind === 'km') ui.open('kmForm', { subjectId: e.subjectId, id: e.id })
  else ui.open('taskForm', { id: e.id })
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <h1>События</h1>
      <button class="icon-btn" aria-label="Настройки" @click="ui.open('eventsSettings')"><SlidersHorizontal :size="20" /></button>
    </header>

    <div class="wk">
      <button class="icon-btn" aria-label="Предыдущая неделя" @click="go(-1)"><ChevronLeft :size="18" /></button>
      <button class="wl" :disabled="week === 0" @click="go(-week)">{{ week === 0 ? 'Эта неделя' : 'К сегодняшней' }}<small>{{ weekLabel }}</small></button>
      <button class="icon-btn" aria-label="Следующая неделя" @click="go(1)"><ChevronRight :size="18" /></button>
    </div>
    <div class="clip">
      <Transition :name="'wk-' + dir">
        <div :key="week" class="strip" @touchstart.passive="swipeStart" @touchend.passive="swipeEnd">
          <button v-for="x in days" :key="x.d" class="day" :class="{ on: day === x.d, today: x.today, we: x.weekend, past: x.past }" @click="pickDay(x.d)">
            <small>{{ x.wd }}</small><b>{{ x.n }}</b>
            <span class="dots"><i v-for="c in x.colors" :key="c" :style="{ background: c }" /></span>
          </button>
        </div>
      </Transition>
    </div>
    <div class="kinds">
      <button v-for="k in KINDS" :key="k.v" :class="{ on: prefs.kind === k.v }" @click="prefs.kind = k.v">{{ k.l }}</button>
    </div>

    <div class="chips">
      <button class="chip" :class="{ on: prefs.subject === null }" @click="prefs.subject = null">Все</button>
      <button v-for="s in subjectChips" :key="s.id" class="chip" :class="{ on: prefs.subject === s.id }" @click="pickSubject(s.id)">
        <i :style="{ background: s.color }" /><span>{{ s.name }}</span>
      </button>
    </div>

    <CrowdCard v-if="!day" />
    <template v-if="day">
      <div class="sel"><b>{{ fmtRel(day) }}</b><button @click="day = null"><X :size="16" />сбросить</button></div>
      <EventCard v-for="e in dayItems" :key="e.key" :item="e" :day="day" :flags="prefs.flags" show-subject @open="open(e)" />
      <p v-if="!dayItems.length" class="muted empty">В этот день ничего нет.</p>
    </template>

    <template v-else-if="prefs.group === 'time'">
      <section v-for="s in sections" :key="s.key">
        <button class="sec" @click="toggle(s.key, s.open)">
          <component :is="isOpen(s.key, s.open) ? ChevronDown : ChevronRight" :size="16" />{{ s.name }}<span class="cnt">{{ s.items.length }}</span>
        </button>
        <template v-if="isOpen(s.key, s.open)"><EventCard v-for="e in s.items" :key="e.key" :item="e" :flags="prefs.flags" show-subject @open="open(e)" /></template>
      </section>
    </template>

    <template v-else>
      <section v-for="g in groups" :key="g.key">
        <button class="sec grp" :style="{ '--c': g.color }" @click="toggle(g.key, g.open)">
          <component :is="isOpen(g.key, g.open) ? ChevronDown : ChevronRight" :size="16" />
          <i class="dot" /><span class="gn">{{ g.name }}</span>
          <span v-if="prefs.flags && g.flag" class="fg"><Flag :size="12" />{{ fmtRel(g.flag) }}</span>
          <span v-if="g.next" class="nx" :class="badge(g.next).tone">{{ badge(g.next).big }}</span>
          <span class="cnt">{{ g.items.length }}</span>
        </button>
        <template v-if="isOpen(g.key, g.open)"><EventCard v-for="e in g.items" :key="e.key" :item="e" :flags="prefs.flags" @open="open(e)" /></template>
      </section>
    </template>

    <p v-if="!items.length && !day" class="muted empty">Событий нет. Добавь КМ со сроками или задачи со сроком.</p>
  </div>
</template>

<style scoped>
.clip { overflow: hidden; }
.wk-next-enter-active, .wk-next-leave-active, .wk-prev-enter-active, .wk-prev-leave-active { transition: transform .28s cubic-bezier(.2, .8, .2, 1), opacity .28s; position: relative; }
.wk-next-enter-from, .wk-prev-leave-to { transform: translateX(40%); opacity: 0; }
.wk-next-leave-to, .wk-prev-enter-from { transform: translateX(-40%); opacity: 0; }
@media (prefers-reduced-motion: reduce) { .wk-next-enter-active, .wk-next-leave-active, .wk-prev-enter-active, .wk-prev-leave-active { transition: none; } }
.wk { display: flex; align-items: center; justify-content: space-between; gap: .5rem; margin-bottom: .5rem; }
.wk .icon-btn { width: 2.2rem; height: 2.2rem; }
.wl { flex: 1; display: flex; flex-direction: column; align-items: center; line-height: 1.2; font-weight: 600; font-size: .9rem; }
.wl:disabled { opacity: 1; color: var(--fg); } .wl:not(:disabled) { color: var(--primary); }
.strip { display: grid; grid-template-columns: repeat(7, 1fr); gap: .3rem; margin-bottom: .7rem; }
.kinds { display: flex; gap: .3rem; padding: .25rem; background: var(--surface-2); border-radius: .8rem; margin-bottom: .6rem; }
.kinds button { flex: 1; padding: .4rem; border-radius: .6rem; color: var(--muted); font-weight: 600; font-size: .85rem; }
.kinds button.on { background: var(--primary); color: var(--on-primary); }
.day { min-width: 0; display: flex; flex-direction: column; align-items: center; gap: .05rem; padding: .35rem 0 .3rem; border-radius: .8rem; background: var(--surface); border: 1px solid var(--line); }
.day small { text-transform: uppercase; font-size: .62rem; } .day b { font-size: 1.05rem; }
.day.we small { color: var(--muted); opacity: .75; }
.day.today { border-color: var(--primary); }
.day.past { opacity: .45; } .day.past b { color: var(--muted); }
.day.past.on { opacity: 1; background: var(--surface-3); border-color: var(--line); }
.day.on { background: var(--primary); border-color: var(--primary); } .day.on small, .day.on b { color: var(--on-primary); opacity: 1; }
.dots { display: flex; gap: 2px; height: .4rem; } .dots i { width: .35rem; height: .35rem; border-radius: 50%; }
.chips { display: flex; gap: .4rem; overflow-x: auto; margin: 0 -1rem .6rem; padding: 0 1rem .2rem; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chips .chip { flex: none; padding: .35rem .75rem; font-size: .82rem; max-width: 11rem; overflow: hidden; text-overflow: ellipsis; border: 1px solid transparent; }
.chips .chip span { overflow: hidden; text-overflow: ellipsis; }
.chips .chip i { width: .55rem; height: .55rem; border-radius: 50%; flex: none; }
.chips .chip.on { background: var(--primary); color: var(--on-primary); }
.sec { display: flex; align-items: center; gap: .35rem; width: 100%; padding: .55rem .2rem; font-size: .78rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .03em; }
.cnt { margin-left: auto; background: var(--surface-3); border-radius: 99px; padding: 0 .5rem; font-size: .72rem; }
.grp { text-transform: none; letter-spacing: 0; font-size: .92rem; color: var(--fg); background: var(--surface); border: 1px solid var(--line); border-radius: .8rem; padding: .6rem .7rem; margin-bottom: .4rem; }
.grp .dot { width: .65rem; height: .65rem; border-radius: 50%; background: var(--c); flex: none; }
.gn { flex: 1; min-width: 0; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.grp .cnt { margin-left: 0; }
.fg { display: inline-flex; align-items: center; gap: .2rem; font-size: .72rem; color: var(--warn); font-weight: 600; white-space: nowrap; }
.nx { font-size: .8rem; white-space: nowrap; } .nx.warn { color: var(--warn); } .nx.bad { color: var(--danger); } .nx.info { color: var(--primary); }
.sel { display: flex; align-items: center; justify-content: space-between; margin-bottom: .5rem; }
.sel button { display: inline-flex; align-items: center; gap: .2rem; color: var(--primary); font-size: .85rem; }
.empty { text-align: center; padding: 2rem 0; }
</style>
