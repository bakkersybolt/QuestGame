import { api } from '@/services/api'
import type { TestQuestCreate, TestQuestRead } from '@/types'

/** Calls of `/api/v1/player` for the admin (see `backend/app/api/v1/endpoints/player.py`). */

/**
 * Gives the linked player a test quest "Ga naar <plek>" (201): an open quest is cancelled, the compass of the
 * communicator points to the place. 404 = the place is gone, 409 = no communicator linked.
 */
export async function giveTestQuest(body: TestQuestCreate): Promise<TestQuestRead> {
  return (await api.post<TestQuestRead>('/player/test-quest', body)).data
}

/** Cancels the open test quest; 204 also when there is none. */
export async function stopTestQuest(): Promise<void> {
  await api.delete('/player/test-quest')
}
