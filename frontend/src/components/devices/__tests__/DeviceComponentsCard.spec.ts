import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DeviceComponentsCard from '@/components/devices/DeviceComponentsCard.vue'
import { AT, makeComponents } from '@/test/fixtures/device'
import type { Components, Measurement } from '@/types/device'

function render(components: Components | null, data: Record<string, Measurement> = {}, online = true) {
  return mount(DeviceComponentsCard, {
    props: { components, componentsAt: AT, data, online, busy: false },
  })
}

describe('DeviceComponentsCard', () => {
  it('asks for newer firmware when the controller reports no parts', () => {
    const wrapper = render(null)
    expect(wrapper.find('[data-testid=components-empty]').text()).toContain('firmware 0.3.0')
    expect(wrapper.find('[data-testid=component-imu]').exists()).toBe(false)
  })

  it('shows every part with its state in Dutch and the cause', () => {
    const wrapper = render(makeComponents())
    expect(wrapper.findAll('[data-testid^=component-state-]')).toHaveLength(12)
    expect(wrapper.get('[data-testid=component-state-imu]').text()).toBe('Werkt')
    expect(wrapper.get('[data-testid=component-state-camera]').text()).toBe('Niet gevonden')
    expect(wrapper.get('[data-testid=component-camera]').text()).toContain('geen antwoord op 0x30')
    expect(wrapper.get('[data-testid=component-state-speaker]').text()).toBe('Nog testen')
    expect(wrapper.get('[data-testid=components-summary]').text()).toContain('7 van 12 werken')
  })

  it('shows a part turned off in the firmware as Uitgezet and leaves it out of the count', () => {
    const wrapper = render(makeComponents({ keypad: { state: 'disabled', detail: 'uitgezet (KEYPAD_ENABLED=0)' } }), {
      keypad_key: 1,
    })
    expect(wrapper.get('[data-testid=component-state-keypad]').text()).toBe('Uitgezet')
    expect(wrapper.find('[data-testid=component-values-keypad]').exists()).toBe(false)
    expect(wrapper.get('[data-testid=components-summary]').text()).toContain('7 van 11 werken')
  })

  it('treats a state or part it does not know as unknown', () => {
    const wrapper = render(makeComponents({ imu: { state: 'warming_up' }, lidar: { state: 'ok' } }))
    expect(wrapper.get('[data-testid=component-state-imu]').text()).toBe('Onbekend')
    expect(wrapper.find('[data-testid=component-lidar]').exists()).toBe(false)
  })

  it('shows the measurements of a part, also 0/1 from the live stream', () => {
    const wrapper = render(makeComponents(), {
      temp_c: 21.46,
      humidity: 52.3,
      keypad_key: 3,
      keypad_mv: 1048,
      button_pressed: 1,
    })
    expect(wrapper.get('[data-testid=component-values-climate]').text()).toBe('21,5 °C · 52 %')
    expect(wrapper.get('[data-testid=component-values-keypad]').text()).toBe('toets 3 · 1.048 mV')
    expect(wrapper.get('[data-testid=component-values-button]').text()).toBe('ingedrukt')
    expect(wrapper.find('[data-testid=component-values-gps]').exists()).toBe(false)
  })

  it('emits the test commands of the led ring, the speaker and the GPS', async () => {
    const wrapper = render(makeComponents())
    await wrapper.get('[data-testid=component-test-led_ring]').trigger('click')
    await wrapper.get('[data-testid=component-test-speaker]').trigger('click')
    await wrapper.get('[data-testid=component-test-gps]').trigger('click')
    expect(wrapper.emitted('test')).toEqual([['test_led_ring'], ['test_speaker'], ['test_gps']])
    expect(wrapper.find('[data-testid=component-test-imu]').exists()).toBe(false)
  })

  it('disables the tests while the controller is offline', () => {
    const wrapper = render(makeComponents(), {}, false)
    expect(wrapper.get('[data-testid=component-test-speaker]').attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('laatst gemelde stand')
  })
})
