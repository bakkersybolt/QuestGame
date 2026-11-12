import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import CommunicatorFigure from '@/components/player/CommunicatorFigure.vue'
import ConsoleLamps from '@/components/player/ConsoleLamps.vue'
import ConsoleMessages from '@/components/player/ConsoleMessages.vue'
import ConsoleWaiting from '@/components/player/ConsoleWaiting.vue'
import EnergyGauge from '@/components/player/EnergyGauge.vue'
import GuardianAvatar from '@/components/player/GuardianAvatar.vue'
import MeterDial from '@/components/player/MeterDial.vue'
import { clockTime } from '@/components/player/consoleDisplay'
import { consoleFirstQuest, consoleWaiting, metersAtStart } from '@/test/fixtures/console'
import type { Meter } from '@/types'

describe('CommunicatorFigure', () => {
  it('colors the head by mode and blinks only when unlinked', () => {
    const red = mount(CommunicatorFigure, { props: { mode: 'unlinked' } })
    const head = red.get('[data-testid=communicator-head]')
    expect(head.classes()).toContain('fill-primary')
    expect(head.classes()).toContain('blink')
    expect(red.get('svg').attributes('aria-label')).toContain('rood')

    const grey = mount(CommunicatorFigure, { props: { mode: 'low_energy' } })
    expect(grey.get('[data-testid=communicator-head]').classes()).toEqual(
      expect.arrayContaining(['fill-muted-foreground', 'stroke-accent']),
    )
    expect(grey.get('[data-testid=communicator-head]').classes()).not.toContain('blink')
  })
})

describe('GuardianAvatar', () => {
  it('is a dark porthole with only the element while offline', () => {
    const wrapper = mount(GuardianAvatar, { props: { guardian: { element: 'wind', status: 'offline', name: null } } })
    expect(wrapper.text()).toContain('Wind')
    expect(wrapper.text()).toContain('offline')
    expect(wrapper.get('[role=img]').attributes('aria-label')).toBe('Wachter van de wind, offline')
    expect(wrapper.find('svg').exists()).toBe(false)
  })

  it('is in the element color with its name once online and revealed', () => {
    const wrapper = mount(GuardianAvatar, { props: { guardian: { element: 'fire', status: 'online', name: 'Vonk' } } })
    expect(wrapper.text()).toContain('Vonk')
    expect(wrapper.text()).toContain('online')
    expect(wrapper.html()).toContain('var(--element-fire)')
  })
})

describe('MeterDial', () => {
  const meter = (key: 'temperature' | 'compass' | 'battery') =>
    metersAtStart.find((m) => m.key === key) as Meter & { key: typeof key }

  it('shows the battery percentage when it works', () => {
    const wrapper = mount(MeterDial, { props: { meter: meter('battery') } })
    expect(wrapper.text()).toContain('87%')
    expect(wrapper.find('[data-testid=meter-repair]').exists()).toBe(false)
    expect(wrapper.get('svg').attributes('aria-label')).toBe('Batterij, 87 procent')
  })

  it('gets a DEFECT tag when it needs a repair', () => {
    const wrapper = mount(MeterDial, { props: { meter: meter('temperature') } })
    expect(wrapper.get('[data-testid=meter-repair]').attributes('title')).toBe('Moet gerepareerd worden')
    expect(wrapper.text()).toContain('– – °C')
    expect(wrapper.get('svg').attributes('aria-label')).toBe('Temperatuur, werkt nog niet')
  })
})

describe('EnergyGauge', () => {
  it('lights ceil(energy / 10) of 10 blocks and shows a whole percentage', () => {
    const wrapper = mount(EnergyGauge, { props: { energy: 5 } })
    const blocks = wrapper.findAll('[data-testid=energy-block]')
    expect(blocks).toHaveLength(10)
    expect(blocks.filter((b) => b.attributes('data-lit') === 'true')).toHaveLength(1)
    expect(wrapper.get('[data-testid=energy-percent]').text()).toBe('5%')
    expect(wrapper.get('[role=meter]').attributes('aria-valuenow')).toBe('5')
  })

  it('is gold from the first contact on', () => {
    const wrapper = mount(EnergyGauge, { props: { energy: 42 } })
    const lit = wrapper.findAll('[data-testid=energy-block]').filter((b) => b.attributes('data-lit') === 'true')
    expect(lit).toHaveLength(5)
    expect(lit[0]!.classes()).toContain('panel-energy-on')
  })
})

describe('ConsoleLamps', () => {
  it('shows the six lamps of the start: connection weak, movement on, the rest to repair', () => {
    const wrapper = mount(ConsoleLamps, { props: { meters: metersAtStart } })
    expect(wrapper.findAll('li')).toHaveLength(6)
    expect(wrapper.get('[data-testid=lamp-connection]').attributes('data-state')).toBe('alert')
    expect(wrapper.get('[data-testid=lamp-movement]').attributes('data-state')).toBe('ok')
    expect(wrapper.get('[data-testid=lamp-camera]').attributes('data-state')).toBe('repair')
  })
})

describe('ConsoleMessages', () => {
  it('shows the messages with their sender', () => {
    const wrapper = mount(ConsoleMessages, {
      props: { messages: consoleFirstQuest.messages, guardians: consoleFirstQuest.guardians },
    })
    expect(wrapper.text()).toContain('Communicatie-energie laag! Laad op door buiten te rennen.')
    expect(wrapper.text()).toContain('Communicator')
    expect(wrapper.text()).not.toContain('half doorgekomen')
  })

  it('shows ▒ and "bericht half doorgekomen" for a message that did not come through', () => {
    const message = {
      ...consoleFirstQuest.messages[0]!,
      id: 9,
      guardian_element: 'wind' as const,
      text: 'Nieuwe wachter… ben jij daar?',
      clarity: 50,
    }
    const wrapper = mount(ConsoleMessages, { props: { messages: [message], guardians: consoleFirstQuest.guardians } })
    expect(wrapper.text()).toContain('▒')
    expect(wrapper.text()).toContain('Wachter van de wind · bericht half doorgekomen')
  })

  it('says there are no messages yet', () => {
    const wrapper = mount(ConsoleMessages, { props: { messages: [], guardians: [] } })
    expect(wrapper.get('[data-testid=console-no-messages]').text()).toBe('Nog geen berichten')
  })
})

describe('ConsoleWaiting', () => {
  it('shows the last contact', () => {
    const lastSeen = consoleWaiting.device.last_seen_at!
    const wrapper = mount(ConsoleWaiting, { props: { lastSeenAt: lastSeen } })
    expect(wrapper.text()).toContain('Wachten op de communicator…')
    expect(wrapper.get('[data-testid=console-last-contact]').text()).toBe(`Laatste contact: ${clockTime(lastSeen)}`)
  })
})
