/**
 * Display rules of #6 Rondjes and #7 Rondje (build plan sprint 6, "Gedeelde weergaveregels"): duration `m:ss` under
 * an hour and `u:mm` above, time outside in whole minutes (rounded down), the outdoor score `>= 0.5` is "buiten",
 * and the Dutch labels of statuses, quest types and requirements.
 */
import type { Outing, OutingListItem, OutingStatus, Requirement, RequirementResult } from '@/types'

/** Error code table sprint 6: the screen texts for a missing (404) or still receiving (409) outing. */
export const OUTING_GONE = 'Dit rondje bestaat niet meer.'
export const OUTING_STILL_RECEIVING = 'Dit rondje loopt nog. Wacht tot alle stukken binnen zijn.'

/** From this outdoor score a minute counts as outside (Besluit "Buiten-score per minuut"). */
export const OUTDOOR_THRESHOLD = 0.5
/** Rows per page of #6 (`limit` of GET /outings). */
export const OUTINGS_PAGE_SIZE = 20
/** A run counts for `run_intervals` from `seconds - 2` (Besluit "Renstuk"). */
export const RUN_TOLERANCE_S = 2

/** `m:ss` under an hour, `u:mm` from an hour ("1:05" = 1 hour 5 minutes). */
export function formatDuration(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds))
  if (total < 3600) return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
  return `${Math.floor(total / 3600)}:${String(Math.floor((total % 3600) / 60)).padStart(2, '0')}`
}

/** Seconds between start and end of an outing; null while it is still receiving (no end yet). */
export function outingSeconds(outing: Pick<Outing, 'started_at' | 'ended_at'>): number | null {
  if (!outing.ended_at) return null
  return Math.max(0, (new Date(outing.ended_at).getTime() - new Date(outing.started_at).getTime()) / 1000)
}

/** Time outside in whole minutes, rounded down ("12 min"); "–" when not measured yet. */
export function formatOutdoor(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return '–'
  return `${Math.floor(seconds / 60)} min`
}

/** "za 7 nov, 15:10" in the time zone of the browser. */
export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('nl-NL', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** The score with 2 decimals and a Dutch comma ("0,65"). */
export function formatScore(score: number): string {
  return score.toLocaleString('nl-NL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

export function isOutdoor(score: number): boolean {
  return score >= OUTDOOR_THRESHOLD
}

export const STATUS_LABELS: Readonly<Record<OutingStatus, string>> = {
  receiving: 'Stukken komen binnen',
  closed: 'Wordt berekend',
  evaluated: 'Berekend',
}

export const QUEST_TYPE_LABELS: Readonly<Record<string, string>> = {
  run_intervals: 'Rennen',
  stand_still: 'Stilstaan',
  be_outside: 'Buiten zijn',
  go_to_place: 'Naar een plek',
}

export function questTypeLabel(type: string | null | undefined): string {
  if (!type) return 'Geen opdracht'
  return QUEST_TYPE_LABELS[type] ?? type
}

/** The result of an outing in one word or two, with its tone (color class) for #6 and #7. */
export interface ResultLook {
  label: string
  tone: 'success' | 'warning' | 'muted'
}

export function resultLook(
  outing: Pick<OutingListItem, 'status' | 'passed' | 'fraction'> & { quest_type?: string | null },
): ResultLook {
  if (outing.status !== 'evaluated') return { label: STATUS_LABELS[outing.status], tone: 'muted' }
  if (outing.passed === null) return { label: 'Geen opdracht', tone: 'muted' }
  if (outing.passed) return { label: 'Gehaald', tone: 'success' }
  const fraction = outing.fraction ?? 0
  if (fraction > 0) return { label: `Deels (${Math.round(fraction * 100)}%)`, tone: 'warning' }
  return { label: 'Niet gehaald', tone: 'muted' }
}

export const TONE_CLASSES: Readonly<Record<ResultLook['tone'], string>> = {
  success: 'text-success font-semibold',
  warning: 'text-warning font-semibold',
  muted: 'text-muted-foreground',
}

export const REQUIREMENT_LABELS: Readonly<Record<Requirement, string>> = {
  runs: 'Renstukken',
  still_seconds: 'Stilstaan',
  outdoor_seconds: 'Tijd buiten',
  target_distance_m: 'Afstand tot het doel',
}

/** A value of a requirement in its unit: a count, seconds, minutes outside or metres. */
export function formatRequirementValue(requirement: Requirement, value: number): string {
  switch (requirement) {
    case 'runs':
      return String(value)
    case 'still_seconds':
      return `${Math.round(value)} s`
    case 'outdoor_seconds':
      return formatOutdoor(value)
    case 'target_distance_m':
      return `${Math.round(value)} m`
  }
}

/** "3", "30 s", "10 min" or "≤ 10 m" (a distance is a maximum). */
export function formatAsked(result: RequirementResult): string {
  const value = formatRequirementValue(result.requirement, result.asked)
  return result.requirement === 'target_distance_m' ? `≤ ${value}` : value
}

export function formatMeasured(result: RequirementResult): string {
  return result.measured === null ? 'niet gemeten' : formatRequirementValue(result.requirement, result.measured)
}

/** Minimum length of a run that counts, for a `run_intervals` quest; null for other quests. */
export function runMinimum(quest: Outing['quest']): number | null {
  if (!quest || quest.quest_type !== 'run_intervals') return null
  const seconds = (quest.params as { seconds?: unknown }).seconds
  return typeof seconds === 'number' ? seconds - RUN_TOLERANCE_S : null
}
