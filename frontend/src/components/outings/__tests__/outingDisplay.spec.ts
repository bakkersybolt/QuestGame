import { describe, expect, it } from 'vitest'

import {
  formatAsked,
  formatDuration,
  formatMeasured,
  formatOutdoor,
  formatScore,
  isOutdoor,
  outingSeconds,
  resultLook,
  runMinimum,
} from '@/components/outings/outingDisplay'
import { firstQuest, seriesStep1Quest } from '@/test/fixtures/console'

describe('outingDisplay', () => {
  it('writes a duration as m:ss under an hour and u:mm above', () => {
    expect(formatDuration(0)).toBe('0:00')
    expect(formatDuration(125)).toBe('2:05')
    expect(formatDuration(3599)).toBe('59:59')
    expect(formatDuration(3600)).toBe('1:00')
    expect(formatDuration(3900 + 59)).toBe('1:05')
  })

  it('rounds the time outside down to whole minutes', () => {
    expect(formatOutdoor(719)).toBe('11 min')
    expect(formatOutdoor(720)).toBe('12 min')
    expect(formatOutdoor(null)).toBe('–')
  })

  it('has no duration while the outing has no end', () => {
    expect(outingSeconds({ started_at: '2026-11-07T14:10:00Z', ended_at: null })).toBeNull()
    expect(outingSeconds({ started_at: '2026-11-07T14:10:00Z', ended_at: '2026-11-07T14:22:30Z' })).toBe(750)
  })

  it('counts a score from 0.5 as outside, with a Dutch comma', () => {
    expect(isOutdoor(0.5)).toBe(true)
    expect(isOutdoor(0.49)).toBe(false)
    expect(formatScore(0.65)).toBe('0,65')
  })

  it('names the result', () => {
    expect(resultLook({ status: 'receiving', passed: null, fraction: null }).label).toBe('Stukken komen binnen')
    expect(resultLook({ status: 'evaluated', passed: null, fraction: null }).label).toBe('Geen opdracht')
    expect(resultLook({ status: 'evaluated', passed: true, fraction: 1 })).toEqual({
      label: 'Gehaald',
      tone: 'success',
    })
    expect(resultLook({ status: 'evaluated', passed: false, fraction: 0.6667 })).toEqual({
      label: 'Deels (67%)',
      tone: 'warning',
    })
    expect(resultLook({ status: 'evaluated', passed: false, fraction: 0 }).label).toBe('Niet gehaald')
  })

  it('writes asked and measured in the unit of the requirement', () => {
    expect(formatAsked({ requirement: 'target_distance_m', asked: 10, measured: 4.4, met: true })).toBe('≤ 10 m')
    expect(formatMeasured({ requirement: 'target_distance_m', asked: 10, measured: null, met: false })).toBe(
      'niet gemeten',
    )
    expect(formatAsked({ requirement: 'outdoor_seconds', asked: 600, measured: 540, met: false })).toBe('10 min')
    expect(formatMeasured({ requirement: 'still_seconds', asked: 30, measured: 31, met: true })).toBe('31 s')
  })

  it('knows the minimum run only for run_intervals', () => {
    expect(runMinimum(firstQuest)).toBe(18)
    expect(runMinimum(seriesStep1Quest)).toBeNull()
    expect(runMinimum(null)).toBeNull()
  })
})
