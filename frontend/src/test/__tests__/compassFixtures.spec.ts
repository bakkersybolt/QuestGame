import { describe, expect, it } from 'vitest'

import {
  compassQuestTarget,
  deviceCompassNorth,
  deviceCompassOff,
  deviceCompassQuest,
  deviceCompassUnlinked,
  makeTargetTelemetryEvent,
  telemetryHeadingOnly,
  telemetryWithTarget,
  testQuestRead,
} from '@/test/fixtures/compass'
import { makeDevice } from '@/test/fixtures/device'
import { places } from '@/test/fixtures/playArea'

describe('compass fixtures', () => {
  it('have the three compass states on the linked communicator', () => {
    expect(deviceCompassOff.compass).toEqual({ mode: 'off', target: null })
    expect(deviceCompassNorth.compass.mode).toBe('north')
    expect(deviceCompassQuest.compass.target).toMatchObject({ place_name: 'de grote eik', radius_m: 10 })
    expect(deviceCompassUnlinked.player_id).toBeNull()
    expect(makeDevice().compass).toEqual({ mode: 'quest', target: null })
  })

  it('point to a place of the play area fixture', () => {
    const place = places.find((p) => p.id === compassQuestTarget.target?.place_id)
    expect(place?.name).toBe(testQuestRead.place_name)
    expect(testQuestRead.instruction).toBe('Ga naar de grote eik. Volg het licht van je communicator.')
  })

  it('have telemetry with heading and distance', () => {
    expect(telemetryWithTarget.data).toMatchObject({ heading_deg: 87.5, target_distance_m: 35 })
    expect(telemetryHeadingOnly.data).not.toHaveProperty('target_distance_m')
    expect(makeTargetTelemetryEvent(10).data.target_distance_m).toBe(10)
  })
})
