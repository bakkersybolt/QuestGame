<script setup lang="ts">
import { FlaskConical } from '@lucide/vue'
import { computed, defineAsyncComponent, watch } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import AppHeader from '@/components/layout/AppHeader.vue'
import MetricsWindowButton from '@/components/layout/MetricsWindowButton.vue'
import { Toaster } from '@/components/ui/sonner'
import { useTheme } from '@/composables/useTheme'
import { useAuthStore } from '@/stores/auth'
import { useTestModeStore } from '@/stores/testMode'

// Test mode (only in `npm run dev`, admin): the drawer that plays the communicator, next to the game.
const TestModeDrawer = import.meta.env.DEV
  ? defineAsyncComponent(() => import('@/components/testmode/TestModeDrawer.vue'))
  : null

const route = useRoute()
const auth = useAuthStore()
// Player screens (#10, #2, #11, /start) have their own top bar and use the whole screen.
const playerLayout = computed(() => route.meta.layout === 'player')
// No app header bar on the login screen and for the player; on a player screen only the admin sees it.
const showNav = computed(
  () => route.name !== 'login' && auth.role !== 'player' && (!playerLayout.value || auth.role === 'admin'),
)
const fullScreen = computed(() => route.name === 'login' || playerLayout.value)

const testMode = useTestModeStore()
// `?test=1` opens the test-mode drawer, `?test=0` closes it (remembered per browser)
watch(
  () => route.query.test,
  (value) => {
    if (value === '1' || value === '0') testMode.setOpen(value === '1')
  },
  { immediate: true },
)

// Keeps the `dark` class on <html> in sync with the remembered choice (dark by default).
const { isDark } = useTheme()
</script>

<template>
  <div class="flex min-h-screen flex-col md:flex-row">
    <div class="flex min-w-0 flex-1 flex-col">
      <AppHeader v-if="showNav" />

      <main :class="fullScreen ? 'flex flex-1' : 'mx-auto w-full max-w-6xl flex-1 px-4 py-6 md:px-6'">
        <RouterView />
      </main>
    </div>

    <component :is="TestModeDrawer" v-if="TestModeDrawer && testMode.visible" />
    <button
      v-else-if="testMode.available && route.name !== 'login'"
      type="button"
      class="bg-card text-card-foreground hover:bg-muted fixed right-3 bottom-3 z-40 flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-bold shadow-md"
      data-testid="test-mode-open"
      @click="testMode.setOpen(true)"
    >
      <FlaskConical class="size-4" aria-hidden="true" />
      Test-modus
    </button>

    <!-- Player screens, admin only: #12 Metingen in a new window next to the game -->
    <MetricsWindowButton />

    <!-- The one toaster of the app: `toast.success(...)` / `useApiError().showError(...)` from any screen. -->
    <Toaster position="top-center" :theme="isDark ? 'dark' : 'light'" />
  </div>
</template>
