<script setup lang="ts">
/**
 * The yard features as Leaflet layers on the map of `PlayAreaMap` (in its slot; the map comes in via
 * `LEAFLET_MAP_KEY`). Renders nothing itself.
 *
 * Stap 2 Erf (`enabled`):
 * - A tree is an `L.circle` with its crown radius; Geoman's edit mode gives it a draggable rim.
 * - Lines and areas are a polyline or polygon. Geoman's drag mode moves a feature, its edit mode reshapes it.
 * - A locked feature is left out by Geoman (`pmIgnore`): it can be selected, but not reshaped or moved.
 * - One feature can be reshaped or moved on its own (`setShapeMode`; the right-click menu).
 * - Every change is sent as `update` after a short pause (debounce per feature), with the whole new geometry.
 * - Placing: with a point kind chosen a click on the map emits `create`; with a line or area kind Geoman draws it.
 * - A right-click emits `context-menu` with the screen position, the feature (or null) and the map point.
 *
 * Stap 3 Doelen (`enabled` false): the features are only shown, as the overlay "Erf" of the layer switcher.
 */
import L from 'leaflet'
import { inject, onBeforeUnmount, ref, watch } from 'vue'

import {
  clampCrownRadius,
  DEFAULT_CROWN_RADIUS_M,
  geometryToPoints,
  LAYER_CONTROL_KEY,
  LEAFLET_MAP_KEY,
  pointsToGeometry,
  YARD_OVERLAY_LABEL,
  YARD_PALETTE,
  yardFeatureName,
  yardGeometryType,
  type ShapeMode,
  type YardContextMenuEvent,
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
  'context-menu': [event: YardContextMenuEvent]
}>()

const mapRef = inject(LEAFLET_MAP_KEY)
if (!mapRef?.value) throw new Error('YardEditor must be placed in the slot of PlayAreaMap')
const map: L.Map = mapRef.value
const layerControl = inject(LAYER_CONTROL_KEY, null)

interface Drawn {
  feature: YardFeature
  layer: L.Path
}

const group = L.featureGroup().addTo(map)
const drawn = new Map<number, Drawn>()
const timers = new Map<number, ReturnType<typeof setTimeout>>()
const pending = new Map<number, YardFeatureUpdate>()

/** The one feature being reshaped or moved on its own (right-click menu). */
const shape = ref<{ id: number; mode: ShapeMode } | null>(null)
/** Geoman's edit or drag mode for all features (toolbar or right-click menu). */
const globalMode = ref<ShapeMode | null>(null)
/** The last mouse position on the map: where Ctrl+V pastes. */
let pointer: LatLon | null = null

if (!props.enabled) layerControl?.value?.addOverlay(group, YARD_OVERLAY_LABEL)

function toLatLon(point: L.LatLng): LatLon {
  return { lat: point.lat, lon: point.lng }
}

function style(feature: Pick<YardFeature, 'kind' | 'locked'>, selected: boolean): L.PathOptions {
  const item = YARD_PALETTE[feature.kind]
  const classes = ['yard-feature']
  if (selected) classes.push('yard-feature-selected')
  if (feature.locked) classes.push('yard-feature-locked')
  return {
    color: item.stroke,
    fillColor: item.fill === 'none' ? item.stroke : item.fill,
    fill: item.geometry !== 'LineString',
    fillOpacity: props.enabled ? 0.6 : 0.45,
    weight: item.weight + (selected ? 3 : 0),
    dashArray: item.dashArray,
    className: classes.join(' '),
  }
}

function createLayer(feature: YardFeature): L.Path {
  const options = {
    ...style(feature, feature.id === props.selectedId),
    bubblingMouseEvents: false,
    // A locked feature, and every feature outside stap 2, is left alone by Geoman's edit and drag modes.
    pmIgnore: feature.locked || !props.enabled,
    interactive: props.enabled,
  }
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

/** Turn the single-feature mode on for a (re)drawn layer; Geoman has no `pm` on a locked layer. */
function applyShapeMode(layer: L.Path, mode: ShapeMode): void {
  if (!layer.pm) return
  if (mode === 'edit') layer.pm.enable({ allowSelfIntersection: false })
  else layer.pm.enableLayerDrag()
}

function clearShapeMode(): void {
  const current = shape.value
  shape.value = null
  if (!current) return
  const layer = drawn.get(current.id)?.layer
  if (!layer?.pm) return
  if (current.mode === 'edit') layer.pm.disable()
  else layer.pm.disableLayerDrag()
}

function draw(feature: YardFeature): void {
  const layer = createLayer(feature)
  layer.bindTooltip(feature.locked ? `${yardFeatureName(feature)} (vergrendeld)` : yardFeatureName(feature))
  layer.on('click', () => {
    if (props.enabled && !props.activeKind) emit('select', feature.id)
  })
  layer.on('contextmenu', (event: L.LeafletMouseEvent) => {
    if (!props.enabled) return
    L.DomEvent.stop(event)
    emit('select', feature.id)
    emit('context-menu', {
      x: event.originalEvent.clientX,
      y: event.originalEvent.clientY,
      featureId: feature.id,
      point: toLatLon(event.latlng),
    })
  })
  layer.on('pm:edit', () => scheduleUpdate(feature.id))
  layer.on('pm:dragend', () => scheduleUpdate(feature.id))
  group.addLayer(layer)
  drawn.set(feature.id, { feature, layer })
  const current = shape.value
  if (current?.id === feature.id) {
    if (feature.locked) shape.value = null
    else applyShapeMode(layer, current.mode)
  }
}

/** Only features that changed (a new object from the backend) are drawn again; the rest keeps its edit handles. */
function sync(features: YardFeature[]): void {
  const ids = new Set(features.map((f) => f.id))
  for (const [id, entry] of drawn) {
    if (ids.has(id)) continue
    group.removeLayer(entry.layer)
    drawn.delete(id)
    if (shape.value?.id === id) shape.value = null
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
  for (const { feature, layer } of drawn.values()) layer.setStyle(style(feature, feature.id === props.selectedId))
}

function updateDrawMode(): void {
  const kind = props.enabled ? props.activeKind : null
  const geometry = kind ? yardGeometryType(kind) : null
  if (map.pm.globalDrawModeEnabled()) map.pm.disableDraw()
  if (!kind || geometry === 'Point') return
  clearShapeMode()
  map.pm.enableDraw(geometry === 'LineString' ? 'Line' : 'Polygon', {
    continueDrawing: true,
    pathOptions: style({ kind, locked: false }, false),
  })
}

function onMapClick(event: L.LeafletMouseEvent): void {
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

function onMapContextMenu(event: L.LeafletMouseEvent): void {
  emit('context-menu', {
    x: event.originalEvent.clientX,
    y: event.originalEvent.clientY,
    featureId: null,
    point: toLatLon(event.latlng),
  })
}

function onMouseMove(event: L.LeafletMouseEvent): void {
  pointer = toLatLon(event.latlng)
}

function onMouseOut(): void {
  pointer = null
}

/** A drawn line or area becomes a feature; the drawn layer itself goes away (the answer is drawn instead). */
function onCreate(event: { layer: L.Layer }): void {
  const kind = props.activeKind
  if (!kind) return
  const geometry = yardGeometryType(kind)
  if (geometry === 'Point') return
  const layer = event.layer
  if (!(layer instanceof L.Polyline)) return
  map.removeLayer(layer)
  const latLngs = layer.getLatLngs()
  const points = ((Array.isArray(latLngs[0]) ? latLngs[0] : latLngs) as L.LatLng[]).map(toLatLon)
  emit('create', { kind, geometry: pointsToGeometry(geometry, points) })
}

function onGlobalMode(): void {
  if (map.pm.globalEditModeEnabled()) globalMode.value = 'edit'
  else if (map.pm.globalDragModeEnabled()) globalMode.value = 'move'
  else globalMode.value = null
}

if (props.enabled) {
  map.on('click', onMapClick)
  map.on('contextmenu', onMapContextMenu)
  map.on('mousemove', onMouseMove)
  map.on('mouseout', onMouseOut)
  map.on('pm:create', onCreate)
  map.on('pm:globaleditmodetoggled', onGlobalMode)
  map.on('pm:globaldragmodetoggled', onGlobalMode)
}

watch(() => props.features, sync, { immediate: true })
watch(() => props.selectedId, restyle)
watch(() => [props.activeKind, props.enabled], updateDrawMode, { immediate: true })

// --- Used by the screen (right-click menu and keyboard) ---------------------------------------------------------

/** Reshape or move one feature on its own; the same mode again stops it. */
function setShapeMode(featureId: number, mode: ShapeMode): void {
  const same = shape.value?.id === featureId && shape.value.mode === mode
  clearShapeMode()
  if (same) return
  const entry = drawn.get(featureId)
  if (!entry || entry.feature.locked) return
  shape.value = { id: featureId, mode }
  applyShapeMode(entry.layer, mode)
}

/** Geoman's edit or drag mode for all features; the same mode again stops it. */
function setGlobalMode(mode: ShapeMode): void {
  const editOn = map.pm.globalEditModeEnabled()
  const dragOn = map.pm.globalDragModeEnabled()
  if (editOn) map.pm.disableGlobalEditMode()
  if (dragOn) map.pm.disableGlobalDragMode()
  if (mode === 'edit' && !editOn) map.pm.enableGlobalEditMode()
  if (mode === 'move' && !dragOn) map.pm.enableGlobalDragMode()
  onGlobalMode()
}

/** Esc: stop reshaping or moving (one feature first, then all). True when something was stopped. */
function stopEditing(): boolean {
  if (shape.value) {
    clearShapeMode()
    return true
  }
  if (map.pm.globalEditModeEnabled() || map.pm.globalDragModeEnabled()) {
    if (map.pm.globalEditModeEnabled()) map.pm.disableGlobalEditMode()
    if (map.pm.globalDragModeEnabled()) map.pm.disableGlobalDragMode()
    onGlobalMode()
    return true
  }
  return false
}

/** Ctrl+Z while drawing a line or area: remove the last point. True when there was one to remove. */
function undoDrawPoint(): boolean {
  if (!map.pm.globalDrawModeEnabled()) return false
  const shapes = map.pm.Draw as unknown as Record<string, { _enabled?: boolean; _removeLastVertex?: () => void }>
  const active = [shapes.Line, shapes.Polygon].find((item) => item?._enabled)
  if (!active?._removeLastVertex) return false
  active._removeLastVertex()
  return true
}

/** Send the changes that are still waiting. */
function flush(): void {
  for (const id of [...pending.keys()]) send(id)
}

defineExpose({
  shape,
  globalMode,
  setShapeMode,
  setGlobalMode,
  stopEditing,
  undoDrawPoint,
  flush,
  /** Where the mouse is on the map; null when it is not on the map. */
  pointer: (): LatLon | null => pointer,
})

onBeforeUnmount(() => {
  flush()
  clearShapeMode()
  map.off('click', onMapClick)
  map.off('contextmenu', onMapContextMenu)
  map.off('mousemove', onMouseMove)
  map.off('mouseout', onMouseOut)
  map.off('pm:create', onCreate)
  map.off('pm:globaleditmodetoggled', onGlobalMode)
  map.off('pm:globaldragmodetoggled', onGlobalMode)
  if (props.enabled && map.pm.globalDrawModeEnabled()) map.pm.disableDraw()
  layerControl?.value?.removeLayer(group)
  group.remove()
})
</script>

<template>
  <span hidden data-testid="yard-editor" />
</template>
