import { DOMWrapper, type VueWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, type PropType } from 'vue'
import { toast } from 'vue-sonner'

import AddressSearch from '@/components/play-area/AddressSearch.vue'
import { mockedApi } from '@/test/api'
import {
  defaultCenter,
  fetchOsmAdded,
  fetchOsmNone,
  geocodeResults,
  nameTooShortDetail,
  places,
  playAreaBoundaryNoPlaces,
  playAreaEmpty,
  playAreaWithPlaces,
  squareUtrecht,
} from '@/test/fixtures/playArea'
import { httpError, mountView, settle } from '@/test/helpers'
import type { GeoJsonPolygon, Place, PlayArea } from '@/types'
import PlayAreaView from '@/views/play-area/PlayAreaView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))

// The real map needs Leaflet and a browser; the stub keeps the props and lets a test emit its events.
vi.mock('@/components/play-area/PlayAreaMap.vue', () => ({
  default: defineComponent({
    name: 'PlayAreaMapStub',
    props: {
      center: { type: Object, required: true },
      boundary: { type: Object as PropType<GeoJsonPolygon | null>, default: null },
      places: { type: Array as PropType<Place[]>, required: true },
      focus: { type: Object, default: null },
      addingPlace: { type: Boolean, default: false },
    },
    emits: ['boundary-change', 'map-click'],
    setup: () => () => h('div', { 'data-testid': 'play-area-map' }),
  }),
}))

const api = mockedApi()
// The OSM bench (id 2); its place in `places` follows the backend order
const bench = places.find((place) => place.id === 2)!

const ownPlace: Place = {
  id: 9,
  name: 'Hek bij de sloot',
  kind: 'custom',
  lat: 52.0904,
  lon: 5.1212,
  source: 'custom',
  osm_id: null,
  enabled: true,
  user_edited: false,
  number: null,
  distance_m: 20,
  direction: 'N',
  bearing_deg: 0,
}

async function mountWith(playArea: PlayArea) {
  api.get.mockResolvedValueOnce({ data: playArea })
  const { wrapper } = await mountView(PlayAreaView, '/speelveld')
  await settle()
  return wrapper
}

function map(wrapper: VueWrapper) {
  return wrapper.findComponent({ name: 'PlayAreaMapStub' })
}

/** Dialogs are teleported to the body. */
function body(selector: string): DOMWrapper<HTMLElement> {
  const element = document.body.querySelector<HTMLElement>(selector)
  if (!element) throw new Error(`${selector} not found`)
  return new DOMWrapper(element)
}

async function typeName(name: string): Promise<void> {
  await body('[data-testid=place-name-input]').setValue(name)
  await body('[data-testid=place-name-dialog] form').trigger('submit')
  await settle()
}

function rowIds(wrapper: VueWrapper): string[] {
  return wrapper.findAll('[data-testid^=place-row-]').map((row) => row.attributes('data-testid') ?? '')
}

describe('PlayAreaView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('shows a skeleton while loading', async () => {
    api.get.mockReturnValueOnce(new Promise(() => {}))
    const { wrapper } = await mountView(PlayAreaView, '/speelveld')
    expect(wrapper.find('[data-testid=play-area-loading]').exists()).toBe(true)
    expect(wrapper.find('[data-testid=play-area-map]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows a load error and loads again with "Opnieuw"', async () => {
    api.get.mockRejectedValueOnce(httpError(500))
    const { wrapper } = await mountView(PlayAreaView, '/speelveld')
    await settle()
    expect(wrapper.get('[data-testid=play-area-load-error]').text()).toContain('Het speelveld kon niet worden geladen.')

    api.get.mockResolvedValueOnce({ data: playAreaEmpty })
    await wrapper.get('[data-testid=play-area-retry]').trigger('click')
    await settle()
    expect(wrapper.find('[data-testid=play-area-load-error]').exists()).toBe(false)
    expect(wrapper.find('[data-testid=play-area-no-boundary]').exists()).toBe(true)
    wrapper.unmount()
  })

  describe('without a boundary (playAreaEmpty)', () => {
    it('explains to draw first and disables fetching and adding', async () => {
      const wrapper = await mountWith(playAreaEmpty)
      expect(wrapper.get('[data-testid=play-area-no-boundary]').text()).toContain('Teken eerst je speelveld')
      expect(wrapper.get('[data-testid=play-area-fetch-osm]').attributes('disabled')).toBeDefined()
      expect(wrapper.get('[data-testid=play-area-add-place]').attributes('disabled')).toBeDefined()
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      expect(map(wrapper).props('boundary')).toBeNull()
      expect(map(wrapper).props('center')).toEqual(defaultCenter)
      wrapper.unmount()
    })

    it('saves a drawn boundary', async () => {
      const wrapper = await mountWith(playAreaEmpty)
      map(wrapper).vm.$emit('boundary-change', squareUtrecht)
      await settle()
      api.put.mockResolvedValueOnce({ data: playAreaBoundaryNoPlaces })
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(api.put).toHaveBeenCalledWith('/play-area', { name: 'Speelveld', boundary: squareUtrecht })
      expect(toast.success).toHaveBeenCalledWith('Speelveld opgeslagen.')
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      expect(wrapper.find('[data-testid=play-area-no-boundary]').exists()).toBe(false)
      expect(wrapper.get('[data-testid=play-area-fetch-osm]').attributes('disabled')).toBeUndefined()
      expect(map(wrapper).props('boundary')).toEqual(squareUtrecht)
      wrapper.unmount()
    })

    it('shows the invalid-boundary text from the error table, not the backend detail', async () => {
      const wrapper = await mountWith(playAreaEmpty)
      map(wrapper).vm.$emit('boundary-change', squareUtrecht)
      await settle()
      api.put.mockRejectedValueOnce(httpError(422, 'De grens snijdt zichzelf'))
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(toast.error).toHaveBeenCalledWith(expect.stringContaining('Controleer de invoer'))
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(true)
      wrapper.unmount()
    })
  })

  describe('with a boundary and no places (playAreaBoundaryNoPlaces)', () => {
    it('invites to fetch places', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      expect(wrapper.find('[data-testid=play-area-no-boundary]').exists()).toBe(false)
      expect(wrapper.get('[data-testid=place-list-empty]').text()).toContain('Haal ze op uit OpenStreetMap')
      expect(map(wrapper).props('boundary')).toEqual(squareUtrecht)
      wrapper.unmount()
    })

    it('fetches places and says how many were added (fetchOsmAdded)', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      api.post.mockResolvedValueOnce({ data: fetchOsmAdded })
      await wrapper.get('[data-testid=play-area-fetch-osm]').trigger('click')
      await settle()
      expect(api.post).toHaveBeenCalledWith('/play-area/places/fetch-osm', undefined, expect.anything())
      expect(toast.success).toHaveBeenCalledWith('3 plekken toegevoegd')
      expect(rowIds(wrapper)).toEqual(['place-row-1', 'place-row-2', 'place-row-3'])
      expect(map(wrapper).props('places')).toEqual(fetchOsmAdded.places)
      wrapper.unmount()
    })

    it('says nothing was found and to add places yourself (fetchOsmNone)', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      api.post.mockResolvedValueOnce({ data: fetchOsmNone })
      await wrapper.get('[data-testid=play-area-fetch-osm]').trigger('click')
      await settle()
      expect(wrapper.get('[data-testid=play-area-nothing-found]').text()).toContain(
        'Geen plekken gevonden; voeg zelf plekken toe',
      )
      expect(wrapper.find('[data-testid=place-list-empty]').exists()).toBe(false)
      expect(toast.success).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it.each([
      [409, 'Teken eerst je speelveld'],
      [502, 'De plekken konden niet worden opgehaald, probeer het later opnieuw'],
    ])('shows the text of the error table on fetch-osm %i', async (status, text) => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      api.post.mockRejectedValueOnce(httpError(status, 'backend detail'))
      await wrapper.get('[data-testid=play-area-fetch-osm]').trigger('click')
      await settle()
      expect(toast.error).toHaveBeenCalledWith(text)
      wrapper.unmount()
    })

    it('adds an own place with a click on the map', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      await wrapper.get('[data-testid=play-area-add-place]').trigger('click')
      expect(wrapper.find('[data-testid=play-area-add-hint]').exists()).toBe(true)
      expect(map(wrapper).props('addingPlace')).toBe(true)

      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      api.post.mockResolvedValueOnce({ data: ownPlace })
      await typeName('Hek bij de sloot')
      expect(api.post).toHaveBeenCalledWith('/play-area/places', {
        name: 'Hek bij de sloot',
        lat: ownPlace.lat,
        lon: ownPlace.lon,
      })
      expect(toast.success).toHaveBeenCalledWith('Plek ‘Hek bij de sloot’ toegevoegd')
      expect(rowIds(wrapper)).toEqual(['place-row-9'])
      expect(map(wrapper).props('addingPlace')).toBe(false)
      expect(document.body.querySelector('[data-testid=place-name-dialog]')).toBeNull()
      wrapper.unmount()
    })

    it('checks the name in the form (1–100 characters)', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      await wrapper.get('[data-testid=play-area-add-place]').trigger('click')
      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      await typeName('   ')
      expect(body('[data-testid=place-name-dialog]').text()).toContain('Geef de plek een naam.')
      await typeName('x'.repeat(101))
      expect(body('[data-testid=place-name-dialog]').text()).toContain('Gebruik maximaal 100 tekens.')
      expect(api.post).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it('says a new place lies outside the play area', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      await wrapper.get('[data-testid=play-area-add-place]').trigger('click')
      map(wrapper).vm.$emit('map-click', { lat: 52.2, lon: 5.2 })
      await settle()
      api.post.mockRejectedValueOnce(httpError(422, 'buiten'))
      await typeName('Ver weg')
      expect(body('[data-slot=form-alert]').text()).toBe('Deze plek ligt buiten het speelveld')
      expect(rowIds(wrapper)).toEqual([])
      wrapper.unmount()
    })

    it('puts a Pydantic field error of the backend under the name, not above the form', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      await wrapper.get('[data-testid=play-area-add-place]').trigger('click')
      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      api.post.mockRejectedValueOnce(httpError(422, nameTooShortDetail))
      await typeName('Hek')
      expect(body('[data-testid=place-name-dialog]').text()).toContain('Vul dit veld in.')
      expect(document.body.querySelector('[data-slot=form-alert]')).toBeNull()
      wrapper.unmount()
    })

    it('ignores map clicks when not adding a place', async () => {
      const wrapper = await mountWith(playAreaBoundaryNoPlaces)
      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      expect(document.body.querySelector('[data-testid=place-name-dialog]')).toBeNull()
      wrapper.unmount()
    })
  })

  describe('with places (playAreaWithPlaces)', () => {
    it('lists the places in the order of the backend with kind, source and switch', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      expect(rowIds(wrapper)).toEqual(places.map((p) => `place-row-${p.id}`))
      const bench = wrapper.get('[data-testid=place-row-2]')
      expect(bench.text()).toContain('Bankje')
      expect(bench.get('[data-testid=place-source-2]').text()).toBe('OSM')
      expect(wrapper.get('[data-testid=place-source-4]').text()).toBe('Eigen')
      expect(wrapper.get('[data-testid=place-toggle-2]').attributes('aria-checked')).toBe('true')
      expect(wrapper.get('[data-testid=place-toggle-3]').attributes('aria-checked')).toBe('false')
      // Only own places can be deleted.
      expect(wrapper.find('[data-testid=place-delete-2]').exists()).toBe(false)
      expect(wrapper.find('[data-testid=place-delete-4]').exists()).toBe(true)
      expect(map(wrapper).props('places')).toEqual(places)
      wrapper.unmount()
    })

    it('switches a place off and keeps it where it is', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      api.patch.mockResolvedValueOnce({ data: { ...bench, enabled: false } })
      await wrapper.get('[data-testid=place-toggle-2]').trigger('click')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/2', { enabled: false })
      expect(wrapper.get('[data-testid=place-toggle-2]').attributes('aria-checked')).toBe('false')
      expect(rowIds(wrapper)[2]).toBe('place-row-2')
      wrapper.unmount()
    })

    it('says a place outside the play area cannot be switched on', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      api.patch.mockRejectedValueOnce(httpError(422, 'buiten'))
      await wrapper.get('[data-testid=place-toggle-3]').trigger('click')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/3', { enabled: true })
      expect(toast.error).toHaveBeenCalledWith('Deze plek ligt buiten het speelveld')
      expect(wrapper.get('[data-testid=place-toggle-3]').attributes('aria-checked')).toBe('false')
      wrapper.unmount()
    })

    it('renames a place', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      await wrapper.get('[data-testid=place-rename-2]').trigger('click')
      await settle()
      expect((body('[data-testid=place-name-input]').element as HTMLInputElement).value).toBe('Bankje')
      api.patch.mockResolvedValueOnce({ data: { ...bench, name: 'Bankje bij de vijver' } })
      await typeName('Bankje bij de vijver')
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/2', { name: 'Bankje bij de vijver' })
      expect(wrapper.get('[data-testid=place-row-2]').text()).toContain('Bankje bij de vijver')
      expect(toast.success).toHaveBeenCalledWith('Plek hernoemd tot ‘Bankje bij de vijver’')
      wrapper.unmount()
    })

    it('deletes an own place after confirming', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      await wrapper.get('[data-testid=place-delete-4]').trigger('click')
      await settle()
      expect(body('[data-testid=place-delete-dialog]').text()).toContain('de grote eik')
      api.delete.mockResolvedValueOnce({})
      await body('[data-testid=place-delete-confirm]').trigger('click')
      await settle()
      expect(api.delete).toHaveBeenCalledWith('/play-area/places/4')
      expect(wrapper.find('[data-testid=place-row-4]').exists()).toBe(false)
      expect(toast.success).toHaveBeenCalledWith('Plek ‘de grote eik’ verwijderd')
      wrapper.unmount()
    })

    it('shows the text of the error table when deleting fails', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      await wrapper.get('[data-testid=place-delete-5]').trigger('click')
      await settle()
      api.delete.mockRejectedValueOnce(httpError(404))
      await body('[data-testid=place-delete-confirm]').trigger('click')
      await settle()
      expect(toast.error).toHaveBeenCalledWith('Niet gevonden')
      expect(wrapper.find('[data-testid=place-row-5]').exists()).toBe(true)
      wrapper.unmount()
    })

    it('reports the places that went off after a smaller boundary', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      const smaller = structuredClone(squareUtrecht)
      smaller.coordinates[0]![2] = [5.121, 52.0905]
      map(wrapper).vm.$emit('boundary-change', smaller)
      await settle()
      api.put.mockResolvedValueOnce({
        data: {
          ...playAreaWithPlaces,
          boundary: smaller,
          places: places.map((p) => (p.id === 5 || p.id === 1 ? { ...p, enabled: false } : p)),
        },
      })
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(toast.success).toHaveBeenCalledWith('Speelveld opgeslagen. 2 plekken buiten de grens zijn uitgezet.')
      wrapper.unmount()
    })

    it('says when a new fetch adds nothing', async () => {
      const wrapper = await mountWith(playAreaWithPlaces)
      api.post.mockResolvedValueOnce({ data: { added: 0, places } })
      await wrapper.get('[data-testid=play-area-fetch-osm]').trigger('click')
      await settle()
      expect(toast.info).toHaveBeenCalledWith('Geen nieuwe plekken gevonden')
      expect(wrapper.find('[data-testid=play-area-nothing-found]').exists()).toBe(false)
      wrapper.unmount()
    })
  })

  it('moves the map to a chosen address', async () => {
    const wrapper = await mountWith(playAreaEmpty)
    wrapper.findComponent(AddressSearch).vm.$emit('select', geocodeResults[0])
    await settle()
    expect(map(wrapper).props('focus')).toEqual({ lat: geocodeResults[0]!.lat, lon: geocodeResults[0]!.lon })
    wrapper.unmount()
  })
})
