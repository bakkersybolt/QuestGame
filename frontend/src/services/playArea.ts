import { api } from '@/services/api'
import type {
  FetchOsmResult,
  GeocodeResult,
  MapRefreshResult,
  Place,
  PlaceCreate,
  PlaceUpdate,
  PlayArea,
  PlayAreaUpdate,
  Playfield,
  YardFeature,
  YardFeatureCreate,
  YardFeatureUpdate,
} from '@/types'

/** Calls of `/api/v1/play-area` (see `backend/app/api/v1/endpoints/play_area.py`). */

/**
 * Longer than the default 10 s of `api`: the backend waits up to 60 s for an Overpass server, and up to 10 s for
 * PDOK/Nominatim plus its turn in the rate limit. Otherwise the screen gives up while the backend still works.
 */
export const MAP_REFRESH_TIMEOUT_MS = 75_000
export const GEOCODE_TIMEOUT_MS = 20_000

export async function getPlayArea(): Promise<PlayArea> {
  return (await api.get<PlayArea>('/play-area')).data
}

/**
 * Saves name, polygon, address, base, radius and margin; a left-out field stays as it is. Targets outside a new
 * polygon are switched off by the backend.
 */
export async function updatePlayArea(update: PlayAreaUpdate): Promise<PlayArea> {
  return (await api.put<PlayArea>('/play-area', update)).data
}

/** At most 5 addresses (PDOK, Nominatim as reserve, via the backend); `q` needs at least 3 characters. Stores nothing. */
export async function geocode(q: string): Promise<GeocodeResult[]> {
  return (await api.get<GeocodeResult[]>('/play-area/geocode', { params: { q }, timeout: GEOCODE_TIMEOUT_MS })).data
}

/** Sprint 1, removed in fase 3 of sprint 2 (replaced by `refreshMap`). */
export async function fetchOsmPlaces(): Promise<FetchOsmResult> {
  return (await api.post<FetchOsmResult>('/play-area/places/fetch-osm', undefined, { timeout: MAP_REFRESH_TIMEOUT_MS }))
    .data
}

/** "Voorstel maken": OSM around the base, the OSM layer, and proposed targets merged in. */
export async function refreshMap(): Promise<MapRefreshResult> {
  return (await api.post<MapRefreshResult>('/play-area/map/refresh', undefined, { timeout: MAP_REFRESH_TIMEOUT_MS }))
    .data
}

/** The game map as SVG text (made by our own backend). */
export async function getMapSvg(): Promise<string> {
  return (await api.get<string>('/play-area/map.svg', { responseType: 'text' })).data
}

export async function getPlayfieldJson(): Promise<Playfield> {
  return (await api.get<Playfield>('/play-area/playfield.json')).data
}

export async function createPlace(place: PlaceCreate): Promise<Place> {
  return (await api.post<Place>('/play-area/places', place)).data
}

/** A left-out field stays as it is; `lat`/`lon` (moving) only together. Renaming, moving or a new kind on an OSM
 * target sets `user_edited`. */
export async function updatePlace(placeId: number, update: PlaceUpdate): Promise<Place> {
  return (await api.patch<Place>(`/play-area/places/${placeId}`, update)).data
}

/** An own target is deleted; an OSM target is dismissed and does not come back with a new proposal. */
export async function deletePlace(placeId: number): Promise<void> {
  await api.delete(`/play-area/places/${placeId}`)
}

export async function listYardFeatures(): Promise<YardFeature[]> {
  return (await api.get<YardFeature[]>('/play-area/yard-features')).data
}

export async function createYardFeature(feature: YardFeatureCreate): Promise<YardFeature> {
  return (await api.post<YardFeature>('/play-area/yard-features', feature)).data
}

export async function updateYardFeature(featureId: number, update: YardFeatureUpdate): Promise<YardFeature> {
  return (await api.patch<YardFeature>(`/play-area/yard-features/${featureId}`, update)).data
}

export async function deleteYardFeature(featureId: number): Promise<void> {
  await api.delete(`/play-area/yard-features/${featureId}`)
}
