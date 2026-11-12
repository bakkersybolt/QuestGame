import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { useAuthStore } from '@/stores/auth'

const STORAGE_KEY = 'questgame.testMode'

function remembered(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

/**
 * Whether the test-mode drawer is open next to the game. Only in `npm run dev` (the backend mounts
 * `/test-mode` only with DEBUG on) and only for the admin. Remembered per browser; `?test=1` in the address
 * opens it, `?test=0` closes it.
 */
export const useTestModeStore = defineStore('testMode', () => {
  const auth = useAuthStore()
  const open = ref(import.meta.env.DEV && remembered())

  const available = computed(() => import.meta.env.DEV && auth.role === 'admin')
  const visible = computed(() => available.value && open.value)

  function setOpen(value: boolean): void {
    open.value = value
    try {
      localStorage.setItem(STORAGE_KEY, value ? '1' : '0')
    } catch {
      // private window: only for this visit
    }
  }

  function toggle(): void {
    setOpen(!open.value)
  }

  return { open, available, visible, setOpen, toggle }
})
