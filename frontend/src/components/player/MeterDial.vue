<script setup lang="ts">
/**
 * One of the three round meters on #2 (temperature, compass, battery). A meter that needs a repair is greyed out,
 * shows "– –" and gets a small wrench ("Moet gerepareerd worden"). In sprint 5 only the battery works (last
 * `battery_pct`); temperature and compass get real values later.
 */
import { Wrench } from '@lucide/vue'
import { computed } from 'vue'

import type { Meter } from '@/types'

import { METER_LABELS, type DialKey } from './consoleDisplay'

const props = defineProps<{ meter: Meter & { key: DialKey } }>()

const working = computed(() => props.meter.state === 'working')
const numeric = computed(() => (typeof props.meter.value === 'number' ? Math.round(props.meter.value) : null))
const label = computed(() => METER_LABELS[props.meter.key])

const ariaLabel = computed(() => {
  if (!working.value) return `${label.value}, werkt nog niet`
  if (props.meter.key === 'battery' && numeric.value !== null) return `${label.value}, ${numeric.value} procent`
  if (props.meter.key === 'temperature' && numeric.value !== null) return `${label.value}, ${numeric.value} graden`
  return label.value
})

/** Battery: 0 to 3 bars. */
const bars = computed(() => (numeric.value === null ? 0 : Math.min(3, Math.round((numeric.value / 100) * 3))))
/** Temperature needle: −10 °C left to 40 °C right (−120° to +120°). */
const needleAngle = computed(() => {
  if (!working.value || numeric.value === null) return -120
  const clamped = Math.min(40, Math.max(-10, numeric.value))
  return -120 + ((clamped + 10) / 50) * 240
})
const compassAngle = computed(() => (working.value && numeric.value !== null ? numeric.value : 118))
</script>

<template>
  <div
    class="bg-card border-accent/60 relative flex w-28 flex-col items-center gap-1 rounded-2xl border-2 p-2"
    :data-testid="`meter-${meter.key}`"
    :data-state="meter.state"
  >
    <svg width="76" height="76" viewBox="0 0 76 76" role="img" :aria-label="ariaLabel">
      <circle cx="38" cy="38" r="34" class="fill-background stroke-accent" stroke-width="3" />
      <template v-if="meter.key === 'temperature'">
        <path d="M14 50 A26 26 0 1 1 62 50" fill="none" class="stroke-muted" stroke-width="6" stroke-linecap="round" />
        <path
          d="M14 50 A26 26 0 0 1 16 28"
          fill="none"
          class="stroke-element-ice"
          stroke-width="6"
          stroke-linecap="round"
          :opacity="working ? 1 : 0.35"
        />
        <path
          d="M60 28 A26 26 0 0 1 62 50"
          fill="none"
          class="stroke-primary"
          stroke-width="6"
          stroke-linecap="round"
          :opacity="working ? 1 : 0.35"
        />
        <path
          d="M38 40 L38 18"
          :transform="`rotate(${needleAngle} 38 40)`"
          :class="working ? 'stroke-foreground' : 'stroke-muted-foreground'"
          stroke-width="3"
          stroke-linecap="round"
        />
        <circle cx="38" cy="40" r="4" class="fill-accent" />
        <text
          x="38"
          y="66"
          text-anchor="middle"
          font-weight="900"
          font-size="12"
          :class="working ? 'fill-foreground' : 'fill-muted-foreground'"
        >
          {{ working && numeric !== null ? `${numeric} °C` : '– – °C' }}
        </text>
      </template>
      <template v-else-if="meter.key === 'compass'">
        <circle cx="38" cy="38" r="25" fill="none" class="stroke-muted" stroke-width="2" />
        <path d="M38 8v6M38 62v6M8 38h6M62 38h6" class="stroke-accent/60" stroke-width="3" stroke-linecap="round" />
        <text x="38" y="24" text-anchor="middle" font-weight="900" font-size="11" class="fill-muted-foreground">N</text>
        <g :transform="`rotate(${compassAngle} 38 38)`">
          <path
            d="M38 20 L43 38 L38 56 L33 38z"
            :class="working ? 'fill-foreground' : 'fill-muted-foreground'"
            class="stroke-background"
            stroke-width="1.5"
          />
          <path v-if="working" d="M38 20 L43 38 L33 38z" class="fill-primary" />
        </g>
        <circle cx="38" cy="38" r="3" class="fill-accent" />
      </template>
      <template v-else>
        <rect x="20" y="24" width="32" height="22" rx="4" fill="none" class="stroke-accent" stroke-width="3" />
        <rect x="52" y="30" width="4" height="10" rx="1.5" class="fill-accent" />
        <rect
          v-for="i in 3"
          :key="i"
          :x="16 + i * 8"
          y="28"
          width="6"
          height="14"
          rx="1.5"
          :class="i <= bars ? 'fill-accent' : 'fill-muted'"
        />
        <text
          x="38"
          y="62"
          text-anchor="middle"
          font-weight="900"
          font-size="13"
          :class="working ? 'fill-foreground' : 'fill-muted-foreground'"
        >
          {{ working && numeric !== null ? `${numeric}%` : '– –' }}
        </text>
      </template>
    </svg>
    <div class="text-muted-foreground text-sm font-extrabold">{{ label }}</div>
    <span
      v-if="!working"
      title="Moet gerepareerd worden"
      class="bg-card border-accent/60 absolute -top-2.5 -right-2.5 flex size-8 items-center justify-center rounded-full border-2"
      data-testid="meter-repair"
    >
      <Wrench class="text-highlight size-4" role="img" aria-label="Moet gerepareerd worden" />
    </span>
  </div>
</template>
