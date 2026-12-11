<script setup lang="ts">
import BottomSheet from '@/components/ui/BottomSheet.vue'
import { AWARDS } from '@/lib/awards'
import { earned } from '@/lib/party'
import { useUi } from '@/stores/ui'

const ui = useUi()
const have = new Set((earned()?.awards ?? []).filter((id) => AWARDS.some((a) => a[0] === id)))
</script>

<template>
  <BottomSheet :title="`Достижения ${have.size} из ${AWARDS.length}`" @close="ui.close()">
    <template #right><button class="tx" @click="ui.close()">Готово</button></template>
    <div class="aw">
      <div v-for="a in AWARDS" :key="a[0]" class="card" :class="{ off: !have.has(a[0]) }">
        <span>{{ have.has(a[0]) ? a[1] : '🔒' }}</span><b>{{ a[2] }}</b><small class="muted">{{ a[3] }}</small>
      </div>
    </div>
  </BottomSheet>
</template>

<style scoped>
.aw { display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; margin-top: 1rem; }
.card { display: flex; flex-direction: column; align-items: center; gap: .3rem; padding: .9rem .6rem; text-align: center; }
span { font-size: 2.2rem; } .off { opacity: .5; }
</style>
