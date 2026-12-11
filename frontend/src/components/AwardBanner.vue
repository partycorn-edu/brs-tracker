<script setup lang="ts">
// Достижение выезжает сверху на всю ширину. Тап открывает список, свайп вверх убирает
import { computed, ref, watch } from 'vue'
import { useUi } from '@/stores/ui'

const ui = useUi()
const a = computed(() => ui.awards[0])
const run = ref(0) // новый ключ перезапускает анимацию для следующего в очереди
watch(a, (v) => { if (v) run.value++ })
const next = () => { ui.awards.shift() }
let y0 = 0
const end = (e: TouchEvent) => { if (y0 - e.changedTouches[0].clientY > 30) next() }
const open = () => { next(); ui.open('awards') }
</script>

<template>
  <Transition name="drop" mode="out-in">
    <button v-if="a" :key="run" class="aw" aria-live="polite" @click="open" @touchstart.passive="y0 = $event.touches[0].clientY" @touchend="end">
      <span class="in"><span class="ic">{{ a.icon }}</span><span class="tx2"><span>Новое достижение</span><b>{{ a.name }}</b><span>{{ a.how }}</span></span></span>
      <i class="time" @animationend="next" />
    </button>
  </Transition>
</template>

<style scoped>
.aw { position: fixed; top: 0; left: 0; right: 0; z-index: 600; overflow: hidden; padding: calc(env(safe-area-inset-top, 0px) + .9rem) 1rem 1.1rem; background: var(--primary); color: var(--on-primary); border-radius: 0 0 1.6rem 1.6rem; box-shadow: 0 10px 30px var(--shadow); text-align: left; }
.in { display: flex; align-items: center; gap: 1rem; max-width: 30rem; margin: 0 auto; }
.ic { flex: none; width: 3.8rem; height: 3.8rem; display: grid; place-items: center; font-size: 2.2rem; border-radius: 50%; background: #ffffff38; animation: pop .6s .2s cubic-bezier(.3, 1.8, .5, 1) backwards; }
.tx2 { display: flex; flex-direction: column; min-width: 0; font-size: .82rem; } .tx2 b { font-size: 1.2rem; line-height: 1.25; }
.time { position: absolute; left: 1.6rem; right: 1.6rem; bottom: .4rem; height: 3px; border-radius: 2px; background: currentColor; opacity: .45; transform-origin: left; animation: time 4.5s linear forwards; }
.drop-enter-active { transition: transform .5s cubic-bezier(.2, 1.25, .4, 1); } .drop-leave-active { transition: transform .22s ease-in; }
.drop-enter-from, .drop-leave-to { transform: translateY(-110%); }
@keyframes pop { from { transform: scale(0) rotate(-40deg); } }
@keyframes time { to { transform: scaleX(0); } }
@media (prefers-reduced-motion: reduce) { .drop-enter-active, .drop-leave-active { transition: none; } .ic { animation: none; } }
</style>
