<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import AppHeader from '@/components/layout/AppHeader.vue'
import { Toaster } from '@/components/ui/sonner'
import { useTheme } from '@/composables/useTheme'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()
// Player screens (#10, #2, #11, /start) have their own top bar and use the whole screen.
const playerLayout = computed(() => route.meta.layout === 'player')
// No app header bar on the login screen and for the player; on a player screen only the admin sees it.
const showNav = computed(
  () => route.name !== 'login' && auth.role !== 'player' && (!playerLayout.value || auth.role === 'admin'),
)
const fullScreen = computed(() => route.name === 'login' || playerLayout.value)

// Keeps the `dark` class on <html> in sync with the remembered choice (dark by default).
const { isDark } = useTheme()
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <AppHeader v-if="showNav" />

    <main :class="fullScreen ? 'flex flex-1' : 'mx-auto w-full max-w-6xl flex-1 px-4 py-6 md:px-6'">
      <RouterView />
    </main>

    <!-- The one toaster of the app: `toast.success(...)` / `useApiError().showError(...)` from any screen. -->
    <Toaster position="top-center" :theme="isDark ? 'dark' : 'light'" />
  </div>
</template>
