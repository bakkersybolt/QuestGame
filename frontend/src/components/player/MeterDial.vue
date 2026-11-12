<script setup lang="ts">
/**
 * One of the three round meters on #2 and #11 (temperature, compass, battery), as a real dial with a cream face
 * (panel style, sketch 3b). A meter that needs a repair has its needle at rest, shows "– –" and gets a red DEFECT tag
 * ("Moet gerepareerd worden"). In sprint 5 only the battery works (last
 * `battery_pct`); temperature and compass get real values later.
 */
import { computed } from 'vue'

import type { Meter } from '@/types'

import { METER_LABELS, type DialKey } from './consoleDisplay'

const props = withDefaults(defineProps<{ meter: Meter & { key: DialKey }; size?: number }>(), { size: 104 })

const working = computed(() => props.meter.state === 'working')
const numeric = computed(() => (typeof props.meter.value === 'number' ? Math.round(props.meter.value) : null))
const label = computed(() => METER_LABELS[props.meter.key])

const ariaLabel = computed(() => {
  if (!working.value) return `${label.value}, werkt nog niet`
  if (props.meter.key === 'battery' && numeric.value !== null) return `${label.value}, ${numeric.value} procent`
  if (props.meter.key === 'temperature' && numeric.value !== null) return `${label.value}, ${numeric.value} graden`
  return label.value
})

/** Battery needle: 0% left to 100% right (−120° to +120°). */
const batteryAngle = computed(() =>
  !working.value || numeric.value === null ? -120 : -120 + (Math.min(100, Math.max(0, numeric.value)) / 100) * 240,
)
/** The DEFECT tag leans a little, a different way per meter. */
const tilt = computed(() => (props.meter.key === 'compass' ? -6 : 8))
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
    class="relative flex flex-col items-center gap-1.5"
    :data-testid="`meter-${meter.key}`"
    :data-state="meter.state"
  >
    <div class="panel-dial" :style="{ width: `${size}px`, height: `${size}px` }">
      <div class="panel-dial-face">
        <svg class="size-full" viewBox="0 0 90 90" role="img" :aria-label="ariaLabel">
          <template v-if="meter.key === 'compass'">
            <circle cx="45" cy="45" r="32" fill="none" stroke-width="2" :style="{ stroke: 'var(--panel-ink)' }" />
            <path d="M45 13v7M45 70v7M13 45h7M70 45h7" stroke-width="3" :style="{ stroke: 'var(--panel-ink)' }" />
            <text
              x="45"
              y="30"
              text-anchor="middle"
              font-weight="800"
              font-size="13"
              :style="{ 'font-family': 'var(--panel-font-label)', fill: 'var(--panel-defect)' }"
            >
              N
            </text>
            <g :transform="`rotate(${compassAngle} 45 45)`">
              <path
                d="M45 24 L50 45 L45 66 L40 45z"
                stroke-width="1.5"
                :style="{
                  stroke: 'var(--panel-ink)',
                  fill: working ? 'var(--panel-key-lo)' : 'var(--panel-metal-edge)',
                }"
              />
              <path v-if="working" d="M45 24 L50 45 L40 45z" :style="{ fill: 'var(--panel-defect)' }" />
            </g>
            <circle cx="45" cy="45" r="3.5" :style="{ fill: 'var(--panel-ink)' }" />
          </template>
          <template v-else>
            <path d="M18 62 A32 32 0 1 1 72 62" fill="none" stroke-width="2" :style="{ stroke: 'var(--panel-ink)' }" />
            <template v-if="meter.key === 'temperature'">
              <path
                d="M18 62 A32 32 0 0 1 16 38"
                fill="none"
                stroke-width="5"
                :style="{ stroke: 'var(--element-ice)' }"
              />
              <path
                d="M74 38 A32 32 0 0 1 72 62"
                fill="none"
                stroke-width="5"
                :style="{ stroke: 'var(--panel-defect)' }"
              />
            </template>
            <path
              v-else
              d="M18 62 A32 32 0 0 1 22 26"
              fill="none"
              stroke-width="5"
              :style="{ stroke: 'var(--panel-defect)' }"
            />
            <path
              d="M45 46 L45 22"
              :transform="`rotate(${meter.key === 'temperature' ? needleAngle : batteryAngle} 45 46)`"
              stroke-width="3"
              stroke-linecap="round"
              :style="{ stroke: working ? 'var(--panel-key-base)' : 'var(--panel-metal-edge)' }"
            />
            <circle cx="45" cy="46" r="4" :style="{ fill: 'var(--panel-ink)' }" />
            <text
              x="45"
              y="77"
              text-anchor="middle"
              font-size="12"
              :style="{
                'font-family': 'var(--panel-font-screen)',
                fill: working ? 'var(--panel-key-base)' : 'var(--panel-ink-muted)',
              }"
            >
              {{
                meter.key === 'temperature'
                  ? working && numeric !== null
                    ? `${numeric} °C`
                    : '– – °C'
                  : working && numeric !== null
                    ? `${numeric}%`
                    : '– –'
              }}
            </text>
          </template>
        </svg>
      </div>
    </div>
    <div class="panel-label text-base">{{ label }}</div>
    <span
      v-if="!working"
      title="Moet gerepareerd worden"
      class="panel-defect -top-1 -right-3"
      :style="{ transform: `rotate(${tilt}deg)` }"
      data-testid="meter-repair"
    >
      DEFECT<span class="sr-only">: moet gerepareerd worden</span>
    </span>
  </div>
</template>
