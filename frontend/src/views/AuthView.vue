<script setup lang="ts">
import { LogIn, UserPlus } from 'lucide-vue-next'
import { ref } from 'vue'
import { useAuth } from '@/stores/auth'
import { useData } from '@/stores/data'

const auth = useAuth()
const data = useData()
const register = ref(false)
const login = ref('')
const password = ref('')
const code = ref('')
const busy = ref(false)
const forgot = ref(false)

async function submit() {
  busy.value = true
  try {
    if (register.value) await auth.register(login.value, password.value, code.value)
    else await auth.login(login.value, password.value)
    await data.load()
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
</script>

<template>
  <form class="page auth" @submit.prevent="submit">
    <h1>БРС</h1>
    <p class="muted">{{ register ? 'Создай аккаунт' : 'Войди, чтобы увидеть свои дисциплины' }}</p>
    <input v-model="login" maxlength="64" class="field" placeholder="Логин" autocapitalize="none" autocomplete="username">
    <input v-model="password" maxlength="128" class="field" type="password" placeholder="Пароль" :autocomplete="register ? 'new-password' : 'current-password'">
    <input v-if="register" v-model="code" maxlength="64" class="field" placeholder="Код приглашения">
    <button class="btn primary block" :disabled="busy"><component :is="register ? UserPlus : LogIn" :size="18" />{{ register ? 'Зарегистрироваться' : 'Войти' }}</button>
    <button v-if="!register" type="button" class="tx switch-mode" @click="forgot = !forgot">Забыли пароль?</button>
    <p v-if="forgot && !register" class="muted hint">Напиши администратору сайта. Он выдаст временный пароль, а ты сменишь его в Настройках, раздел «Аккаунт».</p>
    <button type="button" class="tx switch-mode" @click="register = !register">{{ register ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Регистрация' }}</button>
  </form>
</template>

<style scoped>
.auth { display: flex; flex-direction: column; gap: .8rem; padding-top: 5rem; }
.auth h1 { font-size: 2.4rem; }
.field { background: var(--surface); border: 1px solid var(--line); border-radius: .9rem; padding: .85rem 1rem; color: var(--fg); font: inherit; font-size: 16px; outline: none; }
.field:focus { border-color: var(--primary); }
.switch-mode { align-self: center; }
.hint { text-align: center; font-size: .88rem; }
</style>
