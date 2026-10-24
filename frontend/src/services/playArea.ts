import { api } from '@/services/api'
import type { FetchOsmResult, GeocodeResult, Place, PlaceCreate, PlaceUpdate, PlayArea, PlayAreaUpdate } from '@/types'

/** Calls of `/api/v1/play-area` (see `backend/app/api/v1/endpoints/play_area.py`). */

/**
 * Longer than the default 10 s of `api`: the backend waits up to 60 s for Overpass (`osm_places.TIMEOUT_S`), and
 * up to 10 s for Nominatim plus its turn in the rate limit. Otherwise the screen gives up while the backend
 * still adds the places.
 */
export const FETCH_OSM_TIMEOUT_MS = 75_000
export const GEOCODE_TIMEOUT_MS = 20_000

export async function getPlayArea(): Promise<PlayArea> {
  return (await api.get<PlayArea>('/play-area')).data
}

/** Saves the boundary (and name); places outside the new boundary are switched off by the backend. */
export async function updatePlayArea(update: PlayAreaUpdate): Promise<PlayArea> {
  return (await api.put<PlayArea>('/play-area', update)).data
}

/** At most 5 addresses (Nominatim via the backend); `q` needs at least 3 characters. Stores nothing. */
export async function geocode(q: string): Promise<GeocodeResult[]> {
  return (await api.get<GeocodeResult[]>('/play-area/geocode', { params: { q }, timeout: GEOCODE_TIMEOUT_MS })).data
}

/** Adds the OSM places within the boundary that are not there yet; returns the full new list. */
export async function fetchOsmPlaces(): Promise<FetchOsmResult> {
  return (await api.post<FetchOsmResult>('/play-area/places/fetch-osm', undefined, { timeout: FETCH_OSM_TIMEOUT_MS }))
    .data
}

export async function createPlace(place: PlaceCreate): Promise<Place> {
  return (await api.post<Place>('/play-area/places', place)).data
}

/** A left-out field stays as it is. */
export async function updatePlace(placeId: number, update: PlaceUpdate): Promise<Place> {
  return (await api.patch<Place>(`/play-area/places/${placeId}`, update)).data
}

/** Only own places; an OSM place gives 409. */
export async function deletePlace(placeId: number): Promise<void> {
  await api.delete(`/play-area/places/${placeId}`)
}
