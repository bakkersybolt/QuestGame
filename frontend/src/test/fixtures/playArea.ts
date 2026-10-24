/**
 * The play area per screen state of #5 Speelveld, typed with the generated API types. The same shapes as
 * `backend/tests/factories.py` (SQUARE_UTRECHT, the Overpass sample). Places are sorted like the backend sorts
 * them: enabled first, then by name (case-insensitive), then by id.
 */
import type { FetchOsmResult, GeoJsonPolygon, GeocodeResult, Place, PlayArea } from '@/types'

/** About 200 x 200 m in the center of Utrecht; GeoJSON order `[lon, lat]`, closed ring. */
export const squareUtrecht: GeoJsonPolygon = {
  type: 'Polygon',
  coordinates: [
    [
      [5.12, 52.0898],
      [5.1229, 52.0898],
      [5.1229, 52.0916],
      [5.12, 52.0916],
      [5.12, 52.0898],
    ],
  ],
}

/** The default center (middle of the Netherlands) of a play area without a boundary. */
export const defaultCenter = { lat: 52.1326, lon: 5.2913 }
const squareCenter = { lat: 52.0907, lon: 5.12145 }

/** Two OSM places on, two own places (on), one OSM place off; in the order of the backend. */
export const places: Place[] = [
  {
    id: 2,
    name: 'Bankje',
    kind: 'bench',
    lat: 52.0903,
    lon: 5.1205,
    source: 'osm',
    osm_id: 'node/2001',
    enabled: true,
  },
  {
    id: 4,
    name: 'de grote eik',
    kind: 'custom',
    lat: 52.0905,
    lon: 5.121,
    source: 'custom',
    osm_id: null,
    enabled: true,
  },
  {
    id: 1,
    name: 'Speeltuin De Wilg',
    kind: 'playground',
    lat: 52.0908,
    lon: 5.1215,
    source: 'osm',
    osm_id: 'way/1001',
    enabled: true,
  },
  {
    id: 5,
    name: 'Zandbak bij de school',
    kind: 'custom',
    lat: 52.0913,
    lon: 5.1225,
    source: 'custom',
    osm_id: null,
    enabled: true,
  },
  {
    id: 3,
    name: 'De Oude Linde',
    kind: 'tree',
    lat: 52.0911,
    lon: 5.1222,
    source: 'osm',
    osm_id: 'node/3001',
    enabled: false,
  },
]

/** Just started: no boundary, no places ("Teken eerst je speelveld"). */
export const playAreaEmpty: PlayArea = {
  id: 1,
  name: 'Speelveld',
  boundary: null,
  center_lat: defaultCenter.lat,
  center_lon: defaultCenter.lon,
  places: [],
}

/** A boundary, no places fetched yet. */
export const playAreaBoundaryNoPlaces: PlayArea = {
  ...playAreaEmpty,
  boundary: squareUtrecht,
  center_lat: squareCenter.lat,
  center_lon: squareCenter.lon,
}

/** A boundary with five places. */
export const playAreaWithPlaces: PlayArea = { ...playAreaBoundaryNoPlaces, places }

/** "3 plekken toegevoegd": the three OSM places are new (the own places came later). */
export const fetchOsmAdded: FetchOsmResult = {
  added: 3,
  places: places.filter((place) => place.source === 'osm'),
}

/** "Geen plekken gevonden; voeg zelf plekken toe". */
export const fetchOsmNone: FetchOsmResult = { added: 0, places: [] }

export const geocodeResults: GeocodeResult[] = [
  { display_name: 'Domplein, Binnenstad, Utrecht, Nederland', lat: 52.0907374, lon: 5.1214209 },
  { display_name: 'Domstraat, Binnenstad, Utrecht, Nederland', lat: 52.0912, lon: 5.1203 },
  { display_name: 'Dompleinbrug, Utrecht, Nederland', lat: 52.0902, lon: 5.1199 },
]

export const geocodeEmpty: GeocodeResult[] = []
