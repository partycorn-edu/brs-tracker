// Достижения считаются из данных; однажды полученное остаётся
import type { Stats } from './calc'
import { kmDue } from './calc'
import type { Km, Subject, Task } from '@/types'

export interface Ctx { list: { subject: Subject; stats: Stats }[]; kms: Km[]; tasks: Task[] }
const done = (c: Ctx) => c.kms.filter((k) => k.status === 'done')
const closed = (c: Ctx) => c.list.filter((e) => e.stats.secured).length
const waiting = (c: Ctx) => c.kms.filter((k) => k.status === 'wait').length
const tasksDone = (c: Ctx) => c.tasks.filter((t) => t.done).length

export const AWARDS: [id: string, icon: string, name: string, how: string, test: (c: Ctx) => boolean][] = [
  ['first', '🐣', 'Оно живое', 'сдать первое КМ', (c) => done(c).length >= 1],
  ['ten', '🔟', 'Разогрелся', 'сдать 10 КМ', (c) => done(c).length >= 10],
  ['fifty', '🚜', 'КМ-комбайн', 'сдать 50 КМ', (c) => done(c).length >= 50],
  ['max', '💯', 'Ни крошки мимо', 'получить максимум за КМ', (c) => done(c).some((k) => k.max_points > 0 && k.got === k.max_points)],
  ['edge', '😮‍💨', 'Фух, пронесло', 'сдать ровно на проходной', (c) => done(c).some((k) => k.min_points > 0 && k.got === k.min_points)],
  ['close', '🏁', 'Минус один', 'закрыть дисциплину', (c) => closed(c) >= 1],
  ['half', '🌗', 'Экватор', 'закрыть половину дисциплин', (c) => c.list.length > 1 && closed(c) * 2 >= c.list.length],
  ['all', '👑', 'А что, так можно было?', 'закрыть все дисциплины', (c) => c.list.length > 2 && closed(c) === c.list.length],
  ['wait', '🦥', 'Шрёдингер', '3 работы на проверке сразу', (c) => waiting(c) >= 3],
  ['miss', '🙈', 'Я художник, я так вижу', 'пропустить КМ', (c) => c.kms.some((k) => k.status === 'missed')],
  ['tight', '🧨', 'Сапёр', '3 дисциплины без права на пропуск', (c) => c.list.filter((e) => e.stats.hot).length >= 3],
  ['lost', '🫡', 'До встречи на пересдаче', 'потерять допуск', (c) => c.list.some((e) => e.stats.access === 'lost')],
  ['hoard', '📚', 'Коллекционер страданий', 'завести 10 дисциплин', (c) => c.list.length >= 10],
  ['task', '✅', 'Вычеркнуто', 'выполнить 10 задач', (c) => tasksDone(c) >= 10],
  ['machine', '🤖', 'Это уже не человек', 'выполнить 50 задач', (c) => tasksDone(c) >= 50],
  ['debt', '🐌', 'Потом сделаю', '5 просроченных задач', (c) => c.tasks.filter((t) => !t.done && t.deadline && t.deadline < new Date().toISOString().slice(0, 10)).length >= 5],
  ['novel', '✍️', 'Лев Толстой', 'заметка длиннее 500 символов', (c) => c.tasks.some((t) => t.note.length > 500)],
  ['plan', '🧠', 'Стратег', 'поставить свой дедлайн раньше срока', (c) => c.kms.some((k) => k.deadline && k.window_end && k.deadline < k.window_end)],
  ['crowd', '🌪️', 'Идеальный шторм', '3 срока КМ в один день', (c) => Object.values(c.kms.reduce<Record<string, number>>((a, k) => { const d = kmDue(k); if (d) a[d] = (a[d] ?? 0) + 1; return a }, {})).some((n) => n >= 3)],
  ['owl', '🦉', 'Сон для слабых', 'открыть приложение ночью', () => new Date().getHours() < 5],
  ['bird', '🐓', 'Раньше будильника', 'открыть с 5 до 7 утра', () => [5, 6].includes(new Date().getHours())],
]
