import { MapPin } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import { PLACE_KIND_ICONS } from '@/lib/places'
import {
  clampCrownRadius,
  featureToCreate,
  geometryAnchor,
  geometryToPoints,
  moveGeometryTo,
  updateBefore,
  kindsWithSameGeometry,
  pointsToGeometry,
  YARD_KINDS,
  YARD_PALETTE,
  yardFeatureName,
} from '@/lib/yard'
import { yardFeatures } from '@/test/fixtures/playArea'
import type { YardKind } from '@/types'

// The same as `YARD_GEOMETRY` in backend/app/schemas/yard_feature.py.
const BACKEND_GEOMETRY: Record<YardKind, string> = {
  tree: 'Point',
  tree_belt: 'Polygon',
  lawn: 'Polygon',
  paved: 'Polygon',
  garden: 'Polygon',
  water: 'Polygon',
  playground: 'Polygon',
  sand: 'Polygon',
  shed: 'Polygon',
  path: 'LineString',
  hedge: 'LineString',
  fence: 'LineString',
  wall: 'LineString',
  ditch: 'LineString',
  stream: 'LineString',
}

describe('YARD_PALETTE', () => {
  it('has every kind with the geometry of the backend, a Dutch name and colors', () => {
    expect([...YARD_KINDS].sort()).toEqual(Object.keys(BACKEND_GEOMETRY).sort())
    for (const kind of YARD_KINDS) {
      expect(YARD_PALETTE[kind].geometry).toBe(BACKEND_GEOMETRY[kind])
      expect(YARD_PALETTE[kind].label).toMatch(/^[A-Z]/)
      expect(YARD_PALETTE[kind].stroke).toMatch(/^rgb\(/)
    }
    expect(YARD_PALETTE.ditch.label).toBe('Sloot')
  })

  it('offers only kinds with the same geometry', () => {
    expect(kindsWithSameGeometry('tree')).toEqual(['tree'])
    expect(kindsWithSameGeometry('path')).toEqual(['path', 'hedge', 'fence', 'wall', 'ditch', 'stream'])
    expect(kindsWithSameGeometry('lawn')).toHaveLength(8)
  })

  it('names a feature by its label or kind', () => {
    expect(yardFeatureName({ kind: 'shed', label: null })).toBe('Schuur')
    expect(yardFeatureName({ kind: 'shed', label: 'Kippenhok' })).toBe('Kippenhok')
  })

  it('keeps a crown radius within 0.5–15 m', () => {
    expect(clampCrownRadius(0.1)).toBe(0.5)
    expect(clampCrownRadius(20)).toBe(15)
    expect(clampCrownRadius(3.14)).toBe(3.1)
  })
})

describe('geometry conversion', () => {
  const points = [
    { lat: 52.98, lon: 5.86 },
    { lat: 52.99, lon: 5.86 },
    { lat: 52.99, lon: 5.87 },
  ]

  it('makes GeoJSON in [lon, lat] and closes a polygon', () => {
    expect(pointsToGeometry('Point', points.slice(0, 1))).toEqual({ type: 'Point', coordinates: [5.86, 52.98] })
    expect(pointsToGeometry('LineString', points.slice(0, 2)).coordinates).toHaveLength(2)
    const polygon = pointsToGeometry('Polygon', points)
    expect(polygon.type === 'Polygon' && polygon.coordinates[0]).toHaveLength(4)
  })

  it('goes back to the same points', () => {
    for (const type of ['LineString', 'Polygon'] as const) {
      expect(geometryToPoints(pointsToGeometry(type, points))).toEqual(points)
    }
    for (const feature of yardFeatures) {
      expect(pointsToGeometry(feature.geometry.type, geometryToPoints(feature.geometry))).toEqual(feature.geometry)
    }
  })
})

describe('place icons', () => {
  it('has a real icon for every kind except an own place', () => {
    const withPin = Object.entries(PLACE_KIND_ICONS).filter(([, icon]) => icon === MapPin)
    expect(withPin.map(([kind]) => kind)).toEqual(['custom'])
  })
})

describe('copy, paste and undo helpers', () => {
  const tree = yardFeatures.find((f) => f.kind === 'tree')!
  const belt = yardFeatures.find((f) => f.kind === 'tree_belt')!

  it('moves a geometry so its anchor lands on the point', () => {
    const moved = moveGeometryTo(belt.geometry, { lat: 52, lon: 5 })
    const anchor = geometryAnchor(moved)
    expect(anchor.lat).toBeCloseTo(52, 9)
    expect(anchor.lon).toBeCloseTo(5, 9)
    expect(geometryToPoints(moved)).toHaveLength(geometryToPoints(belt.geometry).length)
    expect(moveGeometryTo(tree.geometry, { lat: 52, lon: 5 })).toEqual({ type: 'Point', coordinates: [5, 52] })
  })

  it('keeps everything of a feature for a copy, with a crown radius only for a tree', () => {
    expect(featureToCreate(tree)).toMatchObject({ kind: 'tree', crown_radius_m: tree.crown_radius_m })
    expect(featureToCreate(belt).crown_radius_m).toBeUndefined()
  })

  it('remembers only the fields an update changes', () => {
    const locked = { ...tree, locked: true }
    expect(updateBefore(locked, { locked: false })).toEqual({ locked: true })
    expect(updateBefore(tree, { geometry: belt.geometry, crown_radius_m: 3 })).toEqual({
      geometry: tree.geometry,
      crown_radius_m: tree.crown_radius_m,
    })
  })
})
