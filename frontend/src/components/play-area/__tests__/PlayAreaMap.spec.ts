/**
 * A smoke test of the real map in jsdom: Leaflet and Geoman load, the boundary, the markers (theme classes, no hex)
 * and the Geoman toolbar are there. Drawing itself needs a real browser (stroom A by hand, or e2e later).
 */
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PlayAreaMap from '@/components/play-area/PlayAreaMap.vue'
import { places, playAreaEmpty, squareUtrecht } from '@/test/fixtures/playArea'

function mountMap(props: Partial<InstanceType<typeof PlayAreaMap>['$props']> = {}) {
  return mount(PlayAreaMap, {
    attachTo: document.body,
    props: { center: { lat: 52.09, lon: 5.12 }, boundary: squareUtrecht, places, ...props },
  })
}

describe('PlayAreaMap', () => {
  it('shows the boundary, one marker per place and the drawing tools', () => {
    const wrapper = mountMap()
    const root = wrapper.get('[data-testid=play-area-map]').element
    expect(root.querySelectorAll('path.play-area-boundary')).toHaveLength(1)
    const markers = [...root.querySelectorAll<HTMLElement>('.leaflet-marker-icon')]
    expect(markers).toHaveLength(places.length)
    expect(markers.filter((m) => m.querySelector('.bg-primary'))).toHaveLength(4)
    expect(markers.filter((m) => m.querySelector('.bg-muted'))).toHaveLength(1)
    expect(markers.every((m) => m.querySelector('svg'))).toBe(true)
    expect(root.querySelector('.leaflet-pm-toolbar')).not.toBeNull()
    expect(root.textContent).toContain('OpenStreetMap')
    wrapper.unmount()
  })

  it('has no boundary yet for an empty play area', () => {
    const wrapper = mountMap({ boundary: playAreaEmpty.boundary, places: [] })
    const root = wrapper.get('[data-testid=play-area-map]').element
    expect(root.querySelector('path.play-area-boundary')).toBeNull()
    expect(root.querySelector('.leaflet-marker-icon')).toBeNull()
    wrapper.unmount()
  })

  it('redraws the markers when the places change', async () => {
    const wrapper = mountMap()
    await wrapper.setProps({ places: places.slice(0, 2) })
    expect(wrapper.element.querySelectorAll('.leaflet-marker-icon')).toHaveLength(2)
    wrapper.unmount()
  })
})
