import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'

/** A fresh module per test: the theme state is module-wide and reads localStorage on import. */
async function loadTheme() {
  vi.resetModules()
  return import('../useTheme')
}

const html = () => document.documentElement

describe('useTheme', () => {
  beforeEach(() => {
    localStorage.clear()
    html().classList.remove('dark')
  })

  it('is dark by default and sets the dark class on <html>', async () => {
    const { useTheme } = await loadTheme()
    const { isDark, theme } = useTheme()
    expect(isDark.value).toBe(true)
    expect(theme.value).toBe('dark')
    expect(html().classList.contains('dark')).toBe(true)
  })

  it('switches to light and back, and remembers the choice', async () => {
    const { useTheme, THEME_STORAGE_KEY } = await loadTheme()
    const { isDark, toggle } = useTheme()

    toggle()
    await nextTick()
    expect(isDark.value).toBe(false)
    expect(html().classList.contains('dark')).toBe(false)
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('light')

    toggle()
    await nextTick()
    expect(isDark.value).toBe(true)
    expect(html().classList.contains('dark')).toBe(true)
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark')
  })

  it('starts light when that was chosen before', async () => {
    localStorage.setItem('questgame-theme', 'light')
    html().classList.add('dark') // the default class from index.html; the composable must remove it
    const { useTheme } = await loadTheme()
    expect(useTheme().isDark.value).toBe(false)
    expect(html().classList.contains('dark')).toBe(false)
  })

  it('treats an unknown stored value as dark', async () => {
    localStorage.setItem('questgame-theme', 'purple')
    const { useTheme } = await loadTheme()
    expect(useTheme().isDark.value).toBe(true)
  })

  it('shares one state between callers', async () => {
    const { useTheme } = await loadTheme()
    const a = useTheme()
    const b = useTheme()
    a.toggle()
    expect(b.isDark.value).toBe(false)
  })
})
