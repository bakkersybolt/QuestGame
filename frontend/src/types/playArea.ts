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
/** Sorted by the backend (enabled by `number`, then the disabled ones by distance); never sorted again. */
export type Place = Schemas['PlaceRead']
export type PlaceKind = Schemas['PlaceKind']
export type PlaceSource = Schemas['PlaceSource']
export type PlaceCreate = Schemas['PlaceCreate']
/** All fields optional: a left-out field stays as it is; `lat` and `lon` only together. */
export type PlaceUpdate = Schemas['PlaceUpdate']
export type FetchOsmResult = Schemas['FetchOsmResult']
export type GeocodeResult = Schemas['GeocodeResult']

/** Direction from the base, English in the API (`NE`); the frontend shows Dutch (`NO`). */
export type CompassDirection = Schemas['CompassDirection']
/** Where a point lies relative to the circle (backend `circle_zone`; not in the API yet). */
export type CircleZone = 'inside' | 'warning' | 'outside'
/** The base: the address point, or the centroid of the polygon; `found` = base building found in OSM. */
export type BasePoint = Schemas['BasePoint']
export type MapRefreshResult = Schemas['MapRefreshResult']
/** `GET /play-area/playfield.json`. */
export type Playfield = Schemas['Playfield']
export type PlayfieldTarget = Schemas['PlayfieldTarget']

export type YardKind = Schemas['YardKind']
export type YardFeature = Schemas['YardFeatureRead']
/** `needs_check` is optional when sending (default false); the generated type marks it required. */
export type YardFeatureCreate = Omit<Schemas['YardFeatureCreate'], 'needs_check'> & { needs_check?: boolean }
/** Left out = unchanged; `label: null` clears it; `crown_radius_m: null` = 2.5; `geometry` replaces all. */
export type YardFeatureUpdate = Schemas['YardFeatureUpdate']
export type GeoJsonPoint = Schemas['GeoJsonPoint']
export type GeoJsonLineString = Schemas['GeoJsonLineString']
export type YardGeometry = YardFeature['geometry']
