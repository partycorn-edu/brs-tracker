<script setup lang="ts">
// Только для администратора: выдать временный пароль тому, кто забыл свой
import { Copy, DatabaseBackup, RefreshCw, UserRoundX, UsersRound } from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '@/api'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import FormGroup from '@/components/ui/FormGroup.vue'
import NumberField from '@/components/ui/NumberField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import AnnounceAdmin from '@/components/AnnounceAdmin.vue'
import { fmtSeen } from '@/lib/dates'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'

const ui = useUi()
const users = ref<{ id: number; login: string; role: string; last_seen: string | null }[]>([])
const auth = useAuth()
const days = ref<number | null>(90)
const tab = ref('people')
const q = ref('')
const openId = ref<number | null>(null)
const diag = ref<{ uptime_min: number; db_check: string; migration: string; disk_free_mb: number; last_push: string | null; counts: Record<string, number>; log: string[] } | null>(null)
const shown = computed(() => users.value.filter((u) => u.login.includes(q.value.trim().toLowerCase())))
async function updateSite() {
  if (!confirm('Обновить сайт до последней версии?')) return
  await api('POST', '/api/admin/update')
  ui.toast('Обновление запущено, через минуту сайт станет новым')
}
const loadDiag = async () => { diag.value = await api('GET', '/api/admin/diag') }
watch(tab, (t) => { if (t === 'server') loadDiag() })
const load = async () => { users.value = await api('GET', '/api/admin/users') }
async function role(id: number) { await api('POST', `/api/admin/users/${id}/role`); await load() }
async function remove(id: number, login: string) {
  if (!confirm(`Удалить ${login} со всеми данными?`)) return
  await api('DELETE', `/api/admin/users/${id}`); await load()
}
async function cleanup(inactive: boolean) {
  const url = `/api/admin/cleanup?days=${days.value ?? 90}&empty=${!inactive}&inactive=${inactive}`
  const { logins } = await api<{ logins: string[] }>('POST', url)
  if (!logins.length) return ui.toast('Удалять некого')
  if (!confirm(`Удалить (${logins.length}): ${logins.join(', ')}?`)) return
  await api('POST', url + '&dry=false'); await load()
}
const issued = ref<{ login: string; password: string } | null>(null)

onMounted(load)
async function reset(u: { id: number; login: string }) {
  if (!confirm(`Выдать временный пароль для ${u.login}? Старый перестанет работать.`)) return
  issued.value = await api('POST', `/api/admin/users/${u.id}/reset`)
}
const copy = () => navigator.clipboard?.writeText(issued.value!.password).then(() => ui.toast('Скопировано'))
</script>

<template>
  <BottomSheet title="Админка" @close="ui.close()">
    <template #right><button class="tx" @click="ui.close()">Готово</button></template>
    <div v-if="issued" class="issued">
      <small>Временный пароль для {{ issued.login }}</small>
      <b>{{ issued.password }}</b>
      <button class="btn block" @click="copy"><Copy :size="16" />Скопировать</button>
      <small>Отправь его человеку. Он войдёт и сменит пароль в Настройках.</small>
    </div>
    <Segmented v-if="auth.user?.owner" v-model="tab" class="tabs" :options="[{ value: 'people', label: 'Люди' }, { value: 'news', label: 'Объявления' }, { value: 'server', label: 'Сервер' }]" />
    <template v-if="tab === 'people'">
      <input v-model="q" class="find" maxlength="64" :placeholder="`Поиск среди ${users.length}`">
      <div class="card">
        <div v-for="u in shown" :key="u.id">
          <button class="row tap who" @click="openId = openId === u.id ? null : u.id">
            <i class="ava">{{ u.login[0]?.toUpperCase() }}</i>
            <span class="txt"><span class="lb">{{ u.login }}</span><small class="muted">{{ fmtSeen(u.last_seen) }}</small></span>
            <span v-if="u.role !== 'user'" class="chip" :class="u.role === 'owner' ? 'warn' : 'ok'">{{ u.role === 'owner' ? 'создатель' : 'админ' }}</span>
          </button>
          <div v-if="openId === u.id" class="acts">
            <button class="btn" @click="reset(u)">Выдать пароль</button>
            <template v-if="auth.user?.owner && u.role !== 'owner'">
              <button class="btn" @click="role(u.id)">{{ u.role === 'admin' ? 'Снять админа' : 'Сделать админом' }}</button>
              <button class="btn danger" @click="remove(u.id, u.login)">Удалить</button>
            </template>
          </div>
        </div>
      </div>
    </template>
    <AnnounceAdmin v-else-if="tab === 'news'" />
    <template v-else>
      <FormGroup v-if="diag" title="Состояние">
        <div class="row"><span class="lb">База</span><span class="chip end" :class="diag.db_check === 'ok' ? 'ok' : 'bad'">{{ diag.db_check === 'ok' ? 'в порядке' : diag.db_check }}</span></div>
        <div class="row"><span class="lb">Работает без перезапуска</span><b class="end">{{ Math.floor(diag.uptime_min / 60) }} ч {{ diag.uptime_min % 60 }} мин</b></div>
        <div class="row"><span class="lb">Свободно на диске</span><b class="end">{{ diag.disk_free_mb }} МБ</b></div>
        <div class="row"><span class="lb">Последнее уведомление (UTC)</span><b class="end">{{ diag.last_push?.slice(0, 16) ?? 'не было' }}</b></div>
        <div class="row"><span class="lb">Миграция</span><b class="end">{{ diag.migration }}</b></div>
        <div class="row"><small class="muted">Людей {{ diag.counts.users }}, дисциплин {{ diag.counts.subjects }}, КМ {{ diag.counts.kms }}, задач {{ diag.counts.tasks }}, устройств {{ diag.counts.push_subs }}</small></div>
      </FormGroup>
      <FormGroup v-if="diag" title="Предупреждения и ошибки">
        <pre class="log">{{ diag.log.length ? diag.log.join('\n') : 'С запуска сервера ошибок не было' }}</pre>
      </FormGroup>
      <button class="btn block" @click="loadDiag">Обновить</button>
    <FormGroup title="Очистка аккаунтов" hint="Перед удалением покажу список и спрошу подтверждение.">
      <button class="row tap act" @click="cleanup(false)"><span class="ico"><UserRoundX :size="18" /></span><span class="txt"><span class="lb">Удалить пустые</span><small>без дисциплин и задач, не заходили сутки</small></span></button>
      <NumberField v-model="days" label="Неактивны дольше" suffix="дн." />
      <button class="row tap act" @click="cleanup(true)"><span class="ico"><UsersRound :size="18" /></span><span class="txt"><span class="lb">Удалить неактивные</span><small>не заходили дольше указанного срока</small></span></button>
    </FormGroup>
    <FormGroup title="Сайт" hint="Обновит приложение до последней версии. Занимает около минуты, сайт в это время может быть недоступен.">
      <button class="row tap act" @click="updateSite"><span class="ico safe"><RefreshCw :size="18" /></span><span class="txt"><span class="lb">Обновить сайт</span></span></button>
    </FormGroup>
    <FormGroup title="Резервная копия">
      <a class="row tap act" href="/api/admin/backup" download><span class="ico safe"><DatabaseBackup :size="18" /></span><span class="txt"><span class="lb">Скачать бэкап базы</span></span></a>
    </FormGroup>
    </template>
  </BottomSheet>
</template>

<style scoped>
.act { width: 100%; text-align: left; color: inherit; text-decoration: none; }
.ico { flex: none; width: 2.3rem; height: 2.3rem; display: grid; place-items: center; border-radius: .7rem; color: var(--danger); background: color-mix(in srgb, var(--danger) 13%, transparent); }
.ico.safe { color: var(--primary); background: color-mix(in srgb, var(--primary) 14%, transparent); }
.tabs, .find { margin-top: .8rem; } .find { width: 100%; margin-bottom: .6rem; padding: .75rem 1rem; background: var(--surface); border: 1px solid var(--line); border-radius: .9rem; color: var(--fg); font: inherit; font-size: 16px; }
.who { width: 100%; text-align: left; border-top: 1px solid var(--line); }
.ava { width: 2.2rem; height: 2.2rem; flex: none; border-radius: 50%; display: grid; place-items: center; background: var(--surface-3); font-style: normal; font-weight: 700; }
.acts { display: flex; flex-wrap: wrap; gap: .5rem; padding: 0 1rem .8rem; }
.end { margin-left: auto; }
.log { margin: 0; padding: .8rem 1rem; max-height: 14rem; overflow: auto; font-size: .72rem; white-space: pre-wrap; word-break: break-word; }
.issued { margin-top: 1rem; padding: 1rem; background: var(--surface); border: 1px solid var(--primary); border-radius: 1rem; display: flex; flex-direction: column; gap: .5rem; text-align: center; }
.issued b { font-size: 1.8rem; letter-spacing: .08em; user-select: text; -webkit-user-select: text; }
</style>
