/**
 * The real map in jsdom: Leaflet and Geoman load; boundary, base, circle, markers (theme classes, no hex) and the
 * Geoman toolbar per step. Dragging is simulated by firing Leaflet's events on the layers (`leafletMap()`); the
 * real mouse drag is for e2e. Tiles never load in jsdom.
 */
import { mount } from '@vue/test-utils'
import L from 'leaflet'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import PlayAreaMap from '@/components/play-area/PlayAreaMap.vue'
import { PDOK_AERIAL_URL } from '@/lib/tiles'
import {
  meenscharwegTargets,
  places,
  playAreaBoundaryCircle,
  playAreaEmpty,
  squareUtrecht,
} from '@/test/fixtures/playArea'

const base = { lat: playAreaBoundaryCircle.base.lat, lon: playAreaBoundaryCircle.base.lon }

function mountMap(props: Partial<InstanceType<typeof PlayAreaMap>['$props']> = {}, slot?: () => unknown) {
  return mount(PlayAreaMap, {
    attachTo: document.body,
    props: { center: { lat: 52.09, lon: 5.12 }, boundary: squareUtrecht, places, ...props },
    slots: slot ? { default: slot } : undefined,
  })
}

function leaflet(wrapper: ReturnType<typeof mountMap>): L.Map {
  const map = (wrapper.vm as unknown as { leafletMap: () => L.Map | null }).leafletMap()
  if (!map) throw new Error('no map')
  return map
}

function layers<T extends L.Layer>(map: L.Map, type: abstract new (...args: never[]) => T): T[] {
  const found: T[] = []
  map.eachLayer((layer) => {
    if (layer instanceof type) found.push(layer)
  })
  return found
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
    // A numbered target shows its number, the others the icon of their kind.
    expect(markers.every((m) => m.querySelector('svg') || /\d/.test(m.textContent ?? ''))).toBe(true)
    expect(root.querySelector('.leaflet-pm-toolbar')).not.toBeNull()
    expect(root.textContent).toContain('PDOK')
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

  describe('stap 1 Grenzen', () => {
    it('draws the base and the circle with its warning ring, live with the radius', async () => {
      const wrapper = mountMap({ boundary: playAreaBoundaryCircle.boundary, places: [], base, radiusM: 50 })
      const root = wrapper.get('[data-testid=play-area-map]').element
      expect(root.querySelector('.play-area-base')).not.toBeNull()
      expect(root.querySelector('path.play-area-circle')).not.toBeNull()
      expect(root.querySelector('path.play-area-warning')).not.toBeNull()
      const map = leaflet(wrapper)
      const radii = () => layers(map, L.Circle).map((c) => c.getRadius())
      expect(radii().sort((a, b) => a - b)).toEqual([40, 50])
      await wrapper.setProps({ radiusM: 80, warningMarginM: 15 })
      expect(radii().sort((a, b) => a - b)).toEqual([65, 80])
      wrapper.unmount()
    })

    it('emits the new base after dragging the base marker', () => {
      const wrapper = mountMap({ boundary: playAreaBoundaryCircle.boundary, places: [], base })
      const marker = layers(leaflet(wrapper), L.Marker).find((m) => m.options.title === 'Basis')!
      expect(marker.options.draggable).toBe(true)
      marker.setLatLng([52.985, 5.8636])
      marker.fire('dragend')
      expect(wrapper.emitted('base-change')).toEqual([[{ lat: 52.985, lon: 5.8636 }]])
      wrapper.unmount()
    })

    it('shows no base before there is a polygon or an address', () => {
      const wrapper = mountMap({ boundary: null, places: [], base: null })
      expect(wrapper.element.querySelector('.play-area-base')).toBeNull()
      expect(wrapper.element.querySelector('path.play-area-circle')).toBeNull()
      wrapper.unmount()
    })
  })

  describe('stap 3 Doelen', () => {
    it('shows numbered targets that can be dragged', () => {
      const wrapper = mountMap({
        boundary: playAreaBoundaryCircle.boundary,
        places: meenscharwegTargets,
        step: 'targets',
      })
      const markers = layers(leaflet(wrapper), L.Marker).filter((m) => m.options.title !== 'Basis')
      expect(markers).toHaveLength(meenscharwegTargets.length)
      expect(markers.every((m) => m.options.draggable)).toBe(true)
      const first = meenscharwegTargets.find((p) => p.number === 1)!
      const icon = wrapper.element.querySelector(`.leaflet-marker-icon[title="${first.name}"]`)
      expect(icon?.textContent).toBe('1')
      wrapper.unmount()
    })

    it('emits place-move with the new point after dragging a target', () => {
      const wrapper = mountMap({
        boundary: playAreaBoundaryCircle.boundary,
        places: meenscharwegTargets,
        step: 'targets',
      })
      const target = meenscharwegTargets[0]!
      const marker = layers(leaflet(wrapper), L.Marker).find((m) => m.options.title === target.name)!
      marker.setLatLng([52.9851, 5.8637])
      marker.fire('dragend')
      expect(wrapper.emitted('place-move')).toEqual([[target, { lat: 52.9851, lon: 5.8637 }]])
      wrapper.unmount()
    })

    it('puts a refused target back when the places come back unchanged', async () => {
      const wrapper = mountMap({
        boundary: playAreaBoundaryCircle.boundary,
        places: meenscharwegTargets,
        step: 'targets',
      })
      const target = meenscharwegTargets[0]!
      const map = leaflet(wrapper)
      const marker = layers(map, L.Marker).find((m) => m.options.title === target.name)!
      marker.setLatLng([53, 6])
      marker.fire('dragend')
      // usePlayArea.movePlace puts a copy of the saved place back after a 422.
      await wrapper.setProps({ places: meenscharwegTargets.map((p) => ({ ...p })) })
      const redrawn = layers(map, L.Marker).find((m) => m.options.title === target.name)!
      expect(redrawn.getLatLng()).toEqual(L.latLng(target.lat, target.lon))
      wrapper.unmount()
    })

    it('does not let targets be dragged in stap 1', () => {
      const wrapper = mountMap({ places: meenscharwegTargets, step: 'boundary' })
      const markers = layers(leaflet(wrapper), L.Marker)
      expect(markers.every((m) => !m.options.draggable)).toBe(true)
      wrapper.unmount()
    })
  })

  describe('stap 2 Erf', () => {
    it('uses the aerial photo, hides the targets and renders the slot', async () => {
      const wrapper = mountMap({ places: meenscharwegTargets, step: 'boundary' }, () =>
        h('i', { 'data-testid': 'slot' }),
      )
      await wrapper.vm.$nextTick()
      expect(wrapper.find('[data-testid=slot]').exists()).toBe(true)
      await wrapper.setProps({ step: 'yard' })
      const map = leaflet(wrapper)
      const tiles = layers(map, L.TileLayer)
      expect(tiles.map((t) => (t as unknown as { _url: string })._url)).toEqual([PDOK_AERIAL_URL])
      expect(layers(map, L.Marker)).toHaveLength(0)
      expect(wrapper.element.querySelector('.leaflet-control-layers')).not.toBeNull()
      wrapper.unmount()
    })

    it('keeps the base layer chosen in the layer switcher when the step changes', async () => {
      const wrapper = mountMap({ step: 'boundary' })
      const map = leaflet(wrapper)
      const url = () => layers(map, L.TileLayer).map((t) => (t as unknown as { _url: string })._url)
      expect(url()).toEqual([PDOK_AERIAL_URL])
      const osmInput = [
        ...(wrapper.element as HTMLElement).querySelectorAll<HTMLLabelElement>('.leaflet-control-layers-base label'),
      ]
        .find((label) => label.textContent?.includes('Kaart'))!
        .querySelector('input')!
      osmInput.click()
      expect(url()).toEqual(['https://tile.openstreetmap.org/{z}/{x}/{y}.png'])
      await wrapper.setProps({ step: 'yard' })
      expect(url()).toEqual(['https://tile.openstreetmap.org/{z}/{x}/{y}.png'])
      wrapper.unmount()
    })

    it('falls back to OSM once with a notice when the aerial photo fails', async () => {
      const wrapper = mountMap({ step: 'yard' })
      const map = leaflet(wrapper)
      const aerial = layers(map, L.TileLayer)[0]!
      aerial.fire('tileerror')
      aerial.fire('tileerror')
      expect(wrapper.emitted('aerial-unavailable')).toHaveLength(1)
      const urls = layers(map, L.TileLayer).map((t) => (t as unknown as { _url: string })._url)
      expect(urls).toEqual(['https://tile.openstreetmap.org/{z}/{x}/{y}.png'])
      // Back to stap 2 later: stays on OSM.
      await wrapper.setProps({ step: 'targets' })
      await wrapper.setProps({ step: 'yard' })
      expect(layers(map, L.TileLayer).map((t) => (t as unknown as { _url: string })._url)).toEqual([
        'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      ])
      wrapper.unmount()
    })
  })
})
