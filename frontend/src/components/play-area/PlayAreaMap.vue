<script setup lang="ts">
/**
 * The map of #5 Speelveld: OSM tiles, the boundary (draw and edit with Geoman) and the places as round icons.
 * All Leaflet code lives in this component, so tests of the screen replace it with a stub.
 */
import L from 'leaflet'
import '@geoman-io/leaflet-geoman-free'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { h, onBeforeUnmount, onMounted, render, useTemplateRef, watch } from 'vue'

import { cn } from '@/lib/utils'
import { boundaryToLatLngs, latLngsToBoundary, placeKindIcon, sameBoundary, type LatLon } from '@/lib/places'
import type { GeoJsonPolygon, Place } from '@/types'

const props = defineProps<{
  /** Start view: the center of the play area. */
  center: LatLon
  /** The saved boundary; null = nothing drawn yet. */
  boundary: GeoJsonPolygon | null
  places: Place[]
  /** Fly here (an address that was found); a new object flies again. */
  focus?: LatLon | null
  /** Mode "plek toevoegen": a click on the map emits `map-click`. */
  addingPlace?: boolean
}>()

const emit = defineEmits<{
  'boundary-change': [boundary: GeoJsonPolygon]
  'map-click': [point: LatLon]
}>()

const ZOOM_COUNTRY = 7
const ZOOM_STREET = 17
const BOUNDARY_CLASS = 'play-area-boundary'

const container = useTemplateRef<HTMLDivElement>('container')
let map: L.Map | null = null
let boundaryLayer: L.Polygon | null = null
let placesLayer: L.LayerGroup | null = null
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

function watchEdits(layer: L.Polygon): void {
  layer.on('pm:edit', () => onBoundaryEdited(layer))
}

function drawBoundary(boundary: GeoJsonPolygon | null): void {
  if (!map) return
  boundaryLayer?.remove()
  boundaryLayer = null
  shownBoundary = boundary
  if (!boundary) return
  boundaryLayer = L.polygon(boundaryToLatLngs(boundary), { className: BOUNDARY_CLASS }).addTo(map)
  watchEdits(boundaryLayer)
}

function markerIcon(place: Place): L.DivIcon {
  const element = document.createElement('div')
  element.className = cn(
    'flex size-7 items-center justify-center rounded-full border-2 border-background shadow',
    place.enabled ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
  )
  render(h(placeKindIcon(place.kind), { size: 16, 'aria-hidden': 'true' }), element)
  return L.divIcon({ html: element, className: '', iconSize: [28, 28], iconAnchor: [14, 14] })
}

function drawPlaces(places: Place[]): void {
  if (!map) return
  placesLayer?.clearLayers()
  placesLayer ??= L.layerGroup([], { pmIgnore: true }).addTo(map)
  for (const place of places) {
    L.marker([place.lat, place.lon], { icon: markerIcon(place), pmIgnore: true, title: place.name })
      .bindTooltip(place.name)
      .addTo(placesLayer)
  }
}

function fitView(): void {
  if (!map) return
  if (boundaryLayer) map.fitBounds(boundaryLayer.getBounds(), { padding: [24, 24] })
  else map.setView([props.center.lat, props.center.lon], ZOOM_COUNTRY)
}

onMounted(() => {
  if (!container.value) return
  map = L.map(container.value, { zoomControl: true })
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>-bijdragers',
  }).addTo(map)

  map.pm.setLang('nl')
  map.pm.setGlobalOptions({ pathOptions: { className: BOUNDARY_CLASS } })
  map.pm.addControls({
    position: 'topleft',
    drawMarker: false,
    drawCircleMarker: false,
    drawPolyline: false,
    drawRectangle: false,
    drawCircle: false,
    drawText: false,
    drawPolygon: true,
    editMode: true,
    dragMode: false,
    cutPolygon: false,
    removalMode: false,
    rotateMode: false,
  })

  // One boundary: a newly drawn polygon replaces the old one.
  map.on('pm:create', (event) => {
    if (!(event.layer instanceof L.Polygon)) return
    boundaryLayer?.remove()
    boundaryLayer = event.layer
    watchEdits(boundaryLayer)
    onBoundaryEdited(boundaryLayer)
  })

  map.on('click', (event: L.LeafletMouseEvent) => {
    if (props.addingPlace && !map?.pm.globalDrawModeEnabled()) {
      emit('map-click', { lat: event.latlng.lat, lon: event.latlng.lng })
    }
  })

  drawBoundary(props.boundary)
  drawPlaces(props.places)
  fitView()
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
  map?.remove()
  map = null
})
</script>

<template>
  <!-- `isolate`: Leaflet's panes have z-index 400+; keep them below the menus of the app. -->
  <div ref="container" data-testid="play-area-map" class="isolate size-full min-h-80 rounded-xl" />
</template>

<style scoped>
/* The boundary in the theme color instead of Leaflet's default blue. */
:deep(.play-area-boundary) {
  stroke: var(--primary);
  fill: var(--primary);
}

/* Leaflet sets a grab cursor on the container; while adding a place a crosshair shows where it goes. */
.leaflet-container.adding-place {
  cursor: crosshair;
}
</style>
