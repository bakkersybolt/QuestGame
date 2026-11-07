import { describe, expect, it } from 'vitest'

import {
  connectionLevel,
  energyBlocks,
  energyPercent,
  garbleMessage,
  isGarbled,
  lampState,
  messageSender,
} from '@/components/player/consoleDisplay'
import { consoleFirstQuest } from '@/test/fixtures/console'

describe('energy', () => {
  it('is a whole number between 0 and 100', () => {
    expect(energyPercent(5.4)).toBe(5)
    expect(energyPercent(-3)).toBe(0)
    expect(energyPercent(120)).toBe(100)
  })

  it.each([
    [0, 0],
    [1, 1],
    [5, 1],
    [10, 1],
    [11, 2],
    [35, 4],
    [99, 10],
    [100, 10],
  ])('lights ceil(%i / 10) = %i blocks', (energy, blocks) => {
    expect(energyBlocks(energy)).toBe(blocks)
  })
})

describe('connectionLevel', () => {
  it('follows the mockups: offline or below 35% none, below 50% weak, else good', () => {
    expect(connectionLevel(80, { online: false })).toBe('none')
    expect(connectionLevel(5, { online: true })).toBe('none')
    expect(connectionLevel(35, { online: true })).toBe('weak')
    expect(connectionLevel(50, { online: true })).toBe('good')
  })
})

describe('lampState', () => {
  it('maps the meter state and value to a lamp', () => {
    expect(lampState({ key: 'connection', state: 'working', value: 'weak' })).toBe('alert')
    expect(lampState({ key: 'connection', state: 'working', value: 'good' })).toBe('ok')
    expect(lampState({ key: 'connection', state: 'working', value: 'none' })).toBe('off')
    expect(lampState({ key: 'movement', state: 'working', value: 'active' })).toBe('ok')
    expect(lampState({ key: 'movement', state: 'working', value: 'idle' })).toBe('off')
    expect(lampState({ key: 'camera', state: 'needs_repair', value: null })).toBe('repair')
  })
})

describe('garbleMessage', () => {
  const text = 'Nieuwe wachter… ben jij daar? De Grauwte heeft toegeslagen.'

  it('gives the whole text at clarity 100', () => {
    expect(garbleMessage(text, 100, 7)).toEqual([{ text, hidden: false }])
  })

  it('hides about the missing part, the same way for the same id', () => {
    const parts = garbleMessage(text, 50, 7)
    expect(parts.map((p) => p.text).join('')).toBe(text)
    const hidden = parts.filter((p) => p.hidden).reduce((sum, p) => sum + p.text.length, 0)
    expect(hidden).toBeGreaterThan(text.length * 0.2)
    expect(hidden).toBeLessThan(text.length * 0.8)
    expect(garbleMessage(text, 50, 7)).toEqual(parts)
    expect(garbleMessage(text, 50, 8)).not.toEqual(parts)
  })

  it('hides everything at clarity 0', () => {
    expect(garbleMessage('abc', 0, 1)).toEqual([{ text: 'abc', hidden: true }])
  })

  it('knows when a message is half through', () => {
    expect(isGarbled({ clarity: 100 })).toBe(false)
    expect(isGarbled({ clarity: 60 })).toBe(true)
  })
})

describe('messageSender', () => {
  const guardians = consoleFirstQuest.guardians

  it('names the communicator, a revealed guardian or the element', () => {
    expect(messageSender({ guardian_element: null }, guardians)).toBe('Communicator')
    expect(messageSender({ guardian_element: 'wind' }, guardians)).toBe('Wachter van de wind')
    const revealed = guardians.map((g) =>
      g.element === 'wind' ? { ...g, status: 'online' as const, name: 'Wian' } : g,
    )
    expect(messageSender({ guardian_element: 'wind' }, revealed)).toBe('Wian')
  })
})
