import { describe, expect, it } from 'vitest'

import { previewOneChanges, timelineAfternoon, timelineEmpty } from '@/test/fixtures/metrics'
import type { Timeline } from '@/types'

import {
  buildLanes,
  describeMoment,
  energySteps,
  modeSegments,
  ms,
  previewMarks,
  questBars,
  storyPoints,
} from '../timelineModel'
import {
  buildTimelineOption,
  outingAreaName,
  outingIdFromName,
  readTimelineColors,
  timelineHeight,
} from '../timelineOption'

const NOW = ms('2026-11-07T14:50:00Z')
const colors = readTimelineColors()

describe('timeline lanes', () => {
  it('has the lanes of the design without the distance to a target when there was none', () => {
    const keys = buildLanes(timelineAfternoon).map((l) => l.key)
    expect(keys).toEqual([
      'activity',
      'steps',
      'gps_sats',
      'wifi_rssi',
      'temp_c',
      'humidity',
      'battery_pct',
      // The step counter of the telemetry (since boot), as the backend sends it: another telemetry lane
      'telemetry:steps',
      'outdoor_score',
      'inout',
      'runs',
      'outing',
      'energy',
      'quest',
      'story',
      'mode',
    ])
  })

  it('adds other telemetry as lanes that are closed by default', () => {
    const slot = { ...timelineAfternoon.sensors[0]!, values: { mic_db: { avg: 40, min: 38, max: 44 } } }
    const lanes = buildLanes({ ...timelineAfternoon, sensors: [slot] })
    expect(lanes.find((l) => l.key === 'telemetry:mic_db')).toMatchObject({ label: 'Geluid', collapsedByDefault: true })
  })
})

describe('game layer', () => {
  it('builds the energy stair from the start value and every change', () => {
    expect(energySteps(timelineAfternoon)).toEqual([
      { at: ms('2026-11-07T14:00:00Z'), value: 5, change: null },
      { at: ms('2026-11-07T14:30:00Z'), value: 35, change: '5% → 35%' },
    ])
    expect(energySteps(timelineEmpty)).toEqual([])
  })

  it('closes the quest open at the start with its outcome and keeps the next one open until now', () => {
    expect(questBars(timelineAfternoon, NOW)).toEqual([
      { questId: 1, start: ms('2026-11-07T14:00:00Z'), end: ms('2026-11-07T14:30:00Z'), outcome: 'completed' },
      { questId: 2, start: ms('2026-11-07T14:30:00Z'), end: NOW, outcome: 'open' },
    ])
  })

  it('shows the head strip from the mode at the start and story points per message', () => {
    expect(modeSegments(timelineAfternoon, NOW)).toEqual([
      { mode: 'low_energy', start: ms('2026-11-07T14:00:00Z'), end: NOW },
    ])
    const withMessage: Timeline = {
      ...timelineAfternoon,
      game: {
        ...timelineAfternoon.game,
        events: [
          ...timelineAfternoon.game.events,
          {
            id: 9,
            player_id: 1,
            occurred_at: '2026-11-07T14:40:00Z',
            kind: 'mode_changed',
            detail: { mode: 'connected' },
          },
          { id: 10, player_id: 1, occurred_at: '2026-11-07T14:41:00Z', kind: 'guardian_revealed' },
        ],
      },
    }
    expect(modeSegments(withMessage, NOW).map((s) => s.mode)).toEqual(['low_energy', 'connected'])
    expect(storyPoints(withMessage)).toEqual([{ at: ms('2026-11-07T14:41:00Z'), label: 'Wachter onthuld' }])
  })
})

describe('trial calculation', () => {
  it('marks only the outings in this timeline, with the new share outside and runs', () => {
    expect(previewMarks(timelineAfternoon, previewOneChanges)).toEqual([
      { outingId: 1, start: ms('2026-11-07T14:10:00Z'), end: ms('2026-11-07T14:22:00Z'), outdoorShare: 1, runs: 3 },
    ])
    expect(previewMarks(timelineAfternoon, null)).toEqual([])
  })
})

describe('crosshair', () => {
  it('lists the sensors, weather, outdoor score, energy and quest of one minute', () => {
    const rows = Object.fromEntries(describeMoment(timelineAfternoon, ms('2026-11-07T14:12:30Z'), NOW))
    expect(rows).toMatchObject({
      Stappen: '110',
      'GPS-satellieten': '8',
      'Thuis-wifi': 'niet gezien',
      Temperatuur: '9,5 °C',
      'Buiten-score': '1,00',
      Energie: '5%',
      Opdracht: '#1 · Gehaald',
    })
  })
})

describe('ECharts option', () => {
  const lanes = buildLanes(timelineAfternoon)

  it('has one grid with a linked time axis per open lane', () => {
    const option = buildTimelineOption({ timeline: timelineAfternoon, lanes, now: NOW, colors })
    expect(option.grid).toHaveLength(lanes.length)
    expect(option.xAxis).toHaveLength(lanes.length)
    expect(option.axisPointer).toMatchObject({ link: [{ xAxisIndex: 'all' }] })
    expect(timelineHeight(lanes)).toBeGreaterThan(timelineHeight(lanes.slice(0, 3)))
  })

  it('makes outings clickable by name and draws "log binnen", "beoordeeld" and "nu"', () => {
    const option = buildTimelineOption({ timeline: timelineAfternoon, lanes, now: NOW, colors })
    const series = option.series as Array<{
      id: string
      markArea?: { data: unknown[] }
      markLine?: { data: unknown[] }
    }>
    const outing = series.find((s) => s.id === 'outing')!
    const names = (outing.markArea!.data as Array<[{ name: string }]>).map(([start]) => start.name)
    expect(names).toEqual([outingAreaName(1), outingAreaName(2)])
    expect(outingIdFromName('outing-2')).toBe(2)
    expect(outingIdFromName('telt mee')).toBeNull()
    const lines = series.find((s) => s.id === 'activity:backdrop')!.markLine!.data as Array<{ name: string }>
    expect(lines.map((l) => l.name)).toEqual(['log binnen', 'beoordeeld', 'nu'])
  })

  it('adds the trial calculation as dashed lines only when there is one', () => {
    const ids = (preview: typeof previewOneChanges | null) =>
      (
        buildTimelineOption({ timeline: timelineAfternoon, lanes, now: NOW, colors, preview }).series as Array<{
          id: string
        }>
      ).map((s) => s.id)
    expect(ids(null)).not.toContain('outdoor_score:preview')
    expect(ids(previewOneChanges)).toEqual(expect.arrayContaining(['outdoor_score:preview', 'runs:preview']))
  })

  it('shows the time of a moment in the tooltip, escaped', () => {
    const option = buildTimelineOption({ timeline: timelineAfternoon, lanes, now: NOW, colors })
    const formatter = (option.tooltip as { formatter: (p: unknown) => string }).formatter
    const html = formatter([{ axisValue: ms('2026-11-07T14:12:00Z') }])
    expect(html).toContain('15:12')
    expect(html).toContain('Buiten-score')
    expect(formatter([])).toBe('')
  })
})
