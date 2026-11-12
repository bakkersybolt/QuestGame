/**
 * Outings (rondjes, #6 Rondjes and #7 Rondje; admin only), as the backend returns them
 * (`backend/app/schemas/outing.py`). Generated in `schema.d.ts`.
 *
 * Display rules (build plan sprint 6): duration `m:ss` under an hour, `u:mm` above; time outside in whole minutes
 * (rounded down); the outdoor score has 2 decimals, `>= 0.5` is "buiten"; energy a whole number 0-100.
 */
import type { components } from './schema'

type Schemas = components['schemas']

/** `receiving` (chunks still coming in) → `closed` → `evaluated`. */
export type OutingStatus = Schemas['OutingStatus']
/** One row of #6; the result fields stay null until the outing is evaluated. */
export type OutingListItem = Schemas['OutingListItem']
/** GET /outings: one page (`limit` 20, newest first) and the total for the paging. */
export type OutingList = Schemas['OutingList']
/** #7: the outing with its quest, result, timeline and the number of chunks received. */
export type Outing = Schemas['OutingRead']
export type OutingResult = Schemas['OutingResultRead']
/** A run: `start_s` from the start of the outing, `duration_s` with gaps of at most 2 s. */
export type OutingRun = Schemas['OutingRunRead']
/** Per minute: seconds still/walking/running and the outdoor score (0-1). */
export type TimelineMinute = Schemas['TimelineMinute']
/** Per requirement of the quest: asked, measured (null = nothing to measure) and met. */
export type RequirementResult = Schemas['RequirementResult']
/** `runs`, `still_seconds`, `outdoor_seconds` or `target_distance_m`. */
export type Requirement = Schemas['Requirement']

/** Query of GET /outings; `limit` at most 100 (422 above), `device` = a device_id. */
export interface OutingQuery {
  limit?: number
  offset?: number
  device?: string
}

/** The live event on `/devices/stream` after every stored chunk and status change of an outing. */
export interface OutingEvent {
  type: 'outing'
  /** The communicator of the outing; null when the device row is gone. */
  device_id: string | null
  outing_id: number
  status: OutingStatus
  chunks_received: number
}
