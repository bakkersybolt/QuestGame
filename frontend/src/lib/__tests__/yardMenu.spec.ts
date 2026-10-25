import { describe, expect, it } from 'vitest'

import { featureMenuItems, mapMenuItems, modifierLabel } from '@/lib/yardMenu'
import { yardFeatures } from '@/test/fixtures/playArea'

const belt = yardFeatures.find((f) => f.kind === 'tree_belt')!

describe('yardMenu', () => {
  it('shows ⌘ on a Mac and Ctrl elsewhere', () => {
    expect(modifierLabel('MacIntel')).toBe('⌘')
    expect(modifierLabel('Win32')).toBe('Ctrl')
  })

  it('turns off reshaping, moving and deleting for a locked feature', () => {
    const items = featureMenuItems({ ...belt, locked: true }, { shape: null, modifier: 'Ctrl' })
    const byId = Object.fromEntries(items.map((item) => [item.id, item]))
    expect(byId.lock?.label).toBe('Ontgrendelen')
    expect([byId.edit?.disabled, byId.move?.disabled, byId.delete?.disabled]).toEqual([true, true, true])
    expect(byId.copy?.disabled).toBeFalsy()
    expect(byId.kind?.children?.find((c) => c.id === 'kind:tree_belt')?.disabled).toBe(true)
  })

  it('says how to stop the mode that is on', () => {
    const items = featureMenuItems(belt, { shape: { id: belt.id, mode: 'move' }, modifier: 'Ctrl' })
    expect(items.find((item) => item.id === 'move')?.label).toBe('Stoppen met verplaatsen')
  })

  it('offers paste and undo on the map only when there is something', () => {
    const state = { canPaste: false, canUndo: true, globalMode: null, placing: true, modifier: 'Ctrl' }
    const items = mapMenuItems(state)
    expect(items[0]?.id).toBe('stop')
    expect(items.find((item) => item.id === 'paste')?.disabled).toBe(true)
    expect(items.find((item) => item.id === 'undo')?.disabled).toBe(false)
    expect(items.find((item) => item.id === 'add')?.children).toHaveLength(15)
  })
})
