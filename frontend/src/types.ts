export type Kind = 'ЭКЗ' | 'ЗД' | 'ЗАЧ'
export type Goal = 'z' | '3' | '4' | '5' | '45'
export type KmStatus = 'open' | 'done' | 'missed' | 'wait'
/** Как готовиться: авто (определяется по названию и баллам), обычное, большое (начать заранее), только на паре. */
export type Prep = 'auto' | 'normal' | 'big' | 'class'

export interface Subject {
  id: number
  name: string
  kind: Kind
  goal: Goal
  att: number
  ach: number
  exam: number | null
  exam_bonus: number
  need_all: boolean
  color: string
  muted: boolean
}
export type SubjectIn = Omit<Subject, 'id'>

/** Контрольное мероприятие. window_* это срок сдачи, deadline это когда я хочу сдать. */
export interface Km {
  id: number
  subject_id: number
  title: string
  max_points: number
  min_points: number
  got: number | null
  window_start: string | null
  window_end: string | null
  deadline: string | null
  status: KmStatus
  counts: boolean
  pos: number
  prep: Prep
  prep_eff: Exclude<Prep, 'auto'> // что получилось после автоопределения, считает сервер
  lead: number | null // для большого: за сколько дней начать, пусто значит как в настройках
  retake: boolean // завалено, но можно переписать
}
export type KmIn = Omit<Km, 'id' | 'prep_eff'>

export interface Task {
  id: number
  subject_id: number | null
  km_id: number | null
  title: string
  start: string | null
  deadline: string | null
  done: boolean
  star: boolean
  note: string
  prep: Prep
  prep_eff: Exclude<Prep, 'auto'>
  lead: number | null
  remind_at: string | null // местное время YYYY-MM-DDTHH:MM
  created_at: string
  updated_at: string
}
export type TaskIn = Omit<Task, 'id' | 'created_at' | 'updated_at' | 'prep_eff'>

export interface Party { awards: string[]; closed: number[] }
export interface User { login: string; admin: boolean; owner: boolean; seen_version: string; party?: Party | null }

export interface Opt {
  value: string | number | null
  label: string
  hint?: string
  group?: string
}

export interface NotifPrefs {
  enabled: boolean
  digest_time: string
  tz: string
  weekends: boolean
  skip_secured: boolean
  big_lead: number
  evening: boolean
  evening_time: string
  wait_days: number
  overload: boolean
  devices: number
  mute_until?: string | null
}
