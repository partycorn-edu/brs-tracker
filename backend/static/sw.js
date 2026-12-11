// сначала сеть, кэш только запасной; запросы к API не кэшируем
const V = 'brs-v6'
const SHELL = ['/', '/manifest.webmanifest']

self.addEventListener('install', (e) => {
  // один недоступный файл не должен ломать установку воркера
  e.waitUntil(caches.open(V).then(async (c) => {
    // вместе со страницей сразу кладём её скрипты и стили, чтобы офлайн работал с первого визита
    const html = await fetch('/').then((r) => r.text()).catch(() => '')
    const assets = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map((m) => m[1])
    await Promise.all([...SHELL, ...assets].map((u) => c.add(u).catch(() => {})))
  }))
  self.skipWaiting()
})
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== V).map((x) => caches.delete(x)))))
  self.clients.claim()
})
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url)
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.startsWith('/api/')) return
  e.respondWith(
    fetch(e.request)
      .then((r) => {
        if (r.ok) { const c = r.clone(); caches.open(V).then((x) => x.put(e.request, c)) }
        return r
      })
      .catch(() => caches.match(e.request).then((r) => r || (e.request.mode === 'navigate' ? caches.match('/') : Response.error()))),
  )
})

// уведомления
self.addEventListener('push', (e) => {
  let d = {}
  try { d = e.data.json() } catch { d = { body: e.data ? e.data.text() : '' } }
  e.waitUntil(self.registration.showNotification(d.title || 'БРС', {
    body: d.body || '', tag: d.tag || 'brs', icon: '/icon-192.png', badge: '/badge-96.png', data: { url: d.url || '/' },
  }))
})
self.addEventListener('notificationclick', (e) => {
  e.notification.close()
  const url = (e.notification.data && e.notification.data.url) || '/'
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    const w = list.find((c) => 'focus' in c)
    return w ? w.focus() : self.clients.openWindow(url)
  }))
})
