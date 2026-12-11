<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import DoneButton from '@/components/ui/DoneButton.vue'
import DateField from '@/components/ui/DateField.vue'
import DateTimeField from '@/components/ui/DateTimeField.vue'
import PrepFields from '@/components/ui/PrepFields.vue'
import FormGroup from '@/components/ui/FormGroup.vue'
import SelectField from '@/components/ui/SelectField.vue'
import TitleInput from '@/components/ui/TitleInput.vue'
import ToggleRow from '@/components/ui/ToggleRow.vue'
import { fmtDateTime } from '@/lib/dates'
import { taskBody, useData } from '@/stores/data'
import { useUi } from '@/stores/ui'
import type { Opt, TaskIn } from '@/types'

const p = defineProps<{ id?: number; subjectId?: number }>()
const data = useData()
const ui = useUi()
const old = data.tasks.find((t) => t.id === p.id)
const form = reactive<TaskIn>(
  old ? taskBody(old)
    : { subject_id: p.subjectId ?? null, km_id: null, title: '', start: null, deadline: null, done: false, star: false, note: '', prep: 'auto', lead: null, remind_at: null },
)

const subjectOpts = computed<Opt[]>(() => [{ value: null, label: 'Без дисциплины' }, ...data.subjects.map((s) => ({ value: s.id, label: s.name }))])
// КМ показываем только выбранной дисциплины, а без неё все с группами
const kmOpts = computed<Opt[]>(() => [
  { value: null, label: 'Без КМ' },
  ...data.kms
    .filter((k) => form.subject_id === null || k.subject_id === form.subject_id)
    .map((k) => ({ value: k.id, label: k.title, group: form.subject_id === null ? data.subjects.find((s) => s.id === k.subject_id)?.name : undefined })),
])
const setSubject = (v: string | number | null) => {
  form.subject_id = v as number | null
  const km = data.kms.find((k) => k.id === form.km_id)
  if (km && km.subject_id !== form.subject_id) form.km_id = null
}
const setKm = (v: string | number | null) => {
  form.km_id = v as number | null
  const km = data.kms.find((k) => k.id === v)
  if (km) form.subject_id = km.subject_id
}

const busy = ref(false)

async function save() {
  if (busy.value) return
  if (!form.title.trim()) return ui.toast('Введи название задачи')
  busy.value = true
  try {
    await data.saveTask({ ...form, title: form.title.trim() }, p.id)
    ui.close()
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
async function remove() {
  if (!confirm('Удалить задачу?')) return
  await data.removeTask(p.id!)
  ui.close()
}
</script>

<template>
  <BottomSheet :title="id ? 'Задача' : 'Новая задача'" @close="ui.close()">
    <template #left><button class="tx" @click="ui.close()">Отмена</button></template>
    <template #right><DoneButton :busy="busy" @click="save" /></template>
    <TitleInput v-model="form.title" placeholder="Название задачи" />
    <FormGroup><ToggleRow v-model="form.star" label="Важное" /></FormGroup>
    <FormGroup title="Привязка">
      <SelectField :model-value="form.subject_id" label="Дисциплина" :options="subjectOpts" @update:model-value="setSubject" />
      <SelectField :model-value="form.km_id" label="КМ" :options="kmOpts" @update:model-value="setKm" />
    </FormGroup>
    <FormGroup title="Сроки">
      <DateField v-model="form.start" label="Начать с" hint="необязательно" />
      <DateField v-model="form.deadline" label="Срок" />
    </FormGroup>
    <PrepFields v-model:prep="form.prep" v-model:lead="form.lead" />
    <FormGroup title="Напоминание" hint="Придёт уведомлением в это время. Уведомления включаются в настройках."><DateTimeField v-model="form.remind_at" label="Напомнить" /></FormGroup>
    <FormGroup title="Заметка"><textarea maxlength="5000" v-model="form.note" class="area" rows="3" placeholder="Заметка к задаче" /></FormGroup>
    <p v-if="old" class="info muted">Создана {{ fmtDateTime(old.created_at) }} · изменена {{ fmtDateTime(old.updated_at) }}</p>
    <button v-if="id" class="btn danger block del" @click="remove">Удалить задачу</button>
  </BottomSheet>
</template>

<style scoped>.del { margin-top: 1rem; } .info { margin-top: 1rem; font-size: .8rem; text-align: center; }</style>
