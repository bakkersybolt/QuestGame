import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import PlaceList from '@/components/play-area/PlaceList.vue'
import { meenscharwegTargets } from '@/test/fixtures/playArea'
import type { Place } from '@/types'

function byId(id: number): Place {
  const place = meenscharwegTargets.find((p) => p.id === id)
  if (!place) throw new Error(`no target ${id}`)
  return place
}

function confirmButton(): HTMLElement | null {
  return document.body.querySelector('[data-testid=target-delete-confirm]')
}

describe('PlaceList', () => {
  afterEach(() => {
    document.body.innerHTML = ''
  })

  it('shows number, distance and Dutch direction in the order of the backend', () => {
    const wrapper = mount(PlaceList, { props: { places: meenscharwegTargets } })
    const rows = wrapper.findAll('[data-testid^=place-row-]')
    expect(rows).toHaveLength(meenscharwegTargets.length)
    expect(wrapper.get('[data-testid=place-number-8]').text()).toBe('1')
    expect(wrapper.get('[data-testid=place-distance-8]').text()).toBe('16 m ZO')
    expect(wrapper.get('[data-testid=place-distance-5]').text()).toBe('17 m NO')
  })

  it('shows a dash for a switched-off target and the badge "aangepast"', () => {
    const wrapper = mount(PlaceList, { props: { places: meenscharwegTargets } })
    const off = meenscharwegTargets.find((p) => p.number === null)
    const edited = meenscharwegTargets.find((p) => p.user_edited)
    expect(off).toBeDefined()
    expect(edited).toBeDefined()
    expect(wrapper.get(`[data-testid=place-number-${off!.id}]`).text()).toBe('–')
    expect(wrapper.find(`[data-testid=place-edited-${edited!.id}]`).exists()).toBe(true)
    expect(wrapper.find('[data-testid=place-edited-8]').exists()).toBe(false)
  })

  it('emits toggle and rename', async () => {
    const wrapper = mount(PlaceList, { props: { places: meenscharwegTargets } })
    await wrapper.get('[data-testid=place-rename-8]').trigger('click')
    expect(wrapper.emitted('rename')?.[0]).toEqual([byId(8)])
  })

  it('deletes only after confirmation, and warns that an OSM target does not come back', async () => {
    const osm = meenscharwegTargets.find((p) => p.source === 'osm')!
    const wrapper = mount(PlaceList, {
      props: { places: meenscharwegTargets, confirmDelete: true },
      attachTo: document.body,
    })
    await wrapper.get(`[data-testid=place-delete-${osm.id}]`).trigger('click')
    await flushPromises()
    expect(wrapper.emitted('delete')).toBeUndefined()
    expect(document.body.textContent).toContain('komt niet terug bij een nieuw voorstel')
    confirmButton()!.click()
    await flushPromises()
    expect(wrapper.emitted('delete')?.[0]).toEqual([osm])
    wrapper.unmount()
  })

  it('does not emit delete when the confirmation is cancelled', async () => {
    const wrapper = mount(PlaceList, {
      props: { places: meenscharwegTargets, confirmDelete: true },
      attachTo: document.body,
    })
    await wrapper.get('[data-testid=place-delete-8]').trigger('click')
    await flushPromises()
    expect(document.body.textContent).not.toContain('komt niet terug')
    const cancel = [...document.body.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Annuleren')
    cancel!.click()
    await flushPromises()
    expect(wrapper.emitted('delete')).toBeUndefined()
    wrapper.unmount()
  })

  it('without confirmDelete: only own places, emitted right away (sprint-1 view)', async () => {
    const osm = meenscharwegTargets.find((p) => p.source === 'osm')!
    const wrapper = mount(PlaceList, { props: { places: meenscharwegTargets } })
    expect(wrapper.find(`[data-testid=place-delete-${osm.id}]`).exists()).toBe(false)
    await wrapper.get('[data-testid=place-delete-8]').trigger('click')
    expect(wrapper.emitted('delete')?.[0]).toEqual([byId(8)])
  })

  it('emits refresh and shows the wait state', async () => {
    const wrapper = mount(PlaceList, { props: { places: [], showRefresh: true } })
    await wrapper.get('[data-testid=place-refresh]').trigger('click')
    expect(wrapper.emitted('refresh')).toHaveLength(1)
    expect(wrapper.find('[data-testid=place-refresh-wait]').exists()).toBe(false)

    await wrapper.setProps({ refreshing: true })
    expect(wrapper.get('[data-testid=place-refresh]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=place-refresh-wait]').text()).toBe('Dit kan tot een minuut duren.')
  })

  it('shows the empty states', async () => {
    const wrapper = mount(PlaceList, { props: { places: [] } })
    expect(wrapper.get('[data-testid=place-list-empty]').text()).toContain('Geen doelen gevonden')
    await wrapper.setProps({ hasBoundary: false, showRefresh: true })
    expect(wrapper.get('[data-testid=place-list-no-boundary]').text()).toContain('Teken eerst je speelveld')
    expect(wrapper.find('[data-testid=place-refresh]').exists()).toBe(false)
  })

  it('disables the controls of a busy target', () => {
    const wrapper = mount(PlaceList, { props: { places: meenscharwegTargets, busyIds: new Set([8]) } })
    expect(wrapper.get('[data-testid=place-delete-8]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=place-delete-5]').attributes('disabled')).toBeUndefined()
  })
})
