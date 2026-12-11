<script setup lang="ts">
// Только для создателя: объявления всем пользователям
import { Trash2 } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import { api } from '@/api'
import { loadNews, type News } from '@/lib/news'
import { fmtDateTime } from '@/lib/dates'
import { useUi } from '@/stores/ui'

const ui = useUi()
const list = ref<News[]>([])
const title = ref('')
const body = ref('')
const busy = ref(false)
const load = async () => { list.value = await api('GET', '/api/admin/news') }
onMounted(load)
async function publish() {
  if (!title.value.trim()) return ui.toast('Введи заголовок')
  busy.value = true
  try {
    await api('POST', '/api/admin/news', { title: title.value.trim(), body: body.value.trim() })
    title.value = body.value = ''
    await load(); await loadNews()
    ui.toast('Опубликовано')
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
async function remove(id: number) {
  if (!confirm('Убрать объявление у всех?')) return
  await api('DELETE', `/api/admin/news/${id}`); await load(); await loadNews()
}
</script>

<template>
  <div class="form">
    <input v-model="title" class="area" maxlength="100" placeholder="Заголовок">
    <textarea v-model="body" class="area" rows="4" maxlength="1000" placeholder="Текст объявления" />
    <button class="btn primary block" :disabled="busy || !title.trim()" @click="publish">Опубликовать для всех</button>
  </div>
  <section v-if="list.length" class="fg">
    <h4>Опубликованные</h4>
    <div class="card">
      <div v-for="n in list" :key="n.id" class="row">
        <div class="txt"><b>{{ n.title }}</b><p>{{ n.body }}</p><small>{{ fmtDateTime(n.created_at) }}</small></div>
        <button class="clr" aria-label="Удалить" @click="remove(n.id)"><Trash2 :size="18" /></button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.form { display: flex; flex-direction: column; gap: .6rem; margin-top: .8rem; }
.txt p { font-size: .85rem; white-space: pre-line; overflow-wrap: anywhere; }
</style>
