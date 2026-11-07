import { describe, expect, it } from 'vitest'

import { summarize, tagMessages } from '@/lib/deviceParts'
import { diagHistory, diagSamples, hasDiag, satellitesFromNmea } from '@/lib/diag'
import { makeRaw } from '@/test/fixtures/device'

const GSV = [
  '$GPGSV,2,1,05,05,40,083,30,13,22,301,41,15,67,190,,18,05,040,12*4A',
  '$GPGSV,2,2,05,24,55,250,33*40',
  '$BDGSV,1,1,01,07,45,100,28*55',
  '$GNGGA,123519.000,,,,,1,08,0.9,,,,,,*5B',
]

describe('satellitesFromNmea', () => {
  it('reads every satellite of the GSV sentences, strongest first', () => {
    const satellites = satellitesFromNmea(GSV)
    expect(satellites).toHaveLength(6)
    expect(satellites[0]).toEqual({ system: 'GPS', id: '13', elevation: 22, azimuth: 301, snr: 41 })
    expect(satellites.find((s) => s.system === 'BeiDou')?.snr).toBe(28)
    // Seen but not received: no signal, last
    expect(satellites[satellites.length - 1]).toMatchObject({ id: '15', snr: null })
  })

  it('skips the signal id that NMEA 4.1 adds at the end (L76K)', () => {
    // Real sentences of the dev board on 2026-11-07
    const satellites = satellitesFromNmea([
      '$GPGSV,3,3,12,21,52,186,25,22,20,159,30,27,06,021,26,30,73,087,38,0*61',
      '$BDGSV,2,2,06,39,07,040,19,42,45,130,36,0*73',
    ])
    expect(satellites.map((s) => s.id)).toEqual(['30', '42', '22', '27', '21', '39'])
  })

  it('ignores anything that is not a list of sentences', () => {
    expect(satellitesFromNmea(undefined)).toEqual([])
    expect(satellitesFromNmea(['kapot', 3])).toEqual([])
  })
})

describe('diagSamples and diagHistory', () => {
  it('keeps the valid diag messages of one part and the course of its numbers', () => {
    const messages = [
      makeRaw('diag', { component: 'gps', uptime_ms: 1, data: { sats_used: 0, utc: '12:00:00', started: true } }),
      makeRaw('diag', { component: 'microphone', uptime_ms: 1, data: { level_dbfs: -50 } }),
      makeRaw('diag', { component: 'gps', uptime_ms: 2, data: { sats_used: 3 } }, { valid: false }),
      makeRaw('diag', { component: 'gps', uptime_ms: 3, data: { sats_used: 4, utc: '12:00:02', started: true } }),
    ]
    const samples = diagSamples(messages, 'gps')
    expect(samples.map((s) => s.data.sats_used)).toEqual([0, 4])
    expect(diagHistory(samples)).toEqual({ sats_used: [0, 4], started: [1, 1] })
    expect(hasDiag('gps') && hasDiag('microphone') && !hasDiag('imu')).toBe(true)
  })

  it('files diag messages and the diag command under their part', () => {
    const cmd = makeRaw('cmd', { id: 'd1', name: 'diag', args: { component: 'gps', seconds: 120 } })
    const ack = makeRaw('ack', { id: 'd1', ok: true })
    const diag = makeRaw('diag', { component: 'microphone', uptime_ms: 1, data: { level_dbfs: -50, nmea: [] } })
    const tags = tagMessages([cmd, ack, diag])
    expect(tags.get(cmd.seq)).toEqual(['gps'])
    expect(tags.get(ack.seq)).toEqual(['gps'])
    expect(tags.get(diag.seq)).toEqual(['microphone'])
    expect(summarize(diag)).toBe('microphone: level_dbfs=-50 · 0 NMEA-zinnen')
  })
})
