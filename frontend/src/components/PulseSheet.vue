<script setup lang="ts">
import { KeyRound, LogIn, RefreshCw, Unlink } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api } from '@/api'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import FormGroup from '@/components/ui/FormGroup.vue'
import NumberField from '@/components/ui/NumberField.vue'
import ToggleRow from '@/components/ui/ToggleRow.vue'
import { r2 } from '@/lib/calc'
import { abbr } from '@/lib/names'
import { useData } from '@/stores/data'
import { useUi } from '@/stores/ui'
import type { PulseDiscipline, PulseState } from '@/types'

const ui = useUi()
const data = useData()
const st = reactive<PulseState>({ status: 'off', need_code: false, login: '', message: '', auto: true, scores: true, push_changes: true, every_min: 60, last_sync: null, subjects: 0, kms: 0, disciplines: [] })
const login = ref('')
const password = ref('')
const code = ref('')
const busy = ref(false)
const loaded = ref(false)
/** Код подтверждения: МИРЭА присылает его на почту после пароля. */
const needCode = computed(() => st.need_code || st.status === 'code')
const canSubmit = computed(() => (needCode.value ? code.value.trim().length >= 4 : login.value.trim().length >= 3 && password.value.length > 0))

onMounted(async () => {
  try {
    Object.assign(st, await api<PulseState>('GET', '/api/pulse'))
    login.value = st.login
  } catch { /* ошибку покажет уведомление */ }
  loaded.value = true
})

async function submit() {
  if (busy.value || !canSubmit.value) return
  busy.value = true
  try {
    const body = needCode.value
      ? { login: st.login || login.value.trim(), code: code.value.trim() }
      : { login: login.value.trim(), password: password.value }
    Object.assign(st, await api<PulseState>('POST', '/api/pulse/login', body))
    code.value = ''
    login.value = st.login || login.value
    if (st.status === 'ok') {
      password.value = ''
      ui.toast('Вход в Пульс выполнен')
      await sync()
    }
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}

async function sync() {
  busy.value = true
  try {
    const r = await api<{ changes: number; sent: number }>('POST', '/api/pulse/sync')
    Object.assign(st, await api<PulseState>('GET', '/api/pulse'))
    await data.load()
    ui.toast(r.changes ? `Обновлено оценок: ${r.changes}` : 'Баллы уже актуальны')
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}

async function unlink() {
  if (!confirm('Выйти из Пульса? Связанные дисциплины и баллы останутся, но обновления перестанут приходить.')) return
  try { Object.assign(st, await api<PulseState>('POST', '/api/pulse/unlink')) } catch { /* toast */ }
}

/** Что делать с дисциплиной Пульса: сама найти мою, не трогать или связать вручную. */
async function setLink(d: PulseDiscipline, event: Event) {
  const value = (event.target as HTMLSelectElement).value
  try {
    Object.assign(st, await api<PulseState>('POST', '/api/pulse/link', { id: d.id, link: value }))
    await data.load()
  } catch { /* ошибку покажет уведомление */ }
}

// настройки сохраняются сами, чуть погодя после последнего изменения
let timer = 0
watch(() => [st.auto, st.scores, st.push_changes, st.every_min], () => {
  if (!loaded.value || st.status !== 'ok') return
  clearTimeout(timer)
  timer = window.setTimeout(() => {
    api<PulseState>('PUT', '/api/pulse/prefs', {
      auto: st.auto, scores: st.scores, push_changes: st.push_changes, every_min: Math.max(15, st.every_min || 60),
    }).then((s) => Object.assign(st, s)).catch(() => {})
  }, 500)
})

const lastSync = computed(() => {
  if (!st.last_sync) return 'пока не было'
  // сервер отдаёт UTC без метки: без Z браузер прочитает его как местное время
  const iso = /Z|[+-]\d{2}:\d{2}$/.test(st.last_sync) ? st.last_sync : st.last_sync + 'Z'
  return new Date(iso).toLocaleString('ru', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
})
</script>

<template>
  <BottomSheet title="Пульс МИРЭА" @close="ui.close()">
    <template #right><button class="tx" @click="ui.close()">Готово</button></template>
    <p class="note">Дисциплины, баллы и работы СДО из Пульса обновляются сами.</p>

    <form v-if="st.status !== 'ok'" class="login" @submit.prevent="submit">
      <template v-if="!needCode">
        <input v-model="login" class="field" placeholder="Логин МИРЭА" autocapitalize="none" autocomplete="username" maxlength="64">
        <input v-model="password" class="field" type="password" placeholder="Пароль" autocomplete="current-password" maxlength="128">
      </template>
      <input v-else v-model="code" class="field" placeholder="Код с почты" inputmode="numeric" autocomplete="one-time-code" maxlength="32">
      <button class="btn primary block" :disabled="busy || !canSubmit">
        <component :is="needCode ? KeyRound : LogIn" :size="18" />
        {{ needCode ? 'Подтвердить вход' : 'Войти в Пульс' }}
      </button>
    </form>
    <p v-if="st.message" class="note" :class="{ bad: st.status === 'error' }">{{ st.message }}</p>
    <p v-if="st.status !== 'ok'" class="note muted">Пароль остаётся у МИРЭА: приложение хранит только сессию, поэтому вход не слетает.</p>

    <template v-if="st.status === 'ok'">
      <div class="card box">
        <div class="row"><span class="lb">Вход</span><b>{{ st.login }}</b></div>
        <div class="row"><span class="lb">Связано</span><b>{{ st.subjects }} дисциплин · {{ st.kms }} КМ</b></div>
        <div class="row"><span class="lb">Синхронизация</span><b>{{ lastSync }}</b></div>
      </div>
      <button class="btn primary block go" :disabled="busy" @click="sync">
        <RefreshCw :size="18" :class="{ spin: busy }" />{{ busy ? 'Обновляем…' : 'Синхронизировать сейчас' }}
      </button>

      <FormGroup v-if="st.disciplines.length" title="Дисциплины" hint="«Сама» — найдёт мою дисциплину или создаст новую. «Не трогать» — Пульс её не синхронизирует.">
        <div v-for="d in st.disciplines" :key="d.id" class="disc">
          <div class="dinfo">
            <span class="dn">{{ abbr(d.name) }}</span>
            <small>
              {{ d.kms ? `${d.kms} работ СДО` : 'без работ СДО' }}
              <template v-if="d.ctl > 0"> · тек. контроль {{ r2(d.ctl) }} б</template>
            </small>
          </div>
          <select class="dsel" :value="d.link" @change="setLink(d, $event)">
            <option value="auto">Сама</option>
            <option value="skip">Не трогать</option>
            <option v-for="s in data.subjects" :key="s.id" :value="String(s.id)">{{ abbr(s.name) }}</option>
          </select>
        </div>
      </FormGroup>

      <FormGroup title="Автоматически" hint="Проверяем Пульс по расписанию приложения, пока открыто приложение или работает сервер.">
        <ToggleRow v-model="st.auto" label="Обновлять само" />
        <NumberField v-model="st.every_min" label="Каждые" suffix="мин." hint="минимум 15" />
      </FormGroup>

      <FormGroup title="Что обновлять">
        <ToggleRow v-model="st.scores" label="Баллы дисциплин" hint="выключи, если вёл баллы руками" />
        <ToggleRow v-model="st.push_changes" label="Push при новой оценке" hint="когда проверяющий поставил балл" />
      </FormGroup>

      <button class="btn block out" @click="unlink"><Unlink :size="18" />Выйти из Пульса</button>
    </template>
  </BottomSheet>
</template>

<style scoped>
.note { margin: 1rem .3rem 0; font-size: .85rem; }
.note.bad { color: var(--danger); }
.note.muted { color: var(--muted); }
.login { display: flex; flex-direction: column; gap: .7rem; margin-top: 1rem; }
.field { background: var(--surface); border: 1px solid var(--line); border-radius: .9rem; padding: .85rem 1rem; color: var(--fg); font: inherit; font-size: 16px; outline: none; }
.field:focus { border-color: var(--primary); }
.box { margin-top: 1rem; padding: .3rem 1rem; }
.box b { margin-left: auto; font-weight: 600; text-align: right; }
.go { margin-top: 1rem; }
.go:disabled { opacity: .6; }
.out { margin-top: 1.2rem; color: var(--danger); }
.disc { display: flex; align-items: center; gap: .6rem; padding: .55rem 0; border-top: 1px solid var(--line); }
.disc:first-child { border-top: 0; }
.dinfo { min-width: 0; flex: 1; }
.dinfo .dn { display: block; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dinfo small { color: var(--muted); font-size: .78rem; }
.dsel { max-width: 45%; padding: .45rem .5rem; border: 1px solid var(--line); border-radius: .7rem; background: var(--surface); color: var(--fg); font: inherit; font-size: .85rem; outline: none; }
.dsel:focus { border-color: var(--primary); }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spin { animation: none; } }
</style>
