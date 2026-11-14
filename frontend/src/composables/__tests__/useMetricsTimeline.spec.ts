import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  ALL_FROM,
  COLLAPSED_STORAGE_KEY,
  dateInputValue,
  periodRange,
  readLaneChoices,
  shiftAnchor,
} from '@/composables/useMetricsTimeline'
import { defaultResolution } from '@/services/metrics'

// Local times: the periods follow the clock of the browser.
const NOW = new Date(2026, 10, 7, 15, 50)

describe('periodRange', () => {
  it('"1 uur" is the hour up to the anchor', () => {
    const { from, to } = periodRange('hour', NOW, NOW)
    expect(to).toEqual(NOW)
    expect(to.getTime() - from.getTime()).toBe(60 * 60 * 1000)
    expect(defaultResolution(from, to)).toBe('minute')
  })

  it('"Vandaag" is the calendar day, per minute', () => {
    const { from, to } = periodRange('today', NOW, NOW)
    expect(from).toEqual(new Date(2026, 10, 7))
    expect(to).toEqual(new Date(2026, 10, 8))
    expect(defaultResolution(from, to)).toBe('minute')
  })

  it('"7 dagen" ends with the day, per 15 minutes', () => {
    const { from, to } = periodRange('week', NOW, NOW)
    expect(from).toEqual(new Date(2026, 10, 1))
    expect(to).toEqual(new Date(2026, 10, 8))
    expect(defaultResolution(from, to)).toBe('15m')
  })

  it('"Alles" runs from the start of the PoC until now', () => {
    expect(periodRange('all', NOW, NOW)).toEqual({ from: ALL_FROM, to: NOW })
  })
})

describe('shiftAnchor', () => {
  it('moves by one period', () => {
    expect(shiftAnchor('hour', NOW, -1)).toEqual(new Date(2026, 10, 7, 14, 50))
    expect(shiftAnchor('today', NOW, -1)).toEqual(new Date(2026, 10, 6, 15, 50))
    expect(shiftAnchor('week', NOW, 1)).toEqual(new Date(2026, 10, 14, 15, 50))
  })

  it('gives the value of the date picker', () => {
    expect(dateInputValue(NOW)).toBe('2026-11-07')
  })
})

describe('readLaneChoices', () => {
  afterEach(() => {
    window.localStorage.clear()
    vi.restoreAllMocks()
  })

  it('reads the choices and ignores rubbish', () => {
    window.localStorage.setItem(COLLAPSED_STORAGE_KEY, JSON.stringify({ steps: true, battery_pct: false, x: 'y' }))
    expect(readLaneChoices()).toEqual({ steps: true, battery_pct: false })
    window.localStorage.setItem(COLLAPSED_STORAGE_KEY, '[not json')
    expect(readLaneChoices()).toEqual({})
  })

  it('works without storage (private window)', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    expect(readLaneChoices()).toEqual({})
  })
})
