<script setup lang="ts">
const model = defineModel<number | null>({ required: true })
defineProps<{ label: string; hint?: string; suffix?: string }>()
function update(e: Event) {
  const el = e.target as HTMLInputElement
  const v = el.value === '' ? null : Math.min(1000, Math.max(0, Number(el.value)))
  if (v !== null && v !== Number(el.value)) el.value = String(v)
  model.value = v
}
</script>

<template>
  <label class="row">
    <div class="txt"><span class="lb">{{ label }}</span><small v-if="hint">{{ hint }}</small></div>
    <div class="ctl">
      <input type="number" min="0" max="1000" step="any" inputmode="decimal" placeholder="–" :value="model ?? ''" @input="update">
      <small v-if="suffix">{{ suffix }}</small>
    </div>
  </label>
</template>
