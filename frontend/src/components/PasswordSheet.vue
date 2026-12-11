<script setup lang="ts">
import { ref } from 'vue'
import { api } from '@/api'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import DoneButton from '@/components/ui/DoneButton.vue'
import { useAuth } from '@/stores/auth'
import { useUi } from '@/stores/ui'

const auth = useAuth()
const ui = useUi()
const old = ref('')
const pw = ref('')
const busy = ref(false)

async function logoutOthers() {
  if (!confirm('Закрыть вход на всех остальных устройствах? Здесь останешься в аккаунте.')) return
  await api('POST', '/api/auth/logout-others')
  ui.toast('Другие устройства вышли')
}
async function save() {
  if (busy.value) return
  if (pw.value.length < 4) return ui.toast('Новый пароль короче 4 символов')
  busy.value = true
  try {
    await auth.changePassword(old.value, pw.value)
    ui.toast('Пароль изменён')
    ui.close()
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
</script>

<template>
  <BottomSheet title="Смена пароля" @close="ui.close()">
    <template #left><button class="tx" @click="ui.close()">Отмена</button></template>
    <template #right><DoneButton :busy="busy" @click="save" /></template>
    <p class="muted hint">Если вошёл по временному паролю от администратора, впиши его в первое поле. После смены пароля на других устройствах придётся войти заново.</p>
    <input v-model="old" maxlength="128" class="inp" type="password" placeholder="Текущий пароль" autocomplete="current-password">
    <input v-model="pw" maxlength="128" class="inp" type="password" placeholder="Новый пароль" autocomplete="new-password">
    <p class="muted hint">Не хочешь менять пароль, но нужно выйти на чужих устройствах?</p>
    <button type="button" class="btn block" @click="logoutOthers">Выйти на других устройствах</button>
  </BottomSheet>
</template>

<style scoped>
.hint { margin: 1rem .3rem .8rem; font-size: .85rem; }
.inp { display: block; width: 100%; margin-bottom: .6rem; background: var(--surface); border: 1px solid var(--line); border-radius: .9rem; padding: .85rem 1rem; color: var(--fg); font: inherit; font-size: 16px; outline: none; }
.inp:focus { border-color: var(--primary); }
</style>
