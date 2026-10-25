import { describe, expect, it } from 'vitest'

import {
  boundaryToLatLngs,
  canDelete,
  latLngsToBoundary,
  PLACE_KIND_ICONS,
  PLACE_KIND_LABELS,
  placeCount,
  placeKindLabel,
  placeSourceLabel,
  sameBoundary,
} from '@/lib/places'
import { places, squareUtrecht } from '@/test/fixtures/playArea'
import type { PlaceKind } from '@/types'

const KINDS: PlaceKind[] = [
  'playground',
  'bench',
  'square',
  'park',
  'pitch',
  'picnic_table',
  'fountain',
  'tree',
  'water',
  'bridge',
  'gate',
  'stile',
  'post_box',
  'info_board',
  'waste_basket',
  'street_lamp',
  'flagpole',
  'shed',
  'lawn',
  'yard',
  'path',
  'custom',
]

describe('places', () => {
  it('has the Dutch label of the sprint plan and an icon for every kind', () => {
    expect(Object.keys(PLACE_KIND_LABELS).sort()).toEqual([...KINDS].sort())
    expect(Object.keys(PLACE_KIND_ICONS).sort()).toEqual([...KINDS].sort())
    expect(placeKindLabel('playground')).toBe('Speeltuin')
    expect(placeKindLabel('bench')).toBe('Bankje')
    expect(placeKindLabel('picnic_table')).toBe('Picknicktafel')
    expect(placeKindLabel('custom')).toBe('Eigen plek')
  })

  it('labels the source as OSM or Eigen', () => {
    expect(placeSourceLabel('osm')).toBe('OSM')
    expect(placeSourceLabel('custom')).toBe('Eigen')
  })

  it('only lets own places be deleted', () => {
    expect(places.filter(canDelete).map((p) => p.id)).toEqual([4, 5])
  })

  it('counts places in Dutch', () => {
    expect(placeCount(1)).toBe('1 plek')
    expect(placeCount(3)).toBe('3 plekken')
  })

  it('turns a GeoJSON ring into map points without the closing point', () => {
    expect(boundaryToLatLngs(squareUtrecht)).toEqual([
      [52.0898, 5.12],
      [52.0898, 5.1229],
      [52.0916, 5.1229],
      [52.0916, 5.12],
    ])
  })

  it('turns drawn points into a closed GeoJSON polygon in [lon, lat] order', () => {
    const points = boundaryToLatLngs(squareUtrecht).map(([lat, lon]) => ({ lat, lon }))
    expect(latLngsToBoundary(points)).toEqual(squareUtrecht)
  })

  it('does not close a ring twice', () => {
    const closed = [
      { lat: 1, lon: 2 },
      { lat: 3, lon: 4 },
      { lat: 5, lon: 2 },
      { lat: 1, lon: 2 },
    ]
    expect(latLngsToBoundary(closed).coordinates[0]).toHaveLength(4)
  })

  it('compares boundaries by their points', () => {
    expect(sameBoundary(squareUtrecht, structuredClone(squareUtrecht))).toBe(true)
    expect(sameBoundary(null, null)).toBe(true)
    expect(sameBoundary(squareUtrecht, null)).toBe(false)
    const moved = structuredClone(squareUtrecht)
    moved.coordinates[0]![1] = [5.13, 52.0898]
    expect(sameBoundary(squareUtrecht, moved)).toBe(false)
  })
})
