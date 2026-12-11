import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, ApiError } from '@/api'
import { cached, forget, save, sync } from '@/lib/offline'
import { LATEST } from '@/changelog'
import type { User } from '@/types'

export const useAuth = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const checked = ref(false)

  async function check() {
    try {
      const u = await api<User>('GET', '/api/auth/me')
      if (cached<User | null>('brs.user', null)?.login !== u.login) forget() // чужие данные и очередь не нужны
      save('brs.user', u)
      user.value = u
    } catch (e) { user.value = e instanceof ApiError && e.status < 500 ? null : cached<User | null>('brs.user', null) } finally { checked.value = true }
  }
  const login = async (login: string, password: string) => { user.value = await api('POST', '/api/auth/login', { login, password }); if (cached<User | null>('brs.user', null)?.login !== user.value!.login) forget(); save('brs.user', user.value) }
  async function register(login: string, password: string, code: string) {
    user.value = await api('POST', '/api/auth/register', { login, password, code })
    await markSeen() // новичку «что нового» не нужно
  }
  async function logout() { if (sync.queue.length && !confirm('Есть неотправленные изменения, они пропадут. Выйти?')) return
    await api('POST', '/api/auth/logout'); forget(); user.value = null }
  /** Запоминаем на сервере, что человек видел последнюю версию, поэтому окно не вылезет на другом устройстве. */
  async function markSeen() {
    if (!user.value || user.value.seen_version === LATEST) return
    user.value.seen_version = LATEST
    await api('POST', '/api/auth/seen', { version: LATEST }).catch(() => {})
  }
  const changePassword = (old: string, pw: string) => api('POST', '/api/auth/password', { old, new: pw })
  return { user, checked, check, login, register, logout, markSeen, changePassword }
})
