<script setup lang="ts">
/**
 * Stap 2 Erf: the yard features as Leaflet layers on the map of `PlayAreaMap` (in its slot; the map comes in via
 * `LEAFLET_MAP_KEY`). Renders nothing itself.
 *
 * - A tree is an `L.circle` with its crown radius; Geoman's edit mode gives it a draggable rim.
 * - Lines and areas are a polyline or polygon. Geoman's drag mode moves a feature, its edit mode reshapes it.
 * - Every change is sent as `update` after a short pause (debounce per feature), with the whole new geometry.
 * - Placing: with a point kind chosen a click on the map emits `create`; with a line or area kind Geoman draws it.
 */
import L from 'leaflet'
import { inject, onBeforeUnmount, watch } from 'vue'

import {
  clampCrownRadius,
  DEFAULT_CROWN_RADIUS_M,
  geometryToPoints,
  LEAFLET_MAP_KEY,
  pointsToGeometry,
  YARD_PALETTE,
  yardFeatureName,
  yardGeometryType,
} from '@/lib/yard'
import type { LatLon } from '@/lib/places'
import type { YardFeature, YardFeatureCreate, YardFeatureUpdate, YardKind } from '@/types'

const props = withDefaults(
  defineProps<{
    features: YardFeature[]
    /** The kind chosen in the palette; null = not placing. */
    activeKind?: YardKind | null
    selectedId?: number | null
    /** Stap 2 is open: placing and editing work. Otherwise the features are only shown. */
    enabled?: boolean
    /** Wait this long after the last change before sending it. */
    debounceMs?: number
  }>(),
  { activeKind: null, selectedId: null, enabled: true, debounceMs: 400 },
)

const emit = defineEmits<{
  create: [feature: YardFeatureCreate]
  update: [featureId: number, update: YardFeatureUpdate]
  select: [featureId: number | null]
}>()

const mapRef = inject(LEAFLET_MAP_KEY)
if (!mapRef?.value) throw new Error('YardEditor must be placed in the slot of PlayAreaMap')
const map: L.Map = mapRef.value

interface Drawn {
  feature: YardFeature
  layer: L.Path
}

const group = L.featureGroup().addTo(map)
const drawn = new Map<number, Drawn>()
const timers = new Map<number, ReturnType<typeof setTimeout>>()
const pending = new Map<number, YardFeatureUpdate>()

function toLatLon(point: L.LatLng): LatLon {
  return { lat: point.lat, lon: point.lng }
}

function style(kind: YardKind, selected: boolean): L.PathOptions {
  const item = YARD_PALETTE[kind]
  return {
    color: item.stroke,
    fillColor: item.fill === 'none' ? item.stroke : item.fill,
    fill: item.geometry !== 'LineString',
    fillOpacity: 0.6,
    weight: item.weight + (selected ? 3 : 0),
    dashArray: item.dashArray,
    className: selected ? 'yard-feature yard-feature-selected' : 'yard-feature',
  }
}

function createLayer(feature: YardFeature): L.Path {
  const options = { ...style(feature.kind, feature.id === props.selectedId), bubblingMouseEvents: false }
  const points = geometryToPoints(feature.geometry).map(({ lat, lon }): [number, number] => [lat, lon])
  if (feature.geometry.type === 'Point') {
    return L.circle(points[0]!, { ...options, radius: feature.crown_radius_m ?? DEFAULT_CROWN_RADIUS_M })
  }
  if (feature.geometry.type === 'LineString') return L.polyline(points, options)
  return L.polygon(points, options)
}

/** The new geometry (and crown radius) of a layer after dragging or reshaping it. */
function layerUpdate(feature: YardFeature, layer: L.Path): YardFeatureUpdate {
  if (layer instanceof L.Circle) {
    return {
      geometry: pointsToGeometry('Point', [toLatLon(layer.getLatLng())]),
      crown_radius_m: clampCrownRadius(layer.getRadius()),
    }
  }
  if (layer instanceof L.Polygon) {
    const latLngs = layer.getLatLngs()
    const ring = (Array.isArray(latLngs[0]) ? latLngs[0] : latLngs) as L.LatLng[]
    return { geometry: pointsToGeometry('Polygon', ring.map(toLatLon)) }
  }
  if (layer instanceof L.Polyline) {
    return { geometry: pointsToGeometry('LineString', (layer.getLatLngs() as L.LatLng[]).map(toLatLon)) }
  }
  return { geometry: feature.geometry }
}

function send(featureId: number): void {
  const timer = timers.get(featureId)
  if (timer) clearTimeout(timer)
  timers.delete(featureId)
  const update = pending.get(featureId)
  pending.delete(featureId)
  if (update) emit('update', featureId, update)
}

function scheduleUpdate(featureId: number): void {
  const entry = drawn.get(featureId)
  if (!entry) return
  pending.set(featureId, { ...pending.get(featureId), ...layerUpdate(entry.feature, entry.layer) })
  const timer = timers.get(featureId)
  if (timer) clearTimeout(timer)
  timers.set(
    featureId,
    setTimeout(() => send(featureId), props.debounceMs),
  )
}

function draw(feature: YardFeature): void {
  const layer = createLayer(feature)
  layer.bindTooltip(yardFeatureName(feature))
  layer.on('click', () => {
    if (props.enabled && !props.activeKind) emit('select', feature.id)
  })
  layer.on('pm:edit', () => scheduleUpdate(feature.id))
  layer.on('pm:dragend', () => scheduleUpdate(feature.id))
  group.addLayer(layer)
  drawn.set(feature.id, { feature, layer })
}

/** Only features that changed (a new object from the backend) are drawn again; the rest keeps its edit handles. */
function sync(features: YardFeature[]): void {
  const ids = new Set(features.map((f) => f.id))
  for (const [id, entry] of drawn) {
    if (ids.has(id)) continue
    group.removeLayer(entry.layer)
    drawn.delete(id)
  }
  for (const feature of features) {
    const entry = drawn.get(feature.id)
    if (entry?.feature === feature) continue
    // A change that is still waiting to be sent would be lost by redrawing; the answer to it comes later.
    if (entry && pending.has(feature.id)) continue
    if (entry) group.removeLayer(entry.layer)
    draw(feature)
  }
}

function restyle(): void {
  for (const { feature, layer } of drawn.values()) layer.setStyle(style(feature.kind, feature.id === props.selectedId))
}

function updateDrawMode(): void {
  const kind = props.enabled ? props.activeKind : null
  const geometry = kind ? yardGeometryType(kind) : null
  if (map.pm.globalDrawModeEnabled()) map.pm.disableDraw()
  if (!kind || geometry === 'Point') return
  map.pm.enableDraw(geometry === 'LineString' ? 'Line' : 'Polygon', {
    continueDrawing: true,
    pathOptions: style(kind, false),
  })
}

function onMapClick(event: L.LeafletMouseEvent): void {
  if (!props.enabled) return
  const kind = props.activeKind
  if (!kind) {
    emit('select', null)
    return
  }
  if (yardGeometryType(kind) !== 'Point' || map.pm.globalDrawModeEnabled()) return
  emit('create', {
    kind,
    geometry: pointsToGeometry('Point', [toLatLon(event.latlng)]),
    crown_radius_m: kind === 'tree' ? DEFAULT_CROWN_RADIUS_M : undefined,
  })
}

/** A drawn line or area becomes a feature; the drawn layer itself goes away (the answer is drawn instead). */
function onCreate(event: { layer: L.Layer }): void {
  const kind = props.activeKind
  if (!props.enabled || !kind) return
  const geometry = yardGeometryType(kind)
  if (geometry === 'Point') return
  const layer = event.layer
  if (!(layer instanceof L.Polyline)) return
  map.removeLayer(layer)
  const latLngs = layer.getLatLngs()
  const points = ((Array.isArray(latLngs[0]) ? latLngs[0] : latLngs) as L.LatLng[]).map(toLatLon)
  emit('create', { kind, geometry: pointsToGeometry(geometry, points) })
}

map.on('click', onMapClick)
map.on('pm:create', onCreate)

watch(() => props.features, sync, { immediate: true })
watch(() => props.selectedId, restyle)
watch(() => [props.activeKind, props.enabled], updateDrawMode, { immediate: true })

onBeforeUnmount(() => {
  for (const id of [...pending.keys()]) send(id)
  map.off('click', onMapClick)
  map.off('pm:create', onCreate)
  if (map.pm.globalDrawModeEnabled()) map.pm.disableDraw()
  group.remove()
})
</script>

<template>
  <span hidden data-testid="yard-editor" />
</template>
