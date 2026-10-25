/**
 * The fixed palette of yard features (stap 2 Erf): per `YardKind` the Dutch name, the lucide icon, the geometry
 * type (same as `YARD_GEOMETRY` in `backend/app/schemas/yard_feature.py`) and the map colors, plus the conversion
 * between GeoJSON (`[lon, lat]`) and map points.
 *
 * The colors are the cartographic styles of the prototype (`AREA_STYLES` and the line styles in
 * `.docs/game-design/brainstorm/map-creator/make_map.py`). They draw the yard on an aerial photo or OSM tiles, not the app UI,
 * so they deliberately do not follow the light/dark theme; that is why they are constants here and not tokens.
 */
import {
  BrickWall,
  Droplets,
  FerrisWheel,
  Fence,
  Flower2,
  Footprints,
  LayoutGrid,
  Shovel,
  Shrub,
  Sprout,
  TreeDeciduous,
  Trees,
  Warehouse,
  WavesHorizontal,
  WavesVertical,
} from '@lucide/vue'
import type { InjectionKey, ShallowRef } from 'vue'
import type { Control, Map as LeafletMap } from 'leaflet'
import type { Component } from 'vue'

import type { LatLon } from '@/lib/places'
import type { YardFeature, YardFeatureCreate, YardFeatureUpdate, YardGeometry, YardKind } from '@/types'

export type YardGeometryType = YardGeometry['type']

export interface YardPaletteItem {
  label: string
  icon: Component
  geometry: YardGeometryType
  /** Fill of an area or a tree crown (CSS color). */
  fill: string
  /** Line or outline color (CSS color). */
  stroke: string
  /** Dashed line (path, fence); a Leaflet `dashArray`. */
  dashArray?: string
  /** Line width in pixels. */
  weight: number
}

/** Order of the palette: points, lines, areas (`06-schermen.md` #5). */
export const YARD_PALETTE: Readonly<Record<YardKind, YardPaletteItem>> = {
  tree: {
    label: 'Boom',
    icon: TreeDeciduous,
    geometry: 'Point',
    fill: 'rgb(95 154 72)',
    stroke: 'rgb(47 94 39)',
    weight: 1,
  },
  path: {
    label: 'Pad',
    icon: Footprints,
    geometry: 'LineString',
    fill: 'none',
    stroke: 'rgb(176 125 79)',
    dashArray: '6 4',
    weight: 3,
  },
  hedge: { label: 'Haag', icon: Shrub, geometry: 'LineString', fill: 'none', stroke: 'rgb(94 154 69)', weight: 5 },
  fence: {
    label: 'Hek',
    icon: Fence,
    geometry: 'LineString',
    fill: 'none',
    stroke: 'rgb(138 106 72)',
    dashArray: '4 3',
    weight: 2,
  },
  wall: { label: 'Muur', icon: BrickWall, geometry: 'LineString', fill: 'none', stroke: 'rgb(154 143 134)', weight: 3 },
  ditch: {
    label: 'Sloot',
    icon: WavesHorizontal,
    geometry: 'LineString',
    fill: 'none',
    stroke: 'rgb(95 169 207)',
    weight: 4,
  },
  stream: {
    label: 'Beek',
    icon: WavesVertical,
    geometry: 'LineString',
    fill: 'none',
    stroke: 'rgb(95 169 207)',
    weight: 6,
  },
  tree_belt: {
    label: 'Bomensingel',
    icon: Trees,
    geometry: 'Polygon',
    fill: 'rgb(121 173 92)',
    stroke: 'rgb(90 143 69)',
    weight: 2,
  },
  lawn: {
    label: 'Grasveld',
    icon: Sprout,
    geometry: 'Polygon',
    fill: 'rgb(191 220 143)',
    stroke: 'rgb(165 200 116)',
    weight: 2,
  },
  paved: {
    label: 'Verharding',
    icon: LayoutGrid,
    geometry: 'Polygon',
    fill: 'rgb(217 214 207)',
    stroke: 'rgb(195 191 181)',
    weight: 2,
  },
  garden: {
    label: 'Tuin',
    icon: Flower2,
    geometry: 'Polygon',
    fill: 'rgb(198 224 154)',
    stroke: 'rgb(169 201 123)',
    weight: 2,
  },
  water: {
    label: 'Water',
    icon: Droplets,
    geometry: 'Polygon',
    fill: 'rgb(143 203 232)',
    stroke: 'rgb(95 169 207)',
    weight: 2,
  },
  playground: {
    label: 'Speelplek',
    icon: FerrisWheel,
    geometry: 'Polygon',
    fill: 'rgb(243 211 138)',
    stroke: 'rgb(216 180 95)',
    weight: 2,
  },
  sand: {
    label: 'Zand',
    icon: Shovel,
    geometry: 'Polygon',
    fill: 'rgb(239 223 168)',
    stroke: 'rgb(218 201 133)',
    weight: 2,
  },
  shed: {
    label: 'Schuur',
    icon: Warehouse,
    geometry: 'Polygon',
    fill: 'rgb(240 166 121)',
    stroke: 'rgb(184 97 47)',
    weight: 2,
  },
}

export const YARD_KINDS = Object.keys(YARD_PALETTE) as YardKind[]

export const YARD_GEOMETRY_LABELS: Readonly<Record<YardGeometryType, string>> = {
  Point: 'Punten',
  LineString: 'Lijnen',
  Polygon: 'Vlakken',
}

/** Default crown radius of a new tree (backend `DEFAULT_CROWN_RADIUS_M`), and its limits. */
export const DEFAULT_CROWN_RADIUS_M = 2.5
export const CROWN_RADIUS_MIN_M = 0.5
export const CROWN_RADIUS_MAX_M = 15

/** Longest label (`YardFeatureCreate`: 1–100 characters). */
export const YARD_LABEL_MAX = 100

/** The Leaflet map of `PlayAreaMap`, for the editors in its slot (`YardEditor`). */
export const LEAFLET_MAP_KEY: InjectionKey<ShallowRef<LeafletMap | null>> = Symbol('leaflet-map')

/** The layer switcher of `PlayAreaMap`: in stap 3 the yard is an overlay that can be switched off there. */
export const LAYER_CONTROL_KEY: InjectionKey<ShallowRef<Control.Layers | null>> = Symbol('layer-control')

/** Name of the yard overlay in the layer switcher (stap 3 Doelen). */
export const YARD_OVERLAY_LABEL = 'Erf'

/** Reshape (edit the points or the crown rim) or move a feature. */
export type ShapeMode = 'edit' | 'move'

/** A right-click on the map in stap 2: on a feature (`featureId`) or on an empty spot (null). */
export interface YardContextMenuEvent {
  /** Screen position of the click (clientX/clientY). */
  x: number
  y: number
  featureId: number | null
  point: LatLon
}

export function yardLabel(kind: YardKind): string {
  return YARD_PALETTE[kind].label
}

export function yardGeometryType(kind: YardKind): YardGeometryType {
  return YARD_PALETTE[kind].geometry
}

/** The kinds a feature can change to: only those with the same geometry type (the backend refuses others). */
export function kindsWithSameGeometry(kind: YardKind): YardKind[] {
  const geometry = yardGeometryType(kind)
  return YARD_KINDS.filter((other) => YARD_PALETTE[other].geometry === geometry)
}

/** The name in the panel and the tooltip: the label, or the kind. */
export function yardFeatureName(feature: Pick<YardFeature, 'kind' | 'label'>): string {
  return feature.label ?? yardLabel(feature.kind)
}

/** Keep a crown radius within the limits of the backend, rounded to 0.1 m. */
export function clampCrownRadius(radiusM: number): number {
  const clamped = Math.min(CROWN_RADIUS_MAX_M, Math.max(CROWN_RADIUS_MIN_M, radiusM))
  return Math.round(clamped * 10) / 10
}

/** GeoJSON geometry from map points (`[lat, lon]` → `[lon, lat]`); a polygon ring is closed. */
export function pointsToGeometry(type: YardGeometryType, points: readonly LatLon[]): YardGeometry {
  const coords = points.map(({ lat, lon }): [number, number] => [lon, lat])
  if (type === 'Point') {
    const first = coords[0]
    if (!first) throw new Error('A point needs a coordinate')
    return { type: 'Point', coordinates: first }
  }
  if (type === 'LineString') return { type: 'LineString', coordinates: coords }
  const first = coords[0]
  const last = coords[coords.length - 1]
  if (first && last && (first[0] !== last[0] || first[1] !== last[1])) coords.push([first[0], first[1]])
  return { type: 'Polygon', coordinates: [coords] }
}

/** Map points of a geometry: the point, the line, or the outer ring without the closing point. */
export function geometryToPoints(geometry: YardGeometry): LatLon[] {
  if (geometry.type === 'Point') {
    const [lon, lat] = geometry.coordinates
    return [{ lat: lat ?? 0, lon: lon ?? 0 }]
  }
  const coords = geometry.type === 'LineString' ? geometry.coordinates : (geometry.coordinates[0] ?? [])
  const points = coords.map(([lon, lat]) => ({ lat: lat ?? 0, lon: lon ?? 0 }))
  if (geometry.type === 'Polygon' && points.length > 1) {
    const first = points[0]!
    const last = points[points.length - 1]!
    if (first.lat === last.lat && first.lon === last.lon) points.pop()
  }
  return points
}

/** The point a copied feature is pasted at: the tree, or the middle of the points of a line or area. */
export function geometryAnchor(geometry: YardGeometry): LatLon {
  const points = geometryToPoints(geometry)
  const sum = points.reduce((acc, p) => ({ lat: acc.lat + p.lat, lon: acc.lon + p.lon }), { lat: 0, lon: 0 })
  return { lat: sum.lat / points.length, lon: sum.lon / points.length }
}

/** The same geometry with its anchor moved to `to` (copy and paste). */
export function moveGeometryTo(geometry: YardGeometry, to: LatLon): YardGeometry {
  const anchor = geometryAnchor(geometry)
  const dLat = to.lat - anchor.lat
  const dLon = to.lon - anchor.lon
  const moved = geometryToPoints(geometry).map(({ lat, lon }) => ({ lat: lat + dLat, lon: lon + dLon }))
  return pointsToGeometry(geometry.type, moved)
}

/** Paste without a mouse position on the map: a little to the south-east of the original (about 2 m). */
export const PASTE_OFFSET_DEG = 0.00002

/** Everything needed to create a copy of a feature, or to make it again after a delete (undo). */
export function featureToCreate(feature: YardFeature): YardFeatureCreate {
  return {
    kind: feature.kind,
    geometry: feature.geometry,
    label: feature.label,
    crown_radius_m: feature.kind === 'tree' ? feature.crown_radius_m : undefined,
    needs_check: feature.needs_check,
    locked: feature.locked,
  }
}

/** The current values of the fields an update will change, so undo can put them back. */
export function updateBefore(feature: YardFeature, update: YardFeatureUpdate): YardFeatureUpdate {
  const before: YardFeatureUpdate = {}
  if (update.kind !== undefined) before.kind = feature.kind
  if (update.geometry !== undefined) before.geometry = feature.geometry
  if (update.label !== undefined) before.label = feature.label
  if (update.crown_radius_m !== undefined) before.crown_radius_m = feature.crown_radius_m
  if (update.needs_check !== undefined) before.needs_check = feature.needs_check
  if (update.locked !== undefined) before.locked = feature.locked
  return before
}
