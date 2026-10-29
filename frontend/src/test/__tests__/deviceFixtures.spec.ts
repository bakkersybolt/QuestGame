import { describe, expect, it } from 'vitest'

import { makeCommand, makeDevice, makeInfoEvent, makeLiveEvent } from '@/test/fixtures/device'

describe('device fixtures', () => {
  it('builds a FireBeetle that started normally', () => {
    expect(makeDevice()).toMatchObject({ board: 'firebeetle2-esp32s3', reset_reason: 'power_on' })
    expect(makeInfoEvent({ reset_reason: 'ota_rollback' }).reset_reason).toBe('ota_rollback')
  })

  it('builds live events with the live measurements and a ping without ack', () => {
    expect(Object.keys(makeLiveEvent().data)).toEqual(['heap', 'psram_free', 'rssi', 'chip_temp_c'])
    expect(makeCommand()).toMatchObject({ name: 'ping', acked_at: null, latency_ms: null })
  })
})
