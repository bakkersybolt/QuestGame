import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DiagCard from '@/components/devices/DiagCard.vue'
import type { DiagSample } from '@/lib/diag'

function sample(data: DiagSample['data'], at = new Date().toISOString(), seq = 1): DiagSample {
  return { seq, at, data }
}

function mountCard(part: 'gps' | 'microphone', samples: DiagSample[]) {
  return mount(DiagCard, { props: { part, samples, online: true, busy: false } })
}

describe('DiagCard', () => {
  it('starts the diagnosis of its part', async () => {
    const wrapper = mountCard('microphone', [])
    expect(wrapper.get('[data-testid=diag-state-microphone]').text()).toBe('Nog niet gestart')
    await wrapper.get('[data-testid=diag-start-microphone]').trigger('click')
    expect(wrapper.emitted('command')).toEqual([['diag', { component: 'microphone', seconds: 120 }]])
  })

  it('shows the last values with a label and offers to stop while messages come in', async () => {
    const wrapper = mountCard('microphone', [
      sample({ level_dbfs: -60, probe_1: 'CLK 47 DATA 11: L=0 R=0, klok 0, data 0 wisselingen' }, undefined, 1),
      sample({ level_dbfs: -48.5, probe_1: 'CLK 47 DATA 11: L~812 R=0, klok 3984, data 1873 wisselingen' }),
    ])
    expect(wrapper.get('[data-testid=diag-state-microphone]').attributes('data-running')).toBe('true')
    expect(wrapper.get('[data-testid=diag-row-level_dbfs]').text()).toContain('Niveau (dBFS)')
    expect(wrapper.get('[data-testid=diag-value-level_dbfs]').text()).toBe('-48,5')
    expect(wrapper.get('[data-testid=diag-value-probe_1]').text()).toContain('klok 3984')

    await wrapper.get('[data-testid=diag-stop-microphone]').trigger('click')
    expect(wrapper.emitted('command')).toEqual([['diag', { component: 'microphone', seconds: 0 }]])
  })

  it('says stopped when the last message is old', () => {
    const wrapper = mountCard('gps', [sample({ sats_used: 0 }, '2026-01-01T00:00:00Z')])
    expect(wrapper.get('[data-testid=diag-state-gps]').text()).toBe('Gestopt')
    expect(wrapper.find('[data-testid=diag-start-gps]').exists()).toBe(true)
  })

  it('shows the satellites and the NMEA sentences of the GPS', () => {
    const nmea = ['$GPGSV,1,1,02,05,40,083,30,13,22,301,41*70', '$GNGGA,123519.000,,,,,1,02,0.9,,,,,,*5B']
    const wrapper = mountCard('gps', [sample({ sats_used: 2, nmea })])
    const rows = wrapper.findAll('[data-testid=diag-satellites] tbody tr')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.text()).toContain('13')
    expect(wrapper.get('[data-testid=diag-nmea]').text()).toContain('$GNGGA,123519.000,,,,,1')
    expect(wrapper.find('[data-testid=diag-row-nmea]').exists()).toBe(false)
  })
})
