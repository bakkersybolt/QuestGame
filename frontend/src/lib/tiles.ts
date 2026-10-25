/**
 * The base layers of the play area map: the PDOK aerial photo (WMTS in EPSG:3857, for stap 2 Erf) and OSM tiles,
 * with a layer switcher. When the aerial photo fails to load, the map falls back to OSM once and says so.
 * Loaded only with the map (Leaflet chunk). In tests and e2e the tiles never go online (`e2e/support/mocks.ts`).
 */
import L from 'leaflet'

export const PDOK_AERIAL_URL =
  'https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0/Actueel_orthoHR/EPSG:3857/{z}/{x}/{y}.jpeg'
export const OSM_TILES_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'

export const AERIAL_LABEL = 'Luchtfoto'
export const OSM_LABEL = 'Kaart'
/** Text of the notice when the aerial photo does not load (`06-schermen.md` #5). */
export const AERIAL_UNAVAILABLE = 'Luchtfoto niet beschikbaar'

/** Highest zoom PDOK delivers; Leaflet scales the tiles up to `MAP_MAX_ZOOM`. */
export const AERIAL_MAX_NATIVE_ZOOM = 19
export const MAP_MAX_ZOOM = 21

export type BaseLayerName = 'aerial' | 'osm'

export interface BaseLayers {
  aerial: L.TileLayer
  osm: L.TileLayer
}

export function createBaseLayers(): BaseLayers {
  return {
    aerial: L.tileLayer(PDOK_AERIAL_URL, {
      maxNativeZoom: AERIAL_MAX_NATIVE_ZOOM,
      maxZoom: MAP_MAX_ZOOM,
      attribution: 'Luchtfoto &copy; <a href="https://www.pdok.nl">PDOK</a> (Beeldmateriaal Nederland)',
    }),
    osm: L.tileLayer(OSM_TILES_URL, {
      maxNativeZoom: 19,
      maxZoom: MAP_MAX_ZOOM,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>-bijdragers',
    }),
  }
}

/** The layer switcher (top right) with both base layers. */
export function addLayerSwitcher(map: L.Map, layers: BaseLayers): L.Control.Layers {
  return L.control
    .layers({ [AERIAL_LABEL]: layers.aerial, [OSM_LABEL]: layers.osm }, undefined, {
      position: 'topright',
    })
    .addTo(map)
}

/** Show one base layer and remove the other. */
export function showBaseLayer(map: L.Map, layers: BaseLayers, name: BaseLayerName): void {
  const show = layers[name]
  const hide = name === 'aerial' ? layers.osm : layers.aerial
  if (map.hasLayer(hide)) map.removeLayer(hide)
  if (!map.hasLayer(show)) show.addTo(map)
}

/**
 * On the first `tileerror` of the aerial photo: switch to OSM and call `onUnavailable` (the screen shows
 * "Luchtfoto niet beschikbaar"). Later errors of the same photo are ignored, so the notice comes once.
 */
export function fallBackOnTileError(map: L.Map, layers: BaseLayers, onUnavailable: () => void): void {
  let failed = false
  layers.aerial.on('tileerror', () => {
    if (failed) return
    failed = true
    showBaseLayer(map, layers, 'osm')
    onUnavailable()
  })
}
