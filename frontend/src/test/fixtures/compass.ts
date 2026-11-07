/**
 * Compass on the led ring (sprint 5b), typed with `@/types`. The same shapes as the backend
 * (`backend/app/services/compass.py`, `backend/app/schemas/player.py`) and the scenario
 * `make_linked_player_with_place` + `make_go_to_place_quest` in `backend/tests/factories.py`.
 * The target is place 4 "de grote eik" of `places` in `./playArea`, so a place list and the target agree.
 */
import type { CompassState, Device, DeviceEvent, TelemetryPoint, TestQuestCreate, TestQuestRead } from '@/types'

import type { ApiErrorFixture } from './console'
import { deviceLinked } from './console'
import { AT, EVENT_AT, makeDevice } from './device'

/** The place of the test quest (`places[1]` in `./playArea`). */
export const TARGET_PLACE = { id: 4, name: 'de grote eik' } as const
export const TEST_QUEST_ID = 12

export const compassOff: CompassState = { mode: 'off', target: null }
export const compassNorth: CompassState = { mode: 'north', target: null }
/** Mode quest without an open quest to a place (e.g. only the onboarding quest): the ring shows the head. */
export const compassQuestNoTarget: CompassState = { mode: 'quest', target: null }
/** Mode quest with the open test quest: "Wijst naar: de grote eik (straal 10 m)". */
export const compassQuestTarget: CompassState = {
  mode: 'quest',
  target: { quest_id: TEST_QUEST_ID, place_id: TARGET_PLACE.id, place_name: TARGET_PLACE.name, radius_m: 10 },
}

/** #9 card Kompas: the linked communicator (`deviceLinked`) in each compass state. */
export const deviceCompassOff: Device = { ...deviceLinked, compass: compassOff }
export const deviceCompassNorth: Device = { ...deviceLinked, compass: compassNorth }
export const deviceCompassQuest: Device = { ...deviceLinked, compass: compassQuestTarget }
/** Not linked: no test quest possible ("Er is geen communicator gekoppeld."). */
export const deviceCompassUnlinked: Device = makeDevice({
  device_id: 'comm-1',
  name: 'Communicator',
  login_code: '3751',
  player_id: null,
  mode: 'unlinked',
  compass: compassQuestNoTarget,
})

/** POST /player/test-quest with the default radius. */
export const testQuestCreate: TestQuestCreate = { place_id: TARGET_PLACE.id, radius_m: 10 }
/** 201 of POST /player/test-quest. */
export const testQuestRead: TestQuestRead = {
  id: TEST_QUEST_ID,
  place_id: TARGET_PLACE.id,
  place_name: TARGET_PLACE.name,
  radius_m: 10,
  instruction: 'Ga naar de grote eik. Volg het licht van je communicator.',
}

/** Errors of POST /player/test-quest (error code table in the sprint 5b build plan). */
export const testQuestPlaceGone: ApiErrorFixture = {
  status: 404,
  detail: 'De plek bestaat niet (meer) of is verborgen',
}
export const testQuestNoDevice: ApiErrorFixture = { status: 409, detail: 'Er is geen communicator gekoppeld.' }

/** GET /devices/{id}/telemetry: heading and distance to the target (compass mode target with a GPS fix). */
export const telemetryWithTarget: TelemetryPoint = {
  received_at: AT,
  uptime_ms: 60_000,
  data: { heading_deg: 87.5, target_distance_m: 35, target_bearing_deg: 120, gps_sats: 7, battery_pct: 81 },
}
/** Mode north (or no fix): a heading, no distance. */
export const telemetryHeadingOnly: TelemetryPoint = {
  received_at: AT,
  uptime_ms: 30_000,
  data: { heading_deg: 3, gps_sats: 0, battery_pct: 82 },
}

/** The same measurements as a `telemetry` event on `/devices/stream` (the simulator: 5 m closer per message). */
export function makeTargetTelemetryEvent(distance: number): Extract<DeviceEvent, { type: 'telemetry' }> {
  return {
    type: 'telemetry',
    device_id: 'comm-1',
    at: EVENT_AT,
    uptime_ms: 60_000,
    data: { heading_deg: 87.5, target_distance_m: distance, target_bearing_deg: 120 },
  }
}
