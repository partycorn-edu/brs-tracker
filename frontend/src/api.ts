import { enqueue, queueable, sync } from '@/lib/offline'

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

let onUnauthorized = () => {}
let onError = (_msg: string) => {}
export const setApiHandlers = (u: () => void, e: (msg: string) => void) => {
  onUnauthorized = u
  onError = e
}

export async function api<T = unknown>(method: string, url: string, body?: unknown): Promise<T> {
  const q = queueable(method, url)
  if (q && sync.queue.length) return enqueue(method, url, body) as T // порядок важен: ждём своей очереди
  let r: Response
  try { r = await fetch(url, {
    method,
    headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    credentials: 'same-origin',
  }) } catch (e) {
    sync.offline = true
    if (q) return enqueue(method, url, body) as T
    if (method !== 'GET') onError('Нужен интернет')
    throw e
  }
  sync.offline = false
  if (!r.ok) {
    let msg = 'Ошибка запроса'
    try {
      const j = await r.json()
      msg = typeof j.detail === 'string' ? j.detail : 'Проверь введённые данные'
    } catch { /* тело не json */ }
    if (r.status === 401 && !url.startsWith('/api/auth/')) onUnauthorized()
    else if (!url.endsWith('/me')) onError(msg)
    throw new ApiError(r.status, msg)
  }
  return r.json() as Promise<T>
}
