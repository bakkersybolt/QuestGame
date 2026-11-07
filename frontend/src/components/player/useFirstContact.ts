import { usePreferredReducedMotion } from '@vueuse/core'
import { onBeforeUnmount, ref, watch, type Ref } from 'vue'

/**
 * The animation of the first contact on #2 (stroom C step 5): the buddy flashes online a few times (`flash`), the
 * video screen crackles with "Beeldoproep van Wian… verbinding verbroken" (`video`, ~3 s), then the half message
 * appears and the action button "Verder opladen" shows (`message`). With `prefers-reduced-motion` it starts at
 * `message` (no flashing, the video text stands still).
 */
export type FirstContactPhase = 'flash' | 'video' | 'message'

/** How often the buddy toggles between offline and online, and how long each look lasts. */
export const FLASH_TOGGLES = 6
export const FLASH_MS = 350
/** How long the video screen crackles before the message appears. */
export const VIDEO_MS = 3000

export function useFirstContact(active: Ref<boolean>) {
  const reducedMotion = usePreferredReducedMotion()
  const phase = ref<FirstContactPhase>('message')
  /** During `flash`: whether the buddy shows online right now. */
  const flashOnline = ref(false)
  let timers: ReturnType<typeof setTimeout>[] = []

  function clear(): void {
    for (const timer of timers) clearTimeout(timer)
    timers = []
  }

  function start(): void {
    clear()
    flashOnline.value = false
    if (reducedMotion.value === 'reduce') {
      phase.value = 'message'
      return
    }
    phase.value = 'flash'
    for (let i = 1; i <= FLASH_TOGGLES; i++) {
      timers.push(setTimeout(() => (flashOnline.value = i % 2 === 1), i * FLASH_MS))
    }
    const flashEnd = (FLASH_TOGGLES + 1) * FLASH_MS
    timers.push(
      setTimeout(() => {
        flashOnline.value = false
        phase.value = 'video'
      }, flashEnd),
    )
    timers.push(setTimeout(() => (phase.value = 'message'), flashEnd + VIDEO_MS))
  }

  watch(
    active,
    (now, before) => {
      if (now && !before) start()
      if (!now) {
        clear()
        phase.value = 'message'
        flashOnline.value = false
      }
    },
    { immediate: true },
  )
  onBeforeUnmount(clear)

  return { phase, flashOnline }
}
