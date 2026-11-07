<script setup lang="ts">
/**
 * A guardian on #2: offline grey with only the symbol of its element; online in the element color, with its name
 * once revealed (`name` is null until `revealed_at`).
 */
import { computed } from 'vue'

import type { Guardian } from '@/types'

import { ELEMENT_COLORS, ELEMENT_GUARDIAN, ELEMENT_LABELS } from './consoleDisplay'

const props = withDefaults(defineProps<{ guardian: Guardian; size?: number }>(), { size: 72 })

const online = computed(() => props.guardian.status === 'online')
const color = computed(() => (online.value ? ELEMENT_COLORS[props.guardian.element] : 'var(--muted-foreground)'))
const label = computed(() => `${ELEMENT_GUARDIAN[props.guardian.element]}, ${online.value ? 'online' : 'offline'}`)
const title = computed(() => props.guardian.name ?? ELEMENT_LABELS[props.guardian.element])

/** The symbol of the element in the small medallion at the bottom right (24×24 around 62,62). */
const SYMBOLS: Record<Guardian['element'], string> = {
  wind: 'M55 59h10a3 3 0 1 0-3-3M55 64h12a3 3 0 1 1-3 3',
  ice: 'M62 54v16M55 58l14 8M69 58l-14 8',
  water: 'M62 54c4 5 6 8 6 10a6 6 0 0 1-12 0c0-2 2-5 6-10z',
  fire: 'M62 70c-4 0-6-3-6-6 0-4 4-6 4-10 3 2 4 4 4 6 1-1 2-2 2-3 2 2 2 4 2 7 0 3-2 6-6 6z',
}
</script>

<template>
  <div class="flex items-center gap-3" :data-testid="`guardian-${guardian.element}`" :data-status="guardian.status">
    <svg :width="size" :height="size" viewBox="0 0 78 78" role="img" :aria-label="label" class="shrink-0">
      <circle
        cx="39"
        cy="39"
        r="36"
        :class="online ? 'fill-card' : 'fill-muted'"
        :style="{ stroke: color }"
        stroke-width="3"
      />
      <circle cx="39" cy="33" r="15" :style="{ fill: color }" :opacity="online ? 1 : 0.6" />
      <path d="M14 66a25 18 0 0 1 50 0" :style="{ fill: color }" :opacity="online ? 1 : 0.6" />
      <circle cx="62" cy="62" r="13" class="fill-card" :style="{ stroke: color }" stroke-width="2.5" />
      <path
        :d="SYMBOLS[guardian.element]"
        fill="none"
        :style="{ stroke: color }"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </svg>
    <div class="min-w-0">
      <div class="truncate text-lg font-extrabold" :class="online ? 'text-foreground' : 'text-muted-foreground'">
        {{ title }}
      </div>
      <div class="text-muted-foreground text-base">{{ online ? '● online' : '○ offline' }}</div>
    </div>
  </div>
</template>
