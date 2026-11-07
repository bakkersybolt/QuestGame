import { mount, type VueWrapper } from '@vue/test-utils'
import { SelectRoot } from 'reka-ui'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import DeviceCompassCard, { type CompassReading } from '@/components/devices/DeviceCompassCard.vue'
import { mockedApi } from '@/test/api'
import {
  TARGET_PLACE,
  compassNorth,
  compassQuestTarget,
  deviceCompassNorth,
  deviceCompassOff,
  deviceCompassQuest,
  deviceCompassUnlinked,
  testQuestCreate,
  testQuestNoDevice,
  testQuestPlaceGone,
  testQuestRead,
} from '@/test/fixtures/compass'
import { deviceLinked } from '@/test/fixtures/console'
import { playAreaWithPlaces } from '@/test/fixtures/playArea'
import { httpError, settle } from '@/test/helpers'
import type { Device } from '@/types'

// The card calls `services/devices`, `services/player` and `services/playArea`; like the other component specs the
// axios instance underneath is mocked, so the URLs and bodies are checked as well.
vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
const api = mockedApi()

/** The device that `GET /devices/comm-1` returns after a test quest is given or stopped. */
let refreshed: Device = deviceCompassQuest

function mockGets() {
  api.get.mockImplementation(async (url: string) => {
    if (url === '/play-area') return { data: playAreaWithPlaces }
    if (url === '/devices/comm-1') return { data: refreshed }
    throw new Error(`unexpected ${url}`)
  })
}

async function mountCard(device: Device, reading: CompassReading | null = null, busy = false) {
  const wrapper = mount(DeviceCompassCard, { props: { device, reading, busy }, attachTo: document.body })
  await settle()
  return wrapper
}

/**
 * Picks a value in one of the reka selects (0 = Stand, 1 = Plek). Opening the popper needs pointer events and
 * layout that jsdom lacks, so emit the change like a chosen item does.
 */
async function choose(wrapper: VueWrapper, index: number, value: string | number) {
  wrapper.findAllComponents(SelectRoot)[index]!.vm.$emit('update:modelValue', value)
  await settle()
}

const READ_AT = '2026-11-07T10:15:30Z'

describe('DeviceCompassCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    refreshed = deviceCompassQuest
    mockGets()
  })

  it('in the stand quest shows the target of the open quest', async () => {
    const wrapper = await mountCard(deviceCompassQuest)
    expect(wrapper.get('[data-testid=compass-mode]').text()).toBe('Doel van de opdracht')
    expect(wrapper.get('[data-testid=compass-target]').text()).toBe('Wijst naar: de grote eik (straal 10 m)')
    expect(wrapper.find('[data-testid=compass-no-target]').exists()).toBe(false)
    expect(api.get).toHaveBeenCalledWith('/play-area')
    wrapper.unmount()
  })

  it('in the stand quest without a target says so', async () => {
    const wrapper = await mountCard({ ...deviceLinked, compass: { mode: 'quest', target: null } })
    expect(wrapper.get('[data-testid=compass-no-target]').text()).toBe('Geen opdracht met een doel')
    wrapper.unmount()
  })

  it.each([
    [deviceCompassNorth, 'Noorden', 'Een ijsblauw licht wijst naar het noorden.'],
    [deviceCompassOff, 'Uit', 'De ring toont de kleur van de kop.'],
  ])('shows the stand %# without a target line', async (device, label, hint) => {
    const wrapper = await mountCard(device)
    expect(wrapper.get('[data-testid=compass-mode]').text()).toBe(label)
    expect(wrapper.get('[data-testid=compass-mode-hint]').text()).toBe(hint)
    expect(wrapper.find('[data-testid=compass-target]').exists()).toBe(false)
    expect(wrapper.find('[data-testid=compass-no-target]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('saves a new stand and emits the compass of the answer', async () => {
    api.put.mockResolvedValue({ data: deviceCompassNorth })
    const wrapper = await mountCard(deviceCompassQuest)
    await choose(wrapper, 0, 'north')
    expect(api.put).toHaveBeenCalledWith('/devices/comm-1/compass', { mode: 'north' })
    expect(wrapper.emitted('updated')).toEqual([[compassNorth]])
    expect(toast.success).toHaveBeenCalledWith('Kompas: Noorden.')
    wrapper.unmount()
  })

  it('does not save the same stand again', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    await choose(wrapper, 0, 'north')
    expect(api.put).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it.each([
    [404, 'Dit apparaat bestaat niet meer.'],
    [403, 'De stand van het kompas kon niet worden opgeslagen. Je hebt hier geen rechten voor.'],
  ])('shows a %i on the stand as a toast in Dutch', async (status, text) => {
    api.put.mockRejectedValue(httpError(status, 'Device not found'))
    const wrapper = await mountCard(deviceCompassQuest)
    await choose(wrapper, 0, 'off')
    expect(toast.error).toHaveBeenCalledWith(text)
    expect(wrapper.emitted('updated')).toBeUndefined()
    expect(wrapper.get('[data-testid=compass-mode]').text()).toBe('Doel van de opdracht')
    wrapper.unmount()
  })

  it('gives a test quest to the chosen place, then fetches the target again', async () => {
    api.post.mockResolvedValue({ data: testQuestRead })
    const wrapper = await mountCard(deviceCompassOff)
    await choose(wrapper, 1, TARGET_PLACE.id)
    await wrapper.get('[data-testid=test-quest-form]').trigger('submit')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/player/test-quest', testQuestCreate)
    expect(toast.success).toHaveBeenCalledWith(`Testopdracht gegeven: ${testQuestRead.instruction}`)
    expect(api.get).toHaveBeenCalledWith('/devices/comm-1')
    expect(wrapper.emitted('updated')).toEqual([[compassQuestTarget]])
    wrapper.unmount()
  })

  it('sends the chosen radius', async () => {
    api.post.mockResolvedValue({ data: { ...testQuestRead, radius_m: 25 } })
    const wrapper = await mountCard(deviceCompassQuest)
    await choose(wrapper, 1, TARGET_PLACE.id)
    await wrapper.get('[data-testid=test-quest-radius]').setValue('25')
    await wrapper.get('[data-testid=test-quest-form]').trigger('submit')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/player/test-quest', { place_id: TARGET_PLACE.id, radius_m: 25 })
    wrapper.unmount()
  })

  it('asks for a place and a radius of 5 to 30 m before sending', async () => {
    const wrapper = await mountCard(deviceCompassQuest)
    await wrapper.get('[data-testid=test-quest-radius]').setValue('40')
    await wrapper.get('[data-testid=test-quest-form]').trigger('submit')
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Kies een plek.')
    expect(wrapper.text()).toContain('Kies een straal van 5 tot 30 m.')
    wrapper.unmount()
  })

  it.each([
    [testQuestPlaceGone, 'Deze plek bestaat niet meer.'],
    [testQuestNoDevice, 'Er is geen communicator gekoppeld.'],
  ])('shows a $status on the test quest above the form in Dutch', async (fixture, text) => {
    api.post.mockRejectedValue(httpError(fixture.status, fixture.detail))
    const wrapper = await mountCard(deviceCompassQuest)
    await choose(wrapper, 1, TARGET_PLACE.id)
    await wrapper.get('[data-testid=test-quest-form]').trigger('submit')
    await settle()
    expect(wrapper.get('[data-testid=test-quest-error]').text()).toBe(text)
    expect(wrapper.emitted('updated')).toBeUndefined()
    wrapper.unmount()
  })

  it('puts a 422 on the radius at the field', async () => {
    api.post.mockRejectedValue(
      httpError(422, [{ loc: ['body', 'radius_m'], type: 'less_than_equal', msg: 'too big', ctx: { le: 30 } }]),
    )
    const wrapper = await mountCard(deviceCompassQuest)
    await choose(wrapper, 1, TARGET_PLACE.id)
    await wrapper.get('[data-testid=test-quest-form]').trigger('submit')
    await settle()
    expect(wrapper.text()).toContain('Vul maximaal 30 in.')
    expect(wrapper.find('[data-testid=test-quest-error]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('stops the test quest, then fetches the target again', async () => {
    api.delete.mockResolvedValue({})
    refreshed = deviceCompassOff
    const wrapper = await mountCard(deviceCompassQuest)
    await wrapper.get('[data-testid=test-quest-stop]').trigger('click')
    await settle()
    expect(api.delete).toHaveBeenCalledWith('/player/test-quest')
    expect(toast.success).toHaveBeenCalledWith('Testopdracht gestopt.')
    expect(wrapper.emitted('updated')).toEqual([[deviceCompassOff.compass]])
    wrapper.unmount()
  })

  it('shows an error when stopping fails', async () => {
    api.delete.mockRejectedValue(httpError(403))
    const wrapper = await mountCard(deviceCompassQuest)
    await wrapper.get('[data-testid=test-quest-stop]').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=test-quest-error]').text()).toBe(
      'De testopdracht kon niet worden gestopt. Je hebt hier geen rechten voor.',
    )
    expect(wrapper.emitted('updated')).toBeUndefined()
    wrapper.unmount()
  })

  it('without a linked player disables the test quest and explains why', async () => {
    const wrapper = await mountCard(deviceCompassUnlinked)
    expect(wrapper.get('[data-testid=test-quest-unlinked]').text()).toBe(
      'Koppel eerst een speler aan deze communicator; dan kun je een testopdracht geven.',
    )
    expect(wrapper.get('[data-testid=test-quest-give]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=test-quest-stop]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=test-quest-radius]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=test-quest-place]').attributes('disabled')).toBeDefined()
    // Calibrating and the stand do not need a player.
    expect(wrapper.get('[data-testid=compass-calibrate]').attributes('disabled')).toBeUndefined()
    wrapper.unmount()
  })

  it('says so when there are no places, or they cannot be loaded', async () => {
    api.get.mockResolvedValueOnce({ data: { ...playAreaWithPlaces, places: [] } })
    const empty = await mountCard(deviceCompassQuest)
    expect(empty.get('[data-testid=test-quest-no-places]').text()).toBe(
      'Er zijn nog geen plekken. Voeg ze toe onder Speelveld.',
    )
    empty.unmount()

    api.get.mockRejectedValueOnce(httpError(500))
    const failed = await mountCard(deviceCompassQuest)
    expect(failed.get('[data-testid=test-quest-places-error]').text()).toBe(
      'De plekken konden niet worden geladen. Er ging iets mis op de server. Probeer het later opnieuw.',
    )
    failed.unmount()
  })

  it('emits calibrate_compass with 20 seconds', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    await wrapper.get('[data-testid=compass-calibrate]').trigger('click')
    expect(wrapper.emitted('command')).toEqual([['calibrate_compass', { seconds: 20 }]])
    expect(wrapper.text()).toContain('Draai de communicator 20 tellen in rondjes en achtjes.')
    wrapper.unmount()
  })

  it('aligns the ring: start, then Vastleggen or Annuleren', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(false)
    expect(wrapper.get('[data-testid=compass-align]').text()).toContain('Kalibreer eerst het kompas.')
    await wrapper.get('[data-testid=compass-align-start]').trigger('click')
    expect(wrapper.get('[data-testid=compass-align-instruction]').text()).toBe(
      'Houd de communicator rechtop en draai tot de brandende led naar het noorden wijst (kompas van je telefoon). ' +
        'Druk dan op Vastleggen.',
    )
    expect(wrapper.find('[data-testid=compass-align-start]').exists()).toBe(false)
    await wrapper.get('[data-testid=compass-align-confirm]').trigger('click')
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(false)
    await wrapper.get('[data-testid=compass-align-start]').trigger('click')
    expect(wrapper.get('[data-testid=compass-align-cancel]').text()).toBe('Annuleren')
    await wrapper.get('[data-testid=compass-align-cancel]').trigger('click')
    expect(wrapper.find('[data-testid=compass-align-start]').exists()).toBe(true)
    expect(wrapper.emitted('command')).toEqual([
      ['align_ring', { step: 'start' }],
      ['align_ring', { step: 'confirm' }],
      ['align_ring', { step: 'start' }],
      ['align_ring', { step: 'cancel' }],
    ])
    wrapper.unmount()
  })

  it('stops showing the alignment after 2 minutes, like the firmware', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    vi.useFakeTimers() // after mounting: settle() itself waits on a real timer
    try {
      await wrapper.get('[data-testid=compass-align-start]').trigger('click')
      vi.advanceTimersByTime(119_000)
      await wrapper.vm.$nextTick()
      expect(wrapper.find('[data-testid=compass-align-confirm]').exists()).toBe(true)
      vi.advanceTimersByTime(1_000)
      await wrapper.vm.$nextTick()
      expect(wrapper.find('[data-testid=compass-align-confirm]').exists()).toBe(false)
      expect(wrapper.emitted('command')).toEqual([['align_ring', { step: 'start' }]])
    } finally {
      vi.useRealTimers()
      wrapper.unmount()
    }
  })

  it('does not calibrate while the screen sends a command', async () => {
    const wrapper = await mountCard(deviceCompassNorth, null, true)
    expect(wrapper.get('[data-testid=compass-calibrate]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=compass-align-start]').attributes('disabled')).toBeDefined()
    wrapper.unmount()
  })

  it('shows the latest heading and distance with the time', async () => {
    const wrapper = await mountCard(deviceCompassQuest, { heading_deg: 87.5, target_distance_m: 1250, at: READ_AT })
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('88°')
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('1.250 m')
    expect(wrapper.get('[data-testid=compass-reading-at]').text()).toBe(
      `Gemeten om ${new Date(READ_AT).toLocaleTimeString('nl-NL')}`,
    )
    await wrapper.setProps({ reading: { heading_deg: 3, target_distance_m: null, at: READ_AT } })
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('3°')
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('–')
    wrapper.unmount()
  })

  it('without a reading says none came in yet', async () => {
    const wrapper = await mountCard(deviceCompassQuest)
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('–')
    expect(wrapper.get('[data-testid=compass-reading-at]').text()).toBe('Nog geen koers ontvangen.')
    wrapper.unmount()
  })

  it('shows the state of the part compass live', async () => {
    const withPart = (detail: string, state = 'ok'): Device => ({
      ...deviceCompassNorth,
      components: { compass: { state, detail } },
    })
    const wrapper = await mountCard(withPart('gekalibreerd, niet uitgelijnd'))
    expect(wrapper.get('[data-testid=compass-status]').text()).toBe('Kompas: gekalibreerd, niet uitgelijnd')
    await wrapper.setProps({ device: withPart('gekalibreerd en uitgelijnd') })
    expect(wrapper.get('[data-testid=compass-status]').text()).toBe('Kompas: gekalibreerd en uitgelijnd')
    await wrapper.setProps({ device: withPart('geen antwoord op 0x1C', 'missing') })
    expect(wrapper.get('[data-testid=compass-status]').text()).toBe('Kompas: niet gevonden (geen antwoord op 0x1C)')
    expect(wrapper.get('[data-testid=compass-status]').classes()).toContain('text-warning')
    await wrapper.setProps({ device: { ...deviceCompassNorth, components: null } })
    expect(wrapper.find('[data-testid=compass-status]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('reports the outcome of calibrating from the log of the compass', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    expect(wrapper.find('[data-testid=compass-outcome]').exists()).toBe(false)
    const log = (msg: string, level: 'info' | 'warn' = 'info') => ({ at: READ_AT, level, msg })

    await wrapper.setProps({ compassLog: log('Kalibratie gestart: 20 s rondjes en achtjes draaien') })
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Kalibratie loopt')

    await wrapper.setProps({
      compassLog: log(
        'Kalibratie verworpen: te weinig gedraaid (spreiding x 12, y 40, z 35 uT, 400 metingen); de vorige kalibratie blijft',
        'warn',
      ),
    })
    const outcome = wrapper.get('[data-testid=compass-outcome]')
    expect(outcome.text()).toContain('Kalibratie verworpen: te weinig gedraaid. De vorige stand blijft.')
    expect(outcome.classes()).toContain('text-warning')
    expect(toast.error).toHaveBeenCalledWith(expect.stringContaining('Kalibratie verworpen: te weinig gedraaid'))

    await wrapper.setProps({
      compassLog: log('Kompas gekalibreerd: offset 1.0/2.0/3.0 uT, schaal 1.00/1.01/0.99 (800 metingen)'),
    })
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Kalibratie gelukt')
    expect(toast.success).toHaveBeenCalledWith('Kalibratie gelukt: het kompas is gekalibreerd.')

    // Other lines of the compass leave the outcome alone
    await wrapper.setProps({ compassLog: log('Kompas: north') })
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Kalibratie gelukt')
    wrapper.unmount()
  })

  it('follows the end of aligning from the log of the compass', async () => {
    const wrapper = await mountCard(deviceCompassNorth)
    await wrapper.get('[data-testid=compass-align-start]').trigger('click')
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(true)

    // Confirm without fresh readings: the firmware keeps aligning, the card too
    await wrapper.setProps({
      compassLog: { at: READ_AT, level: 'warn', msg: 'Uitlijnen niet vastgelegd: geen verse kompasmetingen' },
    })
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain(
      'Uitlijnen niet vastgelegd: geen verse kompasmetingen. Druk opnieuw op Vastleggen.',
    )
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(true)

    await wrapper.setProps({ compassLog: { at: READ_AT, level: 'info', msg: 'Ring uitgelijnd: as 1.00/0.00/0.00' } })
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Ring uitgelijnd')
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(false)

    // The time-out of the firmware ends aligning too
    await wrapper.get('[data-testid=compass-align-start]').trigger('click')
    await wrapper.setProps({
      compassLog: { at: READ_AT, level: 'warn', msg: 'Uitlijnen geannuleerd: na 120 s niet vastgelegd' },
    })
    expect(wrapper.find('[data-testid=compass-align-instruction]').exists()).toBe(false)
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Uitlijnen geannuleerd')
    wrapper.unmount()
  })
})
