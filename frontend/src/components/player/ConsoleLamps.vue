<script setup lang="ts">
/**
 * The six lamps on #2 (connection, movement, location, light, microphone, camera): gold ✓ when it works, red and
 * blinking ! for a weak connection, dim – when off, dim ✕ when it needs a repair.
 */
import { computed } from 'vue'

import type { Meter } from '@/types'

import { METER_LABELS, isDialKey, lampState, type LampState } from './consoleDisplay'

const props = defineProps<{ meters: Meter[] }>()

const lamps = computed(() =>
  props.meters.filter((m) => !isDialKey(m.key)).map((m) => ({ meter: m, state: lampState(m) })),
)

const SYMBOLS: Record<LampState, string> = { ok: '✓', alert: '!', off: '–', repair: '✕' }
const STATE_TEXT: Record<LampState, string> = {
  ok: 'werkt',
  alert: 'zwak',
  off: 'uit',
  repair: 'moet gerepareerd worden',
}
const CLASSES: Record<LampState, string> = {
  ok: 'bg-accent text-accent-foreground shadow-md ring-2 ring-accent/30',
  alert: 'bg-primary text-primary-foreground shadow-md ring-2 ring-primary/40 blink',
  off: 'bg-muted text-muted-foreground',
  repair: 'bg-muted text-muted-foreground',
}
</script>

<template>
  <ul
    class="bg-card border-accent/60 grid flex-1 grid-cols-2 content-center gap-x-4 gap-y-2 rounded-2xl border-2 px-4 py-3"
    data-testid="console-lamps"
  >
    <li
      v-for="{ meter, state } in lamps"
      :key="meter.key"
      class="flex items-center gap-2 text-base font-extrabold"
      :class="state === 'repair' || state === 'off' ? 'text-muted-foreground' : ''"
      :data-testid="`lamp-${meter.key}`"
      :data-state="state"
      :title="`${METER_LABELS[meter.key]}: ${STATE_TEXT[state]}`"
    >
      <span
        class="border-background flex size-6 shrink-0 items-center justify-center rounded-full border-2 text-sm font-black"
        :class="CLASSES[state]"
        aria-hidden="true"
      >
        {{ SYMBOLS[state] }}
      </span>
      <span>{{ METER_LABELS[meter.key] }}</span>
      <span class="sr-only">: {{ STATE_TEXT[state] }}</span>
    </li>
  </ul>
</template>

<style scoped>
@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.3;
  }
}
.blink {
  animation: blink 1.1s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .blink {
    animation: none;
  }
}
</style>
