<script setup lang="ts">
/**
 * A guardian on #2 in a round porthole (panel style, sketch 3b): offline dark glass; online a lit porthole with the
 * portrait in the element color, with its name once revealed (`name` is null until `revealed_at`).
 */
import { computed } from 'vue'

import type { Guardian } from '@/types'

import { ELEMENT_COLORS, ELEMENT_GUARDIAN, ELEMENT_LABELS } from './consoleDisplay'

const props = withDefaults(defineProps<{ guardian: Guardian; size?: number }>(), { size: 72 })

const online = computed(() => props.guardian.status === 'online')
const color = computed(() => ELEMENT_COLORS[props.guardian.element])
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
    <div class="panel-bezel shrink-0 rounded-full p-1.5" :style="{ width: `${size}px`, height: `${size}px` }">
      <div
        class="panel-glass size-full rounded-full"
        :class="{ 'panel-porthole-online': online }"
        role="img"
        :aria-label="label"
      >
        <svg v-if="online" class="size-full" viewBox="0 0 78 78" aria-hidden="true">
          <path d="M14 76a25 18 0 0 1 50 0" :style="{ fill: color }" />
          <circle cx="39" cy="38" r="15" :style="{ fill: color }" opacity="0.85" />
          <path
            :d="SYMBOLS[guardian.element]"
            transform="translate(-23 -2)"
            fill="none"
            :style="{ stroke: color }"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </div>
    </div>
    <div class="min-w-0">
      <div class="panel-label truncate text-2xl leading-tight" :class="{ 'panel-label-muted': !online }">
        {{ title }}
      </div>
      <div class="panel-mono panel-label-muted text-base">
        {{ online ? '● online' : '○ offline' }}
      </div>
    </div>
  </div>
</template>
