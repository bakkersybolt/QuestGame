import { describe, expect, it } from 'vitest'

import {
  consoleFirstQuest,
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
