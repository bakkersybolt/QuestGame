<script setup lang="ts">
/**
 * The communicator as a drawing (#10, `/start`): the head glows in the color of its `mode`, like the led ring of
 * the real device (track E): `unlinked` red and blinking (± 1.1 s), `low_energy` calm grey with a thin gold rim,
 * `connected` soft white. Colors come from the theme tokens.
 */
import { computed } from 'vue'

import type { DeviceMode } from '@/types'

const props = withDefaults(defineProps<{ mode: DeviceMode; size?: number }>(), { size: 190 })

const LABELS: Record<DeviceMode, string> = {
  unlinked: 'De communicator, de kop knippert rood',
  low_energy: 'De communicator, de kop gloeit rustig grijs',
  connected: 'De communicator, de kop gloeit zacht wit',
}

const headClass = computed(() => {
  if (props.mode === 'unlinked') return 'fill-primary'
  if (props.mode === 'low_energy') return 'fill-muted-foreground stroke-accent'
  return 'fill-foreground'
})
const haloColor = computed(() => {
  if (props.mode === 'unlinked') return 'var(--primary)'
  if (props.mode === 'low_energy') return 'var(--muted-foreground)'
  return 'var(--foreground)'
})
const blinking = computed(() => props.mode === 'unlinked')
</script>

<template>
  <svg
    :width="size"
    :height="size * 2"
    viewBox="-70 -40 140 280"
    role="img"
    :aria-label="LABELS[mode]"
    :data-mode="mode"
    data-testid="communicator-figure"
  >
    <defs>
      <radialGradient :id="`halo-${mode}`" cx="50%" cy="50%" r="50%">
        <stop offset="0" :style="{ stopColor: haloColor, stopOpacity: mode === 'unlinked' ? 0.8 : 0.35 }" />
        <stop offset="1" :style="{ stopColor: haloColor, stopOpacity: 0 }" />
      </radialGradient>
    </defs>
    <circle :class="{ blink: blinking }" cx="0" cy="24" r="66" :fill="`url(#halo-${mode})`" />
    <!-- neck and antenna -->
    <path d="M-22 44 L22 44 L18 84 L-18 84z" class="fill-muted stroke-background" stroke-width="2.5" />
    <path
      d="M-12 56 h8 M-12 62 h8 M-12 68 h8 M4 56 h8 M4 62 h8 M4 68 h8"
      class="stroke-background"
      stroke-width="1.6"
    />
    <!-- body with the thumb button and four light windows -->
    <rect x="-21" y="82" width="42" height="102" rx="9" class="fill-muted stroke-background" stroke-width="2.5" />
    <circle cx="0" cy="96" r="7" class="fill-accent stroke-background" stroke-width="2" />
    <rect
      v-for="y in [110, 127, 144, 161]"
      :key="y"
      x="-8"
      :y="y"
      width="16"
      height="12"
      rx="3"
      class="fill-muted-foreground/60 stroke-background"
      stroke-width="2"
    />
    <!-- the screw cap at the bottom -->
    <rect x="-20" y="182" width="40" height="23" rx="6" class="fill-accent stroke-background" stroke-width="2.5" />
    <path
      d="M-12 186 v15 M-6 186 v15 M0 186 v15 M6 186 v15 M12 186 v15"
      class="stroke-background/50"
      stroke-width="1.5"
    />
    <!-- the head -->
    <rect
      :class="[headClass, { blink: blinking }]"
      x="-24"
      y="2"
      width="48"
      height="44"
      rx="12"
      stroke-width="2.5"
      data-testid="communicator-head"
    />
    <rect x="-24" y="0" width="48" height="9" rx="4" class="fill-muted stroke-background" stroke-width="2.5" />
    <rect x="-24" y="42" width="48" height="5" rx="2" class="fill-accent stroke-background" stroke-width="2" />
  </svg>
</template>

<style scoped>
@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.25;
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
