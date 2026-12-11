import { CFG } from '@/config'
import type { Km, Subject } from '@/types'
import { daysFromToday, fmtDue, fmtShort } from './dates'

export type Tone = 'ok' | 'warn' | 'bad' | 'neutral'

export interface Stats {
  kms: Km[]
  counted: number // работ в допуске
  passed: number
  need: number // нужно для 75%
  slack: number // сколько ещё можно не сдать
  access: 'ok' | 'lost' | 'tight' | 'free'
  parts: { att: number; ctl: number; exam: number; ach: number; bonus: number }
  potential: number // сколько ещё можно получить за КМ
  now: number
  reach: number // максимум, который ещё реален
  thr: number // порог цели (для «4 или 5» это порог четвёрки)
  secured: boolean
  due: string | null // ближайший срок
  tone: Tone
  text: string
  hot: boolean
  expected: number // ещё придёт за КМ на проверке
  examLeft: string | null // все КМ закрыты, для цели остался контроль
}

/** Срок, по которому ориентируемся: мой дедлайн, а если его нет, конец срока сдачи. */
/** Даты задачи по КМ: мой дедлайн это один день, иначе срок сдачи как есть. */
export const kmTaskDates = (k: Km) => (k.deadline ? { start: k.deadline, deadline: k.deadline } : { start: k.window_start, deadline: k.window_end })
export const kmDue = (k: Km) => k.deadline ?? k.window_end
/** Настоящая оценка: у КМ «на проверке» в got лежит только ожидаемый балл. */
export const kmGot = (k: Km) => (k.status === 'wait' ? null : k.got)
export const kmOk = (k: Km) => k.status !== 'wait' && k.got !== null && k.got >= k.min_points
export const kmFailed = (k: Km) => k.status === 'missed' || (kmGot(k) !== null && !kmOk(k))

const sum = (a: number[]) => a.reduce((x, y) => x + y, 0)
export const r2 = (x: number) => Math.round(x * 100) / 100
export const cmpDate = (a: string | null, b: string | null) => ((a ?? '9') < (b ?? '9') ? -1 : (a ?? '9') > (b ?? '9') ? 1 : 0)

export function calcSubject(s: Subject, all: Km[]): Stats {
  const kms = all.filter((k) => k.subject_id === s.id).sort((a, b) => a.pos - b.pos || a.id - b.id)
  const w = kms.filter((k) => k.counts)
  const counted = w.length
  const passed = w.filter((k) => k.status === 'done' && !kmFailed(k)).length
  const failed = w.filter(kmFailed).length
  const need = Math.ceil(counted * CFG.work - 1e-9)
  const slack = counted - failed - need
  const ctl = sum(kms.filter(kmOk).map((k) => k.got ?? 0))
  const potential = sum(kms.filter((k) => !kmFailed(k) && kmGot(k) === null).map((k) => k.max_points))
  const parts = { att: s.att, ctl, exam: s.exam ?? 0, ach: s.ach, bonus: s.exam_bonus }
  const now = sum(Object.values(parts))
    const reach = CFG.att + s.ach + ctl + potential + (s.exam ?? CFG.exam) + s.exam_bonus
  const thr = CFG.thr[s.goal === '45' ? '4' : s.goal === 'z' ? '3' : s.goal]
  const access = passed >= need ? 'ok' : slack < 0 ? 'lost' : slack === 0 ? 'tight' : 'free'
  const pending = kms.some((k) => k.status === 'wait' || (k.status === 'open' && k.got === null))
  const secured = access === 'ok' && r2(now) >= thr && !(s.need_all && pending)
  const examLeft = !secured && !pending && kms.length && access === 'ok' && s.exam === null && reach >= thr
    ? { ЭКЗ: 'Сдать экзамен', ЗД: 'Сдать зачёт с оценкой', ЗАЧ: 'Сдать зачёт' }[s.kind] : null
  const due =
    kms
      .filter((k) => k.status === 'open' && k.got === null)
      .map(kmDue)
      .filter((d): d is string => !!d)
      .sort()[0] ?? null

  const expected = sum(kms.filter((k) => k.status === 'wait' && (k.got ?? 0) >= k.min_points).map((k) => k.got ?? 0))
  let tone: Tone = 'neutral'
  let text = 'Сроков пока нет'
  if (access === 'lost') { tone = 'bad'; text = 'Допуск потерян: будет пересдача' }
  else if (reach < thr) { tone = 'bad'; text = `Цель недостижима, максимум ${r2(reach)}` }
  else if (secured) { tone = 'ok'; text = 'Цель обеспечена, можно не трогать' }
  else if (examLeft) { text = `КМ закрыты. ${examLeft}, чтобы закрыть цель` }
  else if (access === 'tight') { tone = 'warn'; text = 'Запас по допуску 0: нужно делать всё' }
  else if (due) {
    const n = daysFromToday(due)
    tone = n <= 3 ? 'warn' : 'neutral'
    text = n < 0 ? `Срок прошёл ${fmtShort(due)}` : `Ближайший срок ${fmtDue(due)}`
  }
  return { kms, counted, passed, need, slack, access, parts, potential, now, reach, thr, secured, due, tone, text, hot: access === 'tight' && !secured && tone !== 'bad', examLeft, expected }
}

/** Сначала то, что требует внимания: закрытые в конец, затем по ближайшему сроку. */
export const byImportance = (a: Stats, b: Stats) =>
  Number(a.secured) - Number(b.secured) || cmpDate(a.due, b.due) || Number(b.hot) - Number(a.hot)
