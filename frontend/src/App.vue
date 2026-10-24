<script setup lang="ts">
import { RouterLink, RouterView, useRoute, type RouteRecordRaw } from 'vue-router'

import HelpButton from '@/components/help/HelpButton.vue'
import { Toaster } from '@/components/ui/sonner'
import { APP_NAME } from '@/config'
import { routes } from '@/router/routes'

/**
 * Screens with `meta.nav` in `src/router/routes.ts` get a link in the header. For now the `player` and `admin`
 * groups (`meta.navGroup`) stand side by side; track B builds the header bar with the gear menu "Beheer".
 */
const navRoutes = routes.filter((route) => route.meta?.nav)
const current = useRoute()

/** Active on the screen itself and on the screens below it (`/apparaten` and `/apparaten/:id`). */
function isActive(route: RouteRecordRaw): boolean {
  return current.path === route.path || current.path.startsWith(`${route.path}/`)
}
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <header class="flex items-center justify-between gap-4 border-b px-6 py-4">
      <div class="flex min-w-0 items-center gap-6">
        <h1 class="text-xl font-bold">
          <RouterLink :to="{ name: 'home' }">{{ APP_NAME }}</RouterLink>
        </h1>
        <nav v-if="navRoutes.length" class="flex gap-4 text-sm">
          <RouterLink
            v-for="route in navRoutes"
            :key="String(route.name)"
            :to="{ name: route.name }"
            :class="isActive(route) ? 'text-foreground font-medium' : 'text-muted-foreground hover:text-foreground'"
          >
            {{ route.meta?.nav }}
          </RouterLink>
        </nav>
      </div>
      <!-- Help of the current screen (`meta.help` in src/router/routes.ts). -->
      <HelpButton />
    </header>

    <main class="flex-1 p-6">
      <RouterView />
    </main>

    <!-- The one toaster of the app: `toast.success(...)` / `useApiError().showError(...)` from any screen. -->
    <Toaster position="top-center" />
  </div>
</template>
