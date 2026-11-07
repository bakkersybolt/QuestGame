<script setup lang="ts">
/**
 * "Wachten op de communicator…" on #2, with the last contact: the communicator is out of reach (outside). In
 * sprint 6 the log of an outing comes in meanwhile; in sprint 5 it shows while the quest is on its way and the
 * communicator is offline.
 */
import { Hourglass } from '@lucide/vue'

import { clockTime } from './consoleDisplay'

defineProps<{ lastSeenAt: string | null }>()
</script>

<template>
  <div
    class="bg-card border-accent/60 flex flex-col items-center gap-2 rounded-2xl border-2 p-4 text-center"
    role="status"
    data-testid="console-waiting"
  >
    <Hourglass class="text-highlight size-8 animate-pulse" aria-hidden="true" />
    <p class="text-lg leading-tight font-black">Wachten op de communicator…</p>
    <p class="text-muted-foreground text-sm" data-testid="console-last-contact">
      Laatste contact: {{ lastSeenAt ? clockTime(lastSeenAt) : 'nog nooit' }}
    </p>
  </div>
</template>
