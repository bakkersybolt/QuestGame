import { describe, expect, it } from 'vitest'

import {
  mapSvgSample,
  playAreaBoundaryCircle,
  playAreaWithTargets,
  playAreaWithYard,
  yardFeatures,
} from '@/test/fixtures/playArea'
import type { YardKind } from '@/types'

const YARD_KINDS: YardKind[] = [
  'tree',
  'tree_belt',
  'lawn',
  'paved',
  'garden',
  'water',
  'playground',
  'sand',
  'shed',
  'path',
  'hedge',
  'fence',
  'wall',
  'ditch',
  'stream',
]

describe('play area fixtures (sprint 2)', () => {
  it('has the 10 targets of Meenscharweg, numbered by distance, with an edited and a disabled one', () => {
    const targets = playAreaWithTargets.places
    expect(targets).toHaveLength(10)
    const enabled = targets.filter((t) => t.enabled)
    expect(enabled.map((t) => t.number)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9])
    const distances = enabled.map((t) => t.distance_m)
    expect(distances).toEqual([...distances].sort((a, b) => a - b))
    expect(targets.at(-1)).toMatchObject({ enabled: false, number: null })
    expect(targets.filter((t) => t.user_edited)).toHaveLength(1)
  })

  it('has every yard kind at least once', () => {
    expect(new Set(yardFeatures.map((f) => f.kind))).toEqual(new Set(YARD_KINDS))
    expect(playAreaWithYard.yard_features).toBe(yardFeatures)
  })

  it('has a polygon and circle without targets in the circle state', () => {
    expect(playAreaBoundaryCircle.boundary).not.toBeNull()
    expect(playAreaBoundaryCircle.places).toEqual([])
    expect(playAreaBoundaryCircle.warning_radius_m).toBe(40)
  })

  it('has the SVG of the brainstorm', () => {
    expect(mapSvgSample.startsWith('<svg') || mapSvgSample.startsWith('<?xml')).toBe(true)
  })
})
