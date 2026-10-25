import { MapPin } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import { PLACE_KIND_ICONS } from '@/lib/places'
import {
  clampCrownRadius,
  geometryToPoints,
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
