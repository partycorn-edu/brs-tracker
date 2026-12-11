<script setup lang="ts">
import ColorPick from '@/components/ui/ColorPick.vue'
import ToggleRow from '@/components/ui/ToggleRow.vue'
import { reactive, ref, watch } from 'vue'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import DoneButton from '@/components/ui/DoneButton.vue'
import FormGroup from '@/components/ui/FormGroup.vue'
import NumberField from '@/components/ui/NumberField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import TitleInput from '@/components/ui/TitleInput.vue'
import { CFG } from '@/config'
import { useData } from '@/stores/data'
import { useUi } from '@/stores/ui'
import type { SubjectIn } from '@/types'

const p = defineProps<{ id?: number }>()
const data = useData()
const ui = useUi()
const old = data.subjects.find((s) => s.id === p.id)
const form = reactive<SubjectIn>(
  old ? { name: old.name, kind: old.kind, goal: old.goal, att: old.att, ach: old.ach, exam: old.exam, exam_bonus: old.exam_bonus, need_all: old.need_all, color: old.color ?? '', muted: old.muted ?? false }
    : { name: '', kind: 'ЭКЗ', goal: '4', att: CFG.att, ach: 0, exam: null, exam_bonus: 0, need_all: false, color: '', muted: false },
)
const kinds = [{ value: 'ЭКЗ', label: 'Экзамен' }, { value: 'ЗД', label: 'Зачёт с оценкой' }, { value: 'ЗАЧ', label: 'Зачёт' }]
const goals = () => form.kind === 'ЗАЧ' ? [{ value: 'z', label: 'Зачтено' }] : [{ value: '3', label: '3' }, { value: '4', label: '4' }, { value: '5', label: '5' }, { value: '45', label: '4 или 5' }]
watch(() => form.kind, (k) => { if (k === 'ЗАЧ') form.goal = 'z'; else if (form.goal === 'z') form.goal = '4' })

const busy = ref(false)

async function save() {
  if (busy.value) return
  if (!form.name.trim()) return ui.toast('Введи название дисциплины')
  busy.value = true
  try {
    const s = await data.saveSubject({ ...form, name: form.name.trim() }, p.id)
    if (p.id) ui.close()
    else ui.replace('subject', { id: s.id }) // новая дисциплина сразу открывается
  } catch { /* ошибку покажет уведомление */ } finally { busy.value = false }
}
async function remove() {
  if (!confirm('Удалить дисциплину вместе с КМ и задачами?')) return
  await data.removeSubject(p.id!)
  ui.close() // форма
  ui.close() // карточка дисциплины
}
</script>

<template>
  <BottomSheet :title="id ? 'Дисциплина' : 'Новая дисциплина'" @close="ui.close()">
    <template #left><button class="tx" @click="ui.close()">Отмена</button></template>
    <template #right><DoneButton :busy="busy" @click="save" /></template>
    <TitleInput v-model="form.name" placeholder="Название дисциплины" />
    <FormGroup title="Форма контроля"><Segmented v-model="form.kind" :options="kinds" /></FormGroup>
    <FormGroup>
      <ToggleRow v-model="form.need_all" label="Сдавать все КМ" hint="не закрывать, пока есть несданные" />
      <ToggleRow v-model="form.muted" label="Не присылать уведомления" hint="сводки и вопросы про эту дисциплину молчат" />
    </FormGroup>
    <FormGroup title="Цвет"><ColorPick v-model="form.color" none /></FormGroup>
    <FormGroup title="Цель"><Segmented v-model="form.goal" :options="goals()" /></FormGroup>
    <FormGroup title="Набранные баллы">
      <NumberField v-model="form.att" label="Посещения" :suffix="`из ${CFG.att}`" />
      <NumberField v-model="form.ach" label="Достижения" :suffix="`до ${CFG.ach}`" />
      <NumberField v-model="form.exam" label="Семестровый контроль" hint="пусто, пока не сдан" :suffix="`из ${CFG.exam}`" />
      <NumberField v-model="form.exam_bonus" label="Дополнительно" hint="идеальный ответ" :suffix="`до ${CFG.bonus}`" />
    </FormGroup>
    <button v-if="id" class="btn danger block del" @click="remove">Удалить дисциплину</button>
  </BottomSheet>
</template>

<style scoped>.del { margin-top: 1.4rem; }</style>
