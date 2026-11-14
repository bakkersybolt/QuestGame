import { mount, type VueWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import GameSettingsPanel from '@/components/metrics/settings/GameSettingsPanel.vue'
import { mockedApi } from '@/test/api'
import { previewOneChanges, settingsVersion2, settingsVersions } from '@/test/fixtures/metrics'
import { httpError, settle } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const toastSuccess = vi.fn()
const toastError = vi.fn()
vi.mock('vue-sonner', () => ({
  toast: { success: (m: string) => toastSuccess(m), error: (m: string) => toastError(m) },
}))

const api = mockedApi()

async function mountPanel(): Promise<VueWrapper> {
  api.get.mockImplementation(async (url: string) => ({
    data: url === '/settings/game' ? settingsVersion2 : settingsVersions,
  }))
  const wrapper = mount(GameSettingsPanel, { attachTo: document.body })
  await settle()
  return wrapper
}

function input(wrapper: VueWrapper, key: string) {
  return wrapper.get(`[data-testid=setting-${key}]`)
}

describe('GameSettingsPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('shows every group with value, default and range', async () => {
    const wrapper = await mountPanel()
    expect(wrapper.find('[data-testid=settings-group-outdoor_score]').exists()).toBe(true)
    expect(wrapper.find('[data-testid=settings-group-energy]').exists()).toBe(true)
    expect((input(wrapper, 'wifi_weak_dbm').element as HTMLInputElement).value).toBe('-75')
    expect(wrapper.text()).toContain('Standaard -80 dBm')
    expect(wrapper.get('[data-testid=active-version]').text()).toContain('versie 2')
    wrapper.unmount()
  })

  it('refuses a value out of range at the field', async () => {
    const wrapper = await mountPanel()
    await input(wrapper, 'wifi_weak_dbm').setValue('5')
    await wrapper.get('[data-testid=preview-button]').trigger('click')
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    expect(wrapper.text()).toMatch(/Kies een waarde van -?\d+ tot -?\d+ dBm\./)
    wrapper.unmount()
  })

  it('previews, shows old against new and emits the preview; a change clears it', async () => {
    const wrapper = await mountPanel()
    api.post.mockResolvedValue({ data: previewOneChanges })
    await input(wrapper, 'wifi_weak_dbm').setValue('-70')
    await wrapper.get('[data-testid=preview-button]').trigger('click')
    await settle()
    const [url, body] = api.post.mock.calls[0]!
    expect(url).toBe('/settings/game/preview')
    expect((body as { values: Record<string, number> }).values.wifi_weak_dbm).toBe(-70)
    const rows = wrapper.findAll('[data-testid=preview-row]')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.attributes('data-changed')).toBe('true')
    expect(rows[0]!.text()).toContain('Gehaald → Niet gehaald')
    expect(wrapper.get('[data-testid=preview-skipped]').text()).toContain('1 rondje')
    expect(wrapper.emitted('preview')?.at(-1)).toEqual([previewOneChanges])

    await input(wrapper, 'wifi_weak_dbm').setValue('-72')
    await settle()
    expect(wrapper.emitted('preview')?.at(-1)).toEqual([null])
    expect(wrapper.find('[data-testid=preview-table]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('puts a 422 on a value at the field with the range text', async () => {
    const wrapper = await mountPanel()
    api.post.mockRejectedValue(
      httpError(422, [{ loc: ['body', 'values', 'sats_full'], type: 'less_than_equal', ctx: { le: 20 } }]),
    )
    await wrapper.get('[data-testid=preview-button]').trigger('click')
    await settle()
    expect(wrapper.text()).toContain('Kies een waarde van 1 tot 20 satellieten.')
    wrapper.unmount()
  })

  it('saves with note and "Ook alle bestaande rondjes"', async () => {
    const wrapper = await mountPanel()
    api.put.mockResolvedValue({ data: { version: 3, recalculated: 4, skipped_receiving: 1 } })
    await wrapper.get('[data-testid=settings-note]').setValue('wifi-grens naar −70')
    await wrapper.get('[data-testid=recalculate-all]').setValue(true)
    await wrapper.get('form').trigger('submit')
    await settle()
    const [url, body] = api.put.mock.calls[0]!
    expect(url).toBe('/settings/game')
    expect(body).toMatchObject({ note: 'wifi-grens naar −70', recalculate: 'all' })
    expect(toastSuccess).toHaveBeenCalledWith('Versie 3 opgeslagen. 4 rondje(s) opnieuw berekend, 1 overgeslagen.')
    expect(wrapper.emitted('preview')?.at(-1)).toEqual([null])
    wrapper.unmount()
  })

  it('shows a 422 on the note at the note field', async () => {
    const wrapper = await mountPanel()
    api.put.mockRejectedValue(
      httpError(422, [{ loc: ['body', 'note'], type: 'string_too_long', ctx: { max_length: 200 } }]),
    )
    await wrapper.get('form').trigger('submit')
    await settle()
    expect(wrapper.text()).toContain('Gebruik maximaal 200 tekens.')
    wrapper.unmount()
  })

  it('lists versions and restores one; 404 gives the version text', async () => {
    const wrapper = await mountPanel()
    expect(wrapper.findAll('[data-testid=settings-version]')).toHaveLength(2)
    expect(wrapper.find('[data-testid=restore-2]').exists()).toBe(false)
    expect(wrapper.text()).toContain('-70 dBm → -75 dBm')
    api.post.mockResolvedValueOnce({ data: { version: 3, recalculated: 0, skipped_receiving: 0 } })
    await wrapper.get('[data-testid=restore-1]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/settings/game/versions/1/restore')
    expect(toastSuccess).toHaveBeenCalledWith('Versie 1 teruggezet als versie 3.')

    api.post.mockRejectedValueOnce(httpError(404))
    await wrapper.get('[data-testid=restore-1]').trigger('click')
    await settle()
    expect(toastError).toHaveBeenCalledWith('Deze versie bestaat niet.')
    wrapper.unmount()
  })
})
