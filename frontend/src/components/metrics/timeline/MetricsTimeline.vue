<script setup lang="ts">
/**
 * #12 Metingen, the timeline (sprint 6b, track D): lanes Sensoren/Afgeleid/Spel on one time axis (ECharts, SVG,
 * only the parts that are used), lanes to open and close, and the column Hierna. A click on an outing emits
 * `open-outing` (the view goes to #7). The trial calculation of the tab Instellingen shows as a dashed line.
 */
import { useMutationObserver } from '@vueuse/core'
import { LineChart, ScatterChart } from 'echarts/charts'
import {
  AxisPointerComponent,
  GridComponent,
  MarkAreaComponent,
  MarkLineComponent,
  MarkPointComponent,
  TitleComponent,
  TooltipComponent,
} from 'echarts/components'
import { use } from 'echarts/core'
import { SVGRenderer } from 'echarts/renderers'
import { computed, ref } from 'vue'
import VChart from 'vue-echarts'

import { cn } from '@/lib/utils'
import type { GameSettingsPreview, Timeline } from '@/types'

import { LAYER_LABELS, buildLanes, type Lane, type LaneLayer } from './timelineModel'
import { buildTimelineOption, outingIdFromName, readTimelineColors, timelineHeight } from './timelineOption'
import UpcomingColumn from './UpcomingColumn.vue'

use([
  LineChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  AxisPointerComponent,
  MarkAreaComponent,
  MarkLineComponent,
  MarkPointComponent,
  TitleComponent,
  SVGRenderer,
])

const props = defineProps<{
  timeline: Timeline
  now: number
  isCollapsed: (lane: Lane) => boolean
  preview?: GameSettingsPreview | null
}>()
const emit = defineEmits<{ 'toggle-lane': [lane: Lane]; 'open-outing': [id: number] }>()

const colors = ref(readTimelineColors())
// The theme switch changes the class on <html>: read the tokens again.
useMutationObserver(
  typeof document === 'undefined' ? null : document.documentElement,
  () => (colors.value = readTimelineColors()),
  { attributes: true, attributeFilter: ['class'] },
)

const lanes = computed(() => buildLanes(props.timeline))
const openLanes = computed(() => lanes.value.filter((lane) => !props.isCollapsed(lane)))
const layers = computed(() => {
  const groups: Array<{ layer: LaneLayer; lanes: Lane[] }> = []
  for (const lane of lanes.value) {
    const group = groups[groups.length - 1]
    if (group?.layer === lane.layer) group.lanes.push(lane)
    else groups.push({ layer: lane.layer, lanes: [lane] })
  }
  return groups
})

const option = computed(() =>
  buildTimelineOption({
    timeline: props.timeline,
    lanes: openLanes.value,
    now: props.now,
    colors: colors.value,
    preview: props.preview ?? null,
  }),
)
const height = computed(() => timelineHeight(openLanes.value))

function onClick(params: { componentType?: string; name?: unknown }): void {
  if (params.componentType !== 'markArea') return
  const id = outingIdFromName(params.name)
  if (id !== null) emit('open-outing', id)
}

const legend = [
  { label: 'Stil', class: 'bg-muted' },
  { label: 'Lopen', class: 'bg-element-ice' },
  { label: 'Rennen', class: 'bg-element-water' },
  { label: 'Rondje buiten', class: 'bg-element-nature/40 border border-element-nature' },
  { label: 'Weer of drempel', class: 'h-0 rounded-none border-t-2 border-dashed border-warning' },
  { label: 'Gehaald', class: 'bg-success' },
  { label: 'Open', class: 'bg-element-ice' },
  { label: 'Verhaalmoment', class: 'bg-element-wind w-2.5 rounded-full' },
]

/** For tests (the chart is SVG): `<id>:<status>:v<settings_version>` per outing, the energy after every change. */
const outingsAttr = computed(() =>
  props.timeline.derived.outings.map((o) => `${o.id}:${o.status}:v${o.settings_version ?? '-'}`).join(','),
)
const energyAttr = computed(() =>
  props.timeline.game.events
    .filter((e) => e.kind === 'energy_changed' && e.energy_after !== null)
    .map((e) => e.energy_after)
    .join(','),
)
</script>

<template>
  <div class="flex flex-col gap-3" data-testid="metrics-timeline">
    <div class="flex flex-wrap gap-x-4 gap-y-1 text-xs" aria-label="Legenda">
      <span v-for="item in legend" :key="item.label" class="inline-flex items-center gap-1.5">
        <i :class="cn('inline-block h-2.5 w-3.5 rounded-sm', item.class)" aria-hidden="true" />{{ item.label }}
      </span>
      <span v-if="preview" class="inline-flex items-center gap-1.5" data-testid="timeline-preview-legend">
        <i class="border-warning inline-block h-0 w-3.5 border-t-2 border-dashed" aria-hidden="true" />Proefberekening
      </span>
    </div>

    <details class="text-sm" data-testid="lane-toggles">
      <summary class="text-primary-ink cursor-pointer font-semibold">Banen kiezen</summary>
      <div class="mt-2 flex flex-col gap-2">
        <div v-for="group in layers" :key="group.layer" class="flex flex-wrap items-center gap-1.5">
          <span class="text-muted-foreground w-20 text-xs font-bold uppercase">{{ LAYER_LABELS[group.layer] }}</span>
          <button
            v-for="lane in group.lanes"
            :key="lane.key"
            type="button"
            :aria-pressed="!isCollapsed(lane)"
            :class="
              cn(
                'rounded-full border-2 px-2.5 py-0.5 text-xs font-semibold',
                isCollapsed(lane) ? 'text-muted-foreground' : 'bg-accent text-accent-foreground border-accent',
              )
            "
            :data-testid="`lane-toggle-${lane.key}`"
            @click="emit('toggle-lane', lane)"
          >
            {{ lane.label }}
          </button>
        </div>
      </div>
    </details>

    <div class="flex flex-col gap-4 lg:flex-row">
      <div class="min-w-0 flex-1 overflow-x-auto">
        <!-- Below 640 px the lanes keep a readable width and scroll sideways -->
        <div class="min-w-[640px]">
          <VChart
            :option="option"
            :style="{ height: `${height}px` }"
            autoresize
            data-testid="timeline-chart"
            :data-lanes="openLanes.map((l) => l.key).join(',')"
            :data-outings="outingsAttr"
            :data-runs="timeline.derived.runs.filter((r) => r.counts).length"
            :data-energy="energyAttr"
            @click="onClick"
          />
        </div>
      </div>
      <UpcomingColumn class="lg:w-56" :quests="timeline.upcoming" />
    </div>
  </div>
</template>
