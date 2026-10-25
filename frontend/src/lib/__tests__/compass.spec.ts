import { describe, expect, it } from 'vitest'

import { compassLabel, formatDistance, formatDistanceDirection } from '@/lib/compass'
import { meenscharwegTargets } from '@/test/fixtures/playArea'

describe('compass', () => {
  it.each([
    ['N', 'N'],
    ['NE', 'NO'],
    ['E', 'O'],
    ['SE', 'ZO'],
    ['S', 'Z'],
    ['SW', 'ZW'],
    ['W', 'W'],
    ['NW', 'NW'],
  ] as const)('translates %s to %s', (direction, label) => {
    expect(compassLabel(direction)).toBe(label)
  })

  it('shows the distance as whole metres', () => {
    expect(formatDistance(16.9)).toBe('17 m')
    expect(formatDistance(15.4)).toBe('15 m')
    expect(formatDistance(0)).toBe('0 m')
  })

  it('formats the targets of Meenscharweg like map.html', () => {
    const labels = meenscharwegTargets.slice(0, 3).map((t) => formatDistanceDirection(t.distance_m, t.direction))
    expect(labels).toEqual(['16 m ZO', '17 m NO', '18 m NW'])
  })
})
