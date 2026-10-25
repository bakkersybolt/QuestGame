import { ref } from 'vue'

import { apiErrorMessage } from '@/composables/useApiError'
import { PLAY_AREA_MESSAGES } from '@/composables/usePlayArea'
import * as playAreaApi from '@/services/playArea'
import type { Playfield } from '@/types'

/**
 * The game map of step 4: the SVG from the backend and the download of `playfield.json`. The view calls `reload()`
 * after every change to targets or yard features.
 */
export function usePlayfieldMap() {
  const svg = ref<string | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const downloading = ref(false)

  async function reload(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      svg.value = await playAreaApi.getMapSvg()
    } catch (err) {
      svg.value = null
      error.value = apiErrorMessage(err, 'De kaart kon niet worden geladen.', PLAY_AREA_MESSAGES.loadMap)
    } finally {
      loading.value = false
    }
  }

  /** Fetches `playfield.json` and offers it as a file; throws an API error (the view shows a toast). */
  async function downloadPlayfield(): Promise<Playfield> {
    downloading.value = true
    try {
      const playfield = await playAreaApi.getPlayfieldJson()
      const blob = new Blob([JSON.stringify(playfield, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'playfield.json'
      link.click()
      URL.revokeObjectURL(url)
      return playfield
    } finally {
      downloading.value = false
    }
  }

  return { svg, loading, error, downloading, reload, downloadPlayfield }
}
