<script setup lang="ts">
/**
 * The six lamps on #2 (connection, movement, location, light, microphone, camera), built-in lamps with a metal ring
 * (sketch 3b): gold ✓ when it works, amber and flashing ~ for a weak connection, dark – when off, dark ✕ when it
 * needs a repair.
 */
import { computed } from 'vue'

import type { Meter } from '@/types'

import { METER_LABELS, isDialKey, lampState, type LampState } from './consoleDisplay'

const props = defineProps<{ meters: Meter[] }>()

const lamps = computed(() =>
  props.meters.filter((m) => !isDialKey(m.key)).map((m) => ({ meter: m, state: lampState(m) })),
)

const SYMBOLS: Record<LampState, string> = { ok: '✓', alert: '~', off: '–', repair: '✕' }
const STATE_TEXT: Record<LampState, string> = {
  ok: 'werkt',
  alert: 'zwak',
  off: 'uit',
  repair: 'moet gerepareerd worden',
}
const CLASSES: Record<LampState, string> = {
  ok: 'panel-lamp-gold',
  alert: 'panel-lamp-amber panel-flash',
  off: '',
  repair: '',
}
</script>

<template>
  <ul class="grid grid-cols-3 content-center justify-items-center gap-x-3 gap-y-4" data-testid="console-lamps">
    <li
      v-for="{ meter, state } in lamps"
      :key="meter.key"
      class="flex flex-col items-center gap-2"
      :data-testid="`lamp-${meter.key}`"
      :data-state="state"
      :title="`${METER_LABELS[meter.key]}: ${STATE_TEXT[state]}`"
    >
      <span class="panel-lamp" :class="CLASSES[state]" aria-hidden="true" />
      <span class="panel-label text-base" :class="{ 'panel-label-muted': state === 'repair' || state === 'off' }">
        {{ METER_LABELS[meter.key] }} {{ SYMBOLS[state] }}
      </span>
      <span class="sr-only">: {{ STATE_TEXT[state] }}</span>
    </li>
  </ul>
</template>
