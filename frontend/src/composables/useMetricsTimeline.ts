import { useDebounceFn } from '@vueuse/core'
import { computed, onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

import { apiErrorMessage } from '@/composables/useApiError'
import { useDeviceStream } from '@/composables/useDeviceStream'
import { getMetricsNow, getTimeline } from '@/services/metrics'
import type { GameEventMessage, MetricsNow, Timeline } from '@/types'

/**
 * #12 Metingen (sprint 6b, track D): the period, the tiles "Nu" and the timeline, live via `/devices/stream`, and the
 * lanes the user closed (kept in the browser).
 *
 * Periods: "1 uur" (the last hour), "Vandaag" (one calendar day), "7 dagen" (the week up to and including the day)
 * and "Alles" (since `ALL_FROM`). Vorige/volgende shift by one period; the date picker chooses the day. While the
 * period contains "nu" it follows the clock (a tick per minute) and live events reload it.
 */

export type PeriodPreset = 'hour' | 'today' | 'week' | 'all'

export const PERIOD_LABELS: Readonly<Record<PeriodPreset, string>> = {
  hour: '1 uur',
  today: 'Vandaag',
  week: '7 dagen',
  all: 'Alles',
}

/** Start of "Alles": before the first communicator of the PoC (no data exists before it). */
export const ALL_FROM = new Date('2026-01-01T00:00:00Z')

const HOUR_MS = 60 * 60 * 1000
const DAY_MS = 24 * HOUR_MS
const LIVE_RELOAD_MS = 1000
export const COLLAPSED_STORAGE_KEY = 'questgame.metrics.collapsedLanes'
export const NO_DEVICE_MESSAGE = 'Deze communicator bestaat niet meer.'

function startOfDay(at: Date): Date {
  const day = new Date(at)
  day.setHours(0, 0, 0, 0)
  return day
}

/**
 * [from, to) of a preset; `anchor` is the moment the period ends at ("1 uur") or a moment in its last day. `now`
 * caps "Alles". Calendar days follow the clock of the browser (the PoC runs in the Netherlands).
 */
export function periodRange(preset: PeriodPreset, anchor: Date, now: Date): { from: Date; to: Date } {
  if (preset === 'hour') return { from: new Date(anchor.getTime() - HOUR_MS), to: anchor }
  if (preset === 'all') return { from: ALL_FROM, to: now }
  const dayStart = startOfDay(anchor)
  const to = new Date(dayStart)
  to.setDate(to.getDate() + 1)
  const from = new Date(dayStart)
  if (preset === 'week') from.setDate(from.getDate() - 6)
  return { from, to }
}

/** The anchor one period earlier (`-1`) or later (`1`). */
export function shiftAnchor(preset: PeriodPreset, anchor: Date, direction: -1 | 1): Date {
  if (preset === 'hour') return new Date(anchor.getTime() + direction * HOUR_MS)
  const shifted = new Date(anchor)
  shifted.setDate(shifted.getDate() + direction * (preset === 'week' ? 7 : 1))
  return shifted
}

/** `YYYY-MM-DD` of a date in the clock of the browser (value of `<input type="date">`). */
export function dateInputValue(at: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())}`
}

/** Per lane key: true = closed, false = open; a lane without a choice uses its own default. */
export type LaneChoices = Record<string, boolean>

/** The lanes the user opened or closed, from the browser; empty when storage is unavailable or holds rubbish. */
export function readLaneChoices(): LaneChoices {
  try {
    const raw = window.localStorage.getItem(COLLAPSED_STORAGE_KEY)
    const parsed: unknown = raw === null ? null : JSON.parse(raw)
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return {}
    return Object.fromEntries(Object.entries(parsed).filter(([, v]) => typeof v === 'boolean')) as LaneChoices
  } catch {
    // Private window, blocked storage or invalid JSON: every lane its default.
    return {}
  }
}

function writeLaneChoices(choices: LaneChoices): void {
  try {
    window.localStorage.setItem(COLLAPSED_STORAGE_KEY, JSON.stringify(choices))
  } catch {
    // Storage unavailable: the choice holds until the page closes.
  }
}

export interface LaneRef {
  key: string
  collapsedByDefault?: boolean
}

export interface MetricsTimelineOptions {
  /** A clock for tests; defaults to `Date.now`. */
  clock?: () => number
}

export function useMetricsTimeline(options: MetricsTimelineOptions = {}) {
  const clock = options.clock ?? (() => Date.now())
  const now = ref(clock())
  const preset = ref<PeriodPreset>('today')
  /** null = follow "nu". */
  const anchor: Ref<Date | null> = ref(null)

  const range = computed(() => {
    const current = new Date(now.value)
    return periodRange(preset.value, anchor.value ?? current, current)
  })
  const isLive = computed(() => range.value.from.getTime() <= now.value && now.value <= range.value.to.getTime())
  const canGoNext = computed(() => preset.value !== 'all' && range.value.to.getTime() < now.value)

  const tiles = ref<MetricsNow | null>(null)
  const timeline = ref<Timeline | null>(null)
  const loading = ref(true)
  const loadError = ref<string | null>(null)
  const tilesError = ref<string | null>(null)

  let request = 0
  async function load(): Promise<void> {
    const mine = ++request
    now.value = clock()
    const { from, to } = range.value
    const [nowResult, timelineResult] = await Promise.allSettled([
      getMetricsNow(),
      getTimeline({ from: from.toISOString(), to: to.toISOString() }),
    ])
    if (mine !== request) return
    if (nowResult.status === 'fulfilled') {
      tiles.value = nowResult.value
      tilesError.value = null
    } else {
      tilesError.value = apiErrorMessage(nowResult.reason, 'De stand van nu kon niet worden geladen.')
    }
    if (timelineResult.status === 'fulfilled') {
      timeline.value = timelineResult.value
      loadError.value = null
    } else {
      loadError.value = apiErrorMessage(timelineResult.reason, 'De tijdlijn kon niet worden geladen.', {
        404: NO_DEVICE_MESSAGE,
      })
    }
    loading.value = false
  }

  const reloadSoon = useDebounceFn(() => load(), LIVE_RELOAD_MS)

  function choose(next: PeriodPreset): void {
    preset.value = next
    anchor.value = null
    void load()
  }

  function shift(direction: -1 | 1): void {
    if (preset.value === 'all') return
    const current = new Date(clock())
    const moved = shiftAnchor(preset.value, anchor.value ?? current, direction)
    anchor.value = moved.getTime() >= current.getTime() ? null : moved
    void load()
  }

  /** The date picker: that day (or the week up to it); today follows "nu" again. */
  function chooseDate(value: string): void {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
    if (!match) return
    const day = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]), 12)
    if (preset.value === 'hour' || preset.value === 'all') preset.value = 'today'
    anchor.value = dateInputValue(day) === dateInputValue(new Date(clock())) ? null : day
    void load()
  }

  // Live: a stored log chunk (`log_chunk`) or outing change (`outing`) reloads; game events also update at once.
  function onGameEvent(event: GameEventMessage): void {
    if (!isLive.value) return
    const { type: _type, ...gameEvent } = event
    const current = timeline.value
    if (current && !current.game.events.some((e) => e.id === gameEvent.id))
      current.game.events = [...current.game.events, gameEvent]
    void reloadSoon()
  }

  const { status: socketStatus } = useDeviceStream(() => {}, {
    onOuting: () => {
      if (isLive.value) void reloadSoon()
    },
    onLogChunk: () => {
      if (isLive.value) void reloadSoon()
    },
    onGameEvent,
    onReconnect: () => void load(),
  })

  // "nu" moves along: the red line every minute, a period that follows the clock reloads.
  let tick: ReturnType<typeof setInterval> | undefined
  onMounted(() => {
    void load()
    tick = setInterval(() => {
      now.value = clock()
      if (anchor.value === null && preset.value === 'hour') void load()
    }, 60 * 1000)
  })
  onBeforeUnmount(() => clearInterval(tick))

  const laneChoices = ref<LaneChoices>(readLaneChoices())
  function isCollapsed(lane: LaneRef): boolean {
    return laneChoices.value[lane.key] ?? lane.collapsedByDefault ?? false
  }
  function toggleLane(lane: LaneRef): void {
    laneChoices.value = { ...laneChoices.value, [lane.key]: !isCollapsed(lane) }
    writeLaneChoices(laneChoices.value)
  }
  /** Open a lane (a click on a tile); a lane that is open by default needs no choice. */
  function openLane(key: string): void {
    if (laneChoices.value[key] !== true) return
    laneChoices.value = { ...laneChoices.value, [key]: false }
    writeLaneChoices(laneChoices.value)
  }

  return {
    now,
    preset,
    range,
    isLive,
    canGoNext,
    tiles,
    timeline,
    loading,
    loadError,
    tilesError,
    socketStatus,
    laneChoices,
    isCollapsed,
    load,
    choose,
    shift,
    chooseDate,
    toggleLane,
    openLane,
  }
}
