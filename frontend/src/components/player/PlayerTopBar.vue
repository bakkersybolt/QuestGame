<script setup lang="ts">
/**
 * The own top bar of #2 and #11 in panel style (sketches 3b and 4b): three metal plates. On the left a slot (the dome
 * buttons or "Terug"), in the middle the title as a stamped label with a subtitle and a slot `display` for a small
 * screen (the connection, the number of places), on the right the rank as a tag and the menu key with
 * "Kaart"/"Controlescherm" and, for the player, "Uitloggen". The admin logs out in the app header bar above it.
 */
import { LogOut, Map as MapIcon, Menu, MonitorSmartphone } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useApiError } from '@/composables/useApiError'
import { useAuthStore } from '@/stores/auth'

import MetalPlate from './MetalPlate.vue'

defineProps<{ title: string; subtitle?: string; rank?: string | null }>()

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
  <header class="flex flex-wrap gap-4 lg:flex-nowrap lg:gap-5" data-testid="player-top-bar">
    <MetalPlate
      screws="diagonal"
      class="order-2 flex min-h-20 flex-1 items-center justify-center gap-3.5 px-5 py-3 lg:order-none lg:w-64 lg:flex-none"
    >
      <slot name="start" />
    </MetalPlate>
    <MetalPlate
      class="order-first flex min-h-20 w-full flex-wrap items-center justify-between gap-3 px-6 py-3 lg:order-none lg:w-auto lg:flex-1"
    >
      <div class="min-w-0">
        <div class="panel-label text-3xl leading-none">{{ title }}</div>
        <div v-if="subtitle" class="panel-label panel-label-muted text-base">{{ subtitle }}</div>
      </div>
      <slot name="display" />
    </MetalPlate>
    <MetalPlate
      screws="left"
      class="order-3 flex min-h-20 flex-1 items-center justify-end gap-4 py-3 pr-4 pl-6 lg:order-none lg:w-72 lg:flex-none lg:justify-between"
    >
      <div v-if="rank" class="panel-label panel-tag text-xl" data-testid="player-rank">{{ rank }}</div>
      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="panel-key size-16 shrink-0 px-0" aria-label="Menu" data-testid="player-menu">
            <Menu class="size-7" :stroke-width="2.6" aria-hidden="true" />
          </button>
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
    </MetalPlate>
  </header>
</template>
