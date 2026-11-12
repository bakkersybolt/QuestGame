/**
 * Test mode (development only, admin): the simulated communicator of `backend/app/testmode/`, as
 * `/api/v1/test-mode` returns it (`backend/app/schemas/test_mode.py`). Not in `schema.d.ts`: the routes exist
 * only with DEBUG on.
 */

export interface TestModeStatus {
  device_id: string
  /** The device exists in the database. */
  exists: boolean
  /** The simulator runs in this backend process (after `POST /test-mode/device`). */
  prepared: boolean
  connected: boolean
  connecting: boolean
  error: string | null
  login_code: string | null
  linked: boolean
  /** What the simulator heard on the retained topics `mode` and `compass`. */
  mode: string | null
  compass_mode: string | null
  /** Log minutes per real second; 0 = everything at once. */
  speed: number | null
  playing: boolean
  last_step: string | null
  /** Chunks of the running step not logged yet. */
  unlogged: number
  /** Chunks logged but not acknowledged by the backend yet. */
  pending: number
  sent: number
  acked: number
}

export interface TestOutingCreate {
  outdoor_minutes: number
  runs: number
  run_seconds: number
  place: 'outdoor' | 'doorstep'
}

export interface TestScenario {
  name: string
  steps: { name: string; description: string }[]
}
