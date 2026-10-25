import { computed, ref } from 'vue'

import { apiErrorMessage, type ApiErrorMessages } from '@/composables/useApiError'
import * as playAreaApi from '@/services/playArea'
import type { FetchOsmResult, GeoJsonPolygon, Place, PlaceUpdate, PlayArea } from '@/types'

/**
 * Dutch texts per call and status (the foutcodetabel in the sprint plan). The frontend never shows the backend
 * `detail`; where one status means two things (409, 422) the call picks the right text here.
 */
export const PLAY_AREA_MESSAGES = {
  save: {
    422: 'Controleer de invoer: de grens mag zichzelf niet snijden en is hooguit 25 km² groot.',
  },
  fetchOsm: {
    409: 'Teken eerst je speelveld',
    502: 'De plekken konden niet worden opgehaald, probeer het later opnieuw',
  },
  geocode: {
    502: 'Het adres kon niet worden gezocht, probeer het later opnieuw',
  },
  addPlace: {
    409: 'Teken eerst je speelveld',
    422: 'Deze plek ligt buiten het speelveld',
  },
  enablePlace: {
    404: 'Niet gevonden',
    422: 'Deze plek ligt buiten het speelveld',
  },
  disablePlace: {
    404: 'Niet gevonden',
  },
  renamePlace: {
    404: 'Niet gevonden',
  },
  // Sprint 2: an OSM target is dismissed instead of refused, so no 409 any more
  deletePlace: {
    404: 'Niet gevonden',
  },
  refreshMap: {
    409: 'Teken eerst je speelveld',
    502: 'De kaart kon niet worden opgehaald, probeer het later opnieuw',
  },
  movePlace: {
    404: 'Niet gevonden',
    422: 'Deze plek ligt buiten het speelveld',
  },
  changePlaceKind: {
    404: 'Niet gevonden',
  },
  addYardFeature: {
    409: 'Teken eerst je speelveld',
    422: 'Controleer de invoer',
  },
  updateYardFeature: {
    404: 'Niet gevonden',
    422: 'Controleer de invoer',
  },
  deleteYardFeature: {
    404: 'Niet gevonden',
  },
  loadMap: {
    409: 'Teken eerst je speelveld',
  },
} as const satisfies Record<string, ApiErrorMessages>

/** What saving the boundary changed: how many places went off because they fell outside it. */
export interface SaveResult {
  switchedOff: number
}

/**
 * The state of screen #5 Speelveld: the play area with its places, loading and errors, and the actions. Every
 * action updates the state with the answer of the backend (no reload, no WebSocket). Actions throw API errors;
 * the screen shows them (toast or form) with the texts of `PLAY_AREA_MESSAGES`.
 */
export function usePlayArea() {
  const playArea = ref<PlayArea | null>(null)
  const loading = ref(true)
  const loadError = ref<string | null>(null)
  /** The last fetch from OpenStreetMap found nothing and there are no places at all. */
  const nothingFound = ref(false)
  const saving = ref(false)
  const fetching = ref(false)

  const places = computed<Place[]>(() => playArea.value?.places ?? [])
  const hasBoundary = computed(() => !!playArea.value?.boundary)

  async function load(): Promise<void> {
    loading.value = true
    loadError.value = null
    try {
      playArea.value = await playAreaApi.getPlayArea()
    } catch (error) {
      loadError.value = apiErrorMessage(error, 'Het speelveld kon niet worden geladen.')
    } finally {
      loading.value = false
    }
  }

  function current(): PlayArea {
    if (!playArea.value) throw new Error('The play area is not loaded')
    return playArea.value
  }

  function setPlaces(next: Place[]): void {
    playArea.value = { ...current(), places: next }
    if (next.length > 0) nothingFound.value = false
  }

  async function saveBoundary(boundary: GeoJsonPolygon): Promise<SaveResult> {
    const before = current()
    saving.value = true
    try {
      const saved = await playAreaApi.updatePlayArea({ name: before.name, boundary })
      const wasOn = new Set(before.places.filter((p) => p.enabled).map((p) => p.id))
      const switchedOff = saved.places.filter((p) => !p.enabled && wasOn.has(p.id)).length
      playArea.value = saved
      return { switchedOff }
    } finally {
      saving.value = false
    }
  }

  async function fetchOsm(): Promise<FetchOsmResult> {
    fetching.value = true
    try {
      const result = await playAreaApi.fetchOsmPlaces()
      setPlaces(result.places)
      nothingFound.value = result.added === 0 && result.places.length === 0
      return result
    } finally {
      fetching.value = false
    }
  }

  /** A new own place is added at the end; the backend order applies again after the next load. */
  async function addPlace(name: string, lat: number, lon: number): Promise<Place> {
    const created = await playAreaApi.createPlace({ name, lat, lon })
    setPlaces([...current().places, created])
    return created
  }

  /** The place keeps its position in the list, so a switch does not jump away under the cursor. */
  async function updatePlace(placeId: number, update: PlaceUpdate): Promise<Place> {
    const updated = await playAreaApi.updatePlace(placeId, update)
    setPlaces(current().places.map((p) => (p.id === updated.id ? updated : p)))
    return updated
  }

  async function removePlace(placeId: number): Promise<void> {
    await playAreaApi.deletePlace(placeId)
    setPlaces(current().places.filter((p) => p.id !== placeId))
  }

  return {
    playArea,
    places,
    hasBoundary,
    loading,
    loadError,
    nothingFound,
    saving,
    fetching,
    load,
    saveBoundary,
    fetchOsm,
    addPlace,
    updatePlace,
    removePlace,
  }
}
