import { beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import { mockedApi } from '@/test/api'
import { playerNew, playerOnboarded } from '@/test/fixtures/console'
import { httpError, mountView, settle } from '@/test/helpers'
import SettingsView from '@/views/SettingsView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
const api = mockedApi()

async function mountSettings() {
  const { wrapper } = await mountView(SettingsView, '/instellingen')
  await settle()
  return wrapper
}

function input(testid: string): HTMLInputElement {
  return document.body.querySelector<HTMLInputElement>(`[data-testid=${testid}]`)!
}

describe('SettingsView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    api.get.mockResolvedValue({ data: playerOnboarded })
  })

  it('shows name and age, and energy, buddy and onboarding date read only', async () => {
    const wrapper = await mountSettings()
    expect(api.get).toHaveBeenCalledWith('/player')
    expect(input('player-name').value).toBe('Sam')
    expect(input('player-age').value).toBe('9')
    expect(wrapper.get('[data-testid=player-energy]').text()).toBe('5%')
    expect(wrapper.get('[data-testid=player-buddy]').text()).toBe('Wind')
    expect(wrapper.get('[data-testid=player-onboarded-at]').text()).toContain('november 2026')
    wrapper.unmount()
  })

  it('shows a new player without buddy and onboarding', async () => {
    api.get.mockResolvedValue({ data: playerNew })
    const wrapper = await mountSettings()
    expect(input('player-age').value).toBe('')
    expect(wrapper.get('[data-testid=player-buddy]').text()).toBe('Nog geen')
    expect(wrapper.get('[data-testid=player-onboarded-at]').text()).toBe('Nog niet')
    wrapper.unmount()
  })

  it('saves name and age; an empty age becomes null', async () => {
    api.put.mockResolvedValue({ data: { ...playerOnboarded, name: 'Noor', age: null } })
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=player-name]').setValue('Noor')
    await wrapper.get('[data-testid=player-age]').setValue('')
    await wrapper.get('[data-testid=player-form]').trigger('submit')
    await settle()
    expect(api.put).toHaveBeenCalledWith('/player', { name: 'Noor', age: null })
    expect(toast.success).toHaveBeenCalledWith('Instellingen opgeslagen.')
    wrapper.unmount()
  })

  it('refuses an empty name and an age outside 6–14, and focuses the name', async () => {
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=player-name]').setValue('')
    await wrapper.get('[data-testid=player-age]').setValue('15')
    await wrapper.get('[data-testid=player-form]').trigger('submit')
    await settle()
    expect(api.put).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Vul een naam in.')
    expect(wrapper.text()).toContain('Kies een leeftijd van 6 tot 14, of laat het leeg.')
    expect(document.activeElement).toBe(input('player-name'))
    wrapper.unmount()
  })

  it('puts a Pydantic 422 at the field', async () => {
    api.put.mockRejectedValue(
      httpError(422, [{ loc: ['body', 'age'], type: 'less_than_equal', msg: 'x', ctx: { le: 14 } }]),
    )
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=player-form]').trigger('submit')
    await settle()
    expect(wrapper.text()).toContain('Vul maximaal 14 in.')
    expect(wrapper.find('[data-testid=player-form-error]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows a failed save above the button, with the admin text for a 403', async () => {
    api.put.mockRejectedValue(httpError(403, 'Dit mag alleen de beheerder'))
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=player-form]').trigger('submit')
    await settle()
    expect(wrapper.get('[data-testid=player-form-error]').text()).toBe('Dit mag alleen de beheerder')
    wrapper.unmount()
  })

  it('shows a load error', async () => {
    api.get.mockRejectedValue(httpError(500))
    const wrapper = await mountSettings()
    expect(wrapper.get('[data-testid=settings-load-error]').text()).toContain(
      'De instellingen konden niet worden geladen.',
    )
    wrapper.unmount()
  })

  it('does not reset when the confirmation is cancelled', async () => {
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=reset-onboarding]').trigger('click')
    await settle()
    expect(document.body.querySelector('[data-testid=reset-onboarding-dialog]')).not.toBeNull()
    document.body.querySelector<HTMLElement>('[data-testid=reset-onboarding-cancel]')!.click()
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('resets the onboarding after confirming and shows the new state', async () => {
    api.post.mockResolvedValue({})
    const wrapper = await mountSettings()
    api.get.mockResolvedValue({ data: { ...playerOnboarded, buddy_element: null, onboarded_at: null } })
    await wrapper.get('[data-testid=reset-onboarding]').trigger('click')
    await settle()
    document.body.querySelector<HTMLElement>('[data-testid=reset-onboarding-confirm]')!.click()
    await settle()
    expect(api.post).toHaveBeenCalledWith('/player/reset-onboarding')
    expect(wrapper.get('[data-testid=player-onboarded-at]').text()).toBe('Nog niet')
    expect(toast.success).toHaveBeenCalled()
    wrapper.unmount()
  })

  it('shows a failed reset as a toast with the admin text for a 403', async () => {
    api.post.mockRejectedValue(httpError(403, 'Dit mag alleen de beheerder'))
    const wrapper = await mountSettings()
    await wrapper.get('[data-testid=reset-onboarding]').trigger('click')
    await settle()
    document.body.querySelector<HTMLElement>('[data-testid=reset-onboarding-confirm]')!.click()
    await settle()
    expect(toast.error).toHaveBeenCalledWith('Dit mag alleen de beheerder')
    wrapper.unmount()
  })
})
