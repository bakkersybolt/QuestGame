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
  <div class="panel-bezel" role="status" data-testid="console-waiting" :data-receiving="receiving">
    <div class="panel-glass panel-screen-amber flex flex-col gap-1 px-3 py-2.5 text-center text-lg leading-snug">
      <p class="text-xl">
        <Hourglass
          class="mr-1 inline size-5 animate-pulse align-[-2px] motion-reduce:animate-none"
          aria-hidden="true"
        />
        {{ receiving ? 'Log komt binnen…' : 'Wachten op de communicator…' }}
      </p>
      <p v-if="receiving">Je communicator vertelt wat hij buiten heeft gemeten.</p>
      <p class="panel-screen-amber-dim text-base" data-testid="console-last-contact">
        Laatste contact: {{ lastSeenAt ? clockTime(lastSeenAt) : 'nog nooit' }}
      </p>
    </div>
  </div>
</template>
