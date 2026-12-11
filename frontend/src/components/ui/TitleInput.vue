<script setup lang="ts">
const model = defineModel<string>({ required: true })
defineProps<{ placeholder: string }>()
</script>

<template>
  <input v-model="model" maxlength="200" class="title-input" :placeholder="placeholder" enterkeyhint="done">
</template>
