<script setup lang="ts">
import { computed } from 'vue'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import { kmDue, r2 } from '@/lib/calc'
import { addDays, fmtShort, parse } from '@/lib/dates'
import { useData } from '@/stores/data'
import { useUi } from '@/stores/ui'

const data = useData()
const ui = useUi()
const slides = computed(() => {
  const list = data.statsList
  const done = data.kms.filter((k) => k.status === 'done').length
  const closed = list.filter((e) => e.stats.secured).length
  const weeks: Record<string, number> = {}
  for (const k of data.kms) {
    const d = kmDue(k)
    if (d) { const m = addDays(d, -((parse(d).getDay() + 6) % 7)); weeks[m] = (weeks[m] ?? 0) + 1 }
  }
  const hot = Object.entries(weeks).sort((a, b) => b[1] - a[1])[0]
  const top = [...list].sort((a, b) => b.stats.now - a.stats.now)[0]
  const share = list.length ? closed / list.length : 0
  return [
    { a: 'Твой семестр в цифрах', b: '🎓', c: 'Листай вбок' },
    { a: 'Ты сдал', b: done, c: `КМ из ${data.kms.length}` },
    { a: 'И набрал', b: r2(list.reduce((s, e) => s + e.stats.now, 0)), c: 'баллов по всем дисциплинам' },
    ...(top ? [{ a: 'Любимчик семестра', b: r2(top.stats.now), c: top.subject.name }] : []),
    ...(hot ? [{ a: 'Самая жаркая неделя', b: hot[1], c: `сроков с ${fmtShort(hot[0])}. Выжил!` }] : []),
    { a: 'Задач вычеркнуто', b: data.tasks.filter((t) => t.done).length, c: 'и каждая была приятной' },
    { a: 'Твой титул', b: share === 1 ? '👑' : share >= 0.5 ? '🔥' : '🌱', c: share === 1 ? 'Повелитель сессии' : share >= 0.5 ? 'Почти на финише' : 'Всё ещё впереди' },
  ]
})
</script>

<template>
  <BottomSheet title="Итоги семестра" @close="ui.close()">
    <template #right><button class="tx" @click="ui.close()">Готово</button></template>
    <div class="reel">
      <article v-for="(s, i) in slides" :key="i" :style="{ '--h': 220 + i * 47 }">
        <p>{{ s.a }}</p><b>{{ s.b }}</b><p>{{ s.c }}</p><small>{{ i + 1 }} / {{ slides.length }}</small>
      </article>
    </div>
  </BottomSheet>
</template>

<style scoped>
.reel { display: flex; gap: .8rem; overflow-x: auto; scroll-snap-type: x mandatory; margin-top: 1rem; }
article { flex: 0 0 100%; scroll-snap-align: center; scroll-snap-stop: always; min-height: 60vh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1rem; padding: 1.5rem; text-align: center; border-radius: 1.5rem; color: #fff; background: linear-gradient(160deg, hsl(var(--h) 70% 45%), hsl(calc(var(--h) + 60) 70% 25%)); }
article p { font-size: 1.2rem; font-weight: 700; } article b { font-size: 5rem; line-height: 1; } article small { opacity: .7; }
</style>
