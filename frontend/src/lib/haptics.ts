// Лёгкий отклик на нажатия. iPhone вибрацию из браузера не поддерживает.
import { appPrefs } from '@/stores/appPrefs'

export const canVibrate = 'vibrate' in navigator
export const buzz = (pattern: number | number[] = 10) => { if (canVibrate && appPrefs.vibro) navigator.vibrate(pattern) }

document.addEventListener('click', (e) => {
  const el = (e.target as HTMLElement).closest('button, .row.tap, input[type="checkbox"]')
  if (el) buzz(el.matches('.danger') ? [20, 40, 20] : 10)
}, true)
