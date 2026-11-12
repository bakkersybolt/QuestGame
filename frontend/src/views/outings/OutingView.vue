<script setup lang="ts">
/**
 * #7 Rondje (`/rondjes/:id`, admin): one outing with the result per requirement of its quest, the timeline per
 * minute and the runs. "Opnieuw berekenen" measures again (never changes energy or quests); it is off while chunks
 * still come in. Live via `/devices/stream`: "Stukken komen binnen (N ontvangen)" counts along, and a status change
 * (`closed`, `evaluated`) reloads the outing.
 *
 * `data-state`: `loading`, `error`, `not_found`, `receiving`, `closed`, `evaluated`.
 */
import { ArrowLeft, CloudOff, Info, Loader2, RefreshCw } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import OutingTimeline from '@/components/outings/OutingTimeline.vue'
import {
  OUTING_GONE,
  OUTING_STILL_RECEIVING,
  REQUIREMENT_LABELS,
  STATUS_LABELS,
  TONE_CLASSES,
  formatAsked,
  formatDateTime,
  formatDuration,
  formatMeasured,
  formatOutdoor,
  outingSeconds,
  resultLook,
  runMinimum,
} from '@/components/outings/outingDisplay'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { apiErrorMessage, apiErrorStatus, useApiError } from '@/composables/useApiError'
import { useDeviceStream } from '@/composables/useDeviceStream'
import { evaluateOuting, getOuting } from '@/services/outings'
import type { Outing, OutingEvent } from '@/types'

const route = useRoute()
const { showError } = useApiError()

const outing = ref<Outing | null>(null)
const loading = ref(true)
const loadError = ref<string | null>(null)
const notFound = ref(false)
const evaluating = ref(false)

const outingId = computed(() => Number.parseInt(String(route.params.id), 10))

let request = 0
async function load(): Promise<void> {
  const mine = ++request
  if (!Number.isFinite(outingId.value)) {
    notFound.value = true
    loading.value = false
    return
  }
  try {
    const result = await getOuting(outingId.value)
    if (mine !== request) return
    outing.value = result
    notFound.value = false
    loadError.value = null
  } catch (error) {
    if (mine !== request) return
    if (apiErrorStatus(error) === 404) {
      notFound.value = true
      outing.value = null
    } else {
      loadError.value = apiErrorMessage(error, 'Het rondje kon niet worden geladen.')
    }
  } finally {
    if (mine === request) loading.value = false
  }
}

watch(outingId, () => void load(), { immediate: true })

function onOuting(event: OutingEvent): void {
  const current = outing.value
  if (!current || event.outing_id !== current.id) return
  if (event.status === current.status) {
    outing.value = { ...current, chunks_received: event.chunks_received }
    return
  }
  void load()
}

const { status: socketStatus } = useDeviceStream(() => {}, { onOuting, onReconnect: () => void load() })

const state = computed(() => {
  if (notFound.value) return 'not_found'
  if (outing.value) return outing.value.status
  if (loading.value) return 'loading'
  return 'error'
})

const result = computed(() => outing.value?.result ?? null)
const receiving = computed(() => outing.value?.status === 'receiving')
const duration = computed(() => {
  const seconds = outing.value ? outingSeconds(outing.value) : null
  return seconds === null ? '–' : formatDuration(seconds)
})
const look = computed(() =>
  outing.value
    ? resultLook({
        status: outing.value.status,
        passed: result.value?.passed ?? null,
        fraction: result.value?.fraction ?? null,
      })
    : null,
)
const minimum = computed(() => runMinimum(outing.value?.quest ?? null))

async function reevaluate(): Promise<void> {
  const current = outing.value
  if (!current || receiving.value) return
  evaluating.value = true
  try {
    outing.value = await evaluateOuting(current.id)
    toast.success('Opnieuw berekend')
  } catch (error) {
    showError(error, 'Opnieuw berekenen lukte niet.', { 404: OUTING_GONE, 409: OUTING_STILL_RECEIVING })
  } finally {
    evaluating.value = false
  }
}
</script>

<template>
  <section
    class="mx-auto flex max-w-5xl flex-col gap-4 py-2"
    data-testid="outing-view"
    :data-state="state"
    :data-socket-status="socketStatus"
  >
    <RouterLink
      :to="{ name: 'outings' }"
      class="text-muted-foreground inline-flex items-center gap-1 text-sm"
      data-testid="outing-back"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Rondjes
    </RouterLink>

    <div v-if="state === 'loading'" class="flex flex-col gap-3">
      <Skeleton class="h-10 w-72 rounded-lg" />
      <Skeleton class="h-40 rounded-lg" />
    </div>

    <Alert v-else-if="state === 'not_found'" data-testid="outing-not-found">
      <Info aria-hidden="true" />
      <AlertTitle>{{ OUTING_GONE }}</AlertTitle>
      <AlertDescription>
        <Button as-child variant="outline" size="sm" class="mt-2">
          <RouterLink :to="{ name: 'outings' }">Terug naar Rondjes</RouterLink>
        </Button>
      </AlertDescription>
    </Alert>

    <Alert v-else-if="state === 'error'" variant="destructive" data-testid="outing-error">
      <AlertDescription class="flex flex-wrap items-center gap-3">
        {{ loadError }}
        <Button variant="outline" size="sm" @click="load()"><RefreshCw aria-hidden="true" /> Opnieuw</Button>
      </AlertDescription>
    </Alert>

    <template v-else-if="outing">
      <header class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex min-w-0 flex-col gap-1">
          <h1 class="text-2xl font-bold">Rondje van {{ formatDateTime(outing.started_at) }}</h1>
          <p class="text-muted-foreground text-sm">
            {{ outing.device_name }} · <span data-testid="outing-status">{{ STATUS_LABELS[outing.status] }}</span>
          </p>
        </div>
        <Button
          variant="outline"
          :disabled="receiving || evaluating"
          data-testid="outing-evaluate"
          :title="receiving ? OUTING_STILL_RECEIVING : undefined"
          @click="reevaluate"
        >
          <Loader2 v-if="evaluating" class="animate-spin" aria-hidden="true" />
          <RefreshCw v-else aria-hidden="true" />
          Opnieuw berekenen
        </Button>
      </header>

      <Alert v-if="receiving" data-testid="outing-receiving" role="status">
        <Loader2 class="animate-spin motion-reduce:animate-none" aria-hidden="true" />
        <AlertTitle>Stukken komen binnen ({{ outing.chunks_received }} ontvangen)</AlertTitle>
        <AlertDescription>
          De communicator stuurt zijn logboek nog. Het rondje wordt berekend zodra alles binnen is.
        </AlertDescription>
      </Alert>

      <Alert v-if="result && !result.weather_used" data-testid="outing-no-weather">
        <CloudOff aria-hidden="true" />
        <AlertTitle>Zonder weergegevens berekend</AlertTitle>
        <AlertDescription>
          Het weer was niet op te halen. De buiten-score telt nu alleen de satellieten en de thuis-wifi.
        </AlertDescription>
      </Alert>

      <dl class="grid grid-cols-2 gap-4 md:grid-cols-4" data-testid="outing-summary">
        <div class="bg-card rounded-lg border p-4">
          <dt class="text-muted-foreground text-xs">Duur</dt>
          <dd class="text-xl font-semibold tabular-nums" data-testid="outing-duration">{{ duration }}</dd>
        </div>
        <div class="bg-card rounded-lg border p-4">
          <dt class="text-muted-foreground text-xs">Tijd buiten</dt>
          <dd class="text-xl font-semibold tabular-nums" data-testid="outing-outdoor">
            {{ formatOutdoor(result?.outdoor_seconds) }}
          </dd>
        </div>
        <div class="bg-card rounded-lg border p-4">
          <dt class="text-muted-foreground text-xs">Stappen</dt>
          <dd class="text-xl font-semibold tabular-nums">{{ result?.steps ?? '–' }}</dd>
        </div>
        <div class="bg-card rounded-lg border p-4">
          <dt class="text-muted-foreground text-xs">Energie</dt>
          <dd class="text-xl font-semibold tabular-nums" data-testid="outing-energy">
            {{ result ? `+${result.energy_gained}%` : '–' }}
          </dd>
        </div>
      </dl>

      <Card class="gap-3 p-5" data-testid="outing-quest">
        <CardHeader class="flex flex-wrap items-center justify-between gap-2 p-0">
          <CardTitle class="text-lg">Opdracht</CardTitle>
          <span v-if="look" :class="TONE_CLASSES[look.tone]" data-testid="outing-result">{{ look.label }}</span>
        </CardHeader>
        <CardContent class="flex flex-col gap-3 p-0">
          <p v-if="!outing.quest" class="text-muted-foreground" data-testid="outing-no-quest">
            Er stond geen opdracht open tijdens dit rondje.
          </p>
          <template v-else>
            <p>{{ outing.quest.instruction }}</p>
            <p v-if="!result" class="text-muted-foreground text-sm">Nog niet berekend.</p>
            <Table v-else-if="result.details.length > 0" data-testid="outing-requirements">
              <TableHeader>
                <TableRow>
                  <TableHead>Eis</TableHead>
                  <TableHead>Gevraagd</TableHead>
                  <TableHead>Gemeten</TableHead>
                  <TableHead>Gehaald</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow
                  v-for="detail in result.details"
                  :key="detail.requirement"
                  :data-testid="`requirement-${detail.requirement}`"
                  :data-met="detail.met"
                >
                  <TableCell>{{ REQUIREMENT_LABELS[detail.requirement] }}</TableCell>
                  <TableCell class="tabular-nums">{{ formatAsked(detail) }}</TableCell>
                  <TableCell class="tabular-nums">{{ formatMeasured(detail) }}</TableCell>
                  <TableCell :class="detail.met ? TONE_CLASSES.success : TONE_CLASSES.muted">
                    {{ detail.met ? 'Ja' : 'Nee' }}
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </template>
        </CardContent>
      </Card>

      <Card class="gap-3 p-5">
        <CardHeader class="p-0">
          <CardTitle class="text-lg">Tijdlijn</CardTitle>
        </CardHeader>
        <CardContent class="p-0">
          <OutingTimeline v-if="outing.timeline.length > 0" :timeline="outing.timeline" />
          <p v-else class="text-muted-foreground text-sm" data-testid="outing-no-timeline">
            De tijdlijn verschijnt als het rondje berekend is.
          </p>
        </CardContent>
      </Card>

      <Card class="gap-3 p-5" data-testid="outing-runs">
        <CardHeader class="p-0">
          <CardTitle class="text-lg">Renstukken</CardTitle>
        </CardHeader>
        <CardContent class="p-0">
          <p v-if="!result || result.runs.length === 0" class="text-muted-foreground text-sm">
            {{ result ? 'Geen renstukken gemeten.' : 'Nog niet berekend.' }}
          </p>
          <ol v-else class="flex flex-col gap-2">
            <li
              v-for="(run, index) in result.runs"
              :key="run.start_s"
              class="flex flex-wrap items-center gap-x-3 gap-y-1"
              :data-testid="`run-${index}`"
            >
              <span class="font-semibold">Renstuk {{ index + 1 }}</span>
              <span class="text-muted-foreground tabular-nums">begin {{ formatDuration(run.start_s) }}</span>
              <span class="tabular-nums">{{ run.duration_s }} s</span>
              <Badge
                v-if="minimum !== null"
                :variant="run.duration_s >= minimum ? 'default' : 'outline'"
                :data-counts="run.duration_s >= minimum"
              >
                {{ run.duration_s >= minimum ? 'telt mee' : 'te kort' }}
              </Badge>
            </li>
          </ol>
        </CardContent>
      </Card>
    </template>
  </section>
</template>
