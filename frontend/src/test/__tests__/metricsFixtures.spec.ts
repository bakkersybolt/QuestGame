import { describe, expect, it } from 'vitest'

import { adminLinks } from '@/components/layout/useNavigation'
import { routes } from '@/router/routes'
import {
  afternoonEvents,
  previewOneChanges,
  settingsVersion0,
  settingsVersion2,
  timelineAfternoon,
} from '@/test/fixtures/metrics'

describe('#12 fixtures (sprint 6b)', () => {
  it('the afternoon has one evaluated outing and one that is still receiving', () => {
    expect(timelineAfternoon.derived.outings.map((o) => o.status)).toEqual(['evaluated', 'receiving'])
    expect(timelineAfternoon.derived.runs.every((r) => r.counts)).toBe(true)
  })

  it('the energy stair goes 5 → 35 with the outing', () => {
    const energy = afternoonEvents.filter((e) => e.kind === 'energy_changed').map((e) => e.energy_after)
    expect(energy).toEqual([5, 35])
  })

  it('version 0 has every default; version 2 changed only the wifi limit', () => {
    expect(settingsVersion0.settings.every((s) => s.value === s.default)).toBe(true)
    const changed = settingsVersion2.settings.filter((s) => s.value !== s.default).map((s) => s.key)
    expect(changed).toEqual(['wifi_weak_dbm'])
  })

  it('the preview lists the outing that changes first', () => {
    expect(previewOneChanges.outings.map((o) => o.passed_changed)).toEqual([true, false])
  })
})

describe('route /metingen', () => {
  it('is lazy, has help and sits in the admin menu between Apparaten and Rondjes', () => {
    const route = routes.find((r) => r.name === 'metrics')
    expect(route?.path).toBe('/metingen')
    expect(route?.meta?.help).toBe('beheer/metingen')
    const labels = adminLinks.map((link) => link.label)
    expect(labels.slice(labels.indexOf('Apparaten'), labels.indexOf('Rondjes') + 1)).toEqual([
      'Apparaten',
      'Metingen',
      'Rondjes',
    ])
  })
})
