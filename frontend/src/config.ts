import type { Goal } from './types'

// Константы БРС. Если правила изменятся, поменяй их здесь.
export const CFG = {
  att: 20, // посещения
  ctl: 40, // текущий контроль
  exam: 40, // семестровый контроль
  ach: 10, // достижения
  bonus: 10, // дополнительно (идеальный ответ)
  work: 0.75, // доля работ для допуска
  thr: { '3': 40, '4': 60, '5': 80 }, // пороги оценок и зачёта
} as const

export const TOTAL = CFG.att + CFG.ctl + CFG.exam + CFG.ach + CFG.bonus

export const COLORS = {
  ctl: '#8e58d0',
  att: '#53c419',
  exam: '#1b77f6',
  ach: '#ec2f96',
  bonus: '#f85aab',
  potential: 'var(--potential)',
}

export const GOAL_LABEL: Record<Goal, string> = { z: 'Зачтено', '3': '3', '4': '4', '5': '5', '45': '4 или 5' }
export const SUBJECT_COLORS = ['#4f8cff', '#ff9f4f', '#2fc4a0', '#e05297', '#b58cff', '#f2c14e', '#5fb3d6', '#9acd32']
