import { api } from '@/services/api'
import type { Outing, OutingList, OutingQuery } from '@/types'

/** Calls of `/api/v1/outings` (admin; see `backend/app/api/v1/endpoints/outings.py`). */

/** #6: one page, newest first; `device` filters on a device_id. 422 for `limit` > 100 or `offset` < 0. */
export async function listOutings(query: OutingQuery = {}): Promise<OutingList> {
  return (await api.get<OutingList>('/outings', { params: query })).data
}

/** #7: one outing; 404 = it does not exist (any more). */
export async function getOuting(outingId: number): Promise<Outing> {
  return (await api.get<Outing>(`/outings/${outingId}`)).data
}

/**
 * "Opnieuw berekenen": measures the outing again (never changes energy or quests). 404 = gone, 409 = still
 * receiving chunks.
 */
export async function evaluateOuting(outingId: number): Promise<Outing> {
  return (await api.post<Outing>(`/outings/${outingId}/evaluate`)).data
}
