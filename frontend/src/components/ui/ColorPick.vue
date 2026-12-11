<script setup lang="ts">
// Пустое значение: цвет по умолчанию
import { SUBJECT_COLORS } from '@/config'

const model = defineModel<string>({ required: true })
</script>

<template>
  <div class="row pick">
    <button type="button" class="auto" :class="{ on: !model }" @click="model = ''">Авто</button>
    <button v-for="c in SUBJECT_COLORS" :key="c" type="button" :aria-label="c" :class="{ on: model === c }" :style="{ background: c }" @click="model = c" />
    <input type="color" aria-label="Свой цвет" :value="model || '#4f8cff'" @input="model = ($event.target as HTMLInputElement).value">
  </div>
</template>

<style scoped>
.pick { flex-wrap: wrap; gap: .5rem; }
button, input { width: 2rem; height: 2rem; border-radius: 50%; padding: 0; border: 0; }
button.on { outline: 2px solid var(--fg); outline-offset: 2px; }
.auto { width: auto; padding: 0 .7rem; border-radius: 1rem; background: var(--surface-3); font-size: .8rem; }
input { background: none; }
</style>
