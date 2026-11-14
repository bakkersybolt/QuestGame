<script setup lang="ts">
/**
 * #12 Metingen (`/metingen`, admin; sprint 6b): the tiles "Nu" and the timeline in the tab Tijdlijn, the game
 * settings in the tab Instellingen (`?tab=instellingen`, `GameSettingsPanel` of track E). The trial calculation
 * of the panel (`preview`, null = cleared) shows as a dashed line in the timeline. Live via `/devices/stream`.
 */
import { ChevronLeft, ChevronRight, RefreshCw } from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import NowTiles from '@/components/metrics/now/NowTiles.vue'
import GameSettingsPanel from '@/components/metrics/settings/GameSettingsPanel.vue'
import MetricsTimeline from '@/components/metrics/timeline/MetricsTimeline.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { PERIOD_LABELS, dateInputValue, useMetricsTimeline, type PeriodPreset } from '@/composables/useMetricsTimeline'
import type { GameSettingsPreview } from '@/types'

const route = useRoute()
const router = useRouter()

const tab = computed<string>({
  get: () => (route.query.tab === 'instellingen' ? 'instellingen' : 'tijdlijn'),
  set: (value) => {
    void router.replace({ query: { ...route.query, tab: value === 'instellingen' ? 'instellingen' : undefined } })
  },
})

const {
  now,
  preset,
  range,
  canGoNext,
  tiles,
  timeline,
  loading,
  loadError,
  tilesError,
  socketStatus,
  isCollapsed,
  load,
  choose,
  shift,
  chooseDate,
  toggleLane,
  openLane,
} = useMetricsTimeline()

const preview = ref<GameSettingsPreview | null>(null)
function onPreview(value: GameSettingsPreview | null): void {
  preview.value = value
}

const presets = Object.keys(PERIOD_LABELS) as PeriodPreset[]
const isEmpty = computed(() => {
  const t = timeline.value
  return !!t && t.sensors.length === 0 && t.game.events.length === 0 && t.derived.outings.length === 0
})
const dateValue = computed(() => dateInputValue(new Date(range.value.to.getTime() - 1)))
const rangeLabel = computed(() => {
  const format = new Intl.DateTimeFormat('nl-NL', {
    timeZone: 'Europe/Amsterdam',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
  return `${format.format(range.value.from)} – ${format.format(range.value.to)}`
})

const timelineSection = ref<HTMLElement | null>(null)
async function selectLane(key: string): Promise<void> {
  tab.value = 'tijdlijn'
  openLane(key)
  await nextTick()
  timelineSection.value?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
}

function openOuting(id: number): void {
  void router.push({ name: 'outing', params: { id: String(id) } })
}
</script>

<template>
  <section
    class="mx-auto flex max-w-6xl flex-col gap-4 py-2"
    data-testid="metrics-view"
    :data-socket-status="socketStatus"
  >
    <header class="flex flex-col gap-1">
      <h1 class="text-2xl font-bold">Metingen</h1>
      <p class="text-muted-foreground text-sm">Wat de communicator meet en wat dat betekent voor het spel.</p>
    </header>

    <Tabs v-model="tab">
      <TabsList>
        <TabsTrigger value="tijdlijn" data-testid="metrics-tab-timeline">Tijdlijn</TabsTrigger>
        <TabsTrigger value="instellingen" data-testid="metrics-tab-settings">Instellingen</TabsTrigger>
      </TabsList>

      <TabsContent value="tijdlijn" class="flex flex-col gap-4">
        <div v-if="loading" class="grid grid-cols-2 gap-3 lg:grid-cols-5">
          <Skeleton v-for="n in 5" :key="n" class="h-20 rounded-lg" />
        </div>
        <template v-else>
          <NowTiles v-if="tiles" :now="tiles" @select="selectLane" />
          <p v-else-if="tilesError" class="text-destructive text-sm" data-testid="now-error">{{ tilesError }}</p>
        </template>

        <div ref="timelineSection" class="scroll-mt-4">
          <Card>
            <CardContent class="flex flex-col gap-4 p-4">
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="flex flex-col">
                  <h2 class="font-heading text-lg font-bold tracking-wide">Tijdlijn</h2>
                  <p class="text-muted-foreground text-xs" data-testid="timeline-range">{{ rangeLabel }}</p>
                </div>
                <div class="flex flex-wrap items-center gap-2">
                  <div class="flex gap-1" role="group" aria-label="Periode">
                    <Button
                      v-for="p in presets"
                      :key="p"
                      size="sm"
                      :variant="preset === p ? 'default' : 'outline'"
                      :aria-pressed="preset === p"
                      :data-testid="`period-${p}`"
                      @click="choose(p)"
                    >
                      {{ PERIOD_LABELS[p] }}
                    </Button>
                  </div>
                  <Button
                    size="sm"
                    variant="ghost"
                    aria-label="Vorige periode"
                    :disabled="preset === 'all'"
                    data-testid="period-previous"
                    @click="shift(-1)"
                  >
                    <ChevronLeft aria-hidden="true" />
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    aria-label="Volgende periode"
                    :disabled="!canGoNext"
                    data-testid="period-next"
                    @click="shift(1)"
                  >
                    <ChevronRight aria-hidden="true" />
                  </Button>
                  <input
                    type="date"
                    class="border-input bg-background h-8 rounded-md border px-2 text-sm"
                    aria-label="Datum"
                    :value="dateValue"
                    data-testid="period-date"
                    @change="chooseDate(($event.target as HTMLInputElement).value)"
                  />
                </div>
              </div>

              <Skeleton v-if="loading" class="h-96 rounded-lg" />
              <Alert v-else-if="loadError" variant="destructive" data-testid="timeline-error">
                <AlertDescription class="flex flex-wrap items-center gap-3">
                  {{ loadError }}
                  <Button variant="outline" size="sm" @click="load()"><RefreshCw aria-hidden="true" /> Opnieuw</Button>
                </AlertDescription>
              </Alert>
              <p
                v-else-if="isEmpty"
                class="text-muted-foreground py-8 text-center text-sm"
                data-testid="timeline-empty"
              >
                Nog geen metingen. Zet de communicator aan of start de simulator.
              </p>
              <MetricsTimeline
                v-else-if="timeline"
                :timeline="timeline"
                :now="now"
                :is-collapsed="isCollapsed"
                :preview="preview"
                @toggle-lane="toggleLane"
                @open-outing="openOuting"
              />
            </CardContent>
          </Card>
        </div>
      </TabsContent>

      <TabsContent value="instellingen">
        <GameSettingsPanel @preview="onPreview" />
      </TabsContent>
    </Tabs>
  </section>
</template>
