// Даты хранятся строками YYYY-MM-DD
const pad = (n: number) => String(n).padStart(2, '0')
export const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export const today = () => iso(new Date())
export const parse = (s: string) => new Date(s + 'T00:00:00')
export const diffDays = (a: string, b: string) => Math.round((parse(b).getTime() - parse(a).getTime()) / 864e5)
export const daysFromToday = (s: string) => diffDays(today(), s)
export const addDays = (s: string, n: number) => {
  const d = parse(s)
  d.setDate(d.getDate() + n)
  return iso(d)
}
export const fmtShort = (s: string) => parse(s).toLocaleDateString('ru', { day: 'numeric', month: 'short' }).replace('.', '')
export const fmtDue = (s: string) => ['сегодня', 'завтра', 'послезавтра'][daysFromToday(s)] ?? fmtShort(s)
export const fmtRel = (s: string) => {
  const n = daysFromToday(s)
  if (n === 0) return 'Сегодня'
  if (n === 1) return 'Завтра'
  if (n === -1) return 'Вчера'
  return parse(s).toLocaleDateString('ru', { weekday: 'short', day: 'numeric', month: 'short' })
}
export const fmtRange = (a: string | null, b: string | null) => {
  if (!a && !b) return ''
  if (a && (!b || a === b)) return fmtShort(a)
  if (!a) return fmtShort(b!)
  return `${fmtShort(a)} → ${fmtShort(b!)}`
}
/** Время с сервера приходит в UTC без суффикса. */
export const fmtDateTime = (s: string) =>
  new Date(/Z|[+-]\d\d:?\d\d$/.test(s) ? s : s + 'Z').toLocaleString('ru', {
    day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  })

const MONTHS = ['янв', 'февр', 'мар', 'апр', 'мая', 'июн', 'июл', 'авг', 'сент', 'окт', 'нояб', 'дек']
/** «был(а) вчера в 18:05». Время сервера в UTC, показываем местное. */
export const fmtSeen = (s: string | null) => {
  if (!s) return 'ещё не заходил(а)'
  const t = new Date(s + 'Z')
  if (Date.now() - t.getTime() < 2 * 60e3) return 'был(а) только что'
  const ago = -daysFromToday(iso(t))
  const day = ['сегодня', 'вчера', 'позавчера'][ago] ?? `${t.getDate()} ${MONTHS[t.getMonth()]} ${t.getFullYear()}`
  return `был(а) ${day} в ${pad(t.getHours())}:${pad(t.getMinutes())}`
}
