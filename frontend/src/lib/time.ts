import { formatDistanceToNow } from 'date-fns'
import { nl } from 'date-fns/locale'

/** "2 minuten geleden"; "nog nooit" without a time. */
export function timeAgo(iso: string | null, now: Date = new Date()): string {
  if (!iso) return 'nog nooit'
  const date = new Date(iso)
  if (date.getTime() > now.getTime()) return 'zojuist'
  return formatDistanceToNow(date, { addSuffix: true, locale: nl })
}
