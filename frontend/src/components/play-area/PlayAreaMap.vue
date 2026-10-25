<script setup lang="ts">
/**
 * The map of #5 Speelveld. All Leaflet code lives here (and in `YardEditor`, in the slot), so tests of the screen
 * replace it with a stub. What the map offers depends on the step:
 *
 * - `boundary`: draw and edit the polygon (Geoman), drag the base, the circle and its warning ring live.
 * - `yard`: the slot holds `YardEditor`. Geoman offers edit and drag mode.
 * - `targets`: the targets as numbered markers that can be dragged (`place-move`); a click can add one. The slot
 *   holds a read-only `YardEditor`: the yard as the overlay 'Erf' of the layer switcher.
 * - `map`: only shown (stap 4 shows the SVG instead).
 *
 * The base layers come from `lib/tiles.ts`. The aerial photo is the base layer in every step; a choice in the
 * layer switcher stays when the step changes. When the aerial photo fails the map switches to OSM and emits
 * `aerial-unavailable`.
 */
import L from 'leaflet'
import '@geoman-io/leaflet-geoman-free'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { House } from '@lucide/vue'
import { h, nextTick, onBeforeUnmount, onMounted, provide, ref, render, shallowRef, useTemplateRef, watch } from 'vue'

import { cn } from '@/lib/utils'
import {
  boundaryToLatLngs,
  latLngsToBoundary,
  placeKindIcon,
  sameBoundary,
  type LatLon,
  type PlayAreaStep,
} from '@/lib/places'
import {
  addLayerSwitcher,
  createBaseLayers,
  fallBackOnTileError,
  MAP_MAX_ZOOM,
  showBaseLayer,
  type BaseLayerName,
  type BaseLayers,
} from '@/lib/tiles'
import { LAYER_CONTROL_KEY, LEAFLET_MAP_KEY } from '@/lib/yard'
import type { GeoJsonPolygon, Place } from '@/types'

const props = withDefaults(
  defineProps<{
    /** Start view: the center of the play area. */
    center: LatLon
    /** The saved boundary; null = nothing drawn yet. */
    boundary: GeoJsonPolygon | null
    places: Place[]
    /** Fly here (an address that was found); a new object flies again. */
    focus?: LatLon | null
    /** Mode "plek toevoegen": a click on the map emits `map-click`. */
    addingPlace?: boolean
    step?: PlayAreaStep
    /** The base (center of the circle); null = not shown (no polygon and no address yet). */
    base?: LatLon | null
    radiusM?: number
    warningMarginM?: number
  }>(),
  { focus: null, addingPlace: false, step: 'boundary', base: null, radiusM: 50, warningMarginM: 10 },
)

const emit = defineEmits<{
  'boundary-change': [boundary: GeoJsonPolygon]
  'map-click': [point: LatLon]
  'base-change': [point: LatLon]
  /** A target was dragged here; when the backend refuses, the screen puts the saved place back in `places`. */
  'place-move': [place: Place, point: LatLon]
  'aerial-unavailable': []
}>()

const ZOOM_COUNTRY = 7
const ZOOM_STREET = 17
const BOUNDARY_CLASS = 'play-area-boundary'

const container = useTemplateRef<HTMLDivElement>('container')
const mapRef = shallowRef<L.Map | null>(null)
provide(LEAFLET_MAP_KEY, mapRef)
const layerControlRef = shallowRef<L.Control.Layers | null>(null)
provide(LAYER_CONTROL_KEY, layerControlRef)
/** The slot (`YardEditor`) is rendered once the map exists. */
const ready = ref(false)

let map: L.Map | null = null
let baseLayers: BaseLayers | null = null
let aerialFailed = false
/** The base layer chosen in the layer switcher; it stays when the step changes. */
let chosenBase: BaseLayerName | null = null
let boundaryLayer: L.Polygon | null = null
let placesLayer: L.LayerGroup | null = null
let baseMarker: L.Marker | null = null
let circle: L.Circle | null = null
let warningCircle: L.Circle | null = null
/** The boundary as it is now on the map (saved or drawn); used to skip redrawing our own change. */
let shownBoundary: GeoJsonPolygon | null = null

function layerBoundary(layer: L.Polygon): GeoJsonPolygon {
  const latLngs = layer.getLatLngs()
  const ring = (Array.isArray(latLngs[0]) ? latLngs[0] : latLngs) as L.LatLng[]
  return latLngsToBoundary(ring.map((point) => ({ lat: point.lat, lon: point.lng })))
}

function onBoundaryEdited(layer: L.Polygon): void {
  shownBoundary = layerBoundary(layer)
  emit('boundary-change', shownBoundary)
}

/** Only in stap 1 is the polygon editable; elsewhere Geoman ignores it (edit mode there is for the yard). */
function drawBoundary(boundary: GeoJsonPolygon | null): void {
  if (!map) return
  boundaryLayer?.remove()
  boundaryLayer = null
  shownBoundary = boundary
  if (!boundary) return
  const editable = props.step === 'boundary'
  const layer = L.polygon(boundaryToLatLngs(boundary), {
    className: BOUNDARY_CLASS,
    pmIgnore: !editable,
    interactive: editable,
    fillOpacity: props.step === 'yard' ? 0 : 0.15,
  }).addTo(map)
  if (editable) layer.on('pm:edit', () => onBoundaryEdited(layer))
  boundaryLayer = layer
}

function markerIcon(place: Place, draggable: boolean): L.DivIcon {
  const element = document.createElement('div')
  element.className = cn(
    'flex size-7 items-center justify-center rounded-full border-2 border-background text-xs font-bold shadow',
    place.enabled ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
    draggable && 'cursor-move',
  )
  if (place.number != null) element.textContent = String(place.number)
  else render(h(placeKindIcon(place.kind), { size: 16, 'aria-hidden': 'true' }), element)
  return L.divIcon({ html: element, className: '', iconSize: [28, 28], iconAnchor: [14, 14] })
}

function drawPlaces(places: Place[]): void {
  if (!map) return
  placesLayer?.clearLayers()
  placesLayer ??= L.layerGroup([], { pmIgnore: true }).addTo(map)
  // The yard step shows the yard; the targets would only be in the way there.
  if (props.step === 'yard') return
  const draggable = props.step === 'targets'
  for (const place of places) {
    const marker = L.marker([place.lat, place.lon], {
      icon: markerIcon(place, draggable),
      pmIgnore: true,
      draggable,
      autoPan: true,
      title: place.name,
    }).bindTooltip(place.number != null ? `${place.number}. ${place.name}` : place.name)
    marker.on('dragend', () => {
      const point = marker.getLatLng()
      emit('place-move', place, { lat: point.lat, lon: point.lng })
    })
    marker.addTo(placesLayer)
  }
}

function baseIcon(): L.DivIcon {
  const element = document.createElement('div')
  element.className =
    'play-area-base flex size-8 items-center justify-center rounded-full border-2 border-background bg-accent text-accent-foreground shadow-md'
  render(h(House, { size: 16, 'aria-hidden': 'true' }), element)
  return L.divIcon({ html: element, className: '', iconSize: [32, 32], iconAnchor: [16, 16] })
}

/** The base marker and the circle around it, with the dashed orange ring where the warning starts. */
function drawBase(): void {
  if (!map) return
  baseMarker?.remove()
  circle?.remove()
  warningCircle?.remove()
  baseMarker = circle = warningCircle = null
  const base = props.base
  if (!base || props.step === 'yard') return
  const center: [number, number] = [base.lat, base.lon]
  circle = L.circle(center, {
    radius: props.radiusM,
    className: 'play-area-circle',
    fill: false,
    weight: 2,
    dashArray: '8 5',
    pmIgnore: true,
    interactive: false,
  }).addTo(map)
  warningCircle = L.circle(center, {
    radius: Math.max(0, props.radiusM - props.warningMarginM),
    className: 'play-area-warning',
    fill: false,
    weight: 2,
    dashArray: '4 4',
    pmIgnore: true,
    interactive: false,
  }).addTo(map)
  const draggable = props.step === 'boundary'
  baseMarker = L.marker(center, {
    icon: baseIcon(),
    draggable,
    pmIgnore: true,
    title: 'Basis',
    zIndexOffset: 1000,
  })
    .bindTooltip('Basis')
    .addTo(map)
  baseMarker.on('drag', () => {
    const point = baseMarker?.getLatLng()
    if (point) {
      circle?.setLatLng(point)
      warningCircle?.setLatLng(point)
    }
  })
  baseMarker.on('dragend', () => {
    const point = baseMarker?.getLatLng()
    if (point) emit('base-change', { lat: point.lat, lon: point.lng })
  })
}

function updateCircles(): void {
  circle?.setRadius(props.radiusM)
  warningCircle?.setRadius(Math.max(0, props.radiusM - props.warningMarginM))
}

/** The Geoman toolbar of the step: draw/edit the polygon in stap 1, edit/drag the yard in stap 2, else none. */
function setControls(): void {
  if (!map) return
  map.pm.removeControls()
  if (map.pm.globalEditModeEnabled()) map.pm.disableGlobalEditMode()
  if (map.pm.globalDragModeEnabled()) map.pm.disableGlobalDragMode()
  if (props.step !== 'boundary' && props.step !== 'yard') return
  const boundaryStep = props.step === 'boundary'
  map.pm.addControls({
    position: 'topleft',
    drawMarker: false,
    drawCircleMarker: false,
    drawPolyline: false,
    drawRectangle: false,
    drawCircle: false,
    drawText: false,
    drawPolygon: boundaryStep,
    editMode: true,
    dragMode: !boundaryStep,
    cutPolygon: false,
    removalMode: false,
    rotateMode: false,
  })
}

/** The aerial photo in every step, unless it failed or the user chose the map in the layer switcher. */
function showLayersOfStep(): void {
  if (!map || !baseLayers) return
  showBaseLayer(map, baseLayers, aerialFailed ? 'osm' : (chosenBase ?? 'aerial'))
}

function fitView(): void {
  if (!map) return
  if (boundaryLayer) map.fitBounds(boundaryLayer.getBounds(), { padding: [24, 24] })
  else if (props.base) map.setView([props.base.lat, props.base.lon], ZOOM_STREET)
  else map.setView([props.center.lat, props.center.lon], ZOOM_COUNTRY)
}

onMounted(() => {
  if (!container.value) return
  map = L.map(container.value, { zoomControl: true, maxZoom: MAP_MAX_ZOOM })
  baseLayers = createBaseLayers()
  layerControlRef.value = addLayerSwitcher(map, baseLayers)
  map.on('baselayerchange', (event: L.LayersControlEvent) => {
    if (baseLayers) chosenBase = event.layer === baseLayers.osm ? 'osm' : 'aerial'
  })
  fallBackOnTileError(map, baseLayers, () => {
    aerialFailed = true
    emit('aerial-unavailable')
  })
  showLayersOfStep()

  map.pm.setLang('nl')
  map.pm.setGlobalOptions({ pathOptions: { className: BOUNDARY_CLASS } })
  setControls()

  // One boundary: a newly drawn polygon replaces the old one (only in stap 1; in stap 2 Geoman draws the yard).
  map.on('pm:create', (event) => {
    if (props.step !== 'boundary' || !(event.layer instanceof L.Polygon)) return
    boundaryLayer?.remove()
    const layer = event.layer
    layer.on('pm:edit', () => onBoundaryEdited(layer))
    boundaryLayer = layer
    onBoundaryEdited(layer)
  })

  map.on('click', (event: L.LeafletMouseEvent) => {
    if (props.addingPlace && !map?.pm.globalDrawModeEnabled()) {
      emit('map-click', { lat: event.latlng.lat, lon: event.latlng.lng })
    }
  })

  drawBoundary(props.boundary)
  drawBase()
  drawPlaces(props.places)
  fitView()
  mapRef.value = map
  ready.value = true
})

watch(
  () => props.boundary,
  (boundary) => {
    if (sameBoundary(boundary, shownBoundary)) return
    drawBoundary(boundary)
    fitView()
  },
)

watch(
  () => props.places,
  (places) => drawPlaces(places),
)

watch(
  () => [props.base?.lat, props.base?.lon],
  () => drawBase(),
)

watch(() => [props.radiusM, props.warningMarginM], updateCircles)

watch(
  () => props.step,
  async () => {
    setControls()
    showLayersOfStep()
    // Redraw with the editability and markers of the new step; an unsaved drawn polygon stays as shown.
    drawBoundary(shownBoundary)
    drawBase()
    drawPlaces(props.places)
    await nextTick()
    // The map may have been hidden (stap 4); Leaflet needs the new size.
    map?.invalidateSize()
  },
)

// Not a `:class` binding: Vue would overwrite the classes Leaflet puts on the container.
watch(
  () => props.addingPlace,
  (adding) => container.value?.classList.toggle('adding-place', !!adding),
)

watch(
  () => props.focus,
  (focus) => {
    if (focus) map?.flyTo([focus.lat, focus.lon], ZOOM_STREET)
  },
)

onBeforeUnmount(() => {
  ready.value = false
  mapRef.value = null
  layerControlRef.value = null
  map?.remove()
  map = null
})

defineExpose({
  /** For tests: the Leaflet map. */
  leafletMap: () => map,
})
</script>

<template>
  <!-- `isolate`: Leaflet's panes have z-index 400+; keep them below the menus of the app. -->
  <div ref="container" data-testid="play-area-map" class="isolate size-full min-h-80 rounded-xl" />
  <slot v-if="ready" />
</template>

<style scoped>
/* The boundary in the theme color instead of Leaflet's default blue. */
:deep(.play-area-boundary) {
  stroke: var(--primary);
  fill: var(--primary);
}

/* The circle around the base: red where the light goes red, orange where the warning starts (as the prototype). */
:deep(.play-area-circle) {
  stroke: var(--destructive);
}

:deep(.play-area-warning) {
  stroke: var(--warning);
}

:deep(.yard-feature-selected) {
  stroke: var(--accent);
}

/* A locked yard feature: solid outline with a light glow, so it reads as fixed on the aerial photo. */
:deep(.yard-feature-locked) {
  stroke-dasharray: none;
  filter: drop-shadow(0 0 1.5px white);
}

/* Leaflet sets a grab cursor on the container; while adding a place a crosshair shows where it goes. */
.leaflet-container.adding-place {
  cursor: crosshair;
}
</style>
