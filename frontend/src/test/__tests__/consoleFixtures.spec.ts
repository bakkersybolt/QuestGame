import { describe, expect, it } from 'vitest'

import {
  consoleFirstContact,
  consoleFirstQuest,
  consoleFullyCharged,
  consolePartial,
  consoleReceiving,
  consoleSeriesStep2,
  consoleNotLinked,
  consoleOnTheWay,
  consoleWaiting,
  deviceLinked,
  deviceWithoutCode,
  playerMapNotReady,
  playerMapReady,
} from '@/test/fixtures/console'

describe('console fixtures', () => {
  it('have the state right after linking (Besluiten "Koppelen")', () => {
    expect(consoleFirstQuest.player.comm_energy).toBe(5)
    expect(consoleFirstQuest.guardians.map((g) => [g.element, g.status, g.name])).toEqual([
      ['fire', 'offline', null],
      ['wind', 'offline', null],
      ['ice', 'offline', null],
      ['water', 'offline', null],
    ])
    const working = consoleFirstQuest.meters.filter((m) => m.state === 'working').map((m) => m.key)
    expect(working).toEqual(['battery', 'connection', 'movement'])
    expect(consoleFirstQuest.meters).toHaveLength(9)
    expect(consoleFirstQuest.quest).toMatchObject({ quest_type: 'run_intervals', energy_reward: 30, status: 'open' })
    expect(consoleFirstQuest.device.mode).toBe('low_energy')
  })

  it('differ per state of #2', () => {
    expect(consoleFirstQuest.messages[0]?.read_at).toBeNull()
    expect(consoleOnTheWay.messages[0]?.read_at).not.toBeNull()
    expect(consoleWaiting.device.online).toBe(false)
    expect(consoleNotLinked.status).toBe(409)
  })

  it('have the map and the blocks of the admin', () => {
    expect(playerMapReady.base_label).toBe('Jouw basis')
    expect(playerMapReady.overzij_color).toBe(consoleFirstQuest.player.comm_energy)
    expect(playerMapNotReady.status).toBe(409)
    expect([deviceLinked.login_code, deviceLinked.mode]).toEqual(['3751', 'low_energy'])
    expect([deviceWithoutCode.login_code, deviceWithoutCode.mode]).toEqual([null, 'unlinked'])
  })
})

describe('console fixtures of sprint 6', () => {
  it('have the log coming in', () => {
    expect(consoleFirstQuest.sync).toEqual({ receiving: false, chunks_pending: 0, last_chunk_at: null })
    expect(consoleReceiving.sync.receiving).toBe(true)
    expect(consoleReceiving.sync.chunks_pending).toBeGreaterThan(0)
  })

  it('go from partly done to fully charged (energy 25, 35, 60, 100)', () => {
    const states = [consolePartial, consoleFirstContact, consoleSeriesStep2, consoleFullyCharged]
    expect(states.map((state) => state.player.comm_energy)).toEqual([25, 35, 60, 100])
    expect(consolePartial.quest).toMatchObject({ source: 'follow_up', parent_quest_id: consoleFirstQuest.quest?.id })
    expect(consolePartial.quest?.instruction).toMatch(/^Nog 1 keer rennen!/)
    expect(consolePartial.series).toBeNull()
  })

  it('have the first contact: Wian revealed but offline, the half message unread, series step 1', () => {
    const wind = consoleFirstContact.guardians.find((guardian) => guardian.element === 'wind')
    expect(wind).toEqual({ element: 'wind', status: 'offline', name: 'Wian' })
    const message = consoleFirstContact.messages.find((m) => m.template_key === 'onboarding_first_contact')
    expect(message).toMatchObject({ guardian_element: 'wind', clarity: 45, read_at: null })
    expect(consoleFirstContact.messages.some((m) => m.kind === 'video')).toBe(true)
    expect(consoleFirstContact.series).toEqual({ step: 1, total: 3 })
    expect(consoleFirstContact.device.mode).toBe('low_energy')
  })

  it('have the series and the end state', () => {
    expect(consoleSeriesStep2.series).toEqual({ step: 2, total: 3 })
    expect(consoleSeriesStep2.device.mode).toBe('connected')
    expect(consoleFullyCharged).toMatchObject({ quest: null, series: null, fully_charged: true })
    expect(consoleFullyCharged.messages[0]).toMatchObject({ template_key: 'onboarding_fully_charged', clarity: 100 })
  })
})
