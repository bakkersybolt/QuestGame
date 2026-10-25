<script setup lang="ts">
/**
 * A right-click menu at a screen position (stap 2 Erf). Not reka's ContextMenu: Leaflet handles the right-click
 * itself (and calls `preventDefault`), so the editor opens this menu with the position of the click.
 *
 * An item with `children` opens its list in place (one level). Closes on a choice, Esc, a click outside, scroll or
 * resize. Arrow keys move the focus; Enter or Space chooses.
 */
import { ChevronDown, ChevronRight } from '@lucide/vue'
import { nextTick, onBeforeUnmount, ref, useTemplateRef, watch, type Component } from 'vue'

import { cn } from '@/lib/utils'

export interface MapMenuItem {
  id: string
  label: string
  icon?: Component
  /** Shown on the right, e.g. "Ctrl+C". */
  shortcut?: string
  disabled?: boolean
  destructive?: boolean
  /** A line above this item. */
  separator?: boolean
  children?: MapMenuItem[]
}

const props = defineProps<{
  /** Screen position (clientX/clientY); null = closed. */
  position: { x: number; y: number } | null
  title?: string
  items: MapMenuItem[]
}>()

const emit = defineEmits<{
  select: [id: string]
  close: []
}>()

const menu = useTemplateRef<HTMLDivElement>('menu')
const expanded = ref<string | null>(null)
const style = ref<Record<string, string>>({})

const MARGIN = 8

/** Keep the menu on the screen: open it to the left or up when there is no room. */
async function place(): Promise<void> {
  const position = props.position
  if (!position) return
  style.value = { left: `${position.x}px`, top: `${position.y}px` }
  await nextTick()
  const element = menu.value
  if (!element) return
  const { width, height } = element.getBoundingClientRect()
  const left = Math.max(MARGIN, Math.min(position.x, window.innerWidth - width - MARGIN))
  const top = Math.max(MARGIN, Math.min(position.y, window.innerHeight - height - MARGIN))
  style.value = { left: `${left}px`, top: `${top}px` }
}

function buttons(): HTMLButtonElement[] {
  return [...(menu.value?.querySelectorAll<HTMLButtonElement>('button[role="menuitem"]:not(:disabled)') ?? [])]
}

function choose(item: MapMenuItem): void {
  if (item.disabled) return
  if (item.children) {
    expanded.value = expanded.value === item.id ? null : item.id
    void place()
    return
  }
  emit('select', item.id)
  emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  const list = buttons()
  const index = list.indexOf(document.activeElement as HTMLButtonElement)
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    const step = event.key === 'ArrowDown' ? 1 : -1
    list[(index + step + list.length) % list.length]?.focus()
  } else if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    emit('close')
  }
}

function onPointerDown(event: PointerEvent): void {
  if (menu.value && !menu.value.contains(event.target as Node)) emit('close')
}

function close(): void {
  emit('close')
}

function listen(on: boolean): void {
  if (on) {
    document.addEventListener('pointerdown', onPointerDown, true)
    window.addEventListener('resize', close)
    window.addEventListener('wheel', close, { passive: true })
  } else {
    document.removeEventListener('pointerdown', onPointerDown, true)
    window.removeEventListener('resize', close)
    window.removeEventListener('wheel', close)
  }
}

watch(
  () => props.position,
  async (position) => {
    expanded.value = null
    listen(false)
    if (!position) return
    await place()
    listen(true)
    buttons()[0]?.focus()
  },
  { immediate: true },
)

onBeforeUnmount(() => listen(false))

const itemClass =
  'flex w-full cursor-default items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm outline-none select-none ' +
  'hover:bg-accent hover:text-accent-foreground focus-visible:bg-accent focus-visible:text-accent-foreground ' +
  'disabled:pointer-events-none disabled:opacity-50 [&_svg]:size-4 [&_svg]:shrink-0'
</script>

<template>
  <Teleport to="body">
    <div
      v-if="position"
      ref="menu"
      role="menu"
      :aria-label="title ?? 'Menu'"
      data-testid="map-context-menu"
      class="bg-popover text-popover-foreground fixed z-50 flex max-h-[80vh] min-w-56 flex-col overflow-y-auto rounded-lg border p-1 shadow-md"
      :style="style"
      @keydown="onKeydown"
      @contextmenu.prevent
    >
      <p v-if="title" class="text-muted-foreground truncate px-2 py-1 text-xs font-medium">{{ title }}</p>
      <template v-for="item in items" :key="item.id">
        <div v-if="item.separator" class="bg-border -mx-1 my-1 h-px" role="separator" />
        <button
          type="button"
          role="menuitem"
          :disabled="item.disabled"
          :aria-expanded="item.children ? expanded === item.id : undefined"
          :data-testid="`map-menu-${item.id}`"
          :class="cn(itemClass, item.destructive && 'text-destructive hover:text-destructive')"
          @click="choose(item)"
        >
          <component :is="item.icon" v-if="item.icon" aria-hidden="true" />
          <span class="flex-1">{{ item.label }}</span>
          <kbd v-if="item.shortcut" class="text-muted-foreground font-sans text-xs">{{ item.shortcut }}</kbd>
          <component :is="expanded === item.id ? ChevronDown : ChevronRight" v-if="item.children" aria-hidden="true" />
        </button>
        <div v-if="item.children && expanded === item.id" class="ml-3 flex flex-col border-l pl-1" role="group">
          <template v-for="child in item.children" :key="child.id">
            <div v-if="child.separator" class="bg-border my-1 h-px" role="separator" />
            <button
              type="button"
              role="menuitem"
              :disabled="child.disabled"
              :data-testid="`map-menu-${child.id}`"
              :class="itemClass"
              @click="choose(child)"
            >
              <component :is="child.icon" v-if="child.icon" aria-hidden="true" />
              <span class="flex-1">{{ child.label }}</span>
            </button>
          </template>
        </div>
      </template>
    </div>
  </Teleport>
</template>
