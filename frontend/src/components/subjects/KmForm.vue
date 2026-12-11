<script setup lang="ts">
import { reactive, ref } from 'vue'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import DoneButton from '@/components/ui/DoneButton.vue'
import DateField from '@/components/ui/DateField.vue'
import FormGroup from '@/components/ui/FormGroup.vue'
import NumberField from '@/components/ui/NumberField.vue'
import PrepFields from '@/components/ui/PrepFields.vue'
import Segmented from '@/components/ui/Segmented.vue'
import TitleInput from '@/components/ui/TitleInput.vue'
import ToggleRow from '@/components/ui/ToggleRow.vue'
import { kmBody, useData } from '@/stores/data'
import { useUi } from '@/stores/ui'
import type { KmIn, KmStatus } from '@/types'

const p = defineProps<{ subjectId: number; id?: number }>()
const data = useData()
const ui = useUi()
const old = data.kms.find((k) => k.id === p.id)
const form = reactive<KmIn>(
  old ? kmBody(old)
    : { subject_id: p.subjectId, title: '', max_points: 10, min_points: 0, got: null, window_start: null, window_end: null, deadline: null, status: 'open', counts: true,
        prep: 'auto', lead: null,
        pos: Math.max(-1, ...data.kms.filter((k) => k.subject_id === p.subjectId).map((k) => k.pos)) + 1 },
)
const createTask = reactive({ on: false })
const statuses = [{ value: 'open', label: 'Не сдано' }, { value: 'wait', label: 'Проверка' }, { value: 'done', label: 'Сдано' }, { value: 'missed', label: 'Пропуск' }]

const busy = ref(false)

async function save() {
  if (busy.value) return
  if (!form.title.trim()) return ui.toast('Введи название КМ')
  const body: KmIn = { ...form, title: form.title.trim(), max_points: form.max_points || 0, min_points: form.min_points || 0 }
  // одна дата срока сдачи значит один день, перепутанные даты меняем местами
  if (!body.window_start) body.window_start = body.window_end
  if (!body.window_end) body.window_end = body.window_start
  if (body.window_start && body.window_end && body.window_end < body.window_start) [body.window_start, body.window_end] = [body.window_end, body.window_start]
  if (body.got !== null && body.status === 'open') body.status = 'done'
  busy.value = true
  try {
    await data.saveKm(body, p.id, { createTask: createTask.on })
    ui.close()
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
async function remove() {
  if (!confirm('Удалить КМ?')) return
  await data.removeKm(p.id!)
  ui.close()
}
</script>

<template>
  <BottomSheet :title="id ? 'Контрольное мероприятие' : 'Новое КМ'" @close="ui.close()">
    <template #left><button class="tx" @click="ui.close()">Отмена</button></template>
    <template #right><DoneButton :busy="busy" @click="save" /></template>
    <TitleInput v-model="form.title" placeholder="Название КМ" />
    <FormGroup title="Баллы">
      <NumberField v-model="form.max_points" label="Максимум" />
      <NumberField v-model="form.min_points" label="Проходной балл" hint="ниже него баллы не засчитываются" />
      <NumberField v-model="form.got" :label="form.status === 'wait' ? 'Ожидаю' : 'Получено'" :hint="form.status === 'wait' ? 'сколько должны поставить' : 'пусто, пока нет оценки'" />
    </FormGroup>
    <FormGroup title="Статус" hint="Проверка: работа сдана, оценки ещё нет."><Segmented :model-value="form.status" :options="statuses" @update:model-value="form.status = $event as KmStatus" /></FormGroup>
    <FormGroup title="Срок сдачи" hint="Когда работу можно сдать. Одна дата значит один день.">
      <DateField v-model="form.window_start" label="С" />
      <DateField v-model="form.window_end" label="По" />
    </FormGroup>
    <FormGroup title="Мой дедлайн" hint="Когда я сам хочу сдать работу.">
      <DateField v-model="form.deadline" label="Сдать до" />
    </FormGroup>
    <PrepFields v-model:prep="form.prep" v-model:lead="form.lead" />
    <FormGroup title="Допуск и задачи">
      <ToggleRow v-model="form.counts" label="Учитывать в допуске 75%" />
      <ToggleRow v-if="!id" v-model="createTask.on" label="Создать задачу" hint="один день в «Заданиях»: мой дедлайн или срок сдачи" />
    </FormGroup>
    <button v-if="id" class="btn danger block del" @click="remove">Удалить КМ</button>
  </BottomSheet>
</template>

<style scoped>.del { margin-top: 1.4rem; }</style>
