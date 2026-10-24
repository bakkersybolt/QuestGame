/**
 * The play area and its places as the backend returns them (`/api/v1/play-area`,
 * `backend/app/schemas/play_area.py`). Generated in `schema.d.ts`; components import them from `@/types`.
 */
import type { components } from './schema'

type Schemas = components['schemas']

/** `boundary` null: no boundary drawn yet; the center is then the middle of the Netherlands. */
export type PlayArea = Schemas['PlayAreaRead']
export type PlayAreaUpdate = Schemas['PlayAreaUpdate']
/** GeoJSON Polygon: rings of `[lon, lat]` (GeoJSON order, not Leaflet's `[lat, lon]`). */
export type GeoJsonPolygon = Schemas['GeoJsonPolygon']
/** Sorted by the backend (enabled first, then name, then id); the frontend does not sort them again. */
export type Place = Schemas['PlaceRead']
export type PlaceKind = Schemas['PlaceKind']
export type PlaceSource = Schemas['PlaceSource']
export type PlaceCreate = Schemas['PlaceCreate']
/** Both fields optional: a left-out field stays as it is. */
export type PlaceUpdate = Schemas['PlaceUpdate']
export type FetchOsmResult = Schemas['FetchOsmResult']
export type GeocodeResult = Schemas['GeocodeResult']
