/**
 * YardEditor on a real Leaflet map in jsdom (provided as `PlayAreaMap` would). Placing, drawing and dragging are
 * simulated with Leaflet/Geoman events (`click`, `pm:create`, `pm:dragend`, `pm:edit`); the debounce runs on fake
 * timers.
 */
import { mount } from '@vue/test-utils'
import L from 'leaflet'
import '@geoman-io/leaflet-geoman-free'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { shallowRef } from 'vue'

import YardEditor from '@/components/play-area/YardEditor.vue'
import { LAYER_CONTROL_KEY, LEAFLET_MAP_KEY, YARD_OVERLAY_LABEL } from '@/lib/yard'
import { yardFeatures } from '@/test/fixtures/playArea'
import type { YardFeature } from '@/types'

let map: L.Map
let element: HTMLDivElement

beforeEach(() => {
  element = document.createElement('div')
  document.body.appendChild(element)
  map = L.map(element).setView([52.9849, 5.8635], 19)
})

afterEach(() => {
  map.remove()
  element.remove()
  vi.useRealTimers()
})

function mountEditor(props: Partial<InstanceType<typeof YardEditor>['$props']> = {}) {
  return mount(YardEditor, {
    props: { features: yardFeatures, ...props },
    global: { provide: { [LEAFLET_MAP_KEY as symbol]: shallowRef(map) } },
  })
}

function paths(): L.Path[] {
  const found: L.Path[] = []
  map.eachLayer((layer) => {
    if (layer instanceof L.Path) found.push(layer)
  })
  return found
}

const tree = yardFeatures.find((f) => f.kind === 'tree')!
const belt = yardFeatures.find((f) => f.kind === 'tree_belt')!

function layerOf(feature: YardFeature): L.Path {
  const layer = paths().find((p) => p.getTooltip()?.getContent() === (feature.label ?? undefined))
  if (layer) return layer
  throw new Error(`no layer for ${feature.id}`)
}

describe('YardEditor', () => {
  it('draws every feature: trees as circles with their crown radius', () => {
    const wrapper = mountEditor()
    expect(paths()).toHaveLength(yardFeatures.length)
    const circles = paths().filter((p): p is L.Circle => p instanceof L.Circle)
    expect(circles).toHaveLength(yardFeatures.filter((f) => f.kind === 'tree').length)
    expect(circles.map((c) => c.getRadius())).toContain(tree.crown_radius_m)
    wrapper.unmount()
    expect(paths()).toHaveLength(0)
  })

  it('places a tree with a click when the tree is chosen', () => {
    const wrapper = mountEditor({ features: [], activeKind: 'tree' })
    map.fire('click', { latlng: L.latLng(52.9849, 5.8636) })
    expect(wrapper.emitted('create')).toEqual([
      [{ kind: 'tree', geometry: { type: 'Point', coordinates: [5.8636, 52.9849] }, crown_radius_m: 2.5 }],
    ])
    wrapper.unmount()
  })

  it('turns a drawn line into a path and removes the drawn layer', () => {
    const wrapper = mountEditor({ features: [], activeKind: 'path' })
    expect(map.pm.globalDrawModeEnabled()).toBe(true)
    const line = L.polyline([
      [52.9849, 5.8635],
      [52.985, 5.8637],
    ]).addTo(map)
    map.fire('pm:create', { layer: line, shape: 'Line' })
    expect(map.hasLayer(line)).toBe(false)
    expect(wrapper.emitted('create')).toEqual([
      [
        {
          kind: 'path',
          geometry: {
            type: 'LineString',
            coordinates: [
              [5.8635, 52.9849],
              [5.8637, 52.985],
            ],
          },
        },
      ],
    ])
    wrapper.unmount()
    expect(map.pm.globalDrawModeEnabled()).toBe(false)
  })

  it('turns a drawn area into a closed polygon of the chosen kind', () => {
    const wrapper = mountEditor({ features: [], activeKind: 'lawn' })
    const area = L.polygon([
      [52.9849, 5.8635],
      [52.985, 5.8635],
      [52.985, 5.8637],
    ]).addTo(map)
    map.fire('pm:create', { layer: area, shape: 'Polygon' })
    const [[created]] = wrapper.emitted('create') as [[{ kind: string; geometry: { coordinates: number[][][] } }]]
    expect(created.kind).toBe('lawn')
    const ring = created.geometry.coordinates[0]!
    expect(ring).toHaveLength(4)
    expect(ring[0]).toEqual(ring[3])
    wrapper.unmount()
  })

  it('sends a dragged feature once, after the pause', () => {
    vi.useFakeTimers()
    const wrapper = mountEditor({ debounceMs: 400 })
    const layer = layerOf(belt) as L.Polygon
    layer.setLatLngs([
      [52.98531, 5.86326],
      [52.98531, 5.86388],
      [52.98525, 5.86388],
    ])
    layer.fire('pm:dragend')
    layer.fire('pm:dragend')
    expect(wrapper.emitted('update')).toBeUndefined()
    vi.advanceTimersByTime(400)
    const updates = wrapper.emitted('update') as [number, { geometry: { type: string } }][]
    expect(updates).toHaveLength(1)
    expect(updates[0]![0]).toBe(belt.id)
    expect(updates[0]![1].geometry.type).toBe('Polygon')
    wrapper.unmount()
  })

  it('sends the new crown radius when the rim of a tree is dragged', () => {
    vi.useFakeTimers()
    const wrapper = mountEditor({ features: [tree], debounceMs: 100 })
    const circle = paths()[0] as L.Circle
    circle.setRadius(4.26)
    circle.fire('pm:edit')
    vi.advanceTimersByTime(100)
    expect(wrapper.emitted('update')).toEqual([[tree.id, { geometry: tree.geometry, crown_radius_m: 4.3 }]])
    wrapper.unmount()
  })

  it('sends a waiting change when it is unmounted', () => {
    vi.useFakeTimers()
    const wrapper = mountEditor({ features: [tree] })
    paths()[0]!.fire('pm:dragend')
    wrapper.unmount()
    expect(wrapper.emitted('update')).toHaveLength(1)
  })

  it('selects a clicked feature and deselects with a click on the map', () => {
    const wrapper = mountEditor()
    layerOf(belt).fire('click')
    map.fire('click', { latlng: L.latLng(52.9849, 5.8636) })
    expect(wrapper.emitted('select')).toEqual([[belt.id], [null]])
    wrapper.unmount()
  })

  it('redraws only features that changed', async () => {
    const wrapper = mountEditor()
    const before = layerOf(belt)
    const other = yardFeatures.find((f) => f.id !== belt.id && f.label)!
    const otherLayer = layerOf(other)
    await wrapper.setProps({
      features: yardFeatures.map((f) => (f.id === belt.id ? { ...f, label: 'Nieuwe singel' } : f)),
    })
    expect(map.hasLayer(before)).toBe(false)
    expect(map.hasLayer(otherLayer)).toBe(true)
    expect(paths()).toHaveLength(yardFeatures.length)
    await wrapper.setProps({ features: yardFeatures.filter((f) => f.id !== belt.id) })
    expect(paths()).toHaveLength(yardFeatures.length - 1)
    wrapper.unmount()
  })

  it('leaves a locked feature out of Geoman, but it can still be selected', async () => {
    const locked = yardFeatures.map((f) => (f.id === belt.id ? { ...f, locked: true } : f))
    const wrapper = mountEditor({ features: locked })
    const layer = paths().find((p) => p.getTooltip()?.getContent() === `${belt.label} (vergrendeld)`)!
    expect(layer.pm).toBeUndefined()
    expect(layerOf(yardFeatures.find((f) => f.id !== belt.id && f.label)!).pm).toBeDefined()
    layer.fire('click')
    expect(wrapper.emitted('select')).toEqual([[belt.id]])
    // Reshaping it on its own does nothing while it is locked.
    wrapper.vm.setShapeMode(belt.id, 'edit')
    expect(wrapper.vm.shape).toBeNull()
    wrapper.unmount()
  })

  it('reshapes one feature on its own and stops with stopEditing', () => {
    const wrapper = mountEditor()
    wrapper.vm.setShapeMode(belt.id, 'edit')
    expect(wrapper.vm.shape).toEqual({ id: belt.id, mode: 'edit' })
    expect(layerOf(belt).pm.enabled()).toBe(true)
    expect(wrapper.vm.stopEditing()).toBe(true)
    expect(layerOf(belt).pm.enabled()).toBe(false)
    expect(wrapper.vm.stopEditing()).toBe(false)
    wrapper.unmount()
  })

  it('emits the right-click on a feature and on an empty spot', () => {
    const wrapper = mountEditor()
    const originalEvent = new MouseEvent('contextmenu', { clientX: 40, clientY: 50 })
    layerOf(belt).fire('contextmenu', { latlng: L.latLng(52.9849, 5.8636), originalEvent })
    map.fire('contextmenu', { latlng: L.latLng(52.985, 5.8637), originalEvent })
    expect(wrapper.emitted('select')).toEqual([[belt.id]])
    expect(wrapper.emitted('context-menu')).toEqual([
      [{ x: 40, y: 50, featureId: belt.id, point: { lat: 52.9849, lon: 5.8636 } }],
      [{ x: 40, y: 50, featureId: null, point: { lat: 52.985, lon: 5.8637 } }],
    ])
    wrapper.unmount()
  })

  it('remembers the mouse position for pasting', () => {
    const wrapper = mountEditor()
    expect(wrapper.vm.pointer()).toBeNull()
    map.fire('mousemove', { latlng: L.latLng(52.98, 5.86) })
    expect(wrapper.vm.pointer()).toEqual({ lat: 52.98, lon: 5.86 })
    wrapper.unmount()
  })

  it('shows the yard read-only as the overlay of the layer switcher when not enabled', () => {
    const control = L.control.layers().addTo(map)
    const wrapper = mount(YardEditor, {
      props: { features: yardFeatures, enabled: false },
      global: {
        provide: {
          [LEAFLET_MAP_KEY as symbol]: shallowRef(map),
          [LAYER_CONTROL_KEY as symbol]: shallowRef(control),
        },
      },
    })
    expect(element.querySelector('.leaflet-control-layers-overlays')?.textContent).toContain(YARD_OVERLAY_LABEL)
    expect(paths().every((p) => !p.pm && !p.options.interactive)).toBe(true)
    map.fire('click', { latlng: L.latLng(52.9849, 5.8636) })
    expect(wrapper.emitted('select')).toBeUndefined()
    wrapper.unmount()
    expect(element.querySelector('.leaflet-control-layers-overlays')?.textContent).not.toContain(YARD_OVERLAY_LABEL)
  })
})
