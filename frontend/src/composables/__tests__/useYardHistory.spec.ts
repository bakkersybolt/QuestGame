import { describe, expect, it, vi } from 'vitest'

import { useYardHistory } from '@/composables/useYardHistory'
import { yardFeatures } from '@/test/fixtures/playArea'

const tree = yardFeatures.find((f) => f.kind === 'tree')!

function setup(limit?: number) {
  const actions = {
    create: vi.fn(async () => ({ ...tree, id: 500 })),
    update: vi.fn(async () => undefined),
    remove: vi.fn(async () => undefined),
  }
  return { actions, history: useYardHistory(actions, limit) }
}

describe('useYardHistory', () => {
  it('takes back the changes in reverse order', async () => {
    const { actions, history } = setup()
    history.record({ type: 'create', featureId: 1 })
    history.record({ type: 'update', featureId: 1, before: { label: null } })
    expect(history.canUndo.value).toBe(true)
    await history.undo()
    expect(actions.update).toHaveBeenCalledWith(1, { label: null })
    await history.undo()
    expect(actions.remove).toHaveBeenCalledWith(1)
    expect(history.canUndo.value).toBe(false)
    expect(await history.undo()).toBeNull()
  })

  it('creates a deleted feature again and moves older changes to its new id', async () => {
    const { actions, history } = setup()
    history.record({ type: 'update', featureId: tree.id, before: { locked: false } })
    history.record({ type: 'delete', feature: tree })
    await history.undo()
    expect(actions.create).toHaveBeenCalledWith(expect.objectContaining({ kind: 'tree', geometry: tree.geometry }))
    await history.undo()
    expect(actions.update).toHaveBeenCalledWith(500, { locked: false })
  })

  it('keeps a change that could not be taken back', async () => {
    const { actions, history } = setup()
    actions.remove.mockRejectedValueOnce(new Error('offline'))
    history.record({ type: 'create', featureId: 1 })
    await expect(history.undo()).rejects.toThrow('offline')
    expect(history.changes.value).toEqual([{ type: 'create', featureId: 1 }])
  })

  it('remembers at most the limit', () => {
    const { history } = setup(2)
    for (const id of [1, 2, 3]) history.record({ type: 'create', featureId: id })
    expect(history.changes.value.map((c) => (c.type === 'create' ? c.featureId : 0))).toEqual([2, 3])
  })
})
