<script setup lang="ts">
/**
 * #6 Rondjes (`/rondjes`, admin): all outings the backend cut out of the log, newest first, 20 per page. `?device=`
 * filters on one communicator (the link "Rondjes van dit apparaat" on #9), `?page=` is the page. Live via
 * `/devices/stream`: a new outing (or a row that changes status) reloads the page.
 */
import { ChevronLeft, ChevronRight, RefreshCw, X } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import {
  OUTINGS_PAGE_SIZE,
  TONE_CLASSES,
  formatDateTime,
  formatDuration,
  formatOutdoor,
  outingSeconds,
  questTypeLabel,
  resultLook,
} from '@/components/outings/outingDisplay'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableEmpty, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { apiErrorMessage } from '@/composables/useApiError'
import { useDeviceStream } from '@/composables/useDeviceStream'
import { listOutings } from '@/services/outings'
import type { OutingEvent, OutingList } from '@/types'

const route = useRoute()
const router = useRouter()

const page = ref<OutingList | null>(null)
const loading = ref(true)
const loadError = ref<string | null>(null)

function queryString(value: unknown): string | null {
  const first = Array.isArray(value) ? value[0] : value
  return typeof first === 'string' && first !== '' ? first : null
}

const device = computed(() => queryString(route.query.device))
const pageNumber = computed(() => {
  const parsed = Number.parseInt(queryString(route.query.page) ?? '1', 10)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 1
})
const offset = computed(() => (pageNumber.value - 1) * OUTINGS_PAGE_SIZE)
const total = computed(() => page.value?.total ?? 0)
const lastPage = computed(() => Math.max(1, Math.ceil(total.value / OUTINGS_PAGE_SIZE)))
const deviceName = computed(() => page.value?.items[0]?.device_name ?? device.value)
const range = computed(() => {
  const count = page.value?.items.length ?? 0
  return count === 0 ? '' : `${offset.value + 1}–${offset.value + count} van ${total.value}`
})

let request = 0
async function load(): Promise<void> {
  const mine = ++request
  try {
    const result = await listOutings({
      limit: OUTINGS_PAGE_SIZE,
      offset: offset.value,
      ...(device.value ? { device: device.value } : {}),
    })
    if (mine !== request) return
    page.value = result
    loadError.value = null
  } catch (error) {
    if (mine !== request) return
    loadError.value = apiErrorMessage(error, 'De rondjes konden niet worden geladen.')
  } finally {
    if (mine === request) loading.value = false
  }
}

watch([device, pageNumber], () => void load(), { immediate: true })

function goToPage(target: number): void {
  void router.push({ query: { ...route.query, page: target > 1 ? String(target) : undefined } })
}

/** A new outing appears on the first page; a row on this page that changes status is reloaded too. */
function onOuting(event: OutingEvent): void {
  const row = page.value?.items.find((item) => item.id === event.outing_id)
  if (row ? row.status !== event.status : pageNumber.value === 1) void load()
}

const { status: socketStatus } = useDeviceStream(() => {}, { onOuting, onReconnect: () => void load() })

function open(id: number): void {
  void router.push({ name: 'outing', params: { id: String(id) } })
}

function duration(item: OutingList['items'][number]): string {
  const seconds = outingSeconds(item)
  return seconds === null ? '–' : formatDuration(seconds)
}
</script>

<template>
  <section
    class="mx-auto flex max-w-5xl flex-col gap-4 py-2"
    data-testid="outings-view"
    :data-socket-status="socketStatus"
  >
    <header class="flex flex-wrap items-end justify-between gap-3">
      <div class="flex flex-col gap-1">
        <h1 class="text-2xl font-bold">Rondjes</h1>
        <p class="text-muted-foreground text-sm">De keren dat de speler met de communicator buiten was.</p>
      </div>
      <div
        v-if="device"
        class="bg-muted flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm"
        data-testid="outings-device-filter"
      >
        Alleen {{ deviceName }}
        <RouterLink
          :to="{ name: 'outings' }"
          class="text-primary-ink inline-flex items-center gap-1 font-semibold"
          data-testid="outings-clear-filter"
        >
          <X class="size-4" aria-hidden="true" /> Alle rondjes
        </RouterLink>
      </div>
    </header>

    <div v-if="loading" class="flex flex-col gap-2">
      <Skeleton v-for="n in 4" :key="n" class="h-10 rounded-lg" />
    </div>

    <Alert v-else-if="loadError && !page" variant="destructive" data-testid="outings-error">
      <AlertDescription class="flex flex-wrap items-center gap-3">
        {{ loadError }}
        <Button variant="outline" size="sm" @click="load()"><RefreshCw aria-hidden="true" /> Opnieuw</Button>
      </AlertDescription>
    </Alert>

    <template v-else-if="page">
      <Table data-testid="outings-table">
        <TableHeader>
          <TableRow>
            <TableHead>Datum</TableHead>
            <!-- Duur and Opdracht only from md, Tijd buiten from sm: on a phone the result stays in view -->
            <TableHead class="hidden md:table-cell">Duur</TableHead>
            <TableHead class="hidden sm:table-cell">Tijd buiten</TableHead>
            <TableHead>Renstukken</TableHead>
            <TableHead class="hidden md:table-cell">Opdracht</TableHead>
            <TableHead>Resultaat</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableEmpty v-if="page.items.length === 0" :colspan="6">
            <p class="text-muted-foreground text-center whitespace-normal" data-testid="outings-empty">
              Nog geen rondjes; ga eerst naar buiten met de controller
            </p>
          </TableEmpty>
          <TableRow
            v-for="item in page.items"
            :key="item.id"
            class="cursor-pointer"
            :data-testid="`outing-row-${item.id}`"
            :data-status="item.status"
            @click="open(item.id)"
          >
            <TableCell class="font-medium">
              <RouterLink :to="{ name: 'outing', params: { id: String(item.id) } }" class="hover:underline" @click.stop>
                {{ formatDateTime(item.started_at) }}
              </RouterLink>
              <div v-if="!device" class="text-muted-foreground text-xs">{{ item.device_name }}</div>
            </TableCell>
            <TableCell class="hidden tabular-nums md:table-cell">{{ duration(item) }}</TableCell>
            <TableCell class="hidden tabular-nums sm:table-cell">{{ formatOutdoor(item.outdoor_seconds) }}</TableCell>
            <TableCell class="tabular-nums">{{ item.run_count ?? '–' }}</TableCell>
            <TableCell class="hidden md:table-cell">{{ questTypeLabel(item.quest_type) }}</TableCell>
            <TableCell :class="TONE_CLASSES[resultLook(item).tone]" data-testid="outing-result">
              {{ resultLook(item).label }}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>

      <nav
        v-if="total > OUTINGS_PAGE_SIZE"
        class="flex flex-wrap items-center justify-between gap-3"
        aria-label="Pagina's"
        data-testid="outings-paging"
      >
        <span class="text-muted-foreground text-sm" data-testid="outings-range">{{ range }}</span>
        <div class="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            :disabled="pageNumber <= 1"
            data-testid="outings-previous"
            @click="goToPage(pageNumber - 1)"
          >
            <ChevronLeft aria-hidden="true" /> Vorige
          </Button>
          <Button
            variant="outline"
            size="sm"
            :disabled="pageNumber >= lastPage"
            data-testid="outings-next"
            @click="goToPage(pageNumber + 1)"
          >
            Volgende <ChevronRight aria-hidden="true" />
          </Button>
        </div>
      </nav>
    </template>
  </section>
</template>
