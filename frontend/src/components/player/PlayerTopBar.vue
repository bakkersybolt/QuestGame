<script setup lang="ts">
/**
 * The own top bar of #2 and #11 (mockups): on the left a slot (the connection pill or "Terug"), in the middle the
 * title, on the right the rank of the player and a menu with "Kaart"/"Controlescherm" and, for the player,
 * "Uitloggen". The admin logs out in the app header bar above it.
 */
import { LogOut, Map as MapIcon, Menu, MonitorSmartphone } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { Button } from '@/components/ui/button'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useApiError } from '@/composables/useApiError'
import { useAuthStore } from '@/stores/auth'

defineProps<{ title: string; rank?: string | null }>()

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { showError } = useApiError()

const isPlayer = computed(() => auth.role === 'player')
const onMap = computed(() => route.name === 'player-map')

async function logout(): Promise<void> {
  try {
    await auth.logout()
    // With login off, logging out makes you the admin again (Besluit "Lokaal"): back to the console then.
    await router.push({ name: auth.authEnabled ? 'player-start' : 'console' })
  } catch (error) {
    showError(error, 'Uitloggen is niet gelukt.')
  }
}
</script>

<template>
  <header class="flex min-h-16 flex-wrap items-center justify-between gap-3" data-testid="player-top-bar">
    <div class="flex min-w-0 flex-1 basis-0 items-center">
      <slot name="start" />
    </div>
    <div
      class="font-heading text-highlight order-first w-full text-center text-2xl font-black tracking-wide sm:order-none sm:w-auto"
    >
      {{ title }}
    </div>
    <div class="flex min-w-0 flex-1 basis-0 items-center justify-end gap-4">
      <div
        v-if="rank"
        class="bg-muted border-accent/60 rounded-full border-2 px-4 py-2 text-lg font-black"
        data-testid="player-rank"
      >
        {{ rank }}
      </div>
      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <Button
            variant="outline"
            class="border-accent/60 dark:border-accent/60 size-14 rounded-xl border-2 [&_svg:not([class*=size-])]:size-7"
            aria-label="Menu"
            data-testid="player-menu"
          >
            <Menu aria-hidden="true" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" class="w-56">
          <DropdownMenuItem v-if="!onMap" as-child>
            <RouterLink :to="{ name: 'player-map' }" class="text-base" data-testid="player-menu-map">
              <MapIcon aria-hidden="true" /> Kaart
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-else as-child>
            <RouterLink :to="{ name: 'console' }" class="text-base" data-testid="player-menu-console">
              <MonitorSmartphone aria-hidden="true" /> Controlescherm
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-if="isPlayer" class="text-base" data-testid="player-menu-logout" @select="logout">
            <LogOut aria-hidden="true" /> Uitloggen
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  </header>
</template>
