import { onBeforeUnmount, onMounted, type Ref } from 'vue'

export interface YardShortcutHandlers {
  undo: () => void
  copy: () => void
  paste: () => void
  /** Delete or Backspace. */
  remove: () => void
  /** L: lock or unlock the chosen feature. */
  toggleLock: () => void
  escape: () => void
}

/** Typing in a field, or a dialog that is open, keeps its own keys. */
function ownKeys(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  if (target.isContentEditable) return true
  if (['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return true
  return !!target.closest('[role="dialog"], [role="alertdialog"], [role="menu"]')
}

/**
 * The keyboard of stap 2 Erf: Ctrl/⌘+Z, Ctrl/⌘+C, Ctrl/⌘+V, Delete, L and Esc. Only while `active` is true, and not
 * while the user types in a field or a dialog is open.
 */
export function useYardShortcuts(active: Ref<boolean>, handlers: YardShortcutHandlers) {
  function onKeydown(event: KeyboardEvent): void {
    if (!active.value || event.defaultPrevented || event.altKey || ownKeys(event.target)) return
    if (document.querySelector('[role="dialog"], [role="alertdialog"]')) return
    const mod = event.ctrlKey || event.metaKey
    const key = event.key.toLowerCase()
    let handler: (() => void) | null = null
    if (mod && !event.shiftKey && key === 'z') handler = handlers.undo
    else if (mod && key === 'c') {
      // Keep the normal copy of selected text on the page.
      if (window.getSelection()?.toString()) return
      handler = handlers.copy
    } else if (mod && key === 'v') handler = handlers.paste
    else if (!mod && (key === 'delete' || key === 'backspace')) handler = handlers.remove
    else if (!mod && !event.shiftKey && key === 'l') handler = handlers.toggleLock
    else if (key === 'escape') handler = handlers.escape
    if (!handler) return
    event.preventDefault()
    handler()
  }

  onMounted(() => window.addEventListener('keydown', onKeydown))
  onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
}
