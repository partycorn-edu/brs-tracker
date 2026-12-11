import { defineStore } from 'pinia'
import { ref } from 'vue'

export type Tab = 'subjects' | 'tasks' | 'events'
export type SheetName = 'subject' | 'subjectForm' | 'kmForm' | 'taskForm' | 'picker' | 'settings' | 'eventsSettings' | 'notify' | 'whatsNew' | 'password' | 'users' | 'wrapped' | 'awards'
export interface Sheet { id: number; name: SheetName; props: Record<string, any>; leaving?: boolean }

/** Состояние интерфейса: вкладка, стопка шторок, уведомление. */
export const useUi = defineStore('ui', () => {
  const tab = ref<Tab>('subjects')
  const stack = ref<Sheet[]>([])
  const toastMsg = ref('')
  const awards = ref<{ icon: string; name: string; how: string }[]>([]) // очередь на показ
  const celebrate = (list: typeof awards.value) => { awards.value.push(...list) }
  let seq = 0
  let skip = 0
  let timer = 0

  // каждая шторка занимает запись в истории, поэтому «Назад» на телефоне закрывает именно её
  function open(name: SheetName, props: Record<string, any> = {}) {
    stack.value.push({ id: ++seq, name, props })
    history.pushState({ sheet: seq }, '')
  }
  /** Подменяет верхнюю шторку другой, не трогая историю (форма создания становится карточкой). */
  function replace(name: SheetName, props: Record<string, any> = {}) {
    stack.value.pop()
    stack.value.push({ id: ++seq, name, props })
    history.replaceState({ sheet: seq }, '')
  }
  /** Верхняя шторка уезжает вниз и только потом исчезает. */
  function drop() {
    const s = [...stack.value].reverse().find((x) => !x.leaving)
    if (!s) return false
    s.leaving = true
    window.setTimeout(() => { stack.value = stack.value.filter((x) => x.id !== s.id) }, 240)
    return true
  }
  function close() {
    if (!drop()) return
    skip++
    history.back()
  }
  window.addEventListener('popstate', () => {
    if (skip > 0) { skip--; return }
    drop()
  })

  function toast(msg: string) {
    toastMsg.value = msg
    clearTimeout(timer)
    timer = window.setTimeout(() => (toastMsg.value = ''), 3000)
  }
  return { tab, stack, toastMsg, awards, celebrate, open, replace, close, toast }
})
