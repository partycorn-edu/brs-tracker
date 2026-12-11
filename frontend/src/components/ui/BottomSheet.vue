<script setup lang="ts">
// Шторка снизу: закрывается свайпом вниз, тапом по фону и кнопкой «Назад»
import { computed, ref } from 'vue'
import { useUi } from '@/stores/ui'

defineProps<{ title?: string }>()
const emit = defineEmits<{ close: [] }>()
const ui = useUi()
const z = 100 + ui.stack.length * 10
const me = ui.stack[ui.stack.length - 1] // эта шторка: она только что добавлена наверх
const out = computed(() => !!me?.leaving)
const sh = ref<HTMLElement | null>(null)
let y0: number | null = null
let dy = 0

function start(e: TouchEvent) {
  const t = e.target as HTMLElement
  const el = sh.value!
  if (t.closest('input,textarea,.nodrag')) return
  if (el.scrollTop > 0 && !t.closest('.sh-head')) return
  y0 = e.touches[0].clientY
  dy = 0
  el.style.transition = 'none'
}
function move(e: TouchEvent) {
  if (y0 === null) return
  dy = e.touches[0].clientY - y0
  sh.value!.style.transform = dy > 0 ? `translateY(${dy}px)` : ''
}
function end() {
  if (y0 === null) return
  const el = sh.value!
  el.style.transition = ''
  y0 = null
  if (dy > 110) emit('close')
  else el.style.transform = ''
  dy = 0
}
</script>

<template>
  <Teleport to="body">
    <div class="ov" :class="{ out }" :style="{ zIndex: z }">
      <div class="bd" @click="emit('close')" />
      <section ref="sh" class="sh" @touchstart.passive="start" @touchmove.passive="move" @touchend="end">
        <header class="sh-head">
          <div class="grab" />
          <div class="bar">
            <div class="side"><slot name="left" /></div>
            <h3>{{ title }}</h3>
            <div class="side right"><slot name="right" /></div>
          </div>
        </header>
        <div class="sh-body"><slot /></div>
      </section>
    </div>
  </Teleport>
</template>

<style scoped>
.ov { position: fixed; inset: 0; }
.ov.out { pointer-events: none; }
.ov.out .bd { opacity: 0; transition: opacity .22s; }
.ov.out .sh { transform: translateY(100%) !important; transition: transform .22s ease-in; }
.bd { position: absolute; inset: 0; background: var(--scrim); animation: fade .25s; }
.sh { position: absolute; left: 0; right: 0; bottom: 0; margin: auto; max-width: 32rem; max-height: 92dvh; overflow-y: auto; overscroll-behavior: contain; background: var(--sheet); border-radius: 1.4rem 1.4rem 0 0; transition: transform .25s; animation: up .28s cubic-bezier(.2, .8, .2, 1); border: 1px solid var(--line); border-bottom: 0; }
.sh-head { position: sticky; top: 0; z-index: 2; background: var(--sheet); padding: 0 .6rem .4rem; }
.grab { width: 2.6rem; height: .3rem; border-radius: .2rem; background: var(--surface-3); margin: .5rem auto .3rem; }
.bar { display: flex; align-items: center; justify-content: space-between; gap: .5rem; min-height: 2.6rem; }
.bar h3 { flex: 1; text-align: center; font-size: 1.05rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.side { min-width: 5rem; } .side.right { text-align: right; }
.sh-body { padding: 0 1rem calc(1.5rem + env(safe-area-inset-bottom)); }
@keyframes up { from { transform: translateY(100%); } }
@keyframes fade { from { opacity: 0; } }
</style>
