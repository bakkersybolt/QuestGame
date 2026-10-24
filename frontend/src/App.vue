<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import AppHeader from '@/components/layout/AppHeader.vue'
import { Toaster } from '@/components/ui/sonner'
import { useTheme } from '@/composables/useTheme'

const route = useRoute()
// The login screen stands on its own, without navigation.
const showNav = computed(() => route.name !== 'login')

// Keeps the `dark` class on <html> in sync with the remembered choice (dark by default).
const { isDark } = useTheme()
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <AppHeader v-if="showNav" />

    <main :class="showNav ? 'mx-auto w-full max-w-6xl flex-1 px-4 py-6 md:px-6' : 'flex flex-1'">
      <RouterView />
    </main>

    <!-- The one toaster of the app: `toast.success(...)` / `useApiError().showError(...)` from any screen. -->
    <Toaster position="top-center" :theme="isDark ? 'dark' : 'light'" />
  </div>
</template>
