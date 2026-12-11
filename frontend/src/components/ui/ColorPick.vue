<script setup lang="ts">
// Пустое значение: цвет по умолчанию. none: всегда без цвета. Остальное: палитра или свой цвет
import { computed } from 'vue'
import { SUBJECT_COLORS } from '@/config'

defineProps<{ none?: boolean }>()
const model = defineModel<string>({ required: true })
const custom = computed(() => /^#[0-9a-fA-F]{6}$/.test(model.value) && !SUBJECT_COLORS.includes(model.value))
const own = computed(() => (custom.value ? model.value : '#4f8cff'))
</script>

<template>
  <div class="pick">
    <button type="button" class="word" :class="{ on: !model }" @click="model = ''">Авто</button>
    <button v-if="none" type="button" class="word" :class="{ on: model === 'none' }" @click="model = 'none'">Без цвета</button>
    <button v-for="c in SUBJECT_COLORS" :key="c" type="button" class="sw" :aria-label="c" :class="{ on: model === c }" :style="{ background: c }" @click="model = c" />
    <label class="sw own" :class="{ on: custom }" :style="custom ? { background: own } : undefined" aria-label="Свой цвет">
      <input type="color" :value="own" @input="model = ($event.target as HTMLInputElement).value">
    </label>
  </div>
</template>

<style scoped>
.pick { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; padding: .85rem 1rem; }
.word { height: 2.2rem; padding: 0 .8rem; border-radius: 1.1rem; background: var(--surface-3); color: var(--fg); font-size: .85rem; border: 0; }
.word.on { outline: 2px solid var(--primary); outline-offset: 2px; }
.sw { position: relative; flex: none; width: 2.2rem; height: 2.2rem; border-radius: 50%; border: 0; padding: 0; overflow: hidden; }
.sw.on { outline: 2px solid var(--fg); outline-offset: 2px; }
.own { display: block; background: conic-gradient(#ff5d63, #f5a524, #e4e04a, #53c419, #3bb6ff, #7c6bff, #ff5d63); cursor: pointer; }
.own input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; border: 0; padding: 0; }
</style>
