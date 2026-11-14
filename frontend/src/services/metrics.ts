import { api } from '@/services/api'
import type { MetricsNow, Resolution, Timeline, TimelineQuery } from '@/types'

/** Calls of `/api/v1/metrics` (admin; see `backend/app/api/v1/endpoints/metrics.py`). */

const DAY_MS = 24 * 60 * 60 * 1000

/**
 * The resolution for a period when none is chosen; the same table as `default_resolution` in
 * `backend/app/schemas/metrics.py`: ≤ 1 day per minute, ≤ 7 days per 15 minutes, ≤ 31 days per hour, else per day.
 */
export function defaultResolution(from: Date, to: Date): Resolution {
  const length = to.getTime() - from.getTime()
  if (length <= DAY_MS) return 'minute'
  if (length <= 7 * DAY_MS) return '15m'
  if (length <= 31 * DAY_MS) return 'hour'
  return 'day'
}

/** The tiles "Nu": communicator, energy, open quest, battery and sensors that are not ok. */
export async function getMetricsNow(): Promise<MetricsNow> {
  return (await api.get<MetricsNow>('/metrics/now')).data
}

/** The timeline of [from, to); 404 = the communicator does not exist (any more), 422 = from ≥ to. */
export async function getTimeline(query: TimelineQuery): Promise<Timeline> {
  return (await api.get<Timeline>('/metrics/timeline', { params: query })).data
}
