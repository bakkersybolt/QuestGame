import { useStorage } from '@vueuse/core'
import { computed, watch } from 'vue'

/** localStorage key of the theme choice; the inline script in `index.html` reads the same key. */
export const THEME_STORAGE_KEY = 'questgame-theme'

export type Theme = 'dark' | 'light'

// One state for the whole app: the header toggle and any other caller see the same theme.
const stored = useStorage<string>(THEME_STORAGE_KEY, 'dark')
/** Anything other than an explicit "light" (missing, blocked, garbage) is the default dark theme. */
const theme = computed<Theme>(() => (stored.value === 'light' ? 'light' : 'dark'))

watch(
  theme,
  (value) => {
    document.documentElement.classList.toggle('dark', value === 'dark')
  },
  { immediate: true },
)

/**
 * Dark (default) or light theme, remembered per browser. Sets the class `dark` on <html>, which the tokens in
 * `src/assets/brand/tokens.css` and the `dark:` variant follow.
 */
export function useTheme() {
  const isDark = computed<boolean>({
    get: () => theme.value === 'dark',
    set: (dark) => {
      stored.value = dark ? 'dark' : 'light'
    },
  })

  function toggle(): void {
    isDark.value = !isDark.value
  }

  return { theme, isDark, toggle }
}
