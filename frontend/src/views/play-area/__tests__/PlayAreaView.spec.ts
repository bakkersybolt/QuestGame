import { DOMWrapper, type VueWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, type PropType } from 'vue'
import { toast } from 'vue-sonner'

import AddressSearch from '@/components/play-area/AddressSearch.vue'
import { mockedApi } from '@/test/api'
import {
  defaultCenter,
  mapRefreshEmpty,
  mapRefreshResult,
  mapSvgSample,
  geocodeResults,
  nameTooShortDetail,
  meenscharwegTargets,
  places,
  playAreaBoundaryCircle,
  playAreaWithTargets,
  playAreaWithYard,
  yardFeatureCreate,
  yardFeatureCreated,
  yardFeatures,
  playAreaBoundaryNoPlaces,
  playAreaEmpty,
  playAreaWithPlaces,
  squareUtrecht,
} from '@/test/fixtures/playArea'
import { httpError, mountView, settle } from '@/test/helpers'
import type { LatLon, PlayAreaStep } from '@/lib/places'
import type { GeoJsonPolygon, Place, PlayArea, YardFeature } from '@/types'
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
      step: { type: String, default: 'boundary' },
      base: { type: Object as PropType<LatLon | null>, default: null },
      radiusM: { type: Number, default: 50 },
      warningMarginM: { type: Number, default: 10 },
    },
    emits: ['boundary-change', 'map-click', 'base-change', 'place-move', 'aerial-unavailable'],
    setup:
      (_props, { slots }) =>
      () =>
        h('div', { 'data-testid': 'play-area-map' }, slots.default?.()),
  }),
}))

// What the screen calls on the real editor (right-click menu and keyboard).
const editorApi = vi.hoisted(() => ({
  shape: null,
  globalMode: null,
  setShapeMode: vi.fn(),
  setGlobalMode: vi.fn(),
  stopEditing: vi.fn(() => false),
  undoDrawPoint: vi.fn(() => false),
  flush: vi.fn(),
  pointer: vi.fn((): { lat: number; lon: number } | null => null),
}))

vi.mock('@/components/play-area/YardEditor.vue', () => ({
  default: defineComponent({
    name: 'YardEditorStub',
    props: {
      features: { type: Array as PropType<YardFeature[]>, required: true },
      activeKind: { type: String, default: null },
      selectedId: { type: Number, default: null },
      enabled: { type: Boolean, default: true },
    },
    emits: ['create', 'update', 'select', 'context-menu'],
    setup: (_props, { expose }) => {
      expose(editorApi)
      return () => h('span', { 'data-testid': 'yard-editor' })
    },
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

/** reka-ui tabs switch on a left mousedown. */
async function openStep(wrapper: VueWrapper, step: PlayAreaStep): Promise<void> {
  await wrapper.get(`[data-testid=play-area-tab-${step}]`).trigger('mousedown', { button: 0 })
  await settle()
}

async function mountAt(playArea: PlayArea, step: PlayAreaStep) {
  const wrapper = await mountWith(playArea)
  await openStep(wrapper, step)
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

async function typeName(name: string, kind?: string): Promise<void> {
  await body('[data-testid=place-name-input]').setValue(name)
  if (kind) await body('[data-testid=place-kind-select]').setValue(kind)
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
    it('explains to draw first and switches steps 2–4 off', async () => {
      const wrapper = await mountWith(playAreaEmpty)
      expect(wrapper.get('[data-testid=play-area-no-boundary]').text()).toContain('Teken eerst je speelveld')
      expect(wrapper.get('[data-testid=play-area-tab-boundary]').attributes('disabled')).toBeUndefined()
      for (const step of ['yard', 'targets', 'map']) {
        expect(wrapper.get(`[data-testid=play-area-tab-${step}]`).attributes('disabled')).toBeDefined()
      }
      await openStep(wrapper, 'targets')
      expect(wrapper.get('[data-testid=play-area-step-boundary]').attributes('data-state')).toBe('active')
      expect(wrapper.get('[data-testid=play-area-step-targets]').attributes('data-state')).toBe('inactive')
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      expect(map(wrapper).props('base')).toBeNull()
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
      expect(wrapper.get('[data-testid=play-area-tab-yard]').attributes('disabled')).toBeUndefined()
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
    it('offers "Voorstel maken" and says there are no targets yet', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      expect(wrapper.find('[data-testid=play-area-no-boundary]').exists()).toBe(false)
      expect(wrapper.find('[data-testid=place-refresh]').exists()).toBe(true)
      expect(wrapper.find('[data-testid=play-area-fetch-osm]').exists()).toBe(false)
      expect(wrapper.get('[data-testid=place-list-empty]').text()).toContain('Geen doelen gevonden')
      expect(map(wrapper).props('boundary')).toEqual(squareUtrecht)
      wrapper.unmount()
    })

    it('makes a proposal, loads the play area again and says how many were added', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      api.post.mockResolvedValueOnce({ data: { ...mapRefreshResult, added: 3 } })
      api.get.mockResolvedValueOnce({ data: playAreaWithPlaces })
      await wrapper.get('[data-testid=place-refresh]').trigger('click')
      await settle()
      expect(api.post).toHaveBeenCalledWith('/play-area/map/refresh', undefined, expect.anything())
      expect(toast.success).toHaveBeenCalledWith('3 plekken toegevoegd')
      expect(rowIds(wrapper)).toEqual(places.map((p) => `place-row-${p.id}`))
      expect(map(wrapper).props('places')).toEqual(places)
      wrapper.unmount()
    })

    it('says a proposal found nothing new (mapRefreshEmpty)', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      api.post.mockResolvedValueOnce({ data: mapRefreshEmpty })
      api.get.mockResolvedValueOnce({ data: playAreaBoundaryNoPlaces })
      await wrapper.get('[data-testid=place-refresh]').trigger('click')
      await settle()
      expect(toast.info).toHaveBeenCalledWith('Geen nieuwe plekken gevonden')
      expect(toast.success).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it.each([
      [409, 'Teken eerst je speelveld'],
      [502, 'De kaart kon niet worden opgehaald, probeer het later opnieuw'],
    ])('shows the text of the error table on map/refresh %i', async (status, text) => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      api.post.mockRejectedValueOnce(httpError(status, 'backend detail'))
      await wrapper.get('[data-testid=place-refresh]').trigger('click')
      await settle()
      expect(toast.error).toHaveBeenCalledWith(text)
      wrapper.unmount()
    })

    it('adds an own place with a click on the map', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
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
        kind: 'custom',
      })
      expect(toast.success).toHaveBeenCalledWith('Plek ‘Hek bij de sloot’ toegevoegd')
      expect(rowIds(wrapper)).toEqual(['place-row-9'])
      expect(map(wrapper).props('addingPlace')).toBe(false)
      expect(document.body.querySelector('[data-testid=place-name-dialog]')).toBeNull()
      wrapper.unmount()
    })

    it('adds an own target with a chosen kind', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      await wrapper.get('[data-testid=play-area-add-place]').trigger('click')
      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      api.post.mockResolvedValueOnce({ data: { ...ownPlace, kind: 'gate' } })
      await typeName('Hek bij de sloot', 'gate')
      expect(api.post).toHaveBeenCalledWith('/play-area/places', {
        name: 'Hek bij de sloot',
        lat: ownPlace.lat,
        lon: ownPlace.lon,
        kind: 'gate',
      })
      wrapper.unmount()
    })

    it('checks the name in the form (1–100 characters)', async () => {
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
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
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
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
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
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
      const wrapper = await mountAt(playAreaBoundaryNoPlaces, 'targets')
      map(wrapper).vm.$emit('map-click', { lat: ownPlace.lat, lon: ownPlace.lon })
      await settle()
      expect(document.body.querySelector('[data-testid=place-name-dialog]')).toBeNull()
      wrapper.unmount()
    })
  })

  describe('with places (playAreaWithPlaces)', () => {
    it('lists the places in the order of the backend with kind, source and switch', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      expect(rowIds(wrapper)).toEqual(places.map((p) => `place-row-${p.id}`))
      const bench = wrapper.get('[data-testid=place-row-2]')
      expect(bench.text()).toContain('Bankje')
      expect(bench.get('[data-testid=place-source-2]').text()).toBe('OSM')
      expect(wrapper.get('[data-testid=place-source-4]').text()).toBe('Eigen')
      expect(wrapper.get('[data-testid=place-toggle-2]').attributes('aria-checked')).toBe('true')
      expect(wrapper.get('[data-testid=place-toggle-3]').attributes('aria-checked')).toBe('false')
      // Sprint 2: every target can be deleted (an OSM target is dismissed).
      expect(wrapper.find('[data-testid=place-delete-2]').exists()).toBe(true)
      expect(wrapper.find('[data-testid=place-delete-4]').exists()).toBe(true)
      expect(map(wrapper).props('places')).toEqual(places)
      wrapper.unmount()
    })

    it('switches a place off and keeps it where it is', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      api.patch.mockResolvedValueOnce({ data: { ...bench, enabled: false } })
      await wrapper.get('[data-testid=place-toggle-2]').trigger('click')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/2', { enabled: false })
      expect(wrapper.get('[data-testid=place-toggle-2]').attributes('aria-checked')).toBe('false')
      expect(rowIds(wrapper)[2]).toBe('place-row-2')
      wrapper.unmount()
    })

    it('says a place outside the play area cannot be switched on', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      api.patch.mockRejectedValueOnce(httpError(422, 'buiten'))
      await wrapper.get('[data-testid=place-toggle-3]').trigger('click')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/3', { enabled: true })
      expect(toast.error).toHaveBeenCalledWith('Deze plek ligt buiten het speelveld')
      expect(wrapper.get('[data-testid=place-toggle-3]').attributes('aria-checked')).toBe('false')
      wrapper.unmount()
    })

    it('renames a place', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-rename-2]').trigger('click')
      await settle()
      expect((body('[data-testid=target-name-input]').element as HTMLInputElement).value).toBe('Bankje')
      api.patch.mockResolvedValueOnce({ data: { ...bench, name: 'Bankje bij de vijver' } })
      await body('[data-testid=target-name-input]').setValue('Bankje bij de vijver')
      await body('[data-testid=target-edit-dialog] form').trigger('submit')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/2', { name: 'Bankje bij de vijver' })
      expect(wrapper.get('[data-testid=place-row-2]').text()).toContain('Bankje bij de vijver')
      expect(toast.success).toHaveBeenCalledWith('Plek hernoemd tot ‘Bankje bij de vijver’')
      wrapper.unmount()
    })

    it('changes the kind of a place', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-rename-2]').trigger('click')
      await settle()
      api.patch.mockResolvedValueOnce({ data: { ...bench, kind: 'picnic_table', user_edited: true } })
      await body('[data-testid=target-kind-select]').setValue('picnic_table')
      await body('[data-testid=target-edit-dialog] form').trigger('submit')
      await settle()
      expect(api.patch).toHaveBeenCalledWith('/play-area/places/2', { kind: 'picnic_table' })
      expect(wrapper.get('[data-testid=place-edited-2]').text()).toBe('aangepast')
      wrapper.unmount()
    })

    it('shows "Niet gevonden" in the dialog when the place is gone', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-rename-2]').trigger('click')
      await settle()
      api.patch.mockRejectedValueOnce(httpError(404, 'backend detail'))
      await body('[data-testid=target-kind-select]').setValue('picnic_table')
      await body('[data-testid=target-edit-dialog] form').trigger('submit')
      await settle()
      expect(body('[data-slot=form-alert]').text()).toBe('Niet gevonden')
      wrapper.unmount()
    })

    it('deletes an own place after confirming', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-delete-4]').trigger('click')
      await settle()
      expect(body('[data-testid=target-delete-dialog]').text()).toContain('de grote eik')
      api.delete.mockResolvedValueOnce({})
      await body('[data-testid=target-delete-confirm]').trigger('click')
      await settle()
      expect(api.delete).toHaveBeenCalledWith('/play-area/places/4')
      expect(wrapper.find('[data-testid=place-row-4]').exists()).toBe(false)
      expect(toast.success).toHaveBeenCalledWith('Plek ‘de grote eik’ verwijderd')
      wrapper.unmount()
    })

    it('deletes an OSM target after the warning that it does not come back', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-delete-2]').trigger('click')
      await settle()
      expect(body('[data-testid=target-delete-dialog]').text()).toContain('komt niet terug bij een nieuw voorstel')
      api.delete.mockResolvedValueOnce({})
      await body('[data-testid=target-delete-confirm]').trigger('click')
      await settle()
      expect(api.delete).toHaveBeenCalledWith('/play-area/places/2')
      expect(wrapper.find('[data-testid=place-row-2]').exists()).toBe(false)
      wrapper.unmount()
    })

    it('shows the text of the error table when deleting fails', async () => {
      const wrapper = await mountAt(playAreaWithPlaces, 'targets')
      await wrapper.get('[data-testid=place-delete-5]').trigger('click')
      await settle()
      api.delete.mockRejectedValueOnce(httpError(404))
      await body('[data-testid=target-delete-confirm]').trigger('click')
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
  })

  it('moves the map to a chosen address', async () => {
    const wrapper = await mountWith(playAreaEmpty)
    wrapper.findComponent(AddressSearch).vm.$emit('select', geocodeResults[0])
    await settle()
    expect(map(wrapper).props('focus')).toEqual({ lat: geocodeResults[0]!.lat, lon: geocodeResults[0]!.lon })
    wrapper.unmount()
  })

  describe('stap 1 Grenzen (playAreaBoundaryCircle)', () => {
    it('gives the map the saved base, radius and margin, and no save button without a change', async () => {
      const wrapper = await mountWith(playAreaBoundaryCircle)
      expect(map(wrapper).props('base')).toEqual({ lat: 52.98491268, lon: 5.86354759 })
      expect(map(wrapper).props('radiusM')).toBe(50)
      expect(map(wrapper).props('warningMarginM')).toBe(10)
      expect(map(wrapper).props('step')).toBe('boundary')
      expect(wrapper.get('[data-testid=play-area-address]').text()).toContain('Meenscharweg 39')
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      wrapper.unmount()
    })

    it('sets the base and address from a chosen address and saves them', async () => {
      const wrapper = await mountWith(playAreaBoundaryCircle)
      const result = geocodeResults[0]!
      wrapper.findComponent(AddressSearch).vm.$emit('select', result)
      await settle()
      expect(map(wrapper).props('base')).toEqual({ lat: result.lat, lon: result.lon })
      api.put.mockResolvedValueOnce({ data: playAreaBoundaryCircle })
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(api.put).toHaveBeenCalledWith('/play-area', {
        name: 'Speelveld',
        address: result.display_name,
        base_lat: result.lat,
        base_lon: result.lon,
      })
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      wrapper.unmount()
    })

    it('saves a dragged base', async () => {
      const wrapper = await mountWith(playAreaBoundaryCircle)
      map(wrapper).vm.$emit('base-change', { lat: 52.985, lon: 5.8636 })
      await settle()
      api.put.mockResolvedValueOnce({ data: playAreaBoundaryCircle })
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(api.put).toHaveBeenCalledWith('/play-area', { name: 'Speelveld', base_lat: 52.985, base_lon: 5.8636 })
      wrapper.unmount()
    })

    it('shows the circle live with the sliders and saves radius and margin', async () => {
      const wrapper = await mountWith(playAreaBoundaryCircle)
      await wrapper.get('[data-testid=boundary-radius]').setValue('80')
      await wrapper.get('[data-testid=boundary-margin]').setValue('15')
      expect(map(wrapper).props('radiusM')).toBe(80)
      expect(map(wrapper).props('warningMarginM')).toBe(15)
      api.put.mockResolvedValueOnce({
        data: { ...playAreaBoundaryCircle, radius_m: 80, warning_margin_m: 15, warning_radius_m: 65 },
      })
      await wrapper.get('[data-testid=play-area-save]').trigger('click')
      await settle()
      expect(api.put).toHaveBeenCalledWith('/play-area', { name: 'Speelveld', radius_m: 80, warning_margin_m: 15 })
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      expect(toast.success).toHaveBeenCalledWith('Speelveld opgeslagen.')
      wrapper.unmount()
    })

    it('hides "Opslaan" again when a slider goes back to the saved value', async () => {
      const wrapper = await mountWith(playAreaBoundaryCircle)
      await wrapper.get('[data-testid=boundary-radius]').setValue('60')
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(true)
      await wrapper.get('[data-testid=boundary-radius]').setValue('50')
      expect(wrapper.find('[data-testid=play-area-save]').exists()).toBe(false)
      wrapper.unmount()
    })
  })

  describe('stap 2 Erf (playAreaWithYard)', () => {
    function editor(wrapper: VueWrapper) {
      return wrapper.findComponent({ name: 'YardEditorStub' })
    }

    it('shows the palette and the yard editor with all features', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      expect(map(wrapper).props('step')).toBe('yard')
      expect(editor(wrapper).props('features')).toEqual(yardFeatures)
      expect(wrapper.find('[data-testid=yard-palette]').exists()).toBe(true)
      await wrapper.get('[data-testid=yard-palette-tree]').trigger('click')
      expect(editor(wrapper).props('activeKind')).toBe('tree')
      wrapper.unmount()
    })

    it('creates a feature from the palette', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      api.post.mockResolvedValueOnce({ data: yardFeatureCreated })
      editor(wrapper).vm.$emit('create', yardFeatureCreate)
      await settle()
      expect(api.post).toHaveBeenCalledWith('/play-area/yard-features', yardFeatureCreate)
      expect(toast.success).toHaveBeenCalledWith('Boom toegevoegd')
      expect(editor(wrapper).props('features')).toHaveLength(yardFeatures.length + 1)
      wrapper.unmount()
    })

    it.each([
      [409, 'Teken eerst je speelveld'],
      [422, 'Controleer de invoer'],
    ])('shows the text of the error table when creating fails with %i', async (status, text) => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      api.post.mockRejectedValueOnce(httpError(status, 'backend detail'))
      editor(wrapper).vm.$emit('create', yardFeatureCreate)
      await settle()
      expect(toast.error).toHaveBeenCalledWith(text)
      wrapper.unmount()
    })

    it('sends a dragged feature as PATCH and keeps the answer', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      const tree = yardFeatures.find((f) => f.kind === 'tree')!
      const geometry = { type: 'Point' as const, coordinates: [5.8637, 52.9849] as [number, number] }
      api.patch.mockResolvedValueOnce({ data: { ...tree, geometry } })
      editor(wrapper).vm.$emit('update', tree.id, { geometry })
      await settle()
      expect(api.patch).toHaveBeenCalledWith(`/play-area/yard-features/${tree.id}`, { geometry })
      const features = editor(wrapper).props('features') as YardFeature[]
      expect(features.find((f) => f.id === tree.id)?.geometry).toEqual(geometry)
      wrapper.unmount()
    })

    it('puts a refused change back and shows the text of the error table', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      const tree = yardFeatures.find((f) => f.kind === 'tree')!
      api.patch.mockRejectedValueOnce(httpError(422, 'backend detail'))
      editor(wrapper).vm.$emit('update', tree.id, { crown_radius_m: 20 })
      await settle()
      expect(toast.error).toHaveBeenCalledWith('Controleer de invoer')
      const features = editor(wrapper).props('features') as YardFeature[]
      const redrawn = features.find((f) => f.id === tree.id)!
      // A new object with the saved values: the editor draws it again.
      expect(redrawn).toEqual(tree)
      expect(redrawn).not.toBe(tree)
      wrapper.unmount()
    })

    it('opens the panel of a clicked feature, changes it and deletes it', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      const tree = yardFeatures.find((f) => f.kind === 'tree')!
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      expect(wrapper.get('[data-testid=yard-feature-panel]').text()).toContain(tree.label ?? 'Boom')

      api.patch.mockResolvedValueOnce({ data: { ...tree, needs_check: true } })
      await wrapper.get('[data-testid=yard-feature-needs-check]').trigger('click')
      await settle()
      expect(api.patch).toHaveBeenCalledWith(`/play-area/yard-features/${tree.id}`, { needs_check: true })

      api.delete.mockResolvedValueOnce({})
      await wrapper.get('[data-testid=yard-feature-delete]').trigger('click')
      await settle()
      expect(api.delete).toHaveBeenCalledWith(`/play-area/yard-features/${tree.id}`)
      expect(wrapper.find('[data-testid=yard-feature-panel]').exists()).toBe(false)
      expect(editor(wrapper).props('features')).toHaveLength(yardFeatures.length - 1)
      wrapper.unmount()
    })

    function press(key: string, options: KeyboardEventInit = {}): void {
      window.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...options }))
    }

    const tree = yardFeatures.find((f) => f.kind === 'tree')!

    it('takes back a change with Ctrl+Z', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      const geometry = { type: 'Point' as const, coordinates: [5.8637, 52.9849] as [number, number] }
      api.patch.mockResolvedValueOnce({ data: { ...tree, geometry } })
      editor(wrapper).vm.$emit('update', tree.id, { geometry })
      await settle()
      api.patch.mockResolvedValueOnce({ data: tree })
      press('z', { ctrlKey: true })
      await settle()
      expect(editorApi.flush).toHaveBeenCalled()
      expect(api.patch).toHaveBeenLastCalledWith(`/play-area/yard-features/${tree.id}`, {
        geometry: tree.geometry,
      })
      expect(toast.info).toHaveBeenCalledWith('Ongedaan gemaakt')
      wrapper.unmount()
    })

    it('takes back a delete by creating the feature again', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      api.delete.mockResolvedValueOnce({})
      press('Delete')
      await settle()
      expect(api.delete).toHaveBeenCalledWith(`/play-area/yard-features/${tree.id}`)
      api.post.mockResolvedValueOnce({ data: { ...tree, id: 99 } })
      press('z', { metaKey: true })
      await settle()
      expect(api.post).toHaveBeenCalledWith(
        '/play-area/yard-features',
        expect.objectContaining({ kind: 'tree', geometry: tree.geometry, label: tree.label }),
      )
      expect(editor(wrapper).props('features')).toHaveLength(yardFeatures.length)
      wrapper.unmount()
    })

    it('removes the last drawn point with Ctrl+Z while drawing', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editorApi.undoDrawPoint.mockReturnValueOnce(true)
      press('z', { ctrlKey: true })
      await settle()
      expect(api.patch).not.toHaveBeenCalled()
      expect(toast.info).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it('copies with Ctrl+C and pastes an unlocked copy at the mouse with Ctrl+V', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      press('c', { ctrlKey: true })
      editorApi.pointer.mockReturnValueOnce({ lat: 52.98, lon: 5.86 })
      api.post.mockResolvedValueOnce({
        data: { ...tree, id: 77, geometry: { type: 'Point', coordinates: [5.86, 52.98] } },
      })
      press('v', { ctrlKey: true })
      await settle()
      expect(api.post).toHaveBeenCalledWith(
        '/play-area/yard-features',
        expect.objectContaining({
          kind: 'tree',
          locked: false,
          geometry: { type: 'Point', coordinates: [5.86, 52.98] },
        }),
      )
      expect(editor(wrapper).props('selectedId')).toBe(77)
      wrapper.unmount()
    })

    it('locks with L; a locked feature cannot be deleted', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      api.patch.mockResolvedValueOnce({ data: { ...tree, locked: true } })
      press('l')
      await settle()
      expect(api.patch).toHaveBeenCalledWith(`/play-area/yard-features/${tree.id}`, { locked: true })
      expect(wrapper.get('[data-testid=yard-feature-delete]').attributes('disabled')).toBeDefined()
      press('Delete')
      await settle()
      expect(api.delete).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it('ignores the keys while typing in a field', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      const input = wrapper.get('[data-testid=yard-feature-label]').element as HTMLInputElement
      input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Delete', bubbles: true, cancelable: true }))
      await settle()
      expect(api.delete).not.toHaveBeenCalled()
      wrapper.unmount()
    })

    it('stops drawing, then deselects with Esc', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('select', tree.id)
      await wrapper.get('[data-testid=yard-palette-hedge]').trigger('click')
      press('Escape')
      await settle()
      expect(editor(wrapper).props('activeKind')).toBeNull()
      editor(wrapper).vm.$emit('select', tree.id)
      await settle()
      press('Escape')
      await settle()
      expect(editor(wrapper).props('selectedId')).toBeNull()
      wrapper.unmount()
    })

    it('opens the right-click menu of a feature and runs its items', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('context-menu', { x: 10, y: 10, featureId: tree.id, point: { lat: 1, lon: 2 } })
      await settle()
      const menu = new DOMWrapper(document.body).get('[data-testid=map-context-menu]')
      expect(menu.text()).toContain('Vergrendelen')
      await menu.get('[data-testid=map-menu-edit]').trigger('click')
      expect(editorApi.setShapeMode).toHaveBeenCalledWith(tree.id, 'edit')
      expect(document.body.querySelector('[data-testid=map-context-menu]')).toBeNull()
      wrapper.unmount()
    })

    it('adds a tree at the spot of a right-click on the map', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      editor(wrapper).vm.$emit('context-menu', { x: 10, y: 10, featureId: null, point: { lat: 52.98, lon: 5.86 } })
      await settle()
      const body = new DOMWrapper(document.body)
      expect(body.get('[data-testid=map-menu-paste]').attributes('disabled')).toBeDefined()
      await body.get('[data-testid=map-menu-add]').trigger('click')
      api.post.mockResolvedValueOnce({ data: yardFeatureCreated })
      await body.get('[data-testid=map-menu-add\\:tree]').trigger('click')
      await settle()
      expect(api.post).toHaveBeenCalledWith(
        '/play-area/yard-features',
        expect.objectContaining({ kind: 'tree', geometry: { type: 'Point', coordinates: [5.86, 52.98] } }),
      )
      wrapper.unmount()
    })

    it('says when the aerial photo is not available', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'yard')
      expect(wrapper.find('[data-testid=aerial-unavailable]').exists()).toBe(false)
      map(wrapper).vm.$emit('aerial-unavailable')
      await settle()
      expect(wrapper.get('[data-testid=aerial-unavailable]').text()).toContain('Luchtfoto niet beschikbaar')
      wrapper.unmount()
    })
  })

  describe('stap 3 Doelen (playAreaWithTargets)', () => {
    const target = meenscharwegTargets[0]!

    it('shows the yard read-only as a layer', async () => {
      const wrapper = await mountAt(playAreaWithYard, 'targets')
      const yard = wrapper.findComponent({ name: 'YardEditorStub' })
      expect(yard.props('enabled')).toBe(false)
      expect(yard.props('features')).toEqual(yardFeatures)
      wrapper.unmount()
    })

    it('moves a dragged target with a PATCH', async () => {
      const wrapper = await mountAt(playAreaWithTargets, 'targets')
      expect(map(wrapper).props('step')).toBe('targets')
      const moved = { ...target, lat: 52.9851, lon: 5.8637, distance_m: 12.3 }
      api.patch.mockResolvedValueOnce({ data: moved })
      map(wrapper).vm.$emit('place-move', target, { lat: 52.9851, lon: 5.8637 })
      await settle()
      expect(api.patch).toHaveBeenCalledWith(`/play-area/places/${target.id}`, { lat: 52.9851, lon: 5.8637 })
      expect((map(wrapper).props('places') as Place[]).find((p) => p.id === target.id)).toEqual(moved)
      wrapper.unmount()
    })

    it('puts a target dragged outside the polygon back with the toast of the error table', async () => {
      const wrapper = await mountAt(playAreaWithTargets, 'targets')
      api.patch.mockRejectedValueOnce(httpError(422, 'backend detail'))
      map(wrapper).vm.$emit('place-move', target, { lat: 53, lon: 6 })
      await settle()
      expect(toast.error).toHaveBeenCalledWith('Deze plek ligt buiten het speelveld')
      const redrawn = (map(wrapper).props('places') as Place[]).find((p) => p.id === target.id)!
      expect(redrawn).toEqual(target)
      expect(redrawn).not.toBe(target)
      wrapper.unmount()
    })
  })

  describe('stap 4 Kaart (playAreaWithTargets)', () => {
    function svgCalls(): number {
      return api.get.mock.calls.filter(([url]) => url === '/play-area/map.svg').length
    }

    it('loads the game map when the step opens, and not again without a change', async () => {
      const wrapper = await mountWith(playAreaWithTargets)
      expect(svgCalls()).toBe(0)
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      expect(api.get).toHaveBeenCalledWith('/play-area/map.svg', { responseType: 'text' })
      expect(wrapper.get('[data-testid=game-map-svg]').html()).toContain('<svg')
      expect(wrapper.get('[data-testid=game-map-targets]').text()).toContain('Tuinhuisje of terras')
      expect(map(wrapper).props('step')).toBe('map')
      await openStep(wrapper, 'targets')
      await openStep(wrapper, 'map')
      expect(svgCalls()).toBe(1)
      wrapper.unmount()
    })

    it('loads the game map again after a change to a target', async () => {
      const wrapper = await mountWith(playAreaWithTargets)
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      await openStep(wrapper, 'targets')
      const target = meenscharwegTargets[0]!
      api.patch.mockResolvedValueOnce({ data: { ...target, enabled: false, number: null } })
      await wrapper.get(`[data-testid=place-toggle-${target.id}]`).trigger('click')
      await settle()
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      expect(svgCalls()).toBe(2)
      wrapper.unmount()
    })

    it('loads the game map again after a change to the yard', async () => {
      const wrapper = await mountWith(playAreaWithYard)
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      await openStep(wrapper, 'yard')
      api.post.mockResolvedValueOnce({ data: yardFeatureCreated })
      wrapper.findComponent({ name: 'YardEditorStub' }).vm.$emit('create', yardFeatureCreate)
      await settle()
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      expect(svgCalls()).toBe(2)
      wrapper.unmount()
    })

    it('shows a toast when the download fails', async () => {
      const wrapper = await mountWith(playAreaWithTargets)
      api.get.mockResolvedValueOnce({ data: mapSvgSample })
      await openStep(wrapper, 'map')
      api.get.mockRejectedValueOnce(httpError(409, 'backend detail'))
      await wrapper.get('[data-testid=playfield-download]').trigger('click')
      await settle()
      expect(toast.error).toHaveBeenCalledWith('Teken eerst je speelveld')
      wrapper.unmount()
    })
  })
})
