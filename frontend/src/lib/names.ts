// Названия дисциплин и фамилии проверяющих: как показывать коротко и читаемо.

/** Предлоги и союзы, которые не несут смысла в сокращении («и» наоборот нужен: СиАОД). */
const SKIP = new Set([
  'в', 'во', 'на', 'с', 'со', 'по', 'к', 'ко', 'у', 'о', 'об', 'обо', 'от', 'до',
  'для', 'из', 'за', 'над', 'под', 'без', 'между', 'при', 'про', 'через', 'а',
  'но', 'или', 'что', 'как', 'это', 'не', 'отношения',
])

/**
 * Длинное название → инициалы по словам: «Структуры и алгоритмы обработки данных» → «СиАОД».
 * Короткие названия не трогаем.
 */
export function abbr(name: string): string {
  const words = (name || '').trim().split(/\s+/)
  if (words.length < 4) return name
  const letters = words
    .map((w) => w.replace(/[^\wа-яёa-z]/gi, ''))
    .filter((w) => w && !SKIP.has(w.toLowerCase()))
    .map((w) => w[0])
  const short = letters.join('')
  return short && short.length < name.length ? short : name
}

/** «Иванов Иван Иванович» → «Иванов И.И.», «Иванов И.И.» остаётся как есть. */
export function shortName(name: string): string {
  const words = (name || '').trim().split(/\s+/).filter(Boolean)
  if (words.length < 2) return name
  const initials = words.slice(1, 3).map((w) => (w.includes('.') ? w.replace(/\s+/g, '') : w[0].toUpperCase() + '.'))
  return [words[0], ...initials].join(' ')
}
