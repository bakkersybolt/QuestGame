/**
 * The play area per screen state of #5 Speelveld, typed with the generated API types. The same shapes as
 * `backend/tests/factories.py` (SQUARE_UTRECHT, the Overpass sample, Meenscharweg 39). Places are in the order of
 * the backend: enabled by `number` (distance), then the disabled ones by distance.
 *
 * The Utrecht and Meenscharweg play areas were generated with the real backend builders
 * (`build_play_area_read`, sprint 2 fase 1), so numbers, distances and directions are what the backend returns.
 * Checked in fase 3 against a real `GET /play-area` after `map/refresh` on the fixtures (`EXTERNAL_FIXTURES_DIR`).
 */
import type {
  GeoJsonPolygon,
  GeocodeResult,
  MapRefreshResult,
  Place,
  PlayArea,
  YardFeature,
  YardFeatureCreate,
} from '@/types'

import mapSvg from './map.svg?raw'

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
// The backend sends the centroid unrounded (really 52.09069999999999); rounded here for readability.
const squareCenter = { lat: 52.0907, lon: 5.12145 }

/** Two OSM places on, two own places (on), one OSM place off; in the order of the backend. */
export const places: Place[] = [
  {
    id: 1,
    name: 'Speeltuin De Wilg',
    kind: 'playground',
    lat: 52.0908,
    lon: 5.1215,
    source: 'osm',
    osm_id: 'way/1001',
    enabled: true,
    user_edited: false,
    number: 1,
    distance_m: 11.6,
    direction: 'N',
    bearing_deg: 17,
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
    user_edited: false,
    number: 2,
    distance_m: 37.9,
    direction: 'SW',
    bearing_deg: 234,
  },
  {
    id: 2,
    name: 'Bankje',
    kind: 'bench',
    lat: 52.0903,
    lon: 5.1205,
    source: 'osm',
    osm_id: 'node/2001',
    enabled: true,
    user_edited: false,
    number: 3,
    distance_m: 78.6,
    direction: 'SW',
    bearing_deg: 236,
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
    user_edited: false,
    number: 4,
    distance_m: 97.8,
    direction: 'NE',
    bearing_deg: 47,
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
    user_edited: false,
    number: null,
    distance_m: 67.7,
    direction: 'NE',
    bearing_deg: 49,
  },
]

/** Just started: no boundary, no places ("Teken eerst je speelveld"). */
export const playAreaEmpty: PlayArea = {
  id: 1,
  name: 'Speelveld',
  boundary: null,
  center_lat: defaultCenter.lat,
  center_lon: defaultCenter.lon,
  address: null,
  base: { lat: defaultCenter.lat, lon: defaultCenter.lon, found: false },
  radius_m: 50,
  warning_margin_m: 10,
  warning_radius_m: 40,
  has_map_layers: false,
  osm_fetched_at: null,
  places: [],
  yard_features: [],
}

/** A boundary, no places fetched yet. */
export const playAreaBoundaryNoPlaces: PlayArea = {
  ...playAreaEmpty,
  boundary: squareUtrecht,
  center_lat: squareCenter.lat,
  center_lon: squareCenter.lon,
  base: { lat: squareCenter.lat, lon: squareCenter.lon, found: false },
}

/** A boundary with five places. */
export const playAreaWithPlaces: PlayArea = { ...playAreaBoundaryNoPlaces, places }

/**
 * A real answer for "Domplein Utrecht" (fase 3, via the backend): long names, and two results with exactly the
 * same `display_name` at a different spot. So a list key cannot be the name alone.
 */
export const geocodeResults: GeocodeResult[] = [
  {
    display_name:
      'Domplein, Domplein, Neude, Janskerkhof, Binnenstad City- En Winkelgebied, Binnenstad, Utrecht, Nederland, 3512 JE, Nederland',
    lat: 52.0906186,
    lon: 5.1217495,
  },
  {
    display_name:
      'Domplein, Domplein, Neude, Janskerkhof, Binnenstad City- En Winkelgebied, Binnenstad, Utrecht, Nederland, 3512 JE, Nederland',
    lat: 52.0903656,
    lon: 5.1217382,
  },
  {
    display_name:
      'Domplein, Domplein, Neude, Janskerkhof, Binnenstad City- En Winkelgebied, Binnenstad, Utrecht, Nederland, 3512 JC, Nederland',
    lat: 52.0910551,
    lon: 5.1219044,
  },
]

export const geocodeEmpty: GeocodeResult[] = []

/**
 * The `detail` of a 422 as the backend really sends it, per kind (fase 3, checked against a test backend):
 * - a business rule (outside the boundary, an invalid boundary) is a text, e.g. "Deze plek ligt buiten het
 *   speelveld" or "Controleer de invoer: <reason>";
 * - a field error from Pydantic is a list, like this one for an empty name (POST/PUT, and PATCH with `null`).
 */
export const nameTooShortDetail = [
  {
    type: 'string_too_short',
    loc: ['body', 'name'],
    msg: 'String should have at least 1 character',
    input: '',
    ctx: { min_length: 1 },
  },
]

// --- Sprint 2: play field 2.0 (Meenscharweg 39, fixtures of the brainstorm) ---------------------------------

/** Stap 1 without a polygon: tabs 2-4 are off ("Teken eerst je speelveld"). */
export const playAreaNoBoundary: PlayArea = playAreaEmpty

/** Polygon (about 100 x 88 m) and circle (50 m, margin 10) around the base; no targets or yard features yet. */
export const playAreaBoundaryCircle: PlayArea = {
  ...{
    id: 1,
    name: 'Speelveld',
    boundary: {
      type: 'Polygon',
      coordinates: [
        [
          [5.862831358700799, 52.98456891303781],
          [5.8643235072408, 52.98456891303781],
          [5.8643235072408, 52.985365004950246],
          [5.862831358700799, 52.985365004950246],
          [5.862831358700799, 52.98456891303781],
        ],
      ],
    },
    // The centroid of the polygon (not the base), as the backend sends it
    center_lat: 52.98496695899403,
    center_lon: 5.863577432970799,
    address: 'Meenscharweg 39, 8467SC Vegelinsoord',
    base: {
      lat: 52.98491268,
      lon: 5.86354759,
      found: false,
    },
    radius_m: 50.0,
    warning_margin_m: 10.0,
    warning_radius_m: 40.0,
    has_map_layers: false,
    osm_fetched_at: null,
  },
  places: [],
  yard_features: [],
}

/**
 * The 10 targets of Meenscharweg after "Voorstel maken": 9 own targets from the yard and the ditch from OSM, which
 * the admin renamed (`user_edited`). "Westpad" is switched off (no number, at the bottom).
 */
export const meenscharwegTargets: Place[] = [
  {
    id: 8,
    name: 'Tuinhuisje of terras',
    kind: 'shed',
    lat: 52.9847921,
    lon: 5.8636719,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 1,
    distance_m: 15.7,
    direction: 'SE',
    bearing_deg: 148,
  },
  {
    id: 5,
    name: 'Erf bij de schuur',
    kind: 'yard',
    lat: 52.9849948,
    lon: 5.8637604,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 2,
    distance_m: 16.9,
    direction: 'NE',
    bearing_deg: 58,
  },
  {
    id: 2,
    name: 'Boomgroep naast het huis',
    kind: 'tree',
    lat: 52.9849914,
    lon: 5.8633182,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 3,
    distance_m: 17.7,
    direction: 'NW',
    bearing_deg: 300,
  },
  {
    id: 3,
    name: 'Midden van het grasveld',
    kind: 'lawn',
    lat: 52.9851338,
    lon: 5.8634896,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 4,
    distance_m: 24.7,
    direction: 'N',
    bearing_deg: 351,
  },
  {
    id: 1,
    name: 'Grote boom bij de schuur',
    kind: 'tree',
    lat: 52.9851455,
    lon: 5.8636415,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 5,
    distance_m: 26.5,
    direction: 'N',
    bearing_deg: 14,
  },
  {
    id: 6,
    name: 'Begin van de oprit',
    kind: 'gate',
    lat: 52.9847318,
    lon: 5.8638294,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 6,
    distance_m: 27.5,
    direction: 'SE',
    bearing_deg: 137,
  },
  {
    id: 4,
    name: 'Schuur',
    kind: 'shed',
    lat: 52.9851254,
    lon: 5.8637825,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 7,
    distance_m: 28.3,
    direction: 'NE',
    bearing_deg: 34,
  },
  {
    id: 10,
    name: 'Sloot achter het huis',
    kind: 'water',
    lat: 52.984619,
    lon: 5.8635586,
    source: 'osm',
    osm_id: 'way/86561237',
    enabled: true,
    user_edited: true,
    number: 8,
    distance_m: 32.5,
    direction: 'S',
    bearing_deg: 179,
  },
  {
    id: 7,
    name: 'Doorgang naar het weiland',
    kind: 'gate',
    lat: 52.9852896,
    lon: 5.8639151,
    source: 'custom',
    osm_id: null,
    enabled: true,
    user_edited: false,
    number: 9,
    distance_m: 48.4,
    direction: 'NE',
    bearing_deg: 31,
  },
  {
    id: 9,
    name: 'Westpad',
    kind: 'path',
    lat: 52.9851254,
    lon: 5.8632436,
    source: 'custom',
    osm_id: null,
    enabled: false,
    user_edited: false,
    number: null,
    distance_m: 31.1,
    direction: 'NW',
    bearing_deg: 319,
  },
]

export const playAreaWithTargets: PlayArea = {
  ...{
    id: 1,
    name: 'Speelveld',
    boundary: {
      type: 'Polygon',
      coordinates: [
        [
          [5.862831358700799, 52.98456891303781],
          [5.8643235072408, 52.98456891303781],
          [5.8643235072408, 52.985365004950246],
          [5.862831358700799, 52.985365004950246],
          [5.862831358700799, 52.98456891303781],
        ],
      ],
    },
    // The centroid of the polygon (not the base), as the backend sends it
    center_lat: 52.98496695899403,
    center_lon: 5.863577432970799,
    address: 'Meenscharweg 39, 8467SC Vegelinsoord',
    base: {
      lat: 52.98491268,
      lon: 5.86354759,
      found: true,
    },
    radius_m: 50.0,
    warning_margin_m: 10.0,
    warning_radius_m: 40.0,
    has_map_layers: true,
    osm_fetched_at: '2026-10-25T10:00:00.000000Z',
  },
  places: meenscharwegTargets,
  yard_features: [],
}

/** Every YardKind at least once: the yard of erf.geojson plus one of each missing kind (40 features). */
export const yardFeatures: YardFeature[] = [
  {
    id: 1,
    kind: 'tree_belt',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8632519, 52.9853064],
          [5.8638709, 52.9853097],
          [5.8638709, 52.9852528],
          [5.8632519, 52.9852494],
          [5.8632519, 52.9853064],
        ],
      ],
    },
    label: 'Bomensingel noord',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 2,
    kind: 'tree_belt',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8631746, 52.9853064],
          [5.8632519, 52.9853064],
          [5.8632519, 52.9847318],
          [5.8631746, 52.9847318],
          [5.8631746, 52.9853064],
        ],
      ],
    },
    label: 'Bomensingel west',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 3,
    kind: 'tree_belt',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8638875, 52.9852394],
          [5.8639648, 52.9852461],
          [5.8639704, 52.9847318],
          [5.8638875, 52.9847318],
          [5.8638875, 52.9852394],
        ],
      ],
    },
    label: 'Bomensingel oost',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 4,
    kind: 'tree_belt',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8632519, 52.9847803],
          [5.8638101, 52.9847803],
          [5.8638101, 52.9847368],
          [5.8632519, 52.9847368],
          [5.8632519, 52.9847803],
        ],
      ],
    },
    label: 'Bomensingel zuid',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 5,
    kind: 'tree_belt',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8638488, 52.9847803],
          [5.8638875, 52.9847803],
          [5.8638875, 52.9847368],
          [5.8638488, 52.9847368],
          [5.8638488, 52.9847803],
        ],
      ],
    },
    label: null,
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 6,
    kind: 'lawn',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8633873, 52.9852193],
          [5.8636056, 52.9852293],
          [5.8636222, 52.9850886],
          [5.8636222, 52.9850484],
          [5.8634011, 52.985045],
          [5.8632961, 52.9850551],
          [5.8632961, 52.9851489],
          [5.8633846, 52.9851656],
          [5.8633873, 52.9852193],
        ],
      ],
    },
    label: 'Grasveld',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 7,
    kind: 'paved',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8636277, 52.9850852],
          [5.8637272, 52.985102],
          [5.8637383, 52.9851891],
          [5.8637935, 52.985236],
          [5.8638764, 52.9852394],
          [5.8638764, 52.9850216],
          [5.8638488, 52.9849378],
          [5.863799, 52.9849378],
          [5.8637604, 52.9850048],
          [5.8636443, 52.985035],
          [5.8636277, 52.9850852],
        ],
      ],
    },
    label: 'Erf bij de schuur',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 8,
    kind: 'path',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8638294, 52.9846765],
        [5.8638294, 52.9847401],
        [5.8638294, 52.9847803],
        [5.863835, 52.9848741],
        [5.8638212, 52.9849378],
      ],
    },
    label: 'Oprit',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 9,
    kind: 'path',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8638764, 52.9852327],
        [5.8639096, 52.9852762],
        [5.8639206, 52.9853164],
      ],
    },
    label: 'Doorgang naar het weiland',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 10,
    kind: 'path',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.863263, 52.985241],
        [5.8632436, 52.9852327],
        [5.8632436, 52.9850249],
      ],
    },
    label: 'Pad langs de westkant',
    crown_radius_m: null,
    needs_check: true,
    locked: false,
    source: 'user',
  },
  {
    id: 11,
    kind: 'shed',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8636305, 52.9848055],
          [5.8637134, 52.9848071],
          [5.8637134, 52.9847787],
          [5.8636305, 52.984777],
          [5.8636305, 52.9848055],
        ],
      ],
    },
    label: 'Tuinhuisje of terras',
    crown_radius_m: null,
    needs_check: true,
    locked: false,
    source: 'user',
  },
  {
    id: 12,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8636415, 52.9851455],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 13,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8633376, 52.9852042],
    },
    label: null,
    crown_radius_m: 2.8,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 14,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8634979, 52.9852293],
    },
    label: null,
    crown_radius_m: 1.9,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 15,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8633182, 52.9849914],
    },
    label: null,
    crown_radius_m: 4.5,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 16,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8633735, 52.9848825],
    },
    label: null,
    crown_radius_m: 3.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 17,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8635531, 52.9848323],
    },
    label: null,
    crown_radius_m: 2.4,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 18,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8636996, 52.9848825],
    },
    label: null,
    crown_radius_m: 2.8,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 19,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.863788, 52.9848658],
    },
    label: null,
    crown_radius_m: 2.0,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 20,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8634702, 52.9848239],
    },
    label: null,
    crown_radius_m: 2.0,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 21,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8629259, 52.9846932],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 22,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.863064, 52.9846966],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 23,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8633901, 52.9846899],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 24,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8635117, 52.9846865],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 25,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8636388, 52.9846932],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 26,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8639483, 52.9846966],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 27,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8640754, 52.9846999],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 28,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.864208, 52.9847066],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 29,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8629259, 52.9847937],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 30,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.863064, 52.9847971],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 31,
    kind: 'tree',
    geometry: {
      type: 'Point',
      coordinates: [5.8642301, 52.9848658],
    },
    label: null,
    crown_radius_m: 2.6,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 32,
    kind: 'garden',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8633, 52.98478],
          [5.86335, 52.98478],
          [5.86335, 52.98481],
          [5.8633, 52.98478],
        ],
      ],
    },
    label: 'Moestuin',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 33,
    kind: 'water',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.8634, 52.9847],
          [5.86346, 52.9847],
          [5.86346, 52.98473],
          [5.8634, 52.9847],
        ],
      ],
    },
    label: 'Vijver',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 34,
    kind: 'playground',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.86325, 52.98488],
          [5.86329, 52.98488],
          [5.86329, 52.98491],
          [5.86325, 52.98488],
        ],
      ],
    },
    label: 'Schommel',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 35,
    kind: 'sand',
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [5.86326, 52.98493],
          [5.86328, 52.98493],
          [5.86328, 52.98495],
          [5.86326, 52.98493],
        ],
      ],
    },
    label: 'Zandbak',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 36,
    kind: 'hedge',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8632, 52.9847],
        [5.8632, 52.985],
      ],
    },
    label: 'Beukenhaag',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 37,
    kind: 'fence',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8639, 52.9847],
        [5.8639, 52.985],
      ],
    },
    label: null,
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 38,
    kind: 'wall',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8634, 52.98505],
        [5.8635, 52.98505],
      ],
    },
    label: null,
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 39,
    kind: 'ditch',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8631, 52.98462],
        [5.864, 52.98462],
      ],
    },
    label: 'Sloot',
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
  {
    id: 40,
    kind: 'stream',
    geometry: {
      type: 'LineString',
      coordinates: [
        [5.8631, 52.98458],
        [5.864, 52.98456],
      ],
    },
    label: null,
    crown_radius_m: null,
    needs_check: false,
    locked: false,
    source: 'user',
  },
]

export const playAreaWithYard: PlayArea = { ...playAreaWithTargets, yard_features: yardFeatures }

/** "Voorstel maken" found the base building and added the ditch. */
export const mapRefreshResult: MapRefreshResult = {
  added: 1,
  updated: 0,
  kept_edited: 0,
  base_found: true,
  layer_counts: { buildings: 4, roads: 1, paths: 0, waterways: 0, trees: 0 },
}

/** Nothing in OpenStreetMap around the base. */
export const mapRefreshEmpty: MapRefreshResult = {
  added: 0,
  updated: 0,
  kept_edited: 0,
  base_found: false,
  layer_counts: { buildings: 0, roads: 0, paths: 0, waterways: 0, trees: 0 },
}

/** The `map.svg` of the brainstorm (`speelveld/map.svg`) as the text `getMapSvg` returns. */
export const mapSvgSample: string = mapSvg

/** A tree from the palette, as sent... */
export const yardFeatureCreate: YardFeatureCreate = {
  kind: 'tree',
  geometry: { type: 'Point', coordinates: [5.8636, 52.9849] },
}

/** ...and as the backend returns it (crown radius 2.5 by default). */
export const yardFeatureCreated: YardFeature = {
  id: 41,
  kind: 'tree',
  geometry: { type: 'Point', coordinates: [5.8636, 52.9849] },
  label: null,
  crown_radius_m: 2.5,
  needs_check: false,
  locked: false,
  source: 'user',
}
