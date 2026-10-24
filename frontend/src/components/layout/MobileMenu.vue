<script setup lang="ts">
/** The hamburger menu below 768 px: everything of the header bar and the gear menu in one side panel. */
import { LogOut, Menu, Moon, Sun } from '@lucide/vue'
import { ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { useTheme } from '@/composables/useTheme'
import { cn } from '@/lib/utils'

import { adminLinks, playerLinks, useNavigation, type NavLink } from './useNavigation'

const { isActive, canLogout, logout } = useNavigation()
const { isDark, toggle } = useTheme()

const open = ref(false)
const route = useRoute()
// Close after choosing a screen.
watch(
  () => route.fullPath,
  () => {
    open.value = false
  },
)

function linkClass(link: NavLink): string {
  return cn(
    'flex min-h-11 items-center rounded-lg px-3 text-base',
    isActive(link) ? 'bg-muted text-highlight font-semibold' : 'hover:bg-muted',
  )
}

async function onLogout(): Promise<void> {
  open.value = false
  await logout()
}
</script>

<template>
  <Sheet v-model:open="open">
    <SheetTrigger as-child>
      <Button variant="ghost" size="icon-lg" data-testid="nav-mobile-menu" aria-label="Menu" title="Menu">
        <Menu aria-hidden="true" />
      </Button>
    </SheetTrigger>
    <SheetContent side="right" class="w-72 gap-2 p-4">
      <SheetHeader class="p-0 pb-2">
        <SheetTitle class="font-heading text-highlight text-lg">Menu</SheetTitle>
        <SheetDescription class="sr-only">Alle schermen van de app</SheetDescription>
      </SheetHeader>
      <nav class="flex flex-col gap-1" aria-label="Spel">
        <RouterLink
          v-for="link in playerLinks"
          :key="link.name"
          :to="{ name: link.name }"
          :data-testid="`nav-mobile-${link.name}`"
          :class="linkClass(link)"
        >
          {{ link.label }}
        </RouterLink>
      </nav>
      <p class="text-muted-foreground mt-3 px-3 text-xs font-semibold tracking-wide uppercase">Beheer</p>
      <nav class="flex flex-col gap-1" aria-label="Beheer">
        <RouterLink
          v-for="link in adminLinks"
          :key="link.name"
          :to="{ name: link.name }"
          :data-testid="`nav-mobile-${link.name}`"
          :class="linkClass(link)"
        >
          {{ link.label }}
        </RouterLink>
      </nav>
      <div class="border-border mt-3 flex flex-col gap-1 border-t pt-3">
        <Button
          variant="ghost"
          class="min-h-11 justify-start px-3 text-base"
          data-testid="nav-theme-toggle"
          @click="toggle"
        >
          <Sun v-if="isDark" aria-hidden="true" />
          <Moon v-else aria-hidden="true" />
          {{ isDark ? 'Licht thema' : 'Donker thema' }}
        </Button>
        <Button
          v-if="canLogout"
          variant="ghost"
          class="min-h-11 justify-start px-3 text-base"
          data-testid="nav-logout"
          @click="onLogout"
        >
          <LogOut aria-hidden="true" />
          Uitloggen
        </Button>
      </div>
    </SheetContent>
  </Sheet>
</template>
