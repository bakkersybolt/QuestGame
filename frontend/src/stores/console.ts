import { defineStore } from 'pinia'
import { ref } from 'vue'

import { apiErrorMessage, apiErrorStatus } from '@/composables/useApiError'
import { api } from '@/services/api'
import type { Console } from '@/types'

/**
 * The state of #2 Controlescherm: `idle` before the first load, `loading` during the first load, `ready` with
 * data, `not_linked` when no communicator is linked yet (409, for the admin), `error` when loading failed.
 */
export type ConsoleStatus = 'idle' | 'loading' | 'ready' | 'not_linked' | 'error'

/** Shown to the admin on a 409 of `GET /console` (error code table, sprint 5). */
export const NOT_LINKED_MESSAGE = 'Nog geen communicator gekoppeld'
/** The backend constant of a 404 on `POST /messages/{id}/read` (Besluit "Foutteksten (herzien in fase 1)"). */
export const MESSAGE_NOT_FOUND = 'Bericht niet gevonden'

/**
 * Everything of #2 in one answer (`GET /console`). The live stream `/console/stream` only signals that something
 * changed; `load()` then fetches the whole console again (one source of truth, no partial updates).
 */
export const useConsoleStore = defineStore('console', () => {
  const console = ref<Console | null>(null)
  const status = ref<ConsoleStatus>('idle')
  const error = ref<string | null>(null)
  let pending: Promise<void> | null = null
  let again = false

  async function fetchOnce(): Promise<void> {
    if (console.value === null) status.value = 'loading'
    try {
      console.value = (await api.get<Console>('/console')).data
      status.value = 'ready'
      error.value = null
    } catch (err) {
      if (apiErrorStatus(err) === 409) {
        console.value = null
        status.value = 'not_linked'
        error.value = null
        return
      }
      error.value = apiErrorMessage(err, 'Het controlescherm laden lukte niet.')
      // Keep showing the last console when a refresh fails; only without data it is an error screen.
      if (console.value === null) status.value = 'error'
    }
  }

  /**
   * Fetches `GET /console`. Signals that arrive while a request runs lead to exactly one more request afterwards,
   * so the screen always ends on the newest state without a request per signal.
   */
  async function load(): Promise<void> {
    if (pending) {
      again = true
      return pending
    }
    pending = (async () => {
      do {
        again = false
        await fetchOnce()
      } while (again)
    })().finally(() => {
      pending = null
    })
    return pending
  }

  /** Marks a message as read (`POST /messages/{id}/read`); rejects with the API error. */
  async function markRead(messageId: number): Promise<void> {
    await api.post(`/messages/${messageId}/read`)
    const current = console.value
    if (!current) return
    const now = new Date().toISOString()
    console.value = {
      ...current,
      messages: current.messages.map((m) => (m.id === messageId && m.read_at === null ? { ...m, read_at: now } : m)),
    }
  }

  function reset(): void {
    console.value = null
    status.value = 'idle'
    error.value = null
  }

  return { console, status, error, load, markRead, reset }
})
