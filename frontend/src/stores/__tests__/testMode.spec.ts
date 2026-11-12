import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { useAuthStore } from '@/stores/auth'
import { useTestModeStore } from '@/stores/testMode'

describe('test mode store', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })

  it('is only available to the admin', () => {
    const auth = useAuthStore()
    const store = useTestModeStore()
    auth.role = 'player'
    expect(store.available).toBe(false)
    auth.role = 'admin'
    expect(store.available).toBe(true)
  })

  it('shows the drawer only when open and available', () => {
    const auth = useAuthStore()
    const store = useTestModeStore()
    auth.role = 'admin'
    expect(store.visible).toBe(false)
    store.setOpen(true)
    expect(store.visible).toBe(true)
    auth.role = 'player'
    expect(store.visible).toBe(false)
  })

  it('remembers the choice per browser', () => {
    useTestModeStore().setOpen(true)
    setActivePinia(createPinia())
    expect(useTestModeStore().open).toBe(true)
    useTestModeStore().toggle()
    setActivePinia(createPinia())
    expect(useTestModeStore().open).toBe(false)
  })
})
