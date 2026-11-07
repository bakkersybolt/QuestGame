<script setup lang="ts">
/**
 * The header bar: the brand (Cinzel, gold) and the player screens on the left; help, the gear menu "Beheer" and,
 * below 768 px, the hamburger menu on the right. Screens get a link through `meta.nav`/`meta.navGroup` in
 * `src/router/routes.ts`.
 */
import { RouterLink } from 'vue-router'

import HelpButton from '@/components/help/HelpButton.vue'
import { APP_NAME } from '@/config'
import { cn } from '@/lib/utils'

import AdminMenu from './AdminMenu.vue'
import MobileMenu from './MobileMenu.vue'
import { playerLinks, useNavigation } from './useNavigation'

const { isActive } = useNavigation()
</script>

<template>
  <header class="bg-card/90 border-border sticky top-0 z-40 border-b backdrop-blur">
    <div class="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 md:px-6">
      <div class="flex min-w-0 items-center gap-8">
        <RouterLink
          :to="{ name: 'console' }"
          data-testid="nav-brand"
          class="font-heading text-highlight truncate text-xl font-bold tracking-wide"
        >
          {{ APP_NAME }}
        </RouterLink>
        <nav class="hidden items-center gap-1 md:flex" aria-label="Spel">
          <RouterLink
            v-for="link in playerLinks"
            :key="link.name"
            :to="{ name: link.name }"
            :data-testid="`nav-${link.name}`"
            :aria-current="isActive(link) ? 'page' : undefined"
            :class="
              cn(
                'font-heading rounded-full px-4 py-2 text-sm font-semibold tracking-wide transition-colors',
                isActive(link) ? 'bg-muted text-highlight' : 'text-muted-foreground hover:text-foreground',
              )
            "
          >
            {{ link.label }}
          </RouterLink>
        </nav>
      </div>
      <div class="flex items-center gap-1">
        <!-- Help of the current screen (`meta.help` in src/router/routes.ts). -->
        <HelpButton />
        <div class="hidden md:block"><AdminMenu /></div>
        <div class="md:hidden"><MobileMenu /></div>
      </div>
    </div>
  </header>
</template>
