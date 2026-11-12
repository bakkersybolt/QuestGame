<script setup lang="ts">
/**
 * The timeline of #7 per minute: stacked bars with the seconds still, walking and running, and below it a line with
 * the outdoor score (0-1; from 0.5 the minute counts as outside). Two charts on the same minute axis instead of one
 * with two y-axes. The numbers are also in a table for screen readers, so the chart is never the only way to read
 * them.
 */
import { VisAxis, VisLine, VisStackedBar, VisXYContainer } from '@unovis/vue'
import { computed } from 'vue'

import {
  ChartContainer,
  ChartCrosshair,
  ChartTooltip,
  ChartTooltipContent,
  componentToString,
} from '@/components/ui/chart'
import type { ChartConfig } from '@/components/ui/chart'
import type { TimelineMinute } from '@/types'

import { OUTDOOR_THRESHOLD, formatScore, isOutdoor } from './outingDisplay'

const props = defineProps<{ timeline: TimelineMinute[] }>()

/** Still = ice and running = fire, as their quest types; walking stays neutral. */
const activityConfig = {
  s: { label: 'Stil', color: 'var(--element-ice)' },
  w: { label: 'Lopen', color: 'var(--muted-foreground)' },
  r: { label: 'Rennen', color: 'var(--element-fire)' },
} satisfies ChartConfig
const scoreConfig = {
  score: { label: 'Buiten-score', color: 'var(--highlight)' },
} satisfies ChartConfig

const KEYS = ['s', 'w', 'r'] as const
const COLORS = KEYS.map((key) => activityConfig[key].color)

const x = (d: TimelineMinute) => d.minute
const yActivity = KEYS.map((key) => (d: TimelineMinute) => d.activity[key])
const barColor = (_: TimelineMinute, index: number) => COLORS[index] ?? COLORS[0]
const yScore = (d: TimelineMinute) => d.outdoor_score

const outdoorMinutes = computed(() => props.timeline.filter((m) => isOutdoor(m.outdoor_score)).length)

const tickMinute = (t: number | Date) => `${Number(t)}`
const tickSeconds = (v: number | Date) => `${Number(v)} s`
const tickScore = (v: number | Date) => formatScore(Number(v))
const minuteLabel = (t: number | Date) => `Minuut ${Number(t) + 1}`
const activityTooltip = componentToString(activityConfig, ChartTooltipContent, { labelFormatter: minuteLabel })
const scoreTooltip = componentToString(scoreConfig, ChartTooltipContent, { labelFormatter: minuteLabel })
</script>

<template>
  <figure
    class="flex flex-col gap-3"
    data-testid="outing-timeline"
    :data-minutes="timeline.length"
    :data-outdoor-minutes="outdoorMinutes"
  >
    <figcaption class="text-muted-foreground flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      <span v-for="key in KEYS" :key="key" class="inline-flex items-center gap-1.5">
        <span class="size-3 rounded-sm" :style="{ background: activityConfig[key].color }" aria-hidden="true" />
        {{ activityConfig[key].label }}
      </span>
      <span class="inline-flex items-center gap-1.5">
        <span class="h-0.5 w-4 rounded" :style="{ background: scoreConfig.score.color }" aria-hidden="true" />
        Buiten-score (vanaf {{ formatScore(OUTDOOR_THRESHOLD) }} = buiten)
      </span>
    </figcaption>

    <div aria-hidden="true">
      <p class="text-muted-foreground mb-1 text-xs font-medium">Seconden per minuut</p>
      <ChartContainer :config="activityConfig" class="aspect-auto h-48">
        <VisXYContainer :data="timeline" :y-domain="[0, 60]" :margin="{ left: 4, right: 8 }" :duration="0">
          <VisStackedBar :x="x" :y="yActivity" :color="barColor" :rounded-corners="2" :bar-padding="0.15" />
          <VisAxis
            type="x"
            :tick-format="tickMinute"
            :tick-line="false"
            :domain-line="false"
            :grid-line="false"
            label="Minuut"
          />
          <VisAxis type="y" :num-ticks="3" :tick-format="tickSeconds" :tick-line="false" :domain-line="false" />
          <ChartTooltip />
          <ChartCrosshair :template="activityTooltip" :color="COLORS" />
        </VisXYContainer>
      </ChartContainer>

      <p class="text-muted-foreground mt-3 mb-1 text-xs font-medium">Buiten-score</p>
      <ChartContainer :config="scoreConfig" class="aspect-auto h-24">
        <VisXYContainer :data="timeline" :y-domain="[0, 1]" :margin="{ left: 4, right: 8 }" :duration="0">
          <VisLine :x="x" :y="yScore" :color="scoreConfig.score.color" :line-width="2" />
          <VisAxis type="x" :tick-format="tickMinute" :tick-line="false" :domain-line="false" :grid-line="false" />
          <VisAxis
            type="y"
            :tick-values="[0, OUTDOOR_THRESHOLD, 1]"
            :tick-format="tickScore"
            :tick-line="false"
            :domain-line="false"
          />
          <ChartTooltip />
          <ChartCrosshair :template="scoreTooltip" :color="scoreConfig.score.color" />
        </VisXYContainer>
      </ChartContainer>
    </div>

    <table class="sr-only" data-testid="outing-timeline-table">
      <caption>
        Tijdlijn per minuut
      </caption>
      <thead>
        <tr>
          <th scope="col">Minuut</th>
          <th scope="col">Stil (s)</th>
          <th scope="col">Lopen (s)</th>
          <th scope="col">Rennen (s)</th>
          <th scope="col">Buiten-score</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in timeline" :key="row.minute" :data-testid="`timeline-minute-${row.minute}`">
          <td>{{ row.minute + 1 }}</td>
          <td>{{ row.activity.s }}</td>
          <td>{{ row.activity.w }}</td>
          <td>{{ row.activity.r }}</td>
          <td>{{ formatScore(row.outdoor_score) }} ({{ isOutdoor(row.outdoor_score) ? 'buiten' : 'binnen' }})</td>
        </tr>
      </tbody>
    </table>
  </figure>
</template>
