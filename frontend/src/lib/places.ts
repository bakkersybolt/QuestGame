/**
 * Display rules for the places of the play area: the Dutch label and lucide icon per `PlaceKind`, the source
 * badge, and the conversion between the GeoJSON boundary (`[lon, lat]`) and map points (`[lat, lon]`).
 * The backend uses the same labels only as the default name of an OSM place without a name.
 */
import {
  Armchair,
  Bridge,
  DoorOpen,
  Droplets,
  FerrisWheel,
  Fence,
  Flag,
  Footprints,
  Goal,
  Grid2x2,
  House,
  LampFloor,
  Mailbox,
  MapPin,
  Signpost,
  Sprout,
  Trash,
  TreeDeciduous,
  Trees,
  Utensils,
  Warehouse,
  WavesHorizontal,
} from '@lucide/vue'
import type { Component } from 'vue'

import type { GeoJsonPolygon, Place, PlaceKind, PlaceSource } from '@/types'

export const PLACE_KIND_LABELS: Readonly<Record<PlaceKind, string>> = {
  playground: 'Speeltuin',
  bench: 'Bankje',
  square: 'Plein',
  park: 'Park',
  pitch: 'Sportveld',
  picnic_table: 'Picknicktafel',
  fountain: 'Fontein',
  tree: 'Boom',
  water: 'Water',
  bridge: 'Brug',
  gate: 'Hek',
  stile: 'Overstapje',
  post_box: 'Brievenbus',
  info_board: 'Informatiebord',
  waste_basket: 'Afvalbak',
  street_lamp: 'Lantaarnpaal',
  flagpole: 'Vlaggenmast',
  shed: 'Schuur',
  lawn: 'Grasveld',
  yard: 'Erf',
  path: 'Pad',
  custom: 'Eigen plek',
}

/** The kinds for a choice list (adding or editing a target), sorted on their Dutch name. */
export const PLACE_KIND_OPTIONS: readonly { value: PlaceKind; label: string }[] = Object.entries(PLACE_KIND_LABELS)
  .map(([value, label]) => ({ value: value as PlaceKind, label }))
  .sort((a, b) => a.label.localeCompare(b.label, 'nl'))

/** The kind values as a non-empty tuple, for `z.enum`. */
export const PLACE_KIND_VALUES = PLACE_KIND_OPTIONS.map((kind) => kind.value) as [PlaceKind, ...PlaceKind[]]

export const PLACE_KIND_ICONS: Readonly<Record<PlaceKind, Component>> = {
  playground: FerrisWheel,
  bench: Armchair,
  square: Grid2x2,
  park: Trees,
  pitch: Goal,
  picnic_table: Utensils,
  fountain: Droplets,
  tree: TreeDeciduous,
  water: WavesHorizontal,
  bridge: Bridge,
  gate: DoorOpen,
  stile: Fence,
  post_box: Mailbox,
  info_board: Signpost,
  waste_basket: Trash,
  street_lamp: LampFloor,
  flagpole: Flag,
  shed: Warehouse,
  lawn: Sprout,
  yard: House,
  path: Footprints,
  custom: MapPin,
}

export const PLACE_SOURCE_LABELS: Readonly<Record<PlaceSource, string>> = {
  osm: 'OSM',
  custom: 'Eigen',
}

/** Longest name of a place (`PlaceCreate`/`PlaceUpdate`: 1–100 characters). */
export const PLACE_NAME_MAX = 100

export function placeKindLabel(kind: PlaceKind): string {
  return PLACE_KIND_LABELS[kind]
}

export function placeKindIcon(kind: PlaceKind): Component {
  return PLACE_KIND_ICONS[kind]
}

export function placeSourceLabel(source: PlaceSource): string {
  return PLACE_SOURCE_LABELS[source]
}

/** Only own places can be deleted; an OSM place can only be switched off. */
export function canDelete(place: Place): boolean {
  return place.source === 'custom'
}

/** "1 plek" / "3 plekken". */
export function placeCount(count: number): string {
  return count === 1 ? '1 plek' : `${count} plekken`
}

/** The four tabs of #5 Speelveld: Grenzen, Erf, Doelen, Kaart. */
export type PlayAreaStep = 'boundary' | 'yard' | 'targets' | 'map'

export interface LatLon {
  lat: number
  lon: number
}

/** The outer ring of a boundary as `[lat, lon]` points for the map, without the closing point. */
export function boundaryToLatLngs(boundary: GeoJsonPolygon): [number, number][] {
  const ring = boundary.coordinates[0] ?? []
  const points = ring.map(([lon, lat]): [number, number] => [lat, lon])
  const first = points[0]
  const last = points[points.length - 1]
  if (points.length > 1 && first && last && first[0] === last[0] && first[1] === last[1]) points.pop()
  return points
}

/** A GeoJSON Polygon (`[lon, lat]`, closed ring) from the points of a drawn shape. */
export function latLngsToBoundary(points: readonly LatLon[]): GeoJsonPolygon {
  const ring = points.map(({ lat, lon }): [number, number] => [lon, lat])
  const first = ring[0]
  const last = ring[ring.length - 1]
  if (first && last && (first[0] !== last[0] || first[1] !== last[1])) ring.push([first[0], first[1]])
  return { type: 'Polygon', coordinates: [ring] }
}

/** Whether two boundaries are the same polygon (same points in the same order). */
export function sameBoundary(a: GeoJsonPolygon | null, b: GeoJsonPolygon | null): boolean {
  return JSON.stringify(a?.coordinates ?? null) === JSON.stringify(b?.coordinates ?? null)
}
