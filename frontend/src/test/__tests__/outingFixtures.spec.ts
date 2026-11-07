import { describe, expect, it } from 'vitest'

import {
  outingEvaluated,
  outingNoWeather,
  outingNotFound,
  outingPartial,
  outingReceiving,
  outingStillReceiving,
  outingsEmpty,
  outingsPage,
} from '@/test/fixtures/outings'
import type { Outing, OutingList } from '@/types'

/** The display rules of sprint 6 that every fixture must keep (types are checked by `npm run lint`). */
function checkOuting(outing: Outing): void {
  for (const row of outing.timeline) {
    const { s, w, r } = row.activity
    expect(s + w + r).toBeLessThanOrEqual(60)
    expect(row.outdoor_score).toBeGreaterThanOrEqual(0)
    expect(row.outdoor_score).toBeLessThanOrEqual(1)
    expect(Math.round(row.outdoor_score * 100) / 100).toBe(row.outdoor_score)
  }
  if (outing.result) {
    expect(Number.isInteger(outing.result.energy_gained)).toBe(true)
    expect(outing.timeline).toHaveLength(Math.ceil(minutes(outing)))
    const runs = outing.timeline.reduce((sum, row) => sum + row.activity.r, 0)
    expect(runs).toBeLessThanOrEqual(outing.result.runs.reduce((sum, run) => sum + run.duration_s, 0))
  }
}

function minutes(outing: Outing): number {
  if (!outing.ended_at) return 0
  return (Date.parse(outing.ended_at) - Date.parse(outing.started_at)) / 60_000
}

function checkPage(page: OutingList): void {
  const starts = page.items.map((item) => Date.parse(item.started_at))
  expect(starts).toEqual([...starts].sort((a, b) => b - a))
  expect(page.total).toBeGreaterThanOrEqual(page.items.length)
}

describe('outing fixtures (sprint 6)', () => {
  it('keep the display rules', () => {
    for (const outing of [outingEvaluated, outingPartial, outingReceiving, outingNoWeather]) checkOuting(outing)
    checkPage(outingsPage)
    checkPage(outingsEmpty)
  })

  it('have one fixture per state of #7', () => {
    expect(outingEvaluated.result?.details).toEqual([{ requirement: 'runs', asked: 3, measured: 3, met: true }])
    expect(outingEvaluated.result?.energy_gained).toBe(30)
    expect(outingPartial.result?.details[0]).toMatchObject({ measured: 2, met: false })
    expect(outingPartial.result?.runs.map((run) => run.duration_s)).toEqual([18, 25, 15])
    expect(outingPartial.result?.energy_gained).toBe(20)
    expect([outingReceiving.status, outingReceiving.result, outingReceiving.chunks_received]).toEqual([
      'receiving',
      null,
      12,
    ])
    expect(outingReceiving.ended_at).toBeNull()
    expect(outingNoWeather.result?.weather_used).toBe(false)
    expect([outingNotFound.status, outingStillReceiving.status]).toEqual([404, 409])
  })

  it('have the states of #6', () => {
    expect(outingsEmpty).toEqual({ items: [], total: 0 })
    expect(outingsPage.items.map((item) => [item.status, item.quest_type !== null, item.passed])).toEqual([
      ['evaluated', true, true],
      ['closed', false, null],
      ['evaluated', true, false],
    ])
  })
})
