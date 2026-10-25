/**
 * Display rules for distance and direction of a target (bouwplan sprint 2, "Gedeelde weergaveregels"): the backend
 * rounds `distance_m` to 1 decimal and gives a `CompassDirection` in English; the screen shows "17 m NW".
 */
import type { CompassDirection } from '@/types'

/** English compass point → Dutch abbreviation (E = O(ost), S = Z(uid)). */
export const COMPASS_LABELS: Readonly<Record<CompassDirection, string>> = {
  N: 'N',
  NE: 'NO',
  E: 'O',
  SE: 'ZO',
  S: 'Z',
  SW: 'ZW',
  W: 'W',
  NW: 'NW',
}

export function compassLabel(direction: CompassDirection): string {
  return COMPASS_LABELS[direction]
}

/** A whole number of metres: 16.9 → "17 m". */
export function formatDistance(distanceM: number): string {
  return `${Math.round(distanceM)} m`
}

/** Distance plus Dutch direction: "17 m NW". */
export function formatDistanceDirection(distanceM: number, direction: CompassDirection): string {
  return `${formatDistance(distanceM)} ${compassLabel(direction)}`
}
