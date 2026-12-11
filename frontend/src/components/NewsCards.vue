<script setup lang="ts">
import { Megaphone, X } from 'lucide-vue-next'
import { hideNews, news } from '@/lib/news'
</script>

<template>
  <article v-for="n in news" :key="n.id" class="news">
    <Megaphone :size="20" class="ic" />
    <div><b>{{ n.title }}</b><p v-if="n.body">{{ n.body }}</p></div>
    <button aria-label="Скрыть объявление" @click="hideNews(n.id)"><X :size="18" /></button>
  </article>
</template>

<style scoped>
.news { display: flex; align-items: flex-start; gap: .75rem; margin-bottom: .8rem; padding: .85rem 1rem; border-radius: 1.1rem; background: color-mix(in srgb, var(--primary) var(--tint), var(--surface)); }
.news div { flex: 1; min-width: 0; overflow-wrap: anywhere; }
p { margin-top: .2rem; font-size: .88rem; white-space: pre-line; }
.ic { flex: none; color: var(--primary); }
button { padding: .35rem; margin: -.3rem -.4rem 0 0; color: var(--muted); }
</style>
