<script setup lang="ts">
/**
 * On a player screen (#2, #11, /start): opens #12 Metingen in a new window, so the admin can watch the measurements
 * next to the game. Only for the admin (also when login is off, then everyone is admin; test mode is admin only);
 * a child logged in as player never sees it.
 */
import { ChartLine } from '@lucide/vue'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const visible = computed(() => route.meta.layout === 'player' && auth.role === 'admin')
const href = computed(() => router.resolve({ name: 'metrics' }).href)
</script>

<template>
  <a
    v-if="visible"
    :href="href"
    target="_blank"
    rel="noopener"
    class="bg-card text-card-foreground hover:bg-muted fixed bottom-3 left-3 z-40 flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-bold shadow-md"
    data-testid="metrics-window-open"
  >
    <ChartLine class="size-4" aria-hidden="true" />
    Metingen in nieuw venster
  </a>
</template>
