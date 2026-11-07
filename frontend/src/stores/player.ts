import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '@/services/api'
import type { Player, PlayerUpdate } from '@/types'

/**
 * The one player (`/api/v1/player`), for the admin screens #8 Instellingen and #9 Koppeling. Every call rejects
 * with the API error; the screen shows it in Dutch (error code table, sprint 5).
 */
export const usePlayerStore = defineStore('player', () => {
  const player = ref<Player | null>(null)

  async function load(): Promise<Player> {
    const data = (await api.get<Player>('/player')).data
    player.value = data
    return data
  }

  /** Replaces name and age (`null` clears the age). */
  async function save(update: PlayerUpdate): Promise<Player> {
    const data = (await api.put<Player>('/player', update)).data
    player.value = data
    return data
  }

  /**
   * Starts the onboarding over: the backend clears guardians, meters, messages and quests, unlinks the
   * communicator(s) and keeps their code. Answers 204, so the player is fetched again afterwards.
   */
  async function resetOnboarding(): Promise<Player> {
    await api.post('/player/reset-onboarding')
    return load()
  }

  return { player, load, save, resetOnboarding }
})
