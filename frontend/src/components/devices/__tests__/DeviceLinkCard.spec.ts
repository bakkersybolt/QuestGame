import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import DeviceLinkCard from '@/components/devices/DeviceLinkCard.vue'
import { mockedApi } from '@/test/api'
import { deviceLinked, deviceWithoutCode, playerOnboarded } from '@/test/fixtures/console'
import { httpError, settle } from '@/test/helpers'
import type { Device } from '@/types'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
const api = mockedApi()

async function mountCard(device: Device) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const wrapper = mount(DeviceLinkCard, {
    props: { device },
    global: { plugins: [pinia] },
    attachTo: document.body,
  })
  await settle()
  return wrapper
}

function confirmButton(testid: string): HTMLElement {
  return document.body.querySelector<HTMLElement>(`[data-testid=${testid}]`)!
}

describe('DeviceLinkCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    api.get.mockResolvedValue({ data: playerOnboarded })
  })

  it('shows the code, the linked player, the grey head and the player link', async () => {
    const wrapper = await mountCard(deviceLinked)
    expect(wrapper.get('[data-testid=link-code]').text()).toBe('3751')
    expect(api.get).toHaveBeenCalledWith('/player')
    expect(wrapper.get('[data-testid=link-player]').text()).toBe('Sam')
    expect(wrapper.get('[data-testid=link-mode]').text()).toBe('Grijs: energie laag')
    expect(wrapper.get('[data-testid=link-url]').text()).toBe(`${window.location.origin}/c/comm-1`)
    expect(wrapper.get('[data-testid=link-url-open]').attributes('href')).toBe('/c/comm-1')
    expect(wrapper.find('[data-testid=link-unlink]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('without a code asks to choose one, red head, not linked, no unlink', async () => {
    const wrapper = await mountCard(deviceWithoutCode)
    expect(wrapper.get('[data-testid=link-no-code]').text()).toBe('Kies een code; zet hem onder de schroefdop')
    expect(wrapper.get('[data-testid=link-player]').text()).toBe('Nog niemand')
    expect(wrapper.get('[data-testid=link-mode]').text()).toBe('Rood: niet verbonden')
    expect(wrapper.find('[data-testid=link-unlink]').exists()).toBe(false)
    expect(wrapper.find('[data-testid=link-code-clear]').exists()).toBe(false)
    expect(api.get).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('shows the connected head', async () => {
    const wrapper = await mountCard({ ...deviceLinked, mode: 'connected' })
    expect(wrapper.get('[data-testid=link-mode]').text()).toBe('Wit: verbonden')
    wrapper.unmount()
  })

  it('saves a new code and emits the new link', async () => {
    api.put.mockResolvedValue({ data: { ...deviceWithoutCode, login_code: '4821' } })
    const wrapper = await mountCard(deviceWithoutCode)
    await wrapper.get('[data-testid=link-code-input]').setValue('4821')
    await wrapper.get('[data-testid=link-code-form]').trigger('submit')
    await settle()
    expect(api.put).toHaveBeenCalledWith('/devices/comm-1/login-code', { login_code: '4821' })
    expect(wrapper.emitted('updated')).toEqual([[{ login_code: '4821', player_id: null, mode: 'unlinked' }]])
    expect(toast.success).toHaveBeenCalledWith('Code opgeslagen.')
    wrapper.unmount()
  })

  it.each(['12', '12345', 'abcd'])('refuses %s with "Precies 4 cijfers"', async (code) => {
    const wrapper = await mountCard(deviceWithoutCode)
    await wrapper.get('[data-testid=link-code-input]').setValue(code)
    await wrapper.get('[data-testid=link-code-form]').trigger('submit')
    await settle()
    expect(api.put).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Precies 4 cijfers')
    wrapper.unmount()
  })

  it.each([
    [409, 'Deze code is al in gebruik', 'Deze code is al in gebruik'],
    [422, 'login_code must be 4 digits', 'Precies 4 cijfers'],
    [404, "Apparaat 'comm-1' bestaat niet", 'Dit apparaat bestaat niet (meer). Vernieuw de pagina.'],
    [403, 'Dit mag alleen de beheerder', 'Dit mag alleen de beheerder'],
  ])('shows a %i on the code above the form in Dutch', async (status, detail, text) => {
    api.put.mockRejectedValue(httpError(status, detail))
    const wrapper = await mountCard(deviceLinked)
    await wrapper.get('[data-testid=link-code-input]').setValue('1234')
    await wrapper.get('[data-testid=link-code-form]').trigger('submit')
    await settle()
    expect(wrapper.get('[data-testid=link-code-error]').text()).toBe(text)
    expect(wrapper.emitted('updated')).toBeUndefined()
    wrapper.unmount()
  })

  it('clears the code with null', async () => {
    api.put.mockResolvedValue({ data: { ...deviceLinked, login_code: null } })
    const wrapper = await mountCard(deviceLinked)
    await wrapper.get('[data-testid=link-code-clear]').trigger('click')
    await settle()
    expect(api.put).toHaveBeenCalledWith('/devices/comm-1/login-code', { login_code: null })
    expect(wrapper.emitted('updated')).toEqual([[{ login_code: null, player_id: 1, mode: 'low_energy' }]])
    wrapper.unmount()
  })

  it('does not unlink when the confirmation is cancelled', async () => {
    const wrapper = await mountCard(deviceLinked)
    await wrapper.get('[data-testid=link-unlink]').trigger('click')
    await settle()
    expect(document.body.querySelector('[data-testid=unlink-dialog]')).not.toBeNull()
    confirmButton('unlink-cancel').click()
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('unlinks after confirming: no player, red head, code kept', async () => {
    api.post.mockResolvedValue({})
    const wrapper = await mountCard(deviceLinked)
    await wrapper.get('[data-testid=link-unlink]').trigger('click')
    await settle()
    confirmButton('unlink-confirm').click()
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/comm-1/unlink')
    expect(wrapper.emitted('updated')).toEqual([[{ login_code: '3751', player_id: null, mode: 'unlinked' }]])
    wrapper.unmount()
  })

  it.each([
    [404, 'Dit apparaat bestaat niet (meer). Vernieuw de pagina.'],
    [403, 'Dit mag alleen de beheerder'],
  ])('shows a %i on unlink as a toast in Dutch', async (status, text) => {
    api.post.mockRejectedValue(httpError(status, 'detail'))
    const wrapper = await mountCard(deviceLinked)
    await wrapper.get('[data-testid=link-unlink]').trigger('click')
    await settle()
    confirmButton('unlink-confirm').click()
    await settle()
    expect(toast.error).toHaveBeenCalledWith(text)
    expect(wrapper.emitted('updated')).toBeUndefined()
    wrapper.unmount()
  })

  it('falls back to "Speler <id>" when the player cannot be loaded', async () => {
    api.get.mockRejectedValue(httpError(500))
    const wrapper = await mountCard(deviceLinked)
    expect(wrapper.get('[data-testid=link-player]').text()).toBe('Speler 1')
    wrapper.unmount()
  })
})
