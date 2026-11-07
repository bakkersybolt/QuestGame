import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { playerLoggedIn } from '@/test/fixtures/auth'
import { consoleFirstQuest, consoleNotLinked, consoleOnTheWay, consoleWaiting } from '@/test/fixtures/console'
import { httpError, mountView, setAuthState, settle } from '@/test/helpers'
import type { Console } from '@/types'
import ConsoleView from '@/views/player/ConsoleView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  notifyUnauthorized: vi.fn(),
}))
vi.mock('vue-sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }))
const api = mockedApi()

const DISMISS_KEY = 'questgame-quest-alert-1'

function answer(...consoles: Console[]): void {
  for (const c of consoles) api.get.mockResolvedValueOnce({ data: c })
  api.get.mockResolvedValue({ data: consoles.at(-1) })
}

async function mountConsole() {
  const result = await mountView(ConsoleView, '/', () => setAuthState(playerLoggedIn))
  await settle()
  return result
}

/** The alert is teleported to the body (reka-ui portal). */
function alert(): HTMLElement | null {
  return document.body.querySelector('[data-testid=quest-alert]')
}

describe('ConsoleView (#2)', () => {
  beforeEach(() => {
    installFakeWebSocket()
    window.localStorage.clear()
  })
  afterEach(() => {
    vi.resetAllMocks()
    document.body.innerHTML = ''
  })

  it('shows the console just linked: four offline guardians, 5% energy and the alert', async () => {
    answer(consoleFirstQuest)
    const { wrapper } = await mountConsole()
    const view = wrapper.get('[data-testid=console-view]')
    expect(view.attributes('data-state')).toBe('first_quest')
    expect(wrapper.text()).toContain('Wachtersnet')
    expect(wrapper.get('[data-testid=player-rank]').text()).toBe('Nieuwe wachter')
    expect(wrapper.get('[data-testid=console-connection]').text()).toBe('Geen netwerk')
    for (const element of ['fire', 'wind', 'ice', 'water']) {
      expect(wrapper.get(`[data-testid=guardian-${element}]`).attributes('data-status')).toBe('offline')
    }
    expect(wrapper.get('[data-testid=energy-percent]').text()).toBe('5%')
    expect(wrapper.get('[data-testid=energy-gauge]').attributes('data-lit')).toBe('1')
    expect(wrapper.findAll('[data-testid^=meter-]').filter((m) => m.attributes('data-state'))).toHaveLength(3)
    expect(wrapper.get('[data-testid=console-messages]').text()).toContain(
      'Communicatie-energie laag! Laad op door buiten te rennen.',
    )
    expect(alert()?.textContent).toContain('Energie laag!')
    expect(alert()?.textContent).toContain('Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee.')
    expect(alert()?.textContent).toContain('Ik ga rennen!')
    wrapper.unmount()
  })

  it('"Ik ga rennen!" closes the alert, remembers it per quest and marks the message read', async () => {
    answer(consoleFirstQuest)
    api.post.mockResolvedValue({})
    const { wrapper } = await mountConsole()
    document.body.querySelector<HTMLElement>('[data-testid=quest-go]')!.click()
    await settle()
    expect(api.post).toHaveBeenCalledWith('/messages/1/read')
    expect(window.localStorage.getItem(DISMISS_KEY)).toBe('closed')
    expect(alert()).toBeNull()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('on_the_way')
    expect(wrapper.get('[data-testid=console-on-the-way]').text()).toBe('Neem je communicator mee naar buiten')
    wrapper.unmount()
  })

  it('shows the on-the-way state when the alert was closed before; "Opdracht" opens it again', async () => {
    window.localStorage.setItem(DISMISS_KEY, 'closed')
    answer(consoleOnTheWay)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('on_the_way')
    expect(alert()).toBeNull()
    await wrapper.get('[data-testid=console-quest-button]').trigger('click')
    await settle()
    expect(alert()).not.toBeNull()
    document.body.querySelector<HTMLElement>('[data-testid=quest-go]')!.click()
    await settle()
    expect(alert()).toBeNull()
    // The message was already read: no second POST.
    expect(api.post).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('still works when localStorage is blocked', async () => {
    const getItem = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    answer(consoleFirstQuest)
    api.post.mockResolvedValue({})
    const { wrapper } = await mountConsole()
    document.body.querySelector<HTMLElement>('[data-testid=quest-go]')!.click()
    await settle()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('on_the_way')
    getItem.mockRestore()
    setItem.mockRestore()
    wrapper.unmount()
  })

  it('shows the backend text when marking the message fails with a 404', async () => {
    answer(consoleFirstQuest)
    api.post.mockRejectedValue(httpError(404, 'Message not found'))
    const { wrapper } = await mountConsole()
    document.body.querySelector<HTMLElement>('[data-testid=quest-go]')!.click()
    await settle()
    expect(toast.error).toHaveBeenCalledWith('Bericht niet gevonden')
    wrapper.unmount()
  })

  it('waits for the communicator when it is out of reach after "Ik ga rennen!"', async () => {
    window.localStorage.setItem(DISMISS_KEY, 'closed')
    answer(consoleWaiting)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('waiting')
    expect(wrapper.get('[data-testid=console-waiting]').text()).toContain('Wachten op de communicator…')
    expect(wrapper.get('[data-testid=console-connection]').text()).toBe('Geen netwerk')
    wrapper.unmount()
  })

  it('tells the admin that no communicator is linked yet (409)', async () => {
    api.get.mockRejectedValue(httpError(consoleNotLinked.status, consoleNotLinked.detail))
    const { wrapper } = await mountView(ConsoleView, '/')
    await settle()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('not_linked')
    expect(wrapper.get('[data-testid=console-not-linked]').text()).toContain('Nog geen communicator gekoppeld')
    expect(wrapper.text()).toContain('Naar Apparaten')
    wrapper.unmount()
  })

  it('shows an error with "Opnieuw" when loading fails', async () => {
    api.get.mockRejectedValueOnce(httpError(500))
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-error]').text()).toContain('Het controlescherm laden lukte niet.')
    api.get.mockResolvedValue({ data: consoleOnTheWay })
    await wrapper.get('[data-testid=console-error] button').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('first_quest')
    wrapper.unmount()
  })

  it('fetches the console again on a live signal and shows the socket status', async () => {
    answer(consoleFirstQuest, { ...consoleFirstQuest, player: { ...consoleFirstQuest.player, comm_energy: 42 } })
    const { wrapper } = await mountConsole()
    const view = wrapper.get('[data-testid=console-view]')
    expect(view.attributes('data-socket-status')).toBe('connecting')
    FakeWebSocket.last.open()
    await settle()
    expect(view.attributes('data-socket-status')).toBe('open')
    FakeWebSocket.last.onmessage?.({ data: JSON.stringify({ type: 'console' }) })
    await settle()
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(wrapper.get('[data-testid=energy-percent]').text()).toBe('42%')
    expect(wrapper.get('[data-testid=console-connection]').text()).toBe('Verbinding zwak')
    wrapper.unmount()
  })

  it('links to the map', async () => {
    answer(consoleOnTheWay)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-map-link]').attributes('href')).toBe('/kaart')
    wrapper.unmount()
  })
})
