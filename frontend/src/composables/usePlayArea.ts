import { computed, ref } from 'vue'

import { apiErrorMessage, type ApiErrorMessages } from '@/composables/useApiError'
import * as playAreaApi from '@/services/playArea'
import type { LatLon } from '@/lib/places'
import type {
  FetchOsmResult,
  GeoJsonPolygon,
  MapRefreshResult,
  Place,
  PlaceUpdate,
  PlayArea,
  PlayAreaUpdate,
  YardFeature,
  YardFeatureCreate,
  YardFeatureUpdate,
} from '@/types'

/**
 * Dutch texts per call and status (the foutcodetabel in the sprint plan). The frontend never shows the backend
 * `detail`; where one status means two things (409, 422) the call picks the right text here.
 */
export const PLAY_AREA_MESSAGES = {
  save: {
    422: 'Controleer de invoer: de grens mag zichzelf niet snijden en is hooguit 25 km² groot, de straal ligt tussen 20 en 150 m en de marge is kleiner dan de straal.',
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
 * What stap 1 Grenzen changed; only the given fields are sent (PATCH semantics of `PUT /play-area`).
 * `base: null` clears the base (the centroid of the polygon applies again).
 */
export interface BoundaryChanges {
  boundary?: GeoJsonPolygon
  address?: string | null
  base?: LatLon | null
  radiusM?: number
  warningMarginM?: number
}

/** The body of `PUT /play-area` for `changes`, always with the name. */
export function boundaryUpdate(name: string, changes: BoundaryChanges): PlayAreaUpdate {
  const update: PlayAreaUpdate = { name }
  if (changes.boundary) update.boundary = changes.boundary
  if (changes.address !== undefined) update.address = changes.address
  if (changes.base !== undefined) {
    update.base_lat = changes.base?.lat ?? null
    update.base_lon = changes.base?.lon ?? null
  }
  if (changes.radiusM !== undefined) update.radius_m = changes.radiusM
  if (changes.warningMarginM !== undefined) update.warning_margin_m = changes.warningMarginM
  return update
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

  const yardFeatures = computed<YardFeature[]>(() => playArea.value?.yard_features ?? [])

  function setYardFeatures(next: YardFeature[]): void {
    playArea.value = { ...current(), yard_features: next }
  }

  /** Polygon, address, base, radius and margin of stap 1; the answer replaces the whole play area. */
  async function saveBoundary(changes: BoundaryChanges): Promise<SaveResult> {
    const before = current()
    saving.value = true
    try {
      const saved = await playAreaApi.updatePlayArea(boundaryUpdate(before.name, changes))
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

  /**
   * Put a copy of an item back in the state, so the map redraws it at its saved position (a marker or shape that
   * was dragged but refused by the backend jumps back).
   */
  function redrawPlace(placeId: number): void {
    setPlaces(current().places.map((p) => (p.id === placeId ? { ...p } : p)))
  }

  function redrawYardFeature(featureId: number): void {
    setYardFeatures(current().yard_features.map((f) => (f.id === featureId ? { ...f } : f)))
  }

  /**
   * Drag a target on the map. The answer (new distance, direction and maybe number) replaces it; on an error the
   * target jumps back to its saved position and the error is thrown.
   */
  async function movePlace(placeId: number, point: LatLon): Promise<Place> {
    try {
      return await updatePlace(placeId, { lat: point.lat, lon: point.lon })
    } catch (error) {
      redrawPlace(placeId)
      throw error
    }
  }

  async function addYardFeature(feature: YardFeatureCreate): Promise<YardFeature> {
    const created = await playAreaApi.createYardFeature(feature)
    setYardFeatures([...current().yard_features, created])
    return created
  }

  /** On an error the feature is drawn again as saved, and the error is thrown. */
  async function updateYardFeature(featureId: number, update: YardFeatureUpdate): Promise<YardFeature> {
    try {
      const updated = await playAreaApi.updateYardFeature(featureId, update)
      setYardFeatures(current().yard_features.map((f) => (f.id === updated.id ? updated : f)))
      return updated
    } catch (error) {
      redrawYardFeature(featureId)
      throw error
    }
  }

  async function removeYardFeature(featureId: number): Promise<void> {
    await playAreaApi.deleteYardFeature(featureId)
    setYardFeatures(current().yard_features.filter((f) => f.id !== featureId))
  }

  /**
   * "Voorstel maken": the backend fetches OSM, stores the layer and merges proposed targets. The result has only
   * counts, so the play area is loaded again for the new targets, numbers and `base.found`.
   */
  async function refreshMap(): Promise<MapRefreshResult> {
    fetching.value = true
    try {
      const result = await playAreaApi.refreshMap()
      playArea.value = await playAreaApi.getPlayArea()
      return result
    } finally {
      fetching.value = false
    }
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
    movePlace,
    yardFeatures,
    addYardFeature,
    updateYardFeature,
    removeYardFeature,
    refreshMap,
  }
}
