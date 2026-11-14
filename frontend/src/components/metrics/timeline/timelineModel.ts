/**
 * #12 Metingen, the timeline as data (sprint 6b, track D): which lanes there are, and the energy stair, quest bars,
 * story points and head strip from the game events. Pure functions, so they are tested without ECharts.
 *
 * Times: the API sends UTC; everything here works in epoch milliseconds and is shown in Europe/Amsterdam.
 */
import type { GameEvent, GameSettingsPreview, SensorSlot, Timeline } from '@/types'

export type LaneLayer = 'sensors' | 'derived' | 'game'

export interface Lane {
  /** Stable key, also stored in the browser for collapsed lanes. */
  key: string
  layer: LaneLayer
  label: string
  /** Height in pixels when open. */
  height: number
  /** Closed until the user opens it (other telemetry). */
  collapsedByDefault?: boolean
}

export const LAYER_LABELS: Readonly<Record<LaneLayer, string>> = {
  sensors: 'Sensoren',
  derived: 'Afgeleid',
  game: 'Spel',
}

/** Sensor keys with their own lane (design 09-metingen.md); other keys in `values` are "Overige telemetrie". */
export const SENSOR_LANES: ReadonlyArray<{ key: string; label: string; unit: string; decimals: number }> = [
  { key: 'gps_sats', label: 'GPS-satellieten', unit: '', decimals: 0 },
  { key: 'wifi_rssi', label: 'Thuis-wifi', unit: ' dBm', decimals: 0 },
  { key: 'temp_c', label: 'Temperatuur', unit: ' °C', decimals: 1 },
  { key: 'humidity', label: 'Luchtvochtigheid', unit: '%', decimals: 0 },
  { key: 'battery_pct', label: 'Batterij', unit: '%', decimals: 0 },
  { key: 'target_distance_m', label: 'Afstand tot doel', unit: ' m', decimals: 0 },
]

/** Names of the other telemetry the firmware sends; unknown keys show their key. */
export const TELEMETRY_LABELS: Readonly<Record<string, string>> = {
  mic_db: 'Geluid',
  heading_deg: 'Koers',
  tilt_deg: 'Kanteling',
}

/**
 * Reference lines in the lanes. These are the defaults of the game settings (`game_settings_defs.py`); the
 * timeline shows them as a guide, the real calculation happens in the backend with the active version.
 */
export const REFERENCE = { gpsSats: 6, wifiDbm: -80, outdoorScore: 0.5 } as const

const KNOWN_SENSOR_KEYS = new Set(SENSOR_LANES.map((l) => l.key))

function hasValues(slots: SensorSlot[], key: string): boolean {
  return slots.some((s) => s.values[key] !== null && s.values[key] !== undefined)
}

/** Keys of `values` without their own lane, sorted. */
export function otherTelemetryKeys(slots: SensorSlot[]): string[] {
  const keys = new Set<string>()
  for (const slot of slots) for (const key of Object.keys(slot.values)) if (!KNOWN_SENSOR_KEYS.has(key)) keys.add(key)
  return [...keys].sort()
}

/** All lanes of a timeline, top to bottom; the distance to the target only when there was a target. */
export function buildLanes(timeline: Timeline): Lane[] {
  const lanes: Lane[] = [
    { key: 'activity', layer: 'sensors', label: 'Activiteit', height: 28 },
    { key: 'steps', layer: 'sensors', label: 'Stappen per minuut', height: 56 },
  ]
  for (const sensor of SENSOR_LANES) {
    if (sensor.key === 'target_distance_m' && !hasValues(timeline.sensors, sensor.key)) continue
    lanes.push({ key: sensor.key, layer: 'sensors', label: sensor.label, height: 52 })
  }
  for (const key of otherTelemetryKeys(timeline.sensors)) {
    lanes.push({
      key: `telemetry:${key}`,
      layer: 'sensors',
      label: TELEMETRY_LABELS[key] ?? key,
      height: 44,
      collapsedByDefault: true,
    })
  }
  lanes.push(
    { key: 'outdoor_score', layer: 'derived', label: 'Buiten-score', height: 56 },
    { key: 'inout', layer: 'derived', label: 'Binnen of buiten', height: 24 },
    { key: 'runs', layer: 'derived', label: 'Renstukken', height: 32 },
    { key: 'outing', layer: 'derived', label: 'Rondje', height: 32 },
    { key: 'energy', layer: 'game', label: 'Communicatie-energie', height: 80 },
    { key: 'quest', layer: 'game', label: 'Opdracht', height: 32 },
    { key: 'story', layer: 'game', label: 'Verhaal', height: 28 },
    { key: 'mode', layer: 'game', label: 'Communicator (kop)', height: 28 },
  )
  return lanes
}

export function ms(iso: string): number {
  return new Date(iso).getTime()
}

/** The moment "nu" clipped to the period: the end of live bars (an open quest, an outing still receiving). */
export function periodEnd(timeline: Timeline, now: number): number {
  return Math.min(now, ms(timeline.to))
}

// --- Game ----------------------------------------------------------------------------------------------------

function byTime(events: GameEvent[]): GameEvent[] {
  return [...events].sort((a, b) => ms(a.occurred_at) - ms(b.occurred_at) || a.id - b.id)
}

export interface EnergyStep {
  at: number
  value: number
  /** "5% → 35%" at a change, null for the value at the start of the period. */
  change: string | null
}

/** The energy stair: the value at `from`, then every `energy_changed`. */
export function energySteps(timeline: Timeline): EnergyStep[] {
  const steps: EnergyStep[] = []
  const start = timeline.game.state_at_from.comm_energy
  if (start !== null) steps.push({ at: ms(timeline.from), value: start, change: null })
  for (const event of byTime(timeline.game.events)) {
    if (event.kind !== 'energy_changed' || event.energy_after === null || event.energy_after === undefined) continue
    const before = event.energy_before
    steps.push({
      at: ms(event.occurred_at),
      value: event.energy_after,
      change:
        before === null || before === undefined ? `${event.energy_after}%` : `${before}% → ${event.energy_after}%`,
    })
  }
  return steps
}

export type QuestOutcome = 'completed' | 'partial' | 'cancelled' | 'open'

export const QUEST_OUTCOME_LABELS: Readonly<Record<QuestOutcome, string>> = {
  completed: 'Gehaald',
  partial: 'Deels',
  cancelled: 'Afgebroken',
  open: 'Open',
}

export interface QuestBar {
  questId: number
  start: number
  end: number
  outcome: QuestOutcome
}

const CLOSING_KINDS: Readonly<Partial<Record<GameEvent['kind'], QuestOutcome>>> = {
  quest_completed: 'completed',
  quest_partial: 'partial',
  quest_cancelled: 'cancelled',
}

/** One bar per quest: from opening (or `from`) until its outcome, or until "nu" while it is open. */
export function questBars(timeline: Timeline, now: number): QuestBar[] {
  const open = new Map<number, number>()
  const openAtFrom = timeline.game.state_at_from.open_quest_id
  if (openAtFrom !== null) open.set(openAtFrom, ms(timeline.from))
  const bars: QuestBar[] = []
  for (const event of byTime(timeline.game.events)) {
    if (event.quest_id === null || event.quest_id === undefined) continue
    if (event.kind === 'quest_opened') {
      open.set(event.quest_id, ms(event.occurred_at))
      continue
    }
    const outcome = CLOSING_KINDS[event.kind]
    if (!outcome) continue
    const start = open.get(event.quest_id) ?? ms(timeline.from)
    open.delete(event.quest_id)
    bars.push({ questId: event.quest_id, start, end: ms(event.occurred_at), outcome })
  }
  const end = periodEnd(timeline, now)
  for (const [questId, start] of open) bars.push({ questId, start, end: Math.max(start, end), outcome: 'open' })
  return bars.sort((a, b) => a.start - b.start)
}

export interface StoryPoint {
  at: number
  label: string
}

/** A point per message or reveal. */
export function storyPoints(timeline: Timeline): StoryPoint[] {
  return byTime(timeline.game.events)
    .filter((e) => e.kind === 'message_received' || e.kind === 'guardian_revealed')
    .map((e) => ({ at: ms(e.occurred_at), label: e.kind === 'guardian_revealed' ? 'Wachter onthuld' : 'Bericht' }))
}

export const MODE_LABELS: Readonly<Record<string, string>> = {
  unlinked: 'Niet verbonden',
  low_energy: 'Energie laag',
  connected: 'Verbonden',
}

export interface ModeSegment {
  mode: string
  start: number
  end: number
}

/** The head strip: the mode at `from`, then every `mode_changed`, until "nu". */
export function modeSegments(timeline: Timeline, now: number): ModeSegment[] {
  const changes: Array<{ at: number; mode: string }> = []
  const first = timeline.game.state_at_from.mode
  if (first) changes.push({ at: ms(timeline.from), mode: first })
  for (const event of byTime(timeline.game.events)) {
    const mode = event.detail?.mode
    if (event.kind === 'mode_changed' && typeof mode === 'string') changes.push({ at: ms(event.occurred_at), mode })
  }
  const end = periodEnd(timeline, now)
  return changes
    .map((c, i) => ({ mode: c.mode, start: c.at, end: changes[i + 1]?.at ?? Math.max(c.at, end) }))
    .filter((s) => s.end > s.start)
}

// --- Preview -------------------------------------------------------------------------------------------------

export interface PreviewMark {
  outingId: number
  start: number
  end: number
  /** New share of the outing outside, 0–1 (dashed line in "Buiten-score"). */
  outdoorShare: number
  /** New number of runs (label in "Renstukken"). */
  runs: number
}

/** The outings of the trial calculation that lie in this timeline, with their new values. */
export function previewMarks(timeline: Timeline, preview: GameSettingsPreview | null): PreviewMark[] {
  if (!preview) return []
  const marks: PreviewMark[] = []
  for (const row of preview.outings) {
    const outing = timeline.derived.outings.find((o) => o.id === row.outing_id)
    if (!outing?.ended_at) continue
    const start = ms(outing.started_at)
    const end = ms(outing.ended_at)
    const seconds = Math.max(1, (end - start) / 1000)
    marks.push({
      outingId: row.outing_id,
      start,
      end,
      outdoorShare: Math.min(1, (row.new.outdoor_seconds ?? 0) / seconds),
      runs: row.new.runs ?? 0,
    })
  }
  return marks
}

// --- Tooltip -------------------------------------------------------------------------------------------------

const TIME_FORMAT = new Intl.DateTimeFormat('nl-NL', {
  timeZone: 'Europe/Amsterdam',
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

/** "za 7 nov, 15:10" in Europe/Amsterdam. */
export function formatMoment(at: number): string {
  return TIME_FORMAT.format(new Date(at))
}

function formatNumber(value: number, decimals: number): string {
  return value.toLocaleString('nl-NL', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}

/** The slot that contains `at` (the last one that started at or before it). */
export function slotAt<T extends { start: string }>(slots: T[], at: number): T | null {
  let found: T | null = null
  for (const slot of slots) {
    if (ms(slot.start) <= at) found = slot
    else break
  }
  return found
}

/** All values at one moment for the crosshair: sensors, weather, outdoor score, energy and quest. */
export function describeMoment(timeline: Timeline, at: number, now: number): Array<[string, string]> {
  const rows: Array<[string, string]> = []
  const slot = slotAt(timeline.sensors, at)
  if (slot) {
    const total = slot.activity.s + slot.activity.w + slot.activity.r
    if (total > 0)
      rows.push(['Activiteit', `stil ${slot.activity.s}s · lopen ${slot.activity.w}s · rennen ${slot.activity.r}s`])
    rows.push(['Stappen', String(slot.steps)])
    for (const sensor of SENSOR_LANES) {
      const stats = slot.values[sensor.key]
      if (stats) rows.push([sensor.label, `${formatNumber(stats.avg, sensor.decimals)}${sensor.unit}`])
      else if (sensor.key === 'wifi_rssi' && sensor.key in slot.values) rows.push([sensor.label, 'niet gezien'])
    }
    if (slot.weather?.temp_c !== null && slot.weather?.temp_c !== undefined)
      rows.push(['Weer temperatuur', `${formatNumber(slot.weather.temp_c, 1)} °C`])
    if (slot.weather?.humidity !== null && slot.weather?.humidity !== undefined)
      rows.push(['Weer vochtigheid', `${formatNumber(slot.weather.humidity, 0)}%`])
  }
  const score = slotAt(timeline.derived.outdoor_score, at)
  if (score && score.outdoor_score !== null) rows.push(['Buiten-score', formatNumber(score.outdoor_score, 2)])
  const before = energySteps(timeline).filter((s) => s.at <= at)
  const energy = before[before.length - 1]
  if (energy) rows.push(['Energie', `${energy.value}%`])
  const quest = questBars(timeline, now).find((q) => q.start <= at && at < q.end)
  if (quest) rows.push(['Opdracht', `#${quest.questId} · ${QUEST_OUTCOME_LABELS[quest.outcome]}`])
  return rows
}
