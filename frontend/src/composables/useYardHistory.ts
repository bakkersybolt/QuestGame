import { computed, ref } from 'vue'

import { featureToCreate } from '@/lib/yard'
import type { YardFeature, YardFeatureCreate, YardFeatureUpdate } from '@/types'

/** One change to the yard (stap 2 Erf) that Ctrl+Z can take back. */
export type YardChange =
  | { type: 'create'; featureId: number }
  | { type: 'update'; featureId: number; before: YardFeatureUpdate }
  | { type: 'delete'; feature: YardFeature }

export interface YardHistoryActions {
  create: (feature: YardFeatureCreate) => Promise<YardFeature>
  update: (featureId: number, update: YardFeatureUpdate) => Promise<unknown>
  remove: (featureId: number) => Promise<void>
}

/** At most this many changes are remembered. */
export const YARD_HISTORY_LIMIT = 50

/**
 * The undo history of the yard. The screen records every change after the backend accepted it; `undo` sends the
 * opposite request. A feature that comes back after a delete gets a new id, so later entries are moved to it.
 */
export function useYardHistory(actions: YardHistoryActions, limit = YARD_HISTORY_LIMIT) {
  const changes = ref<YardChange[]>([])
  const canUndo = computed(() => changes.value.length > 0)

  function record(change: YardChange): void {
    changes.value = [...changes.value, change].slice(-limit)
  }

  function remap(from: number, to: number): void {
    changes.value = changes.value.map((change) => {
      if (change.type === 'delete') {
        return change.feature.id === from ? { ...change, feature: { ...change.feature, id: to } } : change
      }
      return change.featureId === from ? { ...change, featureId: to } : change
    })
  }

  /** Takes back the last change; null when there is none. On an error the change stays and the error is thrown. */
  async function undo(): Promise<YardChange | null> {
    const change = changes.value[changes.value.length - 1]
    if (!change) return null
    changes.value = changes.value.slice(0, -1)
    try {
      if (change.type === 'create') await actions.remove(change.featureId)
      else if (change.type === 'update') await actions.update(change.featureId, change.before)
      else {
        const created = await actions.create(featureToCreate(change.feature))
        remap(change.feature.id, created.id)
      }
    } catch (error) {
      changes.value = [...changes.value, change]
      throw error
    }
    return change
  }

  function clear(): void {
    changes.value = []
  }

  return { changes, canUndo, record, undo, clear }
}
