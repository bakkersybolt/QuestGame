<script setup lang="ts">
/**
 * "Wachten op de communicator…" on #2, with the last contact: the communicator is out of reach (outside). With
 * `receiving` (sprint 6, `sync.receiving`) it is back and its log is coming in: "Log komt binnen…".
 */
import { Hourglass } from '@lucide/vue'

import { clockTime } from './consoleDisplay'

withDefaults(defineProps<{ lastSeenAt: string | null; receiving?: boolean }>(), { receiving: false })
</script>

<template>
  <div
    class="bg-card border-accent/60 flex flex-col items-center gap-2 rounded-2xl border-2 p-4 text-center"
    role="status"
    data-testid="console-waiting"
    :data-receiving="receiving"
  >
    <Hourglass class="text-highlight size-8 animate-pulse motion-reduce:animate-none" aria-hidden="true" />
    <p class="text-lg leading-tight font-black">
      {{ receiving ? 'Log komt binnen…' : 'Wachten op de communicator…' }}
    </p>
    <p v-if="receiving" class="text-base leading-snug">Je communicator vertelt wat hij buiten heeft gemeten.</p>
    <p class="text-muted-foreground text-sm" data-testid="console-last-contact">
      Laatste contact: {{ lastSeenAt ? clockTime(lastSeenAt) : 'nog nooit' }}
    </p>
  </div>
</template>
