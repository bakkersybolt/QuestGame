<script setup lang="ts">
/**
 * One small line chart of a live measurement (heap, PSRAM, RSSI or chip temperature) over the last 60 s.
 * One series per chart (small multiples), so no legend: the title names the measurement. The latest value is also
 * shown as text, so the chart is never the only way to read it.
 */
import { VisAxis, VisLine, VisXYContainer } from '@unovis/vue'
import { computed } from 'vue'

import {
  ChartContainer,
  ChartCrosshair,
  ChartTooltip,
  ChartTooltipContent,
  componentToString,
} from '@/components/ui/chart'
import type { ChartConfig } from '@/components/ui/chart'

export interface LivePoint {
  /** Seconds of uptime of the controller. */
  t: number
  v: number
}

const props = defineProps<{
  /** Key of the measurement, used in test ids. */
  metric: string
  label: string
  unit: string
  points: LivePoint[]
  /** Uptime in seconds of the newest message; the x-axis runs from 60 s before it to it. */
  latest: number
  /** Window width in seconds. */
  window: number
}>()

const config = {
  v: { label: props.label, color: 'var(--highlight)' },
} satisfies ChartConfig

const lastValue = computed(() => props.points[props.points.length - 1]?.v)
const xDomain = computed<[number, number]>(() => [props.latest - props.window, props.latest])

function format(value: number): string {
  return value.toLocaleString('nl-NL', { maximumFractionDigits: 1 })
}

const x = (d: LivePoint) => d.t
const y = (d: LivePoint) => d.v
const tickX = (t: number | Date) => `${Math.round(Number(t) - props.latest)} s`
const tickY = (v: number | Date) => format(Number(v))
const tooltip = componentToString(config, ChartTooltipContent, {
  labelFormatter: (t: number | Date) => `${format(Number(t) - props.latest)} s`,
})
</script>

<template>
  <figure
    class="bg-muted/50 flex flex-col gap-2 rounded-lg p-3"
    :data-testid="`live-chart-${metric}`"
    :data-points="points.length"
  >
    <figcaption class="flex items-baseline justify-between gap-2">
      <span class="text-muted-foreground text-xs font-medium">{{ label }}</span>
      <span class="text-lg font-semibold tabular-nums" :data-testid="`live-value-${metric}`">
        <template v-if="lastValue !== undefined">{{ format(lastValue) }} {{ unit }}</template>
        <template v-else>–</template>
      </span>
    </figcaption>
    <ChartContainer :config="config" class="aspect-auto h-28">
      <VisXYContainer :data="points" :x-domain="xDomain" :margin="{ left: 4, right: 8 }" :duration="0">
        <VisLine :x="x" :y="y" :color="config.v.color" :line-width="2" />
        <VisAxis
          type="x"
          :num-ticks="4"
          :tick-format="tickX"
          :tick-line="false"
          :domain-line="false"
          :grid-line="false"
        />
        <VisAxis type="y" :num-ticks="3" :tick-format="tickY" :tick-line="false" :domain-line="false" />
        <ChartTooltip />
        <ChartCrosshair :template="tooltip" :color="config.v.color" />
      </VisXYContainer>
    </ChartContainer>
  </figure>
</template>
