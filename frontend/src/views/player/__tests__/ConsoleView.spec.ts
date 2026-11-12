import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { toast } from 'vue-sonner'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { playerLoggedIn } from '@/test/fixtures/auth'
import { FLASH_MS, FLASH_TOGGLES, VIDEO_MS } from '@/components/player/useFirstContact'
import {
  consoleFirstContact,
  consoleFirstQuest,
  consoleFullyCharged,
  consoleNotLinked,
  consoleOnTheWay,
  consolePartial,
  consoleReceiving,
  consoleSeriesStep2,
  consoleWaiting,
} from '@/test/fixtures/console'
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

  it('shows "Log komt binnen…" while the log of an outing comes in, without opening the alert', async () => {
    answer(consoleReceiving)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('receiving')
    const waiting = wrapper.get('[data-testid=console-waiting]')
    expect(waiting.attributes('data-receiving')).toBe('true')
    expect(waiting.text()).toContain('Log komt binnen…')
    expect(alert()).toBeNull()
    wrapper.unmount()
  })

  it('shows "Deels gehaald!" with the follow-up "Nog 1 keer rennen!" and 25%', async () => {
    answer(consolePartial)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('partial')
    expect(wrapper.get('[data-testid=energy-percent]').text()).toBe('25%')
    expect(alert()?.textContent).toContain('Deels gehaald!')
    expect(alert()?.textContent).toContain('laadde op tot 25%')
    expect(alert()?.textContent).toContain('Nog 1 keer rennen!')
    document.body.querySelector<HTMLElement>('[data-testid=quest-go]')!.click()
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    expect(window.localStorage.getItem('questgame-quest-alert-2')).toBe('closed')
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('on_the_way')
    wrapper.unmount()
  })

  describe('first contact', () => {
    afterEach(() => {
      vi.useRealTimers()
      vi.unstubAllGlobals()
    })

    it('flashes the buddy, crackles the video, then shows the half message and "Verder opladen"', async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true, toFake: ['setTimeout', 'clearTimeout'] })
      answer(consoleFirstContact)
      api.post.mockResolvedValue({})
      const { wrapper } = await mountConsole()
      const view = wrapper.get('[data-testid=console-view]')
      expect(view.attributes('data-state')).toBe('first_contact')
      expect(alert()).toBeNull()
      expect(wrapper.find('[data-testid=message-2]').exists()).toBe(false)
      expect(wrapper.get('[data-testid=console-incoming]').text()).toBe('Er komt iets binnen…')

      // The flash is driven by the timers from the moment the console loaded; look at a few points of it.
      const seen = new Set<string | undefined>()
      for (let t = 0; t < FLASH_TOGGLES; t++) {
        seen.add(wrapper.get('[data-testid=guardian-wind]').attributes('data-status'))
        vi.advanceTimersByTime(FLASH_MS)
        await nextTick()
      }
      expect(seen).toEqual(new Set(['online', 'offline']))
      vi.advanceTimersByTime(FLASH_MS * 2)
      await nextTick()
      expect(wrapper.get('[data-testid=console-video]').attributes('data-mode')).toBe('call')
      expect(wrapper.get('[data-testid=console-video-call]').text()).toBe('Beeldoproep van Wian… verbinding verbroken')
      expect(wrapper.get('[data-testid=guardian-wind]').attributes('data-status')).toBe('offline')

      vi.advanceTimersByTime(VIDEO_MS)
      await nextTick()
      expect(wrapper.get('[data-testid=console-video]').attributes('data-mode')).toBe('broken')
      expect(wrapper.get('[data-testid=message-2]').text()).toContain('Wian · bericht half doorgekomen')
      expect(wrapper.get('[data-testid=message-2]').text()).toContain('▒')
      const call = wrapper.get('[data-testid=message-3]')
      expect(call.find('[data-kind=video]').text()).toBe('Beeldoproep van Wian… verbinding verbroken')
      expect(call.text()).toContain('Wian · beeldoproep')
      expect(wrapper.get('[data-testid=guardian-wind]').text()).toContain('Wian')

      await wrapper.get('[data-testid=console-continue]').trigger('click')
      await settle()
      expect(api.post).toHaveBeenCalledWith('/messages/3/read')
      expect(api.post).toHaveBeenCalledWith('/messages/2/read')
      expect(view.attributes('data-state')).toBe('charging')
      expect(wrapper.get('[data-testid=console-video]').attributes('data-mode')).toBe('idle')
      expect(alert()?.textContent).toContain('Verder opladen')
      expect(alert()?.textContent).toContain('Opdracht 1 van 3')
      expect(alert()?.textContent).toContain('Blijf 10 minuten buiten.')
      expect(alert()?.textContent).toContain('Ik ga naar buiten!')
      wrapper.unmount()
    })

    it('skips the animation with prefers-reduced-motion', async () => {
      vi.stubGlobal(
        'matchMedia',
        vi.fn((query: string) => ({
          matches: query.includes('reduce'),
          media: query,
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
          addListener: vi.fn(),
          removeListener: vi.fn(),
          onchange: null,
          dispatchEvent: vi.fn(),
        })),
      )
      answer(consoleFirstContact)
      const { wrapper } = await mountConsole()
      expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('first_contact')
      expect(wrapper.get('[data-testid=console-video]').attributes('data-mode')).toBe('broken')
      expect(wrapper.find('[data-testid=message-2]').exists()).toBe(true)
      expect(wrapper.get('[data-testid=console-continue]').text()).toBe('Verder opladen')
      wrapper.unmount()
    })
  })

  it('shows "Verder opladen" as the action button for a closed quest of the series', async () => {
    window.localStorage.setItem('questgame-quest-alert-4', 'closed')
    answer(consoleSeriesStep2)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('charging')
    expect(wrapper.get('[data-testid=console-connection]').text()).toBe('Verbonden')
    expect(alert()).toBeNull()
    const button = wrapper.get('[data-testid=console-quest-button]')
    expect(button.text()).toBe('Verder opladen')
    await button.trigger('click')
    await settle()
    expect(alert()?.textContent).toContain('Opdracht 2 van 3')
    expect(alert()?.textContent).toContain('Sta 30 tellen helemaal stil.')
    wrapper.unmount()
  })

  it('shows "Volledig opgeladen" at 100% with the clear message of Wian', async () => {
    answer(consoleFullyCharged)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-view]').attributes('data-state')).toBe('fully_charged')
    expect(wrapper.get('[data-testid=energy-percent]').text()).toBe('100%')
    expect(wrapper.get('[data-testid=console-fully-charged]').text()).toContain('Volledig opgeladen')
    expect(wrapper.get('[data-testid=console-fully-charged]').text()).toContain('Wian hoort je nu goed.')
    expect(wrapper.get('[data-testid=message-4]').text()).toContain('Nu hoor ik je goed! Ik ben Wian.')
    expect(alert()).toBeNull()
    wrapper.unmount()
  })

  it('links to the map', async () => {
    answer(consoleOnTheWay)
    const { wrapper } = await mountConsole()
    expect(wrapper.get('[data-testid=console-map-link]').attributes('href')).toBe('/kaart')
    wrapper.unmount()
  })
})
