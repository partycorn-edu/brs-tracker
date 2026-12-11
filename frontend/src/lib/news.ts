import { ref } from 'vue'
import { api } from '@/api'
import { cached, save } from './offline'

export interface News { id: number; title: string; body: string; created_at: string }
export const news = ref<News[]>(cached<News[]>('brs.news', []))

// без сети остаётся то, что было
export const loadNews = () => fetch('/api/news').then(async (r) => { if (r.ok) { news.value = await r.json(); save('brs.news', news.value) } }).catch(() => {})
export async function hideNews(id: number) {
  await api('POST', `/api/news/${id}/hide`)
  news.value = news.value.filter((n) => n.id !== id)
  save('brs.news', news.value)
}
