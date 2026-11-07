import { describe, expect, it } from 'vitest'

import { partsOfLog, summarize, tagMessages } from '@/lib/deviceParts'
import { makeComponents, makeRaw } from '@/test/fixtures/device'

describe('tagMessages', () => {
  it('links telemetry and live to the parts of their measurement keys', () => {
    const telemetry = makeRaw('telemetry', { uptime_ms: 1, data: { gps_sats: 3, mic_db: -50, heap: 1000 } })
    const live = makeRaw('live', { uptime_ms: 1, data: { accel_g: 1.01 } })
    const tags = tagMessages([telemetry, live])

    expect(tags.get(telemetry.seq)).toEqual(['gps', 'microphone'])
    expect(tags.get(live.seq)).toEqual(['imu'])
  })

  it('gives an ack the part of its command', () => {
    const cmd = makeRaw('cmd', { id: 'c1', name: 'test_gps', args: { minutes: 15 } })
    const other = makeRaw('cmd', { id: 'c2', name: 'ping', args: {} })
    const ack = makeRaw('ack', { id: 'c1', ok: true })
    const pingAck = makeRaw('ack', { id: 'c2', ok: true })
    const tags = tagMessages([cmd, other, ack, pingAck])

    expect(tags.get(cmd.seq)).toEqual(['gps'])
    expect(tags.get(ack.seq)).toEqual(['gps'])
    expect(tags.get(other.seq)).toEqual([])
    expect(tags.get(pingAck.seq)).toEqual([])
  })

  it('uses args.component of a command when there is one', () => {
    const cmd = makeRaw('cmd', { id: 'c3', name: 'diag', args: { component: 'microphone', seconds: 60 } })
    expect(tagMessages([cmd]).get(cmd.seq)).toEqual(['microphone'])
  })

  it('links a components message only to the parts that changed', () => {
    const first = makeRaw('components', { components: makeComponents() })
    const second = makeRaw('components', {
      components: makeComponents({ microphone: { state: 'error', detail: 'stil: 47/11 L=0' } }),
    })
    const tags = tagMessages([first, second])

    expect(tags.get(first.seq)).toHaveLength(12)
    expect(tags.get(second.seq)).toEqual(['microphone'])
  })

  it('still links a rejected message by what it parsed', () => {
    const bad = makeRaw('telemetry', { uptime_ms: -1, data: { gps_sats: 2 } }, { valid: false, error: 'x' })
    expect(tagMessages([bad]).get(bad.seq)).toEqual(['gps'])
  })
})

describe('partsOfLog', () => {
  it('prefers the component field of the firmware', () => {
    expect(partsOfLog({ level: 'info', msg: 'iets met gps', component: 'microphone' })).toEqual(['microphone'])
  })

  it('falls back to words in the message', () => {
    expect(partsOfLog({ level: 'info', msg: 'Microfoon proef CLK 47 DATA 11: L 0 R 0' })).toEqual(['microphone'])
    expect(partsOfLog({ level: 'info', msg: 'GPS-test gestart, 15 min' })).toEqual(['gps'])
    expect(partsOfLog({ level: 'info', msg: 'Wifi verbonden' })).toEqual([])
  })
})

describe('summarize', () => {
  it('shows only the keys of the selected part', () => {
    const telemetry = makeRaw('telemetry', { uptime_ms: 1, data: { gps_sats: 3, mic_db: -50 } })
    expect(summarize(telemetry)).toBe('gps_sats=3  mic_db=-50')
    expect(summarize(telemetry, 'gps')).toBe('gps_sats=3')
  })

  it('describes commands, acks and logs', () => {
    expect(summarize(makeRaw('cmd', { id: 'c', name: 'test_gps', args: { minutes: 5 } }))).toBe(
      'test_gps {"minutes":5}',
    )
    expect(summarize(makeRaw('ack', { id: 'c', ok: false, error: 'busy' }))).toBe('geweigerd: busy')
    expect(summarize(makeRaw('log', { level: 'warn', msg: 'hallo' }))).toBe('WARN hallo')
  })

  it('shows the raw text when the payload is no JSON', () => {
    const broken = makeRaw('log', {}, { parsed: null, raw: '{kapot', valid: false })
    expect(summarize(broken)).toBe('{kapot')
  })
})
